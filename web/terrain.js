// Yibin, Three.js r180. Work in metres (+Y up, north at -Z). Deriving surface
// coordinates from view position also works on the viewer's later GPU instances.
// Two shared local textures, no fetch, render target, animation loop or new mesh.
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
function shadeTexture(T, root) {
  const mobile = matchMedia('(pointer: coarse)').matches;
  const size = mobile ? 1024 : 2048;
  const sheet = document.createElement('canvas');
  sheet.width = sheet.height = size;
  const c = sheet.getContext('2d', { alpha: false });
  const scale = size / 1024;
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
      if (Math.abs(e[12]) > 510 || Math.abs(e[14]) > 510 || e[13] > 3) return;
      if (!g.boundingBox) g.computeBoundingBox();
      const box = g.boundingBox;
      const s = Math.hypot(e[0],e[1],e[2]);
      const radius = Math.max(.52, (box.max.x-box.min.x + box.max.z-box.min.z) * .25 * s);
      plants.push([e[12], e[14], radius, box.max.y * s]);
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
vec2 planUV(vec2 p) { return p * (1.0 / 1024.0) + 0.5; }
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
  return mix(vec3(.049,.103,.028), vec3(.191,.242,.073), age)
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
    diffuseColor.rgb *= .73 + .65*(wear-.5) + specks*1.45;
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

const types = {
  mountain: 'HILL', grass: 'LAWN', yb_sedge: 'LAWN',
  paving: 'PAVING', asphalt: 'TARMAC', kerb: 'ROCK', sandstone: 'ROCK',
  water: 'LAKE', 'Botany.sprigs': 'LEAVES', 'Botany.bark': 'LEAVES',
};

export function enhanceTerrain(THREE, root) {
  // Unknown third-party GLBs keep their own materials.
  const materials = new Set();
  root.updateMatrixWorld(true);
  root.traverse(obj => {
    if (obj.isMesh && obj.material.isMeshStandardMaterial && Object.hasOwn(types, obj.material.name)) {
      materials.add(obj.material);
    }
  });
  const hill = [...materials].find(m => m.name === 'mountain');
  if (!hill || hill.campusGrain || hill.map || ![...materials].some(m => m.name === 'yb_sedge')) return;
  const grain = grainTexture(THREE);
  const plan = shadeTexture(THREE, root);
  const lakeShader = lake(matchMedia('(pointer: coarse)').matches ? 8 : 12);
  for (const m of materials) {
    const kind = types[m.name];
    const foliage = kind === 'LEAVES';
    const code = foliage ? mist : kind === 'LAKE' ? lakeShader :
      kind === 'LAWN' || kind === 'HILL' ? vegetation : mineral;
    // Enumerable references allow the viewer to dispose these like other maps.
    m.campusGrain = grain;
    m.campusPlan = plan;
    m.customProgramCacheKey = () => 'yibin-ground-' + kind;
    m.onBeforeCompile = shader => {
      shader.uniforms.campusGrain = { value: grain };
      shader.uniforms.campusPlan = { value: plan };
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
