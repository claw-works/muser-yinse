# Adding an instrument

English | [简体中文](CONTRIBUTING.zh-CN.md)

The example below is the grand piano in this repository (`instruments/strike/grand-piano/`).
How many notes to record and how to check it is enough: [docs/sampling.md](docs/sampling.md).

1. **Check the license.** The recordings must allow redistribution and derivatives (see the README). The Salamander Grand
   Piano is CC BY 3.0, so it can go in with credit to Alexander Holm.

2. **Extract.** From an SFZ library, let muser play the notes itself (it also measures the dampers):

   ```bash
   mkdir -p instruments/strike/grand-piano
   muser yinse extract --from "sfz:/path/SalamanderGrandPiano-V3+20200602.sfz" \
     --pitches 21-108/3 --velocities 0.3,0.6,0.9 --hold 6 --notes-dir /tmp/piano-notes \
     -o instruments/strike/grand-piano/grand-piano.yinse.json --name "Grand Piano (Salamander, Yamaha C5)"
   muser yinse compare --between instruments/strike/grand-piano/grand-piano.yinse.json /tmp/piano-notes
   ```

   From recordings instead, one command turns a folder into the instrument. What the recordings need:

   - One note per file (wav, flac, aiff, ogg, mp3), one strike or pluck only. Silence before the note is fine; it must
     ring for at least 0.3 s after the attack, and one file that cannot be measured stops the whole extraction.
   - Let every note ring until it has died away (up to 20 s are used). Cut off early, the decay is a guess.
   - Dry and quiet: close microphone, no reverb, no other strings left ringing from the note before. A steady hum is left
     out; reverb ends up in the decays.
   - A pitch every 3-5 semitones over the range you want to play (every string or bar is better: check with `--between`),
     and 2-3 velocities per pitch. Stereo or mono; keep the microphones and the gain the same for all notes, and do not
     normalize the files one by one: the level differences between soft and loud are the velocity response.
   - Names carry the pitch (`A4`, `Eb3`, `C#5`, or a MIDI number), the velocity (`v80` on 0-127, `v0.7`, `pp` … `ff`) and
     the articulation. No pitch in the name: it is measured. No velocity: the files of one pitch are ordered soft to loud.
   - Optional: `mute`, `harmonic`, `back`, `pluck`, `staccato`, `rim`, `soft`, `hard` or `art-<name>` for other sounds
     (a few pitches each), and one recording each of a `tremolo`, a note with `vibrato`, a note stopped by hand (`damp`).

   ```text
   A4_v80.wav  A4_v80_mute.wav  D5_tremolo.wav  A4_vibrato.wav  E4_damp.wav  A3_art-fanzhu_v90.wav
   ```

   ```bash
   muser yinse extract ~/recordings/piano -o instruments/strike/grand-piano/grand-piano.yinse.json --name "…"
   muser yinse compare --between instruments/strike/grand-piano/grand-piano.yinse.json ~/recordings/piano
   ```

   Or record the whole session as **one take** and let muser cut it (`--split`):

   ```bash
   muser yinse extract take.wav --split --notes-dir take-notes -o instruments/pluck/guzheng/guzheng.yinse.json --name "…"
   muser yinse compare --between instruments/pluck/guzheng/guzheng.yinse.json take-notes
   ```

   What the take needs:

   - A sampling take, not a piece of music: one note at a time, one after another, any order. No chords, nothing played
     over a note that is still ringing.
   - Let each note ring until it has died away before the next, and do not stop the strings by hand. A note is used only
     when the one before it has fallen 20 dB below it and it rings at least 0.5 s before the next.
   - A clear pitch between C1 and E7 (it is measured). Bells, bars and drums need one file per note, named.
   - For velocities play each pitch soft, medium and loud, at least 3 dB apart (takes within 3 dB count as one).
   - Quiet between the notes (a cough is taken for a note and cuts the one before it short); a steady hum is fine.
   - Same microphones and gain throughout; several takes can be given at once.

   muser prints every note it found and whether it was used or why not. `--notes-dir` keeps the cut notes, named by
   pitch: listen to a few, delete or rename what is wrong, add `_mute` / `_v40` or gesture recordings, and run
   `extract` on that folder (without `--split`) to rebuild.

   `compare` prints, per recording, the spectral difference (2-3 dB is close), the level difference and the decays; with
   `--between`, also how far off the pitches you did not record are. To use it only on your own machine, stop here:
   `muser yinse install <file> --as strike/my-piano`, then `"instrument": "yinse:strike/my-piano"`.

3. **meta.json** next to it (fields in the README); put the source, author, SPDX license and the mean spectral difference
   from `compare` (`compare_db`, its last line) in it. See [instruments/strike/grand-piano/meta.json](instruments/strike/grand-piano/meta.json).

4. **README.md** in the instrument's folder: credit for the recordings, how to play it, what was not extracted.

5. **Listen**: play a phrase with it in muser (`MUSER_YINSE_PATH=<this repository>`, `"instrument": "yinse:strike/grand-piano"`).

6. `uv run python scripts/index.py` checks every `meta.json` and regenerates `index.json`; then open a pull request.

## Adding a percussion kit

A kit goes in `instruments/kit/<owner>/<name>/` (the owner is you or your organisation: one folder for everything you add) and is played as `yinse:kit/<owner>/<name>`. It is extracted from single hits:

- Every piece struck alone, one hit per file, left to ring out; three to five velocities per piece, all with the same
  microphones and gain. The softest, the loudest and the middle one become velocity layers (each its own timbre); the levels
  of all of them place the loudness in between. Dry and quiet, like any other
  instrument here.
- File names: `<piece>_v<velocity>.wav` (`kick_v100.wav`, `snare_v60.wav`, `open_hat_mf.wav`). A GM piece name gives the
  key (kick, snare, side_stick, clap, closed_hat, pedal_hat, open_hat, tom_low, tom_mid, tom_high, crash, ride, ride_bell,
  tambourine, cowbell ...); for anything else start the name with the key (`49_big_gong_ff.wav`) or list it in a `kit.json`
  in the folder: `{ "name": "My kit", "pieces": { "big_gong": { "key": 49, "zh": "大锣", "chokes": [49] } } }`.

```bash
muser yinse extract --kit ~/recordings/my-kit -o instruments/kit/<you>/my-kit/my-kit.yinse.json --name "My kit"
muser yinse compare instruments/kit/<you>/my-kit/my-kit.yinse.json ~/recordings/my-kit
```

From an SFZ drum library with a suitable license, muser plays the hits itself (this is how `kit/virtuosity/drums` was made):

```bash
muser yinse extract --kit --from "sfz:/path/Programs/02-full-kit.sfz" --keys 35-84 \
  --velocities 0.2,0.4,0.6,0.8,0.95 --hold 6 --fallback drums.acoustic --notes-dir /tmp/hits \
  -o instruments/kit/virtuosity/drums/drums.yinse.json
muser yinse compare instruments/kit/virtuosity/drums/drums.yinse.json /tmp/hits
```

Drums and short percussion come out close (1-3 dB on `compare`); cymbals are band noise around a few dozen resonances
(5-7 dB; noise-like sounds cannot score much lower on this measure). Rattles and sustained sounds (vibraslap, guiro,
whistles, rolls) do not suit: leave them out and give the kit a `--fallback`. A kit can also be fitted by hand and saved
in the same format (pieces with several parts, their own velocity curves, EQ, a kit compressor): `kit/cloudbeer/acoustic-drums` and
`kit/cloudbeer/jingju-luogu` are.

Write `meta.json` as for any instrument (`"family": "kit"`, `"owner": "<owner>"`); `scripts/index.py` writes the kit's README.md (the table of
pieces, from the `about` fields in the kit file) unless you wrote one yourself.

## Adding a held instrument (blown or bowed)

Winds, reeds, organs and bowed strings go in `instruments/blow/<owner>/<name>/` or `instruments/bow/<owner>/<name>/`. They are
extracted from long notes:

- One note per file, held 2 s or more (3 s is better), as steady as you can, without vibrato; every 2-3 semitones over the
  range (every semitone is best: the body's resonances change the timbre from note to note), each at two or three dynamics
  with the same microphone and gain. Dry.
- File names: pitch and dynamic, `A2_p.wav`, `A2_f.wav`, `C4_v100.wav` (`pp` ... `ff`, or `v0`-`v127`).
- Leave the natural start and end of each note in the file: how fast a note speaks, how much louder its first moment is
  and how fast it stops are measured from them.

```bash
muser yinse extract --held ~/recordings/my-sax -o instruments/blow/<you>/my-sax/my-sax.yinse.json --name "My sax"
muser yinse compare instruments/blow/<you>/my-sax/my-sax.yinse.json ~/recordings/my-sax
```

From an SFZ library muser plays the notes itself. When the library's dynamics are a controller instead of velocity, name
the layers (this is how `blow/karoryfer/bear-sax` was made):

```bash
muser yinse extract --held --from "sfz:/path/Programs/2-solo-poly.sfz" --pitches 37-68 --hold 3 \
  --layers '[{"at": 0.24, "params": {"cc": {"1": 30}}}, {"at": 1.0, "params": {"cc": {"1": 127}}}]' \
  --notes-dir /tmp/notes -o instruments/blow/karoryfer/bear-sax/bear-sax.yinse.json
```

`--poly` for instruments that play chords (organ, ensembles; the default is a solo instrument whose overlapping notes are
slurred), `--glide 0.05` for strings (how fast a slur reaches the next pitch; winds change at once). The held part comes out
within 1-2 dB of the recordings. Not measured yet: slurs and note transitions (a rule), vibrato's change of timbre, and
other articulations (staccato, flutter, harmonics) - only the sustained tone.
