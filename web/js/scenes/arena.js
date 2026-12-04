// LOUDER THAN THE MUSIC: festival arena. Instanced crowd, LED wall, laser fans, spot cones,
// GPU pyro bursts, and confetti in the final drop. Everything is a function of song time (seek-safe).
import * as THREE from 'three';

const damp = (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt));
const hsl = (h, s, l) => new THREE.Color().setHSL(((h % 1) + 1) % 1, s, l);

export default class Arena {
  constructor({ renderer, song, coarse }) {
    this.song = song;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x030106);
    this.scene.fog = new THREE.FogExp2(0x0a0312, 0.0105);
    this.camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 800);
    this.camPos = new THREE.Vector3(0, 18, 70); this.camLook = new THREE.Vector3(0, 8, -60);
    this.u = { uTime: { value: 0 }, uBeat: { value: 0 }, uDrop: { value: 0 }, uChorus: { value: 0 }, uKick: { value: 0 },
               uCol: { value: new THREE.Color(0xff2a8a) }, uCol2: { value: new THREE.Color(0x5a2bff) } };
    this.buildFloor(); this.buildCrowd(coarse ? 3500 : 9000); this.buildStage(); this.buildLasers(); this.buildSpots();
    this.buildPyro(coarse ? 1600 : 3200); this.buildConfetti(coarse ? 900 : 2200);
    this.letterbox = 0;
    const drops = song.sections.filter((s) => s.type === 'drop');
    this.finalDrop = drops[drops.length - 1];
    this.events = this.pyroEvents(song, drops);
  }

  buildFloor() {
    const g = new THREE.PlaneGeometry(600, 600); g.rotateX(-Math.PI / 2);
    this.scene.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x040208 })));
  }

  buildCrowd(n) {
    const geo = new THREE.CapsuleGeometry(0.26, 0.9, 3, 8);
    const phase = new Float32Array(n);
    const mat = new THREE.ShaderMaterial({
      uniforms: this.u,
      vertexShader: `
        attribute float aPhase; uniform float uBeat, uDrop, uChorus; varying float vLit; varying float vZ;
        void main(){
          vec4 wp = modelMatrix * instanceMatrix * vec4(position, 1.0);
          wp.y += abs(sin((uBeat + aPhase * 0.22) * 3.14159)) * (0.06 + 0.42 * uDrop + 0.18 * uChorus);
          vec3 n = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal);
          vLit = max(0.0, -n.z) * 0.8 + max(0.0, n.y) * 0.35; vZ = wp.z;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 uCol; uniform float uKick, uDrop; varying float vLit; varying float vZ;
        void main(){
          float near = smoothstep(30.0, -55.0, vZ);
          gl_FragColor = vec4(uCol * vLit * near * (0.18 + 0.9 * uKick * uDrop) + vec3(0.004), 1.0);
        }`,
    });
    const mesh = new THREE.InstancedMesh(geo, mat, n);
    const m = new THREE.Matrix4(), bands = new Float32Array(n * 3), bphase = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = (Math.random() - 0.5) * 100, z = -52 + Math.random() * 90 * Math.pow(Math.random(), 0.6);
      const s = 0.85 + Math.random() * 0.3;
      m.makeScale(s, s, s).setPosition(x, 0.7 * s, z);
      mesh.setMatrixAt(i, m); phase[i] = Math.random();
      bands.set([x + (Math.random() - 0.5) * 0.6, 1.6 * s + Math.random() * 0.8, z], i * 3); bphase[i] = phase[i];
    }
    geo.setAttribute('aPhase', new THREE.InstancedBufferAttribute(phase, 1));
    this.scene.add(mesh);
    // wristbands / phone lights: a wave that ripples out from the stage on the drop
    const pg = new THREE.BufferGeometry();
    pg.setAttribute('position', new THREE.BufferAttribute(bands, 3));
    pg.setAttribute('aPhase', new THREE.BufferAttribute(bphase, 1));
    this.bands = new THREE.Points(pg, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `
        attribute float aPhase; uniform float uTime, uBeat, uDrop, uChorus; varying float vA; varying float vH;
        void main(){
          vec3 p = position; p.y += abs(sin((uBeat + aPhase * 0.22) * 3.14159)) * (0.06 + 0.42 * uDrop + 0.18 * uChorus) + uDrop * 0.6;
          float dist = length(p.xz - vec2(0.0, -60.0));
          float wave = pow(0.5 + 0.5 * sin(dist * 0.22 - uTime * 7.0), 6.0);
          float twinkle = step(0.93, fract(aPhase * 91.0 + floor(uTime * 2.0) * 0.37));
          vA = mix(twinkle * 0.5, 0.12 + wave * 0.9, max(uDrop, uChorus * 0.7));
          vH = fract(aPhase * 0.2 + dist * 0.004 + uTime * 0.05 * uDrop);
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          gl_PointSize = min(9.0, (1.4 + 1.2 * uDrop) * 90.0 / -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        varying float vA; varying float vH; uniform vec3 uCol, uCol2;
        void main(){ float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d);
          gl_FragColor = vec4(mix(uCol, uCol2, vH) * a * vA * 1.2, 1.0); }`,
    }));
    this.scene.add(this.bands);
  }

  buildStage() {
    const dark = new THREE.MeshBasicMaterial({ color: 0x07050b });
    const deck = new THREE.Mesh(new THREE.BoxGeometry(84, 3.2, 16), dark); deck.position.set(0, 1.6, -64); this.scene.add(deck);
    this.edge = new THREE.Mesh(new THREE.BoxGeometry(84, 0.18, 0.2), new THREE.MeshBasicMaterial({ color: 0xffffff }));
    this.edge.position.set(0, 3.25, -56); this.scene.add(this.edge);
    for (const x of [-44, 44]) { const t = new THREE.Mesh(new THREE.BoxGeometry(2.2, 40, 2.2), dark); t.position.set(x, 20, -64); this.scene.add(t); }
    const truss = new THREE.Mesh(new THREE.BoxGeometry(92, 1.6, 1.6), dark); truss.position.set(0, 39, -60); this.scene.add(truss);
    // LED wall with the hook word
    this.txt = document.createElement('canvas'); this.txt.width = 1024; this.txt.height = 384;
    this.txtTex = new THREE.CanvasTexture(this.txt);
    const draw = () => { const c = this.txt.getContext('2d'); c.clearRect(0, 0, 1024, 384); c.fillStyle = '#fff';
      c.font = '400 300px Anton, Impact, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(this.song.chop, 512, 200);
      this.txtTex.needsUpdate = true; };
    draw(); document.fonts?.load('400 300px Anton').then(draw);
    this.led = new THREE.Mesh(new THREE.PlaneGeometry(80, 30), new THREE.ShaderMaterial({
      uniforms: { ...this.u, uTxt: { value: this.txtTex }, uBar: { value: 0 }, uBuild: { value: 0 } },
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform sampler2D uTxt; uniform float uTime, uBeat, uKick, uDrop, uChorus, uBar, uBuild; uniform vec3 uCol, uCol2; varying vec2 vUv;
        void main(){
          vec2 uv = vUv; vec2 px = fract(uv * vec2(160.0, 60.0)); float grid = smoothstep(0.5, 0.35, length(px - 0.5));
          vec2 c = (uv - 0.5) * vec2(2.67, 1.0);
          float rings = 0.5 + 0.5 * sin(length(c) * 18.0 - uTime * 6.0);
          float bars = step(fract(uv.x * 12.0 + floor(uTime * 2.0) * 0.5), 0.5);
          float sweep = smoothstep(0.08, 0.0, abs(fract(uv.x - uTime * 0.25) - 0.5) - 0.1);
          float txt = texture2D(uTxt, uv).r;
          float calm = 0.35 * (0.5 + 0.5 * sin(uv.x * 6.0 + uTime)) * (0.4 + uChorus);
          float pat = mix(calm + uBuild * rings * 0.8, mix(rings, bars, step(0.5, uBar)) * 0.55 + sweep * 0.5, uDrop);
          float word = txt * (0.25 + uChorus * 0.6 + uDrop * (0.6 + 1.2 * pow(1.0 - uBeat, 3.0)));
          vec3 col = mix(uCol, uCol2, uv.y + 0.3 * sin(uTime)) * pat + vec3(1.0) * word;
          col *= grid * (0.6 + 0.8 * uKick * (0.3 + uDrop));
          gl_FragColor = vec4(col * 0.9, 1.0);
        }`,
    }));
    this.led.position.set(0, 19, -63.5); this.scene.add(this.led);
  }

  buildLasers() {
    const geo = new THREE.CylinderGeometry(0.05, 0.05, 1, 6, 1, true); geo.translate(0, 0.5, 0);
    this.lasers = [];
    for (let i = 0; i < 22; i++) {
      const mat = new THREE.ShaderMaterial({
        uniforms: { uColor: { value: new THREE.Color() }, uA: { value: 0 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: `varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: `uniform vec3 uColor; uniform float uA; varying float vY; void main(){ gl_FragColor = vec4(uColor * uA * pow(1.0 - vY, 1.3) * 1.5, 1.0); }`,
      });
      const m = new THREE.Mesh(geo, mat);
      const top = i >= 12;
      m.userData = { top, k: top ? i - 12 : i, n: top ? 10 : 12 };
      m.position.set(top ? (i - 12 - 4.5) * 9 : (i - 5.5) * 7, top ? 38.5 : 3.4, top ? -60 : -56.5);
      m.frustumCulled = false;
      this.scene.add(m); this.lasers.push(m);
    }
  }

  buildSpots() {
    const geo = new THREE.ConeGeometry(7, 42, 32, 1, true); geo.translate(0, -21, 0);
    this.spots = [];
    for (let i = 0; i < 8; i++) {
      const mat = new THREE.ShaderMaterial({
        uniforms: { uColor: { value: new THREE.Color() }, uA: { value: 0 } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
        vertexShader: `varying float vY; varying vec3 vN; varying vec3 vV; void main(){ vY = uv.y; vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
        fragmentShader: `uniform vec3 uColor; uniform float uA; varying float vY; varying vec3 vN; varying vec3 vV;
          void main(){ float edge = 1.0 - abs(dot(vN, vV)); gl_FragColor = vec4(uColor * uA * pow(vY, 2.2) * (0.25 + edge * 0.6), 1.0); }`,
      });
      const m = new THREE.Mesh(geo, mat); m.position.set((i - 3.5) * 11, 38, -58); m.frustumCulled = false;
      this.scene.add(m); this.spots.push(m);
    }
  }

  pyroEvents(song, drops) {
    const ev = [], bar = 240 / song.bpm, xs = [-36, -24, -12, 12, 24, 36];
    for (const d of drops) {
      xs.forEach((x, j) => ev.push({ t: d.start + j * 0.02, x }));
      for (let t = d.start + bar, k = 0; t < d.end - 0.5; t += bar, k++) {
        ev.push({ t, x: xs[(k * 2) % 6] }); ev.push({ t, x: xs[(k * 2 + 3) % 6] });
      }
    }
    return ev.sort((a, b) => a.t - b.t);
  }

  buildPyro(n) {
    const SLOTS = 8;
    const seed = new Float32Array(n * 3), slot = new Float32Array(n);
    for (let i = 0; i < n; i++) { seed.set([Math.random(), Math.random(), Math.random()], i * 3); slot[i] = i % SLOTS; }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 3));
    g.setAttribute('aSlot', new THREE.BufferAttribute(slot, 1));
    this.pyroU = { uTime: this.u.uTime, uBT: { value: new Array(SLOTS).fill(-99) }, uBX: { value: new Array(SLOTS).fill(0) } };
    this.pyro = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: this.pyroU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `
        attribute vec3 aSeed; attribute float aSlot; uniform float uTime; uniform float uBT[8]; uniform float uBX[8]; varying float vLife; varying float vHot;
        void main(){
          int s = int(aSlot); float bt = 0.0, bx = 0.0;
          for (int i = 0; i < 8; i++) if (i == s) { bt = uBT[i]; bx = uBX[i]; }
          float age = uTime - bt; vLife = 1.0 - age / 2.2;
          float a = aSeed.x * 6.2831, spread = 0.12 + 0.28 * aSeed.y;
          vec3 v = vec3(cos(a) * spread, 1.0, sin(a) * spread) * (18.0 + 14.0 * aSeed.z);
          vec3 p = vec3(bx, 3.4, -56.0) + v * age + vec3(0.0, -14.0, 0.0) * age * age;
          vHot = aSeed.z;
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          gl_PointSize = (age < 0.0 || age > 2.2) ? 0.0 : min(14.0, (1.5 + 3.0 * vLife) * 90.0 / -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `varying float vLife; varying float vHot;
        void main(){ float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d) * clamp(vLife, 0.0, 1.0);
          vec3 c = mix(vec3(1.0, 0.35, 0.05), vec3(1.0, 0.9, 0.6), vLife * vHot);
          gl_FragColor = vec4(c * a * 1.6, 1.0); }`,
    }));
    this.pyro.frustumCulled = false; this.scene.add(this.pyro);
  }

  buildConfetti(n) {
    const geo = new THREE.PlaneGeometry(0.35, 0.18);
    const s = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) s.set([(Math.random() - 0.5) * 110, -55 + Math.random() * 90, Math.random(), Math.random()], i * 4);
    geo.setAttribute('aS', new THREE.InstancedBufferAttribute(s, 4));
    this.confU = { uTime: this.u.uTime, uStart: { value: 1e9 } };
    const mesh = new THREE.InstancedMesh(geo, new THREE.ShaderMaterial({
      uniforms: this.confU, side: THREE.DoubleSide,
      vertexShader: `
        attribute vec4 aS; uniform float uTime, uStart; varying vec3 vC;
        mat3 rx(float a){ float c = cos(a), s = sin(a); return mat3(1,0,0, 0,c,-s, 0,s,c); }
        mat3 rz(float a){ float c = cos(a), s = sin(a); return mat3(c,-s,0, s,c,0, 0,0,1); }
        void main(){
          float age = uTime - uStart;
          float fall = mod(age * (3.0 + 2.0 * aS.z) + aS.w * 45.0, 45.0);
          vec3 p = rz(age * (3.0 + aS.z * 4.0)) * rx(age * (2.0 + aS.w * 5.0)) * position;
          vec3 w = vec3(aS.x + sin(age * 1.3 + aS.w * 9.0) * 1.5, 42.0 - fall, aS.y) + p;
          if (age < 0.0) w.y = -100.0;
          vC = 0.5 + 0.5 * cos(6.2831 * (aS.z + vec3(0.0, 0.33, 0.67)));
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
        }`,
      fragmentShader: `varying vec3 vC; void main(){ gl_FragColor = vec4(vC * 1.2, 1.0); }`,
    }), n);
    mesh.frustumCulled = false; this.scene.add(mesh);
  }

  update(S) {
    const u = this.u, dt = S.still ? 1 : S.dt;
    u.uTime.value = S.t; u.uBeat.value = S.beat; u.uDrop.value = S.drop; u.uChorus.value = S.chorus; u.uKick.value = S.kick;
    // palette: magenta/violet in verses, gold in choruses, hue cycling per bar in drops
    const barN = Math.floor(S.beatN / 4);
    const DROP = [0.92, 0.55, 0.78, 0.04, 0.85, 0.5];
    const hue = S.drop > 0.5 ? DROP[barN % DROP.length] : (S.chorus > 0.5 ? 0.1 : 0.88);
    u.uCol.value.copy(hsl(hue, 1, 0.55)); u.uCol2.value.copy(hsl(hue + 0.18, 1, 0.55));
    this.led.material.uniforms.uBar.value = S.bar; this.led.material.uniforms.uBuild.value = S.build;
    this.edge.material.color.copy(u.uCol.value).multiplyScalar(0.6 + 2.5 * S.kick);

    // lasers
    const lz = 0.25 * (S.type === 'verse' ? 1 : 0) + 0.6 * S.chorus + 1.5 * S.drop + 1.2 * S.build;
    const dir = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
    for (const m of this.lasers) {
      const { top, k, n } = m.userData, f = k / (n - 1) - 0.5;
      let yaw, pitch;
      if (S.drop > 0.5) {  // fans sweep across the crowd, pattern flips each bar
        const sweep = Math.sin(S.bar * Math.PI * 2 + (barN % 2) * Math.PI) * 0.5;
        yaw = f * 1.8 + sweep; pitch = top ? -0.55 + 0.25 * Math.sin(S.clock * 2 + k) : 0.12 + 0.15 * Math.sin(S.bar * 6.28 + k);
      } else if (S.build > 0) {  // converge on a point above the crowd, tightening
        yaw = f * (1.4 - 1.2 * S.build); pitch = top ? -0.3 : 0.5 + 0.4 * S.build;
      } else { yaw = f * 1.2 + Math.sin(S.clock * 0.4 + k) * 0.15; pitch = top ? -0.4 : 0.9 + Math.sin(S.clock * 0.3 + k) * 0.2; }
      dir.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)).normalize();
      m.quaternion.setFromUnitVectors(up, dir);
      m.scale.set(1 + S.drop * 1.5, 260, 1 + S.drop * 1.5);
      const on = top ? (S.drop > 0.5 || S.build > 0.5 ? 1 : 0.3) : 1;
      m.material.uniforms.uA.value = lz * on * (0.5 + 0.8 * S.kick) * (S.drop > 0.5 ? (((k + S.beatN) % 2) ? 1 : 0.35) : 1);
      m.material.uniforms.uColor.value.copy(k % 2 ? u.uCol.value : u.uCol2.value);
    }
    // spot cones
    this.spots.forEach((m, i) => {
      const sw = Math.sin(S.clock * (0.5 + 0.9 * S.drop) + i * 0.8) * (0.25 + 0.3 * S.drop);
      m.rotation.set(Math.cos(S.clock * 0.4 + i) * 0.2, 0, sw + (i - 3.5) * 0.06);
      m.material.uniforms.uA.value = (0.06 + 0.1 * S.chorus + 0.14 * S.drop) * (0.6 + 0.6 * S.kick);
      m.material.uniforms.uColor.value.copy(S.chorus > 0.5 && S.drop < 0.5 ? new THREE.Color(1, 0.85, 0.6) : (i % 2 ? u.uCol.value : u.uCol2.value));
    });
    // pyro slots: the 8 most recent events
    let last = -1; for (let i = 0; i < this.events.length; i++) if (this.events[i].t <= S.t) last = i;
    for (let j = 0; j < 8; j++) {
      const e = this.events[last - j];
      const slot = e ? (last - j) % 8 : j;
      this.pyroU.uBT.value[slot] = e ? e.t : -99; this.pyroU.uBX.value[slot] = e ? e.x : 0;
    }
    this.confU.uStart.value = this.finalDrop ? this.finalDrop.start : 1e9;

    // camera direction by section
    const T = S.clock, st = S.secT, pos = new THREE.Vector3(), look = new THREE.Vector3(0, 12, -62);
    switch (S.type) {
      case 'intro': pos.set(Math.sin(T * 0.05) * 6, 26 - 10 * st, 85 - 25 * st); break;
      case 'verse': pos.set(Math.sin(T * 0.12) * 12, 3.4 + Math.sin(T * 0.7) * 0.3, 26 - 26 * st); look.set(0, 9, -62); break;
      case 'build': pos.set(0, 5 + 30 * st * st, 6 - 22 * st); look.set(0, 14 + 6 * st, -62); break;
      case 'chorus': pos.set(46 * Math.cos(0.9 + T * 0.05), 20, -20 + 46 * Math.sin(0.9 + T * 0.05)); look.set(0, 8, -48); break;
      case 'drop': { const a = T * 0.22; pos.set(Math.sin(a) * 38, 13 + Math.sin(T * 0.9) * 5, -14 + Math.cos(a) * 38); look.set(0, 7, -46); break; }
      default: pos.set(Math.sin(T * 0.08) * 20, 34 - 8 * st, 70 + 20 * st);
    }
    const k = S.still ? 1 : 1 - Math.exp(-2.2 * S.dt);
    this.camPos.lerp(pos, k); this.camLook.lerp(look, k);
    this.camera.position.copy(this.camPos); this.camera.lookAt(this.camLook);
    this.camera.fov = damp(this.camera.fov, 55 - 14 * S.build + 8 * S.drop, 3, dt); this.camera.updateProjectionMatrix();
    this.letterbox = damp(this.letterbox, S.type === 'verse' || S.type === 'intro' ? 1 : 0, 3, dt);
  }

  fx(S) {
    return { bloom: 0.55 + 0.35 * S.drop + 0.3 * S.kick * S.drop + 0.3 * S.build, bloomRadius: 0.5, threshold: 0.3,
      trail: S.drop * 0.5, aberr: 0.002 + 0.014 * S.kick * S.drop + 0.02 * S.hit, zoom: S.build * S.build * 1.4 + S.hit * 1.6,
      flash: Math.min(0.35, S.hit * 0.45), shake: 0.012 * S.hit + 0.0035 * S.kick * S.drop, letterbox: this.letterbox, grain: 0.05 };
  }
  resize(w, h) { this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
  dispose() { this.scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); }); this.txtTex.dispose(); }
}
