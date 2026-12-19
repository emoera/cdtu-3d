// Three r180 GLTFLoader plugin for the static CDTU exports. Reuse the loader's
// mesh decoder and materials, without constructing a Group + one Mesh per
// primitive for each plant, bench, street light, or parked bike.
import * as THREE from 'three';

// Only repeated root-level props. Moving traffic, seats used by WalkSurface,
// building hierarchies and ground meshes continue through the normal loader.
const scenery = /^(?:[a-z_]+\.L2\.\d+|(?:reed|rushes)\.Web\.\d+|城外复层林 · 母本(?:\.\d+)?|大学城街景 · (?:大道灯|支路灯))$/;
export function staticInstances(parser) {
  const { json } = parser;
  const batches = new Map();
  let roots;
  return {
    name: 'CDTU_static_instances',
    beforeRoot() {
      if (json.scenes?.length !== 1 || !json.scenes[0].nodes || !json.meshes ||
          json.animations?.length || json.skins?.length ||
          !/\+lat_0=(?:28\.8321|30\.7902)/.test(json.asset.extras?.projected_crs)) return;
      const scene = json.scenes[0];
      const eligible = new Set();
      for (const [id,mesh] of json.meshes.entries()) {
        if (!scenery.test(mesh.name) || mesh.weights) continue;
        if (mesh.primitives.every(p => (p.mode ?? 4) === 4 && !p.targets && !p.extensions &&
            json.materials?.[p.material]?.alphaMode !== 'BLEND' &&
            !json.materials?.[p.material]?.extensions?.KHR_materials_transmission)) eligible.add(id);
      }
      const first = new Map();
      roots = scene.nodes;
      scene.nodes = roots.filter(i => {
        const n = json.nodes[i];
        if (!eligible.has(n.mesh) || n.children || n.skin != null || n.camera != null || n.matrix ||
            n.extensions || n.extras || n.weights || n.scale?.some(v => !(v > 0))) return true;
        if (!first.has(n.mesh)) {
          first.set(n.mesh,i);
          return true;
        }
        const id = first.get(n.mesh);
        if (!batches.has(id)) batches.set(id,[json.nodes[id]]);
        batches.get(id).push(n);
        return false;
      });
    },
    loadNode(index) {
      const nodes = batches.get(index);
      if (!nodes) return null;
      return parser.getDependency('mesh', nodes[0].mesh).then(source => {
        const group = new THREE.Group();
        group.name = THREE.PropertyBinding.sanitizeNodeName(nodes[0].name || source.name);
        const parts = source.isMesh ? [source] : source.children;
        for (const part of parts) {
          const mesh = new THREE.InstancedMesh(part.geometry,part.material,nodes.length);
          mesh.name = part.name;
          group.add(mesh);
        }
        const transform = new THREE.Object3D();
        for (let i=0; i<nodes.length; i++) {
          const node = nodes[i];
          transform.position.fromArray(node.translation ?? [0,0,0]);
          transform.quaternion.fromArray(node.rotation ?? [0,0,0,1]);
          transform.scale.fromArray(node.scale ?? [1,1,1]);
          transform.updateMatrix();
          for (const part of group.children) part.setMatrixAt(i,transform.matrix);
        }
        return group;
      });
    },
    afterRoot() {
      if (roots) json.scenes[0].nodes = roots;
      batches.clear();
    },
  };
}

// Quantise only the connectivity of repeated small props and thin branches.
// The coarse index references the same original positions, normals and UVs.
// We bound each change by the actual maximum vertex displacement, including
// the instance scale. All leaf cards and the entire architecture stay intact.
const props = /^(?:bike|scooter|car|lamp|rack|bin|bench|bollard|shelter)L2[0-9]/;
function distantGeometry(mesh) {
  const g = mesh.geometry;
  if (mesh.count < 4 || !g.index || g.index.count < 180 ||
      (mesh.material.name !== 'Botany.bark' && !props.test(mesh.name))) return;
  const p = g.attributes.position;
  const cells = new Map(), remap = new Uint32Array(p.count);
  const step = .10;
  let displacement = 0;
  for (let i=0; i<p.count; i++) {
    const x=p.getX(i), y=p.getY(i), z=p.getZ(i);
    const key = Math.round(x/step)+','+Math.round(y/step)+','+Math.round(z/step);
    if (!cells.has(key)) cells.set(key,i);
    const j=remap[i]=cells.get(key);
    if (i !== j) displacement=Math.max(displacement,
      Math.hypot(x-p.getX(j),y-p.getY(j),z-p.getZ(j)));
  }
  const indices=[];
  for (let i=0; i<g.index.count; i+=3) {
    const a=remap[g.index.getX(i)], b=remap[g.index.getX(i+1)], c=remap[g.index.getX(i+2)];
    if (a!==b && b!==c && a!==c) indices.push(a,b,c);
  }
  if (!indices.length || indices.length > .72*g.index.count) return;
  const coarse = new THREE.BufferGeometry();
  for (const key in g.attributes) coarse.setAttribute(key,g.attributes[key]);
  coarse.setIndex(indices);
  coarse.boundingSphere = g.boundingSphere;
  coarse.boundingBox = g.boundingBox;
  return {coarse,displacement};
}

function stream(mesh) {
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const previous = new Int32Array(mesh.count).fill(-1);
  return {mesh,previous,count:0,changed:false};
}

function append(batch, matrices, id) {
  const dst = batch.count++;
  if (batch.previous[dst] === id) return;
  batch.previous[dst] = id;
  const target = batch.mesh.instanceMatrix.array;
  for (let k=0; k<16; k++) target[16*dst+k] = matrices[16*id+k];
  batch.changed = true;
}

function commit(batch) {
  const {mesh,count,changed} = batch;
  const expanded = count > mesh.count;
  mesh.count = count;
  mesh.visible = count>0;
  if (changed || expanded) {
    mesh.instanceMatrix.clearUpdateRanges();
    mesh.instanceMatrix.addUpdateRange(0,16*count);
    mesh.instanceMatrix.needsUpdate = true;
  }
  batch.count=0;
  batch.changed=false;
}

// Conservative wall occlusion at street level. A cell is valid only when a
// single opaque triangle covers all four corners, with a small inset for
// rasterisation error. The farthest vertex provides an upper bound on the
// depth of the entire triangle. Silhouette gaps (including doors) stay open.
function wallDepth(parts) {
  const width=64, height=36, depth=new Float32Array(width*height);
  const a=new THREE.Vector3(), b=new THREE.Vector3(), c=new THREE.Vector3();
  const u=new THREE.Vector3(), v=new THREE.Vector3(), w=new THREE.Vector3();
  const walls=[];
  for (const part of parts) {
    const {mesh,bounds}=part;
    part.sphere=bounds.getBoundingSphere(new THREE.Sphere());
    const g=mesh.geometry, m=mesh.material, span=bounds.getSize(u);
    // Skip cutouts, sheets with one-sided faces, terrain and dense details.
    if (!m.visible || m.transparent || m.transmission || m.side!==THREE.DoubleSide ||
        m.alphaTest || m.alphaHash || m.displacementMap || m.clippingPlanes || !m.depthWrite ||
        m.wireframe || !g.index || g.drawRange.start || g.drawRange.count<g.index.count ||
        span.y<2.5 || span.x>180 || span.z>180 || span.y>90 || g.index.count>18000) continue;
    const xyz=[];
    const p=g.attributes.position;
    for (let i=0; i<g.index.count; i+=3) {
      a.fromBufferAttribute(p,g.index.getX(i));
      b.fromBufferAttribute(p,g.index.getX(i+1));
      c.fromBufferAttribute(p,g.index.getX(i+2));
      if (Math.max(a.y,b.y,c.y)-Math.min(a.y,b.y,c.y)<2) continue;
      if (u.subVectors(b,a).cross(v.subVectors(c,a)).lengthSq()<900) continue;
      a.applyMatrix4(mesh.matrixWorld).toArray(xyz,xyz.length);
      b.applyMatrix4(mesh.matrixWorld).toArray(xyz,xyz.length);
      c.applyMatrix4(mesh.matrixWorld).toArray(xyz,xyz.length);
    }
    if (xyz.length) walls.push({bounds,xyz});
  }

  let active=false, matrix, px, py, near, far;
  function project(point,xyz,i) {
    const x=xyz[i], y=xyz[i+1], z=xyz[i+2], m=matrix;
    const d=m[3]*x+m[7]*y+m[11]*z+m[15];
    if (d<near+.02 || d>far-.02) return false;
    point.x=width*.5*(1+(m[0]*x+m[4]*y+m[8]*z+m[12])/d);
    point.y=height*.5*(1+(m[1]*x+m[5]*y+m[9]*z+m[13])/d);
    point.z=d;
    return true;
  }
  // Minimum signed edge function over a unit cell, with an 8% margin.
  function edge(out,p,q,sign) {
    out.x=sign*(p.y-q.y);
    out.y=sign*(q.x-p.x);
    out.z=-out.x*p.x-out.y*p.y + Math.min(0,out.x) + Math.min(0,out.y)
      - .08*(Math.abs(out.x)+Math.abs(out.y));
  }
  function update(camera,projection,frustum) {
    active=false;
    if (!camera.isPerspectiveCamera || camera.position.y>100 || camera.far<110) return;
    const proj=camera.projectionMatrix.elements;
    if (proj[8] || proj[9]) return; // The sphere bound assumes a centred lens.
    matrix=projection.elements;
    px=proj[0]; py=proj[5];
    near=camera.near; far=camera.far;
    depth.fill(Infinity);
    for (const {bounds,xyz} of walls) {
      if (!frustum.intersectsBox(bounds)) continue;
      for (let i=0; i<xyz.length; i+=9) {
        if (!project(a,xyz,i) || !project(b,xyz,i+3) || !project(c,xyz,i+6)) continue;
        const x0=Math.max(0,Math.ceil(Math.min(a.x,b.x,c.x)));
        const y0=Math.max(0,Math.ceil(Math.min(a.y,b.y,c.y)));
        const x1=Math.min(width,Math.floor(Math.max(a.x,b.x,c.x)));
        const y1=Math.min(height,Math.floor(Math.max(a.y,b.y,c.y)));
        if (x0>=x1 || y0>=y1) continue;
        const sign=Math.sign((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x));
        if (!sign) continue;
        edge(u,a,b,sign);
        edge(v,b,c,sign);
        edge(w,c,a,sign);
        const d=Math.max(a.z,b.z,c.z)+.1;
        for (let y=y0; y<y1; y++) for (let x=x0; x<x1; x++) {
          if (u.x*x+u.y*y+u.z<=0 || v.x*x+v.y*y+v.z<=0 || w.x*x+w.y*y+w.z<=0) continue;
          const k=y*width+x;
          depth[k]=Math.min(depth[k],d);
          active=true;
        }
      }
    }
  }
  // Expand the projection by the sphere's radius in X/Y and in depth.
  // Reject only if even its nearest point lies behind every touched cell.
  function hidden(sphere) {
    if (!active) return false;
    const {x,y,z}=sphere.center, r=sphere.radius, m=matrix;
    const d=m[3]*x+m[7]*y+m[11]*z+m[15];
    if (d-r<100) return false;
    const sx=(m[0]*x+m[4]*y+m[8]*z+m[12])/d;
    const sy=(m[1]*x+m[5]*y+m[9]*z+m[13])/d;
    const rx=(Math.abs(sx)+px)*r/(d-r), ry=(Math.abs(sy)+py)*r/(d-r);
    const x0=Math.max(0,Math.floor((1+sx-rx)*width*.5));
    const y0=Math.max(0,Math.floor((1+sy-ry)*height*.5));
    const x1=Math.min(width,Math.ceil((1+sx+rx)*width*.5));
    const y1=Math.min(height,Math.ceil((1+sy+ry)*height*.5));
    for (let j=y0; j<y1; j++) for (let i=x0; i<x1; i++) {
      if (depth[j*width+i]>=d-r) return false;
    }
    return x0<x1 && y0<y1;
  }
  return {update,hidden};
}

// Call once after prepare(), then update only on camera/viewport changes.
// The campus is static. Keep raycast surfaces, vehicles and cutout foliage
// unchanged. The one-time sun shadow pass needs even off-camera casters.
export function optimizeDraws(group, floor=[]) {
  const ground = new Set(floor);
  const parts=[], batches=[], panes=new Map();
  const projection=new THREE.Matrix4(), frustum=new THREE.Frustum();
  const matrix=new THREE.Matrix4(), sphere=new THREE.Sphere();
  for (const mesh of [...group.children]) {
    if (!mesh.isMesh || !mesh.visible || !mesh.frustumCulled || ground.has(mesh) ||
        mesh.isSkinnedMesh || mesh.morphTargetInfluences) continue;
    const material=mesh.material;
    const g=mesh.geometry;
    if (!mesh.isInstancedMesh) {
      if (!g.boundingBox) g.computeBoundingBox();
      const bounds=g.boundingBox.clone().applyMatrix4(mesh.matrixWorld);
      parts.push({mesh,bounds});
      if (material.name==='ybi_vitrine_glass' && material.transparent && material.transmission>0) {
        if (!panes.has(material)) panes.set(material,{transmission:material.transmission,dist:Infinity});
      }
      continue;
    }
    if (mesh.instanceColor || mesh.morphTexture || material.transparent || !mesh.count) continue;
    if (!g.boundingSphere) g.computeBoundingSphere();
    if (!mesh.boundingSphere) mesh.computeBoundingSphere();
    const lod=distantGeometry(mesh);
    let far;
    if (lod) {
      const other=new THREE.InstancedMesh(lod.coarse,material,mesh.count);
      other.name=mesh.name+' · LOD';
      other.receiveShadow=mesh.receiveShadow;
      other.matrixAutoUpdate=false;
      other.matrix.copy(mesh.matrix);
      other.boundingSphere=mesh.boundingSphere;
      other.visible=false;
      group.add(other);
      far=stream(other);
    }
    const bounds=new Float32Array(mesh.count*5);
    for (let i=0; i<mesh.count; i++) {
      mesh.getMatrixAt(i,matrix);
      matrix.premultiply(mesh.matrixWorld);
      sphere.copy(g.boundingSphere).applyMatrix4(matrix);
      sphere.center.toArray(bounds,5*i);
      bounds[5*i+3]=sphere.radius+.01;
      bounds[5*i+4]=(lod?.displacement??0)*matrix.getMaxScaleOnAxis();
    }
    const matrices=mesh.instanceMatrix.array.slice();
    batches.push({near:stream(mesh),far,matrices,bounds});
  }
  const mask=wallDepth(parts);
  return {
    update(camera,height,shadowPass=false) {
      camera.updateMatrixWorld();
      projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
      frustum.setFromProjectionMatrix(projection);
      mask.update(camera,projection,frustum);
      for (const pane of panes.values()) pane.dist=Infinity;
      for (const {mesh,bounds,sphere} of parts) {
        mesh.visible = (shadowPass && mesh.castShadow) || (frustum.intersectsBox(bounds) && !mask.hidden(sphere));
        if (!mesh.visible || !panes.has(mesh.material)) continue;
        const pane=panes.get(mesh.material);
        pane.dist=Math.min(pane.dist,bounds.distanceToPoint(camera.position));
      }
      // In r180 even a single transmissive display case requests a second
      // render of every opaque object. Fade into the existing alpha glass
      // before distant cabinets would need that pass. Shared glass keeps
      // full transmission whenever any of its panes is close to the eye.
      for (const [material,pane] of panes) {
        const value=pane.transmission*(1-THREE.MathUtils.smoothstep(pane.dist,95,145));
        if ((value>0)!==(material.transmission>0)) material.needsUpdate=true;
        material.transmission=value;
      }
      const proj=camera.projectionMatrix.elements;
      const focal=height*.5*proj[5];
      // Include the frustum corners in the 0.4 pixel displacement budget.
      const errorFactor=focal*Math.hypot(1,1/proj[0],1/proj[5])/.4;
      const view=camera.matrixWorldInverse.elements;
      for (const {near,far,matrices,bounds} of batches) {
        const noCull=shadowPass && near.mesh.castShadow;
        for (let i=0; i<bounds.length; i+=5) {
          sphere.center.fromArray(bounds,i);
          sphere.radius=bounds[i+3];
          if (!noCull && (!frustum.intersectsSphere(sphere) || mask.hidden(sphere))) continue;
          let dst=near;
          if (far && !noCull && camera.isPerspectiveCamera) {
            const depth=-(view[2]*bounds[i]+view[6]*bounds[i+1]+view[10]*bounds[i+2]+view[14]);
            if (depth-sphere.radius>Math.max(100,bounds[i+4]*errorFactor)) dst=far;
          }
          append(dst,matrices,i/5);
        }
        commit(near);
        if (far) commit(far);
      }
    },
    dispose() {
      for (const {mesh} of parts) mesh.visible=true;
      for (const [material,pane] of panes) {
        if (!material.transmission) material.needsUpdate=true;
        material.transmission=pane.transmission;
      }
      for (const {near,far,matrices} of batches) {
        const mesh=near.mesh;
        mesh.visible=true;
        mesh.count=matrices.length/16;
        mesh.instanceMatrix.array.set(matrices);
        mesh.instanceMatrix.clearUpdateRanges();
        mesh.instanceMatrix.needsUpdate=true;
        if (far) {
          group.remove(far.mesh);
          far.mesh.dispose();
          far.mesh.geometry.dispose();
        }
      }
    },
  };
}
