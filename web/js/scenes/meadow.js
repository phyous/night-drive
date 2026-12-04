// STILL THINK ABOUT IT: Ghibli-style summer meadow. Wind waves through tall grass, a lone tree on a hill,
// airliners drawing contrails ("counting planes"), and on the drop the camera takes off with a flock of
// paper airplanes over the hills into golden hour.
import * as THREE from 'three';
import { makeUniforms, setPalette, makeSky, makeTerrain, makeGrass, makeTree, makeDrift, makeForest, makeCumulus, terrainH } from './ghibli.js';

const damp = (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt));
const HILL = [0, -140, 11];
// time of day per section start: 0 noon, 1 golden, 2 dusk, 3 night
const TOD = [0, 0, 0.15, 0.5, 0.8, 1.0, 1.3, 1.45, 1.2, 1.7, 2.1];
const NAMES = ['noon', 'golden', 'dusk', 'night'];

function paperPlaneGeo() {
  const v = new Float32Array([0, 0, -1.2,  -0.7, 0.05, 0.6,  0, -0.05, 0.6,   0, 0, -1.2,  0, -0.05, 0.6,  0.7, 0.05, 0.6,
                              0, 0, -1.2,  0, -0.05, 0.6,  0, -0.3, 0.55]);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(v, 3)); g.computeVertexNormals(); return g;
}

export default class Meadow {
  constructor({ song, coarse }) {
    this.song = song; this.coarse = coarse;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 2000);
    this.u = makeUniforms(); this.u.uHill.value.set(HILL[0], HILL[1], HILL[2]); this.u.uFogDist.value = 900;
    this.sky = makeSky(this.u); this.scene.add(this.sky);
    this.scene.add(makeTerrain(this.u));
    this.scene.add(makeGrass(this.u, coarse ? 32000 : 90000, coarse ? 50 : 70));
    this.scene.add(makeTree(this.u, { x: HILL[0], z: HILL[1], scale: 1.6, hill: HILL }));
    this.scene.add(makeForest(this.u, coarse ? 900 : 2200, { avoid: [0, 45, 60] }));
    this.scene.add(makeCumulus(this.u, coarse ? 22 : 40));
    this.petals = makeDrift(this.u, coarse ? 250 : 600, { size: 0.12, color: [1, 0.93, 0.95], box: 50 }); this.scene.add(this.petals);
    this.buildAirliners(); this.buildPaperPlanes(coarse ? 24 : 48);
    this.camPos = new THREE.Vector3(0, 2, 60); this.camLook = new THREE.Vector3(0, 10, -140);
    this.letterbox = 0; this.fly = 0;
  }

  buildAirliners() {
    this.airliners = [];
    for (let i = 0; i < 2; i++) {
      const g = new THREE.Group();
      const body = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.2, 9), new THREE.MeshBasicMaterial({ color: 0xf4f6ff }));
      const wing = new THREE.Mesh(new THREE.BoxGeometry(10, 0.25, 1.8), body.material);
      const trailGeo = new THREE.CylinderGeometry(0.45, 1.3, 1, 8, 1, true); trailGeo.rotateX(Math.PI / 2); trailGeo.translate(0, 0, 0.5);
      const trail = new THREE.Mesh(trailGeo, new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, uniforms: { uCol: this.u.uCloudLit },
        vertexShader: `varying float vZ; void main(){ vZ = position.z; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: `uniform vec3 uCol; varying float vZ; void main(){ gl_FragColor = vec4(uCol, (1.0 - vZ) * 0.8 * smoothstep(0.0, 0.02, vZ)); }`,
      }));
      trail.scale.set(1, 1, 260); trail.position.z = 5;
      g.add(body, wing, trail); g.userData = { period: 34 + i * 13, offset: i * 17, alt: 230 + i * 60, z: -520 - i * 180, dir: i ? -1 : 1 };
      this.scene.add(g); this.airliners.push(g);
    }
  }

  buildPaperPlanes(n) {
    const mesh = new THREE.InstancedMesh(paperPlaneGeo(), new THREE.ShaderMaterial({
      uniforms: this.u, side: THREE.DoubleSide,
      vertexShader: `varying vec3 vN; void main(){ vN = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * modelMatrix * instanceMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform vec3 uSunDir, uCloudLit, uShadow; varying vec3 vN;
        void main(){ float l = abs(dot(normalize(vN), uSunDir)); gl_FragColor = vec4(l > 0.35 ? uCloudLit * 1.05 : mix(uShadow, uCloudLit, 0.55), 1.0); }`,
    }), n);
    mesh.frustumCulled = false; this.paper = mesh; this.paperN = n;
    this.paperSeed = Array.from({ length: n }, () => [Math.random(), Math.random(), Math.random()]);
    this.scene.add(mesh);
  }

  update(S) {
    const u = this.u, dt = S.still ? 1 : S.dt, T = S.clock;
    u.uTime.value = S.t; u.uKick.value = S.kick;
    const i = Math.min(S.secIndex, TOD.length - 2), tod = TOD[i] + (TOD[i + 1] - TOD[i]) * S.secT;
    const lo = Math.min(2, Math.floor(tod));
    setPalette(u, NAMES[lo], NAMES[lo + 1], tod - lo);
    u.uWind.value = 0.8 + 0.8 * S.chorus + 1.4 * S.drop + 0.6 * S.build;
    u.uGust.value = S.kick * (0.3 + S.chorus + S.drop);
    this.petals.material.uniforms.uAmount.value = 0.25 + 0.4 * S.chorus + 0.75 * S.drop;

    // camera choreography
    const pos = new THREE.Vector3(), look = new THREE.Vector3();
    const ground = (x, z, h) => terrainH(x, z, HILL) + h;
    const st = S.secT;
    switch (S.type) {
      case 'intro': { const z = 70 - 20 * st; pos.set(4, ground(4, z, 0.9), z); look.set(0, 16, HILL[1]); break; }
      case 'verse': { const z = 50 - 60 * st + (S.secIndex > 3 ? -110 : 0); const x = Math.sin(T * 0.1) * 8 + (S.secIndex > 3 ? 18 : 0);
        pos.set(x, ground(x, z, 1.5), z);
        const up = Math.max(0, Math.sin(st * Math.PI * 2 - 1)) * 60;  // glance up at the sky mid-verse
        look.set(x * 0.3, 8 + up, z - 120); break; }
      case 'build': { const z = -10 - 20 * st; pos.set(0, ground(0, z, 1.6 + 16 * st * st), z); look.set(0, 12 + 10 * st, HILL[1]); break; }
      case 'chorus': { const ang = 0.6 + T * 0.09; const r = 38; const x = HILL[0] + Math.sin(ang) * r, z = HILL[1] + Math.cos(ang) * r;
        pos.set(x, ground(x, z, 6 + 3 * Math.sin(T * 0.3)), z); look.set(HILL[0], ground(HILL[0], HILL[1], 14), HILL[1]); break; }
      case 'drop': { const z = -S.travel * 26 - 60; const x = Math.sin(S.travel * 0.4) * 60;
        pos.set(x, ground(x, z, 26 + 8 * Math.sin(T * 0.5)), z); look.set(x + Math.sin(S.travel * 0.4 + 0.5) * 30, pos.y - 10, z - 80); break; }
      case 'bridge': { const x = 12, z = HILL[1] + 30; pos.set(x, ground(x, z, 1.2), z); look.set(-30, 90 + 50 * st, z - 200); break; }
      default: { const z = HILL[1] + 60 + 40 * st; pos.set(-10, ground(-10, z, 3 + 30 * st), z); look.set(0, ground(0, HILL[1], 10), HILL[1]); }
    }
    const k = S.still ? 1 : 1 - Math.exp(-(S.type === 'drop' ? 3 : 1.6) * S.dt);
    this.camPos.lerp(pos, k); this.camLook.lerp(look, k);
    this.camera.position.copy(this.camPos); this.camera.lookAt(this.camLook);
    if (S.type === 'drop') this.camera.rotateZ(Math.sin(S.travel * 0.4) * -0.12);
    this.camera.fov = damp(this.camera.fov, 55 + 10 * S.drop - 6 * S.build, 2, dt); this.camera.updateProjectionMatrix();
    u.uCam.value.copy(this.camera.position);
    this.sky.position.copy(this.camera.position);

    // airliners crossing with contrails
    for (const g of this.airliners) {
      const { period, offset, alt, z, dir } = g.userData, ph = ((S.t + offset) % period) / period;
      g.position.set(this.camera.position.x + dir * (-700 + 1400 * ph), alt, this.camera.position.z + z);
      g.rotation.y = dir > 0 ? -Math.PI / 2 : Math.PI / 2;
    }
    // paper airplane flock rides along on the drops
    this.fly = S.still ? S.drop : damp(this.fly, S.drop, 2, dt);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), sc = new THREE.Vector3();
    const fwd = new THREE.Vector3(); this.camera.getWorldDirection(fwd);
    const right = new THREE.Vector3().crossVectors(fwd, this.camera.up).normalize();
    for (let i = 0; i < this.paperN; i++) {
      const [r1, r2, r3] = this.paperSeed[i];
      const dist = 6 + r1 * 30, side = (r2 - 0.5) * 26 * (0.4 + r1), lift = (r3 - 0.5) * 10;
      p.copy(this.camera.position).addScaledVector(fwd, dist + Math.sin(T * 0.7 + i) * 2).addScaledVector(right, side + Math.sin(T * 0.5 + i * 2) * 1.5);
      p.y += lift + Math.sin(T * 1.3 + i) * 0.8 + S.kick * 0.4 * (r1 > 0.5 ? 1 : -1);
      e.set(Math.sin(T + i) * 0.15, Math.atan2(fwd.x, fwd.z) + Math.PI, Math.sin(T * 0.8 + i) * 0.35);
      q.setFromEuler(e); sc.setScalar(this.fly * (0.9 + r2 * 0.6));
      m.compose(p, q, sc); this.paper.setMatrixAt(i, m);
    }
    this.paper.instanceMatrix.needsUpdate = true; this.paper.visible = this.fly > 0.02;
    this.letterbox = damp(this.letterbox, S.type === 'verse' || S.type === 'intro' ? 1 : 0, 2, dt);
  }

  fx(S) {
    return { bloom: 0.25 + 0.2 * S.drop + 0.15 * S.kick * S.drop, bloomRadius: 0.7, threshold: 0.9, trail: 0, tone: 'neutral',
      paint: this.coarse ? 2 : 3, aberr: 0.001 + 0.004 * S.hit, zoom: S.build * S.build * 0.6 + S.hit * 0.8,
      flash: Math.min(0.25, S.hit * 0.35), shake: 0.003 * S.hit, letterbox: this.letterbox, grain: 0.035 };
  }
  resize(w, h) { this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
  dispose() { this.scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); }); }
}
