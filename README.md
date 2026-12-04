# Night Drive

Five original songs, each with a full-length music video rendered offline in Blender (EEVEE) entirely from code. No scene was built by hand in the Blender UI: every set, character placement, light cue, camera move and cut comes from a Python script that reads the song's timing data.

Live: https://night-drive.agent-alpha.workers.dev

| Song | Style | Scene script |
| --- | --- | --- |
| Louder Than the Music | Comic print: toon shading, ink lines, animated on twos, halftone pass | `blender/songs/louder.py` |
| Still Think About It | Stop-motion diorama: paper materials, toy plane on a rod, 12 fps | `blender/songs/still_think.py` |
| Last Time | Anime: cel shading, inverted-hull outlines, painted sky, Kuwahara filter | `blender/songs/last_time.py` |
| Lights On | Neon club: volumetric haze, moving heads, the crowd freezes when the house lights come on | `blender/songs/lights_on.py` |
| Ninety-Nine Miles | Anamorphic cinema: 2.39:1, teal and orange, midnight to sunrise | `blender/songs/ninety_nine.py` |

This repository holds the code, the lyrics and composition plans, and the small timing files the code reads. It does not hold audio, video, renders, `.blend` files, characters or other downloaded assets. See [What's not in the repo](#whats-not-in-the-repo-and-where-to-get-it).

The code calls the project "Night Drive III" in places. It is the third iteration; one song, Ninety-Nine Miles, is carried over from the second.

## Pipeline

All commands run from the repository root.

1. **`songs.py`** holds the lyrics and a composition plan per song: a list of chunks (intro, verse, drop, ...) with a duration, lyric lines, production directions in `{braces}`, and positive and negative style tags.
2. **`generate.py`** sends a plan to the ElevenLabs Music API (`/v1/music/detailed`, with word timestamps) and writes `media/<slug>-take<N>.mp3` and `.json`. Pick a take and copy it to `media/<slug>.mp3` and `media/<slug>.json`.
3. **`analyze.py`** turns the audio and word timestamps into `data/<slug>.json`: a beat grid, four band-energy envelopes and a kick envelope at 60 fps, section boundaries from the plan, and lyric lines with per-word times. The beat grid is a brute-force fit: 161 tempos within 4% of the nominal BPM times 48 phases, scored by onset strength at the grid positions.
4. **`qa_lines.py`** checks that the sung lyrics are intelligible. It cuts the audio at each lyric line (word timestamps plus 0.6 s either side), transcribes that window with Whisper (`mlx_whisper`), and flags lines where under 60% of the words match.
5. **`blender/ndlib.py`** is the shared Blender library. It provides:
   - `Song`: the timing data, with helpers for frames, bars, beats, sections and words.
   - Character import and an action library retargeted across Mixamo-style rigs (bone prefix and hip height).
   - NLA sequencing: looping clips, pose overlays, and `timeline(..., freeze=[...])`, which holds a pose over given time ranges.
   - Lip sync that keys a `mouthOpen` shape key from word timestamps.
   - A shot system: each shot gets its own camera, and a timeline marker bound to that camera makes the cut. `cut_times` produces cut points from the bar grid.
   - A toon toolkit (cel materials through Shader to RGB, inverted-hull outlines, toon trees and clouds), a paper material, a geometry-nodes scatter with wind, and render and compositor setup.
6. **`blender/songs/*.py`** has one script per video. Each builds the whole scene and saves `blender/<name>.blend`. Run with `--preview t1,t2,...` to render low-resolution stills at those times (in seconds) instead of committing to a full render.
7. **`blender/tools/`**:
   - `blender.sh` runs Blender headless.
   - `render.sh <blend> <total_frames> [workers] [step]` splits the frame range across parallel Blender processes. `step=2` renders every other frame (animation on twos).
   - `queue.sh` waits for one render's done-marker before starting the next.
   - `sheet.py` tiles stills into a contact sheet.
   - `comic.py` is the print pass for the comic video: posterize, halftone dots, off-register colour plates, ink edges.
   - `encode.sh <slug>` applies the per-video grade with ffmpeg, muxes the song, and writes HLS segments and a poster to `site/video/<slug>/`.
   - `finish.sh` chains encode, site build and deploy as each queued render completes.
8. **`site/build_site.py`** writes WebVTT captions from the word timestamps, copies the MP3s and writes `site/tracks.json`. `site/index.html` is the player.
9. **`deploy/deploy.py`** deploys `site/` to Cloudflare Workers static assets with wrangler, in batches.

### v4: stills first

`v4/` is a later experiment on 22 seconds of Ninety-Nine Miles (frames 1260 to 1789). It changes the order of work: get stills right before rendering any motion.

1. `v4/nn_test.py` builds the scene (`v4/nn_test.blend`) and writes `v4/timing.json`: the shot list, lamp positions, and the car's position per frame.
2. Render one mid-frame still per shot. The frame numbers are in `v4/mids.txt`. This step was run by hand, for example: `blender/tools/blender.sh v4/nn_test.blend -o //stills/s_#### -f $(cat v4/mids.txt)`.
3. Interior shots use photographs of a real car interior instead of a 3D character. `v4/plates/lift.swift` uses Apple Vision to produce a subject mask for each photo. `v4/plates/masks.py` combines it with hand-drawn window polygons into a window mask. `v4/plates.py` then composites the rendered highway into the windshield, grades the photo to night, and relights it per frame from `timing.json` (sodium lamp sweeps, oncoming headlights, dash glow).
4. Grade the stills with `v4/grade.vf` and tile them with `blender/tools/sheet.py`.
5. A judge agent scores the sheet against reference film stills and returns notes. Fix the scene and repeat. This clip took six rounds. The judge step is not a script in this repo: it was a separate reviewer given the contact sheet and the reference frames.
6. Only then run `v4/render_all.sh` (full render) and `v4/finish.sh` (plates, grade, mux, before/after comparison).

`site/lab/index.html` is the write-up of that experiment.

### web: earlier real-time version

`web/` is an earlier browser version of the same songs: three.js scenes driven by the same `data/<slug>.json` envelopes. It is kept for reference. The scene module for Ninety-Nine Miles (`highway3d`) is not in this tree, so that track will not load there.

## Requirements

- macOS on Apple silicon is what this was built on. `mlx_whisper` and `lift.swift` (Apple Vision) need it. The Blender scripts themselves are not Mac-specific.
- Blender 5.1 (developed on 5.1.2). The scripts use the 5.x Python API (layered actions with slots and channelbags, `scene.compositing_node_group`) and will not run on 4.x unchanged.
- ffmpeg with libx264 and AAC.
- Python 3 with `numpy`, `Pillow`, `scipy` (for `v4/plates.py`) and `mlx-whisper` (for `qa_lines.py`).
- Node.js with `npx wrangler` for deployment. Xcode command line tools for `swiftc`.

Environment variables:

| Variable | Used by | Purpose |
| --- | --- | --- |
| `ELEVENLABS_API_KEY` | `generate.py` | Music generation |
| `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | wrangler, via `deploy/deploy.py` | Deployment (or use `wrangler login`) |
| `BLENDER` | `blender/tools/blender.sh` | Path to the Blender binary. Default: `/Applications/Blender.app/Contents/MacOS/Blender` |
| `ND_ROOT` | `blender/ndlib.py` | Optional override of the repo root |
| `TAKE`, `SEED` | `generate.py` | Take number and generation seed |

No keys are stored in the repo. Change `"name"` in `deploy/wrangler.jsonc` before deploying your own copy.

## Running one video end to end

Using Last Time as the example. Put the character files in `blender/assets/` first (see the next section).

```sh
# 1. Song
export ELEVENLABS_API_KEY=...
python3 generate.py last-time                      # media/last-time-take1.mp3 + .json
cp media/last-time-take1.mp3  media/last-time.mp3
cp media/last-time-take1.json media/last-time.json

# 2. Timing data and lyric check
python3 analyze.py last-time                       # data/last-time.json
python3 qa_lines.py last-time                      # lines marked !! need a listen

# 3. Stills before anything else
blender/tools/blender.sh -P blender/songs/last_time.py -- --preview 30,80,120
python3 blender/tools/sheet.py '/tmp/lt_*.jpg' /tmp/lt_sheet.jpg 3

# 4. Build at full resolution, then render (4610 frames, 2 workers)
blender/tools/blender.sh -P blender/songs/last_time.py
blender/tools/render.sh blender/last_time.blend 4610 2    # renders/last-time/f_####.jpg

# 5. Encode, build the site, look at it
blender/tools/encode.sh last-time                  # site/video/last-time/
mkdir -p site/media
python3 site/build_site.py                         # expects media/<slug>.mp3 for all five songs
python3 serve.py 8000 site                         # http://127.0.0.1:8000

# 6. Deploy
python3 deploy/deploy.py
```

Notes:

- The total frame count is `round(duration * 24) + 1`, with `duration` from `data/<slug>.json`.
- The two videos animated on twos (`louder`, `still_think`) are rendered with `step=2`: `render.sh blender/louder.blend 4754 2 2`. `encode.sh` reads those frames at 12 fps.
- A `--preview` run saves the `.blend` at preview resolution. Run the script again without `--preview` before the full render.
- Intermediate files and done-markers go to `/tmp` (`/tmp/render_<blend>_done`, `/tmp/<slug>_full.mp4`).
- The committed `data/*.json` and `media/*.json` describe the takes used on the live site. If you generate new audio, the beat grid and word times change. See lesson 3.

## What's not in the repo and where to get it

**Audio.** Not included. Either generate your own takes with `generate.py`, or download the published MP3s from the live site (the download link on each track, `/media/<slug>.mp3`) and save them as `media/<slug>.mp3`. The published files are the takes that the committed timing data and the scene scripts were written against.

**Characters and animations.** Not included. They are Mixamo and Ready Player Me assets, and Adobe's Mixamo terms do not allow redistributing them. The copies used here came from the three.js examples (`examples/models/gltf/` and `examples/models/fbx/`). You can also download characters and clips yourself from mixamo.com with a free Adobe account; any Mixamo-rigged character should work, since `ndlib.retarget` adapts bone prefixes and hip height. Put these in `blender/assets/`:

| File | Used for | Clip names expected |
| --- | --- | --- |
| `Michelle.glb` | Female lead, samba clip | `SambaDance` |
| `Soldier.glb` | Clips only | `Walk`, `Run`, `Idle` |
| `Xbot.glb` | Mannequin crowd character, clips | `idle`, `agree`, `headShake`, `sad_pose`, `sneak_pose`, `walk`, `run` |
| `Samba_Dancing.fbx`, `mixamo.fbx` | Dance clips; `Samba_Dancing.fbx` is also the robot crowd character (upstream name `Samba Dancing.fbx`) | any |
| `readyplayer.me.glb` | Male lead and extras (Ready Player Me avatar) | none |
| `ferrari.glb` | The car | none |
| `Stork.glb` | Birds in Still Think About It | shape-key flap animation |

**Poly Haven assets (v4 only).** CC0, from polyhaven.com. Expected layout under `blender/assets/ph/`:

- `hdri/night_bridge_2k.hdr`
- `tex/asphalt_02/` and `tex/concrete_wall_006/`, each with `<name>_Diffuse.jpg`, `<name>_Rough.jpg`, `<name>_nor_gl.jpg`
- `models/concrete_road_barrier/concrete_road_barrier.gltf` and `models/modular_electricity_poles/modular_electricity_poles.gltf`, with their textures

**Photo plates (v4 only).** Four CC0 stock photos of a car interior, expected at `v4/plates/ots.jpg`, `ots2.jpg`, `hand.jpg` and `back.jpg`. Bring your own. The window polygons in `v4/plates/masks.py` and the framing in `v4/plates.py` are specific to the original photos and need redrawing for different ones.

**Reference film stills (v4 only).** Copyrighted, not included. Choose your own references for the judge step.

**Renders, `.blend` files, HLS segments, posters.** All generated by the scripts.

**Third-party libraries and fonts.**

- `site/hls.min.js`: hls.js (1.7.3 was used).
- `web/vendor/`: three.js r186. `three.module.js` and `three.core.js` from `build/`, plus from `examples/jsm/`: `misc/GPUComputationRenderer.js`; `postprocessing/` `AfterimagePass`, `EffectComposer`, `MaskPass`, `OutputPass`, `Pass`, `RenderPass`, `ShaderPass`, `UnrealBloomPass`; `shaders/` `AfterimageShader`, `CopyShader`, `LuminosityHighPassShader`, `OutputShader`.
- Fonts: Anton, Syne, Unbounded, Space Grotesk and Inter from Google Fonts, as `.woff2` files named as in `site/fonts/fonts.css`.

**Blender itself.** Install it normally and set `BLENDER` if it is not in `/Applications`. The original machine had a hung CoreAudio daemon that stalled Blender at startup even with `-noaudio`. The workaround was `blender/tools/noaudio.c`, a small library that interposes two OpenAL calls, loaded into an ad-hoc signed copy of Blender.app through `DYLD_INSERT_LIBRARIES`. You probably do not need it. If you do: `clang -dynamiclib -framework OpenAL blender/tools/noaudio.c -o blender/tools/libnoaudio.dylib`, and put a re-signed copy of Blender.app next to `blender.sh`, which picks up both automatically.

## Lessons

1. **One library, a different look per video.** All five videos use the same `ndlib.py` for characters, timing, cameras and cuts. The style comes from a few choices per script plus a per-video post step: toon materials and outlines for the anime video, with a Kuwahara filter in the compositor; paper materials at 12 fps for the diorama; `comic.py` over frames rendered on twos for the comic; a letterbox and a teal and orange grade in `encode.sh` for the cinema one. A new style costs one scene script and a few lines of post, not a new pipeline.

2. **Stills first, and have something judge them.** The five full videos were built by previewing a few frames with `--preview` and then rendering everything, up to 4,754 frames per video. `v4/` reversed that: one still per shot, composited and graded as the final would be, laid out on a contact sheet, and scored against reference film frames. The fixes were made at the stills stage, across six rounds, and the full render came last. The lab page records that the judge's score moved from 4 to 5.5 over its two scoring passes, and that later rounds worked through the rest of its notes. The same experiment replaced the 3D driver with photographs of a real person, composited like rear projection.

3. **Everything is a function of song time, which ties the scripts to one take.** Cuts come from the bar grid. Light cues come from beats and section boundaries. In Lights On, the house lights and the crowd freeze are triggered by the timestamps of the sung word "lights". Lip sync comes from word timestamps. That is why the edits feel locked to the music. The cost is that the scene scripts also contain many hand-tuned times in seconds (`shot(184.6, 187.5, ...)`), so they only fit the audio take they were written against. Regenerating a song means re-timing its script.

4. **Whisper invents words over instrumental sections.** An earlier version of the lyric check transcribed a whole section at a time. Over drops and builds, Whisper returned confident text that was never sung, sometimes in other languages. `qa_lines.py` therefore transcribes one lyric line at a time, in a window taken from the word timestamps, with `condition_on_previous_text=False`. It is still only a flag for a human listen: "three, two, one" transcribed as "3, 2, 1" scores 0% unless the number is in the script's small normalisation table.

5. **Cloudflare static assets ignore Range requests, so the video ships as HLS.** A request with a `Range` header gets a `200` with the whole file, not a `206`. Seeking in a plain MP4 does not work that way, and iOS Safari will not play it. `encode.sh` writes 4-second HLS segments with a fixed 2-second GOP. The player uses native HLS on Safari and hls.js elsewhere. `serve.py` exists for the same reason: Python's built-in static server does not handle Range either. Deployment had its own problem: one large upload failed with EPIPE, so `deploy.py` rewrites `.assetsignore` to admit a few more segments on each `wrangler deploy`. Uploads are content-addressed, so each pass only sends the new files.

6. **EEVEE has sharp edges that only show up in a render.**
   - A volume shader on the World fills the whole scene and blacks out the sky behind it. Only the indoor club uses `nd.world(fog=...)`. Every outdoor scene puts a Principled Volume in a box mesh around the action instead and paints the sky in the world shader.
   - An HDRI that lights the scene well can look wrong as a backdrop. `v4/nn_test.py` mixes two backgrounds with a Light Path node: the HDRI for lighting, and a painted night sky for camera and glossy rays.
   - Cel shading relies on Shader to RGB, which exists only in EEVEE. These scenes cannot be switched to Cycles for a quality pass.
   - EEVEE property names changed between Blender versions. `setup_render` sets each one in a `try` and prints what failed instead of stopping.
   - Rain is not a particle system. It is stretched droplets on a looping fall cycle, and motion blur turns them into streaks.
   - Geometry-nodes scatter density is per unit of mesh area before object scale, so `scatter` bakes the ground's scale into the mesh first.

7. **Render on twos when the style allows it.** The comic and stop-motion videos render every other frame (`render.sh ... step=2`) and are conformed back to 24 fps in `encode.sh`. That roughly halves the render time, and for those two styles the stepped motion is part of the look.

## Layout

```
songs.py  generate.py  analyze.py  qa_lines.py  serve.py
data/                 timing data per song (output of analyze.py)
media/                word timestamps per song (audio not included)
blender/ndlib.py      shared library
blender/songs/        one script per video
blender/tools/        render, encode, print pass, contact sheets
site/                 player page, lab page, captions, site build script
deploy/               wrangler config and batched deploy
v4/                   stills-first experiment
web/                  earlier real-time three.js version
```
