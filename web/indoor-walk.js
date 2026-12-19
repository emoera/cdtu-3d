// Extra interiors in the two campus GLBs. Work in each building's own plan
// (u, v) = glTF (x, -z). Heights in the index are building-relative.
// A floor material on the building itself enables each room.
// Stair runs are within 64 m of the export origin. Five microns cover float32
// rounding of a shared seam without extending a tread over its neighbour.
const RADIUS = .27, HEAD = 1.82, JOINT = .000005;
const CELL = 2;
const key = (u, v) => Math.floor(u / CELL) * 4096 + Math.floor(v / CELL);

// The raked stalls in Changhong rise 22.2 cm plus an 18 mm aisle finish.
export const INDOOR_STEP = .245;

// The corrected hall keeps the original auditorium plan at the southeast
// short end of the building. Its local glTF offset is +29 Z and +2.70 Y.
const HALL_Z = 29, HALL_RISE = 2.70;
function southeastEntrance(obj) {
  // pdi_ch_aisle ends at Z=17.05 in the original GLB and Z=46.05 now.
  if (!obj.geometry.boundingBox) obj.geometry.computeBoundingBox();
  return obj.geometry.boundingBox.max.z > HALL_Z;
}

// Convert legacy glTF positions (including lens targets and fixtures) about
// the original survey centre. The change in yaw is exactly -90 degrees.
export function changhongPoint(room, point) {
  if (!room?.southeastEntrance) return point;
  const [x,y,z] = point, m = room.world.elements;
  return [m[12] - (z + 142.976), m[13] + (y - .134), m[14] + (x - 108.934)];
}

// The two published generations of views 10 and 15, including the original
// stalls camera after collision recovery. Links round positions to millimetres.
const legacyChanghong = [
  [124.0073, 6.534, -145.9903], [124.1273, 6.072, -145.9903],
  [118.4354, 6.072, -149.2414],
  [101.5256, 3.854, -130.2793], [101.5256, 3.874, -130.2793],
];
export function changhongBookmark(room, pose) {
  if (!room?.southeastEntrance ||
      !legacyChanghong.some(p => p.every((n,i) => Math.abs(n-pose[i]) <= .00051))) return pose;
  const yaw = pose[4] - Math.PI / 2;
  return [...changhongPoint(room,pose), pose[3], Math.atan2(Math.sin(yaw),Math.cos(yaw))];
}

function identify(name, material) {
  if (/^ybi_floor_tile(?:_s05)?$/.test(material) && /食堂|S05/.test(name)) return 's05';
  if (material === 'ybi_marble' && /悦彬/.test(name)) return 'lobby';
  if (material === 'ybi_terrazzo_light') {
    if (/活动中心.*西翼/.test(name)) return 'hall';
    if (/弧廊/.test(name)) return 'rotunda';
  }
  if (material === 'pdi_marble_cream' && /图书馆/.test(name)) return 'reading';
  if (material === 'pdi_ch_aisle' && /长虹/.test(name)) return 'changhong';
  if (material === 'pdi_terrazzo' && /东肆/.test(name)) return 'dongsi';
  if (material === 'pdi_stone_light' && /纪念园/.test(name)) return 'memorial';
  if (material === 'pdi_pvc_surround') return 'dome';
  return null;
}

// Only known walking finishes can support a foot. Some serve a second
// purpose (S05's timber furniture, the library counter and the stage desks).
function walkable(id, m, f) {
  const h = f.high;
  if (id === 'reading' || id === 'changhong') {
    if (m === 'pdi_link_stone' || m === 'pdi_link_nosing') return true;
  }
  switch (id) {
    case 's05':
      return /^ybi_floor_tile(?:_s05)?$/.test(m) || (m === 'stone' && h <= .25) ||
        // LOD 0/1 add a 4 mm non-slip strip to each of the three flights.
        (/^ybi_(table_oak|steel|diagrid_steel|gantry_yellow)$/.test(m) &&
          f.minU > -4 && f.maxU < 4 && f.minV >= -4.601 && f.maxV <= 3.801 &&
          f.maxU - f.minU > .9 && f.maxV - f.minV < .4 && h <= 4.71);
    case 'hall':
      return m === 'ybi_terrazzo_light' || (m === 'stone' && h <= .2);
    case 'lobby':
      return h < .23 && /^(stone|concrete|ybi_marble|ybi_bronze)$/.test(m);
    case 'rotunda':
      return m.startsWith('ybi_terrazzo_') || (m === 'stone' && h <= .2) ||
        (m === 'white' && Math.abs(h - 3.672) < .01);
    case 'reading':
      return m === 'pdi_read_tile' || (m === 'pdi_marble_cream' &&
        // The transaction counter is at +2.18 m, in front of the stairs.
        (h < 1.15 || h > 4.7 || f.minV > 1.5)) ||
        (h < 1.15 && /^(pd_granite|pd_plinth|pdi_marble_dark|pdi_marble_vein)$/.test(m));
    case 'changhong':
      return /^(pdi_marble_cream|pdi_ch_aisle|pdi_carpet_dark)$/.test(m) ||
        (m === 'stone' && h <= .91) ||
        // The nosings in detailed models sit 8 mm above the aisle finish.
        (m === 'pdi_stone_plinth' && h < 4.31 && f.maxV-f.minV < .041) ||
        (m === 'pdi_ch_wall' && Math.abs(h - 4.27) < .01) ||
        (m === 'pdi_stage_wood' && Math.abs(h - 2.09) < .01) ||
        (m === 'pdi_ch_marble' && (Math.abs(h - 2.09) < .01 || Math.abs(h - 7.34) < .01));
    case 'dongsi':
      return m === 'pdi_terrazzo' || (h < .24 && /^(stone|concrete)$/.test(m));
    case 'memorial':
      return h <= .57 && /^(paving|pd_plinth|pd_stone|pdi_stone_light|pdi_museum_red|pdi_gallery_oak)$/.test(m);
    case 'dome':
      return /^(pdi_pvc_surround|pdi_pvc_green|pdi_dome_sand)$/.test(m) ||
        (m === 'concrete' && h < .056);
    default:
      return false;
  }
}

function obstacle(m) {
  if (/^pdi_(net_mesh|court_line)$/.test(m)) return '球网';
  if (/^ybi_s05_seat|^ybh_weave|^pdi_ch_(seat|back)|^pdi_(cushion|read_green|read_mesh|read_shell)|^ybi_sofa/.test(m)) return '座椅';
  if (/^ybi_s05_(white|tube)|^ybi_table_oak|^pdi_(read_oak|oak_|booth|pingpong)/.test(m)) return '桌椅';
  if (/^pdi_gallery_/.test(m)) return '展柜';
  return '建筑边界';
}

// Blender's kit.box normally exports two pairs of horizontal triangles,
// followed by the sides. Collapse just verified prisms to a single solid so
// a walker re-enabling collision in the middle of a column cannot stay there.
// Other triangle orders, custom meshes and open sheets use the face path.
function prism(at, i) {
  const a = at(i), b = at(i+1), c = at(i+2), d = at(i+5), top = at(i+6).h;
  if (a.h >= top || a.h !== b.h || a.h !== c.h || a.h !== d.h) return false;
  const same = (p, q, h) => q.h === h && p.u === q.u && p.v === q.v;
  if (!same(a, at(i+3), a.h) || !same(c, at(i+4), a.h) ||
      !same(a, at(i+6), top) || !same(d, at(i+7), top) ||
      !same(c, at(i+8), top) || !same(a, at(i+9), top) ||
      !same(c, at(i+10), top) || !same(b, at(i+11), top)) return false;
  for (let j = 12; j < 36; j++) {
    const q = at(i+j);
    if ((q.h !== a.h && q.h !== top) || !(same(a,q,q.h) || same(b,q,q.h) ||
        same(c,q,q.h) || same(d,q,q.h))) return false;
  }
  return true;
}

// Clip slanted triangles to the current body height before the horizontal
// distance test. A stair handrail can be metres above the ground at one end.
function clip(points, h, above) {
  const out = [];
  let a = points[points.length-1];
  for (const b of points) {
    if ((a.h >= h) !== (b.h >= h)) {
      const t = (h-a.h) / (b.h-a.h);
      out.push({ u: a.u + (b.u-a.u)*t, v: a.v + (b.v-a.v)*t, h });
    }
    if ((b.h >= h) === above) out.push(b);
    a = b;
  }
  return out;
}

function touches(f, u, v, radius, hit, feet, head) {
  if (u < f.minU-radius || u > f.maxU+radius || v < f.minV-radius || v > f.maxV+radius) return false;
  let du, dv;
  if (!f.points) {
    du = u - Math.min(f.maxU, Math.max(f.minU,u));
    dv = v - Math.min(f.maxV, Math.max(f.minV,v));
  } else {
    let pts = f.points;
    if (f.slope && hit) {
      if (f.low < feet) pts = clip(pts, feet, true);
      if (f.high > head) pts = clip(pts, head, false);
    }
    let a = pts[pts.length-1], pos = false, neg = false, best = Infinity;
    for (const b of pts) {
      const x = b.u-a.u, z = b.v-a.v, px = u-a.u, pz = v-a.v;
      const s = x*pz - z*px;
      if (s > 0) pos = true;
      if (s < 0) neg = true;
      const t = Math.min(1,Math.max(0,(px*x+pz*z) / (x*x+z*z || 1)));
      const dx = px-x*t, dz = pz-z*t, d = dx*dx+dz*dz;
      if (d < best) { du=dx; dv=dz; best=d; }
      a = b;
    }
    if (pos !== neg) return true;
  }
  if (du*du+dv*dv > radius*radius) return false;
  if (hit) { hit.u=du; hit.v=dv; }
  return true;
}

class Room {
  constructor(id, obj) {
    this.id = id;
    this.world = obj.matrixWorld.clone();
    this.southeastEntrance = id === 'changhong' && southeastEntrance(obj);
    if (this.southeastEntrance) {
      this.world.multiply(this.world.clone().makeTranslation(0,HALL_RISE,HALL_Z));
    }
    this.inverse = this.world.clone().invert();
    this.base = this.world.elements[13];
    this.cells = new Map();
    this.minU = this.minV = Infinity;
    this.maxU = this.maxV = -Infinity;
  }

  add(obj, material) {
    const { index, attributes: { position } } = obj.geometry;
    const count = index?.count ?? position.count;
    // Keep the same indoor coordinates and material rules for both exports.
    // The lower exterior stairs now start below the auditorium's own datum.
    const dz = this.southeastEntrance ? HALL_Z : 0;
    const dy = this.southeastEntrance ? HALL_RISE : 0;
    const points = Array.from({ length: position.count }, (_, i) => ({
      u: position.getX(i), v: dz-position.getZ(i), h: position.getY(i)-dy,
    }));
    const at = index ? i => points[index.getX(i)] : i => points[i];
    const reason = obstacle(material);
    for (let i = 0; i < count;) {
      const solid = i+36 <= count && prism(at,i);
      const a = at(i), b = at(i+1), c = at(i+2), d = solid ? at(i+5) : a;
      const low = solid ? a.h : Math.min(a.h,b.h,c.h);
      const high = solid ? at(i+6).h : Math.max(a.h,b.h,c.h);
      i += solid ? 36 : 3;
      if (high < .01-dy) continue;
      const axis = solid && ((a.u === b.u && a.v === d.v) || (a.v === b.v && a.u === d.u));
      const f = {
        low, high, minU: Math.min(a.u,b.u,c.u,d.u), maxU: Math.max(a.u,b.u,c.u,d.u),
        minV: Math.min(a.v,b.v,c.v,d.v), maxV: Math.max(a.v,b.v,c.v,d.v),
        points: axis ? null : solid ? [a,b,c,d] : [a,b,c], slope: !solid && high > low, reason,
      };
      const upward = solid || (low === high && (b.u-a.u)*(c.v-a.v) > (b.v-a.v)*(c.u-a.u));
      const finish = walkable(this.id, material, f);
      // When the exporter reorders a box, the vertical riser triangles
      // must not become walls in front of the reachable top surface.
      if (f.slope && finish) continue;
      const floor = upward && finish;
      if (floor) {
        this.minU = Math.min(this.minU, f.minU);
        this.maxU = Math.max(this.maxU, f.maxU);
        this.minV = Math.min(this.minV, f.minV);
        this.maxV = Math.max(this.maxV, f.maxV);
      }
      const margin = floor ? JOINT : RADIUS;
      for (let u=Math.floor((f.minU-margin)/CELL); u<=Math.floor((f.maxU+margin)/CELL); u++) {
        for (let v=Math.floor((f.minV-margin)/CELL); v<=Math.floor((f.maxV+margin)/CELL); v++) {
          const id = u*4096 + v;
          let cell = this.cells.get(id);
          if (!cell) this.cells.set(id,cell = { floors: [], barriers: [] });
          (floor ? cell.floors : cell.barriers).push(f);
        }
      }
    }
  }

  finish() {
    // A wall can be encountered at any height, but only over a real walk
    // surface. Discard roofs, signs and unoccupied cells after the last mesh.
    for (const [id,cell] of this.cells) {
      if (!cell.floors.length) { this.cells.delete(id); continue; }
      cell.floors.sort((a,b) => a.high-b.high);
      cell.barriers = cell.barriers.filter(b =>
        cell.floors.some(f => b.high > f.high+.16 && b.low < f.high+HEAD));
    }
  }

  // Both approaches use the room's collision rules, but the outdoor view
  // should extend past the campus until the visitor crosses the glazing.
  onChanghongSteps({x,z}) {
    if (!this.southeastEntrance) return false;
    const m = this.inverse.elements;
    const u = m[0]*x+m[8]*z+m[12], v = -(m[2]*x+m[10]*z+m[14]);
    return Math.abs(u) <= 19 && Math.abs(v-HALL_Z) >= 48 &&
      v >= this.minV-JOINT && v <= this.maxV+JOINT;
  }

  sample(x, z, protect, feetY) {
    const m = this.inverse.elements;
    const u = m[0]*x+m[8]*z+m[12], v = -(m[2]*x+m[10]*z+m[14]);
    if (u < this.minU-JOINT || u > this.maxU+JOINT || v < this.minV-JOINT || v > this.maxV+JOINT) return null;
    const cell = this.cells.get(key(u,v));
    if (!cell) return null;
    const ceiling = feetY - this.base + INDOOR_STEP;
    let floor = -Infinity;
    for (const f of cell.floors) {
      if (!touches(f,u,v,JOINT)) continue;
      // Without an eye height start at the first usable floor, including
      // top finishes and any solid tiers built directly on that slab.
      // At an overlapping stair nose, settle on the exposed upper tread
      // even when landing from below. move() checks the total rise.
      if (floor === -Infinity || (feetY == null ? f.low < floor+HEAD :
        f.high <= Math.max(ceiling,floor+INDOOR_STEP))) floor = f.high;
    }
    if (floor === -Infinity) return null;
    const hit = { room: this.id, y: floor + this.base, blocked: '' };
    if (!protect) return hit;
    for (const f of cell.floors) {
      if (f.high > floor+INDOOR_STEP && f.low < floor+HEAD && touches(f,u,v,JOINT)) {
        hit.blocked = '建筑边界';
        return hit;
      }
    }
    const feet = floor+.16, head = floor+HEAD;
    for (const f of cell.barriers) {
      if (f.high <= feet || f.low >= head || !touches(f,u,v,RADIUS,hit,feet,head)) continue;
      hit.blocked = f.reason;
      if (hit.u || hit.v) {
        const w = this.world.elements, length = Math.hypot(hit.u,hit.v);
        hit.nx = (w[0]*hit.u-w[8]*hit.v) / length;
        hit.nz = (w[2]*hit.u-w[10]*hit.v) / length;
      }
      break;
    }
    return hit;
  }
}

export class IndoorWalk {
  constructor() {
    this.rooms = new Map();
    this.meshes = new WeakMap();
    this.footings = new WeakMap();
  }

  register(obj, name) {
    const material = obj.material.name ?? '';
    if (!material.startsWith('ybi_') && !material.startsWith('pdi_')) return;
    const id = identify(name, material.replace(/[._]\d+$/, ''));
    if (!id || this.rooms.has(id)) return;
    const room = new Room(id,obj);
    this.rooms.set(id,room);
    // GLTFLoader makes one group of material primitives for the building.
    // The foundation is a sibling of that group under the same survey root.
    this.meshes.set(obj.parent,room);
    if (obj.parent.parent) this.footings.set(obj.parent.parent,id);
  }

  addMesh(obj, material) {
    const room = this.meshes.get(obj.parent);
    if (!room) return false;
    room.add(obj,material);
    return true;
  }

  sample(x,z,protect,feetY) {
    for (const room of this.rooms.values()) {
      const hit = room.sample(x,z,protect,feetY);
      if (hit) return hit;
    }
    return null;
  }
}
