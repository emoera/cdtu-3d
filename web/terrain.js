// Yibin, Three.js r180. Work in metres (+Y up, north at -Z). Deriving surface
// coordinates from view position also works on the viewer's later GPU instances.
// Shared local textures, no fetch, render target, animation loop or new mesh.
function grainTexture(T) {
  const n = 256, count = n * n;
  const data = new Uint8Array(4 * count);
  const field = new Float32Array(count);
  const random = new Float32Array(count);
  let state = 1913;
  for (let i = 0; i < count; i++) {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    random[i] = state / 4294967296;
  }
  // Seamless octave noise. G/B store the signed local gradient, A a separate
  // mineral grain. Mipmaps attenuate both normals and colour with distance.
  const ease = t => t * t * (3 - 2 * t);
  for (const [step, weight] of [[16,.33], [8,.27], [4,.19], [2,.14], [1,.07]]) {
    for (let y = 0; y < n; y++) {
      const a = (y - y % step) * n, b = (a + step * n) % count;
      const fy = ease((y % step) / step);
      for (let x = 0; x < n; x++) {
        const u = x - x % step, v = (u + step) % n;
        const fx = ease((x % step) / step);
        const p = random[a+u] * (1-fx) + random[a+v] * fx;
        const q = random[b+u] * (1-fx) + random[b+v] * fx;
        field[y*n+x] += (p * (1-fy) + q * fy) * weight;
      }
    }
  }
  const pack = v => Math.min(255, Math.max(0, Math.round(v * 255)));
  for (let i = 0; i < count; i++) {
    const row = i - i % n;
    data[4*i] = pack(.5 + (field[i] - .5) * 1.32);
    data[4*i+1] = pack(.5 + (field[row+(i+1)%n] - field[row+(i+n-1)%n]) * 1.68);
    data[4*i+2] = pack(.5 + (field[(i+n)%count] - field[(i+count-n)%count]) * 1.68);
    data[4*i+3] = pack(random[(i+973) % count]);
  }
  const map = new T.DataTexture(data, n, n);
  map.wrapS = map.wrapT = T.RepeatWrapping;
  map.magFilter = T.LinearFilter;
  map.minFilter = T.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

// R contact darkness, G height above the lake in 50 m units, B shoreline.
// Use the actual planting locations, base plinths and water triangle boundaries.
// Only this low-resolution plan is rasterised on the CPU, once on import.
function shadeTexture(T, root, options, span = 1024) {
  const mobile = matchMedia('(pointer: coarse)').matches;
  const size = mobile ? 1024 : 2048;
  const sheet = document.createElement('canvas');
  sheet.width = sheet.height = size;
  const c = sheet.getContext('2d', options);
  const scale = size / span;
  const bound = span * .5 - 2;
  c.setTransform(scale, 0, 0, scale, size / 2, size / 2);
  c.globalCompositeOperation = 'lighten';
  c.lineCap = c.lineJoin = 'round';
  const plants = [], roofs = [], shores = [], planters = [];
  const pt = new T.Vector3();
  root.traverse(o => {
    if (!o.isMesh) return;
    const tag = o.material.name;
    const g = o.geometry;
    const e = o.matrixWorld.elements;
    if (tag === 'Botany.sprigs' || tag === 'Botany.Flower') {
      if (!g.boundingBox) g.computeBoundingBox();
      const box = g.boundingBox;
      const instance = o.isInstancedMesh ? new T.Matrix4() : null;
      for (let i=0; i<(instance ? o.count : 1); i++) {
        if (instance) o.getMatrixAt(i,instance);
        const t = instance ? instance.premultiply(o.matrixWorld).elements : e;
        if (Math.abs(t[12]) > bound || Math.abs(t[14]) > bound || t[13] > 3) continue;
        const s = Math.hypot(t[0],t[1],t[2]);
        const radius = Math.max(.52, (box.max.x-box.min.x + box.max.z-box.min.z) * .25 * s);
        plants.push([t[12], t[14], radius, box.max.y * s]);
      }
    } else if (tag === 'grass' && /花池/.test(o.name)) {
      if (!g.boundingBox) g.computeBoundingBox();
      const box = g.boundingBox.clone().applyMatrix4(o.matrixWorld);
      const centre = box.getCenter(new T.Vector3());
      planters.push([centre.x, centre.z, (box.max.x-box.min.x)*.5]);
    } else if (tag === 'water') {
      const pos = g.attributes.position;
      const coords = [];
      for (let i = 0; i < pos.count; i++) {
        pt.fromBufferAttribute(pos,i).applyMatrix4(o.matrixWorld);
        coords.push([pt.x,pt.z]);
      }
      const edges = new Map();
      for (let i = 0; i < (g.index?.count ?? pos.count); i += 3) {
        for (let j = 0; j < 3; j++) {
          const a = i+j, b = i+(j+1)%3;
          const p = g.index ? g.index.getX(a) : a;
          const q = g.index ? g.index.getX(b) : b;
          const key = Math.min(p,q) * pos.count + Math.max(p,q);
          if (edges.has(key)) edges.delete(key);
          else edges.set(key, [coords[p],coords[q]]);
        }
      }
      shores.push(...edges.values());
    } else if (tag === 'cdtuf_roof' || tag === 'ys_roof' || tag === 'yb_lime' ||
               tag === 'pd_roof' || tag === 'pd_roof_tile' || tag === 'pd_mansard_blue' ||
               (tag === 'concrete' && /勒脚/.test(o.name + o.parent?.name))) {
      if (!g.boundingBox) g.computeBoundingBox();
      const { min, max } = g.boundingBox;
      const corners = [[min.x,min.z],[max.x,min.z],[max.x,max.z],[min.x,max.z]];
      roofs.push(corners.map(([x,z]) => new T.Vector3(x,max.y,z).applyMatrix4(o.matrixWorld)));
    }
  });
  c.beginPath();
  for (const [p,q] of shores) { c.moveTo(...p); c.lineTo(...q); }
  for (const [width, blue] of [[20,28],[10,75],[5,150],[2,255]]) {
    c.strokeStyle = 'rgb(0 0 ' + blue + ')';
    c.lineWidth = width;
    c.stroke();
  }
  // Batch stamps so coarse-pointer devices need only a few canvas operations.
  function stamp(radius, intensity, project, height = 0) {
    c.beginPath();
    for (const [x,z,r,h] of plants) {
      const u = x - .707 * project * h, v = z - .372 * project * h;
      c.moveTo(u + radius*r, v);
      c.arc(u, v, radius*r, 0, Math.PI*2);
    }
    c.fillStyle = 'rgb(' + intensity + ' ' + height + ' 0)';
    c.fill();
  }
  stamp(1.38, 31, 0);
  stamp(.91, 60, 0, 34);
  stamp(.50, 93, 0);
  stamp(.26, 127, 0);
  stamp(1.03, 45, .65);
  stamp(.78, mobile ? 103 : 76, .65);
  for (const [x,z,r] of planters) {
    c.beginPath();
    c.arc(x, z, r, 0, Math.PI*2);
    c.lineWidth = .63;
    c.strokeStyle = 'rgb(119 0 0)';
    c.stroke();
  }
  // The oblique offsets are sun.x/y and sun.z/y from viewer.js. These faint
  // shadows on the ground also work without a WebGL shadow map on mobile.
  for (const corners of roofs) {
    const h = corners[0].y;
    function outline(dx = 0, dz = 0) {
      c.beginPath();
      corners.forEach(({x,z},i) => i ? c.lineTo(x+dx,z+dz) : c.moveTo(x+dx,z+dz));
      c.closePath();
    }
    if (h > 2) {
      outline(-.707*h,-.372*h);
      c.fillStyle = mobile ? 'rgb(85 0 0)' : 'rgb(58 0 0)';
      c.fill();
      outline();
      c.fillStyle = 'rgb(0 ' + Math.min(255, Math.round((h+1.58)*5.1)) + ' 0)';
      c.fill();
    } else {
      outline();
      for (const [width, red] of [[6,27],[3,48],[1.5,92]]) {
        c.lineWidth = width;
        c.strokeStyle = 'rgb(' + red + ' 0 0)';
        c.stroke();
      }
    }
  }
  const map = new T.CanvasTexture(sheet);
  map.flipY = false;
  return map;
}

// Only the local BRDF inputs change. Keep Three's lights, shadow lookup, fog,
// environment reflection, tone mapping, logarithmic depth and output transfer.
const surface = /* glsl */ `
uniform sampler2D campusGrain;
uniform sampler2D campusPlan;
uniform float campusPlanSpan;
vec2 planUV(vec2 p) { return p * (1.0 / campusPlanSpan) + 0.5; }
vec2 rotateField(vec2 p) { return mat2(.8, .6, -.6, .8) * p; }
vec4 patchAt(vec2 p) { return texture2D(campusGrain, p); }
vec3 lawn(vec2 p, out vec2 slope) {
  // Broad moisture bands bend the smaller patches, preventing a repeating
  // checkerboard across the roughly kilometre-wide aerial view.
  float moisture = patchAt(rotateField(p) / 1163.).r - .5;
  float mowing = patchAt((p + vec2(51.,32.)*moisture) / 259.).r;
  float clump = patchAt((rotateField(p) + vec2(9.,11.)*mowing) / 41.).r;
  vec4 blade = patchAt(p / 2.8);
  float age = clamp(.39 + .46*moisture + (mowing - .5) * .64 + (clump - .5) * .59, 0., 1.);
  slope = .48 * (blade.gb - .5);
  return mix(vec3(.049,.103,.028), vec3(.164,.216,.082), age)
    * (.75 + .5*blade.a + .84*(blade.r-.5));
}
`;

const vegetation = /* glsl */ `
  vec2 pitch;
  vec3 base = lawn(wp.xz + wp.y * vec2(.39,.83), pitch);
  #ifdef CAMPUS_HILL
    // Continue the same grass over the level transition. On the slopes
    // displace the texture coordinates with altitude to avoid vertical streaks.
    vec2 ridge = wp.xz + wp.y * vec2(.27, -.14);
    float stands = patchAt(rotateField(ridge)/1120.).r;
    vec4 crowns = patchAt((ridge+vec2(3.,-2.)*stands)/115.);
    vec4 boughs = patchAt(rotateField(ridge)/37.);
    float thicket = clamp(.38 + (stands-.5)*1.8 + (crowns.r-.5)*.9, 0., 1.);
    vec3 forest = mix(vec3(.009,.031,.020), vec3(.041,.081,.028), thicket);
    float woodland = smoothstep(1.2, 24., abs(wp.y) + (stands-.5)*7.);
    base = mix(base, forest * (.92 + 1.13*(boughs.r-.5) + .58*(crowns.r-.5)), woodland);
    pitch += woodland * ((crowns.gb-.5)*1.54 + (boughs.gb-.5)*.82);
  #endif
  diffuseColor.rgb = base;
  normal = normalize(normal + mat3(viewMatrix) * vec3(pitch.x, 0., pitch.y));
  roughnessFactor = .94;
`;

const mineral = /* glsl */ `
  // The height offset can run parallel to a bank, collapsing its grain into
  // stripes. Map upright faces on the wider of their XY and ZY projections.
  // Keep the continuous ground projection across slopes and rounded stones.
  vec3 faceAxis = abs(normal * mat3(viewMatrix));
  bool wall = faceAxis.y < .0001;
  bool useZY = faceAxis.x > faceAxis.z + .0001;
  vec2 grainPlane = wall ? (useZY ? wp.zy : wp.xy) : wp.xz;
  vec2 q = wall ? grainPlane : grainPlane + vec2(.81, .47) * wp.y;
  vec4 coarse = patchAt(q/21.);
  vec4 fine = patchAt(q/2.45);
  float specks = .3*(fine.a-.5) + .39*(fine.r-.5) + .39*(coarse.r-.5);
  vec2 pitch = (fine.gb-.5)*.16;
  #ifdef CAMPUS_PAVING
    // 800 x 400 mm modules within the model's 8 x 3.2 m expansion grid.
    vec2 axis = mat2(.35184, -.93606, -.93606, -.35184) * (grainPlane - vec2(111.,-1.70));
    vec2 uv = (axis - vec2(2.,-268.)) / vec2(.80,.40);
    vec2 footprint = max(fwidth(uv), vec2(.0001));
    vec2 delta = fract(uv)-.5;
    vec2 edge = .5 - abs(delta);
    vec2 width = vec2(.0054,.012);
    vec2 seam = 1. - smoothstep(width-.7*footprint, width+.7*footprint, edge);
    seam *= min(vec2(1.), width*2. / footprint);
    float grout = max(seam.x,seam.y);
    float tile = textureLod(campusGrain, (floor(uv)+.5)/256., 0.).a;
    float variation = (tile-.5) * (1.-smoothstep(.18,1.,max(footprint.x,footprint.y)));
    diffuseColor.rgb *= (.69 + specks*.61 + variation*.187) * (1.-.65*grout);
    diffuseColor.rg += vec2(.017,.008) * variation;
    pitch -= sign(delta) * seam * .08;
    roughnessFactor = clamp(.64 + .34*(coarse.r-.5) + .26*grout, .42, .92);
  #elif defined(CAMPUS_TARMAC)
    float wear = patchAt(rotateField(q)/77.).r;
    diffuseColor.rgb *= .82 + .29*(wear-.5) + specks*.69;
    roughnessFactor = .86 + .14*(fine.r-.5);
    pitch *= 2.4;
  #else
    diffuseColor.rgb *= .88 + specks;
    diffuseColor.rgb *= .69 + .31 * smoothstep(-1.68, -.73, wp.y + .47*(coarse.r-.5));
  #endif
  vec3 grainSlope = wall ? (useZY ? vec3(0., pitch.yx) : vec3(pitch, 0.))
                         : vec3(pitch.x, 0., pitch.y);
  normal = normalize(normal + mat3(viewMatrix) * grainSlope);
`;

// The web mesh keeps one indexed prism per run of the timber walk. The
// upward triangles share a diagonal within each run, but no indices across
// the mitres. Recover the two parallel edges 2.56 m apart in either split.
export function plankFrame(T, geometry) {
  const { index, attributes: { position, normal } } = geometry;
  if (!index || !normal || geometry.attributes.uv) return false;
  const frame = new T.BufferAttribute(new Float32Array(position.count * 4), 4);
  const edges = new Map();
  let tops = 0, runs = 0;
  for (let i=0; i<index.count; i+=3) {
    const tri = [index.getX(i), index.getX(i+1), index.getX(i+2)];
    if (normal.getY(tri[0]) < .99) continue;
    tops++;
    for (let j=0; j<3; j++) {
      const a = tri[j], b = tri[(j+1)%3], c = tri[(j+2)%3];
      const d = edges.get(b*position.count+a);
      if (d === undefined) {
        edges.set(a*position.count+b, c);
        continue;
      }
      const ids = [a,c,b,d];
      const corners = ids.map(k => new T.Vector2(position.getX(k),position.getZ(k)));
      for (const end of [corners[1],corners[3]]) {
        const axis = end.clone().sub(corners[0]).normalize();
        const side = corners.map(p => axis.cross(p));
        const mid = (Math.max(...side)+Math.min(...side))*.5;
        if (side.some(v => Math.abs(Math.abs(v-mid)-1.28)>.001)) continue;
        // Match yibin_lake_walk._boards, including the short triangular cuts.
        const station = corners.map(p => axis.dot(p));
        const lo = Math.min(...station), span = Math.max(...station)-lo;
        const pitch = span / Math.round(span/.144);
        // Board number, signed distance from centre, and one board step in XZ.
        ids.forEach((k,t) => frame.setXYZW(k, (station[t]-lo)/pitch, side[t]-mid,
                                         axis.x*pitch, axis.y*pitch));
        runs++;
        break;
      }
    }
  }
  if (!runs || 2*runs !== tops) return false;
  geometry.setAttribute('plankFrame',frame);
  return true;
}

const timber = /* glsl */ `
  float pitch = length(vPlank.zw);
  if (pitch > .1) {
    vec2 axis = vPlank.zw/pitch;
    float board = vPlank.x;
    float pixel = max(fwidth(board),.0001);
    float detail = 1.-smoothstep(.26,.94,pixel);
    // Integrate the 4 mm opening over one pixel, fading to its mean coverage.
    float gap = .004/pitch;
    float edge = abs(fract(board+.5)-.5);
    float line = clamp((.5*(gap+pixel)-edge)/pixel,0.,min(1.,gap/pixel));
    float seam = mix(gap,line,detail);
    vec2 cell = floor(vec2(board,axis.x*256.));
    float tone = textureLod(campusGrain,(cell+.5)/256.,0.).a-.5;
    // Cross-grain and along-grain scales from the offline timber. Derive
    // mip levels before shifting each board to a different piece of wood.
    vec2 wood = vec2(board*pitch,vPlank.y)*vec2(37.,2.)/16.;
    vec4 fibre = textureGrad(campusGrain,wood+vec2(.83,.41)*tone,dFdx(wood),dFdy(wood));
    float wear = 1.-smoothstep(.28,1.18,abs(vPlank.y)+.11*(fibre.r-.5));
    diffuseColor.rgb *= (.91 + .095*wear + detail*(.32*tone + .99*(fibre.r-.5)))
                      * (1.-.79*seam);
    roughnessFactor += .09*(1.-wear) + .18*seam + .06*tone*detail;
    vec2 slope = axis * (.17*(fibre.g-.5)*detail);
    normal = normalize(normal + mat3(viewMatrix) * vec3(slope.x,0.,slope.y));
  }
`;

const lake = lakeSteps => /* glsl */ `
  vec2 crosswind = rotateField(wp.xz);
  vec4 ripple = patchAt(crosswind / vec2(23.,4.4));
  vec4 chop = patchAt(wp.xz / vec2(6.8,15.));
  float gust = patchAt(wp.xz / 170.).r;
  vec2 slope = ((ripple.gb-.5) * vec2(.088,.16) + .127*(chop.gb-.5)) * (.61 + .82*gust);
  vec2 breeze = texture2D(campusGrain, crosswind/vec2(17., 4.2), -.65).gb - .5;
  slope += breeze * vec2(.102,.197);
  // Long shallow footprints filter away capillary waves. Recover only
  // the much longer secondary swells, with a stable modest variance.
  float fetch = smoothstep(11., 70., length(vViewPosition));
  vec2 swell = textureLod(campusGrain, crosswind / vec2(87.,23.), 1.15).gb - .5;
  slope += swell * vec2(.158, .322) * fetch;
  vec3 waveNormal = normalize(vec3(slope.x, 1., slope.y));
  normal = mat3(viewMatrix) * waveNormal;
  vec3 ray = reflect(normalize(wp-cameraPosition), waveNormal);
  // Intersect the reflected ray with the campus height plan. This estimates
  // broken silhouettes, not mirror images of individual windows.
  float blocked = 0.;
  float surfaceGreen = 0.;
  vec2 delta = normalize(ray.xz + .000001);
  float rise = max(.004,ray.y)/max(.01,length(ray.xz));
  // Spend fewer taps on a touch screen, but retain the full ray length.
  const int steps = ${lakeSteps};
  for (int i = 1; i <= steps; ++i) {
    float t = float(i) * (13. / float(steps));
    float dist = .75 * t*t + 1.5 + .7 * t;
    vec2 tap = wp.xz + dist*delta;
    float height = textureLod(campusPlan,planUV(tap),2. + smoothstep(13.,95.,dist) * 1.52).g * 50.;
    float mask = smoothstep(1.,12.,height - dist*rise);
    surfaceGreen = max(surfaceGreen, mask*(1.-smoothstep(7.,11.,height)));
    blocked = max(blocked, mask);
  }
  float nearShore = texture2D(campusPlan,planUV(wp.xz + slope*4.)).b;
  vec3 deep = mix(vec3(.012,.05,.051),vec3(.029,.089,.064),gust);
  vec3 reflection = mix(vec3(.026,.058,.050),vec3(.009,.031,.016),surfaceGreen);
  diffuseColor.rgb = mix(deep, reflection, .85 * blocked);
  diffuseColor.rgb *= (1. + .38*(ripple.r-.5) + .29*(chop.r-.5)) * (1.-.54*nearShore);
  roughnessFactor = .138 + .075*gust + mix(.116, .059, fetch)*blocked;
`;

const mist = /* glsl */ `
  // A single isolated tree on a distant slope should share its air column.
  float remote = smoothstep(6., 18., wp.y) * smoothstep(175., 520., length(vViewPosition));
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.024,.067,.029), remote * .88);
  totalEmissiveRadiance += vec3(.008,.023,.013)*remote;
`;

// See yibin_atrium.levels(). R/G/B are the entrance, exhibition gallery and
// repeating reading floors. Build footprints from the actual triangles before
// prepare() batches them. The mip chain provides widening occlusion kernels.
const levels = [.21, 5.1435, 11.6281, 16.6116, 21.5950, 27.5752, 33.2231, 40.];
function atriumPlan(T, parts, inverse, options) {
  const size = matchMedia('(pointer: coarse)').matches ? 512 : 1024;
  const sheet = document.createElement('canvas');
  sheet.width = sheet.height = size;
  const ctx = sheet.getContext('2d', options);
  ctx.setTransform(size/64,0,0,size/64,size/2,size/2);
  ctx.globalCompositeOperation = 'lighten';
  ctx.lineWidth = .052;
  ctx.lineJoin = 'round';
  const layers = Array.from({length:6}, () => new Path2D());
  const a = new T.Vector3(), b = a.clone(), c = a.clone();
  for (const obj of parts) {
    if (/^(lib_(grey|white|line|cove|pearl|jacket(_web)?)|white|yb_(screen|rubber))$/.test(obj.material.name)) continue;
    const transform = inverse.clone().multiply(obj.matrixWorld);
    const { index, attributes: { position } } = obj.geometry;
    const vertex = (v,i) => v.fromBufferAttribute(position,index ? index.getX(i) : i).applyMatrix4(transform);
    for (let i=0; i < (index?.count ?? position.count); i+=3) {
      vertex(a,i); vertex(b,i+1); vertex(c,i+2);
      const lo = Math.min(a.y,b.y,c.y), hi = Math.max(a.y,b.y,c.y);
      for (let j=0; j<3; j++) {
        if (lo > levels[j]+2.15 || hi < levels[j]-.01) continue;
        const path = layers[j + (lo > levels[j]+.64 ? 3 : 0)];
        path.moveTo(a.x,a.z);
        // Consistent winding prevents the top and bottom cancelling out.
        if ((b.x-a.x)*(c.z-a.z) > (c.x-a.x)*(b.z-a.z)) {
          path.lineTo(b.x,b.z); path.lineTo(c.x,c.z);
        } else {
          path.lineTo(c.x,c.z); path.lineTo(b.x,b.z);
        }
        path.closePath();
      }
    }
  }
  layers.forEach((path,i) => {
    const rgb = [0,0,0];
    rgb[i%3] = i < 3 ? 255 : 88;
    ctx.fillStyle = ctx.strokeStyle = 'rgb(' + rgb.join(' ') + ')';
    ctx.fill(path);
    ctx.stroke(path);
  });
  const map = new T.CanvasTexture(sheet);
  map.flipY = false;
  return map;
}

// In metres in the atrium frame, +Y up, entrance towards +Z. Keep this
// separate from the campus sun shadow map (one texel spans half a metre).
const atrium = /* glsl */ `
uniform mat4 libraryInverse;
uniform float storey[8];
uniform sampler2D campusGrain;
uniform sampler2D libraryPlan;
uniform bool veneer;
float falloff(float x) { return exp2(-x*x); }
float entryLights(vec2 q, float blur) {
  vec2 size = vec2(6.,4.);
  vec2 strip = abs(fract((abs(q)+vec2(0.,.75))/size + .5)-.5) * size;
  return smoothstep(14.,15.,abs(q.y)) * (1.-smoothstep(26.,27.,abs(q.y)))
    * (1.-smoothstep(1.14-blur,1.23+blur,strip.x)) * falloff(strip.y/(.096+blur));
}

#ifdef LIBRARY_SLAB
// Continuous cove and segmented luminaires in the gallery soffit. Reuse
// their actual positions for the much broader lobes in the stone polish.
float cove(vec2 point, float blur) {
  float r = length(point);
  float phase = atan(point.y,point.x) * (32./6.2831853);
  float strip = 1.-smoothstep(.27-.1*blur, .33+.1*blur, abs(fract(phase)-.5));
  return (falloff((r-10.62)/(.061+blur)) + strip*falloff((r-11.83)/(.102+blur)));
}

vec3 polished(vec3 p, vec3 ray, float gap, float gloss) {
  // Project the reflected ray onto the next slab, the fascia and skylight.
  float rise = clamp(ray.y,.045,1.);
  vec2 q = p.xz + ray.xz*(gap/rise);
  float r = length(q);
  float blur = gloss*gap/rise;
  vec3 result = vec3(.093,.083,.076);
  if (p.y < 33.) {
    float band = smoothstep(9.9-blur,10.5+blur,length(q+ray.xz*(1.9/rise)))
                 * (1.-smoothstep(10.1-blur,10.9+blur,r));
    result += vec3(.44,.224,.069) * band;
    result += vec3(.52,.433,.35)*cove(q,blur)/(.26+blur);
  }
  float sky = length(p.xz+ray.xz*((40.-p.y)/rise));
  result += vec3(1.34,1.53,1.82) * (1.-smoothstep(5.,13.,sky)) * (1.-smoothstep(10.,11.,r));
  if (p.y < 1.) {
    // The floor reflects the bright window bays and four backlit disks.
    // Project onto the display plane from either side. The reverse is wood.
    result += vec3(.62,.59,.54)*entryLights(q,blur)/(.24+blur);
    float windows = smoothstep(21.,29.,max(q.x,abs(q.y)));
    result += vec3(.23,.26,.31)*windows;
    float t = (-.99-p.z)/(abs(ray.z) < .001 ? .001 : ray.z);
    vec2 hit = p.xy + ray.xy*t - vec2(.82,.90);
    hit.x -= 1.55*clamp(floor(hit.x/1.55)+.5,-1.5,1.5);
    float d = max(0.,t)*gloss;
    float disc = falloff(length(hit)/(.38+d)) / (1.+8.*d*d);
    if (t > 0.) result += (ray.z < 0. ? vec3(2.8,2.34,1.76) : vec3(.32,.19,.08))*disc;
  }
  return result*(.053+.37*pow(1.-rise,5.));
}
#endif

vec3 shadeLibrary(vec3 p, vec3 n, vec3 viewDir, vec3 base, vec3 specular) {
  int i = 0;
  for (int j=1; j<=6; ++j) if (p.y > storey[j]-.03) i=j;
  float floorY = storey[i], ceiling = storey[i+1]-.89;
  float low = max(0.,p.y-floorY), high = max(0.,ceiling-p.y);
  float r = length(p.xz);
  float well = 1.-smoothstep(2.,16.,r);
  float rim = falloff((r-10.6)*.58);
  float side = 1.-abs(n.y);
  vec2 uv = abs(n.y)>.6 ? p.xz : (abs(n.z)>abs(n.x) ? p.xy : p.zy);
  vec4 fine = texture2D(campusGrain,uv/2.1);
  float stone = texture2D(campusGrain,uv/15.).r-.5;
  base *= 1.+.21*stone+.134*(fine.r-.5)+.095*(fine.a-.5);

  // Diffuse sky at the centre, cool side light through the curtain wall
  // and warm light scattered by the timber lining and underside lamps.
  vec3 toward = normalize(vec3(-p.x,6.,-p.z));
  float sky = (.27+.48*pow(p.y/40.,2.))*well*(.17+max(0.,dot(n,toward)));
  float entrance = i==0 ? max(falloff((26.6-p.x)*.14),falloff((28.-abs(p.z))*.16)) : 0.;
  float window = entrance * (.19+.36*max(0.,dot(n,normalize(vec3(p.x,4.,p.z)))));
  // Include the light under this walkway on the inward side of its rail.
  float coveDistance = min(abs(ceiling-p.y),abs(p.y-floorY+.89));
  float lamp = rim*(.11+.19*falloff(coveDistance*1.32)) + .07*well;
  float bounce = .204 + .061*side + .123*max(0.,n.y);
  bounce += .085*max(0.,dot(n,vec3(.84,-.21,.49)));
  lamp += .068*falloff((abs(p.z)-16.5)*.39);
  vec3 incident = vec3(1.,.94,.86)*bounce + vec3(.91,.962,1.)*(sky+window)
                  + vec3(1.,.79,.57)*lamp;
  float wall = smoothstep(10.4,10.5,r);
  float ao = 1.-side*(i==0 ? 1. : wall)*.42*falloff(low*3.8);
  // Columns join the ceiling in the same grid as yibin_atrium._stacks.
  if (n.y < -.9 && high < .1) {
    vec2 column = abs(p.xz) - (i==0 ? vec2(14.4,8.) : vec2(14.85,11.));
    ao *= 1.-.56*falloff(length(column)*1.53);
  }
  ao *= 1.-side*wall*.32*falloff(high*2.8);
  ao *= 1.-.29*falloff((19.8-max(abs(p.x),abs(p.z)))*1.4)*abs(n.y);
  vec3 reflected = specular*.32;
  vec3 lamps = vec3(0.);
  if (n.y < -.9 && i==0 && high<.05) {
    lamps = vec3(3.6,3.3,2.94)*entryLights(p.xz,.003);
  }
  #ifdef LIBRARY_SLAB
    if (n.y > .8) {
      // Match the 620 mm stone grid and half-course offset at the stair.
      // The upper galleries retain their own 800 mm module.
      vec2 tile = i==0 ? (p.xz+vec2(0.,.31))/.62 : p.xz/.8;
      vec2 span = max(vec2(.0001),fwidth(tile));
      vec2 delta = fract(tile)-.5;
      vec2 line = 1.-smoothstep(.004-.65*span,.004+.65*span,.5-abs(delta));
      line *= min(vec2(1.),.012/span);
      float seam = max(line.x,line.y);
      float slab = textureLod(campusGrain,(floor(tile)+.5)/256.,0.).a-.5;
      base *= (1.+.12*slab)*(1.-.65*seam);
      vec2 slope = (fine.gb-.5)*.012 - sign(delta)*line*.032;
      vec3 ray = reflect(-viewDir,normalize(vec3(slope.x,1.,slope.y)));
      reflected = polished(p,ray,high,.052+.024*stone+.031*slab+.092*seam)*(1.-.71*seam);

      // Keep the feet of objects dark and broaden the penumbra gradually.
      vec2 st = p.xz/64.+.5;
      int layer = min(i,2);
      vec3 contact = textureLod(libraryPlan,st,.05).rgb*.53
                   + textureLod(libraryPlan,st,2.3).rgb*.45
                   + textureLod(libraryPlan,st,4.3).rgb*.49;
      ao *= max(.16,1.-contact[layer]);
    } else if (n.y < -.8) {
      lamps += vec3(3.6,3.23,2.78)*cove(p.xz,.004);
    }
  #else
    // Cladding behind reception, following the .808 m courses in _reception.
    if (i==0 && abs(p.z+13.85)<.01 && abs(n.z)>.9) {
      vec2 panel = (p.xy-vec2(0.,.21))/vec2(1.42,.808);
      vec2 width = max(vec2(.001),fwidth(panel));
      vec2 mortar = 1.-smoothstep(vec2(0.),width,abs(fract(panel+.5)-.5));
      mortar *= min(vec2(1.),.014/width);
      base *= vec3(1.57,1.57,1.72)*(1.-.25*max(mortar.x,mortar.y));
    }
    if (veneer) {
      // Vertical grain and narrow express joints around the curved veneers.
      float phase = atan(p.z,p.x)*(40./6.2831853);
      vec2 wood = vec2(p.x+p.z,p.y);
      // The first ten steps fan out 350 mm per side (yibin_atrium._flare).
      float splay = p.x<0. && p.z>0. && i==0
        ? .35*(1.-smoothstep(17.5,20.,phase)) : 0.;
      if (abs(r-10.4)<.22 || abs(r-7.79+splay)<.14 || abs(r-10.23-splay)<.14) {
        wood.x = phase;
        float joint = abs(fract(phase)-.5);
        base *= 1.-.31*(1.-smoothstep(.001,.013,joint));
      }
      vec4 fibres = texture2D(campusGrain,wood*vec2(1.35,.127));
      if (r>7.6 && r<10.6) base *= vec3(1.,.945,1.35);
      base *= 1.+.213*(fibres.r-.5);
      reflected += vec3(.086,.071,.057)*pow(1.-clamp(dot(n,viewDir),0.,1.),3.);
    }
  #endif
  return (base*incident + reflected)*ao + lamps;
}
`;

function enhanceAtrium(T, root, grain, options) {
  let floor;
  root.traverse(obj => {
    if (obj.isMesh && obj.material.name === 'lib_grey' && /图书馆/.test(obj.name + obj.parent?.name)) floor = obj;
  });
  if (!floor) return;
  const inverse = floor.matrixWorld.clone().invert();
  const parts = floor.parent.children.filter(obj =>
    obj.isMesh && obj.material.isMeshStandardMaterial &&
    /^(lib_.*|yb_(marble|shadow|stacks|strata|rubber|screen|ivory|sand)|white|silver|steel)$/.test(obj.material.name));
  const plan = atriumPlan(T,parts,inverse,options);
  // The same transparent material covers the reading room and the dome.
  // Restrict the diffuse transmission and fine ribs to its inside face.
  const pane = floor.parent.children.find(o => o.material?.name === 'glass_room0_library');
  if (pane) {
    const m = pane.material = pane.material.clone();
    m.customProgramCacheKey = () => 'yibin-skylight';
    m.onBeforeCompile = shader => {
      shader.uniforms.libraryInverse = { value: inverse };
      shader.fragmentShader = 'uniform mat4 libraryInverse;\n' + shader.fragmentShader.replace(
        '#include <opaque_fragment>', `
        vec3 delta = vViewPosition*mat3(viewMatrix);
        vec3 p = (libraryInverse*vec4(cameraPosition-delta,1.)).xyz;
        if (p.y>40. && delta.y<0.) {
          float r = length(p.xz);
          float ring = abs(fract(r/1.815+.5)-.5)*1.815;
          float spoke = abs(sin(12.*atan(p.z,p.x)))*r/12.;
          float frame = 1.-smoothstep(.01,.096,min(ring,spoke));
          outgoingLight = vec3(.64,1.03,1.48)*(1.-frame*.68)*(1.-.032*r);
          diffuseColor.a = .86;
        }
        #include <opaque_fragment>`);
    };
  }
  for (const obj of parts) {
    // Stone and metal materials are shared by other landmarks. Only assign
    // the derived materials to the library's own glTF primitives.
    const m = obj.material = obj.material.clone();
    const slab = /^lib_(grey|white)$/.test(m.name);
    const wood = /^lib_(honey|beech|maple|inlay|ash)$/.test(m.name);
    if (m.name === 'lib_halo') m.emissiveIntensity *= 2.6;
    if (m.name === 'yb_screen') m.emissive.copy(m.color).multiplyScalar(.82);
    m.campusGrain = grain;
    m.libraryPlan = plan;
    m.customProgramCacheKey = () => slab ? 'yibin-atrium-slab' : 'yibin-atrium';
    m.onBeforeCompile = shader => {
      shader.uniforms.campusGrain = { value: grain };
      shader.uniforms.libraryPlan = { value: plan };
      shader.uniforms.libraryInverse = { value: inverse };
      shader.uniforms.storey = { value: levels };
      shader.uniforms.veneer = { value: wood };
      shader.fragmentShader = (slab ? '#define LIBRARY_SLAB\n' : '') + atrium + shader.fragmentShader.replace(
        '#include <opaque_fragment>', `
        vec3 wp = cameraPosition - vViewPosition*mat3(viewMatrix);
        vec3 lp = (libraryInverse*vec4(wp,1.)).xyz;
        bool foyer = lp.y<4.32 && lp.x > -20.08 && lp.x < 26.54 && abs(lp.z) < 28.6;
        if (lp.y>.17 && lp.y<39.14 && (foyer || max(abs(lp.x),abs(lp.z))<20.08)) {
          mat3 axes = mat3(libraryInverse)*transpose(mat3(viewMatrix));
          outgoingLight = shadeLibrary(lp,normalize(axes*normal),normalize(axes*vViewPosition),
                          diffuseColor.rgb,reflectedLight.indirectSpecular) + totalEmissiveRadiance;
        }
        #include <opaque_fragment>`);
    };
  }
}

// The enclosed auditorium receives no direct sunlight. Shade in metres from
// the audience floor, including the repeated chairs after GPU instancing.
function enhanceTheatre(T, root, grain, options) {
  let floor;
  const chairs = [], materials = new Set();
  root.traverse(obj => {
    if (!obj.isMesh || !obj.material.isMeshStandardMaterial) return;
    const tag = obj.material.name;
    if (!/^(theatre_|stage_|yb_seat_)/.test(tag) || !/礼堂/.test(obj.name + obj.parent?.name)) return;
    materials.add(obj.material);
    if (tag === 'theatre_carpet') floor = obj;
    if (tag.startsWith('yb_seat_velour')) chairs.push(obj);
  });
  if (!floor || !chairs.length) return;
  const inverse = floor.matrixWorld.clone().invert();
  // Project the seat centres onto the carpet once, not on each camera move.
  const sheet = document.createElement('canvas');
  sheet.width = sheet.height = 512;
  const c = sheet.getContext('2d',options);
  c.setTransform(16,0,0,16,320,256);
  const p = new T.Vector3();
  for (const chair of chairs) {
    p.setFromMatrixPosition(chair.matrixWorld).applyMatrix4(inverse);
    const z = p.z + 4.614;
    const shade = c.createRadialGradient(p.x,z,0,p.x,z,.72);
    shade.addColorStop(0,'#fff');
    shade.addColorStop(.48,'rgba(255,255,255,.81)');
    shade.addColorStop(1,'rgba(255,255,255,0)');
    c.fillStyle = shade;
    c.fillRect(p.x-.72,z-.72,1.44,1.44);
  }
  const seats = new T.CanvasTexture(sheet);
  seats.flipY = false;
  for (const m of materials) {
    const tag = m.name;
    const finish = tag === 'theatre_carpet' ? 1 : /^(theatre_oak|stage_panel)/.test(tag) ? 2 :
      tag === 'stage_maple' ? 3 : tag.startsWith('yb_seat') ? 4 : 0;
    m.campusGrain = grain;
    m.theatreSeats = seats;
    m.customProgramCacheKey = () => 'yibin-theatre';
    m.onBeforeCompile = shader => {
      shader.uniforms.campusGrain = { value: grain };
      shader.uniforms.theatreSeats = { value: seats };
      shader.uniforms.theatreInverse = { value: inverse };
      shader.uniforms.finish = { value: finish };
      shader.vertexShader = 'varying float localHeight;\n' + shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\nlocalHeight = position.y;');
      shader.fragmentShader = `
        uniform sampler2D campusGrain, theatreSeats;
        uniform mat4 theatreInverse;
        uniform int finish;
        varying float localHeight;
      ` + shader.fragmentShader.replace('#include <opaque_fragment>', `
        mat3 axes = mat3(theatreInverse)*transpose(mat3(viewMatrix));
        vec3 n = normalize(axes*normal);
        vec3 v = normalize(axes*vViewPosition);
        vec3 p = (theatreInverse*vec4(cameraPosition,1.)).xyz - axes*vViewPosition;
        p.z += 4.614;
        // Broad warm ceiling banks, a cooler reflected fill and a falloff
        // into the side curtains. Light follows the room, never the camera.
        vec3 key = normalize(vec3(-.36,.89,-.28));
        float side = abs(p.z);
        float high = smoothstep(2.,14.,p.y);
        float lit = .37 + .59*max(0.,dot(n,key)) + .16*n.y;
        lit += high*(.36+.21*cos(.96*p.x)*cos(1.43*p.z));
        lit *= 1.-.31*smoothstep(10.,13.8,side);
        lit *= .66+.34*smoothstep(-18.8,-15.,p.x);
        lit += .32*exp(-.04*pow(abs(p.x-11.),2.))*(1.-high);
        lit *= 1.-smoothstep(12.,24.,p.x)*(.46+.34*smoothstep(6.,9.,side));
        vec3 base = diffuseColor.rgb;
        if (finish==1) {
          float contact = texture2D(theatreSeats,(p.xz+vec2(20.,16.))/32.).r;
          lit *= 1.-.78*contact;
          base *= .93+.14*texture2D(campusGrain,p.xz*.53).a;
        } else if (finish==2 || finish==3) {
          vec2 wood = finish==2 ? vec2(p.x+p.z,p.y) : p.zx;
          base *= .79+.37*texture2D(campusGrain,wood*vec2(.084,1.4)).r;
          if (finish==3) {
            float strip = wood.y/.123;
            base *= .91+.09*fract(floor(strip)*.628);
            lit *= 1.-.23*(1.-smoothstep(0.,.028+fwidth(strip),abs(fract(strip)-.5)));
          }
        } else if (finish==4) {
          lit *= .19+.81*smoothstep(.05,1.05,localHeight);
          base += .044*pow(1.-clamp(dot(n,v),0.,1.),3.);
        }
        outgoingLight = base*lit*vec3(1.08,.94,.83) + .24*reflectedLight.indirectSpecular
          + totalEmissiveRadiance;
        #include <opaque_fragment>`);
    };
  }
}

const types = {
  mountain: 'HILL', grass: 'LAWN', yb_sedge: 'LAWN',
  paving: 'PAVING', asphalt: 'TARMAC', kerb: 'ROCK', sandstone: 'ROCK',
  walk_plank: 'TIMBER',
  water: 'LAKE', 'Botany.sprigs': 'LEAVES', 'Botany.bark': 'LEAVES',
};

// The interior meshes have no UVs in the web export. Resolve finishes on
// the local metre grid so they remain attached when the camera moves.
function roomFinishes(root, grain) {
  const done = new Set();
  root.traverse(obj => {
    const m = obj.material;
    if (!obj.isMesh || !m?.isMeshStandardMaterial || done.has(m) || m.map || m.transparent) return;
    const name = m.name;
    if (!/^(ybi_|ybh_|pdi_)/.test(name)) return;
    done.add(m);
    if (/led|lamp_warm|menu_glow|exit_green/.test(name)) {
      m.emissive.copy(m.color);
      m.emissiveIntensity = 1.8;
      return;
    }
    const finish = /oak|walnut|mahogany|ash|beech|elm|birch|timber/.test(name) ? 1
      : /terrazzo|read_tile|floor_tile|marble_cream|ch_aisle/.test(name) ? 2
      : /velvet|curtain|weave|ch_seat|carpet/.test(name) ? 3 : 0;
    if (!finish) return;
    m.campusGrain = grain;
    m.customProgramCacheKey = () => 'cdtu-room';
    m.onBeforeCompile = shader => {
      shader.uniforms.roomGrain = {value: grain};
      shader.uniforms.roomFinish = {value: finish};
      shader.vertexShader = 'varying vec3 roomLocal;\n' + shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\nroomLocal = position;');
      shader.fragmentShader = `
        varying vec3 roomLocal;
        uniform sampler2D roomGrain;
        uniform int roomFinish;
      ` + shader.fragmentShader.replace('#include <color_fragment>', `
        #include <color_fragment>
        vec3 rn = abs(cross(dFdx(roomLocal), dFdy(roomLocal)));
        vec2 uv = rn.y > max(rn.x,rn.z) ? roomLocal.xz :
          (rn.x > rn.z ? roomLocal.zy : roomLocal.xy);
        float variation = texture2D(roomGrain, uv * .27).r - .5;
        if (roomFinish == 1) {
          vec2 strip = uv * vec2(.26, 2.8);
          strip.y += .055 * variation;
          float band = texture2D(roomGrain, strip).r - .5;
          diffuseColor.rgb *= 1. + .31 * band + .25 * variation;
        } else if (roomFinish == 2) {
          vec2 panel = uv / 1.2;
          vec2 width = max(vec2(.0001),fwidth(panel));
          vec2 seam = (1.-smoothstep(vec2(0.),width,abs(fract(panel+.5)-.5))) * min(vec2(1.),.006/width);
          float fleck = texture2D(roomGrain, uv * .84).a - .5;
          diffuseColor.rgb *= .93 + .19*variation + .20*fleck - .33*max(seam.x,seam.y);
        } else {
          float nap = texture2D(roomGrain,uv*1.65).a - .5;
          diffuseColor.rgb *= .87 + .23*variation + .32*nap;
        }
      `);
    };
  });
}

export function enhanceTerrain(THREE, root, software = false) {
  // Unknown third-party GLBs keep their own materials.
  const materials = new Set(), decks = [];
  root.updateMatrixWorld(true);
  root.traverse(obj => {
    if (obj.isMesh && obj.material.isMeshStandardMaterial && Object.hasOwn(types, obj.material.name)) {
      if (obj.material.name === 'walk_plank') {
        if (/折形栈道/.test(obj.name + obj.parent?.name)) decks.push(obj);
      } else materials.add(obj.material);
    }
  });
  const hill = [...materials].find(m => m.name === 'mountain');
  const yibinTerrain = Boolean(hill && !hill.campusGrain && !hill.map && [...materials].some(m => m.name === 'yb_sedge'));
  const flatCampus = !hill && [...materials].some(m => m.name === 'grass' && !m.campusGrain && !m.map) &&
    [...materials].some(m => m.name === 'asphalt' || m.name === 'paving');
  if (!yibinTerrain && !flatCampus) return;
  const planSpan = yibinTerrain ? 1024 : 1400;
  // Only framed primitives can use this shader. Keep their shared materials
  // batchable by prepare() even if another node also uses the plain wood.
  const finishes = new Map();
  for (const obj of decks) {
    if (!plankFrame(THREE,obj.geometry)) continue;
    const source = obj.material;
    if (!finishes.has(source)) finishes.set(source,source.clone());
    obj.material = finishes.get(source);
    materials.add(obj.material);
  }
  const grain = grainTexture(THREE);
  roomFinishes(root, grain);
  // Prefer CPU-backed canvases for these dense Path2D masks on software
  // WebGL. SwiftShader can take longer to rasterize them than the scene.
  const options = { alpha: false };
  if (software) options.willReadFrequently = true;
  if (yibinTerrain) {
    enhanceAtrium(THREE, root, grain, options);
    enhanceTheatre(THREE, root, grain, options);
  }
  const plan = shadeTexture(THREE, root, options, planSpan);
  const lakeShader = lake(matchMedia('(pointer: coarse)').matches ? 8 : 12);
  for (const m of materials) {
    const kind = types[m.name];
    const foliage = kind === 'LEAVES';
    const code = foliage ? mist : kind === 'LAKE' ? lakeShader : kind === 'TIMBER' ? timber :
      kind === 'LAWN' || kind === 'HILL' ? vegetation : mineral;
    // Enumerable references allow the viewer to dispose these like other maps.
    m.campusGrain = grain;
    m.campusPlan = plan;
    m.customProgramCacheKey = () => (yibinTerrain ? 'yibin-ground-' : 'pidu-ground-') + kind;
    m.onBeforeCompile = shader => {
      shader.uniforms.campusGrain = { value: grain };
      shader.uniforms.campusPlan = { value: plan };
      shader.uniforms.campusPlanSpan = { value: planSpan };
      if (kind === 'TIMBER') {
        shader.vertexShader = 'attribute vec4 plankFrame;\nvarying vec4 vPlank;\n' + shader.vertexShader.replace(
          '#include <begin_vertex>', '#include <begin_vertex>\nvPlank = plankFrame;');
        shader.fragmentShader = 'varying vec4 vPlank;\n' + shader.fragmentShader;
      }
      shader.fragmentShader = '#define CAMPUS_' + kind + '\n' + surface + shader.fragmentShader.replace(
        '#include <normal_fragment_maps>',
        `#include <normal_fragment_maps>
        vec3 wp = cameraPosition - (vec4(vViewPosition,0.) * viewMatrix).xyz;
        ${code}
        ${foliage ? '' : `
          float contact = texture2D(campusPlan, planUV(wp.xz)).r;
          diffuseColor.rgb *= 1. - contact * (1.-smoothstep(1.,4.,wp.y));
        `}`
      );
    };
    m.needsUpdate = true;
  }
}
