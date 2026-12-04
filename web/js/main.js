import * as THREE from 'three';
import { Post } from './post.js';

const SLUGS = ['louder-than-the-music', 'still-think-about-it', 'last-time', 'lights-on', 'ninety-nine-miles'];
const LOOK = {
  arena: { grad: 'linear-gradient(135deg,#ff2a6d,#7a04eb)', glow: '#ff4f9a' },
  meadow: { grad: 'linear-gradient(135deg,#8fd3ff,#9be15d)', glow: '#fff3b0' },
  dusk: { grad: 'linear-gradient(135deg,#1d2b64,#f8a978)', glow: '#ffd59a' },
  raymarch: { grad: 'linear-gradient(135deg,#00f5a0,#ff0080)', glow: '#39ffb0' },
  highway3d: { grad: 'linear-gradient(135deg,#12c2e9,#f64f59)', glow: '#ff6a7a' },
};
const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const STILL = params.has('t') ? parseFloat(params.get('t')) : null;

// ---------- data ----------
const songs = [];
const decode = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
async function loadData() {
  const all = await Promise.all(SLUGS.map((s) => fetch(`data/${s}.json`).then((r) => r.json())));
  for (const d of all) {
    d.envA = Object.fromEntries(Object.entries(d.env).map(([k, v]) => [k, decode(v)]));
    d.kickA = decode(d.kick);
    songs.push(d);
  }
}
const sample = (a, f) => { const i = Math.max(0, Math.min(a.length - 2, Math.floor(f))); const u = Math.min(1, Math.max(0, f - i)); return (a[i] * (1 - u) + a[i + 1] * u) / 255; };

// ---------- renderer ----------
const canvas = $('gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: STILL !== null });
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const post = new Post(renderer);
const coarse = matchMedia('(pointer: coarse)').matches;
let quality = STILL !== null ? 1 : (coarse ? 0.7 : 1);
function resize() {
  const pr = Math.min(devicePixelRatio || 1, coarse ? 2 : 1.5) * quality;
  renderer.setPixelRatio(pr); renderer.setSize(innerWidth, innerHeight, false);
  post.setSize(innerWidth, innerHeight, pr);
  active?.resize?.(innerWidth, innerHeight);
}
addEventListener('resize', resize);

// ---------- scenes ----------
let active = null, activeSlug = null, loadingScene = null;
async function mountScene(d) {
  const token = (loadingScene = d.slug);
  const mod = await import(`./scenes/${d.scene}.js`);
  if (loadingScene !== token) return;
  active?.dispose?.();
  $('hud').innerHTML = '';
  active = new mod.default({ renderer, THREE, song: d, hud: $('hud'), coarse, quality });
  activeSlug = d.slug;
  document.body.dataset.scene = d.scene;
  document.body.classList.toggle('nolyrics', !!active.hideLyrics);
  resize();
}

// ---------- playback ----------
const audio = $('audio');
let cur = 0, started = false, lastAT = 0, lastATperf = 0;
function songTime(now) {
  if (STILL !== null) return STILL;
  const at = audio.currentTime;
  if (at !== lastAT) { lastAT = at; lastATperf = now; }
  return audio.paused ? at : at + Math.min(0.25, (now - lastATperf) / 1000);
}
async function load(i, play) {
  cur = (i + songs.length) % songs.length;
  const d = songs[cur];
  audio.src = `media/${d.slug}.mp3`;
  $('nowTitle').textContent = d.title; $('nowNum').textContent = String(cur + 1).padStart(2, '0');
  document.title = `${d.title} · Night Drive III`;
  document.documentElement.style.setProperty('--glow', LOOK[d.scene].glow);
  $('cardNum').textContent = `TRACK ${String(cur + 1).padStart(2, '0')}`; $('cardTitle').textContent = d.title;
  $('cardStory').textContent = d.story; $('cardMeta').textContent = d.desc;
  buildSeek(d); renderList(); resetLyrics();
  if ('mediaSession' in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: d.title, artist: 'Night Drive III', album: 'Night Drive III' });
  const p = mountScene(d);
  if (play) audio.play().catch(() => {});
  await p;
}
function toggle() { if (!started) return begin(); audio.paused ? audio.play() : audio.pause(); }
function begin() { started = true; $('start').classList.add('gone'); audio.play().catch(() => {}); poke(); }

// ---------- UI ----------
const fmt = (s) => isFinite(s) ? `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}` : '0:00';
function buildSeek(d) {
  const seek = $('seek'); seek.querySelectorAll('.mk').forEach((m) => m.remove());
  for (const s of d.sections) if (s.type === 'drop' || s.type === 'chorus') {
    const m = document.createElement('div'); m.className = 'mk ' + s.type;
    m.style.left = (s.start / d.duration * 100) + '%'; m.style.width = ((s.end - s.start) / d.duration * 100) + '%';
    seek.appendChild(m);
  }
}
function renderList() {
  const list = $('list'); list.innerHTML = '';
  songs.forEach((d, i) => {
    const el = document.createElement('div'); el.className = 'card' + (i === cur ? ' active' : '');
    el.innerHTML = `<div class="sw" style="background:${LOOK[d.scene].grad}"><span>${String(i + 1).padStart(2, '0')}</span></div>
      <div class="i"><b></b><small></small><div class="story"></div></div><a href="media/${d.slug}.mp3" download title="Download MP3">↓</a>`;
    el.querySelector('b').textContent = d.title;
    el.querySelector('small').textContent = `${d.desc} · ${fmt(d.duration)}`;
    el.querySelector('.story').textContent = d.story;
    el.querySelector('a').onclick = (e) => e.stopPropagation();
    el.onclick = () => { if (!started) { started = true; $('start').classList.add('gone'); } load(i, true); drawer(false); };
    list.appendChild(el);
  });
}
function drawer(open) { $('drawer').classList.toggle('open', open); $('scrim').classList.toggle('open', open); poke(); }
$('listBtn').onclick = () => drawer(true); $('closeBtn').onclick = () => drawer(false); $('scrim').onclick = () => drawer(false);
$('play').onclick = toggle; $('start').onclick = begin;
$('prev').onclick = () => audio.currentTime > 3 ? (audio.currentTime = 0) : load(cur - 1, true);
$('next').onclick = () => load(cur + 1, true);
audio.onplay = () => document.body.classList.add('playing');
audio.onpause = () => document.body.classList.remove('playing');
audio.onended = () => load(cur + 1, true);
$('fsBtn').onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().catch(() => {});
let calm = localStorage.getItem('nd3Calm') === '1';
const syncCalm = () => $('flashBtn').classList.toggle('off', calm);
$('flashBtn').onclick = () => { calm = !calm; localStorage.setItem('nd3Calm', calm ? '1' : '0'); syncCalm(); };
syncCalm();
const seekTo = (e) => { const r = $('seek').getBoundingClientRect(); audio.currentTime = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * songs[cur].duration; };
let dragging = false;
$('seek').addEventListener('pointerdown', (e) => { dragging = true; $('seek').setPointerCapture(e.pointerId); seekTo(e); });
$('seek').addEventListener('pointermove', (e) => dragging && seekTo(e));
$('seek').addEventListener('pointerup', () => (dragging = false));
document.addEventListener('keydown', (e) => {
  if (e.code === 'Space') { e.preventDefault(); toggle(); }
  else if (e.code === 'ArrowRight') audio.currentTime += 5;
  else if (e.code === 'ArrowLeft') audio.currentTime -= 5;
  else if (e.key === 'n') load(cur + 1, true);
  else if (e.key === 'p') load(cur - 1, true);
  else if (e.key === 'f') $('fsBtn').click();
  poke();
});
if ('mediaSession' in navigator) {
  navigator.mediaSession.setActionHandler('nexttrack', () => load(cur + 1, true));
  navigator.mediaSession.setActionHandler('previoustrack', () => load(cur - 1, true));
}
let idleTimer;
function poke() { document.body.classList.remove('idle'); clearTimeout(idleTimer);
  idleTimer = setTimeout(() => { if (!audio.paused && !$('drawer').classList.contains('open')) document.body.classList.add('idle'); }, 2800); }
['pointermove', 'pointerdown'].forEach((ev) => addEventListener(ev, poke, { passive: true }));

// ---------- lyrics ----------
let lineIdx = -1, lineEl = null, wordEls = [];
function resetLyrics() { lineIdx = -1; $('lyrics').innerHTML = ''; lineEl = null; wordEls = []; }
function activeLine(d, t) {
  let idx = -1;
  for (let i = 0; i < d.lines.length; i++) {
    const L = d.lines[i], next = d.lines[i + 1];
    if (t >= L.start - 0.3 && t <= Math.min(L.end + 1.3, next ? next.start - 0.12 : Infinity)) idx = i;
  }
  return idx;
}
function updateLyrics(d, t) {
  const idx = activeLine(d, t);
  if (idx !== lineIdx) {
    if (lineEl) { const old = lineEl; old.classList.add('out'); setTimeout(() => old.remove(), 500); }
    lineIdx = idx; lineEl = null; wordEls = [];
    active?.onLine?.(idx >= 0 ? d.lines[idx] : null, idx >= 0 ? d.sections[d.lines[idx].sec].type : null);
    if (idx >= 0) {
      const L = d.lines[idx], type = d.sections[L.sec].type;
      lineEl = document.createElement('div');
      lineEl.className = `line ${type}` + (L.words.length <= 5 && type === 'chorus' ? ' short' : '');
      L.words.forEach((w, i) => {
        const outer = document.createElement('span'); outer.className = 'w';
        const inner = document.createElement('span'); inner.textContent = w.w; inner.style.transitionDelay = '0s';
        outer.appendChild(inner); lineEl.appendChild(outer); wordEls.push(outer);
      });
      $('lyrics').appendChild(lineEl);
    }
  }
  if (idx >= 0) d.lines[idx].words.forEach((w, i) => {
    wordEls[i].classList.toggle('on', t >= w.s - 0.06);
    wordEls[i].classList.toggle('now', t >= w.s - 0.06 && t <= w.e + 0.12);
  });
  return idx;
}

// ---------- signal state ----------
const S = { drop: 0, chorus: 0, build: 0, travel: 0, clock: 0, last: 0, kickPeak: 0 };
function signals(d, t, dt) {
  let si = d.sections.findIndex((s) => t >= s.start && t < s.end); if (si < 0) si = d.sections.length - 1;
  const sec = d.sections[si], secT = Math.min(1, Math.max(0, (t - sec.start) / (sec.end - sec.start)));
  const b = d.beats; let lo = 0, hi = b.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (b[m] <= t) lo = m; else hi = m - 1; }
  const beatN = t < b[0] ? 0 : lo, beatLen = (b[lo + 1] || b[lo] + 60 / d.bpm) - b[lo];
  const beat = t < b[0] ? 0 : Math.min(1, (t - b[lo]) / beatLen);
  const isDrop = sec.type === 'drop', isChorus = sec.type === 'chorus';
  const k = STILL !== null ? 1 : 1 - Math.exp(-dt * 3);
  S.drop = isDrop ? 1 : (STILL !== null ? 0 : S.drop * Math.exp(-dt * 2.2));
  S.chorus += ((isChorus ? 1 : 0) - S.chorus) * k;
  S.build = sec.type === 'build' ? secT : 0;
  const hit = isDrop ? Math.exp(-(t - sec.start) * 2.0) : (isChorus ? 0.4 * Math.exp(-(t - sec.start) * 3) : 0);
  const f = t * d.fps;
  const sig = {
    t, dt, clock: S.clock, sec, secIndex: si, secT, type: sec.type, beat, beatN, bar: ((beatN % 4) + beat) / 4,
    kick: sample(d.kickA, f), sub: sample(d.envA.sub, f), low: sample(d.envA.low, f), mid: sample(d.envA.mid, f), high: sample(d.envA.high, f),
    drop: S.drop, chorus: S.chorus, build: S.build, hit, progress: t / d.duration, calm, song: d, still: STILL !== null,
  };
  S.travel += dt * (0.6 + 2.4 * sig.drop + 0.6 * sig.chorus + 1.2 * sig.build);
  sig.travel = STILL !== null ? t * (0.8 + 2.0 * sig.drop) : S.travel;
  return sig;
}

// ---------- frame ----------
const frameTimes = [];
function frame(now) {
  requestAnimationFrame(frame);
  if (!songs.length) return;
  const dt = Math.min(0.1, (now - (S.last || now)) / 1000); S.last = now;
  const d = songs[cur];
  const t = Math.min(songTime(now), d.duration);
  S.clock = STILL !== null ? t : S.clock + dt;
  const sig = signals(d, t, dt);
  updateLyrics(d, t);
  $('card').classList.toggle('show', (!started && STILL === null) || (t > 0.3 && t < 7));
  $('fill').style.width = (t / d.duration * 100) + '%';
  $('time').textContent = `${fmt(t)} / ${fmt(d.duration)}`;
  $('nowSec').textContent = sig.sec.name;
  if (active && activeSlug === d.slug) {
    active.update(sig);
    const fx = active.fx(sig);
    renderer.toneMapping = fx.tone === 'neutral' ? THREE.NeutralToneMapping : THREE.ACESFilmicToneMapping;
    if (calm) { fx.flash = 0; fx.shake = 0; fx.aberr = Math.min(fx.aberr, 0.004); }
    post.frame(active.scene, active.camera, fx, dt);
  }
  if (STILL === null && started) {
    frameTimes.push(dt);
    if (frameTimes.length >= 60) {
      const avg = frameTimes.reduce((a, b) => a + b) / frameTimes.length; frameTimes.length = 0;
      if (avg > 0.026 && quality > 0.45) { quality -= 0.1; resize(); }
      else if (avg < 0.0125 && quality < (coarse ? 0.85 : 1)) { quality += 0.05; resize(); }
    }
  }
}

(async () => {
  await loadData();
  await load(Math.max(0, SLUGS.indexOf(params.get('song'))), false);
  if (STILL !== null) { started = true; $('start').classList.add('gone'); document.body.classList.add('idle', 'still'); }
  requestAnimationFrame(frame);
  window.__ready = true;
})();
