// Local CC0 scans and a photographic sky from the same sources as the Cycles
// scene. A failed fetch leaves the procedural ground/sky available offline.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

const version=new URL(import.meta.url).search;
const url=file=>new URL('./finishes/'+file+version,import.meta.url).href;
const definitions={
  grass:[4.3,.16,.12,.049,.68,.54],
  road:[3.2,.24,.225,.213,.55,.42],
  paving:[3.3,.137,.126,.11,.27,.13],
  wall:[1.805,.356,.32,.262,.33,.21],
};
const enabled=new URLSearchParams(location.search).get('materials')!=='0';

async function getScans() {
  if(!enabled) return null;
  const loader=new THREE.TextureLoader();
  const result={};
  await Promise.all(Object.keys(definitions).map(async key=>{
    const [albedo,normal]=await Promise.all(['color','normal'].map(type=>loader.loadAsync(url(key+'-'+type+'.webp'))));
    for(const map of [albedo,normal]) {
      map.wrapS=map.wrapT=THREE.RepeatWrapping;
      map.anisotropy=4;
    }
    albedo.colorSpace=THREE.SRGBColorSpace;
    result[key]={albedo,normal};
  }));
  return result;
}

async function skyProbe() {
  if(!enabled) return null;
  const hdr=await new HDRLoader().setDataType(THREE.FloatType).loadAsync(url('sky.hdr'));
  // Direct sunlight is evaluated by the directional light separately.
  // Limit the solar disk in the IBL and keep the cloud radiance linear.
  const pixels=hdr.image.data;
  const small=new Uint16Array(pixels.length);
  for(let j=0;j<pixels.length;j++) small[j]=THREE.DataUtils.toHalfFloat(Math.min(pixels[j],9));
  hdr.type=THREE.HalfFloatType;
  hdr.image.data=small;
  hdr.mapping=THREE.EquirectangularReflectionMapping;
  return hdr;
}
export const lightProbe=skyProbe().catch(()=>null);
export const finishes=getScans().catch(()=>null);

function lookup(name) {
  if (/^(?:grass|yb_sedge|pd_urban_green|pd_plain|yo_field)$/.test(name)) return 'grass';
  if (/^(?:asphalt|yo_road|pd_city_road|roadpaint|yellowline)$/.test(name)) return 'road';
  if (/^(?:paving|kerb|sandstone|yo_path|pd_walk|pd_path)$/.test(name)) return 'paving';
  if (/^(?:white|concrete|stone|plaster|brick|pd_(stone|ivory|cream|plinth|greybrick|redbrick|dewu_red|yunming_red|gate_white|dorm_accent|crimson)|yb_(ivory|lime|precast|plaster)|ys_(cream|wall)|cdtuf_(wall|cream|plaster))$/.test(name)) return 'wall';
}
const scan=/*glsl*/`
  {
    vec3 surfacePosition=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
    vec3 axisNormal=normalize(normal*mat3(viewMatrix));
    vec3 across=abs(axisNormal.y)<.89 ? normalize(cross(vec3(0.,1.,0.),axisNormal)) : vec3(1.,0.,0.);
    vec3 along=normalize(cross(axisNormal,across));
    vec2 m=vec2(dot(surfacePosition,across),dot(surfacePosition,along));
    vec2 uvScan=m / worldRepeat;
    // A second, decorrelated sample softens repetition in the raw grass
    // and aggregate, while retaining the original texture's dimensions.
    vec3 tint=texture2D(scanBase,uvScan).rgb / scanMean;
    vec2 perturb=texture2D(scanSlope,uvScan).rg*2.-1.;
    float noise=texture2D(scanBase,vec2(.81*m.x-.57*m.y,.57*m.x+.81*m.y)/15.).g/scanMean.g;
    float d=length(vViewPosition);
    float frequency=1.-smoothstep(45.,290.,d);
    float amount=scanStrength*mix(.25,1.,frequency);
    #ifdef FINISH_WALL
      // Runoff near the foot of walls, subtle streaks on external plaster.
      float deposit=texture2D(scanBase,vec2(m.x*.38, m.y*.04)).r/scanMean.r;
      float dirt=(1.-smoothstep(.22,1.38,surfacePosition.y+.39*(deposit-1.)))*.235;
      amount*=.78;
      diffuseColor.rgb *= (1.-dirt)*clamp(.87+.10*deposit,.85,1.04);
    #endif
    diffuseColor.rgb*=mix(vec3(1.),clamp(.83*tint+.17*noise,vec3(.18),vec3(2.2)),amount);
    roughnessFactor=clamp(roughnessFactor+(1.-tint.g)*.087*frequency,.2,1.);
    vec3 inclined=across*perturb.x+along*perturb.y;
    normal=normalize(normal+mat3(viewMatrix)*inclined*(frequency*scanHeight));
  }
`;

export function applyScans(root,assets) {
  if(!assets) return;
  const seen=new Set();
  root.traverse(obj=>{
    const m=obj.material;
    if (!obj.isMesh || seen.has(m) || !m?.isMeshStandardMaterial || m.map || m.transparent) return;
    seen.add(m);
    const key=lookup(m.name);
    if (!key) return;
    const maps=assets[key];
    const [size,r,g,b,amount,height]=definitions[key];
    const original=m.onBeforeCompile, cacheName=m.customProgramCacheKey();
    m.customProgramCacheKey=()=>cacheName+'-scan-v1-'+key;
    m.onBeforeCompile=function(shader,renderer) {
      original.call(this,shader,renderer);
      Object.assign(shader.uniforms,{
        scanBase:{value:maps.albedo},scanSlope:{value:maps.normal},worldRepeat:{value:size},
        scanMean:{value:new THREE.Vector3(r,g,b)},scanStrength:{value:amount},scanHeight:{value:height}
      });
      shader.fragmentShader=`
        #define FINISH_${key.toUpperCase()}
        uniform sampler2D scanBase,scanSlope;
        uniform float worldRepeat,scanStrength,scanHeight;
        uniform vec3 scanMean;
      `+shader.fragmentShader.replace('#include <emissivemap_fragment>',
                                       '#include <emissivemap_fragment>\n'+scan);
    };
    m.needsUpdate=true;
  });
}
