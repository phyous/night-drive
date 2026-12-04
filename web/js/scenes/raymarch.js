// LIGHTS ON: a fully raymarched warehouse club. Signed-distance pillars, trusses and a bouncing crowd,
// neon tubes with volumetric glow, a glossy floor with a real reflection bounce, lasers through haze and
// kick strobes. On the hook the fluorescent house lights slam on and the crowd freezes: nobody moved.
import * as THREE from 'three';

const damp = (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt));

const FRAG = `
precision highp float;
uniform vec2 uRes; uniform vec3 uCamPos; uniform mat3 uCamRot; uniform float uFov;
uniform float uTime, uBeat, uKick, uDrop, uLights, uBuild, uBar, uBeatN, uFreeze;
uniform vec3 uNeonA, uNeonB;
varying vec2 vUv;

float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float sdBox(vec3 p, vec3 b){ vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float sdCap(vec3 p, float h, float r){ p.y -= clamp(p.y, 0.0, h); return length(p) - r; }

float gNeon;  // nearest neon distance along the march, for glow
vec2 map(vec3 p){
  float d = p.y; float m = 0.0;                                   // floor
  float room = min(9.0 - p.y, 12.0 - abs(p.x));                   // ceiling + walls
  if (room < d) { d = room; m = 1.0; }
  vec3 q = p; q.z = mod(q.z, 10.0) - 5.0;
  float pil = sdBox(vec3(abs(q.x) - 8.0, q.y - 4.5, q.z), vec3(0.45, 4.5, 0.45));
  float tr = sdBox(vec3(q.x, q.y - 8.3, mod(p.z, 5.0) - 2.5), vec3(12.0, 0.18, 0.18));
  float st = min(pil, tr);
  if (st < d) { d = st; m = 1.0; }
  // neon tubes on the pillar faces facing the room, and a strip along the trusses
  float neon = sdCap(vec3(abs(q.x) - 7.45, q.y - 0.8, q.z), 5.8, 0.07);
  neon = min(neon, length(vec2(q.y - 8.05, mod(p.z, 5.0) - 2.5)) - 0.05);
  gNeon = min(gNeon, neon);
  if (neon < d) { d = neon; m = 3.0; }
  // crowd: repeated people in a jittered grid across the floor
  if (abs(p.x) < 7.0 && p.y < 2.4) {
    vec2 cell = vec2(1.15, 1.25);
    vec2 id = floor(p.xz / cell);
    vec2 lp = mod(p.xz, cell) - cell * 0.5;
    float h = hash(id);
    lp += (vec2(h, fract(h * 7.3)) - 0.5) * 0.35;
    float bob = abs(sin((uBeat + h * 0.25) * 3.14159)) * (0.05 + 0.3 * uDrop) * (1.0 - uFreeze);
    float y = p.y - bob;
    float body = sdCap(vec3(lp.x, y - 0.15, lp.y), 1.15 + h * 0.25, 0.23);
    float head = length(vec3(lp.x, y - 1.62 - h * 0.25, lp.y)) - 0.15;
    float arms = 1e3;
    if (uDrop > 0.3 && h > 0.5) arms = sdCap(vec3(abs(lp.x) - 0.25, y - 1.3, lp.y), 0.8 * uDrop, 0.06);
    float person = max(min(min(body, head), arms), abs(p.x) - 6.5);
    if (person < d) { d = person; m = 2.0; }
  }
  return vec2(d, m);
}

vec3 normal(vec3 p){ vec2 e = vec2(0.002, -0.002);
  return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x); }

vec3 neonCol(vec3 p){ float k = floor(p.z / 10.0) + floor(uBeatN / 4.0) * uDrop; return mod(k, 2.0) < 1.0 ? uNeonA : uNeonB; }

vec3 shade(vec3 p, vec3 rd, float m){
  vec3 n = normal(p);
  if (m > 2.5) return neonCol(p) * (3.0 + 2.0 * uKick * uDrop);
  vec3 alb = m < 0.5 ? vec3(0.05) : (m < 1.5 ? vec3(0.09, 0.085, 0.1) : vec3(0.03, 0.025, 0.04));
  // club lighting: neon falloff from the nearest pillar line + a coloured wash, rim-lit crowd
  vec3 q = p; q.z = mod(q.z, 10.0) - 5.0;
  float dn = length(vec2(abs(q.x) - 7.45, q.z));
  vec3 club = neonCol(p) * (0.9 / (1.0 + dn * dn * 0.25)) * (0.6 + 0.8 * uKick * uDrop);
  club += mix(uNeonA, uNeonB, 0.5 + 0.5 * sin(p.z * 0.1 + uTime)) * 0.06 * (1.0 + uDrop);
  if (m > 1.5) club += neonCol(p) * pow(1.0 - abs(dot(n, -rd)), 3.0) * 0.8;
  // house lights: flat fluorescent top light, a bit of fake AO near the floor
  float ao = clamp(0.4 + p.y * 0.35, 0.0, 1.0);
  vec3 house = vec3(0.95, 0.97, 1.0) * (0.35 + 0.65 * max(n.y, 0.0) + 0.25 * max(-n.y, 0.0)) * ao;
  vec3 houseAlb = m < 0.5 ? vec3(0.32) : (m < 1.5 ? vec3(0.45, 0.44, 0.46) : vec3(0.18 + 0.2 * hash(floor(p.xz / vec2(1.15, 1.25)))));
  vec3 strobe = vec3(1.0) * step(0.75, uKick) * uDrop * 0.9;
  return mix(alb * club * 6.0 + alb * strobe * 4.0, houseAlb * house * 1.4, uLights);
}

vec3 march(vec3 ro, vec3 rd, int steps, out float t, out float m, out float glow){
  t = 0.0; m = -1.0; glow = 0.0; gNeon = 1e3;
  for (int i = 0; i < 110; i++) {
    if (i >= steps) break;
    vec3 p = ro + rd * t;
    gNeon = 1e3;
    vec2 h = map(p);
    glow += 0.012 / (0.02 + gNeon * gNeon);
    if (h.x < 0.002 * t + 0.001) { m = h.y; break; }
    t += h.x * 0.8;
    if (t > 90.0) break;
  }
  return ro + rd * t;
}

float laser(vec3 ro, vec3 rd, vec3 a, vec3 dir){
  vec3 w = cross(rd, dir); float wl = length(w);
  float d = abs(dot(a - ro, w)) / max(wl, 1e-4);
  return exp(-d * 60.0);
}

void main(){
  vec2 uv = (vUv * 2.0 - 1.0) * vec2(uRes.x / uRes.y, 1.0);
  vec3 rd = normalize(uCamRot * vec3(uv * tan(uFov * 0.5), -1.0));
  vec3 ro = uCamPos;
  float t, m, glow;
  vec3 p = march(ro, rd, 96, t, m, glow);
  vec3 col = m < 0.0 ? vec3(0.0) : shade(p, rd, m);
  // glossy floor: one reflection bounce
  if (m > -0.5 && m < 0.5) {
    vec3 n = vec3(0.0, 1.0, 0.0);
    vec3 r = reflect(rd, n);
    r.xz += (vec2(hash(p.xz * 40.0), hash(p.zx * 37.0)) - 0.5) * 0.03;
    float t2, m2, g2; vec3 p2 = march(p + n * 0.02, normalize(r), 48, t2, m2, g2);
    vec3 rc = m2 < 0.0 ? vec3(0.0) : shade(p2, r, m2);
    rc += neonCol(p2) * g2 * 0.02 * (1.0 - uLights);
    float fres = 0.25 + 0.6 * pow(1.0 - max(dot(-rd, n), 0.0), 4.0);
    col = mix(col, rc, fres * mix(0.8, 0.25, uLights));
  }
  vec3 fogC = mix(vec3(0.015, 0.01, 0.03), vec3(0.6, 0.62, 0.66), uLights);
  col = mix(col, fogC, 1.0 - exp(-t * mix(0.035, 0.012, uLights)));
  col += mix(uNeonA, uNeonB, 0.5) * glow * 0.01 * (1.0 - uLights) * (0.7 + 0.6 * uKick * uDrop);
  // lasers from the back wall sweeping over the crowd on the drop
  if (uDrop > 0.01) {
    float lz = 0.0;
    for (int k = 0; k < 6; k++) {
      float fk = float(k);
      float a = (fk - 2.5) * 0.18 + sin(uBar * 6.2831 + fk) * 0.25;
      vec3 org = vec3(0.0, 7.0, uCamPos.z - 60.0);
      vec3 dir = normalize(vec3(sin(a), -0.12 + 0.05 * sin(uTime + fk), 1.0));
      lz += laser(ro, rd, org, dir);
    }
    col += mix(uNeonB, vec3(0.2, 1.0, 0.4), 0.5) * lz * uDrop * (1.0 - uLights) * 1.5;
  }
  gl_FragColor = vec4(col, 1.0);
}`;

export default class Raymarch {
  constructor({ song }) {
    this.song = song;
    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.u = {
      uRes: { value: new THREE.Vector2(innerWidth, innerHeight) }, uCamPos: { value: new THREE.Vector3(0, 2.4, 0) },
      uCamRot: { value: new THREE.Matrix3() }, uFov: { value: 1.2 }, uTime: { value: 0 }, uBeat: { value: 0 }, uKick: { value: 0 },
      uDrop: { value: 0 }, uLights: { value: 0 }, uBuild: { value: 0 }, uBar: { value: 0 }, uBeatN: { value: 0 }, uFreeze: { value: 0 },
      uNeonA: { value: new THREE.Color(0.1, 1.0, 0.6) }, uNeonB: { value: new THREE.Color(1.0, 0.05, 0.5) },
    };
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: this.u, vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`, fragmentShader: FRAG, depthTest: false,
    }));
    quad.frustumCulled = false; this.scene.add(quad);
    this.lights = 0; this.freeze = 0; this.yaw = 0;
    // hooks: "They turned the lights on" → flip the house lights exactly on the word "lights"
    this.lightCues = song.lines.flatMap((L) => L.words.filter((w) => /^lights/i.test(w.w)).map((w) => w.s));
    this.hookSecs = song.sections.filter((s) => s.type === 'chorus');
  }

  update(S) {
    const u = this.u, dt = S.still ? 1 : S.dt;
    u.uTime.value = S.t; u.uBeat.value = S.beat; u.uKick.value = S.kick; u.uDrop.value = S.drop; u.uBuild.value = S.build;
    u.uBar.value = S.bar; u.uBeatN.value = S.beatN;
    const palette = [[0.1, 1.0, 0.6, 1.0, 0.05, 0.5], [0.2, 0.5, 1.0, 1.0, 0.4, 0.05], [0.8, 0.1, 1.0, 0.1, 1.0, 0.9]];
    const pal = palette[(S.type === 'drop' ? Math.floor(S.beatN / 16) : S.secIndex) % palette.length];
    u.uNeonA.value.setRGB(pal[0], pal[1], pal[2]); u.uNeonB.value.setRGB(pal[3], pal[4], pal[5]);
    // house lights: on from the first "lights" cue in a hook until the hook ends
    const target = this.lightCues.some((c) => S.t >= c - 0.05 && S.t < c + 3.4) ? 1 : 0;
    this.lights = S.still ? target : (target ? Math.min(1, this.lights + dt * 12) : damp(this.lights, 0, 6, dt));
    this.freeze = S.still ? target : damp(this.freeze, target, 8, dt);
    u.uLights.value = this.lights; u.uFreeze.value = this.freeze;
    // camera: drift forward through the crowd; hold still and pan when the lights are on
    const speed = 1.2 + 4.5 * S.drop + 2.0 * S.build;
    this.z = S.still ? -S.t * 2.2 : (this.z ?? 0) - dt * speed * (1 - 0.9 * this.freeze);
    const height = 2.35 + Math.abs(Math.sin(S.beat * Math.PI)) * 0.08 * (1 - this.freeze) + (S.type === 'build' ? S.secT * 3.5 : 0) + (S.type === 'intro' ? 3.5 * (1 - S.secT) : 0);
    u.uCamPos.value.set(Math.sin(S.clock * 0.13) * 2.5, height, this.z);
    const yawT = this.freeze > 0.5 ? Math.sin(S.clock * 0.35) * 0.7 : Math.sin(S.clock * 0.2) * 0.18;
    this.yaw = S.still ? yawT : damp(this.yaw, yawT, 2, dt);
    const pitch = -0.08 + (S.type === 'build' ? -0.15 * S.secT : 0);
    const roll = S.drop * Math.sin(S.clock * 0.9) * 0.06;
    const e = new THREE.Euler(pitch, this.yaw, roll, 'YXZ');
    u.uCamRot.value.setFromMatrix4(new THREE.Matrix4().makeRotationFromEuler(e));
    u.uFov.value = 1.25 + 0.2 * S.drop - 0.15 * S.build;
  }

  fx(S) {
    return { bloom: 0.8 + 0.5 * S.drop - 0.5 * this.lights, bloomRadius: 0.5, threshold: 0.25, trail: S.drop * 0.35 * (1 - this.lights),
      aberr: 0.002 + 0.012 * S.kick * S.drop + 0.015 * S.hit, zoom: S.build * S.build * 1.2 + S.hit * 1.2,
      flash: Math.min(0.35, S.hit * 0.45), shake: 0.006 * S.hit + 0.003 * S.kick * S.drop, letterbox: 0, grain: 0.06 };
  }
  resize(w, h) { this.u.uRes.value.set(w, h); }
  dispose() { this.scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); }); }
}
