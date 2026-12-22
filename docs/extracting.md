# Extracting an instrument: recording and commands

English | [简体中文](extracting.zh-CN.md)

From recordings to an instrument you can play: what to record, how, which command, and how to tell whether it is good enough.
To make a whole set from an existing sample library, or when the result measures well but sounds wrong, see [Refining](refining.md).

- [Three kinds of instrument, three kinds of extraction](#three-kinds-of-instrument-three-kinds-of-extraction)
- [Struck and plucked](#struck-and-plucked)
- [Held: blown and bowed](#held-blown-and-bowed)
- [Percussion kits](#percussion-kits)
- [Checking: compare](#checking-compare)
- [Installing and playing](#installing-and-playing)

## Three kinds of instrument, three kinds of extraction

| Sound | Examples | Lives in | Command | What is extracted |
|---|---|---|---|---|
| Struck or plucked once, then rings away | piano, harp, pizzicato, xylophone, bells, timpani | `strike/`, `pluck/` | `muser yinse extract` | a table of partials per recording (frequency, decay, attack noise) |
| A long note the player keeps feeding | winds, reeds, organ, bowed strings | `blow/`, `bow/` | `muser yinse extract --held` | harmonics and noise per pitch and dynamic, plus attack, vibrato, unsteadiness |
| No pitches to cover, one piece per key | drum kit, gongs, Latin percussion | `kit/` | `muser yinse extract --kit` | resonances and band noise per piece, up to three velocity layers |

What all three need:

- **Dry and quiet**: close microphones, no reverb, no other string still ringing. A steady hum is removed; reverb ends up in the tail and the noise.
- **The same microphone position and gain for every note.** Do not normalise each file: the difference between soft and loud is the velocity response.
- **One note per file**, pitch and velocity in the file name. Stereo or mono (wav, flac, aiff, ogg, mp3).
- To go into this library the recordings' license must allow redistribution and derivatives (see [CONTRIBUTING](../CONTRIBUTING.md)). For your own machine that does not matter.

## Struck and plucked

### What to record

You do not need every key at every velocity: muser blends between neighbouring recorded pitches and velocities.
Record **a pitch every 3 semitones, 2 or 3 velocities each**.

- **Wide instruments whose timbre changes smoothly from key to key (piano)**: every 3 semitones, soft, medium and loud each (about 90 notes on 88 keys).
- **Few strings or bars (guzheng, yangqin, marimba)**: every string, every bar. Neighbouring strings do not change smoothly; recording beats blending.
- **Always record the lowest and the highest note**: outside the recorded range the nearest note is all there is.
- **Spread the velocities**: at least 3 dB between soft, medium and loud.
- **Other timbres** (muted, harmonics ...): a few pitches each. Tremolo, vibrato, a hand-damped note: one recording each.

How many is enough, measured on the library's grand piano (extracted from a subset, compared with all 90 recordings):

| Recorded | Recordings | Mean spectral difference | Mean level difference |
|---|---|---|---|
| every 3 semitones × 3 velocities | 90 | 2.66 dB | 1.2 dB |
| every 3 semitones × 2 velocities | 60 | 2.87 dB | 2.0 dB |
| every 3 semitones × 1 velocity | 30 | 3.10 dB | 3.8 dB |
| every 6 semitones × 3 velocities | 45 | 3.46 dB | 2.1 dB |
| every 12 semitones × 3 velocities | 24 | 3.83 dB | 2.1 dB |

How densely the pitches are recorded mostly decides how close the timbre is; how many velocities mostly decides whether the levels are right.

### How to record

- Strike or pluck once and let it ring out (the first 20 s are used); do not stop it by hand. It must ring at least 0.3 s after the attack.
- File names: pitch (`A4`, `Eb3`, `C#5` or a MIDI number), velocity (`v80` is 0-127, `v0.7`, `pp` ... `ff`). Without a pitch it is measured;
  without a velocity the files of one pitch are ordered by loudness.
- Articulations go in the name: `mute`, `harmonic`, `back`, `pluck`, `staccato`, `rim`, `soft`, `hard`, or any name as `art-<name>`, each a timbre of its own;
  `tremolo`, `vibrato` and `damp` are gestures: they are only measured, never used as sounds.

```text
A4_v80.wav  A4_v80_mute.wav  D5_tremolo.wav  A4_vibrato.wav  E4_damp.wav  A3_art-fanzhu_v90.wav
```

### Commands

```bash
muser yinse extract ~/recordings/piano -o grand-piano.yinse.json --name "Grand Piano"
muser yinse compare --between grand-piano.yinse.json ~/recordings/piano
```

| Option | What for |
|---|---|
| `--release 0.2` | Instruments whose notes stop when they end (bass guitar): seconds a released note takes to die. Without it notes ring on (harp, bells) |
| `--split` | The input is one long take (notes played one after another); muser cuts it |
| `--notes-dir <dir>` | With `--split` or `--from`: keep the cut (played) single notes |
| `--from sfz:<file>` | Instead of recordings, let muser play an instrument it can play (SFZ, plugin, built-in) and extract from that; with `--pitches 21-108/3`, `--velocities 0.3,0.6,0.9`, `--hold 6` |

After extracting, every recording is played on the result and checked: a note that came out too loud or soft is corrected, and one that rings
much longer than its recording (very short sounds: dead notes, staccato) is shortened.

A **`--split`** take must be a sampling session, not a piece of music: one note at a time, each left to ring out, quiet in between; clear pitches between C1 and E7.
A note is used when the one before it has fallen 20 dB below it and it rings at least 0.5 s before the next. In two solo performances tried, about one note in a hundred passed.
The cut notes are in `--notes-dir`: listen to a few, delete or rename the wrong ones, add `_mute`, `_v40` and so on, then extract from that folder without `--split`.

### Not there

The first milliseconds of very high notes come out soft; no key-release sounds, no sympathetic resonance of the whole instrument under the pedal; a bend changes pitch, not timbre.

## Held: blown and bowed

### What to record

- One long note per file, **2 s or more** (3-4 s is better; the first four seconds are measured). Every two or three semitones (every semitone is best), two or three dynamics each.
- Keep each note's **natural beginning and end**: how fast it speaks, how much louder the attack is, the timbre of the first half second and how fast it stops are measured from them.
- With or without vibrato. Notes with vibrato are straightened before they are measured, and the vibrato found (depth, rate) becomes the instrument's default; it counts when most recordings have it.
- File names: `A2_p.wav`, `A2_f.wav`, `C4_v100.wav`, `60_v0.75.wav`.

### Commands

```bash
muser yinse extract --held ~/recordings/my-sax -o my-sax.yinse.json --name "My sax"
muser yinse compare my-sax.yinse.json ~/recordings/my-sax
```

| Option | What for | Example |
|---|---|---|
| (default) | A solo wind: one note at a time, overlapping notes are slurred (no new attack) | flute, saxophone, trumpet |
| `--poly` | Every note is attacked anew, overlapping notes sound together | organ; **solo bowed strings** (a bow stroke per note) |
| `--ensemble 4` | The recordings are a section in unison: every note is played by four voices slightly apart in pitch (as far as measured) | violin section |
| `--strokes <dir>` | Spiccato, staccato: the timbre still comes from the long notes; the attack, the length of a stroke and its decay come from the short recordings in this folder; every note of the instrument is one stroke | `violins-spiccato` |
| `--tremolo` | The recordings are tremolo (the bow going back and forth): strokes per second, how deep and how uneven are measured; every note is played that way | `violin-tremolo` |
| `--vibrato 12,5.5,0.2` | Set the default vibrato (cents, Hz, delay in seconds) instead of the measured one | long notes recorded straight for an instrument that usually vibrates |
| `--glide 0.05` | How fast a slur reaches the next pitch (time constant, seconds); default 0.005 | |
| `--from` + `--layers` | Let muser play an SFZ library; for libraries whose dynamics are a controller, list the layers | below |

```bash
muser yinse extract --held --from "sfz:/path/Programs/2-solo-poly.sfz" --pitches 37-68 --hold 3 \
  --layers '[{"at": 0.24, "params": {"cc": {"1": 30}}}, {"at": 1.0, "params": {"cc": {"1": 127}}}]' \
  --notes-dir /tmp/notes -o bear-sax.yinse.json
```

### What the instrument has

Per pitch and dynamic: the size and phase of every harmonic, band noise, the timbre of the first half second, the burst at the start of a note
(breath, a reed's croak before it settles, the scratch of the bow: the extra energy between the harmonics), how the harmonics are split between left and right
(stereo recordings), how the harmonics move with the vibrato. Per instrument: the attack time and the level over the first two seconds, the release, the default vibrato,
the slow unsteadiness, and whether the noise is steady or comes once per period.

Techniques, written on the notes: `slide` (glide within a slur), `trill` / `half_trill` (one note, only the pitch moves), `tremolo` or `flutter`
(a tremolo on bowed instruments, flutter tongue on winds), `scoop` / `fall` / `bend`, `accent`, harmonics (`"technique": "harmonic"`, the note is the sounding pitch); parameters `dynamics` (swells within a note), `vibrato_depth`,
`solo` (0 lets a solo instrument play chords) and more: `muser instruments yinse:<name>` lists them.

### Not there

Articulations that were not recorded (harmonics, mutes); note transitions are a rule, not measured; cymbal-like sustained noise.

## Percussion kits

Hit each piece on its own, one hit per file, left to ring out (six seconds or more for a cymbal); three to five velocities per piece, the same microphones and gain.
The softest, the loudest and a middle hit become velocity layers (each its own timbre); the levels of all hits set how loud the layers are. More velocities help more than repeats.

File names: `<piece>_v<velocity>.wav` (`kick_v100.wav`, `snare_v60.wav`, `open_hat_mf.wav`). GM piece names carry their key
(kick, snare, side_stick, clap, closed_hat, pedal_hat, open_hat, tom_low, tom_mid, tom_high, crash, ride, ride_bell, tambourine, cowbell ...);
for others put the key first (`49_big_gong_ff.wav`) or add a `kit.json` to the folder:

```json
{ "name": "My kit", "pieces": { "big_gong": { "key": 49, "zh": "大锣", "chokes": [49] } } }
```

```bash
muser yinse extract --kit ~/recordings/my-kit -o my-kit.yinse.json --name "My kit"
muser yinse compare my-kit.yinse.json ~/recordings/my-kit
```

`--fallback drums.acoustic`: keys the kit lacks are played by a built-in kit. `--from sfz:… --keys 35-84 --velocities 0.2,0.6,0.95 --hold 6`: let muser hit an SFZ kit.
Mind that `--from` plays short notes and the sampler fades the sound after the key is released: **pieces that ring long (cymbals, gongs) must be extracted from the sample files**, or they last one second.

Drums and short percussion come out close (1-3 dB). Open hi-hats, crashes, chinas and splashes (by name; `"shimmer": true / false` for a piece in `kit.json` decides otherwise) are measured band by band and follow the recording's level from moment to moment, 2-6 dB off; rides and gongs are a few dozen resonances plus band noise, 4-9 dB off.
Sounds that are not one hit (rolls, shakes, scrapes, crescendos, bowed) cannot be done: leave them to `--fallback`, or play them as repeated hits.

## Checking: compare

```bash
muser yinse compare [--between] <instrument.yinse.json> <folder of recordings>
```

Plays every recording's pitch and velocity on the extracted instrument and compares:

- **spectral**: third-octave bands, 20 ms frames, the mean difference with the loudness matched. 2-3 dB is close for struck and plucked sounds, 1.5-4 dB for held ones;
  tremolo and sections, which fluctuate at random anyway, read higher (5-6 dB): frames that do not line up are not the same as not sounding alike.
- **level**: how much louder the instrument plays than the recording. A layer several dB off is a missing layer, or takes that were too close in loudness.
- **between** (struck and plucked): each recorded pitch is taken out, blended from its neighbours and compared. Much higher than the spectral figure means too few pitches.

These numbers say how far off it is on average. An instrument can measure well and sound wrong in many ways; where to look next is in [Refining](refining.md).

## Installing and playing

```bash
muser yinse install my-sax.yinse.json --as blow/me/my-sax     # into this machine's library
```

```json
{ "instrument": "yinse:blow/me/my-sax" }
```

A file path works too: `"yinse:/path/my-sax.yinse.json"`. To put it into this library, see [CONTRIBUTING](../CONTRIBUTING.md).
