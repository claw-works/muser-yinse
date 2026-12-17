# Adding an instrument

English | [简体中文](CONTRIBUTING.zh-CN.md)

How to record and extract: [docs/extracting.md](docs/extracting.md). Making a whole set from a sample library, and refining an extraction that sounds wrong:
[docs/refining.md](docs/refining.md). This page is only about what it takes to put a finished instrument into this library.

## What can go in

- **The recordings' license must allow redistribution and derivatives**: CC0, CC-BY, CC-BY-SA, public domain, another free license that allows changed versions to be redistributed (MIT / Apache, GPL, Artistic 2.0), or your own recordings. An instrument is data derived from the
  recordings: commercial libraries (Kontakt and the like), even free ones, and non-commercial licenses (CC BY-NC) cannot be extracted into this repository.
- For CC-BY / CC-BY-SA recordings, credit them in `meta.json` and the README; an instrument from CC-BY-SA recordings is CC-BY-SA too.
- Every instrument folder has a `LICENSE.txt` (source, author, license, what it asks, suggested credit). `scripts/index.py` writes it from `meta.json`;
  write it yourself only when the source's terms must be included in full (GPL), and then leave out the generated-file mark on its first line.
- No audio (`.gitignore` blocks the usual formats). Intermediate notes and working logs go under `local/`, which is not committed.

## Steps

1. **The right place**: `instruments/<family>/<owner>/<name>/<name>.yinse.json`.
   The family is `strike`, `pluck`, `blow`, `bow` or `kit`; the owner is the source of the recordings or you (a person or an organisation): everything you add goes in that one folder.
   Articulations of one instrument are instruments of their own, the name carries the suffix: `violin`, `violin-spiccato`, `violin-tremolo`, `violin-pizz`.

2. **Extract**, keep the recordings and compare:

   ```bash
   muser yinse extract [--held | --kit] <recordings> -o instruments/<family>/<owner>/<name>/<name>.yinse.json --name "…"
   muser yinse compare instruments/<family>/<owner>/<name>/<name>.yinse.json <recordings>
   ```

3. **meta.json** beside it:

   ```json
   {
     "name": "grand-piano",
     "owner": "…",
     "zh": "三角钢琴",
     "family": "strike",
     "description": "Yamaha C5 grand piano, two AKG C414 in AB about 12 cm above the strings; dampers",
     "source": {
       "title": "Salamander Grand Piano V3 (FreePats SFZ+FLAC 20200602)",
       "url": "https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html",
       "author": "Alexander Holm",
       "license": "CC-BY-3.0"
     },
     "extracted": {
       "muser": "0.6.1", "date": "2026-11-20", "recordings": 90, "compare_db": 2.66, "table_version": 2,
       "command": "muser yinse extract --from sfz:… --pitches 21-108/3 …",
       "notes": "what was not extracted, how the levels were set, what was a judgement"
     }
   }
   ```

   - `source.license` is an [SPDX](https://spdx.org/licenses/) identifier.
   - `compare_db` is the mean spectral difference on the last line of `muser yinse compare`.
   - `command` must let someone else redo it: when one command is not enough, write a script (under `scripts/`) and give the way to run it.
   - `notes` says **what was not measured**: the distance between layers you chose, articulations left out, where it is known not to be close.

4. **README.md** (optional) in the instrument's folder: credits, how to play it, what was not extracted. A kit's README (key, name and velocity layers of every piece)
   is written by `scripts/index.py` unless you wrote one.

5. **Audition**: with `MUSER_YINSE_PATH=<this repository>`, write a short piece with it; if you have the samples, listen against them
   ([how](docs/refining.md#listening-against-the-sampler)).

6. `python3 scripts/index.py` checks every `meta.json` and rebuilds `index.json`; add the instrument to the README table and open a pull request.

## Percussion kits

Placed and described like any instrument (`"family": "kit"`). A kit can also be fitted by hand in the same format (several parts per piece, each with its own
velocity curves, EQ, a compressor for the kit): `kit/cloudbeer/acoustic-drums` and `kit/cloudbeer/jingju-luogu` are.

## A whole set from a sample library

`scripts/vsco.py` is the example (`scripts/cello.py` is a short one for a library without velocity tracking): it reads the SFZ files, takes the samples, extracts by articulation, writes meta.json and runs index.py: one command rebuilds the 50 VSCO instruments.
For another library write a `scripts/<library>.py` after it; the method is in [docs/refining.md](docs/refining.md).

## Effect models (amps, cabinets, pedals)

They go in `effects/<kind>/<owner>/<name>/`; the formats and what `meta.json` must say are in [docs/effects.md](docs/effects.md).
One rule instruments do not have: `meta.json` must say `measured` (whether the numbers were fitted to recordings) and `basis` (what against and how closely, or that they are the usual figures). Unmeasured ones are accepted, but must say so.

## Sounds kept in your own repository

Big packs and personal sounds need not live here. Lay your repository out like this one (`instruments/<family>/<owner>/<name>/`, `wavetables/<owner>/<name>/`),
copy `scripts/index.py` and run it so that the repository has its own `index.json`. Anyone can then install from it:
`muser yinse install synth/<owner>/<name> --repo <you>/<repository>`.

To have it found without `--repo`, open a pull request that registers it here: `uv run python scripts/register.py <you>/<repository>` (adds its entries to
`registry.json`), then `uv run python scripts/index.py`. The same licence rules apply, names must be `yinse:<family>/<owner>/<name>`, and a name already
used here cannot be registered. The files stay in your repository; this one only lists them.
