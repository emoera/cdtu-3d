// Node 22.7+ and three@0.180.0. Optional GLBs compare the full loader paths.
// node tools/check_draw_optimization.mjs [--profile] [CDTU-Yibin.glb CDTU-Pidu.glb]
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { optimizeDraws, staticInstances } from '../web/draw-optimization.js';
import { Traffic } from '../web/traffic.js';
import { WalkSurface } from '../web/walking.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });

function movingCamera() {
  const camera = new THREE.PerspectiveCamera(60,1,.08,15000);
  const group = new THREE.Group();
  const poses = [[0,0,-2], [0,0,-520], [1,0,-3], [0,0,5], [500,0,-1]];
  const g = new THREE.SphereGeometry(.31,16,12);
  const bikes = new THREE.InstancedMesh(g,new THREE.MeshStandardMaterial(),poses.length);
  bikes.name = 'bikeL20';
  bikes.castShadow = true;
  poses.forEach((p,i) => bikes.setMatrixAt(i,new THREE.Matrix4().makeTranslation(...p)));
  const original = bikes.instanceMatrix.array.slice();
  const glass = new THREE.Mesh(g,new THREE.MeshPhysicalMaterial({
    name: 'ybi_vitrine_glass', transparent: true, transmission: .82,
  }));
  glass.position.set(0,0,-3);
  const ground = new THREE.Mesh(g,bikes.material);
  ground.position.z = 20;
  group.add(bikes,glass,ground);
  group.updateMatrixWorld(true);
  const draw = optimizeDraws(group,[ground]);
  const far = group.children.find(m => m.name.endsWith(' · LOD'));
  assert(far && far.geometry.index.count < g.index.count);
  assert.equal(g.attributes.position,far.geometry.attributes.position);
  let released = 0;
  far.addEventListener('dispose',() => released++);
  far.geometry.addEventListener('dispose',() => released++);
  const z = mesh => Array.from({length:mesh.count},(_,i) => mesh.instanceMatrix.array[16*i+14]);
  draw.update(camera,360);
  assert.deepEqual(z(bikes),[-2,-3]);
  assert.deepEqual(z(far),[-520]);
  assert.equal(ground.visible,true);
  assert.equal(glass.material.transmission,.82);
  const version = bikes.instanceMatrix.version;
  draw.update(camera,360);
  assert.equal(bikes.instanceMatrix.version,version);
  camera.zoom = 20;
  camera.updateProjectionMatrix();
  draw.update(camera,360);
  assert.deepEqual(z(bikes),[-2,-520]);
  assert.equal(far.visible,false);
  camera.zoom = 1;
  camera.updateProjectionMatrix();
  draw.update(camera,360,true);
  assert.deepEqual(bikes.instanceMatrix.array,original);
  assert.equal(bikes.count,poses.length);
  assert.equal(far.visible,false);
  camera.rotation.y = Math.PI;
  draw.update(camera,360);
  assert.deepEqual(z(bikes),[5]);
  assert.equal(glass.visible,false);
  camera.rotation.y = 0;
  camera.position.z = 120;
  draw.update(camera,360);
  assert(glass.material.transmission > 0 && glass.material.transmission < .82);
  camera.position.z = 200;
  draw.update(camera,360);
  assert.equal(glass.material.transmission,0);
  camera.position.z = 0;
  camera.far = 90;
  camera.updateProjectionMatrix();
  draw.update(camera,360);
  assert.deepEqual(z(bikes),[-2,-3]);
  assert.equal(far.visible,false);
  assert.equal(glass.material.transmission,.82);
  draw.dispose();
  assert.equal(released,2);
  assert.equal(group.children.length,3);
  assert.equal(bikes.count,poses.length);
  assert.deepEqual(bikes.instanceMatrix.array,original);
}

function wallTest() {
  const camera = new THREE.PerspectiveCamera(60,1,.08,15000);
  for (const surface of [{}, {transparent:true}, {alphaTest:.2}, {side:THREE.FrontSide}]) {
    const group = new THREE.Group();
    const material = new THREE.MeshStandardMaterial({side:THREE.DoubleSide,...surface});
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(18,18),material);
    wall.position.z = -30;
    group.add(wall);
    const add = (x,y,z) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(1,1,1),material);
      mesh.position.set(x,y,z);
      group.add(mesh);
      return mesh;
    };
    const behind = add(34,14,-200);
    const edge = add(60,14,-200);
    const visible = add(74,14,-200);
    const close = add(17,7,-98);
    group.updateMatrixWorld(true);
    const draw = optimizeDraws(group);
    draw.update(camera,360);
    assert.equal(behind.visible,Object.keys(surface).length>0);
    assert(edge.visible && visible.visible && close.visible);
    draw.dispose();
    assert(behind.visible);
  }
}

function sightlines() {
  // Test the actual wall edges at multiple azimuths, with a visible gap.
  const camera = new THREE.PerspectiveCamera(63,16/9,.08,15000);
  const group = new THREE.Group();
  const material = new THREE.MeshStandardMaterial({side:THREE.DoubleSide});
  const walls = [-1,1].map(sign => {
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(34,28),material);
    wall.position.set(20*sign,0,-42);
    wall.rotation.y=sign*.34;
    group.add(wall);
    return wall;
  });
  const targets = new THREE.InstancedMesh(new THREE.BoxGeometry(),material,31*17);
  group.add(targets);
  const matrix = new THREE.Matrix4(), centre = new THREE.Vector3(), ray = new THREE.Raycaster();
  const origins = [];
  for (let x=-15;x<=15;x++) for (let y=-8;y<=8;y++) {
    const p = new THREE.Vector3(x*9,y*9,-200);
    targets.setMatrixAt(origins.length,matrix.makeTranslation(p.x,p.y,p.z));
    origins.push(p);
  }
  group.updateMatrixWorld(true);
  const draw = optimizeDraws(group);
  let culled = 0;
  for (const x of [-8,-3,0,3,8]) {
    camera.position.set(x,2,0);
    camera.lookAt(0,0,-100);
    draw.update(camera,360);
    const visible = new Set();
    for (let i=0; i<targets.count; i++) {
      targets.getMatrixAt(i,matrix);
      visible.add(centre.setFromMatrixPosition(matrix).toArray().join());
    }
    for (const p of origins) {
      if (visible.has(p.toArray().join())) continue;
      culled++;
      for (const dx of [-.5,.5]) for (const dy of [-.5,.5]) for (const dz of [-.5,.5]) {
        const point = centre.set(p.x+dx,p.y+dy,p.z+dz);
        ray.set(camera.position,point.sub(camera.position).normalize());
        assert(ray.intersectObjects(walls,false).length>0, 'An uncovered corner was culled');
      }
    }
  }
  assert(culled>100 && culled<origins.length*5);
  console.log('Occluded targets',culled);
  draw.dispose();
}

// Compare multiplicities, including stationary vehicles sharing a paint colour.
// Float32 is the precision of InstancedMesh.instanceMatrix in the renderer.
function describe(root) {
  const traffic = Traffic.extract(root,root.userData.cdtuTraffic);
  const walk = new WalkSurface(root);
  const parts = new Map();
  const matrix = new THREE.Matrix4();
  let count = 0, meshes = 0, triangles = 0;
  root.traverse(mesh => {
    if (!mesh.isMesh) return;
    meshes++;
    const g = mesh.geometry;
    const size = g.index?.count ?? g.attributes.position.count;
    const key = [mesh.material.name,g.attributes.position.count,size].join('/');
    for (let i=0; i<(mesh.isInstancedMesh ? mesh.count : 1); i++) {
      if (mesh.isInstancedMesh) {
        mesh.getMatrixAt(i,matrix);
        matrix.premultiply(mesh.matrixWorld);
      } else matrix.copy(mesh.matrixWorld);
      const id = key+' '+matrix.elements.map(Math.fround).join(' ');
      parts.set(id,(parts.get(id) ?? 0)+1);
      count++;
      triangles+=size/3;
    }
  });
  const checks = {
    count, triangles, vehicles: traffic?.sim.actors.length, cells: walk.cells.size,
    footings: walk.footings, rooms: [...walk.interiors.rooms.keys()],
    bridge: walk.bridgeView(), library: walk.libraryView(),
    theatre: walk.theatreView(), gym: walk.gymView(),
  };
  return { meshes, parts, checks };
}

async function compare(file) {
  const bytes = await readFile(file);
  const data = bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
  const load = async (packed, measureOnly=false) => {
    const loader = new GLTFLoader();
    if (packed) loader.register(staticInstances);
    const start = process.cpuUsage();
    const {scene} = await loader.parseAsync(data,'');
    if (measureOnly) {
      const {user,system} = process.cpuUsage(start);
      return (user+system)/1000;
    }
    return describe(scene);
  };
  const raw = await load(false), packed = await load(true);
  assert.deepEqual(raw.checks,packed.checks);
  assert.equal(raw.parts.size,packed.parts.size);
  for (const [id,n] of raw.parts) assert.equal(packed.parts.get(id),n,id);
  assert(packed.meshes < raw.meshes);
  const cpu = [[],[]];
  if (process.argv.includes('--profile')) {
    // The correctness passes above also warm up both paths. Alternate their
    // order. CPU time excludes waiting on other workloads sharing the host.
    for (const mode of [0,1,1,0,0,1]) {
      globalThis.gc?.();
      cpu[mode].push(await load(mode,true));
    }
  }
  console.log(file,{
    meshObjects: [raw.meshes,packed.meshes],
    ...(cpu[0].length ? {medianParseCpuMs:cpu.map(v => Math.round(v.sort((a,b) => a-b)[1]))} : {}),
    triangles: packed.checks.triangles, vehicles: packed.checks.vehicles, rooms: packed.checks.rooms,
  });
}

movingCamera();
wallTest();
sightlines();
for (const file of process.argv.slice(2)) if (file!=='--profile') await compare(file);
console.log('Draw optimisation checks passed.');
