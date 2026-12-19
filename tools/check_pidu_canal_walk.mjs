// Node 22.7+ and three@0.180.0. Uses the viewer's own walk geometry, without a GPU.
// node tools/check_pidu_canal_walk.mjs outputs/pidu/CDTU-Pidu.glb
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from '../web/walking.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });

const filename = process.argv[2] ?? 'outputs/pidu/CDTU-Pidu.glb';
const bytes = await readFile(filename);
const { scene } = await new GLTFLoader().parseAsync(
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), ''
);
const walk = new WalkSurface(scene);
const plan = JSON.parse(await readFile(new URL('../data/pidu/site.json', import.meta.url), 'utf8'));
const { canal_start: start, canal_end: end } = plan.axis;
const yaw = plan.yaw * Math.PI / 180;
const c = Math.cos(yaw), s = Math.sin(yaw), [x0, y0] = plan.origin;
const point = (u, v) => [x0 + c*u - s*v, -y0 - s*u - c*v];
const sample = (u, v) => walk.sample(...point(u, v));
const crossings = Array.from({length: 4}, (_, i) => start + (i+1)*(end-start)/5);
let traversals = 0, water = 0, barriers = 0, slabs = 0, stops = 0;

function traverse(from, to, transform = point) {
  const [x, z] = transform(...from), [tx, tz] = transform(...to);
  const q = walk.move(x, z, tx-x, tz-z);
  assert(!q.blocked && Math.hypot(q.x-tx, q.z-tz) < .001, `Blocked path ${from} to ${to}`);
  traversals++;
}

function checkWater(u, v) {
  const q = sample(u, v);
  assert(q.blocked === '湖岸' && !q.crossing, `Unprotected water at ${u}, ${v}`);
  water++;
}

for (const side of [-1, 1]) {
  traverse([side*4.18, start+2], [side*4.18, end-2]);
  // A long input between crossings must stop on the promenade side of
  // the water. Lateral sliding along the oblique stone edging is fine.
  for (let i=0; i<5; i++) {
    const v = start + (i+.5)*(end-start)/5;
    const [x, z] = point(side*4.08, v), [tx, tz] = point(side*8.85, v);
    const q = walk.move(x, z, tx-x, tz-z);
    const u = c*(q.x-x0) - s*(q.z+y0);
    assert(q.blocked === '湖岸' && Math.abs(u) < 4.845, `Walked through water at ${v}`);
    stops++;
  }
  for (const y of crossings) {
    for (const delta of [-.62, .62]) {
      const v = y + delta;
      const inner = [side*4.1, v], outer = [side*8.95, v];
      traverse(inner, outer);
      traverse(outer, inner);
      for (const [u, height] of [[5.55, .37], [7.57, .295]]) {
        const q = sample(side*u, v);
        assert(!q.blocked && q.crossing && Math.abs(q.y-1.65-height) < .002,
               `Incorrect step or landing at ${side*u}, ${v}`);
      }
      slabs++;
    }
    // Water is exposed between the two blocks, and outside their ends.
    for (const dv of [-1.04, -.18, 0, .18, 1.04]) checkWater(side*5.55, y+dv);
  }
  for (let v=start+.4; v<end-.4; v+=.125) {
    if (crossings.some(y => Math.abs(Math.abs(v-y)-.62) < .40)) continue;
    for (const u of [5.03, 5.55, 6.07]) checkWater(side*u, v);
  }
  for (let u=6.85; u<15.19; u+=.125) checkWater(side*u, start+.95);
  for (let v=start+3; v<end-1.7; v+=.30) {
    if (crossings.some(y => Math.abs(v-y) < 2.06)) continue;
    for (const u of [7.075, 7.50, 7.912]) {
      assert(sample(side*u, v).blocked, `Missing hedge at ${side*u}, ${v}`);
      barriers++;
    }
  }
}
// On the entry apron the bollards flank a clear central area. The two
// traffic lanes lie between the rows of spheres and the white guardrails.
const gate = plan.axis.gate_y;
const canalTraversals = traversals;
let spheres = 0;
for (const side of [-1, 1]) {
  for (const offset of [7.45, 8.52, 9.50]) {
    const a = [side*offset, gate-16], b = [side*offset, gate+6];
    traverse(a,b);
    traverse(b,a);
  }
  for (let i=0; i<8; i++) {
    const p = sample(side*(6.37+.024*i),gate-4.65-1.25*i);
    assert(p.blocked, 'Stone sphere missing');
    spheres++;
  }
  assert(sample(side*10.54, gate-4.5).blocked, 'Missing gate railing');
}
assert(sample(0,gate-3.48).blocked, 'Gate planting missing');
traverse([0, gate-17], [0, gate-5.2]);

// Changhong Hall faces the southeast road. Check from the asphalt across
// the kerb to the landing, and along both paths outside the stair rails.
const gateTraversals = traversals - canalTraversals;
const hall = plan.buildings.find(b => b.id === '770603785');
const [x, y, heading] = hall.pose, angle = heading * Math.PI / 180;
const ca = Math.cos(angle), sa = Math.sin(angle), depth = hall.size[1]/2;
const entrance = side => (u, v) => [x + ca*u + side*sa*(depth+v), -y - sa*u + side*ca*(depth+v)];
function checkLanding(side, u, road, kerb, end) {
  const hallPoint = entrance(side);
  traverse([u,road], [u,end], hallPoint);
  traverse([u,end], [u,road], hallPoint);
  for (let v=end; v<kerb; v+=.1) {
    const q = walk.sample(...hallPoint(u,v));
    assert(!q.blocked && Math.abs(q.y-1.65-.134) < .002, `Gap in hall paving at ${u}, ${side*v}`);
  }
}
for (const u of [-8.35, -6.3, -3, 0, 3, 6.3, 8.35]) {
  checkLanding(1, u, 31.3, 30.5, Math.abs(u) > 8 ? 1.95 : 13.35);
}
for (const u of [-9.85, -5, 0, 5, 9.85]) checkLanding(-1, u, 12, 11.4, 3.4);
const hallTraversals = traversals - canalTraversals - gateTraversals;

// The indoor check already follows the centreline through both doors.
// Test the full outdoor approach on five lines across each flight.
for (const [side, road, bottom, top, rises] of [[1,31.3,13.15,1.9,24], [-1,12,3.35,.85,6]]) {
  const hallPoint = entrance(side);
  for (const u of [-6.3, -3, 0, 3, 6.3]) {
    let step = 0;
    for (let v=bottom; v>top; v-=.025) {
      const q = walk.sample(...hallPoint(u,v));
      const height = q.y-1.65-.134;
      const next = Math.round(height/.15);
      assert(!q.blocked && Math.abs(height-next*.15) < .002 && (next===step || next===step+1),
             `Uneven or blocked hall step at ${u}, ${side*v}`);
      step = next;
    }
    assert.equal(step, rises);
    traverse([u,road], [u,top], hallPoint);
    traverse([u,top], [u,road], hallPoint);
  }
}
console.log({ slabs, canalTraversals, water, stops, barriers, spheres,
              gateTraversals, hallTraversals,
              stairTraversals: traversals-canalTraversals-gateTraversals-hallTraversals });
