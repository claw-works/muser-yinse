#!/usr/bin/env python3
"""波表合成器的官方第一批：波表（wavetables/cloudbeer/<名字>/<名字>.wav + meta.json）和模式（instruments/synth/cloudbeer/<名字>/）。
都是写出来的：波形是公式和泛音表，没有用任何别人的波表或采样。Apache-2.0。
运行：uv run --with numpy python scripts/synth.py   然后   uv run python scripts/index.py"""
import json, math, os, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 2048; OWNER = "cloudbeer"; DATE = "2026-12-14"
SRC = {"title": "Written for muser: formulas and harmonic tables, no samples", "author": "cloudbeer", "license": "Apache-2.0"}

# —— 帧：一个周期 2048 个样本 ——
T = np.arange(N) / N
def additive(amps, phases=None):
    y = np.zeros(N)
    for k, a in enumerate(amps[: N // 2 - 1], 1):
        if a: y += a * np.sin(2 * np.pi * (k * T + (phases[k - 1] if phases else 0.0)))
    return y / max(1e-9, np.abs(y).max())
ALL = N // 2 - 1
sine = lambda: np.sin(2 * np.pi * T)
triangle = lambda: additive([(1.0 / k ** 2) * (1 if k % 4 == 1 else -1) if k % 2 else 0.0 for k in range(1, ALL + 1)])
saw = lambda n=ALL: additive([1.0 / k for k in range(1, n + 1)])
square = lambda: additive([1.0 / k if k % 2 else 0.0 for k in range(1, ALL + 1)])
# 表里只存关键的几帧：两帧之间读表的时候本来就是连过去的，中间的帧不用存（存了只是文件大）。
def vowel(f1, f2, n=48, f0=110.0):
    """元音似的一帧：泛音表上两个鼓包（共振峰），基频按 110 Hz 算。"""
    return additive([(1.0 / k) ** 0.6 * (math.exp(-((k * f0 - f1) / 160) ** 2) + 0.7 * math.exp(-((k * f0 - f2) / 260) ** 2) + 0.04) for k in range(1, n + 1)])
def table(name, zh, desc, frames, bright, made):
    d = os.path.join(ROOT, "wavetables", OWNER, name); os.makedirs(d, exist_ok=True)
    x = np.concatenate(frames); x = x / np.abs(x).max() * 0.98
    with wave.open(os.path.join(d, name + ".wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000); f.writeframes((x * 32767).astype("<i2").tobytes())
    meta = {"name": name, "owner": OWNER, "zh": zh, "family": "wavetable", "description": desc, "frames": len(frames), "frame": N,
            # bright：位置从 0 到 1 是越来越亮（up）、越来越暗（down），还是说不上（none）。换表的时候好知道要不要倒着读
            "bright": bright, "source": SRC, "made": {"date": DATE, "notes": made}}
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False, indent=2); print("wavetable", name, len(frames), "frames")
    return "yinse:wavetable/%s/%s" % (OWNER, name)

BASIC = table("basic", "基本波形", "The four basic shapes, one frame each: sine (position 0), triangle (1/3), saw (2/3), square (1). Between them the shapes cross-fade", [sine(), triangle(), saw(), square()], "up",
              "Sine by formula; triangle, saw and square summed from their harmonics up to the 1023rd.")
SAW_OPEN = table("saw-open", "打开的锯齿", "A saw that opens: 4 harmonics at position 0, 16 in the middle, all of them at 1 (three frames, cross-faded as the position moves). For plucks and anything whose brightness should follow an envelope", [saw(4), saw(16), saw()], "up",
                 "Three frames: saws of 4, 16 and 1023 harmonics.")
MORPH = table("sine-to-square", "正弦到方波", "From a sine through a dull saw and a full saw to a square. A bass table: dark and round at 0, hollow and buzzing at 1", [sine(), saw(6), saw(), square()], "up",
              "Sine, a saw of 6 harmonics, a full saw, a square: four frames.")
VOWELS = table("vowels", "元音", "Five vowel-like frames in a row (roughly a, o, e, i, u: two formant bumps each, on a 110 Hz fundamental). Swept, it talks",
               [vowel(800, 1200), vowel(500, 900), vowel(550, 1800), vowel(300, 2300), vowel(350, 800)], "none",
               "48 harmonics per frame with two Gaussian bumps at the formant frequencies of five vowels; five frames.")
GLASS = table("glass", "玻璃", "Glassy: mostly odd partials, thinning and shifting upward across the table. Pads, bells, anything that should shimmer",
              [additive([1, 0, 0.4, 0, 0.25, 0, 0.12, 0, 0.08]), additive([1, 0.3, 0, 0.5, 0, 0.2, 0.3, 0, 0, 0.15, 0, 0.1]), additive([0.6, 0, 1, 0, 0, 0.5, 0, 0.3, 0, 0, 0.25, 0, 0, 0.12])], "none",
              "Three hand-written harmonic tables of 9 to 14 partials; three frames.")
HOLLOW = table("hollow", "空心", "Hollow: from a triangle through a square to a dull saw. The lower voice of a pad, soft leads", [triangle(), square(), saw(10)], "up",
               "Triangle, square, a saw of 10 harmonics; three frames.")
WARM = table("warm-sine", "带一点泛音的正弦", "A sine that gains a little second, third and fourth harmonic across the table. For 808 basses and sub basses: position is how much it growls", [sine(), additive([1, 0.25, 0.12, 0.05])], "up",
             "A sine and a table of four harmonics (1, 0.25, 0.12, 0.05); two frames.")

# —— 模式 ——
ENV = lambda a=0.003, d=0.2, s=1.0, r=0.08, **k: {"attack": a, "decay": d, "sustain": s, "release": r, **k}
SAW_AT, SQ_AT = 2 / 3, 1.0
KIND = {"supersaw": "lead", "reese-bass": "bass", "wobble-bass": "bass", "growl-bass": "bass", "pluck": "pluck", "evolving-pad": "pad", "sync-lead": "lead",
        "808-bass": "bass", "808-sub": "bass", "808-punch": "bass", "fm-bell": "bell", "pwm-keys": "keys", "ring-bell": "bell", "sync-sweep-bass": "bass",
        "anthem-stack": "lead", "aurora-pad": "pad", "tape-keys": "keys", "dub-pluck": "pluck", "glass-choir": "pad"}
def synth(name, zh, desc, rng, swap, macros_doc, **body):
    d = os.path.join(ROOT, "instruments", "synth", OWNER, name); os.makedirs(d, exist_ok=True)
    # kind：做什么用的（选音色的时候按它分）：pad、keys、bass、lead、pluck、bell、fx
    p = {"format": "muser-yinse-synth", "version": 1, "name": name, "zh": zh, "description": desc, "kind": KIND[name], "range": rng, **body}
    json.dump(p, open(os.path.join(d, name + ".yinse.json"), "w"), ensure_ascii=False, indent=1)
    meta = {"name": name, "owner": OWNER, "zh": zh, "family": "synth", "description": desc, "source": SRC,
            # swap：换一张波表还成不成立（loose：换什么都行；tight：靠的就是这张表，不建议换），和一句话的说明
            "swap": swap, "macros": macros_doc, "made": {"date": DATE, "notes": "Written by hand as a muser-yinse-synth file; levelled so that a phrase at velocity 0.8 sits near -19 LUFS."}}
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False, indent=2); print("synth", name)

synth("supersaw", "超级锯齿", "Supersaw: two stacks of seven detuned saws an octave apart, wide. Trance and EDM leads and chords", [36, 96],
      {"fit": "loose", "note": "Any bright table works; a table with movement gives a different lead at every position (set position1 / position2)."},
      {"detune": "spreads the stacks further apart", "open": "opens the filter"},
      tables={"a": BASIC},
      osc=[{"table": "a", "position": SAW_AT, "level": 0.7, "unison": {"voices": 7, "detune": 0.22, "blend": 0.8, "spread": 0.9}},
           {"table": "a", "position": SAW_AT, "level": 0.45, "octave": 1, "unison": {"voices": 7, "detune": 0.3, "blend": 0.85, "spread": 1.0}}],
      filter={"model": "lp12", "cutoff": 5200, "resonance": 0.1, "keytrack": 0.4},
      env={"amp": ENV(0.008, 0.4, 0.85, 0.35)}, macros=[{"name": "detune", "value": 0.0}, {"name": "open", "value": 0.0}],
      mod=[{"source": "detune", "target": "osc1.detune", "amount": 0.5}, {"source": "detune", "target": "osc2.detune", "amount": 0.6}, {"source": "open", "target": "filter.cutoff", "amount": 2.0},
           {"source": "velocity", "target": "filter.cutoff", "amount": 0.6}],
      voice={"polyphony": 8}, level_db=0.3)

synth("reese-bass", "Reese 贝斯", "Reese bass: two detuned saws beating against each other under a low-pass that drifts slowly; drum and bass, garage. Mono with glide", [24, 60],
      {"fit": "loose", "note": "Any table rich in harmonics; the beating comes from the detune, not from the table."},
      {"growl": "opens the filter"},
      tables={"a": BASIC},
      osc=[{"table": "a", "position": SAW_AT, "level": 0.7, "unison": {"voices": 2, "detune": 0.14, "blend": 1.0, "spread": 0.3}},
           {"table": "a", "position": SAW_AT, "level": 0.6, "fine": -9, "unison": {"voices": 2, "detune": 0.2, "blend": 1.0, "spread": 0.5}}],
      sub={"wave": "sine", "level": 0.5, "octave": -1},
      filter={"model": "lp24", "cutoff": 420, "resonance": 0.25, "drive_db": 6, "keytrack": 0.3},
      env={"amp": ENV(0.006, 0.3, 0.9, 0.12)}, lfo=[{"shape": "triangle", "rate": 0.17, "retrigger": False}],
      macros=[{"name": "growl", "value": 0.0}],
      mod=[{"source": "lfo1", "target": "filter.cutoff", "amount": 0.7}, {"source": "growl", "target": "filter.cutoff", "amount": 2.5}],
      voice={"mono": True, "legato": True, "glide": 0.06}, level_db=3.3)

synth("wobble-bass", "Wobble 贝斯", "Wobble bass (dubstep): the table is swept while an LFO in time with the beat opens and shuts the filter, twice a beat. Mono with glide", [24, 60],
      {"fit": "loose", "note": "Best with a table that goes from dark to bright (the LFO sweeps half of it); with another table it is still a wobble, of another colour."},
      {"wobble": "how far the filter opens"},
      tables={"a": MORPH},
      osc=[{"table": "a", "level": 0.8, "position": 0.35, "unison": {"voices": 3, "detune": 0.1, "blend": 0.6, "spread": 0.4}, "random_phase": 0.0}],
      sub={"wave": "sine", "level": 0.6, "octave": -1},
      filter={"model": "lp24", "cutoff": 260, "resonance": 0.45, "drive_db": 8, "keytrack": 0.2},
      env={"amp": ENV(0.004, 0.2, 1.0, 0.06)}, lfo=[{"shape": [[0, 0], [0.5, 1], [1, 0]], "beats": 0.5, "retrigger": True, "bipolar": False}],
      macros=[{"name": "wobble", "value": 0.8}],
      mod=[{"source": "lfo1", "target": "filter.cutoff", "amount": 3.8}, {"source": "lfo1", "target": "osc1.position", "amount": 0.5}, {"source": "wobble", "target": "filter.cutoff", "amount": 0.8}],
      voice={"mono": True, "legato": True, "glide": 0.03}, level_db=1.3)

synth("growl-bass", "Growl 贝斯", "Growl bass: a table of vowels swept by an LFO once a beat, hard-synced and pushed into the filter; the talking, snarling bass of dubstep and neuro", [24, 60],
      {"fit": "tight", "note": "It talks because table 1 is a row of vowels. Another table whose frames differ strongly from one another growls too, in its own way; a table that only gets brighter does not."},
      {"talk": "moves the vowel by hand, on top of the LFO"},
      tables={"a": VOWELS, "b": BASIC},
      osc=[{"table": "a", "level": 0.8, "position": 0.1, "warp": {"mode": "sync", "amount": 0.08}, "unison": {"voices": 3, "detune": 0.08, "blend": 0.5, "spread": 0.5}, "random_phase": 0.0, "fm": 0.12},
           {"table": "b", "position": SAW_AT, "level": 0.25, "octave": 1, "random_phase": 0.0}],
      sub={"wave": "sine", "level": 0.55, "octave": -1},
      filter={"model": "lp24", "cutoff": 1500, "resonance": 0.35, "drive_db": 14, "keytrack": 0.2},
      env={"amp": ENV(0.004, 0.2, 1.0, 0.07)}, lfo=[{"shape": [[0, 0], [0.3, 1], [0.6, 0.2], [1, 0]], "beats": 1, "retrigger": True, "bipolar": False}],
      macros=[{"name": "talk", "value": 0.0}],
      mod=[{"source": "lfo1", "target": "osc1.position", "amount": 0.85}, {"source": "lfo1", "target": "osc1.warp", "amount": 0.25}, {"source": "lfo1", "target": "filter.cutoff", "amount": 1.2}, {"source": "talk", "target": "osc1.position", "amount": 0.9}],
      voice={"mono": True, "legato": True, "glide": 0.04}, level_db=-4.0)

synth("pluck", "拨弦合成音", "Pluck: the filter snaps shut in a tenth of a second while the table falls from bright to dull with it; house and trance arpeggios, melodies", [36, 96],
      {"fit": "loose", "note": "Wants a table that is bright at position 1 and dull at 0 (an envelope pulls the position down); with a table sorted the other way set \"reverse\" on the oscillators in a copy."},
      {"length": "lets it ring longer and brighter"},
      tables={"a": SAW_OPEN},
      osc=[{"table": "a", "level": 0.8, "position": 0.2, "unison": {"voices": 3, "detune": 0.07, "blend": 0.5, "spread": 0.7}},
           {"table": "a", "level": 0.3, "position": 0.5, "octave": 1, "fine": 4}],
      filter={"model": "lp24", "cutoff": 380, "resonance": 0.2, "keytrack": 0.6},
      env={"amp": ENV(0.002, 0.5, 0.0, 0.25, curve=4), "env2": ENV(0.001, 0.14, 0.0, 0.14, curve=5)},
      macros=[{"name": "length", "value": 0.0}],
      mod=[{"source": "env2", "target": "filter.cutoff", "amount": 4.2}, {"source": "env2", "target": "osc1.position", "amount": 0.7}, {"source": "velocity", "target": "filter.cutoff", "amount": 1.0}, {"source": "length", "target": "filter.cutoff", "amount": 2.0}],
      voice={"polyphony": 12}, level_db=6.6)

synth("evolving-pad", "流动的铺底", "Evolving pad: two tables moving slowly against each other, five voices each, a slow swell in; ambient, film, chords under a vocal", [36, 96],
      {"fit": "loose", "note": "Made for swapping: any two tables with some movement in them. Table 1 is the upper voice, table 2 sounds an octave lower."},
      {"travel": "how far table 1 travels"},
      tables={"a": GLASS, "b": HOLLOW},
      osc=[{"table": "a", "level": 0.6, "position": 0.2, "unison": {"voices": 5, "detune": 0.16, "blend": 0.8, "spread": 1.0}},
           {"table": "b", "level": 0.45, "position": 0.3, "octave": -1, "unison": {"voices": 5, "detune": 0.2, "blend": 0.8, "spread": 0.9}}],
      noise={"level": 0.015, "color": "pink"},
      filter={"model": "lp12", "cutoff": 2600, "resonance": 0.1, "keytrack": 0.3},
      env={"amp": ENV(0.9, 1.5, 0.85, 1.8, curve=1)}, lfo=[{"shape": "sine", "rate": 0.09, "retrigger": False}, {"shape": "triangle", "rate": 0.13, "retrigger": False}],
      macros=[{"name": "travel", "value": 0.5}],
      mod=[{"source": "lfo1", "target": "osc1.position", "amount": 0.4}, {"source": "lfo2", "target": "osc2.position", "amount": 0.4}, {"source": "lfo2", "target": "filter.cutoff", "amount": 0.6},
           {"source": "travel", "target": "osc1.position", "amount": 0.4}],
      voice={"polyphony": 10}, level_db=-2.9)

synth("sync-lead", "同步主音", "Sync lead: a saw hard-synced, the sweep of the sync following an envelope, with glide and a late vibrato; the screaming lead of electro and synthwave", [48, 96],
      {"fit": "loose", "note": "Any table: the sync reads it up to eight times a cycle, which makes a lead out of almost anything."},
      {"scream": "pushes the sync further (so does the mod wheel)"},
      tables={"a": BASIC},
      osc=[{"table": "a", "position": SAW_AT, "level": 0.8, "warp": {"mode": "sync", "amount": 0.15}, "unison": {"voices": 2, "detune": 0.06, "blend": 1.0, "spread": 0.4}, "random_phase": 0.0},
           {"table": "a", "position": SQ_AT, "level": 0.25, "octave": -1, "random_phase": 0.0}],
      filter={"model": "lp12", "cutoff": 3200, "resonance": 0.2, "keytrack": 0.5},
      env={"amp": ENV(0.004, 0.3, 0.9, 0.15), "env2": ENV(0.002, 0.45, 0.25, 0.2)}, lfo=[{"shape": "sine", "rate": 5.6, "delay": 0.3, "rise": 0.4}],
      macros=[{"name": "scream", "value": 0.0}],
      mod=[{"source": "env2", "target": "osc1.warp", "amount": 0.35}, {"source": "wheel", "target": "osc1.warp", "amount": 0.4}, {"source": "scream", "target": "osc1.warp", "amount": 0.5}, {"source": "lfo1", "target": "pitch", "amount": 0.18}],
      voice={"mono": True, "legato": True, "glide": 0.05}, level_db=4.7)

synth("808-bass", "808 贝斯", "808 bass: a sine that drops nine semitones in the first few hundredths of a second (the knock) and then rings for seconds, pushed a little into saturation; trap and hip-hop. Overlapping notes slide", [24, 55],
      {"fit": "tight", "note": "It is an 808 because the table is a sine. With another table it is a long, punchy bass of another kind."},
      {"dirt": "moves the table towards its harmonics: more growl"},
      tables={"a": WARM},
      osc=[{"table": "a", "level": 1.0, "position": 0.15, "random_phase": 0.0, "phase": 0.0}],
      filter={"model": "lp12", "cutoff": 900, "resonance": 0.0, "drive_db": 9, "keytrack": 0.3},
      env={"amp": ENV(0.002, 2.6, 0.0, 0.25, curve=2.2), "env2": ENV(0.0, 0.045, 0.0, 0.045, curve=4)},
      macros=[{"name": "dirt", "value": 0.0}],
      mod=[{"source": "env2", "target": "pitch", "amount": 9.0}, {"source": "dirt", "target": "osc1.position", "amount": 0.85}, {"source": "velocity", "target": "level", "amount": 0.2}],
      voice={"mono": True, "legato": True, "glide": 0.09}, velocity=0.3, level_db=0.5)

# 808 的另外两种：干净的长低音、短而硬的
synth("808-sub", "808 纯低音", "808 sub: the clean one - a pure sine with a small knock that rings long and stays out of the way; under a busy beat, R&B, the slides of drill. Overlapping notes slide", [24, 55],
      {"fit": "tight", "note": "A sine is the point."},
      {},
      tables={"a": WARM},
      osc=[{"table": "a", "level": 1.0, "position": 0.0, "random_phase": 0.0, "phase": 0.0}],
      filter={"model": "lp12", "cutoff": 500, "resonance": 0.0, "drive_db": 2, "keytrack": 0.3},
      env={"amp": ENV(0.003, 4.0, 0.0, 0.3, curve=1.6), "env2": ENV(0.0, 0.03, 0.0, 0.03, curve=4)},
      mod=[{"source": "env2", "target": "pitch", "amount": 5.0}, {"source": "velocity", "target": "level", "amount": 0.2}],
      voice={"mono": True, "legato": True, "glide": 0.14}, velocity=0.3, level_db=0.5)

synth("808-punch", "808 硬的", "808 punch: short and hard - a deep knock (the pitch falls an octave in a few hundredths of a second), driven into the filter until it barks, gone within a beat; "
      "trap and drill where the 808 is the kick. Overlapping notes slide", [24, 55],
      {"fit": "tight", "note": "With another table it is a short distorted bass of another kind."},
      {"dirt": "more harmonics before the drive: a harder bark"},
      tables={"a": WARM},
      osc=[{"table": "a", "level": 1.0, "position": 0.3, "random_phase": 0.0, "phase": 0.0}],
      filter={"model": "lp24", "cutoff": 1400, "resonance": 0.1, "drive_db": 20, "keytrack": 0.3},
      env={"amp": ENV(0.001, 0.7, 0.0, 0.12, curve=2.6), "env2": ENV(0.0, 0.05, 0.0, 0.05, curve=4.5)},
      macros=[{"name": "dirt", "value": 0.3}],
      mod=[{"source": "env2", "target": "pitch", "amount": 12.0}, {"source": "env2", "target": "filter.cutoff", "amount": 1.5}, {"source": "dirt", "target": "osc1.position", "amount": 0.7},
           {"source": "velocity", "target": "level", "amount": 0.2}],
      voice={"mono": True, "legato": True, "glide": 0.06}, velocity=0.3, level_db=0.5)

synth("fm-bell", "调频钟", "FM bell: a sine whose phase is driven by a second sine a twelfth and more above it, the drive falling away as the note rings; bells, electric-piano-like keys, music boxes", [48, 108],
      {"fit": "tight", "note": "Both tables should stay sines (or nearly): frequency modulation of richer waves turns to noise quickly."},
      {"metal": "how hard the carrier is driven"},
      tables={"a": BASIC},
      osc=[{"table": "a", "position": 0.0, "level": 0.9, "fm": 0.2, "random_phase": 0.0},
           {"table": "a", "position": 0.0, "level": 0.0, "semi": 19, "fine": 6, "random_phase": 0.0}],
      env={"amp": ENV(0.002, 2.2, 0.0, 0.9, curve=3), "env2": ENV(0.001, 0.9, 0.1, 0.5, curve=4)},
      macros=[{"name": "metal", "value": 0.3}],
      mod=[{"source": "env2", "target": "osc1.fm", "amount": 0.7}, {"source": "metal", "target": "osc1.fm", "amount": 1.2}, {"source": "velocity", "target": "osc1.fm", "amount": 0.5}],
      voice={"polyphony": 12}, level_db=-0.3)

synth("pwm-keys", "脉宽键盘", "PWM keys: a square squeezed and released by a slow LFO (pulse-width modulation) under a soft low-pass; the chorused keys and brass pads of the eighties", [36, 96],
      {"fit": "loose", "note": "Any table: the squeeze plays it in a part of the cycle and leaves the rest silent, which thins and animates whatever is there."},
      {"squeeze": "how thin the pulse gets"},
      tables={"a": BASIC},
      osc=[{"table": "a", "position": SQ_AT, "level": 0.7, "warp": {"mode": "squeeze", "amount": 0.3}, "unison": {"voices": 3, "detune": 0.09, "blend": 0.6, "spread": 0.8}},
           {"table": "a", "position": SQ_AT, "level": 0.35, "octave": -1, "warp": {"mode": "squeeze", "amount": 0.45}}],
      filter={"model": "lp24", "cutoff": 1900, "resonance": 0.15, "keytrack": 0.5},
      env={"amp": ENV(0.02, 0.6, 0.8, 0.4), "env2": ENV(0.03, 0.7, 0.3, 0.4)}, lfo=[{"shape": "triangle", "rate": 0.7, "retrigger": False}, {"shape": "sine", "rate": 0.45, "retrigger": False}],
      macros=[{"name": "squeeze", "value": 0.0}],
      mod=[{"source": "lfo1", "target": "osc1.warp", "amount": 0.25}, {"source": "lfo2", "target": "osc2.warp", "amount": 0.25}, {"source": "env2", "target": "filter.cutoff", "amount": 1.6}, {"source": "squeeze", "target": "osc1.warp", "amount": 0.4}],
      voice={"polyphony": 10}, level_db=1.5)

# —— 用上环形调制、振荡器同步、层的三件 ——
synth("ring-bell", "环形调制的钟", "Ring-modulated bell: two sines multiplied, a fifth and a bit apart, so what sounds is their sum and difference - clangorous, between a bell and a gong. Gamelan-like melodies, alarms, glassy accents", [48, 96],
      {"fit": "tight", "note": "Keep both tables near a sine: ring modulation of rich waves is a wall of noise."},
      {"clang": "moves the second sine away from the fifth: more out of tune, more gong"},
      tables={"a": BASIC},
      # 两个正弦相乘，出来的是两边频率的差和和：一个高八度、一个再高五度，差正好是写的那个音
      osc=[{"table": "a", "position": 0.0, "level": 0.9, "ring": 0.85, "octave": 1, "random_phase": 0.0},
           {"table": "a", "position": 0.0, "level": 0.2, "octave": 1, "semi": 7, "fine": 9, "random_phase": 0.0}],
      env={"amp": ENV(0.002, 2.6, 0.0, 1.2, curve=3), "env2": ENV(0.001, 0.5, 0.0, 0.3, curve=4)},
      macros=[{"name": "clang", "value": 0.0}],
      mod=[{"source": "clang", "target": "osc2.pitch", "amount": 5.0}, {"source": "env2", "target": "osc1.ring", "amount": 0.15}, {"source": "velocity", "target": "osc1.level", "amount": 0.2}],
      voice={"polyphony": 12}, level_db=1.7)

synth("sync-sweep-bass", "同步扫动贝斯", "Sync-sweep bass: a saw locked to a second oscillator at the note's pitch while its own pitch falls from two octaves up - the tearing, vowel-like sweep of oscillator sync, as a bass. Electro, techno, breaks", [24, 60],
      {"fit": "loose", "note": "Table 1 is what gets torn: any table works, brighter ones tear harder. Table 2 only sets the pitch and is not heard."},
      {"tear": "how far up the sweep starts"},
      tables={"a": BASIC},
      osc=[{"table": "a", "position": SAW_AT, "level": 0.8, "sync": True, "semi": 5, "random_phase": 0.0},
           {"table": "a", "position": 0.0, "level": 0.0, "random_phase": 0.0}],
      sub={"wave": "sine", "level": 0.5, "octave": -1},
      filter={"model": "lp24", "cutoff": 1800, "resonance": 0.2, "drive_db": 6, "keytrack": 0.3},
      env={"amp": ENV(0.004, 0.3, 0.9, 0.08), "env2": ENV(0.001, 0.35, 0.0, 0.2, curve=2.5)},
      macros=[{"name": "tear", "value": 0.4}],
      mod=[{"source": "env2", "target": "osc1.pitch", "amount": 14.0}, {"source": "tear", "target": "osc1.pitch", "amount": 14.0}, {"source": "env2", "target": "filter.cutoff", "amount": 1.2}],
      voice={"mono": True, "legato": False, "glide": 0.0}, level_db=2.3)

synth("anthem-stack", "叠起来的主音", "Anthem stack: three instruments in one - the supersaw, the pluck an octave above it for an edge on every note, and an 808 under everything below middle C. One hand plays a whole drop", [36, 96],
      {"fit": "loose", "note": "Each layer's tables can be swapped: table1 is the supersaw's; write 2.table1 for the pluck's."},
      {"open": "opens the supersaw", "length": "lets the pluck ring"},
      layers=[{"base": "yinse:synth/cloudbeer/supersaw"},
              {"base": "yinse:synth/cloudbeer/pluck", "transpose": 12, "gain_db": -5},
              {"base": "yinse:synth/cloudbeer/808-bass", "transpose": -12, "gain_db": -4, "keys": [0, 59]}],
      level_db=-1.7)

# —— 层 + 效果器 + 发送：一件音色里的整条路（每层自己的效果器 → 相加 → 公共的；旁边一路辅助的，各层照 send 分过去） ——
EPIANO, HVOICE = "yinse:wavetable/akwf/epiano", "yinse:wavetable/akwf/hvoice"
HALL = lambda s, size=0.85, damp=0.45: {"type": "reverb", "mix": 1.0, "decay_seconds": s, "size": size, "damping": damp}

synth("aurora-pad", "极光铺底", "Aurora pad: the evolving pad through a chorus, and above it a glass voice an octave up whose echoes come back another octave higher (a shimmer). Both feed a six-second hall on the side. Ambient, film, long chords", [36, 96],
      {"fit": "loose", "note": "table1 / table2 are the pad's two tables; 2.table1 is the glass voice on top."},
      {"travel": "how far the pad's table travels"},
      layers=[{"base": "yinse:synth/cloudbeer/evolving-pad", "effects": [{"type": "chorus", "rate_hz": 0.3, "depth_ms": 4, "mix": 0.4, "voices": 4}], "send": 0.45},
              {"tables": {"a": GLASS}, "osc": [{"table": "a", "level": 0.5, "position": 0.6, "octave": 1, "unison": {"voices": 3, "detune": 0.1, "blend": 0.7, "spread": 1.0}}],
               "filter": {"model": "lp12", "cutoff": 5200, "resonance": 0.05, "keytrack": 0.3}, "env": {"amp": ENV(1.6, 1.0, 0.8, 2.4, curve=1)},
               "lfo": [{"shape": "sine", "rate": 0.07, "retrigger": False}], "mod": [{"source": "lfo1", "target": "osc1.position", "amount": 0.35}],
               "voice": {"polyphony": 10}, "gain_db": -9,
               "effects": [{"type": "granular_delay", "position_ms": 320, "spray_ms": 120, "grain_ms": 110, "density_hz": 24, "pitch_semitones": 12, "mix": 0.6}], "send": 0.5, "send_pre": True}],
      effects=[{"type": "widener", "width": 1.4, "bass_mono_hz": 150}],
      aux=[HALL(6.0, 0.92, 0.4)], level_db=-4.0)

synth("tape-keys", "磁带电钢", "Tape keys: an electric-piano table with a tremolo that goes from side to side; played hard, an FM bell joins on top (the tine). The whole thing through a worn tape, a small room on the side. Lo-fi, neo-soul chords", [36, 96],
      {"fit": "loose", "note": "table1 is the piano's table: any table with a strong fundamental."},
      {},
      layers=[{"tables": {"a": EPIANO}, "osc": [{"table": "a", "level": 0.8, "position": 0.35, "unison": {"voices": 2, "detune": 0.05, "blend": 0.5, "spread": 0.4}}],
               "sub": {"wave": "sine", "level": 0.25, "octave": 0},
               "filter": {"model": "lp12", "cutoff": 1500, "resonance": 0.08, "keytrack": 0.5}, "env": {"amp": ENV(0.003, 1.8, 0.22, 0.35), "env2": ENV(0.0, 0.5, 0.0, 0.3)},
               "mod": [{"source": "env2", "target": "filter.cutoff", "amount": 1.6}, {"source": "velocity", "target": "filter.cutoff", "amount": 1.4}, {"source": "velocity", "target": "osc1.position", "amount": 0.3}],
               "voice": {"polyphony": 10}, "velocity": 0.9,
               "effects": [{"type": "tremolo", "rate_hz": 4.6, "depth": 0.3, "stereo_phase": 0.5}], "send": 0.22},
              {"base": "yinse:synth/cloudbeer/fm-bell", "gain_db": -13, "velocities": [0.7, 1.0], "send": 0.3}],
      effects=[{"type": "tape", "drive_db": 5, "wow_cents": 9, "flutter_cents": 2}, {"type": "eq", "shape": "high_shelf", "frequency": 6000, "gain_db": -4}],
      aux=[HALL(1.3, 0.45, 0.6)], level_db=2.4)

synth("dub-pluck", "回声拨弦", "Dub pluck: the pluck with a dark echo on the dotted eighth that jumps from side to side, a clean sub under everything below E3, and a slow phaser into a hall on the side (fed from before the echo, so the hall stays clear). Dub, reggae stabs, techno chords", [36, 96],
      {"fit": "loose", "note": "table1 is the pluck's table."},
      {"length": "lets the pluck ring"},
      layers=[{"base": "yinse:synth/cloudbeer/pluck", "effects": [{"type": "delay", "time_beats": 0.75, "feedback": 0.55, "mix": 0.4, "tone_hz": 2400, "ping_pong": 1.0}], "send": 0.35, "send_pre": True},
              {"base": "yinse:synth/cloudbeer/808-sub", "gain_db": -7, "keys": [0, 52]}],
      aux=[{"type": "phaser", "rate_hz": 0.15, "feedback": 0.5, "mix": 0.6, "stages": 6}, HALL(2.6, 0.7, 0.55)], level_db=-1.7)

synth("glass-choir", "玻璃合唱", "Glass choir: a slow choir of voice-like waves, nine voices wide, with ring-modulated bells an octave above that are heard mostly as their scattered, pitched echoes. A long bright hall on the side. Intros, endings, the quiet part", [36, 96],
      {"fit": "loose", "note": "table1 is the choir's table (any vowel-like table); the bells are the second layer."},
      {"open": "opens the choir"},
      layers=[{"tables": {"a": HVOICE}, "osc": [{"table": "a", "level": 0.7, "position": 0.3, "unison": {"voices": 9, "detune": 0.18, "blend": 0.85, "spread": 1.0}}],
               "noise": {"level": 0.02, "color": "pink"},
               "filter": {"model": "lp12", "cutoff": 2200, "resonance": 0.1, "keytrack": 0.4}, "env": {"amp": ENV(0.7, 1.2, 0.85, 1.6, curve=1)},
               "lfo": [{"shape": "sine", "rate": 0.11, "retrigger": False}], "macros": [{"name": "open", "value": 0.0}],
               "mod": [{"source": "lfo1", "target": "osc1.position", "amount": 0.25}, {"source": "open", "target": "filter.cutoff", "amount": 2.0}, {"source": "velocity", "target": "filter.cutoff", "amount": 0.6}],
               "voice": {"polyphony": 10},
               "effects": [{"type": "chorus", "rate_hz": 0.5, "depth_ms": 5, "mix": 0.35, "voices": 6, "delay_ms": 22}], "send": 0.5},
              {"base": "yinse:synth/cloudbeer/ring-bell", "transpose": 12, "gain_db": -14,
               "effects": [{"type": "granular_delay", "position_ms": 400, "spray_ms": 250, "grain_ms": 80, "density_hz": 18, "pitch_semitones": 7, "pitch_spray": 5, "mix": 0.85}], "send": 0.8}],
      effects=[{"type": "widener", "width": 1.3, "bass_mono_hz": 150}],
      aux=[HALL(7.5, 0.95, 0.3)], level_db=-0.3)
