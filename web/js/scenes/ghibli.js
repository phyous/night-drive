// Painterly "Ghibli" toolkit: sky dome with painted cumulus, toon terrain with wind shimmer,
// ~80k instanced grass blades that ripple in the wind, a stylized tree, and drifting petals.
// Shared by meadow.js (day → golden hour) and dusk.js (night house on the hill).
import * as THREE from 'three';

// Terrain height (kept identical in JS and GLSL).
export const HEIGHT_GLSL = `
uniform vec3 uHill;  // x, z, height of an optional bump for a house/tree
float terrainH(vec2 p){
  float h = 5.5 * sin(p.x * 0.021) * cos(p.y * 0.016) + 2.6 * sin(p.x * 0.052 + 1.3) * sin(p.y * 0.043) + 1.1 * sin(p.y * 0.11 + p.x * 0.07);
  vec2 d = p - uHill.xy; h += uHill.z * exp(-dot(d, d) / 900.0);
  return h;
}`;
export function terrainH(x, z, hill = [0, 0, 0]) {
  let h = 5.5 * Math.sin(x * 0.021) * Math.cos(z * 0.016) + 2.6 * Math.sin(x * 0.052 + 1.3) * Math.sin(z * 0.043) + 1.1 * Math.sin(z * 0.11 + x * 0.07);
  const dx = x - hill[0], dz = z - hill[1]; h += hill[2] * Math.exp(-(dx * dx + dz * dz) / 900);
  return h;
}

const NOISE = `
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ v += a * noise(p); p = p * 2.03 + 17.1; a *= 0.5; } return v; }`;

// Shared uniforms every Ghibli material reads. Palette is driven from JS per time of day.
export function makeUniforms() {
  return {
    uTime: { value: 0 }, uWind: { value: 1 }, uGust: { value: 0 }, uKick: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.3, 0.5, -1).normalize() }, uSunCol: { value: new THREE.Color(1, 0.95, 0.85) },
    uZenith: { value: new THREE.Color(0.18, 0.42, 0.85) }, uHorizon: { value: new THREE.Color(0.75, 0.88, 1.0) },
    uGrassA: { value: new THREE.Color(0.08, 0.28, 0.1) }, uGrassB: { value: new THREE.Color(0.55, 0.78, 0.25) },
    uShadow: { value: new THREE.Color(0.2, 0.3, 0.5) }, uCloudLit: { value: new THREE.Color(1, 1, 1) }, uCloudShade: { value: new THREE.Color(0.55, 0.65, 0.85) },
    uNight: { value: 0 }, uStars: { value: 0 }, uCam: { value: new THREE.Vector3() }, uHill: { value: new THREE.Vector3(0, 0, 0) },
    uFogCol: { value: new THREE.Color(0.75, 0.85, 0.95) }, uFogDist: { value: 420 },
  };
}

// Palette presets; lerp between them with setPalette(u, a, b, t).
export const PALETTES = {
  noon:   { zen: [0.1, 0.36, 0.86], hor: [0.62, 0.82, 0.98], sun: [1, 0.96, 0.88], gA: [0.05, 0.3, 0.12], gB: [0.45, 0.78, 0.2], sh: [0.2, 0.3, 0.52], cl: [1, 1, 1], cs: [0.5, 0.6, 0.82], fog: [0.72, 0.86, 1.0], night: 0, stars: 0, sunY: 0.55, sunZ: 0.7 },
  golden: { zen: [0.2, 0.3, 0.7], hor: [1.0, 0.72, 0.45], sun: [1.3, 0.8, 0.45], gA: [0.1, 0.2, 0.07], gB: [0.85, 0.72, 0.25], sh: [0.35, 0.25, 0.5], cl: [1.25, 0.9, 0.7], cs: [0.6, 0.45, 0.65], fog: [1.0, 0.75, 0.55], night: 0.1, stars: 0, sunY: 0.1, sunZ: -0.9 },
  dusk:   { zen: [0.06, 0.08, 0.3], hor: [0.95, 0.45, 0.4], sun: [1.0, 0.45, 0.35], gA: [0.04, 0.08, 0.1], gB: [0.25, 0.28, 0.3], sh: [0.15, 0.12, 0.35], cl: [0.95, 0.55, 0.6], cs: [0.3, 0.25, 0.5], fog: [0.45, 0.3, 0.45], night: 0.5, stars: 0.4, sunY: -0.02, sunZ: -1.2 },
  night:  { zen: [0.01, 0.02, 0.08], hor: [0.08, 0.12, 0.28], sun: [0.55, 0.65, 1.0], gA: [0.01, 0.03, 0.05], gB: [0.08, 0.16, 0.22], sh: [0.04, 0.06, 0.16], cl: [0.35, 0.42, 0.65], cs: [0.08, 0.1, 0.22], fog: [0.06, 0.09, 0.2], night: 1, stars: 1, sunY: 0.35, sunZ: 0.4 },
};
export function setPalette(u, a, b, t) {
  const A = PALETTES[a], Bp = PALETTES[b], L = (x, y) => x + (y - x) * t;
  const c = (k, key) => u[k].value.setRGB(L(A[key][0], Bp[key][0]), L(A[key][1], Bp[key][1]), L(A[key][2], Bp[key][2]), THREE.SRGBColorSpace);
  c('uZenith', 'zen'); c('uHorizon', 'hor'); c('uSunCol', 'sun'); c('uGrassA', 'gA'); c('uGrassB', 'gB'); c('uShadow', 'sh');
  c('uCloudLit', 'cl'); c('uCloudShade', 'cs'); c('uFogCol', 'fog');
  u.uNight.value = L(A.night, Bp.night); u.uStars.value = L(A.stars, Bp.stars);
  const sy = L(A.sunY, Bp.sunY), sz = L(A.sunZ ?? 0.6, Bp.sunZ ?? 0.6); u.uSunDir.value.set(0.75, sy, sz).normalize();
}

export function makeSky(u) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), new THREE.ShaderMaterial({
    uniforms: u, side: THREE.BackSide, depthWrite: false,
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      uniform vec3 uZenith, uHorizon, uSunDir, uSunCol, uCloudLit, uCloudShade; uniform float uTime, uNight, uStars; varying vec3 vD;
      ${NOISE}
      float cloudField(vec2 p){ vec2 q = vec2(fbm(p + uTime * 0.01), fbm(p + 5.2)); return fbm(p + q * 1.6); }
      void main(){
        vec3 d = normalize(vD); float y = d.y;
        vec3 col = mix(uHorizon, uZenith, pow(smoothstep(-0.02, 0.7, y), 0.7));
        float sd = max(dot(d, uSunDir), 0.0);
        col += uSunCol * (pow(sd, 900.0) * 6.0 * (1.0 - uNight * 0.7) + pow(sd, 8.0) * 0.35);
        // stars + moon at night
        vec3 sp = floor(d * 380.0); float st = step(0.997, fract(sin(dot(sp, vec3(12.9, 78.2, 45.1))) * 43758.5));
        col += st * uStars * smoothstep(0.05, 0.35, y) * (0.6 + 0.4 * sin(uTime * 2.0 + sp.x));
        // towering painted cumulus near the horizon
        float az = atan(d.x, -d.z);
        vec2 cp = vec2(az * 3.2, y * 7.0);
        float n = cloudField(cp * 1.3 + vec2(uTime * 0.004, 0.0));
        float tower = n - smoothstep(0.0, 0.42, y) * 0.75 + 0.18;
        float mask = smoothstep(0.42, 0.47, tower) * smoothstep(-0.06, 0.02, y);
        float e = 0.02;
        float nx = cloudField((cp + vec2(e, 0.0)) * 1.3 + vec2(uTime * 0.004, 0.0)) - n;
        float ny = cloudField((cp + vec2(0.0, e)) * 1.3 + vec2(uTime * 0.004, 0.0)) - n;
        vec2 g = normalize(vec2(nx, ny) + 1e-5);
        vec2 sunScreen = normalize(vec2(uSunDir.x, uSunDir.y) + vec2(0.0, 0.4));
        float lit = dot(-g, sunScreen) * 0.5 + 0.5 + (y - 0.1);
        float tone = lit > 0.62 ? 1.0 : (lit > 0.4 ? 0.62 : 0.3);
        vec3 cc = mix(uCloudShade, uCloudLit, tone);
        cc += uCloudLit * smoothstep(0.47, 0.43, tower) * 0.25;  // bright rim
        col = mix(col, cc, mask);
        // high wispy streaks
        float wisp = smoothstep(0.55, 0.8, fbm(vec2(az * 1.5, y * 22.0) + uTime * 0.006)) * smoothstep(0.15, 0.5, y) * 0.35;
        col = mix(col, uCloudLit, wisp * (1.0 - mask));
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  m.renderOrder = -1; return m;
}

export function makeTerrain(u, size = 2600, seg = 280) {
  const g = new THREE.PlaneGeometry(size, size, seg, seg); g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: u,
    vertexShader: `
      uniform vec3 uCam; varying vec3 vW; varying vec3 vN; ${HEIGHT_GLSL}
      void main(){
        vec3 p = position; p.xz += floor(uCam.xz / 8.0) * 8.0;
        p.y = terrainH(p.xz);
        float e = 1.0; vN = normalize(vec3(terrainH(p.xz - vec2(e, 0.0)) - terrainH(p.xz + vec2(e, 0.0)), 2.0 * e, terrainH(p.xz - vec2(0.0, e)) - terrainH(p.xz + vec2(0.0, e))));
        vW = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: `
      uniform vec3 uSunDir, uGrassA, uGrassB, uShadow, uFogCol, uCam; uniform float uTime, uWind, uGust, uFogDist, uNight; varying vec3 vW; varying vec3 vN;
      ${NOISE}
      void main(){
        float l = dot(vN, uSunDir);
        float tone = l > 0.35 ? 1.0 : (l > 0.05 ? 0.7 : 0.45);
        float patchy = fbm(vW.xz * 0.03);
        vec3 base = mix(uGrassA, uGrassB, 0.35 + 0.45 * patchy);
        // wind waves travelling across the field, like the light streaks in painted grass
        float wave = fbm(vW.xz * vec2(0.03, 0.08) - vec2(uTime * 0.25 * uWind, uTime * 0.1));
        base = mix(base, uGrassB * 1.25, smoothstep(0.55, 0.75, wave) * (0.35 + 0.4 * uGust));
        vec3 col = mix(uShadow * base * 1.6, base, tone);
        float dist = length(vW - uCam);
        col = mix(col, uFogCol, smoothstep(uFogDist * 0.35, uFogDist, dist) * 0.6);
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  m.frustumCulled = false; return m;
}

export function makeGrass(u, count, patch = 70) {
  const blade = new THREE.PlaneGeometry(0.11, 1, 1, 5); blade.translate(0, 0.5, 0);
  const g = new THREE.InstancedBufferGeometry();
  g.index = blade.index; g.attributes.position = blade.attributes.position; g.attributes.uv = blade.attributes.uv;
  const a = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) a.set([(Math.random() - 0.5) * patch, (Math.random() - 0.5) * patch, Math.random() * 6.283, 0.55 + Math.random() * 0.9], i * 4);
  g.setAttribute('aB', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = count;
  const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { ...u, uPatch: { value: patch } }, side: THREE.DoubleSide,
    vertexShader: `
      attribute vec4 aB; uniform vec3 uCam; uniform float uTime, uWind, uGust, uPatch; varying float vT; varying float vCrest; varying float vFade; varying vec3 vW;
      ${HEIGHT_GLSL}
      ${NOISE}
      void main(){
        vec2 o = aB.xy; vec2 w = o + uPatch * floor((uCam.xz - o) / uPatch + 0.5);
        float edge = length(w - uCam.xz) / (uPatch * 0.5);
        vFade = 1.0 - smoothstep(0.7, 1.0, edge);
        float t = uv.y; vT = t;
        float hgt = aB.w * (0.9 + 0.2 * noise(w * 0.2)) * vFade;
        float c = cos(aB.z), s = sin(aB.z);
        vec3 p = vec3(position.x * (1.0 - t * 0.85) * c, position.y * hgt, position.x * (1.0 - t * 0.85) * s);
        float wave = fbm(w * vec2(0.03, 0.08) - vec2(uTime * 0.25 * uWind, uTime * 0.1));
        vCrest = smoothstep(0.55, 0.75, wave);
        float bend = (0.25 + 0.9 * vCrest * (0.6 + uGust) + 0.12 * sin(uTime * 3.0 + w.x * 0.7 + w.y * 0.5)) * uWind;
        p.x += bend * t * t * hgt * 0.9; p.y -= bend * t * t * hgt * 0.25;
        vec3 wp = vec3(w.x, terrainH(w), w.y) + p;
        vW = wp; gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
      }`,
    fragmentShader: `
      uniform vec3 uGrassA, uGrassB, uShadow, uFogCol, uCam; uniform float uFogDist, uGust; varying float vT; varying float vCrest; varying float vFade; varying vec3 vW;
      void main(){
        vec3 col = mix(uGrassA, uGrassB, pow(vT, 1.2));
        col = mix(col, uGrassB * 1.3, vCrest * vT * (0.4 + 0.4 * uGust));
        col = mix(col, uFogCol, smoothstep(uFogDist * 0.35, uFogDist, length(vW - uCam)) * 0.6);
        if (vFade < 0.02) discard;
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  mesh.frustumCulled = false; return mesh;
}

// Stylized tree: tapered trunk + noise-displaced foliage clumps with 3-tone toon shading and sway.
export function makeTree(u, { x, z, scale = 1, hill }) {
  const group = new THREE.Group();
  const y0 = terrainH(x, z, hill);
  const bark = new THREE.MeshBasicMaterial({ color: 0x2a1c16 });
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 1.1, 9, 10), bark); trunk.position.y = 4.5; group.add(trunk);
  for (const [bx, by, bz, r] of [[2.5, 7, 0.5, 0.35], [-2.2, 7.5, -0.8, 0.3], [0.4, 8, 2.2, 0.28]]) {
    const b = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.6, r, 4.5, 6), bark);
    b.position.set(bx * 0.5, by, bz * 0.5); b.lookAt(bx * 2, by + 3, bz * 2); b.rotateX(Math.PI / 2); group.add(b);
  }
  const leafMat = new THREE.ShaderMaterial({
    uniforms: u,
    vertexShader: `
      uniform float uTime, uWind, uGust; varying vec3 vN; varying vec3 vW; varying float vNoise;
      ${NOISE}
      void main(){
        vec3 wp = (modelMatrix * vec4(position, 1.0)).xyz;
        float n = noise(position.xz * 1.3 + position.y) * 0.9 + noise(position.xy * 3.0) * 0.4;
        vec3 p = position + normal * (n - 0.5) * 1.1;
        vec4 w = modelMatrix * vec4(p, 1.0);
        w.x += sin(uTime * 1.4 + w.y * 0.3) * 0.25 * uWind * (0.5 + uGust) * (w.y * 0.06);
        vN = normalize(mat3(modelMatrix) * normal); vW = w.xyz; vNoise = n;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: `
      uniform vec3 uSunDir, uGrassA, uGrassB, uShadow, uFogCol, uCam; uniform float uFogDist; varying vec3 vN; varying vec3 vW; varying float vNoise;
      void main(){
        float l = dot(normalize(vN), uSunDir) + (vNoise - 0.5) * 0.6;
        vec3 leaf = uGrassB * vec3(0.55, 0.85, 0.7);
        vec3 col = l > 0.45 ? leaf * 1.25 : (l > 0.0 ? leaf * 0.85 : leaf * 0.58 + uShadow * 0.12);
        col = mix(col, uFogCol, smoothstep(uFogDist * 0.35, uFogDist, length(vW - uCam)) * 0.6);
        gl_FragColor = vec4(col, 1.0);
      }`,
  });
  const clumps = [[0, 12.5, 0, 5.2], [3.8, 11, 1.5, 3.8], [-3.6, 11.3, -1, 3.9], [1, 14.8, -1.8, 3.6], [-1.5, 10, 3, 3.3], [2.5, 13.5, -3, 3.1]];
  for (const [cx, cy, cz, r] of clumps) {
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(r, 4), leafMat); m.position.set(cx, cy, cz); group.add(m);
  }
  group.position.set(x, y0 - 0.5, z); group.scale.setScalar(scale);
  return group;
}

// Drifting particles: petals/seeds by day, fireflies/embers by night. Wrapped around the camera.
export function makeDrift(u, count, { size = 0.18, color = [1, 0.85, 0.9], glow = 0, box = 40 } = {}) {
  const g = new THREE.BufferGeometry();
  const p = new Float32Array(count * 3), s = new Float32Array(count);
  for (let i = 0; i < count; i++) { p.set([(Math.random() - 0.5) * box, Math.random() * box * 0.5, (Math.random() - 0.5) * box], i * 3); s[i] = Math.random(); }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aS', new THREE.BufferAttribute(s, 1));
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...u, uColor: { value: new THREE.Color(...color) }, uSize: { value: size }, uGlow: { value: glow }, uBox: { value: box }, uAmount: { value: 1 } },
    transparent: true, depthWrite: false, blending: glow > 0 ? THREE.AdditiveBlending : THREE.NormalBlending,
    vertexShader: `
      attribute float aS; uniform vec3 uCam; uniform float uTime, uWind, uGust, uSize, uBox, uAmount; varying float vA; varying float vS;
      void main(){
        vec3 q = position;
        q.x += uTime * (1.5 + 3.0 * uGust) * uWind * (0.6 + aS) + sin(uTime * 0.7 + aS * 30.0) * 1.5;
        q.y += sin(uTime * (0.5 + aS) + aS * 12.0) * 1.2 - uTime * 0.2 * (1.0 - uGust);
        q.z += cos(uTime * 0.4 + aS * 20.0) * 1.5;
        vec3 w = uCam + mod(q - uCam + uBox * 0.5, uBox) - uBox * 0.5;
        vec4 mv = viewMatrix * vec4(w, 1.0);
        vA = step(aS, uAmount) * smoothstep(uBox * 0.5, uBox * 0.3, length(w - uCam)); vS = aS;
        gl_PointSize = uSize * 600.0 / -mv.z;
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      uniform vec3 uColor; uniform float uGlow, uTime; varying float vA; varying float vS;
      void main(){
        vec2 c = gl_PointCoord - 0.5; float d = length(c);
        float a = uGlow > 0.0 ? smoothstep(0.5, 0.0, d) * (0.6 + 0.4 * sin(uTime * 3.0 + vS * 40.0)) : smoothstep(0.5, 0.35, length(c * vec2(1.0, 1.8)));
        gl_FragColor = vec4(uColor * (1.0 + uGlow * 2.0), a * vA);
      }`,
  });
  const pts = new THREE.Points(g, mat); pts.frustumCulled = false; return pts;
}

// Instanced tree clumps scattered over the land, wrapped around the camera so flyovers never run out.
export function makeForest(u, count, { area = 1600, avoid = [0, 40, 60] } = {}) {
  const geo = new THREE.IcosahedronGeometry(1, 2);
  const a = new Float32Array(count * 4); let i = 0;
  while (i < count) {
    const cx = (Math.random() - 0.5) * area, cz = (Math.random() - 0.5) * area;
    const n = 3 + Math.floor(Math.random() * 14);
    for (let k = 0; k < n && i < count; k++) {
      const x = cx + (Math.random() - 0.5) * 40, z = cz + (Math.random() - 0.5) * 40;
      if (Math.abs(x - avoid[0]) < avoid[1] && z > -avoid[2] - 120 && z < avoid[2]) continue;
      a.set([x, z, 2.2 + Math.random() * 3.5, Math.random()], i * 4); i++;
    }
  }
  geo.setAttribute('aT', new THREE.InstancedBufferAttribute(a, 4));
  const mesh = new THREE.InstancedMesh(geo, new THREE.ShaderMaterial({
    uniforms: { ...u, uArea: { value: area } },
    vertexShader: `
      attribute vec4 aT; uniform vec3 uCam; uniform float uArea, uTime, uWind; varying vec3 vN; varying vec3 vW; varying float vR;
      ${HEIGHT_GLSL}
      ${NOISE}
      void main(){
        vec2 o = aT.xy; vec2 w = o + uArea * floor((uCam.xz - o) / uArea + 0.5);
        float r = aT.z; float n = noise(position.xz * 2.0 + aT.w * 10.0);
        vec3 p = position * r * vec3(1.0, 1.25, 1.0) * (0.85 + 0.3 * n);
        p.x += sin(uTime * 1.2 + aT.w * 6.0) * 0.12 * uWind * max(0.0, position.y);
        vW = vec3(w.x, terrainH(w) + r * 0.9, w.y) + p;
        vN = normalize(normal + vec3(n - 0.5) * 0.5); vR = aT.w;
        gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0);
      }`,
    fragmentShader: `
      uniform vec3 uSunDir, uGrassA, uGrassB, uShadow, uFogCol, uCam; uniform float uFogDist; varying vec3 vN; varying vec3 vW; varying float vR;
      void main(){
        float l = dot(normalize(vN), uSunDir);
        vec3 leaf = mix(uGrassA * 1.6, uGrassB * vec3(0.6, 0.85, 0.6), 0.55 + 0.25 * vR);
        vec3 col = l > 0.4 ? leaf * 1.2 : (l > -0.05 ? leaf * 0.82 : leaf * 0.58 + uShadow * 0.12);
        col = mix(col, uFogCol, smoothstep(uFogDist * 0.35, uFogDist, length(vW - uCam)) * 0.6);
        gl_FragColor = vec4(col, 1.0);
      }`,
  }), count);
  mesh.frustumCulled = false; return mesh;
}

// Big toon cumulus built from clusters of spheres, floating at altitude and wrapped around the camera.
export function makeCumulus(u, clouds = 36, { area = 2200, alt = [70, 150] } = {}) {
  const per = 9, n = clouds * per, geo = new THREE.IcosahedronGeometry(1, 3);
  const a = new Float32Array(n * 4);
  for (let c = 0; c < clouds; c++) {
    const cx = (Math.random() - 0.5) * area, cz = (Math.random() - 0.5) * area, cy = alt[0] + Math.random() * (alt[1] - alt[0]), R = 14 + Math.random() * 22;
    for (let k = 0; k < per; k++) {
      const ang = Math.random() * 6.283, rr = Math.random() * R * 1.1;
      a.set([cx + Math.cos(ang) * rr, cy + Math.random() * R * 0.5 + (k === 0 ? R * 0.4 : 0), cz + Math.sin(ang) * rr * 0.6, R * (0.45 + Math.random() * 0.4) * (k === 0 ? 1.4 : 1)], (c * per + k) * 4);
    }
  }
  geo.setAttribute('aC', new THREE.InstancedBufferAttribute(a, 4));
  const mesh = new THREE.InstancedMesh(geo, new THREE.ShaderMaterial({
    uniforms: { ...u, uArea: { value: area } },
    vertexShader: `
      attribute vec4 aC; uniform vec3 uCam; uniform float uArea, uTime; varying vec3 vN; varying vec3 vW; varying float vY;
      void main(){
        vec2 o = aC.xz + vec2(uTime * 1.5, 0.0); vec2 w = o + uArea * floor((uCam.xz - o) / uArea + 0.5);
        vec3 p = position * aC.w * vec3(1.0, 0.8, 1.0);
        vW = vec3(w.x, aC.y, w.y) + p; vN = normal; vY = position.y;
        gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0);
      }`,
    fragmentShader: `
      uniform vec3 uSunDir, uCloudLit, uCloudShade, uFogCol, uCam, uHorizon; uniform float uFogDist; varying vec3 vN; varying vec3 vW; varying float vY;
      void main(){
        float l = dot(normalize(vN), uSunDir) * 0.5 + 0.5 + vY * 0.3;
        vec3 col = l > 0.62 ? uCloudLit : (l > 0.3 ? mix(uCloudShade, uCloudLit, 0.65) : mix(uCloudShade, uCloudLit, 0.3));
        float dist = length(vW - uCam);
        col = mix(col, uHorizon, smoothstep(600.0, 1400.0, dist) * 0.7);
        gl_FragColor = vec4(col, 1.0);
      }`,
  }), n);
  mesh.frustumCulled = false; return mesh;
}
