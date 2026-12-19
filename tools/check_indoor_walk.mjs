// Node 22.7+, three@0.180.0. No renderer or GPU required.
// node tools/check_indoor_walk.mjs [outputs/yibin/CDTU-Yibin.glb outputs/pidu/CDTU-Pidu.glb]
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Matrix4, Ray, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from '../web/walking.js';
import { changhongBookmark, changhongPoint } from '../web/indoor-walk.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });
const EYE = 1.65;
let checks = 0, barriers = 0, legacy = 0, motions = 0;
let clearances = 0, guards = 0, maxError = 0, minHead = Infinity;
let minDoorWidth = Infinity, minDoorHeight = Infinity;
const sources = new WeakMap();

async function load(file) {
  const bytes = await readFile(file);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const { scene } = await new GLTFLoader().parseAsync(buffer, '');
  const paths = new WalkSurface(scene);
  sources.set(paths,scene);
  assert(paths.available, 'Campus walk surfaces missing');
  return paths;
}

// Coordinates in the builders' plans. Each triple is [east, north, floor] in
// metres relative to that building. Omit floor only on the outdoor approach.
function plan(paths, id) {
  const room = paths.interiors.rooms.get(id);
  assert(room, 'Missing room ' + id);
  const world = room.world.clone();
  if (id === 'dome') {
    // pidu_sports._Frame bakes this rotation/offset into every vertex.
    world.multiply(new Matrix4().makeRotationY(58.564*Math.PI/180));
    world.multiply(new Matrix4().makeTranslation(-14,0,0));
  }
  const inverse = world.clone().invert();
  const point = ([u,v,h=0]) => new Vector3(u,h+EYE,-v).applyMatrix4(world);
  const local = p => {
    const q = new Vector3(p.x,p.y,p.z).applyMatrix4(inverse);
    return [q.x,-q.z,q.y-EYE];
  };
  const at = pt => {
    const q = point(pt);
    return paths.sample(q.x,q.z,true,pt[2] == null ? undefined : q.y);
  };
  function go(p, to, protect = true) {
    const q = point(to);
    return paths.move(p.x,p.z,q.x-p.x,q.z-p.z,protect,p.y);
  }
  function verify(p, pt) {
    const [x,v,h] = local(p);
    const message = id + ' target ' + pt + ', stopped at ' + [x,v,h].map(n=>n.toFixed(3)) + ' ' + p.blocked;
    assert(!p.blocked && p.y !== null && Math.hypot(x-pt[0],v-pt[1])<.001,message);
    if (pt[2] == null) assert(!p.indoor,message);
    else assert(p.indoor && p.room === id && Math.abs(h-pt[2]) < .002,message);
    const landed = paths.land(p.x,p.z,p.y);
    assert(landed && !landed.blocked && Math.abs(landed.y-p.y) < .001 &&
           Math.hypot(landed.x-p.x,landed.z-p.z) < .001,'Unstable landing, ' + message);
    checks++;
  }
  function route(pts) {
    let p = at(pts[0]);
    verify(p,pts[0]);
    for (const pt of [...pts.slice(1),...pts.slice(0,-1).reverse()]) {
      p = go(p,pt);
      verify(p,pt);
    }
  }
  function stop(from,to,test) {
    const a = at(from);
    verify(a,from);
    const p = go(a,to);
    assert(p.blocked && test(...local(p)),id + ' crossed barrier from ' + from + ' towards ' + to + ', got ' + local(p));
    const free = go(a,to,false);
    assert(!free.blocked && Math.hypot(local(free)[0]-to[0],local(free)[1]-to[1]) < .001);
    // A direct reversal after a collision must move off the obstacle.
    verify(go(p,from),from);
    barriers++;
  }
  function recover(pt, radius = 2.5) {
    const a = at(pt);
    assert(a.blocked || Math.abs(local(a)[2]-pt[2])>.5,id + ' missing blocker at ' + pt);
    const start = point(pt);
    const p = paths.land(start.x,start.z,start.y);
    assert(p && p.room === id && !p.blocked && Math.abs(local(p)[2]-pt[2])<.245 &&
      Math.hypot(start.x-p.x,start.z-p.z)<radius,id + ' failed recovery at ' + pt);
    verify(p,local(p));
  }
  return { at, route, stop, recover, go, local, verify };
}

// #p URLs can outlive the preset they were shared from. All original camera
// positions should still land nearby. Dongsi's densest seating variant puts
// a table on the original view, requiring up to 0.84 m to reach the aisle.
function oldViews(paths, views) {
  for (const [id,x,y,z,expected] of views) {
    const p = paths.land(x,z,y);
    assert(p && !p.blocked && p.room === id && Math.abs(p.y-expected)<.002 &&
      Math.hypot(p.x-x,p.z-z)<(id === 'dongsi' ? .90 : .4),id + ' lost a legacy view');
    legacy++;
  }
}

// Probe the original mesh triangles independently of the walk index.
function roomRays(paths,id,minX,maxX,minV,maxV,minH=0) {
  const r = paths.interiors.rooms.get(id), triangles = [];
  sources.get(paths).traverse(obj => {
    if (!obj.isMesh || paths.interiors.meshes.get(obj.parent) !== r) return;
    const { index, attributes: { position } } = obj.geometry;
    const local = new Matrix4().multiplyMatrices(r.inverse,obj.matrixWorld);
    const points = Array.from({ length: position.count }, (_,i) =>
      new Vector3().fromBufferAttribute(position,i).applyMatrix4(local));
    const at = i => points[index ? index.getX(i) : i];
    for (let i=0; i<(index?.count ?? position.count); i+=3) {
      const a = at(i), b = at(i+1), c = at(i+2);
      const x0 = Math.min(a.x,b.x,c.x), x1 = Math.max(a.x,b.x,c.x);
      const y0 = Math.min(a.y,b.y,c.y), y1 = Math.max(a.y,b.y,c.y);
      const z0 = Math.min(a.z,b.z,c.z), z1 = Math.max(a.z,b.z,c.z);
      if (x1<minX || x0>maxX || z1 < -maxV || z0 > -minV || y1<minH) continue;
      triangles.push({a,b,c,x0,x1,y0,y1,z0,z1,m:obj.material.name});
    }
  });
  const ray = new Ray(), point = new Vector3();
  return function cast(x,v,h,side,up) {
    ray.origin.set(x,h,-v);
    ray.direction.set(side,up,0);
    let distance = Infinity, material;
    for (const t of triangles) {
      if (-v<t.z0 || -v>t.z1 || (side ? h<t.y0 || h>t.y1 : x<t.x0 || x>t.x1)) continue;
      if (ray.intersectTriangle(t.a,t.b,t.c,false,point)) {
        const d = ray.origin.distanceTo(point);
        if (d<distance) { distance=d; material=t.m; }
      }
    }
    return {distance,material};
  };
}

// Each tread is sampled at three depths and three offsets across a 1.40 m
// strip. Outward rays must hit glass or a wall on both sides of the flight.
function stairRays(paths,id,front,turn) {
  const cast = roomRays(paths,id,13.95,17.65,front-1.5,turn+1.8);
  return function check(x,v,h,tread,band=false) {
    for (const dx of [-.70,0,.70]) {
      const down = cast(x+dx,v,h+.08,0,-1), up = cast(x+dx,v,h+.01,0,1);
      assert.equal(down.material === 'pdi_link_nosing',band,id + ' missing or misplaced anti-slip strip');
      const finish = band ? .001 : 0;
      const error = Math.abs(.08-down.distance-finish);
      assert(error<.00001 && Number.isFinite(up.distance) && up.distance+.01-finish>=2.30,
        id + ' at ' + [x+dx,v,h] + ' foot ' + down.material + ' head ' + up.material);
      maxError = Math.max(maxError,error);
      minHead = Math.min(minHead,up.distance+.01-finish);
      clearances++;
    }
    if (!tread) return;
    for (const s of [-1,1]) {
      const side = cast(x,v,h+.76,s,0);
      assert(side.distance>.70 && side.distance<.86 && /^pdi_(plaster_warm|glass_clear)/.test(side.material),
        id + ' missing stair side at ' + [x,v,h,s] + ' ' + side.material);
      guards++;
    }
  };
}

// The open gallery doors have projecting handles. Check the clear opening
// through both pairs of leaves and the lintel at 40 mm intervals.
function galleryDoors(paths) {
  const cast = roomRays(paths,'changhong',-7,7,-15,-12.3,7.40);
  for (const x of [-5.77,5.77]) {
    for (let i=0; i<=40; i++) {
      const v = -14.45+i*.04;
      for (const h of [.30,1.02,1.85]) {
        const a = cast(x,v,7.78+h,-1,0), b = cast(x,v,7.78+h,1,0);
        assert(Math.min(a.distance,b.distance)>.749,'Blocked upper gallery door at ' + [x,v,h]);
        minDoorWidth = Math.min(minDoorWidth,a.distance+b.distance);
      }
      for (const dx of [-.70,0,.70]) {
        const p = cast(x+dx,v,7.86,0,-1), q = cast(x+dx,v,7.86,0,1);
        assert(Math.abs(p.distance-.08)<.00001 && q.distance+.08>2.297,
          'Invalid gallery threshold or lintel at ' + [x+dx,v]);
        minDoorHeight = Math.min(minDoorHeight,q.distance+.08);
      }
    }
  }
  assert(Number.isFinite(minDoorHeight+minDoorWidth),'Missing gallery door geometry');
}

function staircase(paths,id,levels,front,count,approach,exit) {
  const p = plan(paths,id), turn = front+count*.31;
  const check = stairRays(paths,id,front,turn);
  const steps = [...approach], direct = [...approach];
  for (let i=1; i<levels.length; i++) {
    const a = levels[i-1], c = levels[i], rise = (c-a)/(count*2);
    const middle = (a+c)/2;
    const flight = (x,v,h,sign) => {
      for (let k=0; k<count; k++) {
        const y = v + sign*(k+.5)*.31, top = h+(k+1)*rise;
        steps.push([x,y,top]);
        for (const dy of [-.113,0,.113]) check(x,y+dy,top,dy===0,sign*dy<0);
      }
    };
    const stop = pt => { steps.push(pt); direct.push(pt); };
    stop([14.85,front-.82,a]);
    flight(14.85,front,a,1);
    stop([14.85,turn+.84,middle]);
    stop([16.75,turn+.84,middle]);
    check(15.8,turn+.84,middle,false);
    flight(16.75,turn,middle,-1);
    stop([16.75,front-.82,c]);
    check(16.75,front-.82,c,false);
    const y = front+(Math.floor(count/2)+.5)*.31;
    const h = a+(Math.floor(count/2)+1)*rise;
    p.stop([14.85,y,h],[16.75,y],x=>x<15.5);
    p.stop([14.85,y,h],[13,y],x=>x>14);
  }
  p.route([...steps,...exit]);
  p.route(direct);
  for (const dx of [-.43,.43]) {
    p.route(direct.slice(approach.length).map(([x,v,h])=>[x+dx,v,h]));
  }
  p.stop([14.85,front-.82,levels.at(-1)],[14.85,turn],(x,v,h)=>v<front && h>levels.at(-1)-.01);
}

let seed = 812333;
function random() {
  seed = (Math.imul(seed,1664525)+1013904223) >>> 0;
  return seed / 4294967296;
}

// Exercise oblique contacts and awkward corners beyond the surveyed routes.
// Sample a selection of real storeys, then try one long motion from each
// unoccupied point. Reject an invalid end, excess travel, a fall or a trap.
function probe(paths) {
  const levels = {
    s05:[.1,4.7], lobby:[.136], hall:[.14], rotunda:[.12,3.672],
    reading:[1.12,4.798,8.476,12.173,30.562], dongsi:[.12,4.853],
    memorial:[.545], changhong:[.94,4.288,2.09,7.34], dome:[.074],
  };
  for (const [id,r] of paths.interiors.rooms) {
    const floors = levels[id];
    let count = 0;
    for (let i=0; i<5000; i++) {
      const u = r.minU + random()*(r.maxU-r.minU), v = r.minV + random()*(r.maxV-r.minV);
      const h = floors[Math.floor(random()*floors.length)];
      const q = new Vector3(u,h+EYE,-v).applyMatrix4(r.world);
      const a = paths.sample(q.x,q.z,true,q.y);
      if (a.room !== id || a.blocked) continue;
      count++;
      const dx = (random()-.5)*5, dz = (random()-.5)*5, distance = Math.hypot(dx,dz);
      const b = paths.move(a.x,a.z,dx,dz,true,a.y);
      const end = paths.sample(b.x,b.z,true,b.y);
      const moved = Math.hypot(a.x-b.x,a.z-b.z);
      const trace = id + ' ' + [u,v,h,dx,dz];
      assert(!end.blocked && end.y !== null && Math.abs(end.y-b.y)<.001,trace);
      // The steepest sustained flight rises about 0.70 m per metre.
      assert(moved<=distance+.0001 && Math.abs(b.y-a.y)<=.8*distance+.301,trace);
      if (!b.blocked || moved>.0001) continue;
      let clear = false;
      for (let j=0; !clear && j<16; j++) {
        const t = j*Math.PI/8;
        const side = paths.move(a.x,a.z,.08*Math.cos(t),.08*Math.sin(t),true,a.y);
        clear = Math.hypot(a.x-side.x,a.z-side.z)>.005;
      }
      assert(clear,'Trapped at ' + trace);
    }
    assert(count>100,id + ' has few valid starts');
    motions += count;
  }
}

function yibin(paths) {
  assert(paths.bridgeView() && paths.libraryView() && paths.theatreView() && paths.gymView());
  oldViews(paths,[
    ['s05',-249.0125,2.584,7.8758,1.884], ['lobby',-23.9833,2.284,77.0179,1.904],
    ['rotunda',342.8381,1.984,-23.5503,1.904], ['hall',-173.180,1.894,-100.479,1.924],
    ['s05',-251.2411,1.81,9.2074,1.884],
  ]);
  const dining = plan(paths,'s05');
  dining.route([[0,-30],[0,-23,.1],[0,-17,.1],[0,8,4.7],[6.3,8,4.7],[6.3,-19,4.7],
                [-6.3,-19,4.7],[-6.3,8,4.7],[0,8,4.7]]);
  for (const u of [-3.45,0,3.45]) {
    const treads = Array.from({length:26},(_,i)=>[u,-4.6+(i+.5)*8.4/26,.1+(i+1)*4.6/26]);
    dining.route([[u,-5.4,.1],...treads,[u,5.5,4.7]]);
    dining.route([[u,-5.4,.1],[u,5.5,4.7]]);
  }
  dining.stop([7,0,4.7],[0,0],(x,v,h)=>x>5.4 && h>4.69);
  dining.stop([0,0,.1+15*4.6/26],[5,0],x=>x<1.55);
  dining.stop([6,-16.8,.1],[10,-16.8],x=>x<7.5);
  dining.stop([-7,-5,.1],[-14,-5],x=>x>-10.75);
  dining.stop([3,9,.1],[3,14],(x,v)=>v<12);
  dining.recover([8,-16.8,4.7]);
  dining.recover([5.17,0,4.7]);
  // Slide along a rotated pane without either clipping or locking.
  const slide = dining.go(dining.at([2,-20,.1]),[7,-28]);
  const [x,v] = dining.local(slide);
  assert(slide.blocked && x>6.8 && v>-22.2 && v<-21.8,'Diagonal wall slide stalled');

  const hall = plan(paths,'hall');
  hall.route([[5.406,-16],[5.406,-12,.1],[5.406,-9.85,.14],[2.75,-9.85,.14],
              [2.75,-7.8,.14],[-4.25,-7.8,.14],[-4.25,8.35,.14],[7,8.35,.14],[7,-9.85,.14]]);
  hall.stop([-4.25,-6.1,.14],[2.8,-6.1],u=>u<-3.5);
  hall.stop([2.75,0,.14],[7,0],u=>u<3.8);
  hall.stop([-4.25,-7.8,.14],[-4.25,-11],(u,v)=>v>-9.25);
  hall.recover([-3.14,-6.1,.14]);

  const lobby = plan(paths,'lobby');
  lobby.route([[0,-27],[0,-23.75,.04],[0,-23.4,.08],[0,-22.8,.12],[0,-14,.136]]);
  lobby.stop([0,-15,.136],[0,-10],(u,v)=>v<-12.8);
  lobby.stop([3,-14.3,.136],[8,-14.3],u=>u<5.1);

  const rotunda = plan(paths,'rotunda');
  rotunda.route([[0,-13],[0,-9.95,.04],[0,-9.55,.08],[0,-9.15,.12],[0,-3.5,.132]]);
  for (const [radius,h] of [[3.5,.132],[6,3.672]]) {
    rotunda.route(Array.from({length:33},(_,i)=>[radius*Math.cos(i*Math.PI/16),radius*Math.sin(i*Math.PI/16),h]));
  }
  rotunda.stop([0,-3.5,.132],[0,0],(u,v)=>v<-2.4);
  rotunda.stop([6,0,3.672],[0,0],(u,v,h)=>u>4.3 && h>3.67);
  probe(paths);
}

// Both generations of public links must still land in the auditorium.
// Check against the actual room frame and a separately specified survey pose.
function changhongViews(paths) {
  const room = paths.interiors.rooms.get('changhong');
  assert(room,'Missing room changhong');
  const moved = room.southeastEntrance;
  const centre = moved ? [133.9819142281,2.834,-128.3608710981] : [108.934,.134,-142.976];
  const m = room.world.elements;
  assert(Math.hypot(m[12]-centre[0],m[13]-centre[1],m[14]-centre[2]) < .0001);
  assert(Math.abs(Math.atan2(-m[2],m[0])*180/Math.PI - (moved ? 59.737 : 149.737)) < .0001);
  // The first lens looks straight along the left aisle. The second looks
  // straight back down the centreline from the stage.
  for (const [xyz,u,v,h] of [
    [[118.4354,6.072,-149.2414],-5.049,-10.2,5.938], [[108.7592,4.534,-132.658],-5.049,9,4.4],
    [[101.5256,3.874,-130.2793],0,14.7,3.74], [[112.9658,5.604,-149.8858],0,-8,5.47],
  ]) {
    const q = new Vector3(...changhongPoint(room,xyz)).applyMatrix4(room.inverse);
    assert(Math.hypot(q.x-u,q.z+v,q.y-h)<.0001,'Misaligned hall camera or target ' + xyz);
  }
  const links = [];
  for (const [x,y,z,expected] of [
    [124.0073,6.534,-145.9903,6.072], [124.1273,6.072,-145.9903,6.072],
    [118.4354,6.072,-149.2414,6.072],
    [101.5256,3.854,-130.2793,3.874], [101.5256,3.874,-130.2793,3.874],
  ]) {
    for (const xyz of [[x,y,z],[x,y,z].map(v=>Number(v.toFixed(3)))]) {
      const pose = [...xyz,-.145,-2.5];
      const saved = changhongBookmark(room,pose);
      assert.deepEqual(saved.slice(0,3),changhongPoint(room,xyz));
      assert.equal(saved[3],pose[3]);
      assert(Math.abs(saved[4] - (moved ? pose[4]+1.5*Math.PI : pose[4])) < 1e-8);
      assert.deepEqual(changhongBookmark(room,saved),saved,'Repeated hall migration');
      const free = [xyz[0]+.01,...pose.slice(1)];
      assert.deepEqual(changhongBookmark(room,free),free,'Changed a user-selected position');
      links.push(['changhong',...saved.slice(0,3),expected+(moved ? 2.70 : 0)]);
    }
  }
  oldViews(paths,links);
}

function changhongEntrance(paths, theatre) {
  const room = paths.interiors.rooms.get('changhong');
  // The original six steps remain in previously published GLBs.
  if (!room.southeastEntrance) {
    const porch = Array.from({length:6},(_,i)=>[0,-22.25+.35*(i+.5),.15*(i+1)]);
    theatre.route([[0,-25],...porch,[0,-18.15,.9],[0,-14,.94]]);
    return;
  }
  // New stationing in the building frame. Check both edges of every tread
  // against the stone triangles, then walk up and down the full flight.
  const cast = roomRays(paths,'changhong',-.1,.1,-32,-19,-2.70);
  const route = [[0,-33]];
  let front = -61;
  for (let step=1; step<=24; step++) {
    const back = step===24 ? -48 : front+.37+(step===12 ? 1.40 : 0);
    const h = step*.15-2.70;
    for (const v of [front+.02,back-.02]) {
      const foot = cast(0,v+29,h+.08,0,-1);
      assert.equal(foot.material,'stone','Missing entrance step ' + step);
      assert(Math.abs(foot.distance-.08)<.00001,'Wrong rise at entrance step ' + step);
      route.push([0,v+29,h]);
    }
    front = back;
  }
  theatre.route([...route,[0,-18.15,.9],[0,-17.49,.94],[0,-14,.94]]);
  theatre.route([[0,-33],[0,-14,.94]]);
  theatre.stop([3.5,-20.5,.9],[3.5,-18],(u,v) => v < -19);
  for (const s of [-1,1]) {
    theatre.stop([0,-27,-.9],[s*8,-27],u => Math.abs(u) < 7);
  }

  // The independent northwest entrance has six lower steps to its own
  // vestibule. Stationing runs in reverse when approaching from this side.
  const rear = Array.from({length:5},(_,i)=>[0,51.15-(i+.5)*.35+29,.15*(i+1)-2.70]);
  theatre.route([[0,81],...rear,[0,78,-1.8],[0,76,-1.8],[0,71.5,-1.8]]);
  theatre.route([[0,81],[0,71.5,-1.8]]);
  theatre.stop([3.5,78,-1.8],[3.5,76],(u,v) => v > 77);
  theatre.stop([0,71.5,-1.8],[0,69],(u,v) => v > 70.87);
  for (const pt of [...route.slice(1),...rear,[0,78,-1.8]]) {
    assert(room.onChanghongSteps(theatre.at(pt)),'Clipped outdoor view at ' + pt);
  }
  for (const pt of [[0,-18.15,.9],[0,71.5,-1.8]]) {
    assert(!room.onChanghongSteps(theatre.at(pt)),'Misclassified hall vestibule ' + pt);
  }
}

function pidu(paths) {
  changhongViews(paths);
  oldViews(paths,[
    ['reading',146.6394,3.934,78.5604,2.913],
    ['dongsi',-286.9766,2.784,241.485,1.904], ['memorial',222.075,2.584,109.6182,2.329],
    ['dome',-464.3906,3.612,60.9698,1.738], ['reading',122.6747,6.554,66.5845,6.5998],
  ]);
  const reading = plan(paths,'reading');
  const fl = 33.1/9, z2 = 1.12+fl, mid = 1.12+fl/2;
  const entry = Array.from({length:6},(_,i)=>[0,-29.64+(i+.5)*.34,1.1*(i+1)/7]);
  reading.route([[0,-32],...entry,[0,-25,1.1],[0,-14,1.127],[6,-14,1.12],[6,0,1.129],[0,0,1.129]]);
  const low = Array.from({length:12},(_,i)=>[0,1.6+(i+.5)*4.9/12,1.12+(i+1)*fl/24]);
  for (const sign of [-1,1]) {
    const upper = Array.from({length:10},(_,i)=>[sign*(3+(i+.5)*.26),8,mid+(i+1)*fl/20]);
    reading.route([[0,0,1.129],...low,[0,8,mid],...upper,[sign*6.3,8,z2],[sign*6.3,12,z2]]);
  }
  const tile = z2+.018;
  reading.route([[0,0,1.129],[0,8,mid],[6.3,8,z2],[6.3,12,z2],[16.5,12,z2],
                 [16.5,-7,tile],[27,-7,tile],[27,7,tile],[16.5,7,tile],[16.5,0,tile],[27,0,tile]]);
  reading.stop([0,-14,1.127],[0,-7],(u,v)=>v<-11.8);
  reading.stop([16.5,-3.1,tile],[25,-3.1],u=>u<20);
  reading.stop([25,6,tile],[25,10],(u,v)=>v<7.8);
  reading.stop([16.5,0,tile],[0,0],(u,v,h)=>u>14.2 && h>4.79);
  reading.recover([22.192,-3.1,tile]);
  reading.recover([13.96,0,z2]);
  // The directory identifies 2F–7F as public library space. A single rear
  // switchback connects them, leaving the archive and office floors alone.
  const levels = Array.from({length:6},(_,i)=>(i<2 ? 1.12 : 1.14)+(i+1)*fl);
  staircase(paths,'reading',levels,13.4,11,[[6.3,12,z2],[14.85,12,z2]],
    [[17,12,levels.at(-1)],[17,-5,levels.at(-1)]]);
  reading.recover([16.49,16.71,z2]);
  for (let i=2; i<9; i++) {
    const h = (i===2 ? 1.12 : 1.14)+i*fl;
    reading.route([[17,-5,h],[17,5,h]]);
    reading.stop([17,0,h],[10,0],(u,v,z)=>u>14 && Math.abs(h-z)<.01);
  }

  const theatre = plan(paths,'changhong');
  changhongEntrance(paths,theatre);
  for (const sign of [-1,1]) {
    const a = sign*5.049;
    // Two rear approaches, sixteen raked rows, six risers onto each side
    // of the apron, then the narrow passage between wedges and lectern.
    const rear = Array.from({length:19},(_,i)=>[a,-17.05+.25*(i+.5),.94+(i+1)*3.33/19]);
    const aisle = Array.from({length:16},(_,i)=>[a,-10.85+(i+.5)*15.7/16,.958+(15-i)*.222]);
    const stairs = Array.from({length:6},(_,i)=>[sign*7.71,6.05+(i+.5)*.30,.94+1.15*(i+1)/6]);
    theatre.route([[0,-18.15,.9],[a,-18.15,.9],[a,-17.3,.94],...rear,[a,-11,4.27],...aisle,
                   [a,5.7,.94],[sign*7.71,5.7,.94],...stairs,[sign*7.71,7.595,2.09],
                   [sign*5.6,7.595,2.09],[sign*5.6,8.12,2.09],[0,8.12,2.09],[0,14.7,2.09]]);
    theatre.route([[a,-17.3,.94],[a,-10.2,4.288],[a,5.7,.94]]);
    theatre.stop([a,-10.2,4.288],[0,-10.2],u=>Math.abs(u)>4.4);
  }
  theatre.stop([0,5.7,.94],[0,12],(u,v,h)=>v<7.15 && h<1);
  theatre.stop([0,14.7,2.09],[0,19],(u,v)=>v<16);
  theatre.recover([-11.5,-10.2,4.288]);
  staircase(paths,'changhong',[.94,4.36,7.78],-13.56,10,
    [[0,-18.15,.9],[14.85,-18.15,.9]],
    [[16.75,-15,7.78],[5.77,-15,7.78],[5.77,-12.76,7.78],[0,-12.76,7.78],
     [0,-11.52,7.78],[0,-10.68,7.56],[0,-9.84,7.34]]);
  theatre.route([[5.77,-12.76,7.78],[-5.77,-12.76,7.78],[-5.77,-15,7.78],[5.77,-15,7.78]]);
  galleryDoors(paths);
  theatre.stop([0,-9.84,7.34],[0,-7],(x,v,h)=>v<-9.2 && h>7.3);
  theatre.stop([0,-10.68,7.56],[5,-10.68],x=>x<.9);
  theatre.stop([0,-15,7.78],[0,-18],(x,v,h)=>v>-15.65 && h>7.7);
  theatre.recover([16.49,-12.98,.94]);

  const dining = plan(paths,'dongsi');
  const high = .12+14.2/3;
  const treads = Array.from({length:26},(_,i)=>[0,-5.608+(i+.5)*7.708/26,.12+(i+1)*14.2/78]);
  // The footprints of adjacent treads overlap by 4 cm. A low camera in
  // that joint must find the exposed finish on its first landing.
  dining.verify(dining.at([0,-5.303,.12]),[0,-5.303,treads[1][2]]);
  dining.route([[0,-28],[0,-25,.06],[0,-24,.12],[0,-6.4,.12],...treads,[0,4.25,high],
                [6.05,4.25,high],[6.05,-7.1,high],[-6.05,-7.1,high],[-6.05,4.25,high],[0,4.25,high]]);
  dining.route([[0,-8,.12],[0,4.25,high]]);
  dining.stop([6.5,0,high],[0,0],(u,v,h)=>u>5.5 && h>4.85);
  dining.stop([3,16,.12],[3,20],(u,v)=>v<17.7);
  dining.stop([-11.3,-5.8,.12],[-7,-5.8],u=>u<-9.1);

  const memorial = plan(paths,'memorial');
  memorial.route([[4.86,18],[4.86,15.45,.12],[4.86,15.1,.24],[4.86,14.65,.36],
                  [4.86,11,.51],[3.36,4,.555],[3.36,-2,.555],[3.36,-11,.545]]);
  memorial.route([[-4.8,-5.8,.545],[3.36,-5.8,.545],[3.36,-9.15,.545],[1.6,-9.15,.545],[5.1,-9.15,.545]]);
  memorial.stop([-4.8,-5.8,.545],[-4.8,-10],(u,v)=>v>-7.9);
  memorial.stop([0,-2,.555],[0,-7],(u,v)=>v>-4);
  memorial.stop([3.36,-10,.545],[3.36,-15],(u,v)=>v>-12);

  const dome = plan(paths,'dome');
  dome.route([[0,-28],[0,-24,.042],[0,-21,.072],[0,-16,.072],[0,0,.074],[-28,0,.074],[28,0,.074]]);
  for (let i=0; i<6; i++) {
    const x = -31.9+(i+.5)*48.8/6;
    for (const s of [-1,1]) dome.stop([x,s*5,.076],[x,s*14],(u,v)=>v*s<9);
  }
  dome.stop([23.2,3,.072],[23.2,10],(u,v)=>v<7.95);
  dome.stop([33,0,.074],[40,0],u=>u<34.6);
  probe(paths);
}

const [yb='outputs/yibin/CDTU-Yibin.glb', pd='outputs/pidu/CDTU-Pidu.glb'] = process.argv.slice(2);
yibin(await load(yb));
pidu(await load(pd));
console.log('Indoor walk OK, 9 buildings, ' + checks + ' checked landings, ' + barriers +
  ' barrier/reversal checks, ' + legacy + ' legacy poses, ' + motions + ' random moves');
console.log(clearances + ' measured foot and head positions, ' + guards + ' side guards, max height error ' +
  (maxError*1000).toFixed(3) + ' mm, minimum headroom ' + minHead.toFixed(3) + ' m');
console.log('Upper gallery doors, minimum clear width ' + minDoorWidth.toFixed(3) +
  ' m, minimum clear height ' + minDoorHeight.toFixed(3) + ' m');
