// LAST TIME: Ghibli-style dusk → night. A small house on a hill with the porch light burning, a big tree
// shedding petals, fireflies, headlights sweeping past on the road below (verse 2), and on each drop
// hundreds of paper lanterns lifting off the hill into the stars. In the outro the door opens.
import * as THREE from 'three';
import { makeUniforms, setPalette, makeSky, makeTerrain, makeGrass, makeTree, makeDrift, makeForest, makeCumulus, terrainH } from './ghibli.js';

const damp = (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt));
const HILL = [0, -60, 9];
const HOUSE = [-6, -58];
const TOD = [2.0, 2.2, 2.45, 2.6, 2.85, 3.0, 3.0, 2.95, 2.9, 2.75, 2.5];
const NAMES = ['noon', 'golden', 'dusk', 'night'];

function toon(color, u, { emissive = 0 } = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { ...u, uBase: { value: new THREE.Color(color) }, uEm: { value: emissive } },
    vertexShader: `varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform vec3 uBase, uSunDir, uShadow, uSunCol, uFogCol, uCam; uniform float uEm, uNight, uFogDist; varying vec3 vN; varying vec3 vW;
      void main(){ float l = dot(normalize(vN), uSunDir);
        vec3 lit = uBase * mix(vec3(1.0), uSunCol, 0.35) * (1.0 - 0.72 * uNight);
        vec3 col = l > 0.2 ? lit : lit * 0.55 + uShadow * 0.15;
        col = mix(col, uFogCol, smoothstep(uFogDist * 0.35, uFogDist, length(vW - uCam)) * 0.6);
        gl_FragColor = vec4(col + uBase * uEm, 1.0); }`,
  });
}

export default class Dusk {
  constructor({ song, coarse }) {
    this.song = song; this.coarse = coarse;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 2000);
    const u = (this.u = makeUniforms()); u.uHill.value.set(HILL[0], HILL[1], HILL[2]); u.uFogDist.value = 700;
    this.sky = makeSky(u); this.scene.add(this.sky);
    this.scene.add(makeTerrain(u));
    this.scene.add(makeGrass(u, coarse ? 30000 : 80000, coarse ? 50 : 70));
    this.scene.add(makeForest(u, coarse ? 700 : 1600, { avoid: [0, 60, 30] }));
    this.scene.add(makeCumulus(u, coarse ? 14 : 24, { alt: [110, 190] }));
    this.scene.add(makeTree(u, { x: 9, z: -66, scale: 1.25, hill: HILL }));
    this.petals = makeDrift(u, coarse ? 220 : 500, { size: 0.11, color: [1, 0.72, 0.82], box: 46 }); this.scene.add(this.petals);
    this.flies = makeDrift(u, coarse ? 120 : 260, { size: 0.09, color: [0.85, 1, 0.45], glow: 1, box: 40 }); this.scene.add(this.flies);
    this.buildHouse(); this.buildLanterns(coarse ? 220 : 480); this.buildCar();
    const drops = song.sections.filter((s) => s.type === 'drop');
    this.dropStarts = drops.map((d) => d.start);
    this.camPos = new THREE.Vector3(0, 4, 40); this.camLook = new THREE.Vector3(HOUSE[0], 12, HOUSE[1]);
    this.letterbox = 0; this.door = 0;
  }

  buildHouse() {
    const g = new THREE.Group(), u = this.u;
    const y0 = terrainH(HOUSE[0], HOUSE[1], HILL);
    const walls = new THREE.Mesh(new THREE.BoxGeometry(7, 4.2, 5.5), toon(0xf1e3c8, u)); walls.position.y = 2.1;
    const tri = new THREE.Shape(); tri.moveTo(-4.1, 0); tri.lineTo(4.1, 0); tri.lineTo(0, 2.8); tri.lineTo(-4.1, 0);
    const roofGeo = new THREE.ExtrudeGeometry(tri, { depth: 6.3, bevelEnabled: false }); roofGeo.translate(0, 0, -3.15);
    const roof = new THREE.Mesh(roofGeo, toon(0x9b3b2e, u)); roof.position.y = 4.2;
    const chim = new THREE.Mesh(new THREE.BoxGeometry(0.8, 2.4, 0.8), toon(0x6d4c41, u)); chim.position.set(2, 6.6, -0.8);
    g.add(walls, roof, chim);
    const warm = new THREE.Color(1.0, 0.72, 0.35);
    this.windowMat = new THREE.MeshBasicMaterial({ color: warm.clone().multiplyScalar(3) });
    for (const [x, y] of [[-2.2, 2.5], [2.2, 2.5]]) { const w = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 1.1), this.windowMat); w.position.set(x, y, 2.76); g.add(w); }
    this.doorLight = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 2.3), new THREE.MeshBasicMaterial({ color: warm.clone().multiplyScalar(5) }));
    this.doorLight.position.set(0, 1.15, 2.77); g.add(this.doorLight);
    this.doorPanel = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 2.3), toon(0x5d4037, u)); this.doorPanel.geometry.translate(0.6, 0, 0);
    this.doorPanel.position.set(-0.6, 1.15, 2.78); g.add(this.doorPanel);
    // porch lamp + glow + pool of light on the grass
    this.lamp = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(8, 5, 2.2) }));
    this.lamp.position.set(1.3, 2.9, 3.0); g.add(this.lamp);
    const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
      const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,200,120,1)'); gr.addColorStop(0.25, 'rgba(255,170,80,0.35)'); gr.addColorStop(1, 'rgba(255,150,60,0)');
      x.fillStyle = gr; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
    this.glowTex = glowTex;
    this.halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    this.halo.scale.set(7, 7, 1); this.halo.position.copy(this.lamp.position); g.add(this.halo);
    const pool = new THREE.Mesh(new THREE.CircleGeometry(7, 32), new THREE.MeshBasicMaterial({ map: glowTex, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: 0.6 }));
    pool.rotation.x = -Math.PI / 2; pool.position.set(1, 0.15, 5.5); g.add(pool); this.pool = pool;
    g.position.set(HOUSE[0], y0 - 0.2, HOUSE[1]); g.rotation.y = 0.35;
    this.house = g; this.scene.add(g);
  }

  buildLanterns(n) {
    const geo = new THREE.CylinderGeometry(0.32, 0.26, 0.62, 8);
    const a = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) {
      const ang = Math.random() * 6.283, r = 6 + Math.pow(Math.random(), 0.7) * 70;
      a.set([HILL[0] + Math.cos(ang) * r, HILL[1] + Math.sin(ang) * r, Math.random(), Math.random()], i * 4);
    }
    geo.setAttribute('aL', new THREE.InstancedBufferAttribute(a, 4));
    this.lanternU = { ...this.u, uStart: { value: new THREE.Vector2(1e9, 1e9) } };
    const vert = `
      attribute vec4 aL; uniform float uTime; uniform vec2 uStart; varying float vA; varying float vFlick;
      ${terrainGLSL()}
      vec3 lanternPos(out float alive){
        float best = -1.0;
        for (int k = 0; k < 2; k++) { float s = k == 0 ? uStart.x : uStart.y; float age = uTime - (s + aL.z * 16.0); if (age > 0.0) best = age; }
        alive = step(0.0, best);
        float age = max(best, 0.0);
        vec3 base = vec3(aL.x, terrainH(aL.xy) + 0.5, aL.y);
        return base + vec3(sin(age * 0.5 + aL.w * 20.0) * 2.0 + age * 0.6, age * (2.2 + aL.w * 1.6), cos(age * 0.4 + aL.w * 13.0) * 2.0);
      }`;
    this.lanterns = new THREE.InstancedMesh(geo, new THREE.ShaderMaterial({
      uniforms: this.lanternU,
      vertexShader: `${vert}
        void main(){ float alive; vec3 c = lanternPos(alive); vFlick = 0.85 + 0.15 * sin(uTime * 9.0 + aL.w * 50.0); vA = alive;
          vec3 w = c + position * alive; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0); }`,
      fragmentShader: `varying float vA; varying float vFlick; void main(){ if (vA < 0.5) discard; gl_FragColor = vec4(vec3(3.2, 1.5, 0.55) * vFlick, 1.0); }`,
    }), n);
    this.lanterns.frustumCulled = false; this.scene.add(this.lanterns);
    // soft halo per lantern
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); pg.setAttribute('aL', new THREE.BufferAttribute(a, 4));
    this.lanternGlow = new THREE.Points(pg, new THREE.ShaderMaterial({
      uniforms: this.lanternU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `${vert}
        void main(){ float alive; vec3 c = lanternPos(alive); vA = alive; vFlick = 0.8 + 0.2 * sin(uTime * 7.0 + aL.w * 40.0);
          vec4 mv = viewMatrix * vec4(c, 1.0); gl_PointSize = alive * min(90.0, 900.0 / -mv.z); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `varying float vA; varying float vFlick; void main(){ float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vec3(1.0, 0.55, 0.2) * pow(max(0.0, 1.0 - d * 2.0), 2.5) * 0.9 * vFlick, 1.0); }`,
    }));
    this.lanternGlow.frustumCulled = false; this.scene.add(this.lanternGlow);
  }

  buildCar() {
    // headlight pair sweeping along the road below the hill, with a long additive beam
    this.car = new THREE.Group();
    const hl = new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 8, 6) });
    for (const x of [-0.8, 0.8]) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.18, 8, 8), hl); m.position.set(x, 0.7, 0); this.car.add(m); }
    const beamGeo = new THREE.ConeGeometry(9, 45, 24, 1, true); beamGeo.translate(0, -22.5, 0); beamGeo.rotateX(-Math.PI / 2);
    this.beam = new THREE.Mesh(beamGeo, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uA: { value: 0 } },
      vertexShader: `varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uA; varying float vY; void main(){ gl_FragColor = vec4(vec3(1.0, 0.92, 0.75) * pow(vY, 3.0) * uA, 1.0); }`,
    }));
    this.beam.position.y = 0.7; this.car.add(this.beam);
    this.scene.add(this.car);
  }

  update(S) {
    const u = this.u, dt = S.still ? 1 : S.dt, T = S.clock, st = S.secT;
    u.uTime.value = S.t; u.uKick.value = S.kick;
    const i = Math.min(S.secIndex, TOD.length - 2), tod = TOD[i] + (TOD[i + 1] - TOD[i]) * st;
    const lo = Math.min(2, Math.floor(tod)); setPalette(u, NAMES[lo], NAMES[lo + 1], tod - lo);
    u.uWind.value = 0.6 + 0.9 * S.chorus + 1.2 * S.drop + 0.6 * S.build;
    u.uGust.value = S.kick * (0.2 + S.chorus + S.drop);
    this.petals.material.uniforms.uAmount.value = 0.1 + 0.6 * S.chorus + 0.5 * S.drop;
    this.flies.material.uniforms.uAmount.value = 0.4 + 0.6 * u.uNight.value;
    this.lanternU.uStart.value.set(this.dropStarts[0] ?? 1e9, this.dropStarts[1] ?? 1e9);
    const night = u.uNight.value;
    this.windowMat.color.setRGB(1, 0.72, 0.35).multiplyScalar(0.6 + 2.6 * night);
    this.pool.material.opacity = 0.25 + 0.6 * night;
    // the door swings open in the outro
    const doorT = S.type === 'outro' ? Math.min(1, st * 1.6) : 0;
    this.door = S.still ? doorT : damp(this.door, doorT, 2, dt);
    this.doorPanel.rotation.y = -this.door * 1.7; this.doorLight.visible = this.door > 0.02;

    // headlights: a car every ~7s along the road during verse 2 and the bridge
    const carOn = (S.type === 'verse' && S.secIndex > 3) || S.type === 'bridge';
    const ph = ((S.t % 7) / 7), rz = 40;
    this.car.position.set(-160 + 320 * ph, terrainH(-160 + 320 * ph, rz, HILL) + 0.1, rz);
    this.car.rotation.y = -Math.PI / 2 + 0.05;
    this.car.visible = carOn; this.beam.material.uniforms.uA.value = 0.5;

    const pos = new THREE.Vector3(), look = new THREE.Vector3(HOUSE[0], 0, HOUSE[1]);
    const ground = (x, z, h) => terrainH(x, z, HILL) + h;
    const hy = ground(HOUSE[0], HOUSE[1], 3);
    switch (S.type) {
      case 'intro': { const z = 60 - 25 * st; pos.set(10, ground(10, z, 1.4), z); look.set(HOUSE[0], hy + 1, HOUSE[1]); break; }
      case 'verse': if (S.secIndex > 3) { pos.set(24, ground(24, 34, 0.8), 34); look.set(HOUSE[0], hy + 3, HOUSE[1]); }
        else { const x = 12 + Math.sin(T * 0.08) * 3; pos.set(x, ground(x, -24, 1.6), -24 + 4 * st); look.set(HOUSE[0], hy, HOUSE[1]); } break;
      case 'build': pos.set(6 - 4 * st, ground(6, -36, 1.6), -36 - 6 * st); look.set(HOUSE[0], hy + 0.5, HOUSE[1]); break;
      case 'chorus': { const a = 0.8 + T * 0.12, r = 22; const x = HOUSE[0] + Math.sin(a) * r, z = HOUSE[1] + Math.cos(a) * r;
        pos.set(x, ground(x, z, 3.5), z); look.set(HOUSE[0], hy + 1, HOUSE[1]); break; }
      case 'drop': { const a = 1.1 + T * 0.05, r = 55 + 10 * st; const x = HOUSE[0] + Math.sin(a) * r, z = HOUSE[1] + Math.cos(a) * r;
        pos.set(x, ground(x, z, 6 + 26 * st), z); look.set(HOUSE[0], hy + 14 + 30 * st, HOUSE[1]); break; }
      case 'bridge': pos.set(HOUSE[0] + 9, hy + 1, HOUSE[1] + 12); look.set(HOUSE[0], hy - 0.5, HOUSE[1]); break;
      default: { const z = HOUSE[1] + 14 + 30 * st; pos.set(HOUSE[0] + 4, ground(HOUSE[0] + 4, z, 1.8 + 6 * st), z); look.set(HOUSE[0], hy, HOUSE[1]); }
    }
    const k = S.still ? 1 : 1 - Math.exp(-1.4 * S.dt);
    this.camPos.lerp(pos, k); this.camLook.lerp(look, k);
    this.camera.position.copy(this.camPos); this.camera.lookAt(this.camLook);
    this.camera.fov = damp(this.camera.fov, 50 + 8 * S.drop - 6 * S.build, 2, dt); this.camera.updateProjectionMatrix();
    u.uCam.value.copy(this.camera.position); this.sky.position.copy(this.camera.position);
    this.letterbox = damp(this.letterbox, S.type === 'drop' || S.type === 'chorus' ? 0 : 1, 2, dt);
  }

  fx(S) {
    return { bloom: 0.55 + 0.35 * S.drop + 0.2 * S.kick * S.drop, bloomRadius: 0.85, threshold: 0.85, trail: 0, tone: 'neutral',
      paint: this.coarse ? 2 : 3, aberr: 0.001 + 0.004 * S.hit, zoom: S.build * S.build * 0.5 + S.hit * 0.6,
      flash: Math.min(0.2, S.hit * 0.3), shake: 0.002 * S.hit, letterbox: this.letterbox, grain: 0.04 };
  }
  resize(w, h) { this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
  dispose() { this.scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); }); this.glowTex.dispose(); }
}

function terrainGLSL() {
  return `float terrainH(vec2 p){
    float h = 5.5 * sin(p.x * 0.021) * cos(p.y * 0.016) + 2.6 * sin(p.x * 0.052 + 1.3) * sin(p.y * 0.043) + 1.1 * sin(p.y * 0.11 + p.x * 0.07);
    vec2 d = p - vec2(${HILL[0].toFixed(1)}, ${HILL[1].toFixed(1)}); h += ${HILL[2].toFixed(1)} * exp(-dot(d, d) / 900.0); return h; }`;
}
