// Node 22+, three@0.180.0. Test the actual animation bindings without a GPU.
// node tools/check_traffic_glb.mjs [--validate] [--source WEB.glb] TRAFFIC.glb ...
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { AnimationMixer, Box3, LoopOnce, Matrix4, Quaternion, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1 });
const fps = 24, duration = 60, end = duration * fps;
const X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0), Z = new Vector3(0, 0, 1);
const rotate = (axis, a) => new Quaternion().setFromAxisAngle(axis, a);
const clamp = (v, min, max) => Math.max(min, Math.min(max, v));

function manifest(bytes) {
  const size = bytes.readUInt32LE(12);
  const doc = JSON.parse(bytes.toString('utf8', 20, size+20));
  return { doc, binary: bytes.subarray(size+28) };
}

// Rebuild states independently from the distance, time and speed columns.
// Time is in seconds. A full lap advances odometry and unwrapped yaw.
function sample(rows, seconds) {
  const last = rows.at(-1);
  const lap = Math.floor(seconds/last[1]), t = seconds - lap*last[1];
  let lo = 0, hi = rows.length - 1;
  while (lo+1 < hi) {
    const i = (lo+hi) >> 1;
    if (rows[i][1] > t) hi = i;
    else lo = i;
  }
  const p = rows[lo], q = rows[hi], dt = t-p[1];
  const accel = (q[2]-p[2])/(q[1]-p[1]), speed = p[2] + accel*dt;
  const ds = dt*(p[2]+speed)/2;
  const frac = clamp(ds/Math.max(q[0]-p[0], 1e-8), 0, 1);
  const at = n => p[n] + (q[n]-p[n])*frac;
  return {
    position: new Vector3(at(3), at(5), -at(4)),
    yaw: at(6) + lap*(last[6]-rows[0][6]), slope: p.length > 8 ? at(8) : 0, bend: at(7),
    s: lap*last[0] + p[0] + ds, accel, speed, lap,
  };
}

function reference(lane, phase, car) {
  const states = Array.from({length:end+1}, (_, i) => sample(lane.table, phase+i/fps));
  for (const p of states) {
    const lateral = p.bend*p.speed**2;
    p.rawBank = car ? -.010*lateral : Math.atan(lateral/9.81);
    p.rawPitch = car ? -.0045*clamp(p.accel, -2.4, 1.8) : 0;
  }
  for (const [i, p] of states.entries()) {
    const smooth = field => [.08,.23,.38,.23,.08].reduce(
      (sum,w,j) => sum + w*states[clamp(i+j-2,0,end)][field], 0);
    p.bank = smooth('rawBank');
    p.pitch = smooth('rawPitch');
  }
  return states;
}

function partSize(node) {
  const inv = node.matrixWorld.clone().invert(), box = new Box3();
  node.traverse(m => {
    if (!m.isMesh) return;
    m.geometry.computeBoundingBox();
    const local = new Matrix4().multiplyMatrices(inv, m.matrixWorld);
    box.union(m.geometry.boundingBox.clone().applyMatrix4(local));
  });
  return box.getSize(new Vector3());
}

function fleet(scene, plan, trackNames) {
  const actors = [], names = new Set();
  const nodes = new Map(scene.children.map(n => [n.name, n]));
  for (const lane of plan.lanes) {
    assert.equal(lane.actors.length, lane.count);
    assert.equal(lane.phases.length, lane.count);
    assert(lane.table.every((row,i) => [8,9].includes(row.length) && row.every(Number.isFinite) &&
           (!i || (row[0]>=lane.table[i-1][0] && row[1]>lane.table[i-1][1]))), lane.id);
    for (const [i, record] of lane.actors.entries()) {
      const spec = plan.specs[record.model], car = lane.kind === 'car';
      const {radius, axles, track} = spec;
      assert.equal(Boolean(track), car);
      const root = nodes.get(record.name);
      assert(root && root.parent === scene, 'Missing actor ' + record.name);
      assert.equal(root.children.length, car ? 5 : 3);
      const part = name => root.children.find(o => o.name === record.name + '_' + name);
      const body = part('body'), size = partSize(body);
      assert(body.position.length() < .0001, body.name);
      // Mirrors and plates overhang the nominal car envelope.
      assert(Math.abs(size.z-spec.length) < .15 && Math.abs(size.y-spec.height) < .25 &&
             size.x > spec.width-.08 && size.x < spec.width+.42, 'Body dimensions ' + body.name);
      names.add(root.name + '.position');
      names.add(root.name + '.quaternion');
      if (car) names.add(body.name + '.quaternion');
      const wheels = [];
      for (const [axle, y] of axles.entries()) {
        for (const [side, label] of car ? [[1,'L'],[-1,'R']] : [[0,'C']]) {
          const x = side*track/2, node = part('FR'[axle]+label);
          const d = partSize(node);
          assert(node.position.distanceTo(new Vector3(x, radius, -y)) < .0001, 'Hub ' + node.name);
          assert(Math.abs(d.y-2*radius) < .002 && Math.abs(d.z-2*radius) < .002 &&
                 d.x > .045 && d.x < .26, 'Wheel dimensions ' + node.name);
          names.add(node.name + '.quaternion');
          wheels.push({node, axle, x, spin:0, previous:null});
        }
      }
      actors.push({root, body, wheels, car, spec, states:reference(lane,lane.phases[i],car)});
    }
  }
  assert.equal(names.size, trackNames.length, 'Duplicate or missing channels');
  assert.deepEqual(new Set(trackNames), names);
  return actors;
}

function checkTracks(clip) {
  assert.equal(clip.duration, duration);
  assert.equal(clip.userData.fps, fps);
  assert.equal(clip.userData.loop, false);
  assert.equal(clip.userData.clampWhenFinished, true);
  for (const track of clip.tracks) {
    const t = track.times;
    assert(t[0]===0 && t.at(-1)===duration && t.length<=end+1 && track.validate(), track.name);
    let prev;
    for (const [i, seconds] of t.entries()) {
      assert((i===0 || seconds>t[i-1]) && Math.abs(seconds*fps-Math.round(seconds*fps))<.0001,
             'Invalid key time ' + track.name);
      if (!track.name.endsWith('.quaternion')) continue;
      const q = new Quaternion().fromArray(track.values, 4*i);
      assert(Math.abs(q.length()-1) < 2e-6 && (!prev || prev.dot(q)>0), 'Rotation seam ' + track.name);
      prev = q;
    }
  }
}

function play(scene, clip, actors) {
  const mixer = new AnimationMixer(scene);
  const action = mixer.clipAction(clip).setLoop(LoopOnce, 1);
  action.clampWhenFinished = true;
  action.play();
  let positionError=0, angleError=0, maxSlope=0;
  let yawWraps=0, lapSeams=0, wheelWraps=0, stoppedFrames=0;
  function pose(node, expected) {
    assert(node.scale.distanceTo(new Vector3(1,1,1)) < 1e-6, 'Scale ' + node.name);
    assert(Math.abs(node.quaternion.length()-1) < 2e-6, 'Quaternion norm ' + node.name);
    const error = node.quaternion.clone().normalize().angleTo(expected.normalize());
    assert(error < .0002, node.name + ' angle ' + error + ' at ' + action.time);
    angleError = Math.max(angleError, error);
  }
  // Check the unplayed rest state as well as every displayed frame and the
  // inclusive endpoint. One additional update must leave the last pose intact.
  for (let frame=-1; frame<=end+1; frame++) {
    if (frame>=0) mixer.update(frame > end ? .5 : frame/fps - mixer.time);
    const i = clamp(frame,0,end);
    for (const actor of actors) {
      const {root,body,wheels,spec,states,car} = actor;
      const p=states[i], prev=states[i-1];
      const err = root.position.distanceTo(p.position);
      assert(err < .0003, root.name + ' displacement ' + err + ' at ' + i);
      positionError = Math.max(positionError, err);
      maxSlope = Math.max(maxSlope, Math.abs(p.slope));
      const yaw = rotate(Y,p.yaw).multiply(rotate(X,p.slope));
      pose(root, car ? yaw : yaw.multiply(rotate(Z,-p.bank)));
      pose(body, car ? rotate(Z,-p.bank).multiply(rotate(X,p.pitch)) : new Quaternion());
      const moved = frame > 0 && frame <= end;
      const ds = moved ? p.s-prev.s : 0;
      if (moved) {
        const step = p.position.clone().sub(prev.position);
        assert(ds>=-.00002 && Math.abs(step.length()-ds)<.003, 'Route jump ' + root.name);
        if (ds > .004) {
          const forward = Z.clone().applyQuaternion(root.quaternion);
          assert(step.normalize().dot(forward)>.98, 'Reversed heading ' + root.name);
        }
        if (prev.lap !== p.lap) lapSeams++;
        if (Math.abs(Math.atan2(Math.sin(p.yaw),Math.cos(p.yaw))-
                     Math.atan2(Math.sin(prev.yaw),Math.cos(prev.yaw))) > Math.PI) yawWraps++;
        if (p.speed===0 && prev.speed===0) stoppedFrames++;
      }
      for (const wheel of wheels) {
        const {node, x, axle} = wheel;
        const k = p.bend, base = spec.axles[1]-spec.axles[0];
        const turn = axle ? 0 : Math.atan2(base*k,1-x*k);
        const scale = (1-x*k)/Math.cos(turn);
        const increment = moved ? ds*(wheel.scale+scale)/(2*spec.radius) : 0;
        wheel.spin += increment;
        wheel.scale = scale;
        const steering = rotate(Y, turn);
        pose(node, steering.clone().multiply(rotate(X,wheel.spin)));
        // Remove the steering, measure signed roll between real player poses
        // and catch a backwards turn even across an Euler +/-pi boundary.
        const roll = steering.invert().multiply(node.quaternion);
        if (wheel.previous) {
          const dq = wheel.previous.invert().multiply(roll);
          const delta = 2*Math.atan2(dq.x,dq.w);
          assert(delta>=-.0003 && delta<Math.PI && Math.abs(delta-increment)<.0003,
                 'Tyre reversal or alias ' + node.name + ' at ' + i);
          if (roll.w*wheel.prevW<0) wheelWraps++;
        }
        wheel.previous=roll;
        wheel.prevW=roll.w;
      }
    }
  }
  assert(action.paused && action.time===duration, 'Clip did not hold the final pose');
  assert(lapSeams && yawWraps && wheelWraps && stoppedFrames, 'Missing lap, yaw, wheel or stop coverage');
  return {actors:actors.length, frames:end+1, tracks:clip.tracks.length, lapSeams, yawWraps, wheelWraps,
          stoppedFrames, maxSlopeRad:+maxSlope.toFixed(7),
          maxPositionMm:+(positionError*1000).toFixed(4), maxAngleRad:+angleError.toFixed(7)};
}

async function check(file, source, validate) {
  const bytes = await readFile(file);
  const {doc,binary} = manifest(bytes);
  assert.equal(doc.animations.length,1);
  assert(doc.animations[0].samplers.every(s => s.interpolation==='LINEAR'));
  if (source) {
    const original = manifest(await readFile(source));
    for (const key of ['asset','scene','scenes','meshes','materials','textures','images','samplers']) {
      assert.deepEqual(doc[key],original.doc[key], 'Original ' + key + ' changed');
    }
    for (const key of ['accessors','bufferViews']) {
      assert.deepEqual(doc[key].slice(0,original.doc[key].length),original.doc[key]);
    }
    assert.equal(doc.nodes.length,original.doc.nodes.length);
    for (const [i,node] of original.doc.nodes.entries()) {
      if (node.name?.startsWith('Trip_')) {
        assert.equal(doc.nodes[i].mesh,node.mesh);
        assert.deepEqual(doc.nodes[i].children,node.children);
      } else assert.deepEqual(doc.nodes[i],node);
    }
    assert(binary.subarray(0,original.binary.length).equals(original.binary), 'Original BIN data changed');
  }
  if (validate) {
    const validator = await import('gltf-validator');
    const report = await validator.validateBytes(bytes, {format:'glb'});
    assert.equal(report.issues.numErrors+report.issues.numWarnings, 0,
                 JSON.stringify(report.issues.messages.slice(0,5)));
  }
  const buffer = bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
  const {scene,animations} = await new GLTFLoader().parseAsync(buffer,'');
  const plan=scene.userData.cdtuTraffic;
  assert(plan?.lanes?.length && plan.specs);
  scene.updateMatrixWorld();
  checkTracks(animations[0]);
  const actors = fleet(scene,plan,animations[0].tracks.map(t=>t.name));
  console.log(file,JSON.stringify(play(scene,animations[0],actors)));
}

const args=process.argv.slice(2);
const validate=args.includes('--validate');
if (validate) args.splice(args.indexOf('--validate'),1);
const source=args.includes('--source') ? args.splice(args.indexOf('--source'),2)[1] : undefined;
assert(args.length && (!source || args.length===1),
       'Usage: node tools/check_traffic_glb.mjs [--validate] [--source WEB.glb] TRAFFIC.glb ...');
for (const file of args) await check(file,source,validate);
