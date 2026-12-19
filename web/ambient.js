// Screen-space ambient obscurance for opaque campus surfaces. Uses the
// colour pass's logarithmic depth, so no second pass over the scene or
// duplicate draw of the trees is needed. Distances below are in metres.
import * as THREE from 'three';

const vertexShader = `
varying vec2 uvScreen;
void main() {
  uvScreen = position.xy * .5 + .5;
  gl_Position = vec4(position.xy, 0., 1.);
}
`;

const fragmentShader = `
varying vec2 uvScreen;
uniform sampler2D colour, depth;
uniform vec2 pixel, slope;
uniform float rangeLog;
uniform bool applyAO;

vec3 pointAt(vec2 st) {
  float z = exp2(texture2D(depth, st).r * rangeLog) - 1.;
  return vec3((st * 2. - 1.) * slope, -1.) * z;
}
vec3 tangentAt(vec3 p, vec2 delta) {
  vec3 f = pointAt(uvScreen + delta) - p;
  vec3 b = p - pointAt(uvScreen - delta);
  return abs(f.z) < abs(b.z) ? f : b;
}

float obscurance() {
  vec3 p = pointAt(uvScreen);
  if (p.z < -330. || p.z >= -.08) return 0.;
  // Reconstruct the normal on the nearer surface at silhouettes.
  vec3 crossN = cross(tangentAt(p,vec2(pixel.x,0.)), tangentAt(p,vec2(0.,pixel.y)));
  vec3 n = crossN * inversesqrt(max(dot(crossN,crossN),1.e-18));
  float footprint = -2. * p.z * slope.y * pixel.y;
  float radius = clamp(.68 - p.z * .033, .72, 4.5);
  float pixels = min(radius / footprint, 52.);
  if (pixels < 1.5) return 0.;
  float sum = 0.;
  // A fixed low-discrepancy spiral keeps contact detail stable when walking.
  vec2 dir = vec2(.92388,.38268);
  for (int i = 0; i < 16; ++i) {
    float t = (float(i) + .5) / 16.;
    vec2 offset = dir * (1. + pixels * t * t);
    dir = mat2(-.737369, .67549, -.67549,-.737369) * dir;
    vec2 st = uvScreen + floor(offset + .5) * pixel;
    if (any(lessThan(st, vec2(0.))) || any(greaterThan(st, vec2(1.)))) continue;
    vec3 v = pointAt(st) - p;
    float d = max(length(v),.0001);
    float w = max(0.,1. - d*d/(radius*radius));
    sum += w*w * max(0., (dot(n,v) - .0015) / d - .06);
  }
  return min(.53, sum * .157) * (1. - smoothstep(170.,330.,-p.z));
}

void main() {
  vec4 raw = texture2D(colour,uvScreen);
  gl_FragDepth = texture2D(depth,uvScreen).r;
  gl_FragColor = vec4(raw.rgb * (applyAO ? 1. - obscurance() : 1.),raw.a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

export function contactPass(renderer, {allowSingleSample=false}={}) {
  const gl = renderer.getContext();
  if (!renderer.extensions.has('EXT_color_buffer_float')) return null;
  const samples = gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES);
  const counts = gl.getInternalformatParameter(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, gl.SAMPLES);
  const count = samples && Array.from(samples).find(n => n > 0 && n <= 4 && counts?.includes(n));
  if (!count && !allowSingleSample) return null;
  const depth = new THREE.DepthTexture(1,1,THREE.UnsignedIntType);
  const target = new THREE.WebGLRenderTarget(1,1,{
    type:THREE.HalfFloatType, depthTexture:depth, samples:allowSingleSample?0:count
  });
  const uniforms = {
    pixel:{value:new THREE.Vector2()}, slope:{value:new THREE.Vector2()}, rangeLog:{value:0},
    applyAO:{value:true}, colour:{value:target.texture}, depth:{value:depth}
  };
  const triangle = new THREE.BufferGeometry();
  triangle.setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,3,-1,0,-1,3,0],3));
  const pass = new THREE.Mesh(triangle,new THREE.ShaderMaterial({
    vertexShader,fragmentShader,uniforms,depthWrite:true,depthTest:true,depthFunc:THREE.AlwaysDepth
  }));
  pass.frustumCulled = false;
  const ortho = new THREE.OrthographicCamera(-1,1,1,-1,0,1);
  const size = new THREE.Vector2();
  // Rendering a street full of trees for each tyre rotation is expensive.
  // Cache only the current camera's static colour + depth. Reproject nothing:
  // every change of camera, light, size or site invalidates the entire pass.
  // Keep AO in a separate resolved target to avoid 16 taps per moving frame.
  let available=true, occluded, current=false;
  const draw=(scene,camera,applyAO=true,reuse=false) => {
    if (!available) return renderer.render(scene,camera);
    renderer.getDrawingBufferSize(size);
    const resized = target.width !== size.x || target.height !== size.y;
    if (reuse && current && !resized) {
      renderer.render(pass,ortho);
      return;
    }
    target.setSize(size.x,size.y);
    uniforms.pixel.value.set(1/size.x,1/size.y);
    const proj = camera.projectionMatrix.elements;
    uniforms.slope.value.set(1/proj[0],1/proj[5]);
    uniforms.rangeLog.value = Math.log2(camera.far + 1);
    renderer.setRenderTarget(target);
    if (resized && gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
      renderer.setRenderTarget(null);
      available = false;
      target.dispose();
      occluded?.dispose();
      triangle.dispose();
      pass.material.dispose();
      return renderer.render(scene,camera);
    }
    renderer.render(scene,camera);
    uniforms.colour.value=target.texture;
    uniforms.applyAO.value=applyAO;
    if(applyAO) {
      occluded ??= new THREE.WebGLRenderTarget(1,1,{type:THREE.HalfFloatType,depthBuffer:false});
      occluded.setSize(size.x,size.y);
      renderer.setRenderTarget(occluded);
      renderer.render(pass,ortho);
      uniforms.colour.value=occluded.texture;
      uniforms.applyAO.value=false;
    }
    renderer.setRenderTarget(null);
    renderer.render(pass,ortho);
    current=true;
  };
  return draw;
}
