// Extract only assemblies identified in the model manifest, before batching
// immovable geometry. All pieces are the same 3D meshes used by Blender.
import * as THREE from 'three';
import { Simulation } from './driving.js?v=66e2616c47caad52';

function finishOf(mat) {
  const name=mat.name;
  if (name.startsWith('yb_autoglass_')) return 'glass';
  if (/^(?:宜宾车漆 · (?:ab1121|ed3236)|scooter_tail)/.test(name)) return 'tail';
  if (/^(?:宜宾车漆|scooter_(?:paint|helmet))/.test(name)) return 'enamel';
  if (/^(?:silver|steel|scooter_alloy)/.test(name)) return 'metal';
  return 'trim';
}

// One material class can use all the original linear vertex colours. Use
// indexed buffers, not a draw call per spoke, pane and piece of bodywork.
function pack(node) {
  const buckets=new Map();
  node.traverse(mesh=>{
    if (!mesh.isMesh) return;
    const key=finishOf(mesh.material);
    if (!buckets.has(key)) buckets.set(key,[]);
    buckets.get(key).push(mesh);
  });
  const parts=[];
  for (const [kind,list] of buckets) {
    const xyz=[], normals=[], colours=[], indices=[];
    for (const mesh of list) {
      const g=mesh.geometry, offset=xyz.length/3;
      const {position:p,normal:n}=g.attributes;
      const c=mesh.material.color;
      for (let i=0; i<p.count; i++) {
        xyz.push(p.getX(i),p.getY(i),p.getZ(i));
        normals.push(n.getX(i),n.getY(i),n.getZ(i));
        colours.push(c.r,c.g,c.b);
      }
      for (let i=0; i<(g.index?.count??p.count); i++) indices.push(offset+(g.index?g.index.getX(i):i));
    }
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.Float32BufferAttribute(xyz,3));
    g.setAttribute('normal',new THREE.Float32BufferAttribute(normals,3));
    g.setAttribute('color',new THREE.Float32BufferAttribute(colours,3));
    g.setIndex(indices);
    parts.push({kind,geometry:g});
  }
  return parts;
}

function materials() {
  const mat=(roughness,metalness,o={})=>new THREE.MeshStandardMaterial({
    vertexColors:true,roughness,metalness,...o,
  });
  // Central contact beneath the chassis. The shadow lies on the surveyed
  // road plane, never faces the camera and is occluded by raised kerbs.
  const n=64, values=new Uint8Array(n*n*4);
  for(let i=0;i<n*n;i++) {
    const x=Math.abs((i%n+.5)/n*2-1), y=Math.abs((Math.floor(i/n)+.5)/n*2-1);
    const d=Math.hypot(x**3,y**3);
    values.set([255,255,255,Math.round(156*Math.max(0,1-d)**1.7)],4*i);
  }
  const map=new THREE.DataTexture(values,n,n);
  map.magFilter=map.minFilter=THREE.LinearFilter;
  map.needsUpdate=true;
  return {
    trim:mat(.66,.05), metal:mat(.245,.72),
    enamel:mat(.235,.31,{envMapIntensity:1.12}),
    glass:mat(.108,.46,{transparent:true,opacity:.59,depthWrite:false,side:THREE.DoubleSide}),
    tail:mat(.22,.16),
    contact:new THREE.MeshBasicMaterial({color:0x110e15,transparent:true,map,depthWrite:false}),
  };
}

const normalTail=new THREE.Color(1,1,1), stopTail=new THREE.Color(4.9,1.85,1.5);
export class Traffic {
  static extract(scene,plan) {
    if (!plan?.lanes?.length || plan.version!==1) return null;
    try {
      return new Traffic(scene,plan);
    } catch (error) {
      console.warn('无法读取车辆时刻表，保留原始模型。',error);
      return null;
    }
  }
  constructor(scene,plan) {
    this.sim=new Simulation(plan);
    this.group=new THREE.Group();
    this.group.name='道路交通';
    const mats=materials(), kits=new Map(), roots=[];
    const floor=new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2);
    const add=(geometry,kind,size)=>{
      const mesh=new THREE.InstancedMesh(geometry,mats[kind],size);
      mesh.frustumCulled=false; // actors culled individually below
      mesh.receiveShadow=true;
      mesh.renderOrder=kind==='contact'?-1:0;
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.name='traffic_'+kind;
      mesh.isTail=kind==='tail';
      mesh.count=0;
      this.group.add(mesh);
      return mesh;
    };
    this.footprint=add(floor,'contact',this.sim.actors.length);
    for(const a of this.sim.actors) {
      const root=scene.getObjectByName(a.name);
      if (!root?.getObjectByName(a.name+'_body') || a.wheels.some(w=>!root.getObjectByName(a.name+'_'+w.tag))) {
        throw Error('Missing assembly '+a.name);
      }
      roots.push(root);
      if (!kits.has(a.model)) {
        const number=this.sim.actors.filter(b=>b.model===a.model).length;
        const make=(part,n=number)=>pack(root.getObjectByName(a.name+'_'+part))
          .map(({geometry,kind})=>add(geometry,kind,n));
        kits.set(a.model,a.spec.track
          ? {body:make('body'),L:make('FL',number*2),R:make('FR',number*2)}
          : {body:make('body'),F:make('FC'),R:make('RC')});
      }
      a.kit=kits.get(a.model);
    }
    for(const root of roots) root.removeFromParent();
    this.frustum=new THREE.Frustum();
    this.projection=new THREE.Matrix4();
    this.bound=new THREE.Sphere();
    this.root=new THREE.Matrix4();
    this.part=new THREE.Matrix4();
    this.angles=new THREE.Euler();
  }
  place(parts,matrix,braking=false) {
    for (const mesh of parts) {
      mesh.setMatrixAt(mesh.count,matrix);
      if(mesh.isTail) mesh.setColorAt(mesh.count,braking?stopTail:normalTail);
      mesh.count++;
    }
  }
  pose(camera) {
    camera.updateMatrixWorld();
    this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
    const {bound,root,part,angles}=this;
    for (const mesh of this.group.children) mesh.count=0;
    for(const a of this.sim.actors) {
      const {p,spec,kit}=a;
      const pos=bound.center.set(p.x,p.z,-p.y);
      bound.radius=spec.length*.7+1;
      if (!this.frustum.intersectsSphere(bound)) continue;
      const d=pos.distanceTo(camera.position);
      if (d>Math.max(930,1.6*camera.position.y)) continue;
      const car=!!spec.track;
      root.makeRotationFromEuler(angles.set(p.slope,p.yaw,car?0:-a.bank,'YXZ')).setPosition(pos);
      part.makeRotationFromEuler(angles.set(a.pitch,0,car?-a.bank:0,'ZXY')).premultiply(root);
      this.place(kit.body,part,a.braking);
      for (const w of a.wheels) {
        part.makeRotationFromEuler(angles.set(w.spin,w.turn,0,'YXZ'))
          .setPosition(w.x,spec.radius,w.z).premultiply(root);
        this.place(kit[car ? w.tag[1] : w.tag[0]],part);
      }
      part.makeScale(spec.width*1.52,1,spec.length*1.23)
        .premultiply(root.makeRotationFromEuler(angles.set(p.slope,p.yaw,0,'YXZ')).setPosition(p.x-.052,p.z+.018,-p.y-.034));
      this.footprint.setMatrixAt(this.footprint.count++,part);
    }
    for(const mesh of this.group.children) {
      mesh.visible=!!mesh.count;
      if (!mesh.count) continue;
      mesh.instanceMatrix.needsUpdate=true;
      if(mesh.instanceColor) mesh.instanceColor.needsUpdate=true;
    }
    return this.footprint.count;
  }
}
