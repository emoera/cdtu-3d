// Walkable elevations and conservative barriers derived from the loaded campus
// GLB itself. All triangles use world XZ, with Y up. No independent map needed.
import { Matrix4, Vector3 } from 'three';
import { IndoorWalk, INDOOR_STEP } from './indoor-walk.js?v=66e2616c47caad52';

const CELL = 12;
const RADIUS = .31;
const STRIDE = .18;
const EYE = 1.65;
const STEP = .20; // Stage treads rise 18 cm. A stride spans at most one.
const ROOM_CELL = 2; // Keep indoor geometry out of the coarser outdoor grid.
const SEAT_FACE = [0,1,2,0,2,3];
const GALLERY = 19.8 + RADIUS; // Outer edge of the upper slabs in yibin_atrium.py.
const outside = (a,b,c) => Math.min(a,b,c)>GALLERY || Math.max(a,b,c)< -GALLERY;
const key = (i, j) => i * 4096 + j;
const cell = (v, size = CELL) => Math.floor(v / size);

function nearEdge(x, z, a, b, r) {
  const dx = b.x - a.x, dz = b.z - a.z;
  const t = Math.min(1, Math.max(0, ((x-a.x)*dx + (z-a.z)*dz) / (dx*dx + dz*dz || 1)));
  return (x-a.x-dx*t)**2 + (z-a.z-dz*t)**2 < r*r;
}

// Vertical faces can still block the walker at their edges. For sloping
// surfaces, return the height at the point, including a narrow edge margin.
function contact(t, x, z) {
  if (x<t.minX || x>t.maxX || z<t.minZ || z>t.maxZ) return null;
  const { a,b,c,det,margin } = t;
  const u = ((x-a.x)*(c.z-a.z) - (z-a.z)*(c.x-a.x)) / det;
  const v = ((b.x-a.x)*(z-a.z) - (b.z-a.z)*(x-a.x)) / det;
  const inside = Math.abs(det)>1e-8 && u>=-1e-6 && v>=-1e-6 && u+v<=1.000001;
  if (!inside && !(margin && (nearEdge(x,z,a,b,margin) ||
      nearEdge(x,z,b,c,margin) || nearEdge(x,z,c,a,margin)))) return null;
  return { inside, y: Math.abs(det)>1e-8 ? a.y + u*(b.y-a.y) + v*(c.y-a.y) : null };
}

export class WalkSurface {
  constructor(source) {
    this.cells = new Map();
    this.footings = 0;
    this.water = false;
    this.deck = null;
    this.library = null;
    this.theatre = null;
    this.gym = null;
    this.interiors = new IndoorWalk();
    source.updateMatrixWorld(true);
    // Open a building's footing only when its own interior floor is present.
    // Older models with a solid core keep the original conservative boundary.
    source.traverse(obj => {
      if (!obj.isMesh) return;
      const name = obj.name + ' ' + obj.parent?.name;
      this.interiors.register(obj,name);
      if (!this.theatre && /大礼堂.*观众席地坪/.test(name) && /^theatre_carpet(?:[._]\d+)?$/.test(obj.material.name)) {
        const world = obj.matrixWorld.clone();
        this.theatre = { world, inverse: world.clone().invert(), cells: new Map() };
      }
      if (!this.gym && /体育设施.*S01/.test(name) && /^s01_ramp(?:[._]\d+)?$/.test(obj.material.name)) {
        // yibin_sports._Frame bakes the S01 survey bearing into its vertices.
        const world = obj.matrixWorld.clone().multiply(new Matrix4().makeRotationY(-43.5*Math.PI/180));
        if (!obj.geometry.boundingBox) obj.geometry.computeBoundingBox();
        const base = world.elements[13] + obj.geometry.boundingBox.max.y;
        this.gym = { world, inverse: world.clone().invert(), cells: new Map(), base };
      }
      if (this.library || !/图书馆/.test(name) || !/^lib_grey(?:[._]\d+)?$/.test(obj.material.name)) return;
      const world = obj.matrixWorld.clone();
      this.library = {
        world, inverse: world.clone().invert(), cells: new Map(), base: Infinity,
      };
    });
    source.traverse(obj => {
      if (!obj.isMesh) return;
      // Multi-material glTF meshes are split into unnamed or numbered children.
      const name = obj.name + ' ' + obj.parent?.name;
      const material = (obj.material.name || '').replace(/[._]\d+$/, '');
      if (this.interiors.addMesh(obj,material)) return;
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
      } else if (/玉带桥/.test(name)) {
        // Pidu's widened 2-lane asphalt Yudai Bridge, pedestrian footbridges,
        // wooded lake island, Huxin Pavilion islet and Z-shaped Memorial boardwalk.
        if (material === 'paving' || material === 'asphalt' || material === 'stone' || material === 'grass') type = 'boardwalk';
        else if (material === 'white') type = 'rail';
        else return;
      } else if (/主轴礼仪/.test(name)) {
        // Pidu's inverted ceremonial axis: central granite promenade, twin
        // turquoise fountain canals and oval turnaround shrub bed.
        if (material === 'paving') type = 'ground';
        else if (material === 'pd_canal_tile') type = 'water';
        else if (material === 'pd_crossing') type = 'boardwalk';
        else if (material === 'pd_hedge_green' || material === 'pd_purple_shrub') type = 'wall';
        else return;
      } else if (/折形栈道/.test(name)) {
        // The continuous handrail follows every bend. Ignore the piles and
        // exposed frame below the planks, even where they project over water.
        if (material === 'walk_cap') type = 'rail';
        else if (material === 'walk_plank' || material === 'paving') type = 'boardwalk';
        else return;
      } else if (/博翠湖.*双池|九洲湖|周边水系|湖面|水体|荷塘|水景/.test(name) && material === 'water') {
        this.water = true;
        type = 'water';
      } else if (this.library && /图书馆/.test(name) && !/屋面|校园生活/.test(name)) {
        if (/勒脚/.test(name)) {
          this.footings++;
          type = 'library';
        } else {
          // The same stone occurs on both the podium and the stairwell walls.
          if (material === 'yb_sand') this.addMesh(obj, 'library');
          type = /^(lib_grey|lib_white|lib_step)$/.test(material) ? 'floor' : 'room';
        }
      } else if (this.theatre && /礼堂/.test(name)) {
        if (/^(theatre_carpet|theatre_aisle|stage_maple)$/.test(material)) type = 'floor';
        else if (/^yb_seat_/.test(material)) type = 'seat';
        else if (/声学侧墙|台口与侧幕/.test(name)) type = 'room';
        else return;
        this.addMesh(obj, type, this.theatre);
        return;
      } else if (/勒脚/.test(name)) {
        this.footings++;
        type = this.theatre && /学生活动中心.*勒脚/.test(name) && !/西翼/.test(name) ? 'theatre' : 'footing';
      } else if (/图书馆/.test(name) && material === 'yb_sand') {
        // Library's west podium extends roughly 23 m beyond its main footing.
        type = 'podium';
      } else if (/体育设施.*S01/.test(name)) {
        // The stone primitive includes both the solid ground-level plinth
        // and the two stairs beside the retractable stand.
        if (material === 'stone') this.addMesh(obj, 'building');
        if (this.gym) {
          if (material === 's01_ramp') type = 'floor';
          else if (/^(concrete|ys_gym_shell|ys_gym_trim)$/.test(material)) type = 'seat';
          else if (/^(stone|white|glass_ys_hall|s01_(wall|rubber|door|frame|pale|post))$/.test(material)) type = 'room';
          else return;
          this.addMesh(obj, type, this.gym);
        }
        return;
      } else if (/陈毅纪念园/.test(name)) {
        if (material === 'paving') type = 'ground';
        else if (material === 'pd_greybrick' || material === 'pd_plinth') type = 'wall';
        else return;
      } else if (/大学路校门|连廊|弧廊|体育设施.*S02|校徽$|中信大道.*校门|校训景墙|校名石/.test(name)) {
        type = 'wall';
      } else if (/草地与市政退界|草地与校园绿地|车行道?路|石材广场[及与]步道|亲水步道|滨岸|路缘石|亲水圆台|岸台基座|主轴草坪|郫都城区.*(?:底板|市政路网)/.test(name)) {
        type = 'ground';
      } else return;
      this.addMesh(obj, type);
    });
    for (const room of this.interiors.rooms.values()) room.finish();
    this.available = this.footings > 0 && this.water;
  }

  addMesh(obj, type, interior = this.library) {
    const { attributes: { position }, index } = obj.geometry;
    // Use the footprints of the linked chairs and armrests. Avoid expanding
    // thousands of repeated upholstery and hardware meshes into triangles.
    // Gym benches already form continuous rows in a single mesh.
    const seat = type === 'seat' && interior === this.theatre;
    let points;
    if (seat) {
      if (!obj.geometry.boundingBox) obj.geometry.computeBoundingBox();
      const { min, max } = obj.geometry.boundingBox;
      points = [[min.x,min.z],[min.x,max.z],[max.x,max.z],[max.x,min.z]]
        .map(([x,z]) => new Vector3(x,max.y,z).applyMatrix4(obj.matrixWorld));
    } else {
      points = Array.from({ length: position.count }, (_, i) =>
        new Vector3().fromBufferAttribute(position, i).applyMatrix4(obj.matrixWorld));
    }
    const vertex = i => seat ? SEAT_FACE[i] : index ? index.getX(i) : i;
    const count = seat ? SEAT_FACE.length : index?.count ?? points.length;
    const indoor = type === 'seat' || type === 'floor' || type === 'room';
    const material = obj.material.name?.replace(/[._]\d+$/, '');
    const cells = indoor ? interior.cells : this.cells;
    const size = indoor ? ROOM_CELL : CELL;
    const limit = cell(720,size);
    // The skirt is inset 30 cm. Cover narrow joints between tiles or planks.
    const owner = type === 'footing' && this.interiors.footings.get(obj.parent);
    const margin = owner ? 0 : type === 'footing' || type === 'theatre' ? RADIUS + .30 :
      type === 'floor' || type === 'boardwalk' ? .004 :
      type === 'ground' || type === 'deck' ? 0 : RADIUS;
    for (let i = 0; i < count; i += 3) {
      const p = vertex(i), q = vertex(i+1), r = vertex(i+2);
      const a = points[p], b = points[q], c = points[r];
      const det = (b.x-a.x)*(c.z-a.z) - (c.x-a.x)*(b.z-a.z);
      const minY = Math.min(a.y,b.y,c.y), maxY = Math.max(a.y,b.y,c.y);
      if ((type === 'podium' || type === 'library') && maxY > .50) continue;
      let kind = type;
      if (indoor && interior === this.gym && type !== 'floor') {
        const h = this.gym.base;
        // The web export keeps just the top tape of each net. The same
        // pale material also covers the full-height inclined columns.
        if (maxY<h+.10 || minY>h+(type === 'seat' ? 2.21 : 1.85)) continue;
        if (material === 's01_post' || (material === 's01_pale' && minY>h+1.4)) kind = 'net';
      }
      if (type === 'room') {
        // Stage steps are 24 cm deep, shorter than the body radius. A
        // second riser within that radius must not obstruct the nearer one.
        if (interior === this.theatre && maxY-minY<STEP && obj.material.name==='stage_panel') continue;
        // Exterior window bays above the lobby cannot touch any gallery.
        if (maxY < .44) continue;
        if (interior === this.library && minY>2.3 && (outside(position.getX(p),position.getX(q),position.getX(r)) ||
                         outside(position.getZ(p),position.getZ(q),position.getZ(r)))) continue;
      } else if (type === 'wall' || type === 'rail') {
        // Leave clear space under elevated corridors and between gate piers.
        if (minY > 1.85 || maxY < .44) continue;
      } else if (det > -1e-8) continue; // top faces only in right-handed, Y-up coordinates
      const minX = Math.min(a.x,b.x,c.x)-margin, maxX = Math.max(a.x,b.x,c.x)+margin;
      const minZ = Math.min(a.z,b.z,c.z)-margin, maxZ = Math.max(a.z,b.z,c.z)+margin;
      const tri = { a, b, c, det, type: kind, margin, minX, maxX, minZ, maxZ, minY, maxY };
      if (owner) tri.owner = owner;
      if (type === 'floor' && interior === this.library) this.library.base = Math.min(this.library.base,minY);
      // Cap cell range at the campus and adjoining streets. The surrounding
      // terrain still uses the original raycast fallback beyond the pavement.
      for (let u = Math.max(-limit,cell(minX,size)); u <= Math.min(limit,cell(maxX,size)); u++) {
        for (let v = Math.max(-limit,cell(minZ,size)); v <= Math.min(limit,cell(maxZ,size)); v++) {
          const id = key(u,v);
          if (!cells.has(id)) cells.set(id, []);
          cells.get(id).push(tri);
        }
      }
    }
  }

  libraryFloor(room, x, z, eyeY) {
    // The short threshold on the positive Z side joins the entrance floor
    // to the pavement. Elsewhere the solid footing ends only above real slabs.
    const local = new Vector3(x,0,z).applyMatrix4(this.library.inverse);
    if (local.z>27.3) {
      if (local.z>=30.1 || Math.abs(local.x-3)>=.78) return -Infinity;
      const grade = Math.min(1, (30.1-local.z)/2.2);
      return this.library.world.elements[13] + .21*grade;
    }
    // A gallery, a tread and the lobby can share a horizontal position.
    // Select the highest face in reach from the previous foot height.
    const ceiling = Math.max(this.library.base,(eyeY ?? EYE)-EYE) + STEP;
    let floor = -Infinity;
    for (const t of room) {
      if (t.type === 'floor' && t.maxY<=ceiling && t.maxY>floor && contact(t,x,z)) floor = t.maxY;
    }
    return floor;
  }

  sample(x, z, protect = true, eyeY) {
    const extra = this.interiors.sample(x,z,protect,eyeY == null ? undefined : eyeY-EYE);
    const id = key(cell(x,ROOM_CELL),cell(z,ROOM_CELL));
    const theatre = this.theatre?.cells.get(id);
    const gym = this.gym?.cells.get(id);
    const room = theatre ?? gym ?? this.library?.cells.get(id);
    let y = -Infinity;
    if (extra) y = extra.y;
    else if (theatre || gym) {
      // Newer floors assign the half-steps and landing to a separate material.
      // Take the highest tread at this XZ. move() rejects excessive rises.
      for (const t of room) {
        if (t.type === 'floor' && t.maxY>y && contact(t,x,z)) y = t.maxY;
      }
    } else if (room) y = this.libraryFloor(room,x,z,eyeY);
    let water = false, deck = false, boardwalk = false, blocked = extra?.blocked ?? '';
    const indoor = Number.isFinite(y);
    if (indoor && !extra && protect) {
      for (const t of room) {
        if (t.type === 'seat' && contact(t,x,z)) {
          blocked = '座椅';
          break;
        }
        if (t.type === 'net' && contact(t,x,z)) {
          blocked = '球网';
          break;
        }
        if (t.type !== 'room' || t.minY>y+1.85 || t.maxY<y+STEP) continue;
        const hit = contact(t,x,z);
        if (!hit) continue;
        // The inclined back of a return flight spans the entire flight's
        // height but stays below the treads. Vertical walls use their full span.
        // On the single-level court, retain the full body margin beside
        // the slanted glass and nearly vertical, rotated end walls.
        if (!gym && hit.y!==null && (hit.y<y+STEP || hit.y>y+1.85)) continue;
        blocked = '建筑边界';
        break;
      }
    }
    for (const t of this.cells.get(key(cell(x),cell(z))) ?? []) {
      if (extra ? t.owner === extra.room :
        indoor && t.type === (theatre ? 'theatre' : gym ? 'building' : 'library')) continue;
      const hit = contact(t,x,z);
      if (!hit) continue;
      const { type } = t;
      if (type === 'boardwalk') {
        boardwalk = true;
        if (!indoor) y = Math.max(y, t.maxY);
      } else if (type === 'ground' || type === 'deck' || type === 'water') {
        if (hit.inside && !indoor) y = Math.max(y, hit.y);
        if (type === 'water') water = true;
        if (type === 'deck') deck = true;
      } else if (protect) blocked = type === 'rail' ? '桥栏' : '建筑边界';
    }
    if (protect && !blocked) {
      if (deck) {
        const local = new Vector3(x,0,z).applyMatrix4(this.deck.inverse);
        if (Math.abs(local.z) > this.deck.side) blocked = '桥栏';
      } else if (water && !boardwalk) blocked = '湖岸';
    }
    const crossing = deck || boardwalk;
    const spot = { x, z, y: Number.isFinite(y) ? y + EYE : null, blocked, crossing, indoor };
    if (extra) {
      spot.room = extra.room;
      if (extra.nx !== undefined) { spot.nx=extra.nx; spot.nz=extra.nz; }
    }
    return spot;
  }

  // Re-enabling protection inside a wall or over water should never trap the user.
  land(x,z,eyeY) {
    const current = this.sample(x,z,true,eyeY);
    if (current.room && (current.blocked || Math.abs(eyeY-current.y) > 1)) {
      // Preserve a nearby upper landing when the free camera was just above
      // a stairwell or railing. Fine rings also find narrow gaps between seats.
      let nearby = null;
      for (let r = .12; r <= 2.5; r += .12) {
        const n = Math.max(12,Math.ceil(Math.PI*2*r/.22));
        for (let i=0; i<n; i++) {
          const a = i * Math.PI * 2 / n;
          const p = this.sample(x+r*Math.cos(a),z+r*Math.sin(a),true,eyeY);
          if (p.room !== current.room || p.blocked) continue;
          if (Math.abs(p.y-(eyeY ?? current.y)) <= INDOOR_STEP) return p;
          nearby ??= p;
        }
      }
      if (current.blocked && nearby) return nearby;
    }
    if (!current.blocked) return current;
    let fallback = null;
    for (let r = .5; r <= 75; r += r < 8 ? .5 : 1) {
      const n = Math.ceil(Math.PI * r * 2);
      for (let i = 0; i < n; i++) {
        const a = i * Math.PI * 2 / n;
        const p = this.sample(x+r*Math.cos(a), z+r*Math.sin(a),true,eyeY);
        if (p.blocked || p.y === null) continue;
        // At a gallery rail one side leads to the lobby far below. Try to
        // stay on this floor before settling for a different level.
        if (!current.indoor || Math.abs(p.y-current.y)<=STEP) return p;
        fallback ??= p;
      }
      if (fallback && r>=2) return fallback;
    }
    return null;
  }

  move(x, z, dx, dz, protect = true, eyeY) {
    if (!protect) return this.sample(x+dx,z+dz,false,eyeY);
    // Substep keyboard, touch and wheel motions alike. A fast movement must not
    // jump across a thin wall or a rail, even at a low browser frame rate.
    const n = Math.max(1, Math.ceil(Math.hypot(dx,dz) / STRIDE));
    dx /= n;
    dz /= n;
    let p = this.sample(x,z,true,eyeY), reason = '';
    if (p.room && p.blocked) p = this.land(x,z,eyeY) ?? p;
    const step = (x,z) => {
      const next = this.sample(x,z,true,p.y);
      const limit = p.room || next.room ? (p.room === next.room ? INDOOR_STEP : .30) : STEP;
      if ((p.indoor || next.indoor) && (next.y === null || Math.abs(next.y-p.y)>limit)) next.blocked = '建筑边界';
      return next;
    };
    for (let i = 0; i < n; i++) {
      let next = step(p.x+dx,p.z+dz);
      if (next.blocked) {
        reason = next.blocked;
        if (next.nx !== undefined) {
          // Project against the actual wall, including diagonally oriented
          // buildings. Axis sliding alone can snag on an oblique glass pane.
          const dot = dx*next.nx + dz*next.nz;
          const tx = dx-dot*next.nx, tz = dz-dot*next.nz;
          if (Math.hypot(tx,tz) < 1e-6) break;
          next = step(p.x+tx,p.z+tz);
          if (next.blocked) break;
          p = next;
          continue;
        }
        if (!dx || !dz) break;
        // Allow sliding along a shoreline or wall, never through its corner.
        const alongX = step(p.x+dx,p.z);
        const alongZ = step(p.x,p.z+dz);
        next = alongX.blocked || (!alongZ.blocked && Math.abs(dz)>Math.abs(dx)) ? alongZ : alongX;
        if (next.blocked) break;
      }
      p = next;
    }
    return { ...p, blocked: reason };
  }

  libraryView() {
    if (!this.library) return null;
    const { world } = this.library;
    const start = new Vector3(.08, .21+EYE, 6.3).applyMatrix4(world);
    const end = new Vector3(.08, 3.4, -2).applyMatrix4(world);
    const spot = this.sample(start.x, start.z);
    if (spot.blocked || spot.y === null) return null;
    start.y = spot.y;
    return ['图书馆中庭', start.toArray(), end.toArray(), true, 16, 0];
  }

  theatreView() {
    if (!this.theatre) return null;
    const { world } = this.theatre;
    // In Y03 plan coordinates the aisle is at 4.614 - 6.635 m.
    // Keep +X straight ahead so W follows the half-steps towards the stage.
    const start = new Vector3(-10, 0, 2.021).applyMatrix4(world);
    const end = new Vector3(11.02, 4.45, 2.021).applyMatrix4(world);
    const spot = this.sample(start.x,start.z);
    if (spot.blocked || !spot.indoor) return null;
    start.y = spot.y;
    return ['大礼堂', start.toArray(), end.toArray(), true, 18, 0];
  }

  gymView() {
    if (!this.gym) return null;
    const { world } = this.gym;
    // From the folded stands, walk parallel to the nets towards the screen.
    const start = new Vector3(-23, 0, 2.79).applyMatrix4(world);
    const end = new Vector3(10.44, 11.1, 2.79).applyMatrix4(world);
    const spot = this.sample(start.x,start.z);
    if (spot.blocked || !spot.indoor) return null;
    start.y = spot.y;
    return ['体育馆', start.toArray(), end.toArray(), true, 18, 0];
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
