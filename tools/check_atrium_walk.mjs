// Node 22.7+ with npm install --no-save --package-lock=false three@0.180.0
// node tools/check_atrium_walk.mjs new.glb [old.glb]
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from '../web/walking.js';

// Decode all GLB geometry. Traversal and collisions don't use texture pixels.
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });

async function load(file) {
  const bytes = await readFile(file);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const { scene } = await new GLTFLoader().parseAsync(buffer, '');
  const paths = new WalkSurface(scene);
  assert(paths.available && paths.bridgeView());
  const { world } = paths.deck;
  const a = new Vector3(-18,0,0).applyMatrix4(world);
  const b = new Vector3(18,0,0).applyMatrix4(world);
  const stop = new Vector3(0,0,8).applyMatrix4(world);
  const mid = new Vector3().applyMatrix4(world);
  assert(!paths.move(a.x,a.z,b.x-a.x,b.z-a.z,true).blocked);
  assert.equal(paths.move(mid.x,mid.z,stop.x-mid.x,stop.z-mid.z,true).blocked, '桥栏');
  return paths;
}

const [file, legacy] = process.argv.slice(2);
assert(file, 'node tools/check_atrium_walk.mjs new.glb [old.glb]');
if (legacy) {
  const old = await load(legacy);
  assert.equal(old.libraryView(), null);
  assert.equal(old.sample(111,-1.7).blocked, '建筑边界');
  assert(!old.sample(111,-1.7,false).blocked);
  console.log('Legacy solid library and bridge OK');
}

const paths = await load(file);
assert(paths.libraryView());
const { world, inverse } = paths.library;
const eye = h => h + 1.65 + world.elements[13];
const xyz = (x,z) => new Vector3(x,0,z).applyMatrix4(world);
const local = p => new Vector3(p.x,p.y,p.z).applyMatrix4(inverse);
const polar = (i,r) => [r*Math.cos(i*Math.PI/80), -r*Math.sin(i*Math.PI/80)];
const at = (x,z,h) => {
  const v = xyz(x,z);
  return paths.sample(v.x,v.z,true,eye(h));
};
function approach(p,x,z,protect = true) {
  const q = xyz(x,z);
  return paths.move(p.x,p.z,q.x-p.x,q.z-p.z,protect,p.y);
}
function blocked(p,x,z) {
  assert(!p.blocked);
  const stop = approach(p,x,z);
  assert(stop.blocked, `walked through barrier at ${x}, ${z}`);
  assert(!approach(p,x,z,false).blocked);
  return local(stop);
}

// Storeys, rise counts and angle indices follow src/yibin_atrium.py.
const scale = 40.2/60.5;
const floors = [.21,7.5*scale+.16,17.5*scale,25*scale,32.5*scale,41.5*scale,50*scale];
const route = [[3,32],[3,6,.21],[-8,6,.21],[...polar(91,9),.21]];
let rises = 0;
for (let i=0; i<41; i++) {
  if (i<10 || (i>=14 && i<24) || (i>=28 && i<38)) rises++;
  const h = floors[0] + rises*(floors[1]-floors[0])/30;
  route.push([...polar(89.5-i,9),h]);
  if (i===19) {
    const tread = at(...polar(89.5-i,9),h);
    for (const r of [5,13]) {
      const p = blocked(tread,...polar(89.5-i,r));
      const radius = Math.hypot(p.x,p.z);
      assert(radius>8.1 && radius<9.9, 'crossed a stair rail');
    }
  }
}
for (let i=49.5; i>=-10.5; i-=2) route.push([...polar(i,11.6),floors[1]]);
for (let i=1; i<floors.length; i++) {
  const h = floors[i], next = floors[i+1];
  for (let j=0; j<=64; j++) route.push([...polar(-10+j*2.5,11.6),h]);
  route.push([11,4.9,h]);
  const rail = blocked(at(11.6,0,h),6,0);
  assert(Math.hypot(rail.x,rail.z)>10.7, 'crossed a gallery rail');
  assert(Math.abs(rail.y-1.65-h)<.002, 'dropped to a lower gallery');
  const edge = xyz(10.46,0);
  const recovered = paths.land(edge.x,edge.z,eye(h));
  assert(Math.abs(recovered.y-eye(h))<.002, 'lost level on re-enabling protection');
  if (!next) break;
  // Single long moves also exercise substepping over all risers of a flight.
  const mid = (h+next)/2;
  route.push([15.5,4.9,h],[15.5,-2.54,mid],[17.3,-2.54,mid],[17.3,4.9,next]);
}
assert(blocked(at(3,17.63,.21),6,17.63).x < 3.45, 'crossed a turnstile');
assert(blocked(at(0,6,.21),0,-2).z > -.8, 'crossed the CDTU display');
assert(blocked(at(3,22,.21),0,29).z < 28, 'crossed a closed door');

let p = at(...route[0],.21);
for (const [x,z,h] of [...route,...route.reverse()]) {
  p = approach(p,x,z);
  const pos = local(p);
  assert(!p.blocked, `blocked going to ${x}, ${z} near ${pos.toArray()}`);
  assert(Math.hypot(pos.x-x,pos.z-z)<.001);
  if (h===undefined) continue;
  assert(Math.abs(p.y-eye(h))<.002, `wrong floor at ${x}, ${z} (${pos.y-1.65} vs ${h})`);
  assert(Math.abs(paths.land(p.x,p.z,p.y).y-p.y)<.002, 'lost level on landing');
}
console.log('Entry, curved flights, six gallery circuits, return stairs to 7F and back, barriers and bridge OK');
