# Effect models

Besides instruments, the library holds the data of amps, speaker cabinets and pedals. muser has the algorithm (how a preamp, a tone
circuit, a power amp, a cabinet or a wah filter is computed); a model here is the numbers of one piece of gear. They live in
`effects/<kind>/<owner>/<name>/<name>.yinse.json` with a `meta.json` beside it, and are written in a project as `yinse:<kind>/<owner>/<name>`.

| kind | used as | format |
|---|---|---|
| `amp` | `{ "type": "amp", "model": "yinse:amp/freepats/clean" }` | `muser-yinse-amp` |
| `cabinet` | `"cabinet": "yinse:cabinet/freepats/combo-1x12"` on an amp, or `{ "type": "cabinet", "ir": "yinse:cabinet/…" }` | `muser-yinse-cabinet` |
| `pedal` | `{ "type": "wah", "model": "yinse:pedal/cloudbeer/wah" }` | `muser-yinse-wah` |
| `pedal` | `{ "type": "spring_reverb", "model": "yinse:pedal/cloudbeer/spring-tank" }` | `muser-yinse-spring` |
| `pedal` | `{ "type": "rotary", "model": "yinse:pedal/cloudbeer/rotary-speaker" }` | `muser-yinse-rotary` |
| `pedal` | `{ "type": "distortion", "model": "yinse:pedal/cloudbeer/germanium-fuzz" }` | `muser-yinse-fuzz` |

What belongs here: an effect that is an algorithm in muser plus the numbers of one piece of gear. An effect that is only an algorithm with
knobs (delay, pitch shifter, graphic EQ, swell, feedback …) has nothing to put here and lives in muser alone.

```bash
muser yinse search amp                 # what is here
muser yinse install amp/freepats/clean # an amp brings its cabinet
muser yinse list                       # what is on this machine
```

A model that is not installed does not stop a render: muser plays its plain built-in amp, cabinet, wah sweep, spring tank or rotary speaker and prints a warning with the install command.

## An amp (`muser-yinse-amp`)

```json
{
  "format": "muser-yinse-amp", "version": 1, "name": "Lead",
  "stages": ["soft", "tanh", "tanh"],
  "drive_db": [12, 46],
  "bias": 0.08,
  "input": { "low_cut_hz": 110, "low_shelf_db": -8, "mid_push": [1000, 6] },
  "tone": { "mid": [700, 1], "presence": [3000, 3] },
  "voice": [[200, -3, 1.0], [500, 7, 0.8], [1300, -5, 1.0], [2700, 2, 0.8], [7500, -5, 0.7]],
  "cabinet": "yinse:cabinet/cloudbeer/stack-4x12"
}
```

- `stages`: the preamp's clipping stages in order, `soft` (soft clip) or `tanh`; 1 to 6.
- `drive_db`: how many dB the whole preamp pushes with the gain knob at 0 and at 10 (shared equally by the stages). Negative is headroom: a clean amp stays clean below noon.
- `bias`: DC offset into the first stage (asymmetry, even harmonics).
- `input`: before the preamp - a high-pass, a low shelf at 450 Hz (negative: lows given away so heavy drive does not turn to mud) and a mid peak `[Hz, dB]`. The tone circuit gives 80% of the shelf back.
- `tone`: the tone circuit at noon - the mid band `[Hz, dB]` the mid knob moves, and the presence band `[Hz, dB]` in the power amp. The knobs are 2 dB a step around these.
- `voice`: fixed bands after the preamp `[Hz, dB, Q]` that the knobs do not move: the amp's own character. This is where a fit to recordings goes.
- `cabinet`: the cabinet used when the project says `"cabinet": "auto"`. It must be in the same library.

Loudness is compensated by muser for every gain setting, so levels do not need to be matched here.

## A cabinet (`muser-yinse-cabinet`)

```json
{ "format": "muser-yinse-cabinet", "version": 1, "name": "Open 1x12 combo",
  "filters": [ { "shape": "highpass", "hz": 80, "q": 0.9 }, { "shape": "peak", "hz": 125, "q": 1.3, "gain_db": 6 },
               { "shape": "lowpass", "hz": 5500, "q": 0.8 }, { "shape": "lowpass", "hz": 5500, "q": 0.8 } ] }
```

A list of up to 16 filters applied in order: `highpass`, `lowpass`, `peak`, `low_shelf`, `high_shelf`. A few filters give the broad shape of a
speaker, not its fine peaks and dips; a measured response as a table is planned.

## A wah pedal (`muser-yinse-wah`)

```json
{ "format": "muser-yinse-wah", "version": 1, "name": "Classic wah", "low_hz": 400, "high_hz": 2200, "peak_db": 12 }
```

Where the peak is with the pedal at the heel and at the toe, and how far it stands above the signal.

## A spring reverb tank (`muser-yinse-spring`)

```json
{ "format": "muser-yinse-spring", "version": 1, "name": "Three-spring tank",
  "springs_ms": [37, 43, 51], "allpass": 0.6, "low_cut_hz": 120, "loop_tone_hz": 6100, "stereo_offset": 0.07 }
```

- `springs_ms`: one to six springs, the time of one round trip of each (10 - 150 ms). Springs of different lengths give a denser tail.
- `allpass` (0.3 - 0.8): the coefficient of the dispersion filters; higher smears a sharp attack into a longer chirp.
- `low_cut_hz`: the transducer passes nothing below this into the springs.
- `loop_tone_hz`: a lowpass the sound passes on every round trip; lower makes the tail go dark sooner.
- `stereo_offset` (0 - 0.3): how much longer the right channel's springs are; 0 is a mono tank.

How long it rings, the top of the tank and the amount of drip are knobs of the effect (`decay_seconds`, `tone_hz`, `drip`), not of the tank.

## A rotary speaker (`muser-yinse-rotary`)

```json
{ "format": "muser-yinse-rotary", "version": 1, "name": "Rotary speaker",
  "crossover_hz": 800, "horn_travel_ms": 0.3, "horn_depth_db": 7.96, "drum_depth_db": 4.44, "drum_ratio": 0.85 }
```

- `crossover_hz`: above it the horn, below it the drum.
- `horn_travel_ms`: how far the horn's mouth swings towards and away from the microphone, as sound travel time each way (0.3 ms is 10 cm): the depth of the pitch wobble.
- `horn_depth_db`, `drum_depth_db`: how much quieter each is when it faces away, with the effect's `depth` at 1.
- `drum_ratio`: the drum's speed as a fraction of the horn's.

## A fuzz pedal (`muser-yinse-fuzz`)

Used by `distortion` as `"model": "yinse:pedal/…"` (then its `mode` is not used; `drive_db`, `tone_hz`, `low_cut_hz`, `cabinet` and the loudness compensation stay the effect's). Needs muser with distortion models (claw-works/muser#5).

```json
{ "format": "muser-yinse-fuzz", "version": 1, "name": "Three-transistor germanium fuzz",
  "stages": [ { "curve": "tanh", "share": 0.25, "bias": 0.1 }, { "curve": "soft", "share": 0.35, "bias": 0.25 }, { "curve": "soft", "share": 0.4, "bias": 0.35 } ],
  "input": [ { "shape": "low_shelf", "hz": 220, "q": 0.7, "gain_db": -4 }, { "shape": "peak", "hz": 900, "q": 0.8, "gain_db": 3 } ],
  "between": [ { "shape": "highpass", "hz": 60, "q": 0.7 }, { "shape": "lowpass", "hz": 6000, "q": 0.7 } ] }
```

- `stages`: one to four clipping stages in a row (one per transistor). `curve` `soft` / `tanh` / `hard`; `share`: its part of the drive (together 1); `bias`: how far off-centre it works, as a fraction of its clipping level (asymmetric clipping, even harmonics). The bias is added after the drive, so quiet signals still pass: a fading note is not gated.
- `input`: filters before the first stage, after the effect's `low_cut_hz` high-pass (shapes as in a cabinet).
- `between`: filters between every two stages (coupling capacitors, the transistors' own top roll-off).

## meta.json

```json
{
  "name": "clean", "owner": "freepats", "zh": "清音音箱", "family": "amp",
  "description": "A clean combo amp: …",
  "measured": true,
  "basis": "Measured: the same takes of … recorded direct and through a clean amp, compared in third-octave bands; …",
  "source": { "title": "…", "url": "…", "author": "…", "license": "CC0-1.0" }
}
```

`measured` and `basis` are required: say plainly whether the numbers were fitted to recordings (and which, and how closely) or are the usual
figures for that kind of gear. `source.license` is the licence of the recordings a measured model was fitted to, or of the figures themselves.

## Adding one

Write the two files, run `uv run python scripts/index.py` (it checks them and rewrites `index.json`), try it with
`MUSER_YINSE_PATH=<this repo>` or `muser yinse install <file> --as amp/<you>/<name>`, and open a pull request.
