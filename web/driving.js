// Units are metres / seconds. Poses are in the survey frame (east, north, up).
// Both players integrate the same velocity envelope, including the repeated
// stations for an actual standstill. See src/mobility.py for table generation.
const clamp = (x,lo,hi) => Math.max(lo,Math.min(hi,x));
const wrap = (s, length) => s - Math.floor(s / length) * length;

export function atTime(lane, t, out = {}) {
  const a = lane.table;
  const end = a[a.length-1];
  const lap = Math.floor(t / end[1]);
  const phase = t - lap * end[1];
  let i=0, j=a.length-1;
  while (j-i>1) {
    const mid = (i+j) >> 1;
    if (phase < a[mid][1]) j=mid;
    else i=mid;
  }
  const p=a[i], q=a[j];
  const dt = phase-p[1];
  const accel = (q[2]-p[2]) / (q[1]-p[1]);
  const speed = p[2]+accel*dt;
  const ds = dt * .5 * (speed+p[2]);
  const u = clamp(ds / Math.max(q[0]-p[0],1e-8),0,1);
  out.s = p[0]+lap*end[0]+ds;
  out.x = p[3]+u*(q[3]-p[3]);
  out.y = p[4]+u*(q[4]-p[4]);
  out.z = p[5]+u*(q[5]-p[5]);
  out.yaw = p[6]+u*(q[6]-p[6])+lap*(end[6]-a[0][6]);
  out.slope = (p[8]??0)+u*((q[8]??0)-(p[8]??0));
  out.k = p[7]+u*(q[7]-p[7]);
  out.speed = speed;
  out.accel = accel;
  return out;
}

// Index segments rather than their endpoints. A pedestrian at a road edge
// can occupy only that lane, not the return carriageway, flyover or a room.
class Road {
  constructor(lane,specs) {
    this.lane = lane;
    const a=lane.table;
    this.length = a.at(-1)[0];
    this.bike = lane.kind === 'bike';
    this.actors = lane.actors.map(({name,model},i) => {
      const spec=specs[model];
      const wheels = spec.axles.flatMap((axle,j) => (spec.track ? [1,-1] : [0]).map(side => ({
        tag:(j ? 'R' : 'F') + (side ? (side>0?'L':'R'):'C'),
        front:!j, x:side*spec.track*.5, z:-axle, spin:0, turn:0, scale:1,
      })));
      return {name,model,spec,wheels,lane,phase:lane.phases[i],p:{},next:{}};
    });
    this.radius = Math.max(...this.actors.map(a=>a.spec.width*.5))+.61;
    this.grid = new Map();
    for (let i=1; i<a.length; i++) {
      const p=a[i-1], q=a[i];
      if (p[0]===q[0]) continue;
      const lo = k=>Math.floor((Math.min(p[k],q[k])-this.radius)/12);
      const hi = k=>Math.floor((Math.max(p[k],q[k])+this.radius)/12);
      for(let x=lo(3);x<=hi(3);x++) for(let y=lo(4);y<=hi(4);y++) {
        const key=x*16384+y;
        if (!this.grid.has(key)) this.grid.set(key,[]);
        this.grid.get(key).push(i);
      }
    }
  }

  crossing(person) {
    if (!person) return null;
    const x=person.x, y=-person.z;
    const indices = this.grid.get(Math.floor(x/12)*16384+Math.floor(y/12));
    if (!indices) return null;
    let best=this.radius*this.radius, station=null;
    for (const i of indices) {
      const p=this.lane.table[i-1], q=this.lane.table[i];
      const dx=q[3]-p[3], dy=q[4]-p[4];
      const u=clamp(((x-p[3])*dx+(y-p[4])*dy)/(dx*dx+dy*dy),0,1);
      const h=person.y-(p[5]+u*(q[5]-p[5]));
      const d=(x-p[3]-u*dx)**2+(y-p[4]-u*dy)**2;
      if (h<.3 || h>2.85 || d>=best) continue;
      best=d;
      station=p[0]+u*(q[0]-p[0]);
    }
    return station;
  }

  sampleControls(a, dt, ds) {
    const k=a.p.k, track=a.spec.track;
    const lateral = k*a.v*a.v;
    const mix=dt ? 1-Math.exp(-dt*10) : 1;
    a.bank += mix*((track ? -.010*lateral : Math.atan(lateral/9.81))-a.bank);
    a.pitch += mix*((track ? -.0045*clamp(a.accel,-2.4,1.8) : 0)-a.pitch);
    a.braking = a.accel < -.42 || a.v < .06;
    const base = a.spec.axles[1]-a.spec.axles[0];
    for(const w of a.wheels) {
      w.turn = w.front ? Math.atan2(base*k,1-k*w.x) : 0;
      const scale=(1-k*w.x)/Math.cos(w.turn);
      w.spin += ds*(w.scale+scale)*.5/a.spec.radius;
      w.scale=scale;
    }
  }

  reset(time) {
    for(const a of this.actors) {
      a.clock=a.phase+time;
      atTime(this.lane,a.clock,a.p);
      a.v=a.p.speed; a.accel=a.p.accel;
      a.bank=a.pitch=0;
      a.limited=false;
      a.yielding=false;
      for(const w of a.wheels) w.spin=0;
      this.sampleControls(a,0,0);
      // A seek restarts the road clock, not the orientation of the wheel.
      if (time) {
        const start=atTime(this.lane,a.phase);
        for(const w of a.wheels) {
          w.spin=(a.p.s-start.s - w.x*(a.p.yaw-start.yaw))/a.spec.radius;
        }
      }
    }
  }

  step(dt,station) {
    const cars=this.actors, length=this.length;
    const brake=this.bike ? 1.58 : 2.15;
    const accel=this.bike ? .84 : 1.24;
    // Read the same previous state for every driver, including the one at
    // the lap boundary. Preserve their ordering by slowing the local clock.
    for (let i=0; i<cars.length; i++) {
      const a=cars[i], b=cars[(i+1)%cars.length];
      const headway = a===b ? length : wrap(b.p.s-a.p.s,length);
      let free=headway-(a.spec.length+b.spec.length)*.5-(this.bike ? .92 : 1.7);
      let lead=b.v;
      a.yielding=false;
      if (station!==null) {
        const stop=wrap(station-a.p.s,length)-a.spec.length*.5-1.12;
        if (stop<free) { free=stop; lead=0; a.yielding=stop<2+a.v*a.v/(2*brake)+a.v*.9; }
      }
      const safe=Math.max(0,free);
      const maxV=Math.min(Math.sqrt(lead*lead+2*brake*safe),lead+safe*1.55);
      const cap=Math.min(a.v+accel*dt,maxV);
      const distCap=Math.min(safe,(a.v+cap)*.5*dt);
      const next=atTime(this.lane,a.clock+dt,a.next);
      let ds=next.s-a.p.s, advance=dt;
      if (ds>distCap+1e-6) {
        // Invert the integrated road clock. Include intermediate stop rows
        // and never overshoot the available headway even on a stalled frame.
        let lo=0, hi=dt;
        for(let k=0;k<19 && distCap>1e-8;k++) {
          const mid=(lo+hi)*.5;
          if (atTime(this.lane,a.clock+mid,next).s-a.p.s>distCap) hi=mid;
          else lo=mid;
        }
        advance=lo;
        atTime(this.lane,a.clock+lo,next);
        ds=next.s-a.p.s;
      }
      a.limited=advance<dt;
      a.clock+=advance;
      a.nextV=a.limited ? Math.min(cap,next.speed) : next.speed;
      a.nextAccel=(a.nextV-a.v)/dt;
      a.ds=ds;
    }
    for(const a of cars) {
      [a.p,a.next]=[a.next,a.p];
      a.v=a.nextV;
      a.accel=a.nextAccel;
      this.sampleControls(a,dt,a.ds);
    }
  }
}

export class Simulation {
  constructor(plan,start=0) {
    if (plan?.version!==1 || !plan.lanes?.length) throw Error('Invalid campus traffic manifest');
    this.roads=plan.lanes.map(lane=>new Road(lane,plan.specs));
    this.actors=this.roads.flatMap(r=>r.actors);
    this.seek(start);
  }
  seek(seconds=0) {
    this.elapsed=Number.isFinite(seconds)?seconds:0;
    for(const road of this.roads) road.reset(this.elapsed);
  }
  tick(dt,person=null) {
    if (!Number.isFinite(dt) || dt<=0) return;
    const n=Math.ceil(dt*24-1e-10) || 1, step=dt/n;
    for (const road of this.roads) {
      const station=road.crossing(person);
      for (let i=0;i<n;i++) road.step(step,station);
    }
    this.elapsed+=dt;
  }
  // Don't let a single long wheel/Shift input move a visitor through a car.
  // If an older share link lands inside one, always permit moving out.
  blocks(from,to) {
    for(const a of this.actors) {
      const p=a.p, z=from.y-p.z;
      if (z<.25 || z>2.85) continue;
      const dx=to.x-from.x, dz=to.z-from.z;
      const x=from.x-p.x, y=from.z+p.y;
      if (Math.abs(x)>4+Math.abs(dx) || Math.abs(y)>4+Math.abs(dz)) continue;
      const co=Math.cos(p.yaw), si=Math.sin(p.yaw);
      const w=a.spec.width*.5+.27, l=a.spec.length*.5+.29;
      const sx=co*x-si*y, sy=si*x+co*y;
      if (Math.abs(sx)<w && Math.abs(sy)<l) continue;
      let lo=0,hi=1;
      for(const [s,d,r] of [[sx,co*dx-si*dz,w],[sy,si*dx+co*dz,l]]) {
        if (Math.abs(d)<1e-9) {
          if (Math.abs(s)>r) hi=-1;
        } else {
          const a0=(-r-s)/d, a1=(r-s)/d;
          lo=Math.max(lo,Math.min(a0,a1));
          hi=Math.min(hi,Math.max(a0,a1));
        }
      }
      if (lo<=hi) return true;
    }
    return false;
  }
}
