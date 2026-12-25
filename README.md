# muser-yinse

English | [简体中文](README.zh-CN.md)

The sound library of [muser](https://github.com/claw-works/muser): instruments extracted from recordings, and the data of amps, cabinets and pedals (`*.yinse.json`). An instrument is only measured numbers:
tables of partials for struck and plucked sounds (frequency, decay, attack noise); harmonics, noise, attack and vibrato per pitch and dynamic for blown and bowed ones;
resonances and band noise per piece for percussion. No audio: ten to a few hundred KB.

| To | Read |
|---|---|
| use the amps, cabinets and pedals here | [Effect models](#effect-models); formats in [docs/effects.md](docs/effects.md) |
| use the instruments here | [Use](#use) and [Instruments](#instruments) below |
| make an instrument from your own recordings | [docs/extracting.md](docs/extracting.md): what to record, how, the commands, how to check |
| make a whole set from a sample library, or fix an extraction that sounds wrong | [docs/refining.md](docs/refining.md) |
| put an instrument into this library | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Use

```bash
muser yinse search                       # what is here
muser yinse install strike/grand-piano   # install one into this machine's yinse library
```

Or the whole library: `git clone` this repository and put it on `MUSER_YINSE_PATH` (several libraries with the path separator).

```json
{ "instrument": "yinse:strike/grand-piano" }
```

`yinse:<family>/<name>` looks for `instruments/<family>/<name>/<name>.yinse.json` in every library on `MUSER_YINSE_PATH`;
a file path works too. `muser instruments yinse:strike/grand-piano` shows its range and articulations.

## Instruments

| spec | instrument | range | source · license |
|---|---|---|---|
| `yinse:strike/grand-piano` | [Grand piano](instruments/strike/grand-piano/) (Yamaha C5, dampers) | A0-C8 | Salamander Grand Piano by Alexander Holm · CC BY 3.0 |
| `yinse:strike/meta/upright-piano` | [Upright piano](instruments/strike/meta/upright-piano/), all 88 keys, four dynamics, stereo | A0-C8 | Meta Piano (Meta Open Sound) · CC0 |
| `yinse:blow/commons/soprano-sheng` | [Sheng 笙](instruments/blow/commons/soprano-sheng/) (36-reed soprano): the Chinese mouth organ, plays chords | G3-F#6 | S099001 on Wikimedia Commons · CC0 |
| `yinse:blow/ixox/flute` | [Concert flute](instruments/blow/ixox/flute/): long notes, three dynamic layers, slurs | C4-A6 | Ixox Flute by Xavier Hosxe · CC BY 4.0 |
| `yinse:blow/karoryfer/bear-sax` | [Baritone saxophone](instruments/blow/karoryfer/bear-sax/) (1926 Conn): long notes, two dynamic layers, slurs | C#2-G#4 | Bear Sax by Karoryfer Samples · CC0 |
| `yinse:blow/mtg/soprano-sax` · `alto-sax` · `tenor-sax` · `baritone-sax` | [Soprano](instruments/blow/mtg/soprano-sax/), [alto](instruments/blow/mtg/alto-sax/), [tenor](instruments/blow/mtg/tenor-sax/) and [baritone](instruments/blow/mtg/baritone-sax/) saxophone: long notes, two dynamic layers (baritone three), slurs | G#3-E6 · C#3-A5 · G#2-E5 · C2-A4 | MTG Solo Saxophones (MTG-UPF, SFZ by kinwie) · CC BY 4.0 |
| `yinse:blow/karoryfer/weresax` | [Alto saxophone](instruments/blow/karoryfer/weresax/): long notes, two dynamic layers, slurs | C#3-G#5 | Weresax by Karoryfer Samples · CC0 |
| `yinse:blow/karoryfer/war-tuba` | [Tuba](instruments/blow/karoryfer/war-tuba/): long notes, one dynamic layer, slurs | F1-G3 | War Tuba by Karoryfer Samples · CC0 |
| `yinse:bow/karoryfer/cello` · `cello-staccato` | [Cello](instruments/bow/karoryfer/cello/), bowed: long notes, four dynamic layers, vibrato; [staccato](instruments/bow/karoryfer/cello-staccato/) (every note one short stroke) | C2-C6 | Karoryfer x bigcat cello · CC0 |
| `yinse:bow/karoryfer/meatbass` | [Double bass](instruments/bow/karoryfer/meatbass/), bowed: long notes, five dynamic layers | A0-A4 | Meatbass by Karoryfer Samples · CC0 |
| `yinse:pluck/karoryfer/cello-pizz` · `meatbass-pizz` | [Cello](instruments/pluck/karoryfer/cello-pizz/) and [double bass](instruments/pluck/karoryfer/meatbass-pizz/) pizzicato | C2-C5 · A0-C4 | Karoryfer x bigcat cello, Meatbass · CC0 |
| `yinse:pluck/karoryfer/darkblack-bass` · `babyblue-bass` | Bass guitars: [fingers](instruments/pluck/karoryfer/darkblack-bass/) (four velocities; ghost notes, staccato, behind the bridge) and [pick](instruments/pluck/karoryfer/babyblue-bass/) (two), at sounding pitch | B0-D#4 | Black And Blue Basses by Karoryfer Samples · CC0 |
| `yinse:pluck/freepats/electric-guitar-di` · `yinse:pluck/karoryfer/emily-guitar-di` | Electric guitars recorded direct, for an amp after them (muser's `amp` effect): [Fender-style, bridge pickup](instruments/pluck/freepats/electric-guitar-di/) (a soft and a normal stroke) and [Epiphone with flatwounds, both pickups](instruments/pluck/karoryfer/emily-guitar-di/) (four dynamics). Palm mute, dead notes and harmonics are computed by muser | C2-C#6 · C#2-D6 | FreePats Electric Guitar FSBS (direct) · Karoryfer Emilyguitar · CC0 |
| `yinse:pluck/freepats/classical-guitar` | [Classical guitar](instruments/pluck/freepats/classical-guitar/), nylon strings, one dynamic | E2-C6 | FreePats Spanish classical guitar · CC0 |
| `yinse:pluck/meta/nylon-guitar` | [Classical guitar](instruments/pluck/meta/nylon-guitar/), nylon strings, stereo; soft notes fingerstyle, louder ones picked | E2-B5 | Meta Nylon Guitar (Meta Open Sound) · CC0 |
| `yinse:pluck/meta/steel-guitar` | [Steel-string acoustic guitar](instruments/pluck/meta/steel-guitar/), stereo, three dynamics | E2-C6 | Meta Steel Guitar (Meta Open Sound) · CC0 |
| `yinse:pluck/freepats/steel-string-guitar` | [Steel-string acoustic guitar](instruments/pluck/freepats/steel-string-guitar/) (a Seagull), mono, two dynamics on part of the notes | E2-C6 | FreePats FSS Steel-String Guitar (FlameStudios) · GPL-3.0-or-later with the FreePats exception: music made with it is not covered by the GPL |
| `yinse:pluck/itsclipping/guitar-banjo` | [Guitar banjo](instruments/pluck/itsclipping/guitar-banjo/) (an SX six-string banjo: banjo head and body, guitar strings and tuning), one dynamic; recorded sharp, retuned per note | D#2-B4 | ganjo by itsclipping (sfzinstruments) · CC0 |
| `yinse:pluck/flamestudios/kay-banjo` | [Five-string banjo](instruments/pluck/flamestudios/kay-banjo/) (a Kay, open G), two dynamics; notes stop when released | D3-C6 | FlameStudios Kay 5-String Banjo (sfzinstruments) · GPL-3.0-or-later, **no exception**: music made with it may be bound by the GPL, see its `LICENSE.txt` |
| `yinse:blow/cloudbeer/bangdi` · `qudi` · `xiao` | [Bangdi 梆笛](instruments/blow/cloudbeer/bangdi/), [qudi 曲笛](instruments/blow/cloudbeer/qudi/), [xiao 洞箫](instruments/blow/cloudbeer/xiao/): long notes, three dynamic layers, slurs, vibrato | G4-C7 · E4-G6 · G3-D6 | muser's built-in models, played by muser · CC0 |
| `yinse:blow/cloudbeer/cornet` | [Cornet 短号](instruments/blow/cloudbeer/cornet/): rounder and darker than a trumpet; fitted by hand from a recorded performance (harmonics and vibrato measured, the rest from the VSCO trumpet), one dynamic, no breath noise | G3-A#5 | fitted by hand · CC0 |
| `yinse:kit/muldjord/rock-kit` | [MuldjordKit](instruments/kit/muldjord/rock-kit/): rock and metal kit, two kicks, china, 17 pieces, three dynamics | keys 35-59 | MuldjordKit 3 (DrumGizmo.org) · CC BY 4.0 |
| `yinse:kit/tchackpoum/tchimera` | [Tchimera Drum Kit](instruments/kit/tchackpoum/tchimera/): rock / pop kit, 20 pieces, three dynamics; its own key map (see its page) | keys 23-59 | Tchimera Drum Kit, samples by Vincent Sermone · CC BY-SA 4.0 (music made with it: no credit needed) |
| `yinse:kit/virtuosity/drums` | [Virtuosity Drums](instruments/kit/virtuosity/drums/): jazz kit and GM percussion, 41 pieces, extracted automatically | keys 35-83 | Virtuosity Drums by Versilian Studios / Karoryfer Samples · CC0 |
| `yinse:kit/cloudbeer/acoustic-drums` | [Acoustic drum kit](instruments/kit/cloudbeer/acoustic-drums/), fitted by hand (muser's built-in `yinse.strike.drums` up to 0.6.0) | keys 35-59 | a sampled funk kit, Virtuosity Drums, VCSL · Apache-2.0 |
| `yinse:kit/cloudbeer/jingju-luogu` | [Peking-opera percussion 京剧锣鼓](instruments/kit/cloudbeer/jingju-luogu/), fitted by hand (muser's built-in `yinse.strike.luogu` up to 0.6.0) | keys 36-81 | opera and drum recordings · Apache-2.0 |

### VSCO 2 Community Edition orchestra

50 instruments extracted from [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) by Versilian Studios (CC0), all under the owner `vsco`, made by one command, [`scripts/vsco.py`](scripts/vsco.py):

- **Strings, bowed (sections are four voices per note; `-spiccato` and `-tremolo` are instruments of their own)** (`yinse:bow/vsco/…`): [`cellos`](instruments/bow/vsco/cellos/), [`cellos-spiccato`](instruments/bow/vsco/cellos-spiccato/), [`cellos-tremolo`](instruments/bow/vsco/cellos-tremolo/), [`contrabass`](instruments/bow/vsco/contrabass/), [`contrabass-spiccato`](instruments/bow/vsco/contrabass-spiccato/), [`contrabass-tremolo`](instruments/bow/vsco/contrabass-tremolo/), [`contrabass-vib`](instruments/bow/vsco/contrabass-vib/), [`violas`](instruments/bow/vsco/violas/), [`violas-spiccato`](instruments/bow/vsco/violas-spiccato/), [`violas-tremolo`](instruments/bow/vsco/violas-tremolo/), [`violin`](instruments/bow/vsco/violin/), [`violin-spiccato`](instruments/bow/vsco/violin-spiccato/), [`violin-tremolo`](instruments/bow/vsco/violin-tremolo/), [`violins`](instruments/bow/vsco/violins/), [`violins-spiccato`](instruments/bow/vsco/violins-spiccato/), [`violins-tremolo`](instruments/bow/vsco/violins-tremolo/)
- **Woodwinds, brass, organ** (`yinse:blow/vsco/…`): [`bassoon`](instruments/blow/vsco/bassoon/), [`bassoon-vib`](instruments/blow/vsco/bassoon-vib/), [`clarinet`](instruments/blow/vsco/clarinet/), [`flute`](instruments/blow/vsco/flute/), [`flute-exp`](instruments/blow/vsco/flute-exp/), [`flute-vib`](instruments/blow/vsco/flute-vib/), [`horn`](instruments/blow/vsco/horn/), [`horn-mute`](instruments/blow/vsco/horn-mute/), [`oboe`](instruments/blow/vsco/oboe/), [`oboe-vib`](instruments/blow/vsco/oboe-vib/), [`organ-loud`](instruments/blow/vsco/organ-loud/), [`organ-loud-pedal`](instruments/blow/vsco/organ-loud-pedal/), [`organ-quiet`](instruments/blow/vsco/organ-quiet/), [`organ-quiet-pedal`](instruments/blow/vsco/organ-quiet-pedal/), [`piccolo`](instruments/blow/vsco/piccolo/), [`trombone`](instruments/blow/vsco/trombone/), [`trombone-vib`](instruments/blow/vsco/trombone-vib/), [`trumpet`](instruments/blow/vsco/trumpet/), [`trumpet-harmon`](instruments/blow/vsco/trumpet-harmon/), [`trumpet-straight`](instruments/blow/vsco/trumpet-straight/), [`trumpet-vib`](instruments/blow/vsco/trumpet-vib/), [`tuba`](instruments/blow/vsco/tuba/)
- **Harp and pizzicato** (`yinse:pluck/vsco/…`): [`cellos-pizz`](instruments/pluck/vsco/cellos-pizz/), [`contrabass-pizz`](instruments/pluck/vsco/contrabass-pizz/), [`harp`](instruments/pluck/vsco/harp/), [`violas-pizz`](instruments/pluck/vsco/violas-pizz/), [`violin-pizz`](instruments/pluck/vsco/violin-pizz/), [`violins-pizz`](instruments/pluck/vsco/violins-pizz/)
- **Mallets and timpani** (`yinse:strike/vsco/…`): [`glockenspiel`](instruments/strike/vsco/glockenspiel/), [`marimba`](instruments/strike/vsco/marimba/), [`timpani`](instruments/strike/vsco/timpani/), [`tubular-bells`](instruments/strike/vsco/tubular-bells/), [`xylophone`](instruments/strike/vsco/xylophone/)
- **Percussion** (`yinse:kit/vsco/…`): [`percussion`](instruments/kit/vsco/percussion/)

The full list with articulations is in [index.json](index.json).

### Synthesizer sounds

Wavetable synth instruments written by hand, no samples (`yinse:synth/cloudbeer/…`): all of them are in [`instruments/synth/cloudbeer/`](instruments/synth/cloudbeer/). To change one, open it in `muser yinse edit` and press "Make a copy".

The ones below each show one way for a sound to move by itself or under the hand, and are meant to be copied and changed. They need muser 0.10.2 or later:

- Random notes on a scale (`step` + `snap`): [`wandering-tune`](instruments/synth/cloudbeer/wandering-tune/), [`two-voices`](instruments/synth/cloudbeer/two-voices/), [`radio-robot`](instruments/synth/cloudbeer/radio-robot/)
- Never the same twice (`wander`, `chaos`): [`living-pad`](instruments/synth/cloudbeer/living-pad/), [`restless-bass`](instruments/synth/cloudbeer/restless-bass/)
- One oscillator drifting between several wavetables (`drift`): [`drifting-crowd`](instruments/synth/cloudbeer/drifting-crowd/), [`ripple-glass`](instruments/synth/cloudbeer/ripple-glass/)
- Two waves made into one (`join`): [`folded-bass`](instruments/synth/cloudbeer/folded-bass/), [`interlocked-reeds`](instruments/synth/cloudbeer/interlocked-reeds/)
- Aftertouch; the pitch wheel turning the tone: [`press-deeper`](instruments/synth/cloudbeer/press-deeper/), [`bend-the-color`](instruments/synth/cloudbeer/bend-the-color/)
- Six envelopes; left and right phase: [`unfolding-flower`](instruments/synth/cloudbeer/unfolding-flower/), [`turning-room`](instruments/synth/cloudbeer/turning-room/)
- Four sounds in the corners (`vector`): [`four-weathers`](instruments/synth/cloudbeer/four-weathers/), [`corner-steps`](instruments/synth/cloudbeer/corner-steps/)

### Versilian Community Sample Library

84 instruments extracted from the [Versilian Community Sample Library](https://github.com/sgossner/VCSL) (CC0), all under the owner `vcsl`, made by one command, [`scripts/vcsl.py`](scripts/vcsl.py). The `marimba`, `xylophone`, `glockenspiel`, `timpani` and `concert-harp` here come from the same recording sessions as `strike/vsco/marimba`, `xylophone`, `glockenspiel`, `timpani` and `pluck/vsco/harp`, with more of them: marimba 30 samples (all 10 of the VSCO one among them), xylophone 16 (all 8) plus soft and hard mallets, glockenspiel 18 (all 6), timpani 15 (8 of the 14), concert harp 45 in two velocity layers (20 of the 23). Both are kept; the VSCO ones are unchanged:

- **Harpsichords** (`yinse:pluck/vcsl/…`; no dynamics, notes stop on release; `-4` is a 4' register, an octave above the key: put it on a second track with the same notes to couple it): [`english-harpsichord`](instruments/pluck/vcsl/english-harpsichord/), [`english-harpsichord-lute`](instruments/pluck/vcsl/english-harpsichord-lute/), [`flemish-harpsichord`](instruments/pluck/vcsl/flemish-harpsichord/), [`flemish-harpsichord-4`](instruments/pluck/vcsl/flemish-harpsichord-4/), [`french-harpsichord`](instruments/pluck/vcsl/french-harpsichord/), [`italian-harpsichord`](instruments/pluck/vcsl/italian-harpsichord/), [`harpsichord`](instruments/pluck/vcsl/harpsichord/) (maker not given), and a plucked psaltery: [`psaltery`](instruments/pluck/vcsl/psaltery/)
- **Baroque recorders and a Renaissance organ** (`yinse:blow/vcsl/…`; `-vib` plays with the vibrato measured in the samples, `-staccato` makes every note one short tongued stroke; the organ stops `-8`, `-4`, `-4-8`, `-full` play chords): [`alto-recorder`](instruments/blow/vcsl/alto-recorder/), [`alto-recorder-vib`](instruments/blow/vcsl/alto-recorder-vib/), [`bass-recorder`](instruments/blow/vcsl/bass-recorder/), [`bass-recorder-vib`](instruments/blow/vcsl/bass-recorder-vib/), [`renaissance-organ-4`](instruments/blow/vcsl/renaissance-organ-4/), [`renaissance-organ-8`](instruments/blow/vcsl/renaissance-organ-8/), [`renaissance-organ-full`](instruments/blow/vcsl/renaissance-organ-full/), [`soprano-recorder`](instruments/blow/vcsl/soprano-recorder/), [`tenor-recorder`](instruments/blow/vcsl/tenor-recorder/), [`tenor-recorder-vib`](instruments/blow/vcsl/tenor-recorder-vib/), [`soprano-recorder-staccato`](instruments/blow/vcsl/soprano-recorder-staccato/), [`alto-recorder-staccato`](instruments/blow/vcsl/alto-recorder-staccato/), [`tenor-recorder-staccato`](instruments/blow/vcsl/tenor-recorder-staccato/), [`bass-recorder-staccato`](instruments/blow/vcsl/bass-recorder-staccato/), [`renaissance-organ-4-8`](instruments/blow/vcsl/renaissance-organ-4-8/)
- **Lamellophones and a zither** (`yinse:pluck/vcsl/…`; tuned as the library plays them, not equal temperament; the Dan Tranh takes `"tremolo": true` and `"articulation": "vibrato"`, measured from its own tremolo and vibrato samples): [`kalimba-kenya`](instruments/pluck/vcsl/kalimba-kenya/), [`kalimba-tanzania`](instruments/pluck/vcsl/kalimba-tanzania/), [`mbira-mavembe`](instruments/pluck/vcsl/mbira-mavembe/), [`mbira-nyamaropa`](instruments/pluck/vcsl/mbira-nyamaropa/), [`nyunga-nyunga`](instruments/pluck/vcsl/nyunga-nyunga/), [`dan-tranh`](instruments/pluck/vcsl/dan-tranh/)
- **Harps and strumstick** (`yinse:pluck/vcsl/…`): [`concert-harp`](instruments/pluck/vcsl/concert-harp/), [`folk-harp`](instruments/pluck/vcsl/folk-harp/), [`strumstick`](instruments/pluck/vcsl/strumstick/)
- **Mallets, bells and timpani** (`yinse:strike/vcsl/…`; one instrument per mallet; xylophone, glockenspiel and tubular glockenspiel are laid out at written pitch and sound an octave above the key): [`balafon`](instruments/strike/vcsl/balafon/), [`balafon-soft`](instruments/strike/vcsl/balafon-soft/), [`balafon-hard`](instruments/strike/vcsl/balafon-hard/), [`vibraphone`](instruments/strike/vcsl/vibraphone/), [`vibraphone-hard`](instruments/strike/vcsl/vibraphone-hard/), [`xylophone`](instruments/strike/vcsl/xylophone/), [`xylophone-soft`](instruments/strike/vcsl/xylophone-soft/), [`xylophone-hard`](instruments/strike/vcsl/xylophone-hard/), [`marimba`](instruments/strike/vcsl/marimba/), [`glockenspiel`](instruments/strike/vcsl/glockenspiel/), [`tubular-glockenspiel`](instruments/strike/vcsl/tubular-glockenspiel/), [`tubular-bells`](instruments/strike/vcsl/tubular-bells/), [`tubular-bells-2`](instruments/strike/vcsl/tubular-bells-2/), [`tubular-bells-3`](instruments/strike/vcsl/tubular-bells-3/), [`hand-chimes`](instruments/strike/vcsl/hand-chimes/), [`timpani`](instruments/strike/vcsl/timpani/), [`timpani-2`](instruments/strike/vcsl/timpani-2/)
- **Harmonicas, ocarinas and saxophones** (`yinse:blow/vcsl/…`; solo, overlapping notes slurred; `-vib` plays the vibrato measured in the samples, `-staccato` makes every note one short stroke): [`harmonica`](instruments/blow/vcsl/harmonica/), [`harmonica-vib`](instruments/blow/vcsl/harmonica-vib/), [`harmonica-f`](instruments/blow/vcsl/harmonica-f/), [`harmonica-f-vib`](instruments/blow/vcsl/harmonica-f-vib/), [`harmonica-f-handvib`](instruments/blow/vcsl/harmonica-f-handvib/), [`harmonica-f-staccato`](instruments/blow/vcsl/harmonica-f-staccato/), [`chromatic-harmonica`](instruments/blow/vcsl/chromatic-harmonica/), [`chromatic-harmonica-vib`](instruments/blow/vcsl/chromatic-harmonica-vib/), [`ocarina`](instruments/blow/vcsl/ocarina/), [`ocarina-vib`](instruments/blow/vcsl/ocarina-vib/), [`ocarina-small`](instruments/blow/vcsl/ocarina-small/), [`ocarina-small-staccato`](instruments/blow/vcsl/ocarina-small-staccato/), [`saxello`](instruments/blow/vcsl/saxello/), [`saxello-vib`](instruments/blow/vcsl/saxello-vib/), [`saxello-staccato`](instruments/blow/vcsl/saxello-staccato/), [`tenor-sax`](instruments/blow/vcsl/tenor-sax/), [`tenor-sax-vib`](instruments/blow/vcsl/tenor-sax-vib/), [`tenor-sax-staccato`](instruments/blow/vcsl/tenor-sax-staccato/), [`harmonica-f-accented`](instruments/blow/vcsl/harmonica-f-accented/), [`chromatic-harmonica-accented`](instruments/blow/vcsl/chromatic-harmonica-accented/) (`-accented`: every note a short accented one)
- **Pianos and FM keyboards** (`yinse:strike/vcsl/…`; notes stop on release, the sustain pedal holds them; `tx81z-fm-piano` sounds an octave below the key and `tx81z-clavisynth` an octave above, as the synthesizer's patches do): [`grand-piano-kawai`](instruments/strike/vcsl/grand-piano-kawai/), [`grand-piano-kawai-legacy`](instruments/strike/vcsl/grand-piano-kawai-legacy/), [`grand-piano-steinway`](instruments/strike/vcsl/grand-piano-steinway/), [`upright-piano-knight`](instruments/strike/vcsl/upright-piano-knight/), [`upright-piano-yamaha`](instruments/strike/vcsl/upright-piano-yamaha/), [`tx81z-piano`](instruments/strike/vcsl/tx81z-piano/), [`tx81z-fm-piano`](instruments/strike/vcsl/tx81z-fm-piano/), [`tx81z-clavisynth`](instruments/strike/vcsl/tx81z-clavisynth/)
- **Bowed and rubbed** (`yinse:bow/vcsl/…`; the psaltery is solo, the vibraphone and wine glasses play chords; `-spiccato` makes every note one short bow stroke): [`bowed-psaltery`](instruments/bow/vcsl/bowed-psaltery/), [`bowed-psaltery-spiccato`](instruments/bow/vcsl/bowed-psaltery-spiccato/), [`bowed-vibraphone`](instruments/bow/vcsl/bowed-vibraphone/), [`wine-glasses`](instruments/bow/vcsl/wine-glasses/), [`wine-glasses-fast`](instruments/bow/vcsl/wine-glasses-fast/)
- **Percussion** (`yinse:kit/vcsl/…`; one stroke per key, its velocity layers on that key; General MIDI keys where GM has the sound, the rest above 81 or below 35, all listed on each kit's page): [`orchestral-percussion`](instruments/kit/vcsl/orchestral-percussion/) (100 pieces: bass drums, eight snare drums, toms, hi-hat, clash and suspended cymbals, gongs, triangles, tambourines, cowbells, agogo, claves, woodblocks, brake drums and other small metal and wood), [`hand-drums`](instruments/kit/vcsl/hand-drums/) (31 pieces: bongos, congas, darbuka, frame drums, cajon, shakers, claps). Rolls, shakes, scrapes and bowed sounds are not done (listed in their meta.json).

### Other free SFZ libraries

89 instruments converted from free SFZ libraries (most from [sfzinstruments](https://github.com/sfzinstruments)), by one command, [`scripts/sfzlib.py`](scripts/sfzlib.py). Each folder's `meta.json` and `LICENSE.txt` give the library, its commit and its license; CC BY ones ask for credit:

- **Erhu** (`yinse:bow/karoryfer/…`, CC0; solo, overlapping notes slurred; recorded straight, `vibrato_depth` adds vibrato): [`erhu`](instruments/bow/karoryfer/erhu/), [`erhu-staccato`](instruments/bow/karoryfer/erhu-staccato/) (every note one short bow stroke), [`erhu-sul-tasto`](instruments/bow/karoryfer/erhu-sul-tasto/) (bowed over the neck end, softer). Known: low thumps at note starts and slurs that the recordings do not have (an engine matter, in [TODO.md](TODO.md)).
- **Bowed and plucked bass** (Karoryfer, CC0): [`ergo`](instruments/bow/karoryfer/ergo/) (the Ergo electric upright bass, bowed, solo; its low string tuned down to E0), [`ergo-pizz`](instruments/pluck/karoryfer/ergo-pizz/) (plucked). Both compare high (5-6.5 dB) for a reason not found yet.
- **Plucked strings** (`yinse:pluck/karoryfer/…`, CC0): [`lyre`](instruments/pluck/karoryfer/lyre/) (a ten-string medieval lyre, fingers) and [`lyre-nail`](instruments/pluck/karoryfer/lyre-nail/) (nails), [`hungarian-zither`](instruments/pluck/karoryfer/hungarian-zither/) (the melody strings of a Hungarian zither), [`bass-tagelharpa`](instruments/pluck/karoryfer/bass-tagelharpa/) (a bass tagelharpa, plucked; its upper notes ring on longer than recorded).
- **Electric pianos** (`yinse:strike/…`): [`cp80`](instruments/strike/gregsullivan/cp80/) (Yamaha CP80), [`pianet-t`](instruments/strike/gregsullivan/pianet-t/) (Hohner Pianet T), [`wurlitzer`](instruments/strike/gregsullivan/wurlitzer/) (Wurlitzer EP200), all by Greg Sullivan, CC BY 3.0; [`rhodes`](instruments/strike/jlearman/rhodes/) (a 1977 Rhodes Mark I, by Jeff Learman, CC BY 4.0).
- **Steel drum and hang** (`yinse:strike/…`): [`steel-drum`](instruments/strike/jlearman/steel-drum/) (a chromatic C tenor pan, Unlicense), [`hang`](instruments/strike/freepats/hang/) (a D minor hang, its own nine notes only, FreePats, CC0).
- **Accordion, bagpipe, voice** (`yinse:blow/…`, CC0): [`button-accordion`](instruments/blow/freepats/button-accordion/) (Hohner, the treble side, two reeds beating), [`bagpipe`](instruments/blow/freepats/bagpipe/) (the chanter of a bagpipe in G) and [`bagpipe-drones`](instruments/blow/freepats/bagpipe-drones/) (its two drones, play them as held notes under the chanter), [`voice-a`](instruments/blow/karoryfer/voice-a/) (a male voice singing "a", C2-A#3, no vibrato; slurs).
- **Hand percussion** (`yinse:kit/karoryfer/…`, CC0; on each library's own keys, listed on each kit's page): [`bobobo`](instruments/kit/karoryfer/bobobo/) (five Ghanaian drums), [`cajon`](instruments/kit/karoryfer/cajon/), [`body-percussion`](instruments/kit/karoryfer/body-percussion/) (stomps, slaps, claps, snaps, cheeks: 26 pieces).
- **Sitar and shehnai** (`yinse:pluck/raikar/sitar`, `yinse:blow/raikar/shehnai`; CC0, by Dr. Narayan Bhagawan Raikar, from the [Discord SFZ GM Bank](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank)): [`sitar`](instruments/pluck/raikar/sitar/) (C2-G5, white keys recorded, the sympathetic strings ringing; slide with pitch bend), [`shehnai`](instruments/blow/raikar/shehnai/) (C3-C6, solo, slurs).
- **More from FreePats and others** (CC0): [`ukulele`](instruments/pluck/freepats/ukulele/) (a tenor ukulele, nylon strings, C4-C6; can stand in for a cavaquinho), [`honky-tonk-piano`](instruments/strike/freepats/honky-tonk-piano/) (an old upright, strings slightly out of tune with each other), [`water-glasses`](instruments/strike/freepats/water-glasses/) (glasses tuned by their water, struck), [`guzheng`](instruments/pluck/sparklecatta/guzheng/) (guzheng), [`squidpipes`](instruments/blow/karoryfer/squidpipes/) and [`squidpipes-dirty`](instruments/blow/karoryfer/squidpipes-dirty/) (Karoryfer's bagpipe chanter, clean and dirty).
- **Choir** (`yinse:blow/thepok/…`; CC BY 4.0, credit: "Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok"; plays chords): a section of 3-10 real singers per sample, four voices × five wordless vowels, three dynamics: [`choir-soprano-ah`](instruments/blow/thepok/choir-soprano-ah/), [`choir-soprano-oh`](instruments/blow/thepok/choir-soprano-oh/), [`choir-soprano-oo`](instruments/blow/thepok/choir-soprano-oo/), [`choir-soprano-ee`](instruments/blow/thepok/choir-soprano-ee/), [`choir-soprano-eh`](instruments/blow/thepok/choir-soprano-eh/), [`choir-alto-ah`](instruments/blow/thepok/choir-alto-ah/), [`choir-alto-oh`](instruments/blow/thepok/choir-alto-oh/), [`choir-alto-oo`](instruments/blow/thepok/choir-alto-oo/), [`choir-alto-ee`](instruments/blow/thepok/choir-alto-ee/), [`choir-alto-eh`](instruments/blow/thepok/choir-alto-eh/), [`choir-tenor-ah`](instruments/blow/thepok/choir-tenor-ah/), [`choir-tenor-oh`](instruments/blow/thepok/choir-tenor-oh/), [`choir-tenor-oo`](instruments/blow/thepok/choir-tenor-oo/), [`choir-tenor-ee`](instruments/blow/thepok/choir-tenor-ee/), [`choir-tenor-eh`](instruments/blow/thepok/choir-tenor-eh/), [`choir-bass-ah`](instruments/blow/thepok/choir-bass-ah/), [`choir-bass-oh`](instruments/blow/thepok/choir-bass-oh/), [`choir-bass-oo`](instruments/blow/thepok/choir-bass-oo/), [`choir-bass-ee`](instruments/blow/thepok/choir-bass-ee/), [`choir-bass-eh`](instruments/blow/thepok/choir-bass-eh/).
- **Percussion kits** (on each library's own keys, listed on each kit's page): [`taiko`](instruments/kit/sccollins/taiko/) (Japanese taiko; CC BY-SA 4.0), [`world-percussion`](instruments/kit/freepats/world-percussion/) (flamenco cajon, bongos, egg shaker, tambourine, castanets, maracas, darbuka; CC0), [`avl-percussion`](instruments/kit/avl/avl-percussion/) (cajon, woodblock, claps, snaps, bongos, maracas, tambourine, cowbell, claves, water glass; CC BY-SA 3.0), and the MuseScore marching percussion (CC0): [`marching-snare`](instruments/kit/musescore/marching-snare/), [`marching-snare-line`](instruments/kit/musescore/marching-snare-line/), [`marching-tenors`](instruments/kit/musescore/marching-tenors/), [`marching-bass-line`](instruments/kit/musescore/marching-bass-line/), [`marching-cymbals`](instruments/kit/musescore/marching-cymbals/).
- **More pianos** (`yinse:strike/…`): [`osiris-piano`](instruments/strike/karoryfer/osiris-piano/) (a grand, Karoryfer, CC0), [`headroom-piano`](instruments/strike/bengtnilsson/headroom-piano/) (a Yamaha C3 grand, close microphones, by Bengt Nilsson, CC BY 4.0), [`splendid-grand-piano`](instruments/strike/akai/splendid-grand-piano/) (a Steinway grand, public domain), [`kamoe-upright-piano`](instruments/strike/washiyamagiken/kamoe-upright-piano/) (an upright at the Hamamatsu Kamoe Art Center, CC BY-SA 4.0), [`upright-piano-kw`](instruments/strike/freepats/upright-piano-kw/) (a Kawai upright in a living room, FreePats, CC0).
- **Double bass and bass guitars** (CC0): [`double-bass-arco`](instruments/bow/dsmolken/double-bass-arco/) (a 1958 Otto Rubner double bass, bowed, C1-A4; solo, slurs) and [`double-bass-pizz`](instruments/pluck/dsmolken/double-bass-pizz/) (pizzicato, C1-A3), by D. Smolken; from Karoryfer: [`sneakybass`](instruments/pluck/karoryfer/sneakybass/) (a double bass plucked very quietly), [`big-little-bass`](instruments/pluck/karoryfer/big-little-bass/) (an acoustic bass guitar high on the neck), [`growlybass`](instruments/pluck/karoryfer/growlybass/) (a Squier Jazz Bass, fingers), [`pastabass`](instruments/pluck/karoryfer/pastabass/) (a Squier Bass VI), [`fashionbass`](instruments/pluck/karoryfer/fashionbass/) (a bass tuned in fifths), [`swagbass`](instruments/pluck/karoryfer/swagbass/) (old flatwound strings).
- **Guitars** (`yinse:pluck/karoryfer/…`, CC0): [`archtop-guitar`](instruments/pluck/karoryfer/archtop-guitar/) (an archtop, microphone) and [`archtop-guitar-pickup`](instruments/pluck/karoryfer/archtop-guitar-pickup/) (the same guitar through its pickup), [`gretsch-guitar`](instruments/pluck/karoryfer/gretsch-guitar/) (a hollow-body Gretsch Anniversary, direct) and [`hofner-guitar`](instruments/pluck/karoryfer/hofner-guitar/) (a hollow-body Hofner Club, direct): the two hollow-bodies are dry DI signals, put an amp effect after them.
- **Harp and ocarina**: [`celtic-harp`](instruments/pluck/versilian/celtic-harp/) (Etherealwinds Harp II CE, C2-A6; CC BY 4.0, credit: "Etherealwinds Harp 2 CE by Versilian Studios, CC BY 4.0"), [`ocarina`](instruments/blow/freepats/ocarina/) (F#4-E6, FreePats, CC0).
- **Drum kits** (on each library's own keys, listed on each kit's page; every microphone mixed as the library plays it by default): from Karoryfer (CC0) [`unruly-drums`](instruments/kit/karoryfer/unruly-drums/) (sticks), [`unruly-drums-brushes`](instruments/kit/karoryfer/unruly-drums-brushes/) (brushes), [`big-rusty-drums`](instruments/kit/karoryfer/big-rusty-drums/), [`swirly-drums`](instruments/kit/karoryfer/swirly-drums/) (a marching kick), [`gogodze-drums`](instruments/kit/karoryfer/gogodze-drums/) (a 1970s sound), [`hat-with-the-phat`](instruments/kit/karoryfer/hat-with-the-phat/) (a giant hi-hat made of two rides); [`drs-kit`](instruments/kit/drumgizmo/drs-kit/) (a rock kit, CC BY 4.0, credit: "DRSKit by the DrumGizmo team and Jes Eiler (DRSDrums), CC BY 4.0"), [`naked-drums`](instruments/kit/wilkinsonaudio/naked-drums/) (CC BY 4.0, credit: "Naked Drums by Wilkinson Audio, CC BY 4.0"), [`salamander-drums`](instruments/kit/alexanderholm/salamander-drums/) (CC BY-SA 3.0), [`sams-sonor`](instruments/kit/samgreene/sams-sonor/) (a Sonor Force 3001, CC BY-SA 4.0), [`ludwig-black-cortex`](instruments/kit/samuelsantana/ludwig-black-cortex/) (a late-1970s Ludwig, MIT), [`cabasa`](instruments/kit/kinwie/cabasa/) (CC BY 4.0, credit: "Dim Cabasa by kinwie, CC BY 4.0").

### Freesound recordings

Single notes and strokes uploaded to [Freesound](https://freesound.org) under CC0 or CC BY, mapped to keys by measured pitch (or cut out of one long take) and converted by [`scripts/sfzlib.py`](scripts/sfzlib.py); [`scripts/freesound.py`](scripts/freesound.py) downloads them again (a free Freesound account is needed) and rebuilds the cuts. Each `meta.json` lists the sounds used:

- **Samba** [`samba`](instruments/kit/freesound/samba/) (surdo open and muted, caixa, pandeiro, tamborim open and muted, agogo, chocalho, cuíca high and low; 21 pieces on keys 35-82; credit: "Samba percussion from Freesound: CWBudde, Paulo_Gonçalves, reinsamba (CC BY 4.0); MeanRaccoon, plotzki, Sassaby, BlueCircleSounds, CamTarn (CC0)").
- **Tabla** [`tabla`](instruments/kit/mmiron/tabla/) (bayan strokes on keys 36-39, dayan strokes on 48-58; mmiron, CC0).
- **Plucked**: [`gayageum`](instruments/pluck/spt3125/gayageum/) (Korean gayageum, its 23 strings, C2-D5; CC0), [`kanun`](instruments/pluck/barisbozkurt/kanun/) (Turkish kanun / qanun, F3-D#6, cut from a chromatic run; CC0), [`baglama`](instruments/pluck/fcerim/baglama/) (a short-neck saz, G2-E4, the fretted notes within 30 cents of equal temperament; CC0).
- **Struck**: [`celesta`](instruments/strike/pjcohen/celesta/) (G2-G6; CC BY 4.0, credit: "Celesta by pjcohen (freesound.org), CC BY 4.0"), [`music-box`](instruments/strike/folkman/music-box/) (a music-box comb in D, D5-E7; CC0).
- **Blown**: [`harmonium`](instruments/blow/cabledmess/harmonium/) (an Indian harmonium, C2-D5, plays chords; CC0), [`melodica`](instruments/blow/fese/melodica/) (a Hohner melodica, C4-C6; CC BY 4.0, credit: "Melodica by fese (freesound.org), CC BY 4.0").

### Other sources: church organ stops, Javanese gamelan

- **Church organ, one stop per instrument** (`yinse:blow/palo/…`; CC BY-SA 2.5, credit below; plays chords): the 1967 Hammarberg organ of Bureå Church, Sweden, every pipe sampled by Lars Palo for GrandOrgue, by [`scripts/organ.py`](scripts/organ.py): [`church-organ-principal-8`](instruments/blow/palo/church-organ-principal-8/), [`church-organ-gedakt-8`](instruments/blow/palo/church-organ-gedakt-8/), [`church-organ-octave-4`](instruments/blow/palo/church-organ-octave-4/), [`church-organ-trumpet-8`](instruments/blow/palo/church-organ-trumpet-8/), [`church-organ-mixture`](instruments/blow/palo/church-organ-mixture/), [`church-organ-subbas-16`](instruments/blow/palo/church-organ-subbas-16/). Register by putting several stops on tracks with the same notes (Principal 8' + Octave 4' + Mixture for a principal chorus; Gedakt 8' alone for a soft flute; Trumpet 8' for a reed). Keys as an organist plays them (the 4' and the mixture sound above the key), except the 16' pedal, which is written at the pitch it sounds (C1-F3). Credit: "Bureå Church organ samples by Lars Palo (familjenpalo.se), CC BY-SA 2.5".
- **Javanese gamelan** (`yinse:strike/cdm/…`, `yinse:kit/cdm/gamelan-percussion`; Artistic License 2.0): the Casa da Música (Porto) gamelan, recorded by Digitopia, by [`scripts/gamelan.py`](scripts/gamelan.py); each instrument in pelog and in slendro, in the gamelan's own tuning (not equal temperament): every pitch on the key nearest it, and each instrument's meta.json lists pitch number → key, with the cents. saron (demung, barung, peking): [`saron-demung-pelog`](instruments/strike/cdm/saron-demung-pelog/), [`saron-demung-slendro`](instruments/strike/cdm/saron-demung-slendro/), [`saron-barung-pelog`](instruments/strike/cdm/saron-barung-pelog/), [`saron-barung-slendro`](instruments/strike/cdm/saron-barung-slendro/), [`saron-peking-pelog`](instruments/strike/cdm/saron-peking-pelog/), [`saron-peking-slendro`](instruments/strike/cdm/saron-peking-slendro/); bonang: [`bonang-barung-pelog`](instruments/strike/cdm/bonang-barung-pelog/), [`bonang-barung-slendro`](instruments/strike/cdm/bonang-barung-slendro/), [`bonang-panerus-pelog`](instruments/strike/cdm/bonang-panerus-pelog/), [`bonang-panerus-slendro`](instruments/strike/cdm/bonang-panerus-slendro/); gender: [`gender-barung-pelog`](instruments/strike/cdm/gender-barung-pelog/), [`gender-barung-slendro`](instruments/strike/cdm/gender-barung-slendro/), [`gender-panerus-pelog`](instruments/strike/cdm/gender-panerus-pelog/), [`gender-panerus-slendro`](instruments/strike/cdm/gender-panerus-slendro/); gambang: [`gambang-pelog`](instruments/strike/cdm/gambang-pelog/), [`gambang-slendro`](instruments/strike/cdm/gambang-slendro/); kenong: [`kenong-pelog`](instruments/strike/cdm/kenong-pelog/), [`kenong-slendro`](instruments/strike/cdm/kenong-slendro/); kempul: [`kempul-pelog`](instruments/strike/cdm/kempul-pelog/), [`kempul-slendro`](instruments/strike/cdm/kempul-slendro/); and [`gamelan-percussion`](instruments/kit/cdm/gamelan-percussion/) (gong ageng, gong suwukan, kendhang strokes, kethuk, kempyang).

### License not stated

These libraries are published freely on GitHub but say nothing about a license (the clavinet's README says "License is unknown"). The maintainer took them in anyway; each is removed as soon as its author or a rights holder objects (open an issue). Their `meta.json` has `"license": "unknown"` and their `LICENSE.txt` says so: check with the source yourself before publishing or selling music made with them. By [`scripts/sfzlib.py`](scripts/sfzlib.py):

- From S. Christian Collins's SFZ conversions of old GigaSampler libraries (`yinse:…/sccollins/…`): [`ovation-guitar`](instruments/pluck/sccollins/ovation-guitar/) (an Ovation steel-string, E2-B4), [`mandolin`](instruments/pluck/sccollins/mandolin/) (G3-A6), [`lap-harp`](instruments/pluck/sccollins/lap-harp/) (a picked lap harp, C4-E5), [`steel-pan`](instruments/strike/sccollins/steel-pan/) (double-second steel pans, F#3-B5), [`marimba-terkelsen`](instruments/strike/sccollins/marimba-terkelsen/) (C3-C7, three dynamics).
- [`clavinet`](instruments/pluck/jlearman/clavinet/) (a Clavinet, F1-E6, five dynamics), [`tanbur`](instruments/pluck/behdad/tanbur/) (a Kurdish tanbur, C3-C4), [`trumpet-fortissimo`](instruments/blow/g8009/trumpet-fortissimo/) (trumpet, F3-D5, five dynamics), [`fire-lyre`](instruments/pluck/drmarkreuter/fire-lyre/) (a small lyre, D4-E5), [`toy-piano`](instruments/strike/drmarkreuter/toy-piano/) (C4-F5), [`low-whistle`](instruments/blow/triyop/low-whistle/) (a low whistle in D, D4-F#5), [`viola-da-gamba`](instruments/bow/bobobo/viola-da-gamba/) (a viol, bowed, C3-A4).

## Effect models

The data of amps, speaker cabinets and pedals is in this library too (`effects/`), written `yinse:…` like the instruments. muser has the algorithm, a model here is the numbers of one piece of gear; the formats and how to add one are in [docs/effects.md](docs/effects.md).

```bash
muser yinse search amp                  # what is here
muser yinse install amp/freepats/clean  # install an amp (its cabinet comes with it)
```

```json
{ "type": "amp", "model": "yinse:amp/freepats/clean", "gain": 5 }
```

| Spec | What | Basis | License |
|---|---|---|---|
| `yinse:amp/cloudbeer/bass` | [Bass amp](effects/amp/cloudbeer/bass/) | the usual figures, not measured | Apache-2.0 |
| `yinse:amp/cloudbeer/crunch` | [Crunch](effects/amp/cloudbeer/crunch/) | the usual figures, not measured | Apache-2.0 |
| `yinse:amp/cloudbeer/lead` | [Lead](effects/amp/cloudbeer/lead/) | measured | Apache-2.0 |
| `yinse:amp/freepats/clean` | [Clean combo](effects/amp/freepats/clean/) | measured | CC0-1.0 |
| `yinse:amp/freepats/metal` | [High-gain stack](effects/amp/freepats/metal/) | measured | CC0-1.0 |
| `yinse:cabinet/cloudbeer/bass` | [Bass cabinet](effects/cabinet/cloudbeer/bass/) | the usual figures, not measured | Apache-2.0 |
| `yinse:cabinet/cloudbeer/stack-4x12` | [Closed 4x12](effects/cabinet/cloudbeer/stack-4x12/) | the usual figures, not measured | Apache-2.0 |
| `yinse:cabinet/freepats/combo-1x12` | [Open 1x12 combo](effects/cabinet/freepats/combo-1x12/) | measured | CC0-1.0 |
| `yinse:pedal/cloudbeer/wah` | [Classic wah](effects/pedal/cloudbeer/wah/) | the usual figures, not measured | Apache-2.0 |
| `yinse:pedal/cloudbeer/spring-tank` | [Three-spring reverb tank](effects/pedal/cloudbeer/spring-tank/) | the usual figures, not measured | Apache-2.0 |
| `yinse:pedal/cloudbeer/rotary-speaker` | [Rotary speaker](effects/pedal/cloudbeer/rotary-speaker/) | the usual figures, not measured | Apache-2.0 |
| `yinse:pedal/cloudbeer/germanium-fuzz` | [Three-transistor germanium fuzz](effects/pedal/cloudbeer/germanium-fuzz/), for `distortion` (`"model"`; needs claw-works/muser#5) | the usual circuit, not measured from one pedal | Apache-2.0 |

The `meta.json` beside each one gives its basis: which recordings it was measured against and how closely, or that it is the usual figures for that kind of gear.

## Layout

```
instruments/
  strike/ pluck/     struck and plucked: piano, harp, pizzicato, xylophone, bells, timpani ... (format muser-yinse-modal)
  blow/ bow/         held: winds, reeds, organ / bowed strings (muser-yinse-held)
  kit/               percussion kits: many pieces, each on its drum key (muser-yinse-kit)
  <family>/<owner>/<name>/
    <name>.yinse.json  the output of muser yinse extract
    meta.json          name, source and license of the recordings, how it was extracted
    README.md          (optional)
effects/
  amp/ cabinet/ pedal/   the data of amps, cabinets and pedals (muser-yinse-amp / -cabinet / -wah / -spring / -rotary / -fuzz)
  <kind>/<owner>/<name>/
    <name>.yinse.json  the numbers of that piece of gear
    meta.json          name, whether it was measured, its basis, source and licence
docs/                extracting, refining
scripts/index.py     checks every meta.json, writes index.json
scripts/vsco.py      makes everything under instruments/*/vsco/ from VSCO 2 CE
scripts/cello.py     makes bow/karoryfer/cello and cello-staccato from Karoryfer x bigcat cello
scripts/alive.py     makes the synthesizer sounds that move by themselves
scripts/voices.py    makes the bel canto voices (two soloists, four choir sections), the throat singer and the clear overtone singer out of oscillators
index.json           the list of all instruments
local/               intermediate recordings, working notes (not committed)
```

`yinse:<family>/<owner>/<name>` (the owner level is optional) is looked up in this machine's library and in every library on `MUSER_YINSE_PATH`.

## License

Scripts and documents in this repository: MIT or Apache-2.0, at your option. Each instrument and effect carries the license of
its source, and every folder under `instruments/` and `effects/` has its own `LICENSE.txt`: the source, the author, the license, what the license
asks of you and a suggested credit (generated from `meta.json` by `scripts/index.py`). Most are CC0 or CC BY (the steel drum is Unlicense, public domain); CC BY and CC BY-SA ones ask for the
credit in their `LICENSE.txt`. The GPL instruments' `LICENSE.txt` holds the full terms: the FreePats ones come with an exception that keeps music
made with them free of the GPL; the Kay banjo (`pluck/flamestudios/kay-banjo`) has no such exception, so read its terms before publishing music
made with it.

Instruments under "License not stated" have no known license: they are kept until their author objects, and their `LICENSE.txt` says to check with the source before publishing music made with them.
