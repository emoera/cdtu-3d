// Node 22.7+ with three@0.180.0. No texture pixels or GPU required.
// node tools/check_lake_walk.mjs new.glb [previous.glb]
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Vector3 } from 'three';
import * as THREE from 'three';
import { plankFrame } from '../web/terrain.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from '../web/walking.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });

// An oblique end cuts a partial strip. The sum of the fractional boards
// would not account for that cut. Read the ends of each miter instead.
function checkTimber(scene) {
  const boards = [112,57,47,78,52,77,84];
  const corners = boards.map(() => []);
  scene.traverse(({geometry,material}) => {
    if (material?.name !== 'walk_plank') return;
    const before = geometry.index.array.slice();
    assert(plankFrame(THREE,geometry));
    assert.deepEqual(before,geometry.index.array);
    const { normal,plankFrame: frame } = geometry.attributes;
    for (let k=0; k<frame.count; k++) {
      const step = new Vector3(frame.getZ(k),0,frame.getW(k));
      if (normal.getY(k)<.99) {
        assert.equal(step.lengthSq(),0);
        continue;
      }
      assert(Math.abs(step.length()-.144) < .0015);
      assert(Math.abs(Math.abs(frame.getY(k))-1.28) < .00001);
      step.normalize();
      const j = corners.findIndex((_,i) => {
        const along = route[i+3].clone().sub(route[i+2]).normalize();
        return Math.abs(along.dot(step)) > .99999999;
      });
      assert(j >= 0);
      corners[j].push(frame.getX(k));
    }
  });
  for (const [i,v] of corners.entries()) {
    assert.equal(v.length,4);
    assert(Math.abs(Math.min(...v))<.0001);
    assert(Math.abs(Math.max(...v)-boards[i])<.0001);
  }
}

async function load(file, timber=false) {
  const bytes = await readFile(file);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const { scene } = await new GLTFLoader().parseAsync(buffer, '');
  const paths = new WalkSurface(scene);
  assert(paths.available && paths.bridgeView());
  // The original arch still uses its own local frame and rail limits.
  const bridge = (x,z) => new Vector3(x,0,z).applyMatrix4(paths.deck.world);
  const a = bridge(-18,0), b = bridge(18,0), mid = bridge(0,0), rail = bridge(0,8);
  assert(!paths.move(a.x,a.z,b.x-a.x,b.z-a.z).blocked);
  assert.equal(paths.move(mid.x,mid.z,rail.x-mid.x,rail.z-mid.z).blocked, '桥栏');
  if (timber) checkTimber(scene);
  return paths;
}

const [file, legacy] = process.argv.slice(2);
assert(file, 'node tools/check_lake_walk.mjs new.glb [previous.glb]');
// Survey centres from yibin_lake_walk.PATH, converted to glTF coordinates.
const route = [
  [44.30,58.9696],[48.60,71.80],[49.40,79.30],[56,92.50],
  [51.10,95.95],[53.03,100.24],[45.52,105.36],[47.63,110.28],
  [40.24,115.30],[44.40,125.30],[44.55,129.30],[38.20,137.0567],
].map(([x,y]) => new Vector3(x,0,-y));
if (legacy) {
  const old = await load(legacy);
  const p = old.sample(route[5].x,route[5].z);
  assert(!p.crossing && p.blocked === '湖岸');
}

const paths = await load(file,true);
const at = p => paths.sample(p.x,p.z);
const go = (p,q,protect = true) => paths.move(p.x,p.z,q.x-p.x,q.z-p.z,protect,p.y);
function check(p, q, crossing = true) {
  assert(!p.blocked && p.crossing === crossing, `blocked or missing deck at ${q.x}, ${q.z}: ${p.blocked}`);
  assert(Math.hypot(p.x-q.x,p.z-q.z)<.001);
  assert(Math.abs(p.y-1.65-.134)<.001, `lost deck height at ${q.x}, ${q.z}`);
}

// Start and finish on the existing pavement, walking both joins both ways.
const south = route[0].clone().lerp(route[1],-.07);
const north = route.at(-1).clone().lerp(route.at(-2),-.1);
let p = at(south);
check(p,south,false);
for (const q of [...route,north,...route.toReversed(),south]) {
  p = go(p,q);
  check(p,q,q!==north && q!==south);
}
for (let i=0; i<route.length-1; i++) {
  const a = route[i], b = route[i+1];
  // Check the height between strides too, including the fine plank joints.
  for (let k=1; k<500; k++) {
    const q = a.clone().lerp(b,k/500);
    check(at(q),q);
  }
  if (i<2 || i>=9) continue;
  const mid = a.clone().lerp(b,.5);
  for (const side of [-1,1]) {
    const normal = new Vector3(b.z-a.z,0,a.x-b.x).normalize().multiplyScalar(side);
    const lake = mid.clone().addScaledVector(normal,2.1);
    const stop = go(at(mid),lake);
    assert.equal(stop.blocked,'桥栏');
    const offset = (stop.x-mid.x)*normal.x + (stop.z-mid.z)*normal.z;
    assert(stop.crossing && offset>.6 && offset<.85, 'crossed rail or stopped too early');
    assert.equal(at(lake).blocked,'湖岸');
    const free = go(at(mid),lake,false);
    assert(!free.crossing && !free.blocked && free.y<1);
    const back = paths.land(free.x,free.z,free.y);
    assert(back && !back.blocked && back.y>1.65, 'failed to recover from water');
  }
}
assert.equal(go(at(route[3]),route[5]).blocked,'桥栏','cut through a corner');
console.log('Bocui Lake boardwalk, both approaches, bends, rails, water recovery and arch bridge OK');
