// Node 22.7+ with three@0.180.0. Geometry tests need no GPU or texture pixels.
// node tools/check_gym_walk.mjs new.glb [previous.glb]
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
assert(file, 'node tools/check_gym_walk.mjs new.glb [previous.glb]');
const paths = await load(file);
assert(paths.theatreView());
const [name, [x,y,z], target, walk] = paths.gymView();
assert.equal(name,'体育馆');
assert(walk && !paths.sample(x,z).blocked);
if (legacy) {
  const old = await load(legacy);
  assert.equal(old.gymView(),null);
  assert.equal(old.sample(x,z).blocked,'建筑边界');
  assert(!old.sample(x,z).indoor);
}

const { world, inverse } = paths.gym;
const point = (u,v) => new Vector3(u,0,-v).applyMatrix4(world);
const local = p => new Vector3(p.x,p.y,p.z).applyMatrix4(inverse);
function go(p,u,v,protect = true) {
  const q = point(u,v);
  return paths.move(p.x,p.z,q.x-p.x,q.z-p.z,protect,p.y);
}
function at(u,v,protect = true) {
  const q = point(u,v);
  return paths.sample(q.x,q.z,protect);
}
function check(p,u,v) {
  const q = point(u,v);
  assert(p.indoor && !p.blocked, `blocked at ${u}, ${v} by ${p.blocked}`);
  assert(Math.hypot(p.x-q.x,p.z-q.z)<.001);
  assert(Math.abs(local(p).y-1.65-5.10)<.002, `wrong elevation at ${u}, ${v}`);
}

// The camera faces local +X. A sustained W crosses all four court columns,
// and S takes exactly the same unobstructed route back to the folded seats.
const start = paths.sample(x,z);
check(start,-23,-2.79);
assert(Math.abs(start.y-y)<.001);
const ahead = new Vector3(...target).sub(new Vector3(x,y,z));
ahead.y = 0;
ahead.setLength(32);
const end = paths.move(x,z,ahead.x,ahead.z,true,y);
check(end,9,-2.79);
check(paths.move(end.x,end.z,-ahead.x,-ahead.z,true,y),-23,-2.79);
assert.equal(go(start,-28,-2.79).blocked,'座椅');
assert.equal(go(end,14,-2.79).blocked,'建筑边界');
assert.equal(at(10.45,-2.79).blocked,'建筑边界');
for (const side of [-1,1]) {
  assert.equal(go(at(3,side*17),3,side*25).blocked,'建筑边界');
  assert.equal(go(at(-23,side*12),-27,side*12).blocked,'座椅');
  assert.equal(go(at(-23,side*20),-27,side*20).blocked,'建筑边界');
}
const outside = at(17,0);
assert(!outside.indoor && outside.blocked==='建筑边界');
for (let i=0;i<4;i++) {
  for (const j of [-1,0,1]) {
    const u = 10.44 - 4.48 - i*7.745;
    const v = j*13.87;
    const net = (i===1 && j>=0) || (i===2 && j<=0) || (i===3 && j===0);
    for (const side of [-1,1]) {
      const p = at(u,v+side*5);
      check(p,u,v+side*5);
      const q = go(p,u,v-side*5);
      if (!net) check(q,u,v-side*5);
      else {
        assert.equal(q.blocked,'球网');
        assert((-local(q).z-v)*side>.3,'passed through net');
        assert.equal(at(u+side*3.39,v).blocked,'球网');
        check(go(p,u,v-side*5,false),u,v-side*5);
      }
    }
  }
}
// Walk around the end of the central net, then re-enable protection
// inside the net and inside the stand. Both recover to the court floor.
let p = at(-1.785,-2);
for (const [u,v] of [[2.5,-2],[2.5,2],[-1.785,2]]) {
  p = go(p,u,v);
  check(p,u,v);
}
for (const q of [at(-1.785,0),at(-25,-2.79)]) {
  assert(q.blocked);
  const free = paths.land(q.x,q.z,q.y);
  assert(free.indoor && !free.blocked && Math.abs(free.y-y)<.001);
}
console.log('Gym preset, 12 courts, 5 nets, folded seats, walls and recovery OK');
