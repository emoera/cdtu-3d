import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WalkSurface } from './walking.js?v=66e2616c47caad52';
import { changhongBookmark, changhongPoint } from './indoor-walk.js?v=66e2616c47caad52';
import { enhanceTerrain } from './terrain.js?v=66e2616c47caad52';
import { contactPass } from './ambient.js?v=66e2616c47caad52';
import { staticInstances, optimizeDraws } from './draw-optimization.js?v=66e2616c47caad52';
import { Traffic } from './traffic.js?v=66e2616c47caad52';
import { finishes, lightProbe, applyScans } from './finishes.js?v=66e2616c47caad52';

const $ = selector => document.querySelector(selector);
const canvas = $('#campus');
const message = $('#message');
const pages = document.documentElement.dataset.pages === 'yibin';
const singleCampus = pages && document.documentElement.dataset.dualCampus !== 'true';
const camera = new THREE.PerspectiveCamera(49, 1, .08, 15000);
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
const shadowOption=new URLSearchParams(location.search).get('shadow');
renderer.shadowMap.enabled=shadowOption==='1' || (shadowOption!=='0' && !software && !matchMedia('(pointer: coarse)').matches);
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.shadowMap.autoUpdate = false;
// Keep the single-pass path on phones, limited-memory devices and
// software WebGL. A query switch makes both paths reproducible for review.
const ao = new URLSearchParams(location.search).get('ao');
const budget = !software && renderer.shadowMap.enabled && (navigator.deviceMemory ?? 8) >= 6;
const contacts = (ao === '1' || (ao !== '0' && budget)) && contactPass(renderer);
const roomContacts = !contacts && ao !== '0' && software && contactPass(renderer);
const backdrop = contacts || roomContacts || contactPass(renderer,{allowSingleSample:true});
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
const ambient = new THREE.HemisphereLight(0xf3faff, 0xc1c2a9, 1.42);
const fixtures = [new THREE.PointLight(0xffe6ca, 0, 16), new THREE.PointLight(0xfff4df, 0, 16)];
scene.add(sun, ambient, ...fixtures);
// Approximate ceiling fixtures, anchored to room geometry in glTF space.
// The fill drops out smoothly when flying away from the room.
const changhongLights = [[107, 10, -134], [117, 12, -143], 112];
const lighting = {
  yibin: [
    [[-171, 7.55, -95], [-161, 7.55, -91], 54],
    [[-246, 4, -2], [-254, 6.5, -12], 30],
    [[-254.834, 4.45, 1.6621], [-266.44, 4.45, -9.3516], 26],
  ],
  pidu: [
    [[119.4, 8.8, 65.7], [114, 8.8, 71.7], 20],
    changhongLights,
    [[219, 5.1, 107], [216, 5.1, 103], 25],
  ],
};
let roomLighting = [];
function updateInteriorLighting() {
  const p = camera.position;
  let blend = 0;
  for (const [a,b,power] of roomLighting) {
    const distance = Math.hypot(p.x-(a[0]+b[0])/2,p.y-(a[1]+b[1])/2,p.z-(a[2]+b[2])/2);
    const strength = inInterior ? 1 - THREE.MathUtils.smoothstep(distance, 12, 21) : 0;
    if (strength <= blend) continue;
    blend = strength;
    fixtures[0].position.fromArray(a);
    fixtures[1].position.fromArray(b);
    for (const light of fixtures) light.intensity = power * strength;
  }
  if (!blend) for (const light of fixtures) light.intensity = 0;
  sun.intensity = 2.45 - blend * 2.17;
  ambient.intensity = 1.42 - blend * .84;
  scene.environmentIntensity = .55 - blend * .30;
}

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
const CAMPUSES = {
  yibin: {
    id: 'yibin',
    label: '宜宾校区',
    townLabel: '宜宾大学城',
    docTitle: '宜宾校区漫游 · 成都工业学院',
    townDocTitle: '宜宾大学城漫游 · 成都工业学院',
    modelUrl: '../outputs/yibin/CDTU-Yibin.glb',
    pagesModelUrl: '../outputs/yibin/CDTU-Yibin.glb.gz',
    fileName: 'CDTU-Yibin.glb',
    hasDem: true,
    fogBase: .00064,
    fogTown: .00022,
    shadowExtent: 590,
    flyBounds: { minX: -3600, maxX: 3600, minZ: -3600, maxZ: 3600, minY: -35, coreMinY: 1.2, maxY: 2600 },
    walkBounds: { minX: -450, maxX: 455, minZ: -425, maxZ: 455, fallbackPreset: 3 },
    baseViews: [
      // pose(91 + 180*i) from yibin_camera.py. Eye, aim, walk, 36 mm-gate lens, roll.
      ['山谷全景', [960.03336, 394.53253, -13.04901], [-10.84079, -32.25730, 154.67346], false, 29, 0.00054017],
      ['大学路正轴', [573.83566, 68.36600, 169.86663], [99.72754, 34.31976, -5.32282], false, 37, -0.00054601],
      ['校门题字', [390.44798, 2.25851, 103.83146], [360.19230, 3.67744, 89.36708], true, 37, 0.00056592],
      ['校徽广场', [345.40241, 1.80564, 87.16670], [280.11770, 5.03769, 61.92917], true, 44, -0.00027841],
      ['图书馆', [187.35951, 2.45895, 27.21832], [133.73548, 19.65723, 7.12979], false, 25, 0.00058482],
      ['博翠湖', [-63.86460, 1.09554, -152.89703], [4.73202, 3.60521, 0.83639], false, 27, -0.00005183],
      ['活动中心', [-34.07778, 1.99683, -95.57389], [-121.42814, 7.83225, -114.54956], false, 31, 0.00007056],
      ['湖区回望', [-162.44100, 50.67920, 46.64056], [-51.62617, 6.14024, -10.45930], false, 24, 0.00047963],
    ],
    // Extended Yibin building interiors from src/yibin_interiors_ext.py (glTF metres).
    interiorViews: [
      ['二期食堂中庭（推测）', [-238.6686, 1.884, -2.2980], [-253.9015, 4.784, -16.7534], true, 22, 0],
      ['悦彬楼大堂', [-22.2899, 1.920, 73.9354], [-27.2858, 2.684, 69.1761], true, 22, 0],
      ['彭炳弧廊中庭', [342.8970, 1.904, -25.2698], [340.7895, 2.984, -33.6935], true, 20, 0],
      ['活动中心多功能厅', [-173.180, 1.924, -100.479], [-159.641, 4.41, -86.654], true, 17, 0],
      ['二期食堂用餐区（布局推测）', [-254.26476, 1.819, -24.14278], [-264.69231, 1.959, -15.27543], true, 21, 0],
    ],
    // Aerial & landmark presets across the 6 km × 6 km Yibin University Town (glTF metres).
    townViews: [
      ['大学城全景', [2100, 980, -850], [-200, 0, 1280], false, 24, 0],
      ['宜宾学院临港校区', [-180, 210, 560], [-780, 8, 1020], false, 28, 0],
      ['成都理工大学宜宾校区', [580, 195, 760], [-40, 6, 1190], false, 28, 0],
      ['西华大学宜宾校区', [-920, 215, 1380], [-1480, 0, 1800], false, 28, 0],
      ['四川轻化工大学宜宾校区', [-1520, 235, 1980], [-2150, 2, 2470], false, 28, 0],
      ['成都外国语学院宜宾校区', [-980, 190, 1320], [-531, 4, 1701], false, 28, 0],
      ['西南大学宜宾研究院', [360, 135, 310], [655, 8, 45], false, 30, 0],
      ['大学路科创走廊', [680, 165, -160], [-1120, -4, 1680], false, 26, 0],
      ['三江科创城', [1420, 330, 1880], [2160, 12, 2650], false, 28, 0],
    ],
  },
  pidu: {
    id: 'pidu',
    label: '郫都校区',
    townLabel: '郫都校区',
    docTitle: '郫都校区漫游 · 成都工业学院',
    townDocTitle: '郫都校区漫游 · 成都工业学院',
    modelUrl: '../outputs/pidu/CDTU-Pidu.glb',
    pagesModelUrl: '../outputs/pidu/CDTU-Pidu.glb.gz',
    fileName: 'CDTU-Pidu.glb',
    hasDem: false,
    fogBase: .00038,
    fogTown: .00038,
    shadowExtent: 660,
    flyBounds: { minX: -1800, maxX: 1800, minZ: -1800, maxZ: 1800, minY: 1.2, coreMinY: 1.2, maxY: 1600 },
    walkBounds: { minX: -610, maxX: 650, minZ: -450, maxZ: 410, fallbackPreset: 2 },
    // pose(91 + 180*i) from src/pidu_camera.py converted to glTF metres (+X east, +Y up, -Z north).
    baseViews: [
      ['郫都校区全景', [233.50852, 231.64544, -470.61816], [217.13363, 195.65379, -378.76794], false, 28, -0.00039542],
      ['中信大道主校门', [272.92701, 7.02998, -144.94185], [216.92735, 0.10585, -62.38220], false, 35, 0.00014709],
      ['主轴喷泉与校训墙', [210.39868, 5.44358, -47.27237], [158.98354, 10.70952, 38.33577], true, 32, -0.00019873],
      ['图书馆与核心教学区', [175.45277, 18.32877, 5.74026], [125.66465, 24.69217, 92.23102], false, 26, 0.00002636],
      ['陈毅纪念园与九洲湖', [141.98168, 19.61690, 196.50491], [198.99043, 4.24351, 115.79766], false, 26, 0.00011967],
      ['甲工楼与产教实训区', [430.90371, 34.43711, 40.72785], [476.22387, 14.22913, 127.54790], false, 28, -0.00045071],
      ['致远居与东肆生活区', [-188.02058, 35.06314, 180.64270], [-275.70649, 13.01340, 223.36261], false, 28, 0.00026294],
      ['主田径场与返航俯瞰', [159.40260, 95.31396, 424.08364], [177.35881, 61.45956, 331.71777], false, 25, -0.00018569],
    ],
    // Integrated Pidu building interiors from src/pidu_interiors.py (glTF metres).
    interiorViews: [
      ['图书馆中庭', [146.6394, 2.913, 78.5604], [128.7531, 6.934, 84.8982], true, 18, 0],
      ['长虹会堂大礼堂', [118.4354, 6.072, -149.2414], [108.7592, 4.534, -132.6580], true, 21, 0],
      ['东肆餐厅', [-286.9766, 1.904, 241.485], [-313.1544, 2.184, 249.3402], true, 21, 0],
      ['陈毅纪念园展厅', [222.075, 2.329, 109.6182], [216.7997, 2.584, 101.7359], true, 22, 0],
      ['气膜羽毛球馆', [-464.3906, 1.738, 60.9698], [-454.7865, 2.212, 19.3734], true, 20, 0],
      ['图书馆阅览区', [122.6747, 6.5998, 66.5845], [113.2049, 6.214, 70.4281], true, 20, 0],
      ['长虹会堂舞台回望', [101.5256, 3.874, -130.2793], [112.9658, 5.604, -149.8858], true, 15, 0],
    ],
    townViews: [],
  },
};

function initialRoute() {
  if (singleCampus) return { campus: 'yibin', scope: 'yibin' };
  const params = new URLSearchParams(location.search);
  const rawCampus = (params.get('campus') || document.documentElement.dataset.campus || 'yibin').toLowerCase();
  const rawScope = (params.get('scope') || '').toLowerCase();
  if (rawCampus === 'pidu') return { campus: 'pidu', scope: 'pidu' };
  if (rawCampus === 'town' || rawScope === 'town') return { campus: 'yibin', scope: 'town' };
  return { campus: 'yibin', scope: 'yibin' };
}
let { campus: activeCampus, scope: activeScope } = initialRoute();
let loadedCampus = null;
let interiorStart = Infinity;
let interiorEnd = Infinity;
let townStart = Infinity;
let townEnd = Infinity;
let inInterior = false;
// Remote desktops often expose only a software rasterizer. Skip remote
// geometry behind the room and use the full draw distance again outdoors.
function indoorRange() {
  if (!software) return;
  const hall = paths?.interiors.rooms.get('changhong');
  const distance = inInterior && !hall?.onChanghongSteps(camera.position) ? 90 : 15000;
  if (camera.far !== distance) {
    camera.far = distance;
    camera.updateProjectionMatrix();
  }
}
const views = [...CAMPUSES[activeCampus].baseViews];
let campus, draws, paths, walk = false, protect = false, dirty = true, loading = 0;
let traffic=null, street=-1, lastVisible=false, lastTraffic=0;
let rider=null, gazeYaw=0, gazePitch=0;
const mobilityQuery=new URLSearchParams(location.search);
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let paused=mobilityQuery.has('paused') ? mobilityQuery.get('paused')==='1' : reduced.matches;
function controls() {
  $('#motion').dataset.state=paused?'paused':'running';
  $('#motion').title=paused?'播放车流':'暂停车流';
  $('#motion').setAttribute('aria-label',$('#motion').title);
  $('#street span').textContent=street<0?'看车流':'换路段';
  $('#ride').hidden=street<0;
  $('#ride').textContent=rider?'路边':'随车';
  $('#ride').title=rider?'返回街边机位':'随车观察，拖动可环顾';
  $('#ride').setAttribute('aria-pressed',String(!!rider));
}
function pauseMotion(value) {
  paused=value;
  lastTraffic=0;
  controls();
}
reduced.addEventListener?.('change',e=>pauseMotion(e.matches));
$('#motion').onclick=()=>pauseMotion(!paused);
// Angles are defined against the actual stop lines in the campus GLB.
// Keep existing view numbers stable for the atlas, bookmarks and QR codes.
const streets={
  yibin:[
    ['东侧校道', [440,3.5,89],[422,1.5,68],33,'yibin-campus'],
    ['知行苑北侧', [-18,2.25,-206],[-2.92,1.17,-200.84],37,'yibin-residence'],
    ['大学路', [246,3.1,396],[264,1.22,394],33,'yibin-avenue'],
  ],
  town:[
    ['大学路南段', [-641,11,1282],[-591,-4,1253],23,'town-north'],
    ['成理北门对侧', [-374,4,993],[-352,-2,999],24,'town-north'],
    ['宜宾学院附近', [-771,0,1483],[-793,-6,1461],24,'town-lingang'],
    ['成理校内支路', [5,2,876],[1,-1,890],25,'town-cdut'],
  ],
  pidu:[
    ['德五楼外', [254,2.8,-49],[270,1.18,-42],32,'pidu-dewu'],
    ['图书馆外', [133,2.23,17],[125,1.18,31],29,'pidu-library'],
    ['致远居', [-265,3.2,194],[-283,1.24,201],31,'pidu-zhiyuan'],
  ],
};
function availableStreets() {
  if(!traffic) return [];
  return streets[activeScope].filter(view=>traffic.sim.roads.some(road=>road.lane.id===view[4]));
}
function releaseRide() {
  if(!rider) return;
  rider=null;
  camera.rotation.z=0;
  controls();
}
function rideCamera() {
  const {p,spec,bank}=rider;
  const offset=spec.track ? .54 : .66;
  camera.position.set(p.x+offset*Math.sin(p.yaw),p.z+(spec.track?spec.height+.16:1.56)-p.slope*offset,
                      -p.y+offset*Math.cos(p.yaw));
  camera.rotation.set(-.068-p.slope+gazePitch,p.yaw+Math.PI+gazeYaw,-bank*.28,'YXZ');
}
function board(preferred=null) {
  const spot=availableStreets()[street];
  if(!spot) return;
  const road=traffic.sim.roads.find(r=>r.lane.id===spot[4]);
  const [x,,z]=spot[2];
  const distance=a=>Math.hypot(a.p.x-x,a.p.y+z);
  // Restore a specific vehicle only if it belongs to this street.
  rider=road.actors.find(a=>a.name===preferred) ?? road.actors.reduce((prev,a)=>distance(a)<distance(prev)?a:prev);
  mode(false,true);
  gazePitch=gazeYaw=0;
  focalLength=23.5;
  updateProjection();
  rideCamera();
  controls();
}
function streetView(index, reset=true) {
  const choices=availableStreets();
  if(!choices[index]) return;
  const wasRiding=!!rider;
  releaseRide();
  if(inInterior) preset(0);
  street=index;
  const [label,eye,target,lens]=choices[index];
  if(reset) traffic.sim.seek(1.65);
  lastTraffic=0;
  camera.position.fromArray(eye);
  camera.lookAt(...target);
  focalLength=lens;
  updateProjection();
  mode(false,true);
  $('#street-name').textContent=label;
  let option=$('#view option[data-street]');
  if (!option) {
    option=new Option(label,'-1');
    option.dataset.street='true';
    option.disabled=true;
    $('#view').append(option);
  }
  option.textContent=label+' · 车流';
  $('#view').value='-1';
  if(wasRiding && reset) board();
  controls();
}
$('#street').onclick=()=>streetView((street+1)%availableStreets().length);
$('#ride').onclick=()=>rider ? streetView(street,false) : board();
const held = new Set();
const surfaces = [];
const ground = new THREE.Raycaster();
const down = new THREE.Vector3(0, -1, 0);
function currentConfig() { return CAMPUSES[activeCampus]; }
function updateFog() {
  const cfg = currentConfig();
  if (activeCampus !== 'yibin') {
    scene.fog.density = cfg.fogBase;
    return;
  }
  if (activeScope === 'town') {
    scene.fog.density = cfg.fogTown;
    return;
  }
  const dist = Math.hypot(camera.position.x, camera.position.z);
  const alt = camera.position.y;
  const blend = Math.max(
    THREE.MathUtils.smoothstep(dist, 980, 1750),
    THREE.MathUtils.smoothstep(alt, 410, 720),
  );
  scene.fog.density = THREE.MathUtils.lerp(cfg.fogBase, cfg.fogTown, blend);
}
function syncChrome(updateUrl = false, clearView = false) {
  const cfg = currentConfig();
  const isTown = activeCampus === 'yibin' && activeScope === 'town';
  document.title = isTown ? cfg.townDocTitle : cfg.docTitle;
  const label = $('#campus-label');
  if (label) label.textContent = isTown ? cfg.townLabel : cfg.label;
  const dem = $('#dem-credit');
  if (dem) dem.hidden = !cfg.hasDem;
  for(const ref of ['#district-credit','#district-data']) $(ref).hidden = cfg.hasDem;
  if(traffic) $('#street').hidden=!availableStreets().length;
  const isPidu = activeCampus === 'pidu';
  if ($('#yibin-intro')) $('#yibin-intro').hidden = isPidu;
  if ($('#pidu-intro')) $('#pidu-intro').hidden = !isPidu;
  if ($('#yibin-guide')) $('#yibin-guide').hidden = isPidu;
  if ($('#pidu-guide')) $('#pidu-guide').hidden = !isPidu;
  for (const btn of document.querySelectorAll('.campus-switch [data-scope]')) {
    btn.setAttribute('aria-pressed', String(btn.dataset.scope === activeScope));
  }
  if (updateUrl && !singleCampus) {
    const url = new URL(location.href);
    url.searchParams.set('campus', activeCampus);
    if (isTown) url.searchParams.set('scope', 'town');
    else url.searchParams.delete('scope');
    if (clearView) {
      url.searchParams.delete('view');
      for(const k of ['street','t','paused','ride','vehicle']) url.searchParams.delete(k);
      url.hash = '';
    }
    history.replaceState(null, '', url);
  }
}
syncChrome(false);
function eyeHeight() {
  ground.set(new THREE.Vector3(camera.position.x, 600, camera.position.z), down);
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
  if (protect && !spot) { preset(currentConfig().walkBounds.fallbackPreset); return; }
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
  if (inInterior) {
    if (walk) land();
    else $('#status').textContent = '室内自由观察';
  } else if (!preserveView) {
    // An aerial preset may be several hundred metres beyond the boundary.
    // In that case, start walking in the main plaza instead of on an outer hill.
    const b = currentConfig().walkBounds;
    if (walk && (camera.position.x < b.minX || camera.position.x > b.maxX ||
                 camera.position.z < b.minZ || camera.position.z > b.maxZ)) {
      preset(b.fallbackPreset);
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
  releaseRide();
  $('#view option[data-street]')?.remove();
  street=-1;
  $('#street-name').textContent='';
  controls();
  if (!views[index]) index = 0;
  const [, pos, target, onFoot, lens, roll] = views[index];
  camera.position.fromArray(pos);
  camera.lookAt(...target);
  if (lens) camera.rotation.z = roll;
  focalLength = lens;
  updateProjection();
  $('#view').value = String(index);
  if (!singleCampus && activeCampus === 'yibin') {
    const nextScope = index >= townStart && index < townEnd ? 'town' : 'yibin';
    if (nextScope !== activeScope) {
      activeScope = nextScope;
      syncChrome(true, false);
    }
  }
  if (pages) $('#atlas').href = activeCampus === 'pidu' || index >= 14
    ? '../' : '../?view=' + ([6,8,5,1,7,1][index-8] ?? index+1);
  inInterior = index >= interiorStart && index < interiorEnd;
  $('#rooms').textContent = inInterior ? '下一处' : '看室内';
  if (inInterior) $('#rooms').title = '下一处室内机位';
  else $('#rooms').title = '进入室内漫游';
  mode(Boolean(onFoot), true);
  updateFog();
}
// URL fragments stay in the browser. Explicitly copying a view never posts it.
function setupSharing(hash) {
  const format = /^#p=([afw]),([-0-9.,]+)$/;
  const match = hash.length < 96 && hash.match(format);
  if (match) {
    const fields = match[2].split(',');
    let [x,y,z,tilt,yaw] = fields.map(Number);
    if (fields.length===5 && fields.every(v => /^-?\d+(?:\.\d+)?$/.test(v)) &&
        Math.abs(x)<6000 && Math.abs(z)<6000 && y>-60 && y<=2600 &&
        Math.abs(tilt)<=1.58 && Math.abs(yaw)<=3.15) {
      [x,y,z,tilt,yaw] = changhongBookmark(paths?.interiors.rooms.get('changhong'),[x,y,z,tilt,yaw]);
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
          if (spot.room || spot.blocked || (spot.y!==null && Math.abs(y-spot.y)>1)) land();
        }
      }
    }
  }
  if ($('#share')) return;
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
    url.searchParams.set('view',String(1+(street>=0 ? (activeScope==='town'?townStart:0) : Number($('#view').value))));
    if(street>=0) url.searchParams.set('street',street+1);
    else url.searchParams.delete('street');
    if (rider) {
      url.searchParams.set('ride','1');
      url.searchParams.set('vehicle',rider.name);
    } else {
      url.searchParams.delete('ride');
      url.searchParams.delete('vehicle');
    }
    if (traffic) {
      // Yielding temporarily slows individual clocks. Reconstruct the
      // rider's progress even if the nearest passing car has changed.
      const elapsed = rider ? Math.max(0,rider.clock-rider.phase) : traffic.sim.elapsed;
      if(street>=0) url.searchParams.set('t',elapsed.toFixed(5));
      else url.searchParams.delete('t');
      if (paused) url.searchParams.set('paused','1');
      else url.searchParams.delete('paused');
    }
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
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6, Math.sqrt((software ? 840000 : 2600000) / (innerWidth * innerHeight))));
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
  let primitives = 0, hasYibinInteriors = false, hasPiduInteriors = false, hasZhonghong = false;
  source.updateMatrixWorld(true);
  source.traverse(obj => {
    if (!obj.isMesh) return;
    primitives += obj.isInstancedMesh ? obj.count : 1;
    const pane=obj.material;
    if (pane.name.startsWith('ybi_')) hasYibinInteriors = true;
    if (pane.name.startsWith('pdi_')) hasPiduInteriors = true;
    if (pane.name.startsWith('zh_namestone')) hasZhonghong = true;
    if (/^(glass|yb_glasscap|pd_(?:lib_|clear_|changhong_|silver_|gate_|attic_|teal_)?glass|ps_dome_skylight|pdi_(?:glass|skylight)|ybi_(?:vitrine_)?glass)/.test(pane.name) && !panes.has(pane)) {
      if (/^(glass_ys_hall|pd_clear_glass|pd_lib_glass|pd_changhong_glass|ps_dome_skylight|ybi_(?:vitrine_)?glass|pdi_(?:glass|skylight))/.test(pane.name)) {
        const opacity = pane.transparent && pane.opacity < .95 ? pane.opacity
          : pane.name.startsWith('ps_dome_skylight') ? .42
          : pane.name.startsWith('pd_changhong_glass') ? .38 : .32;
        Object.assign(pane, { transparent: true, opacity, depthWrite: false,
          side: THREE.DoubleSide, roughness: .11, metalness: .16 });
      } else {
        pane.roughness=.115;
        pane.metalness=.49;
      }
      pane.envMapIntensity=1.22;
      panes.add(pane);
    } else if (/^ps_pool_water(?:[._]\d+)?$/.test(pane.name) && !panes.has(pane)) {
      pane.roughness = .08;
      pane.metalness = .12;
      pane.envMapIntensity = 1.35;
      panes.add(pane);
    }
    const m = obj.material;
    const p = obj.matrixWorld.elements;
    const canBatch = !m.transparent && !obj.isSkinnedMesh && !obj.isInstancedMesh &&
      !obj.morphTargetInfluences && obj.matrixWorld.determinant() > 0;
    const tile = obj.name.startsWith('郫都近郊林') ? 1200 : 240;
    const key = canBatch ? [obj.geometry.uuid, m.uuid, Math.floor(p[12] / tile),
      Math.floor(p[14] / tile)].join('/') : obj.uuid;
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
    const terrain = /^(草地与市政退界|草地与校园绿地|车行道?路|石材广场[及与]步道|亲水步道|博翠湖.*双池|九洲湖(?!.*玉带桥)|滨岸|宜宾.*远山|主轴草坪|成都平原.*底板|郫都城区.*(?:市政路网|周边水系)|宜宾周边.*外延路网|邻校.*院落与水道|大学路.*滨水)/.test(mesh.name);
    mesh.castShadow = !terrain && !first.material.transparent && !mesh.name.startsWith('交通标线');
    mesh.receiveShadow = true;
    group.add(mesh);
    if (terrain) floor.push(mesh);
  }
  group.updateMatrixWorld(true);
  return { group, floor, primitives, hasYibinInteriors, hasPiduInteriors, hasZhonghong };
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
const optimize = new URLSearchParams(location.search).get('lod') !== '0';
const loader = new GLTFLoader(manager);
if (optimize) loader.register(staticInstances);
class PagesError extends Error {}

let pendingFetch, firstFrame;
function cancelLoad() {
  loading++;
  pendingFetch?.abort();
  firstFrame = null;
  message.classList.remove('loading');
}
async function pagesModel(targetCfg, signal) {
  message.classList.add('loading');
  message.textContent = '正在下载校园模型…';
  const revision = new URL(import.meta.url).searchParams.get('v');
  const url = new URL(targetCfg.pagesModelUrl, document.baseURI);
  if (revision) url.searchParams.set('v', revision);
  const response = await fetch(url, { signal });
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

function buildViewMenu() {
  const select = $('#view');
  if (singleCampus) {
    select.replaceChildren(...views.map(([name], i) => new Option(name, String(i))));
    return;
  }
  const groups = [];
  const addGroup = (label, from, to) => {
    if (to <= from) return;
    const group = document.createElement('optgroup');
    group.label = label;
    for (let i = from; i < to; i++) group.append(new Option(views[i][0], String(i)));
    groups.push(group);
  };
  const baseEnd = Math.min(views.length, interiorStart, townStart);
  addGroup(currentConfig().label, 0, baseEnd);
  if (interiorStart < interiorEnd) addGroup('室内漫游', interiorStart, Math.min(views.length, interiorEnd));
  if (activeCampus === 'yibin' && townStart < views.length) {
    // Keep the original public bookmark numbers 1..28, but group the
    // additional ground-level viewpoint with the other campus exteriors.
    const campus = groups[0];
    for (let i = townEnd; i < views.length; ++i) campus.append(new Option(views[i][0], String(i)));
    addGroup('宜宾大学城', townStart, townEnd);
  }
  select.replaceChildren(...groups);
}

async function load(file, { targetCampus = activeCampus, targetScope = activeScope, startView = null, updateUrl = false } = {}) {
  cancelLoad();
  const token = loading;
  pendingFetch = new AbortController();
  const { signal } = pendingFetch;
  const targetCfg = CAMPUSES[targetCampus];
  message.hidden = false;
  message.textContent = file ? '正在读取本地文件…' : '正在读取' + targetCfg.label + '模型…';
  try {
    let bytes;
    if (pages) bytes = await pagesModel(targetCfg, signal);
    else if (file) bytes = await file.arrayBuffer();
    else {
      const response = await fetch(targetCfg.modelUrl, { signal });
      if (!response.ok) throw new Error('默认路径缺少模型。');
      bytes = await response.arrayBuffer();
    }
    if (token !== loading) return;
    if (bytes.byteLength < 20 || new DataView(bytes).getUint32(0, true) !== 0x46546c67) {
      throw new Error('文件格式不符。');
    }
    message.textContent = '正在装配场景…';
    if (pages) await new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 0)));
    const [gltf,scans,skyPhoto] = await Promise.all([loader.parseAsync(bytes,''),finishes,lightProbe]);
    if (token !== loading) { release(gltf.scene); return; }
    let nextCampus = targetCampus;
    let nextScope = targetScope;
    let shouldUpdateUrl = updateUrl;
    // When opening a local GLB manually, auto-detect campus from its CRS or file name.
    if (file && !pages) {
      const crs = gltf.asset?.extras?.projected_crs || '';
      const detected = crs.includes('30.7902') || /pidu/i.test(file.name) ? 'pidu'
        : crs.includes('28.8321') || /yibin/i.test(file.name) ? 'yibin' : nextCampus;
      if (detected !== nextCampus) {
        nextCampus = detected;
        nextScope = detected;
        shouldUpdateUrl = true;
      }
    }
    activeCampus = nextCampus;
    activeScope = nextScope;
    syncChrome(shouldUpdateUrl, shouldUpdateUrl);
    const activeCfg = currentConfig();
    const nextTraffic=Traffic.extract(gltf.scene,gltf.scene.userData.cdtuTraffic);
    if(skyPhoto && scene.background!==skyPhoto) {
      scene.environment=scene.background=skyPhoto;
      scene.backgroundIntensity=.81;
      scene.environmentIntensity=.69;
      ambient.intensity=.83;
      sun.intensity=2.28;
      sun.position.set(580,820,305);
    }
    enhanceTerrain(THREE, gltf.scene, software);
    applyScans(gltf.scene,scans);
    const { group, floor, primitives, hasYibinInteriors, hasPiduInteriors, hasZhonghong } = prepare(gltf.scene);
    // Keep free viewing available for older exports without named walk surfaces.
    let navigation = null;
    try {
      navigation = new WalkSurface(gltf.scene);
    } catch (error) {
      console.warn('无法识别步行边界，使用自由观察。', error);
    }
    // Always start from the published positions, including after switching
    // campuses or reopening a cached GLB with the original orientation.
    const changhong = navigation?.interiors.rooms.get('changhong');
    const hallPair = ([a,b,...rest]) =>
      [changhongPoint(changhong,a), changhongPoint(changhong,b), ...rest];
    roomLighting = lighting[activeCampus].map(pair => pair === changhongLights ? hallPair(pair) : pair);
    views.splice(0, views.length, ...activeCfg.baseViews);
    interiorStart = Infinity;
    interiorEnd = Infinity;
    townStart = townEnd = Infinity;
    let theatre = null, gym = null;
    if (activeCampus === 'yibin') {
      const bridge = navigation?.bridgeView();
      if (bridge) views.push(bridge);
      if (bridge) views.push(stadium); // Menu only. Views 1–8 mirror the gallery.
      const hall = navigation?.libraryView();
      if (hall) views.push(hall);
      if (views.length === 11 && gltf.scene.getObjectByName('S07C_·_实训楼_·_连廊与屋面')) views.push(training);
      theatre = views.length === 12 && navigation?.theatreView();
      if (theatre) views.push(theatre);
      gym = views.length === 13 && navigation?.gymView();
      if (gym) views.push(gym);
      if (!singleCampus && hasYibinInteriors && activeCfg.interiorViews.length) {
        interiorStart = views.length;
        views.push(...activeCfg.interiorViews);
        interiorEnd = views.length;
      }
      townStart = views.length;
      if (!singleCampus) views.push(...activeCfg.townViews);
      townEnd = views.length;
      if (!singleCampus && hasZhonghong && townEnd === 28) {
        // Inferred from the name wall and vanishing points in issue #4.
        // Level the original tilted phone shot for a walkable preset.
        views.push(['仲弘楼广场', [-70.851,1.786,7.147], [-61.257,3.516,-14.783], true, 24.07, 0]);
      }
    } else if (!singleCampus && hasPiduInteriors && activeCfg.interiorViews.length) {
      interiorStart = views.length;
      views.push(...activeCfg.interiorViews.map(view => view[0].startsWith('长虹会堂')
        ? [view[0], ...hallPair(view.slice(1))] : view));
      interiorEnd = views.length;
    }
    $('#theatre-guide').hidden = !theatre;
    $('#gym-guide').hidden = !gym;
    $('#rooms').hidden = interiorStart >= interiorEnd;
    $('#room-guide').hidden = $('#rooms').hidden;
    buildViewMenu();
    paths = navigation;
    draws?.dispose();
    if (campus) { scene.remove(campus); release(campus); }
    if(traffic) { scene.remove(traffic.group); release(traffic.group); }
    traffic=nextTraffic;
    lastTraffic=0;
    lastVisible=false;
    $('#mobility').hidden=!traffic;
    $('#street').hidden=!availableStreets().length;
    $('#traffic-guide').hidden=$('#traffic-guide').nextElementSibling.hidden=!traffic;
    if(traffic) scene.add(traffic.group);
    campus = group;
    draws = optimize ? optimizeDraws(campus,floor) : null;
    loadedCampus = activeCampus;
    surfaces.splice(0, surfaces.length, ...floor);
    scene.add(campus);
    const extent = activeCfg.shadowExtent;
    Object.assign(sun.shadow.camera, { left: -extent, right: extent, bottom: -extent, top: extent });
    sun.shadow.camera.updateProjectionMatrix();
    renderer.shadowMap.needsUpdate = true;
    $('#credit').textContent = gltf.asset.copyright || '';
    $('#stats').textContent = 'Three.js r' + THREE.REVISION + ' · ' + (bytes.byteLength / 1e6).toFixed(1)
      + ' MB · ' + primitives.toLocaleString() + ' 个图元合并为 '
      + campus.children.length.toLocaleString() + ' 个绘制对象';
    let start = 0;
    if (singleCampus) start = Number($('#atlas').dataset.start) - 1;
    else if (startView !== null) start = startView;
    else {
      const requested = Number(new URLSearchParams(location.search).get('view'));
      if (Number.isInteger(requested) && requested >= 1 && requested <= views.length) start = requested - 1;
      else if (activeCampus === 'yibin' && activeScope === 'town' && townStart < views.length) start = townStart;
    }
    // Older cached models have solid walls. Ignore indoor coordinates
    // and return to the corresponding outdoor view when a hall is missing.
    const missingHall = activeCampus === 'yibin' && ((start === 12 && !theatre) || (start === 13 && !gym));
    preset(missingHall && start === 12 ? 6 : views[start] ? start : 0);
    if (traffic && !shouldUpdateUrl) {
      const params=new URLSearchParams(location.search);
      const t=Number(params.get('t')), spot=Number(params.get('street'));
      if (Number.isFinite(t) && t>0 && t<=86400) traffic.sim.seek(t);
      if (Number.isInteger(spot) && spot>=1) {
        streetView(spot-1,params.get('t')===null);
        if (params.get('ride')==='1') board(params.get('vehicle'));
      }
    }
    if (pages) setupSharing(missingHall ? '' : location.hash);
    if (rider) {
      const angle=camera.rotation.y-rider.p.yaw-Math.PI;
      gazeYaw=Math.atan2(Math.sin(angle),Math.cos(angle));
      gazePitch=camera.rotation.x+.068+rider.p.slope;
      rideCamera();
    }
    firstFrame = token;
    message.textContent = '正在渲染首帧…';
  } catch (error) {
    if (token !== loading) return;
    message.classList.remove('loading');
    if (pages) message.textContent = error instanceof PagesError ? error.message
      : '校园模型加载失败，请刷新重试或返回图集。';
    else message.textContent = file ? '文件读取失败，请选择完整的校园 GLB。'
      : '默认路径缺少' + targetCfg.label + '模型，请点击右上角「打开 GLB」选择 ' + targetCfg.fileName + '。';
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
if (!singleCampus) {
  for (const btn of document.querySelectorAll('.campus-switch [data-scope]')) {
    btn.onclick = () => {
      const targetScope = btn.dataset.scope;
      const targetCampus = targetScope === 'pidu' ? 'pidu' : 'yibin';
      if (loadedCampus === targetCampus && campus) {
        cancelLoad();
        message.hidden = true;
        $('#navigation').hidden = false;
        activeCampus = targetCampus;
        activeScope = targetScope;
        syncChrome(true, true);
        preset(targetScope === 'town' && townStart < views.length ? townStart : 0);
      } else {
        load(null, {
          targetCampus,
          targetScope,
          startView: targetScope === 'town' ? null : 0,
          updateUrl: true,
        });
      }
    };
  }
}
$('#help').onclick = () => { held.clear(); $('#guide').showModal(); };
$('#rooms').onclick = () => {
  const first = activeCampus === 'pidu' ? '图书馆阅览区' : '活动中心多功能厅';
  const preferred = views.findIndex(view => view[0] === first);
  const next = Number($('#view').value) + 1;
  preset(!inInterior ? (preferred < 0 ? interiorStart : preferred)
    : next < interiorEnd ? next : interiorStart);
};
$('#home').onclick = () => street>=0 ? streetView(street) : preset(Number($('#view').value));
$('#walk').onclick = () => { if(rider) streetView(street,false); if (!walk) mode(true); };
$('#fly').onclick = () => { releaseRide(); if (walk) mode(false); };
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
  if(rider) {
    gazeYaw-=(e.clientX-drag.x)*.004;
    gazePitch=THREE.MathUtils.clamp(gazePitch-(e.clientY-drag.y)*.004,-1.24,1.24);
  }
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
document.addEventListener('visibilitychange', () => {
  held.clear();
  lastTraffic=last=0;
  dirty=true;
});
function move(forward, right, up) {
  releaseRide();
  const yaw = camera.rotation.y;
  const cos = Math.cos(yaw), sin = Math.sin(yaw);
  const dx = right * cos - forward * sin, dz = -right * sin - forward * cos;
  const p = camera.position;
  if (walk && paths) {
    const next = paths.move(p.x, p.z, dx, dz, protect, p.y);
    // Re-enable distant landscape as soon as the visitor walks outside.
    if (protect && !!next.room !== inInterior) {
      inInterior = !!next.room;
      $('#rooms').textContent = inInterior ? '下一处' : '看室内';
      $('#rooms').title = inInterior ? '下一处室内机位' : '进入室内漫游';
    }
    if(protect && traffic?.sim.blocks(p,next)) {
      $('#status').textContent='注意来车';
      return;
    }
    const status = next.blocked || (next.crossing ? '桥面' : '');
    if ($('#status').textContent !== status) $('#status').textContent = status;
    if (p.x === next.x && p.z === next.z) return;
    p.x = next.x;
    p.z = next.z;
    p.y = next.y ?? eyeHeight();
  } else {
    const fb = currentConfig().flyBounds;
    p.x = THREE.MathUtils.clamp(p.x + dx, fb.minX, fb.maxX);
    p.z = THREE.MathUtils.clamp(p.z + dz, fb.minZ, fb.maxZ);
    const inCore = Math.hypot(p.x, p.z) < 600;
    const minY = inCore ? fb.coreMinY : fb.minY;
    p.y = walk ? eyeHeight() : THREE.MathUtils.clamp(p.y + up, minY, fb.maxY);
  }
  dirty = true;
}
canvas.addEventListener('wheel', event => {
  event.preventDefault();
  const flyWheel = inInterior ? .009 : .15 + Math.min(.55, Math.max(0, camera.position.y - 120) * .001);
  const distance = -THREE.MathUtils.clamp(event.deltaY, -120, 120) * (walk ? .014 : flyWheel);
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
    if (inInterior && !walk && camera.position.y > 20) {
      inInterior = false;
      $('#rooms').textContent = '看室内';
      updateGuard();
    }
    const fast = held.has('ShiftLeft') || held.has('ShiftRight');
    const flySpeed = inInterior ? 2.75 : 28 + Math.min(132, Math.max(0, camera.position.y - 80) * .22);
    const d = dt * (walk ? 2.45 : flySpeed) * (fast ? 3 : 1) / length;
    move(forward * d, right * d, up * d);
  }
  const animate=traffic && !paused && !$('#guide').open && !inInterior;
  if (!dirty && !animate) { lastTraffic=0; return; }
  if (!dirty && lastTraffic && now-lastTraffic<(software?100:31)) return;
  if (animate && lastTraffic) {
    traffic.sim.tick(Math.min((now-lastTraffic)/1000,.3),walk && protect?camera.position:null);
  }
  lastTraffic=animate?now:0;
  if(rider) {
    rideCamera();
    dirty=true;
  }
  if (dirty) {
    updateFog();
    const heading = Math.round(-THREE.MathUtils.radToDeg(camera.rotation.y));
    $('#bearing').textContent = '方位 ' + ((heading % 360 + 360) % 360) + '°';
    $('#altitude').textContent = '标高 ' + camera.position.y.toFixed(1) + ' m';
    indoorRange();
    updateInteriorLighting();
    draws?.update(camera,canvas.height,renderer.shadowMap.enabled && renderer.shadowMap.needsUpdate);
  }
  const visible=traffic ? traffic.pose(camera) : 0;
  if(!dirty && !visible && !lastVisible) return;
  const useAO=!!(contacts || (inInterior && roomContacts));
  if (traffic && backdrop && (visible || lastVisible)) {
    traffic.group.visible=false;
    backdrop(scene,camera,useAO,!dirty && lastVisible);
    if(visible) {
      const sky=scene.background;
      scene.background=null;
      campus.visible=false;
      traffic.group.visible=true;
      renderer.autoClear=false;
      renderer.render(scene,camera);
      renderer.autoClear=true;
      campus.visible=true;
      scene.background=sky;
    }
    traffic.group.visible=true;
  } else if(useAO) {
    backdrop(scene,camera,true,false);
  } else {
    renderer.render(scene,camera);
  }
  lastVisible=!!visible;
  if (firstFrame === loading) {
    const token = firstFrame;
    firstFrame = null;
    // Keep loading feedback visible while WebGL compiles the first frame.
    requestAnimationFrame(() => {
      if (token !== loading) return;
      message.hidden = true;
      message.classList.remove('loading');
      $('#navigation').hidden = false;
    });
  }
  dirty = false;
}
requestAnimationFrame(frame);
load();
