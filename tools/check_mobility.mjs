// node tools/check_mobility.mjs [path/to/CDTU-Yibin.glb ...]
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {atTime, Simulation} from '../web/driving.js';

function manifest(file) {
  const fd=fs.openSync(file,'r');
  try {
    const header=Buffer.alloc(20);
    fs.readSync(fd,header);
    assert.equal(header.toString('ascii',0,4),'glTF');
    const data=Buffer.alloc(header.readUInt32LE(12));
    fs.readSync(fd,data);
    const doc=JSON.parse(data.toString());
    const plan=doc.scenes[doc.scene??0].extras.cdtuTraffic;
    const nodes=new Set(doc.nodes.map(n=>n.name));
    for (const a of new Simulation(plan).actors) {
      for(const suffix of ['', '_body',...a.wheels.map(w=>'_'+w.tag)]) {
        assert(nodes.has(a.name+suffix),a.name+suffix);
      }
    }
    return plan;
  } finally { fs.closeSync(fd); }
}
const files=process.argv.slice(2);
assert.ok(files.length,'Pass one or more GLB files');
for(const file of files) {
  const plan=manifest(file), sim=new Simulation(plan);
  let leaves=0, checks=0, closest=Infinity, emergency=Infinity, minCruise=Infinity;
  const testSpacing=(r,queued=false) => {
    const list=r.actors;
    for(const [i,a] of list.entries()) {
      ++checks;
      assert(a.v >= -1e-5 && a.v <= a.lane.cruise+.0001);
      assert(Math.abs(a.bank)<.14);
      for (const w of a.wheels) {
        assert(Number.isFinite(w.spin) && Math.abs(w.turn)<.8);
        if(!w.front) assert(w.turn===0);
      }
      if (list.length<2) continue;
      const b=list[(i+1)%list.length];
      const headway=(b.p.s-a.p.s+r.length*3)%r.length;
      const gap=headway-(a.spec.length+b.spec.length)*.5;
      const planar=Math.hypot(b.p.x-a.p.x,b.p.y-a.p.y)-(a.spec.length+b.spec.length)*.5;
      if (queued) closest=Math.min(closest,planar);
      else minCruise=Math.min(minCruise,gap);
      assert(gap>(r.bike?.90:1.67),a.name+' unsafe headway '+gap);
      assert(planar>.40,a.name+' physical overlap '+planar);
    }
  };
  for (const r of sim.roads) {
    const lane=r.lane, a=lane.table, [length,duration]=a.at(-1);
    const seam0=atTime(lane,-.001), seam1=atTime(lane,.001);
    assert(Math.abs(seam1.yaw-seam0.yaw)<.01 && Math.abs(seam1.s-seam0.s)<.05);
    assert(r.actors.length===lane.count && length>50);
    for(const [i,row] of a.entries()) {
      if (i>0 && row[0]===a[i-1][0]) {
        leaves++;
        const standstill=atTime(lane,(a[i-1][1]+row[1])/2);
        assert(standstill.speed===0 && standstill.s===row[0]);
      }
    }
    // Run beyond two joins, including dropped frames and starts from rest.
    let time=0;
    while (time<2*duration) {
      const dt=[1/90,1/24,.15,.23][Math.floor(time*557)%4];
      const k=Math.ceil(dt*24);
      for(let i=0;i<k;i++) r.step(dt/k,null);
      time+=dt;
      testSpacing(r);
      for (const actor of r.actors) {
        const expected=atTime(lane,actor.phase+time);
        assert(Math.abs(actor.p.s-expected.s)<.001,actor.name+' drift '+(actor.p.s-expected.s));
      }
    }
    // Every lane is independently obstructed by a stationary walker for a
    // whole lap. All drivers queue, then all have to clear the original spot.
    r.reset(0);
    const a0=r.actors[0];
    const hit=atTime(lane,a0.phase+9.2);
    const person={x:hit.x,y:hit.z+1.65,z:-hit.y};
    const station=r.crossing(person);
    assert(Number.isFinite(station) && Math.abs(station-hit.s%length)<.03);
    assert.equal(r.crossing({...person,y:person.y+10}),null);
    for (let j=0;j<(duration+40)*24;j++) {
      r.step(1/24,station);
      if(j%6===0) testSpacing(r,true);
      const clearance=Math.hypot(a0.p.x-hit.x,a0.p.y-hit.y)-a0.spec.length/2;
      emergency=Math.min(emergency,clearance);
      assert(clearance>.88,'walker contact '+a0.name);
    }
    assert(r.actors.every(a=>a.v<.002),lane.id+' queue');
    const sn=r.actors.map(a=>a.p.s);
    const x=a0.p.x, y=a0.p.z+1.65, z=-a0.p.y;
    assert(sim.blocks({x:x-5,y,z},{x:x+5,y,z}));
    assert(!sim.blocks({x:x-5,y:y+20,z},{x:x+5,y:y+20,z}));
    for(let j=0;j<24*75;j++) {
      r.step(1/24,null);
      testSpacing(r,true);
    }
    for(const [i,a] of r.actors.entries()) assert(a.p.s-sn[i]>4,a.name+' deadlocked');
  }
  console.log(plan.campus,{actors:sim.actors.length,stops:leaves,checks,
    minNominalGap:minCruise.toFixed(3),queuedCentrelineMargin:closest.toFixed(3),
    walkerMargin:emergency.toFixed(3)});
}
