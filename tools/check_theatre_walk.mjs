// Node 22.7+ with three@0.180.0. Geometry tests need no GPU or texture pixels.
// node tools/check_theatre_walk.mjs new.glb [previous.glb]
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from '../web/walking.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });

async function load(file) {
  const bytes = await readFile(file);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const { scene } = await new GLTFLoader().parseAsync(buffer, '');
  const paths = new WalkSurface(scene);
  assert(paths.available && paths.bridgeView() && paths.libraryView());
  return paths;
}

const [file, legacy] = process.argv.slice(2);
assert(file, 'node tools/check_theatre_walk.mjs new.glb [previous.glb]');
const paths = await load(file);
const [name, [x,y,z], target, walk] = paths.theatreView();
assert.equal(name,'大礼堂');
assert(walk && !paths.sample(x,z).blocked);
if (legacy) {
  const old = await load(legacy);
  assert.equal(old.theatreView(),null);
  assert.equal(old.sample(x,z).blocked,'建筑边界');
  assert(!old.sample(x,z).indoor);
}

const { world, inverse } = paths.theatre;
const point = (u,v) => new Vector3(u,0,-4.614-v).applyMatrix4(world);
const local = p => new Vector3(p.x,p.y,p.z).applyMatrix4(inverse);
function go(p,u,v,protect = true) {
  const q = point(u,v);
  return paths.move(p.x,p.z,q.x-p.x,q.z-p.z,protect,p.y);
}
function at(u,v,protect = true) {
  const q = point(u,v);
  return paths.sample(q.x,q.z,protect);
}
function check(p,u,v,h) {
  const q = point(u,v);
  assert(p.indoor && !p.blocked, `blocked at ${u}, ${v} by ${p.blocked}`);
  assert(Math.hypot(p.x-q.x,p.z-q.z)<.001);
  assert(Math.abs(local(p).y-1.65-h)<.002, `wrong elevation at ${u}, ${v}`);
}
const aisle = 6.635;
check(paths.sample(x,z),-10,-aisle,4.48016);
assert(Math.abs(paths.sample(x,z).y-y)<.001);
const ahead = new Vector3(...target).sub(new Vector3(x,y,z));
ahead.y = 0;
ahead.setLength(11.5);
check(paths.move(x,z,ahead.x,ahead.z,true,y),1.5,-aisle,1.70);
for (const side of [-1,1]) {
  // A 19.5 m single stride traverses all 32 half-steps. Then follow
  // the fan of the first six rows and climb the five steps onto the stage.
  const route = [[-18,aisle,6.35],[1.5,aisle,1.7],[2,6.25,1.7],[7.5,4.83,.95],
    [7.94,4.95,.95],[8.58,7.62,.95],[10.9,6.825,1.85],[13,2,1.85]];
  let p = at(-10,side*aisle);
  for (const [u,v,h] of [...route,...route.reverse()]) {
    p = go(p,u,side*v);
    check(p,u,side*v,h);
  }
  assert.equal(go(p,-24,side*aisle).blocked,'建筑边界');
  assert.equal(go(at(-10,side*aisle),-10,0).blocked,'座椅');
  const chair = at(-10,side*5.7);
  assert.equal(chair.blocked,'座椅');
  assert(!go(at(-10,side*aisle),-10,side*5.7,false).blocked);
  assert(!paths.land(chair.x,chair.z,chair.y).blocked);
  const outside = at(-20,side*aisle);
  assert(!outside.indoor && outside.blocked);
}
assert.equal(go(at(7.58,0),10,0).blocked,'建筑边界','walked through the stage apron');
assert.equal(go(at(16,0),28,0).blocked,'建筑边界','walked through the rear screen');
console.log('Auditorium preset, aisles, stage stairs, seats and walls OK');
