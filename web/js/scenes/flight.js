// STILL THINK ABOUT IT: a night flight. 150k-point city of lights below, billboard cloud deck,
// airplane-window framing in the verses, and a climb through the clouds into sunrise on the drop.
import * as THREE from 'three';

const damp = (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt));
const L = 4000;  // world wrap length along the flight path

function cloudTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  for (let i = 0; i < 26; i++) {
    const x = 128 + (Math.random() - 0.5) * 120, y = 128 + (Math.random() - 0.5) * 60, r = 30 + Math.random() * 60;
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    gr.addColorStop(0, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export default class Flight {
  constructor({ song, coarse }) {
    this.song = song;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 1, 6000);
    this.u = { uTime: { value: 0 }, uCamZ: { value: 0 }, uDawn: { value: 0 }, uKick: { value: 0 }, uChorus: { value: 0 },
               uDrop: { value: 0 }, uAlt: { value: 200 } };
    this.alt = 200; this.dawn = 0; this.win = 1;
    this.buildSky(); this.buildCity(coarse ? 70000 : 160000); this.buildClouds(coarse ? 260 : 520); this.buildWing();
  }

  buildSky() {
    const geo = new THREE.SphereGeometry(5000, 32, 16);
    this.sky = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: this.u, side: THREE.BackSide, depthWrite: false,
      vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform float uDawn, uTime; varying vec3 vD;
        float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898, 78.233, 45.164))) * 43758.5453); }
        void main(){
          float y = vD.y;
          vec3 night = mix(vec3(0.05, 0.03, 0.09), vec3(0.004, 0.006, 0.02), smoothstep(-0.05, 0.6, y));
          vec3 dawnC = mix(vec3(1.4, 0.55, 0.25), vec3(0.25, 0.2, 0.55), smoothstep(-0.02, 0.45, y));
          dawnC = mix(dawnC, vec3(0.05, 0.08, 0.25), smoothstep(0.35, 0.9, y));
          vec3 col = mix(night, dawnC, uDawn);
          vec3 sunDir = normalize(vec3(0.0, 0.03, -1.0));
          float s = max(dot(vD, sunDir), 0.0);
          col += uDawn * (vec3(1.6, 0.9, 0.45) * pow(s, 400.0) * 8.0 + vec3(1.0, 0.45, 0.2) * pow(s, 12.0) * 0.8);
          vec3 sp = floor(vD * 420.0);
          col += (1.0 - uDawn) * step(0.9975, h(sp)) * smoothstep(0.05, 0.3, y) * 0.9;
          gl_FragColor = vec4(col, 1.0);
        }`,
    }));
    this.scene.add(this.sky);
  }

  buildCity(n) {
    const pos = new Float32Array(n * 3), col = new Float32Array(n * 3), seed = new Float32Array(n);
    const palette = [[1, 0.58, 0.22], [1, 0.62, 0.28], [1, 0.9, 0.75], [0.7, 0.85, 1], [1, 0.3, 0.2]];
    let i = 0;
    const coast = (z) => 520 + 260 * Math.sin(z * 0.0017) + 90 * Math.sin(z * 0.006);
    while (i < n) {
      const r = Math.random(); let x, z;
      if (r < 0.45) { // streets: points along a jittered grid
        const alongX = Math.random() < 0.5, lane = Math.round((Math.random() - 0.5) * 60) * 38 + (Math.random() - 0.5) * 3;
        const t = (Math.random() - 0.5) * L; x = alongX ? t * 0.6 : lane; z = alongX ? lane * 1.1 : t;
      } else if (r < 0.85) { // districts: gaussian blobs
        const k = Math.floor(Math.random() * 40), cx = Math.sin(k * 12.9) * 900, cz = (k / 40 - 0.5) * L;
        const rad = 60 + 140 * Math.abs(Math.sin(k * 3.7));
        x = cx + (Math.random() + Math.random() + Math.random() - 1.5) * rad; z = cz + (Math.random() + Math.random() + Math.random() - 1.5) * rad;
      } else { x = (Math.random() - 0.5) * 2400; z = (Math.random() - 0.5) * L; }
      if (x > coast(z) || Math.abs(x) > 1400) continue;
      pos.set([x, 0, z], i * 3);
      const p = palette[Math.random() < 0.7 ? (Math.random() < 0.5 ? 0 : 1) : 2 + Math.floor(Math.random() * 3)];
      col.set(p, i * 3); seed[i] = Math.random(); i++;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
    this.city = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
      vertexShader: `
        attribute float aSeed; uniform float uTime, uCamZ, uKick, uChorus, uDawn; varying vec3 vC; varying float vA;
        void main(){
          vec3 p = position;
          p.z += ${L}.0 * ceil((uCamZ - ${L - 600}.0 - p.z) / ${L}.0);
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          float dist = -mv.z;
          float tw = 0.75 + 0.25 * sin(uTime * (1.0 + aSeed * 3.0) + aSeed * 40.0);
          float pulse = 1.0 + uChorus * 1.2 * uKick * step(0.6, aSeed);
          vA = tw * pulse * smoothstep(3200.0, 900.0, dist) * (1.0 - 0.75 * uDawn);
          vC = color;
          gl_PointSize = clamp(2600.0 / dist, 1.0, 6.0) * (0.7 + 0.6 * aSeed);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `varying vec3 vC; varying float vA;
        void main(){ float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vC * smoothstep(0.5, 0.05, d) * vA * 1.4, 1.0); }`,
    }));
    this.city.frustumCulled = false; this.scene.add(this.city);
    // faint ground glow under the districts
    const gg = new THREE.PlaneGeometry(3000, L); gg.rotateX(-Math.PI / 2);
    this.glow = new THREE.Mesh(gg, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `varying vec3 vW; uniform float uCamZ; void main(){ vec3 p = position; p.z += uCamZ - 1400.0; vW = p; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
      fragmentShader: `varying vec3 vW; uniform float uDawn;
        float n(vec2 p){ return sin(p.x * 0.004) * sin(p.y * 0.0033) * 0.5 + 0.5; }
        void main(){ float coast = 520.0 + 260.0 * sin(vW.z * 0.0017); float land = step(vW.x, coast);
          gl_FragColor = vec4(vec3(0.5, 0.22, 0.08) * n(vW.xz) * land * 0.08 * (1.0 - uDawn * 0.6), 1.0); }`,
    }));
    this.scene.add(this.glow);
  }

  buildClouds(n) {
    const base = new THREE.PlaneGeometry(1, 1);
    const g = new THREE.InstancedBufferGeometry(); g.index = base.index; g.attributes.position = base.attributes.position; g.attributes.uv = base.attributes.uv;
    const off = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) off.set([(Math.random() - 0.5) * 2600, 300 + Math.random() * 70, (Math.random() - 0.5) * L, 160 + Math.random() * 260], i * 4);
    g.setAttribute('aOff', new THREE.InstancedBufferAttribute(off, 4)); g.instanceCount = n;
    this.clouds = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: { ...this.u, uTex: { value: cloudTexture() } }, transparent: true, depthWrite: false,
      vertexShader: `
        attribute vec4 aOff; uniform float uCamZ; varying vec2 vUv; varying float vH; varying float vFade;
        void main(){
          vec3 c = aOff.xyz; c.z += ${L}.0 * ceil((uCamZ - ${L - 600}.0 - c.z) / ${L}.0);
          vec4 mv = viewMatrix * vec4(c, 1.0);
          mv.xy += position.xy * vec2(aOff.w, aOff.w * 0.45);
          vUv = uv; vH = (c.y - 300.0) / 70.0; vFade = smoothstep(3500.0, 1500.0, -mv.z) * smoothstep(20.0, 160.0, -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        uniform sampler2D uTex; uniform float uDawn, uKick, uChorus; varying vec2 vUv; varying float vH; varying float vFade;
        void main(){
          vec4 t = texture2D(uTex, vUv);
          vec3 night = mix(vec3(0.16, 0.09, 0.07), vec3(0.06, 0.07, 0.12), vUv.y);
          vec3 day = mix(vec3(0.9, 0.45, 0.4), vec3(1.5, 0.95, 0.65), vUv.y);
          vec3 c = mix(night, day, uDawn) * (1.0 + 0.3 * uKick * uDawn);
          gl_FragColor = vec4(c, t.a * vFade * (0.75 + 0.2 * vH));
        }`,
    }));
    this.clouds.frustumCulled = false; this.scene.add(this.clouds);
  }

  buildWing() {
    const s = new THREE.Shape(); s.moveTo(0, 0); s.lineTo(-900, -60); s.lineTo(-900, -95); s.lineTo(-120, -150); s.lineTo(0, -140);
    this.wing = new THREE.Mesh(new THREE.ShapeGeometry(s), new THREE.MeshBasicMaterial({ color: 0x07070b, side: THREE.DoubleSide, fog: false }));
    this.nav = new THREE.Mesh(new THREE.SphereGeometry(4, 8, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 0.2, 0.2) }));
    this.nav.position.set(-895, -78, 0);
    this.wingGroup = new THREE.Group(); this.wingGroup.add(this.wing, this.nav);
    this.camera.add(this.wingGroup); this.scene.add(this.camera);
    this.wingGroup.position.set(260, -40, -520); this.wingGroup.rotation.set(-0.35, 0.3, 0.12);
  }

  update(S) {
    const u = this.u, dt = S.still ? 1 : S.dt;
    u.uTime.value = S.t; u.uKick.value = S.kick; u.uChorus.value = S.chorus; u.uDrop.value = S.drop;
    const z = -S.travel * 70;
    u.uCamZ.value = z;
    // altitude: cruise at night, dip toward the city in choruses, punch through the clouds on the build, ride above at dawn
    let alt = 210;
    if (S.type === 'chorus') alt = 150;
    if (S.type === 'build') alt = 210 + 200 * S.secT * S.secT;
    if (S.type === 'drop' || (S.type === 'bridge' && this.dawn > 0.5)) alt = 470;
    if (S.type === 'outro') alt = 470 - 250 * S.secT;
    const pastFirstDrop = S.t >= this.song.sections.find((s) => s.type === 'drop').start;
    const dawnT = S.type === 'drop' ? 1 : (pastFirstDrop ? 0.55 : 0);
    this.alt = S.still ? alt : damp(this.alt, alt, 1.2, dt);
    this.dawn = S.still ? dawnT : damp(this.dawn, dawnT, 1.5, dt);
    u.uDawn.value = this.dawn;
    const bank = Math.sin(S.clock * 0.13) * 0.09 + (S.drop ? Math.sin(S.clock * 0.5) * 0.06 : 0);
    this.camera.position.set(Math.sin(S.clock * 0.05) * 120, this.alt, z);
    this.camera.lookAt(Math.sin(S.clock * 0.05 + 0.3) * 120, this.alt - (S.drop > 0.5 ? 60 : 150), z - 900);
    this.camera.rotateZ(bank);
    this.camera.fov = damp(this.camera.fov, 50 + 12 * S.drop - 8 * S.build, 2, dt); this.camera.updateProjectionMatrix();
    this.sky.position.copy(this.camera.position);
    const winT = ['intro', 'verse', 'build', 'outro'].includes(S.type) ? 1 : 0;
    this.win = S.still ? winT : damp(this.win, winT, 2.5, dt);
    this.wingGroup.visible = this.win > 0.3;
    this.nav.material.color.setRGB(Math.sin(S.clock * 6) > 0.7 ? 6 : 0.3, 0.2, 0.2);
  }

  fx(S) {
    return { bloom: 0.75 + 0.5 * S.drop + 0.3 * S.chorus * S.kick, bloomRadius: 0.8, threshold: 0.2, trail: 0.0,
      aberr: 0.0015 + 0.006 * S.kick * S.drop + 0.01 * S.hit, zoom: S.build * S.build * 1.1 + S.hit * 1.2,
      flash: Math.min(0.3, S.hit * 0.4), shake: 0.006 * S.hit, window: this.win, grain: 0.045 };
  }
  resize(w, h) { this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
  dispose() { this.scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); }); }
}
