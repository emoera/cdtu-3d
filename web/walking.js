// Walkable elevations and conservative barriers derived from the loaded Yibin
// GLB itself. All triangles use world XZ, with Y up. No independent map needed.
import { Vector3 } from 'three';

const CELL = 12;
const RADIUS = .31;
const STRIDE = .18;
const EYE = 1.65;
const key = (i, j) => i * 4096 + j;
const cell = v => Math.floor(v / CELL);

function nearEdge(x, z, a, b, r) {
  const dx = b.x - a.x, dz = b.z - a.z;
  const t = Math.min(1, Math.max(0, ((x-a.x)*dx + (z-a.z)*dz) / (dx*dx + dz*dz || 1)));
  return (x-a.x-dx*t)**2 + (z-a.z-dz*t)**2 < r*r;
}

export class WalkSurface {
  constructor(source) {
    this.cells = new Map();
    this.footings = 0;
    this.water = false;
    this.deck = null;
    source.updateMatrixWorld(true);
    source.traverse(obj => {
      if (!obj.isMesh) return;
      // Multi-material glTF meshes are split into unnamed or numbered children.
      const name = obj.name + ' ' + obj.parent?.name;
      const material = (obj.material.name || '').replace(/[._]\d+$/, '');
      let type;
      if (/拱桥/.test(name)) {
        // Never include the handrails or arch underside in the walk surface.
        if (material !== 'paving') return;
        type = 'deck';
        const g = obj.geometry;
        if (!g.boundingBox) g.computeBoundingBox();
        this.deck = {
          world: obj.matrixWorld.clone(), inverse: obj.matrixWorld.clone().invert(),
          half: g.boundingBox.max.x, side: g.boundingBox.max.z - .75,
        };
      } else if (/博翠湖.*双池/.test(name) && material === 'water') {
        this.water = true;
        type = 'water';
      } else if (/勒脚/.test(name)) {
        this.footings++;
        type = 'footing';
      } else if (/图书馆/.test(name) && material === 'yb_sand') {
        // Library's west podium extends roughly 23 m beyond its main footing.
        type = 'podium';
      } else if (/体育设施.*S01/.test(name) && material === 'stone') {
        type = 'building';
      } else if (/大学路校门|连廊|弧廊|体育设施.*S02|校徽$/.test(name)) {
        type = 'wall';
      } else if (/草地与市政退界|车行路|石材广场及步道|亲水步道|滨岸|路缘石|亲水圆台|岸台基座/.test(name)) {
        type = 'ground';
      } else return;
      this.addMesh(obj, type);
    });
    this.available = this.footings > 0 && this.water;
  }

  addMesh(obj, type) {
    const { attributes: { position }, index } = obj.geometry;
    const points = Array.from({ length: position.count }, (_, i) =>
      new Vector3().fromBufferAttribute(position, i).applyMatrix4(obj.matrixWorld));
    const point = i => points[index ? index.getX(i) : i];
    // The skirt is inset 30 cm from each wall in tools/build.py.
    const margin = type === 'footing' ? RADIUS + .30 : type === 'ground' || type === 'deck' ? 0 : RADIUS;
    for (let i = 0; i < (index?.count ?? points.length); i += 3) {
      const a = point(i), b = point(i+1), c = point(i+2);
      const det = (b.x-a.x)*(c.z-a.z) - (c.x-a.x)*(b.z-a.z);
      if (type === 'podium' && Math.max(a.y,b.y,c.y) > .50) continue;
      if (type === 'wall') {
        // Leave clear space under elevated corridors and between gate piers.
        if (Math.min(a.y,b.y,c.y) > 1.85 || Math.max(a.y,b.y,c.y) < .44) continue;
      } else if (det > -1e-8) continue; // top faces only in right-handed, Y-up coordinates
      const minX = Math.min(a.x,b.x,c.x)-margin, maxX = Math.max(a.x,b.x,c.x)+margin;
      const minZ = Math.min(a.z,b.z,c.z)-margin, maxZ = Math.max(a.z,b.z,c.z)+margin;
      const tri = { a, b, c, det, type, margin, minX, maxX, minZ, maxZ };
      // Cap cell range at the campus and adjoining streets. The surrounding
      // terrain still uses the original raycast fallback beyond the pavement.
      for (let u = Math.max(-60,cell(minX)); u <= Math.min(60,cell(maxX)); u++) {
        for (let v = Math.max(-60,cell(minZ)); v <= Math.min(60,cell(maxZ)); v++) {
          const id = key(u,v);
          if (!this.cells.has(id)) this.cells.set(id, []);
          this.cells.get(id).push(tri);
        }
      }
    }
  }

  sample(x, z, protect = true) {
    let y = -Infinity, water = false, crossing = false, blocked = '';
    for (const t of this.cells.get(key(cell(x),cell(z))) ?? []) {
      if (x<t.minX || x>t.maxX || z<t.minZ || z>t.maxZ) continue;
      const { a,b,c,det,type,margin } = t;
      const u = ((x-a.x)*(c.z-a.z) - (z-a.z)*(c.x-a.x)) / det;
      const v = ((b.x-a.x)*(z-a.z) - (b.z-a.z)*(x-a.x)) / det;
      const inside = Math.abs(det)>1e-8 && u>=-1e-6 && v>=-1e-6 && u+v<=1.000001;
      if (!inside && !(margin && (nearEdge(x,z,a,b,margin) ||
          nearEdge(x,z,b,c,margin) || nearEdge(x,z,c,a,margin)))) continue;
      if (type === 'ground' || type === 'deck' || type === 'water') {
        if (inside) y = Math.max(y, a.y + u*(b.y-a.y) + v*(c.y-a.y));
        if (type === 'water') water = true;
        if (type === 'deck') crossing = true;
      } else if (protect) blocked = '建筑边界';
    }
    if (protect && !blocked) {
      if (crossing) {
        const local = new Vector3(x,0,z).applyMatrix4(this.deck.inverse);
        if (Math.abs(local.z) > this.deck.side) blocked = '桥栏';
      } else if (water) blocked = '湖岸';
    }
    return { x, z, y: Number.isFinite(y) ? y + EYE : null, blocked, crossing };
  }

  // Re-enabling protection inside a wall or over water should never trap the user.
  land(x,z) {
    const current = this.sample(x,z);
    if (!current.blocked) return current;
    for (let r = .5; r <= 75; r += r < 8 ? .5 : 1) {
      const n = Math.ceil(Math.PI * r * 2);
      for (let i = 0; i < n; i++) {
        const a = i * Math.PI * 2 / n;
        const p = this.sample(x+r*Math.cos(a), z+r*Math.sin(a));
        if (!p.blocked && p.y !== null) return p;
      }
    }
    return null;
  }

  move(x, z, dx, dz, protect) {
    if (!protect) return this.sample(x+dx,z+dz,false);
    // Substep keyboard, touch and wheel motions alike. A fast movement must not
    // jump across a thin wall or a rail, even at a low browser frame rate.
    const n = Math.max(1, Math.ceil(Math.hypot(dx,dz) / STRIDE));
    dx /= n;
    dz /= n;
    let p = this.sample(x,z), reason = '';
    for (let i = 0; i < n; i++) {
      let next = this.sample(p.x+dx,p.z+dz);
      if (next.blocked) {
        reason = next.blocked;
        if (!dx || !dz) break;
        // Allow sliding along a shoreline or wall, never through its corner.
        const alongX = this.sample(p.x+dx,p.z);
        const alongZ = this.sample(p.x,p.z+dz);
        next = alongX.blocked || (!alongZ.blocked && Math.abs(dz)>Math.abs(dx)) ? alongZ : alongX;
        if (next.blocked) break;
      }
      p = next;
    }
    return { ...p, blocked: reason };
  }

  bridgeView() {
    if (!this.deck) return null;
    const { world, half } = this.deck;
    const start = new Vector3(-half-3, 0, 0).applyMatrix4(world);
    start.y = this.sample(start.x,start.z).y ?? EYE;
    const end = new Vector3(half, .32, 0).applyMatrix4(world);
    return ['博翠湖拱桥', start.toArray(), end.toArray(), true];
  }
}
