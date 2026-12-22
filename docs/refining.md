# Refining: a whole set of instruments from a sample library

English | [简体中文](refining.zh-CN.md)

[Extracting](extracting.md) is one command that turns a folder of recordings into an instrument. For recordings you made for the purpose that is enough.
For an existing sample library (SFZ) it is not: the library was made for a sampler, and the levels, velocity layers, round robins and articulations
live in the SFZ; and an instrument often measures well and sounds wrong. This is how the 50 instruments from
[VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) were made. The script is [`scripts/vsco.py`](../scripts/vsco.py); adapt it for another library.

- [Why not let the sampler play it and measure that](#why-not-let-the-sampler-play-it-and-measure-that)
- [The steps](#the-steps)
- [Reading the SFZ](#reading-the-sfz)
- [Choosing the extraction by articulation](#choosing-the-extraction-by-articulation)
- [Listening against the sampler](#listening-against-the-sampler)
- [It sounds wrong: from what you hear to the cause](#it-sounds-wrong-from-what-you-hear-to-the-cause)
- [What to measure and how](#what-to-measure-and-how)
- [When writing music](#when-writing-music)
- [Not there yet](#not-there-yet)

## Why not let the sampler play it and measure that

`--from sfz:…` has muser's sampler play the library, records it and extracts from that. It is the least work and fine for simple libraries
(the grand piano and the Virtuosity kit were made that way). But:

- **The sampler does not support everything a library uses** (filters, controllers, envelopes, round robins): what it plays is not what the library is.
- **It plays short notes and fades the sound after the key is released**: a cymbal or gong is left with one second of ring.
- **What comes out is a finished stereo mix**: what each microphone heard is already blended.
- **Velocity is continuous, samples come in layers**: which velocities to play, and which layer they fall in, you only know from the SFZ.

So: read the SFZ, take the sample files, and apply what the library does to them (volume, velocity response) yourself.

## The steps

```text
read the SFZ ──► pick samples ──► write single notes (library volume applied, stereo) ──► muser yinse extract (mode by articulation)
                                                                                             │
          meta.json, index.py ◄── listen against the sampler ◄── compare, measure item by item
```

`scripts/vsco.py` does the top row:

```bash
VSCO_DIR=~/Music/Samples/VSCO-2-CE-1.1.0 python3 scripts/vsco.py            # everything (twenty-odd minutes)
VSCO_DIR=… KEEP=1 python3 scripts/vsco.py violin violin-tremolo             # two instruments, the single notes kept in local/vsco/
```

## Reading the SFZ

| What | In the SFZ | What to do |
|---|---|---|
| The sample's pitch | `pitch_keycenter`, `key`, `lokey`/`hikey` | Use `pitch_keycenter`; a sample spread over several keys counts once |
| **Whether that pitch is true** | — | Measure it. Seen: samples named an octave below what they sound (cello), mapped an octave above (bass guitar), a missing sample replaced by its neighbour transposed (baritone sax). A recording with the wrong pitch has no harmonics where they are looked for and comes out as noise |
| Velocity layers | `lovel`/`hivel` | One sample per layer. Some pitches have one layer, some three: take what is there |
| Round robins | `seq_position`, `lorand`/`hirand` | The first only |
| **The sample's level** | `volume`, `amp_veltrack`, `ampeg_*` | Below |
| Stereo | — | Keep both channels |
| Articulations | one SFZ each, or keyswitches | One instrument per articulation (next section) |
| Release | `ampeg_release`, `off_by` | Struck and plucked: `--release` if notes stop when they end |

### The sample's level

The loudness of a sample file means nothing: many libraries normalise every sample (the soft layer as loud as the loud one) and tell soft from loud in the SFZ.

- **The library tracks velocity** (VSCO: level follows velocity squared, the timbre is the same within a layer, the sample changes abruptly at the next layer):
  multiply `volume` and velocity squared into the sample. For held instruments enter every sample **at the bottom and at the top of its velocity range**;
  between them the level moves in dB, and at every velocity the instrument is as loud as the sampler. Entered once in the middle of each layer,
  the instrument blends between two timbres from layer to layer and plays five or six dB softer than the sampler near a layer's edge.
- **The library does not** (Ixox flute, MTG saxophones: velocity only picks the sample): decide the distance between layers yourself (we used 7-8 dB)
  and make every pitch equally loud within a layer. That is a judgement: say so in the notes of meta.json.
- **The recordings carry their own dynamics** (Karoryfer cello and double bass): keep them; within a layer keep half of each pitch's deviation.

### Stereo

With spaced microphones the same harmonic reaches the two sides in different phase. **Mixed to mono before measuring, some harmonics cancel and some add:
eight or nine dB off**, and the instrument comes out as a thin line in the middle, unlike the pizzicato from the same library (which kept its stereo).
Each channel is measured on its own: a harmonic's size is the rms of the two, and how much of it is on the left and how far the right is turned in phase
are kept, so the two channels are played as they were recorded.

## Choosing the extraction by articulation

The VSCO table (in `scripts/vsco.py`):

| In the library | Extraction | The instrument |
|---|---|---|
| Sustained winds (Sus, Vib, NV) | `--held` | solo, overlapping notes slurred; the measured vibrato is the default |
| Organ | `--held --poly` | plays chords |
| Sustained solo strings | `--held --poly` | **a bow stroke per note**. Strings joined into one line with only the pitch moving sound like a synthesizer |
| Sustained string sections | `--held --ensemble 4` | four voices per note, about 10 cents apart |
| Spiccato | `--held <long notes> --strokes <spiccato>` | every note is one stroke. Spiccato is not "struck and left to ring": extracted as a struck instrument it sounds plucked |
| Tremolo | `--held --tremolo` | every note is tremolo. The sustained timbre with a shake added instead has a soft attack and a thin tone |
| Pizzicato, harp, marimba, timpani | plain | |
| Percussion | `--kit`, from the sample files | single hits only |
| Staccato | not done | short notes on the sustained instrument |
| Keyswitch (-KS) and Quiet versions | not done | combinations of the other files |

One instrument per articulation, the name carries it: `violin`, `violin-spiccato`, `violin-tremolo`, `violin-pizz`. In a piece, one track per articulation.

## Listening against the sampler

Numbers say how far off it is on average. For every instrument write a short piece and render it twice, with the extracted instrument and with the sampler:

- **The same score**, only the instrument changed.
- **Balance every track**: render each alone and dry, measure its loudness (the loud stretches only), and set the extracted track to the sampler's. Unbalanced, the louder one always sounds better.
- First **single long notes** (a pitch every few, dry, the sample and the extraction side by side), then the piece. If single notes are right and the piece is not,
  the trouble is in how notes join and how techniques are done, not in the timbre.
- When the listener names a second, put the spectrum, envelope and pitch of both versions at that second side by side.

## It sounds wrong: from what you hear to the cause

What came up making VSCO, by what was heard. Most are fixed in the extractor and the engine by now; the table is for the next thing of the same kind.

| Heard | Cause | What is done now |
|---|---|---|
| A strong rush of air, hiss | Something pitched between the harmonics (a sub-octave growl, hum) counted as noise; or the recording's pitch was wrong | Noise is a median; pitch is measured first and misfits dropped |
| Strings sound blown | The amount of noise is right, its shape is not: bow noise comes in bursts and once per period; played as a steady hiss it is breath | The shape of the noise is measured (`pulse`, `grain`) |
| Noisy, gritty | In recordings with vibrato or tremolo, reverb and smeared harmonics fall between the harmonics after straightening and count as noise | No "noise hugging the harmonics" for these; the flat noise is the lesser of before and after straightening, or the quietest tenth |
| Floating, unsteady | Level changes that follow the vibrato counted as random unsteadiness; a few coefficients blown up | The part locked to the vibrato is measured on its own; slow unsteadiness and pitch drift are capped |
| Hiss at soft dynamics | Blending two layers by amplitude: a middle velocity is almost all the loud layer scaled down, with its noise floor | Blend in dB |
| Dark | Vibrato not straightened, the high harmonics are missed; or a long sample that darkens later is averaged whole | Straighten first; measure the first four seconds |
| Thin, narrow; bowed and plucked do not sound like one instrument | Stereo mixed to mono first | Each channel measured on its own |
| Soft attack, no bright bite of the bow | High harmonics delayed (true of winds only); the attack accent too short; the velocity between two layers too soft | The delay is measured; the level over the first two seconds and the timbre of the first 0.3 s are kept; samples entered at both edges of their layer |
| Joined notes sound like a synthesizer, with slides | Strings treated as slurred: no new bow, the pitch glides | A bow stroke per note (`--poly`); a slight break when changing note within a bow |
| The slide sounds like a synthesizer | Pitch on an exponential curve, level unchanged, vibrato carrying on | S-shaped, the level dips on the way, no vibrato until it lands |
| A trill sounds like a piano, a tremolo like plucking | Split into a row of freshly attacked short notes | On held instruments it is one note: a trill moves only the pitch, a tremolo is the level of stroke after stroke |
| The tremolo is eerie, like a resonance | Thirteen shakes a second, all the same length and weight | Every stroke its own length and weight, measured from tremolo recordings |
| The tremolo's attack crackles | A hard switch from the first stroke to the shaking; a sharp corner at the bottom of every stroke | A 40 ms transition; rounded bottoms |
| The second half of the piece is out of tune | A note with a bend (a fall at the end of a phrase) left the bend set | Bends are per note |
| Short notes sound like a keyboard, they just switch on | In the first 100-200 ms there is a lot between the harmonics (breath, a reed's croak, the scratch of the bow); measuring only the steady part loses it | The extra energy per band at the start of a note, and how it dies away, is measured |
| Vague and too wide, thin in mono | Each channel analysed on its own and the phases subtracted: the two analyses pick different stretches of time | The two channels are compared at the same instant |
| A double stop sounds like one note | Both notes start their vibrato together at the same rate and fuse | Notes sounding together each have their own vibrato |
| Short notes have no vibrato, a dead level | A fixed "wait, then fade in" vibrato; the recordings vibrate from the first instant | How the vibrato begins is measured |
| A click at a note change | A note starting over the tail of the last one switched its stereo split and level at once | Moved over tens of milliseconds |
| A cymbal hisses, knocks like iron at the start, has no rattle or shimmer after it | A few dozen decaying sines all at full level from the first instant, the rest smooth noise. A real crash swells for 50-150 ms after the stroke; the two hi-hat cymbals keep hitting each other | Measured band by band: the level follows the recording, noise first, partials rising out of it (`shimmer`) |
| A whole kit is mono; a stroke sounds doubled | The library's pans and keyswitches were not read | `pans`, `switches` in `scripts/sfzlib.py` |
| A cymbal lasts one second | `--from` played a short note and the sampler faded it | Extract from the sample files |
| Staccato and dead notes very quiet, or ringing | Very short sounds are a few frames long and the decay is measured badly | After extracting, check against the recordings: correct the level, shorten the tail |

The pattern: **the extractor assumes a recording is "one clean, steady long note" or "struck once and left to ring". Recordings in a sample library often are not**:
they vibrate, shake, carry a hall, come from two microphones, last fifteen seconds, begin with one heavy stroke. Every departure becomes something you can hear,
while the mean spectral difference may still look fine.

## What to measure and how

Beyond `compare` (a few lines of numpy/scipy each; use the same window and the same stretch of time for both versions):

| What | How | What it finds |
|---|---|---|
| Mean energy per band | Welch spectrum, octave bands, extraction minus sample | Too bright or dark overall; a band too strong or weak |
| Energy per harmonic | The energy within half a fundamental either side of each harmonic | Timbre; stereo cancellation; velocity layers |
| Energy between the harmonics | The spectrum 30-50% of a fundamental away from the harmonics, as a share of the total | Too much or too little noise |
| The spectrum by distance from the harmonics | Binned by Hz from the nearest harmonic | Whether the noise is flat or hugs the harmonics |
| The attack | Level every 20 ms; how much louder 50-200 ms after the start than later; per band | A soft or hard, bright or dark attack |
| With the pitched part removed | Subtract the previous period and look at the rest: kurtosis, variation within a period, variation over time | The shape of the noise |
| Pitch | Band-pass the fundamental, take the instantaneous frequency | Vibrato depth and rate, drift, the curve of a slide, tuning |
| Shaking of the level | The spectrum of the envelope: strongest rate, trough over mean, spacing of the strokes | Tremolo, flutter tongue |
| Note changes | Level before, at and after the change | Whether there is a new attack, whether it stumbles |
| Left and right | Level of each, their correlation | Width, position |

Taking a note apart helps too: the pitched part (what repeats every period) and the rest, for the sample and for the extraction, and ask a listener which half is wrong.

## When writing music

- **Bowed strings take a bow stroke per note.** For a slur, use another track with `"solo": 1` and put only the slurred notes there.
- **Winds are solo instruments**; overlapping notes are slurred. A track of horn or trombone chords needs `"instrument_params": {"solo": 0}`.
- **A slide (`slide`) exists only within a slur**; on a real violin it is a chosen expression, not every change of note.
- **Trills and tremolo** go on the note (`"trill": 2`, `"tremolo": true`), or use the tremolo instrument.
- **Swells on a long note**: automate the `dynamics` parameter; the timbre follows.
- After a **bend or fall** nothing needs resetting; notes do not affect each other.
- A timpani roll: `"tremolo": true` on the note. A cymbal crescendo: repeated hits, each harder.

## Not there yet

- What is particular to one sample: how its first stroke was played, the odd attack of one note. What is extracted is the rule (the median over the instrument), not each sample.
- Timbres that were not recorded (harmonics, mutes other than those sampled); a true shift-of-position slide; key-release sounds.
- The timbre of rides and gongs (4-9 dB).
- Tremolo and sections read high frame by frame (random fluctuation does not line up): only listening tells.
