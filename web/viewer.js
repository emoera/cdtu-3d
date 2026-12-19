import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from './walking.js?v=ca288308d4e7df0c';
import { enhanceTerrain } from './terrain.js?v=f149b6a23c790f72';
import { contactPass } from './ambient.js?v=a8456d93c9c70bf1';

const $ = selector => document.querySelector(selector);
const canvas = $('#campus');
const message = $('#message');
const pages = document.documentElement.dataset.pages === 'yibin';
const camera = new THREE.PerspectiveCamera(49, 1, .08, 6500);
camera.rotation.order = 'YXZ';
const renderer = new THREE.WebGLRenderer({
  canvas, antialias: true, logarithmicDepthBuffer: true, powerPreference: 'high-performance',
});
const gl = renderer.getContext();
const info = gl.getExtension('WEBGL_debug_renderer_info');
const software = /SwiftShader|llvmpipe|softpipe|Microsoft Basic Render Driver/i.test(
  gl.getParameter(info?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER)
);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.04;
renderer.shadowMap.enabled = !matchMedia('(pointer: coarse)').matches;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.shadowMap.autoUpdate = false;
// Keep the single-pass path on phones, limited-memory devices and
// software WebGL. A query switch makes both paths reproducible for review.
const ao = new URLSearchParams(location.search).get('ao');
const budget = !software && renderer.shadowMap.enabled && (navigator.deviceMemory ?? 8) >= 6;
const contacts = (ao === '1' || (ao !== '0' && budget)) && contactPass(renderer);
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0xd6e3ea, .00064);
const sun = new THREE.DirectionalLight(0xffefcd, 2.45);
sun.position.set(580, 820, 305);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -590, right: 590, bottom: -590, top: 590, near: 5, far: 2100 });
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.bias = -.00012;
sun.shadow.normalBias = .24;
scene.add(sun, new THREE.HemisphereLight(0xf3faff, 0xc1c2a9, 1.42));

// A light probe for the Web PBR materials, independent of viewing direction.
const sky = document.createElement('canvas');
sky.width = 1024;
sky.height = 512;
const ctx = sky.getContext('2d');
const gradient = ctx.createLinearGradient(0, 0, 0, sky.height);
for (const [stop, colour] of [[0, '#4583ad'], [.28, '#80b6e1'], [.51, '#e5eee9'],
  [.58, '#b6c4b4'], [.72, '#667962'], [1, '#7c776a']]) gradient.addColorStop(stop, colour);
ctx.fillStyle = gradient;
ctx.fillRect(0, 0, sky.width, sky.height);
// The sky is a direction field on the sphere. Sampling an elevated cloud
// layer along each ray avoids the poles and the equirectangular seam.
function cloudLayer(ctx, w, h) {
  const image=ctx.getImageData(0,0,w,h);
  const pixels=image.data;
  const table=new Float32Array(256*256);
  let seed=271;
  for (let i=0;i<table.length;i++) {
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    table[i]=seed/4294967296;
  }
  const at=(x,y)=>table[(x&255)+((y&255)<<8)];
  const smooth=t=>t*t*(3-2*t);
  function value(x,y) {
    const i=Math.floor(x),j=Math.floor(y);
    const a=smooth(x-i),b=smooth(y-j);
    return (at(i,j)*(1-a)+at(i+1,j)*a)*(1-b)+(at(i,j+1)*(1-a)+at(i+1,j+1)*a)*b;
  }
  const light=sun.position.clone().normalize();
  for(let row=0;row<h/2;row++) {
    const alt=(.5-(row+.5)/h)*Math.PI;
    const z=Math.sin(alt),radius=Math.cos(alt);
    for(let col=0;col<w;col++) {
      const az=(2*(col+.5)/w-1)*Math.PI;
      const x=Math.cos(az)*radius,y=Math.sin(az)*radius;
      let a=2.2*x/(z+.12),b=1.75*y/(z+.12);
      let density=0,weight=.54;
      for(let i=0;i<6;i++) {
        density+=value(a,b)*weight;
        [a,b]=[1.72*a-1.18*b+2,1.18*a+1.72*b-7];
        weight*=.49;
      }
      const cover=smooth(THREE.MathUtils.clamp((density-.445)*4.2,0,1))*Math.min(z*7,1);
      const forward=Math.max(0,x*light.x+z*light.y+y*light.z);
      const haze=Math.pow(forward,12)*.45+Math.pow(forward,150)*.6;
      const idx=(col+row*w)*4;
      for(let j=0;j<3;j++) {
        const tint=250-j*2;
        const tone=pixels[idx+j]*(1-cover)+tint*cover;
        pixels[idx+j]=tone+(tint-tone)*haze;
      }
    }
  }
  ctx.putImageData(image,0,0);
}
cloudLayer(ctx,sky.width,sky.height);
const skyMap = new THREE.CanvasTexture(sky);
skyMap.colorSpace = THREE.SRGBColorSpace;
skyMap.mapping = THREE.EquirectangularReflectionMapping;
scene.background = scene.environment = skyMap;
scene.environmentIntensity = .55;

// Metres, +X east, +Y up, -Z north. Camera coordinates follow yibin_camera.py.
// Y48 drawing coordinates (11,-112) towards (73,26), converted to glTF metres.
const training = ['西南实训楼', [-174.532, 68, 116.88], [-315.573, 8, 171.611], false, 32, 0];
const stadium = ['田径场', [-53, 40, -235], [-154, 0, -285]];
const views = [
  // pose(91 + 180*i) from yibin_camera.py. Eye, aim, walk, 36 mm-gate lens, roll.
  ['山谷全景', [960.03336, 394.53253, -13.04901], [-10.84079, -32.25730, 154.67346], false, 29, 0.00054017],
  ['大学路正轴', [573.83566, 68.36600, 169.86663], [99.72754, 34.31976, -5.32282], false, 37, -0.00054601],
  ['校门题字', [390.44798, 2.25851, 103.83146], [360.19230, 3.67744, 89.36708], true, 37, 0.00056592],
  ['校徽广场', [345.40241, 1.80564, 87.16670], [280.11770, 5.03769, 61.92917], true, 44, -0.00027841],
  ['图书馆', [187.35951, 2.45895, 27.21832], [133.73548, 19.65723, 7.12979], false, 25, 0.00058482],
  ['博翠湖', [-63.86460, 1.09554, -152.89703], [4.73202, 3.60521, 0.83639], false, 27, -0.00005183],
  ['活动中心', [-34.07778, 1.99683, -95.57389], [-121.42814, 7.83225, -114.54956], false, 31, 0.00007056],
  ['湖区回望', [-162.44100, 50.67920, 46.64056], [-51.62617, 6.14024, -10.45930], false, 24, 0.00047963],
];
let campus, paths, walk = false, protect = false, dirty = true, loading = 0;
const held = new Set();
const surfaces = [];
const ground = new THREE.Raycaster();
const down = new THREE.Vector3(0, -1, 0);
function eyeHeight() {
  ground.set(new THREE.Vector3(camera.position.x, 400, camera.position.z), down);
  return (ground.intersectObjects(surfaces, false)[0]?.point.y ?? 0) + 1.65;
}
function updateGuard() {
  $('#guard').hidden = !walk || !paths?.available;
  $('#guard').setAttribute('aria-pressed', String(protect));
  $('#guard').textContent = protect ? '防穿越 · 开' : '防穿越 · 关';
  $('#status').textContent = '';
}
function land() {
  const p = camera.position;
  const spot = protect ? paths.land(p.x,p.z,p.y) : paths?.sample(p.x,p.z,false,p.y);
  if (protect && !spot) { preset(3); return; }
  if (spot) {
    if (p.x !== spot.x || p.z !== spot.z) $('#status').textContent = '已移至附近地面';
    else if (spot.crossing) $('#status').textContent = '桥面';
    p.x = spot.x;
    p.z = spot.z;
  }
  p.y = spot?.y ?? eyeHeight();
}
function mode(onFoot, preserveView = false) {
  held.clear();
  walk = onFoot;
  protect = walk && Boolean(paths?.available);
  updateGuard();
  if (!preserveView) {
    // An aerial preset may be several hundred metres beyond the boundary.
    // In that case, start walking in the square instead of on an outer hill.
    if (walk && (camera.position.x < -450 || camera.position.x > 455 ||
                 camera.position.z < -425 || camera.position.z > 455)) {
      preset(3);
      return;
    }
    if (walk) land();
    else camera.position.y = Math.max(camera.position.y, 54);
    camera.rotation.x = walk ? 0 : -.32;
  }
  $('#walk').setAttribute('aria-pressed', String(walk));
  $('#fly').setAttribute('aria-pressed', String(!walk));
  $('.vertical').hidden = walk;
  dirty = true;
}
function preset(index) {
  const [, pos, target, onFoot, lens, roll] = views[index];
  camera.position.fromArray(pos);
  camera.lookAt(...target);
  if (lens) camera.rotation.z = roll;
  focalLength = lens;
  updateProjection();
  $('#view').value = String(index);
  if (pages) $('#atlas').href = index===14 ? '../' : '../?view=' + ([6,8,5,1,7,1][index-8] ?? index+1);
  mode(Boolean(onFoot), true);
}
// URL fragments stay in the browser. Explicitly copying a view never posts it.
function setupSharing(hash) {
  const format = /^#p=([afw]),([-0-9.,]+)$/;
  const match = hash.length < 96 && hash.match(format);
  if (match) {
    const fields = match[2].split(',');
    const [x,y,z,tilt,yaw] = fields.map(Number);
    if (fields.length===5 && fields.every(v => /^-?\d+(?:\.\d+)?$/.test(v)) &&
        Math.abs(x)<6000 && Math.abs(z)<6000 && y>0 && y<=1400 &&
        Math.abs(tilt)<=1.58 && Math.abs(yaw)<=3.15) {
      mode(match[1] !== 'a',true);
      camera.position.set(x,y,z);
      camera.rotation.set(tilt,yaw,camera.rotation.z,'YXZ');
      if (walk) {
        protect = match[1]==='w' && !!paths?.available;
        updateGuard();
        if (protect) {
          // The preset lenses are at different heights from a walking eye.
          // Keep the exact lens position unless it would put us in an obstacle.
          const spot=paths.sample(x,z,true,y);
          if (spot.blocked || (spot.y!==null && Math.abs(y-spot.y)>1)) land();
        }
      }
    }
  }
  $('#sharing').hidden=false;
  const button = document.createElement('button');
  button.type = 'button';
  button.id = 'share';
  button.setAttribute('aria-label','复制当前机位链接');
  button.title = '复制当前机位链接';
  button.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/></svg><span>复制机位</span>';
  $('#atlas').after(button);
  let toast;
  button.onclick=async()=>{
    const p=camera.position, r=camera.rotation;
    const url=new URL(location.href);
    url.searchParams.set('view',String($('#view').value==='14' ? 29 : 1+Number($('#view').value)));
    const values=[p.x,p.y,p.z,r.x,Math.atan2(Math.sin(r.y),Math.cos(r.y))];
    url.hash='p='+(walk?(protect?'w':'f'):'a')+','+values.map((v,i)=>v.toFixed(i<3?3:5)).join(',');
    history.replaceState(null,'',url);
    try {
      await navigator.clipboard.writeText(url.href);
      $('#toast').textContent='已复制当前机位链接';
      $('#toast').hidden=false;
      clearTimeout(toast);
      toast=setTimeout(()=>{$('#toast').hidden=true},2400);
    } catch {
      window.prompt('复制当前机位链接',url.href);
    }
  };
}
let focalLength;
function updateProjection() {
  // Match the film gate on 16:9, then keep the full width on narrower
  // screens until further expansion would give a distorted portrait view.
  const a = camera.aspect;
  camera.fov = focalLength
    ? Math.min(88, 2 * THREE.MathUtils.radToDeg(Math.atan(18 / (focalLength * Math.min(a, 16/9)))))
    : THREE.MathUtils.clamp(49 / Math.sqrt(a / 1.25), 47, 81);
  camera.updateProjectionMatrix();
}
function resize() {
  camera.aspect = innerWidth / innerHeight;
  updateProjection();
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6, Math.sqrt(2600000 / (innerWidth * innerHeight))));
  renderer.setSize(innerWidth, innerHeight, false);
  dirty = true;
}
resize();
window.addEventListener('resize', resize);

// Each glTF primitive may be shared by hundreds of nodes. Batch opaque static
// parts by mesh, material and spatial cell so an unseen grove can be culled.
function prepare(source) {
  const batches = new Map();
  const panes = new Set();
  const group = new THREE.Group();
  const floor = [];
  let primitives = 0;
  source.updateMatrixWorld(true);
  source.traverse(obj => {
    if (!obj.isMesh) return;
    ++primitives;
    const pane=obj.material;
    if (/^(glass|yb_glasscap)/.test(pane.name) && !panes.has(pane)) {
      if (/^glass_ys_hall(?:[._]\d+)?$/.test(pane.name)) {
        Object.assign(pane, { transparent: true, opacity: .32, depthWrite: false,
          side: THREE.DoubleSide, roughness: .12, metalness: .16 });
      } else {
        pane.roughness=.115;
        pane.metalness=.49;
      }
      pane.envMapIntensity=1.22;
      panes.add(pane);
    }
    const m = obj.material;
    const p = obj.matrixWorld.elements;
    const canBatch = !m.transparent && !obj.isSkinnedMesh && !obj.isInstancedMesh &&
      !obj.morphTargetInfluences && obj.matrixWorld.determinant() > 0;
    const key = canBatch ? [obj.geometry.uuid, m.uuid, Math.floor(p[12] / 240),
      Math.floor(p[14] / 240)].join('/') : obj.uuid;
    if (!batches.has(key)) batches.set(key, []);
    batches.get(key).push(obj);
  });
  if (!primitives) throw new Error('GLB 中没有可显示的网格。');
  for (const objects of batches.values()) {
    const first = objects[0];
    let mesh;
    if (objects.length === 1) {
      mesh = first.clone(false);
      mesh.matrix.copy(first.matrixWorld);
      mesh.matrixAutoUpdate = false;
    } else {
      mesh = new THREE.InstancedMesh(first.geometry, first.material, objects.length);
      objects.forEach((obj, i) => mesh.setMatrixAt(i, obj.matrixWorld));
      mesh.computeBoundingSphere();
    }
    mesh.name = first.name;
    // Flat roadway and paint layers receive shadows without shadowing each
    // other a few millimetres below. The mountain surface is outside the map.
    const terrain = /^(草地与市政退界|车行路|石材广场及步道|亲水步道|博翠湖.*双池|滨岸|宜宾.*远山)/.test(mesh.name);
    mesh.castShadow = !terrain && !first.material.transparent && !mesh.name.startsWith('交通标线');
    mesh.receiveShadow = true;
    group.add(mesh);
    if (terrain) floor.push(mesh);
  }
  group.updateMatrixWorld(true);
  return { group, floor, primitives };
}
function release(group) {
  const resources = new Set();
  group.traverse(obj => {
    if (!obj.isMesh) return;
    if (obj.isInstancedMesh) obj.dispose();
    resources.add(obj.geometry);
    resources.add(obj.material);
    for (const property of Object.values(obj.material)) {
      if (property?.isTexture) resources.add(property);
    }
  });
  for (const resource of resources) {
    resource.dispose();
    if (resource.isTexture) resource.image?.close?.();
  }
}

const manager = new THREE.LoadingManager();
manager.setURLModifier(url => {
  if (/^(blob:|data:)/.test(url)) return url;
  throw new Error('请打开已内嵌纹理的单文件 GLB。');
});
const loader = new GLTFLoader(manager);
class PagesError extends Error {}

async function pagesModel() {
  message.classList.add('loading');
  message.textContent = '正在下载校园模型…';
  const revision = new URL(import.meta.url).searchParams.get('v');
  const url = new URL('../outputs/yibin/CDTU-Yibin.glb.gz', document.baseURI);
  if (revision) url.searchParams.set('v', revision);
  const response = await fetch(url);
  if (!response.ok) throw new PagesError('模型下载失败，请稍后重试或返回图集。');
  let source = response;
  if (response.body && typeof TransformStream === 'function') {
    // Fetch returns decoded bytes when the server sets Content-Encoding.
    const total = response.headers.has('Content-Encoding') ? 0 : Number(response.headers.get('Content-Length'));
    let size = 0, lastUpdate = -Infinity;
    source = new Response(response.body.pipeThrough(new TransformStream({
      transform(chunk, controller) {
        size += chunk.byteLength;
        if (performance.now() - lastUpdate > 160 || size === total) {
          const amount = total && size <= total ? Math.floor(100 * size / total) + '%'
            : (size / 1e6).toFixed(1) + ' MB';
          message.textContent = '正在下载校园模型 · ' + amount;
          lastUpdate = performance.now();
        }
        controller.enqueue(chunk);
      },
    })));
  }
  const bytes = await source.arrayBuffer();
  // A static host can deliver either a gzip file or a decoded GLB at this URL.
  if (bytes.byteLength < 2 || new DataView(bytes).getUint16(0) !== 0x1f8b) return bytes;
  let decoder;
  try {
    decoder = new DecompressionStream('gzip');
  } catch {
    throw new PagesError('此浏览器无法解压校园模型。请更新浏览器，或返回图集查看校园渲染图。');
  }
  message.textContent = '正在解压校园模型…';
  return new Response(new Response(bytes).body.pipeThrough(decoder)).arrayBuffer();
}

async function load(file) {
  const token = ++loading;
  message.hidden = false;
  message.textContent = file ? '正在读取本地文件…' : '正在读取宜宾校区模型…';
  try {
    let bytes;
    if (pages) bytes = await pagesModel();
    else if (file) bytes = await file.arrayBuffer();
    else {
      const response = await fetch('../outputs/yibin/CDTU-Yibin.glb');
      if (!response.ok) throw new Error('默认路径缺少模型。');
      bytes = await response.arrayBuffer();
    }
    if (token !== loading) return;
    if (bytes.byteLength < 20 || new DataView(bytes).getUint32(0, true) !== 0x46546c67) {
      throw new Error('文件格式不符。');
    }
    message.textContent = '正在装配场景…';
    if (pages) await new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 0)));
    const gltf = await loader.parseAsync(bytes, '');
    if (token !== loading) { release(gltf.scene); return; }
    enhanceTerrain(THREE, gltf.scene, software);
    const { group, floor, primitives } = prepare(gltf.scene);
    // Keep free viewing available for older exports without named walk surfaces.
    let navigation = null;
    try {
      navigation = new WalkSurface(gltf.scene);
    } catch (error) {
      console.warn('无法识别步行边界，使用自由观察。', error);
    }
    const bridge = navigation?.bridgeView();
    views.splice(8);
    if (bridge) views.push(bridge);
    if (bridge) views.push(stadium); // Menu only. Views 1–8 mirror the gallery.
    const hall = navigation?.libraryView();
    if (hall) views.push(hall);
    if (views.length === 11 && gltf.scene.getObjectByName('S07C_·_实训楼_·_连廊与屋面')) views.push(training);
    const theatre = views.length === 12 && navigation?.theatreView();
    if (theatre) views.push(theatre);
    $('#theatre-guide').hidden = !theatre;
    const gym = views.length === 13 && navigation?.gymView();
    if (gym) views.push(gym);
    // Reserve bookmark 29 for the Zhonghong plaza. The intervening IDs
    // belong to the dining halls and University Town in the dual-campus viewer.
    if (views.length === 14) {
      views.push(['仲弘楼广场', [-70.851,1.786,7.147], [-61.257,3.516,-14.783], true, 24.07, 0]);
    }
    $('#gym-guide').hidden = !gym;
    $('#view').replaceChildren(...views.map(([name], i) => new Option(name, String(i))));
    paths = navigation;
    if (campus) { scene.remove(campus); release(campus); }
    campus = group;
    surfaces.splice(0, surfaces.length, ...floor);
    scene.add(campus);
    renderer.shadowMap.needsUpdate = true;
    $('#credit').textContent = gltf.asset.copyright || '';
    $('#stats').textContent = 'Three.js r' + THREE.REVISION + ' · ' + (bytes.byteLength / 1e6).toFixed(1)
      + ' MB · ' + primitives.toLocaleString() + ' 个图元合并为 '
      + campus.children.length.toLocaleString() + ' 个绘制对象';
    const requested = pages ? Number($('#atlas').dataset.start) : 1;
    const start = requested === 29 ? 14 : requested - 1;
    // Older cached models have solid walls. Ignore indoor coordinates
    // and return to the corresponding outdoor view when a hall is missing.
    const missingHall = (start === 12 && !theatre) || (start === 13 && !gym);
    preset(missingHall && start === 12 ? 6 : views[start] ? start : 0);
    if (pages) {
      setupSharing(missingHall ? '' : location.hash);
      message.textContent = '正在渲染首帧…';
    }
    else {
      $('#navigation').hidden = false;
      message.hidden = true;
    }
  } catch (error) {
    if (token !== loading) return;
    message.classList.remove('loading');
    if (pages) message.textContent = error instanceof PagesError ? error.message
      : '校园模型加载失败，请刷新重试或返回图集。';
    else message.textContent = file ? '文件读取失败，请选择完整的宜宾校区 GLB。'
      : '默认模型未找到，请点击右上角「打开 GLB」选择 CDTU-Yibin.glb。';
    if (campus) setTimeout(() => { if (token === loading) message.hidden = true; }, 4500);
    console.warn(error);
  }
}
if (!pages) {
  $('#open').onclick = () => $('#file').click();
  $('#file').onchange = event => {
    const file = event.target.files[0];
    if (file) load(file);
    event.target.value = '';
  };
}
$('#help').onclick = () => { held.clear(); $('#guide').showModal(); };
$('#home').onclick = () => preset(Number($('#view').value));
$('#walk').onclick = () => { if (!walk) mode(true); };
$('#fly').onclick = () => { if (walk) mode(false); };
$('#guard').onclick = () => {
  if (!walk || !paths?.available) return;
  held.clear();
  protect = !protect;
  updateGuard();
  if (protect) land();
  dirty = true;
};
$('#view').onchange = event => { preset(Number(event.target.value)); event.target.blur(); };

let drag;
canvas.addEventListener('pointerdown', e => {
  canvas.focus();
  canvas.setPointerCapture(e.pointerId);
  drag = { x: e.clientX, y: e.clientY, id: e.pointerId };
});
canvas.addEventListener('pointermove', e => {
  if (e.pointerId !== drag?.id) return;
  camera.rotation.y -= (e.clientX - drag.x) * .004;
  camera.rotation.x = THREE.MathUtils.clamp(camera.rotation.x - (e.clientY - drag.y) * .004, -1.53, 1.53);
  drag.x = e.clientX;
  drag.y = e.clientY;
  dirty = true;
});
canvas.addEventListener('lostpointercapture', () => { drag = null; });
for (const button of document.querySelectorAll('[data-key]')) {
  button.onpointerdown = event => {
    event.preventDefault();
    button.setPointerCapture(event.pointerId);
    held.add(button.dataset.key);
  };
  button.onlostpointercapture = () => held.delete(button.dataset.key);
}
const keyNames = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'ShiftLeft', 'ShiftRight'];
window.addEventListener('keydown', event => {
  if (!campus || $('#guide').open || event.target.tagName === 'SELECT' || event.ctrlKey || event.metaKey || event.altKey) return;
  if (keyNames.includes(event.code)) held.add(event.code);
  if (/^Digit[1-9]$/.test(event.code)) {
    const index = Number(event.code.slice(-1)) - 1;
    if (index < views.length) preset(index);
  }
});
window.addEventListener('keyup', e => held.delete(e.code));
window.addEventListener('blur', () => held.clear());
document.addEventListener('visibilitychange', () => held.clear());
function move(forward, right, up) {
  const yaw = camera.rotation.y;
  const cos = Math.cos(yaw), sin = Math.sin(yaw);
  const dx = right * cos - forward * sin, dz = -right * sin - forward * cos;
  const p = camera.position;
  if (walk && paths) {
    const next = paths.move(p.x, p.z, dx, dz, protect, p.y);
    const status = next.blocked || (next.crossing ? '桥面' : '');
    if ($('#status').textContent !== status) $('#status').textContent = status;
    if (p.x === next.x && p.z === next.z) return;
    p.x = next.x;
    p.z = next.z;
    p.y = next.y ?? eyeHeight();
  } else {
    p.x += dx;
    p.z += dz;
    p.y = walk ? eyeHeight() : THREE.MathUtils.clamp(p.y + up, 1.2, 1400);
  }
  dirty = true;
}
canvas.addEventListener('wheel', event => {
  event.preventDefault();
  const distance = -THREE.MathUtils.clamp(event.deltaY, -120, 120) * (walk ? .014 : .15);
  move(distance, 0, 0);
}, { passive: false });
const targetFrameMS = 1000 / 30;
let last = 0;
function frame(now) {
  requestAnimationFrame(frame);
  if (document.hidden || !campus || now - last < targetFrameMS - .75) return;
  const dt = Math.min((now - last) / 1000, .1);
  last = now;
  const forward = held.has('KeyW') - held.has('KeyS');
  const right = held.has('KeyD') - held.has('KeyA');
  const up = walk ? 0 : held.has('KeyE') - held.has('KeyQ');
  const length = Math.hypot(forward, right, up);
  if (length) {
    const fast = held.has('ShiftLeft') || held.has('ShiftRight');
    const d = dt * (walk ? 2.45 : 28) * (fast ? 3 : 1) / length;
    move(forward * d, right * d, up * d);
  }
  if (!dirty) return;
  const heading = Math.round(-THREE.MathUtils.radToDeg(camera.rotation.y));
  $('#bearing').textContent = '方位 ' + ((heading % 360 + 360) % 360) + '°';
  $('#altitude').textContent = '标高 ' + camera.position.y.toFixed(1) + ' m';
  if (contacts) contacts(scene, camera);
  else renderer.render(scene, camera);
  if (pages && !message.hidden) {
    // Keep loading feedback visible while WebGL compiles the first frame.
    requestAnimationFrame(() => {
      message.hidden = true;
      message.classList.remove('loading');
      $('#navigation').hidden = false;
    });
  }
  dirty = false;
}
requestAnimationFrame(frame);
load();
