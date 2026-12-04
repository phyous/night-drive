import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { AfterimagePass } from 'three/addons/postprocessing/AfterimagePass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// Final lens pass: zoom blur on builds, chromatic aberration on kicks, grain, vignette,
// cinematic letterbox, impact flash, and an optional airplane-window mask.
const LensShader = {
  uniforms: {
    tDiffuse: { value: null }, uRes: { value: new THREE.Vector2(1, 1) }, uTime: { value: 0 },
    uAberr: { value: 0 }, uZoom: { value: 0 }, uFlash: { value: 0 }, uGrain: { value: 0.05 },
    uLetterbox: { value: 0 }, uWindow: { value: 0 }, uShake: { value: new THREE.Vector2() }, uVignette: { value: 1 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 uRes; uniform float uTime, uAberr, uZoom, uFlash, uGrain, uLetterbox, uWindow, uVignette; uniform vec2 uShake;
    varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    float rbox(vec2 p, vec2 b, float r){ vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
    void main(){
      vec2 uv = vUv + uShake;
      vec2 d = uv - 0.5;
      vec3 col = vec3(0.0); float tot = 0.0;
      for (int i = 0; i < 10; i++) {
        float s = 1.0 - uZoom * float(i) / 10.0 * 0.16; float w = 1.0 - float(i) / 14.0;
        col.r += texture2D(tDiffuse, 0.5 + d * (1.0 + uAberr) * s).r * w;
        col.g += texture2D(tDiffuse, 0.5 + d * s).g * w;
        col.b += texture2D(tDiffuse, 0.5 + d * (1.0 - uAberr) * s).b * w;
        tot += w;
      }
      col /= tot;
      float ar = uRes.x / uRes.y;
      col *= mix(1.0, 1.0 - dot(d * vec2(ar, 1.0), d * vec2(ar, 1.0)) * 0.55, uVignette);
      col += (h(vUv * uRes + fract(uTime * 7.1) * 91.0) - 0.5) * uGrain;
      col = mix(col, vec3(1.0), uFlash);
      if (uWindow > 0.001) {
        vec2 q = d * vec2(ar, 1.0);
        float win = rbox(q, vec2(0.34, 0.44) * (1.0 + (1.0 - uWindow) * 2.2), 0.26);
        vec3 frame = mix(vec3(0.05, 0.05, 0.06), vec3(0.16, 0.16, 0.18), smoothstep(0.0, 0.25, win)) * (0.7 + 0.3 * smoothstep(0.6, -0.4, q.y));
        float edge = smoothstep(0.0, 0.012, win);
        col = mix(col, frame, edge);
        col += vec3(0.25) * exp(-abs(win) * 90.0) * 0.4;
      }
      float lb = uLetterbox * 0.12;
      col *= step(lb, vUv.y) * step(vUv.y, 1.0 - lb);
      gl_FragColor = vec4(col, 1.0);
    }`,
};


// Anisotropy-free Kuwahara filter: flattens the render into painterly brush regions.
const PaintShader = {
  uniforms: { tDiffuse: { value: null }, uRes: { value: new THREE.Vector2(1, 1) }, uRadius: { value: 3 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 uRes; uniform float uRadius; varying vec2 vUv;
    void main(){
      vec2 px = 1.0 / uRes; vec3 m[4]; vec3 s[4];
      for (int k = 0; k < 4; k++) { m[k] = vec3(0.0); s[k] = vec3(0.0); }
      vec2 dirs[4]; dirs[0] = vec2(-1.0, -1.0); dirs[1] = vec2(1.0, -1.0); dirs[2] = vec2(-1.0, 1.0); dirs[3] = vec2(1.0, 1.0);
      float n = 0.0;
      for (int j = 0; j <= 4; j++) for (int i = 0; i <= 4; i++) {
        if (float(i) > uRadius || float(j) > uRadius) continue;
        for (int k = 0; k < 4; k++) { vec3 c = texture2D(tDiffuse, vUv + vec2(float(i), float(j)) * dirs[k] * px).rgb; m[k] += c; s[k] += c * c; }
        n += 1.0;
      }
      float best = 1e9; vec3 outc = vec3(0.0);
      for (int k = 0; k < 4; k++) { vec3 mu = m[k] / n; vec3 v = abs(s[k] / n - mu * mu); float sv = v.r + v.g + v.b; if (sv < best) { best = sv; outc = mu; } }
      gl_FragColor = vec4(outc, 1.0);
    }`,
};

export class Post {
  constructor(renderer) {
    this.renderer = renderer;
    this.composer = new EffectComposer(renderer);
    this.render = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 1.0, 0.6, 0.15);
    this.trail = new AfterimagePass(0.0);
    this.lens = new ShaderPass(LensShader);
    this.paint = new ShaderPass(PaintShader); this.paint.enabled = false;
    this.out = new OutputPass();
    for (const p of [this.render, this.paint, this.trail, this.bloom, this.lens, this.out]) this.composer.addPass(p);
  }
  setSize(w, h, pr) {
    this.composer.setPixelRatio(pr); this.composer.setSize(w, h);
    this.bloom.setSize(Math.round(w * pr / 2), Math.round(h * pr / 2));
    this.lens.uniforms.uRes.value.set(w * pr, h * pr); this.paint.uniforms.uRes.value.set(w * pr, h * pr);
  }
  frame(scene, camera, fx, dt) {
    this.render.scene = scene; this.render.camera = camera;
    this.bloom.strength = fx.bloom; this.bloom.radius = fx.bloomRadius ?? 0.6; this.bloom.threshold = fx.threshold ?? 0.15;
    this.paint.enabled = (fx.paint || 0) > 0; this.paint.uniforms.uRadius.value = fx.paint || 0;
    this.trail.enabled = fx.trail > 0.01; this.trail.uniforms.damp.value = fx.trail;
    const u = this.lens.uniforms;
    u.uTime.value += dt; u.uAberr.value = fx.aberr; u.uZoom.value = fx.zoom; u.uFlash.value = fx.flash;
    u.uGrain.value = fx.grain ?? 0.05; u.uLetterbox.value = fx.letterbox ?? 0; u.uWindow.value = fx.window ?? 0;
    u.uShake.value.set((Math.random() - 0.5) * fx.shake, (Math.random() - 0.5) * fx.shake);
    this.composer.render(dt);
  }
}
