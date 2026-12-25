#!/usr/bin/env python3
"""波表合成器的第二批：经典的合成器音色（按"一听就认得的那一类"做的，不是照哪一台机器的某个预置）。
都是写出来的配方：用的是第一批的那几张波表（scripts/synth.py）和 AKWF 里的两张，没有采样。Apache-2.0。
名字说的是声音，不用别家的型号。用到三四个振荡器或 `by` 的写 "version": 2（要 muser 0.10.1 以上）。

  uv run python scripts/classics.py                 写出全部（音量用 scripts/classics.levels.json 里量好的）
  zsh -c 'source ~/.env; uv run python scripts/classics.py --calibrate'   每件弹一段，量响度，把 level_db 调到约 -19 LUFS，记进 levels.json，再写一遍
  zsh -c 'source ~/.env; uv run python scripts/classics.py --audition <文件夹>'   每件出一段试听（wav），按类分文件夹
然后  uv run python scripts/index.py"""
import json, math, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OWNER = "cloudbeer"; DATE = "2026-12-19"
SRC = {"title": "Written for muser: recipes over formula wavetables, no samples", "author": "cloudbeer", "license": "Apache-2.0"}
W = lambda n, owner=OWNER: "yinse:wavetable/%s/%s" % (owner, n)
BASIC, SAW_OPEN, MORPH, VOWELS, GLASS, HOLLOW, WARM = W("basic"), W("saw-open"), W("sine-to-square"), W("vowels"), W("glass"), W("hollow"), W("warm-sine")
HVOICE = W("hvoice", "akwf")
SIN, TRI, SAW, SQ = 0.0, 1 / 3, 2 / 3, 1.0      # 基本波形那张表上的位置
LEVELS_FILE = os.path.join(ROOT, "scripts", "classics.levels.json")
LEVELS = json.load(open(LEVELS_FILE)) if os.path.exists(LEVELS_FILE) else {}
ALL = []                                         # (名字, 类, 音域)：校音量、出试听用

ENV = lambda a=0.003, d=0.2, s=1.0, r=0.08, **k: {"attack": a, "decay": d, "sustain": s, "release": r, **k}
U = lambda voices, detune, blend=0.7, spread=0.8: {"voices": voices, "detune": detune, "blend": blend, "spread": spread}
M = lambda source, target, amount: {"source": source, "target": target, "amount": amount}
F = lambda model, cutoff, resonance=0.1, **k: {"model": model, "cutoff": cutoff, "resonance": resonance, **k}
def O(position, level, table="a", **k): return {"table": table, "position": position, "level": level, **k}
def ratio(r):
    """另一个振荡器的频率是这一个的 r 倍：写成八度、半音、音分。"""
    st = 12 * math.log2(r); o = math.floor(st / 12); rest = st - 12 * o; semi = round(rest); fine = round((rest - semi) * 100, 2)
    return {k: v for k, v in (("octave", o), ("semi", semi), ("fine", fine)) if v}
HALL = lambda s, size=0.8, damp=0.5, mix=1.0: {"type": "reverb", "mix": mix, "decay_seconds": s, "size": size, "damping": damp}
ECHO = lambda beats=0.75, fb=0.4, mix=0.25, tone=3500, pp=1.0: {"type": "delay", "time_beats": beats, "feedback": fb, "mix": mix, "tone_hz": tone, "ping_pong": pp}
CHORUS = lambda mix=0.4, voices=3, rate=0.5, depth=4: {"type": "chorus", "rate_hz": rate, "depth_ms": depth, "mix": mix, "voices": voices}

def synth(name, zh, kind, desc, rng, fit, macros_doc, *, version=None, date=DATE, **body):
    d = os.path.join(ROOT, "instruments", "synth", OWNER, name); os.makedirs(d, exist_ok=True)
    oscs = body.get("osc", [])
    v2 = len(oscs) > 2 or any("by" in o for o in oscs) or len(body.get("arp", {}).get("steps", [])) > 64
    body = dict(body); body["level_db"] = round(body.get("level_db", 0.0) + LEVELS.get(name, 0.0), 1)
    if "aux" in body and "layers" not in body:
        # 带辅助效果器（发送）的：文件里要写成"一层 + 旁边一路"——这一层就是整件音色，它的效果器、发送跟着它；琶音器、总音量在外面
        outer = {k: body.pop(k) for k in ("aux", "level_db", "arp") if k in body}
        body = {"layers": [body], **outer}
    p = {"format": "muser-yinse-synth", "version": version or (2 if v2 else 1), "name": name, "zh": zh, "description": desc, "kind": kind, "range": rng, **body}
    json.dump(p, open(os.path.join(d, name + ".yinse.json"), "w"), ensure_ascii=False, indent=1)
    meta = {"name": name, "owner": OWNER, "zh": zh, "family": "synth", "description": desc, "source": SRC,
            "swap": {"fit": fit[0], "note": fit[1]}, "macros": macros_doc,
            "made": {"date": date, "notes": "Written by hand as a muser-yinse-synth file, after the usual way such a sound is built on a synthesizer; levelled so that a phrase at velocity 0.8 sits near -19 LUFS."
                     + (" Needs muser 0.10.2 or later." if version == 3 else " Needs muser 0.10.1 or later (more than two oscillators)." if v2 else "")}}
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False, indent=2)
    ALL.append((name, kind, rng, bool(body.get("arp")), body.get("voice", {}).get("mono", False)))
LOOSE = lambda note="Any table rich in harmonics.": ("loose", note)
TIGHT = lambda note: ("tight", note)
SINES = TIGHT("Keep the tables sines (or nearly): frequency modulation of richer waves turns to noise quickly.")
MONO = lambda glide=0.05, legato=True: {"mono": True, "legato": legato, "glide": glide}

# ================================================================ 贝斯
synth("acid-bass", "酸性贝斯", "bass", "Acid bass: one saw into a resonant 24 dB low-pass that an envelope snaps open and shut on every note; accented (hard) notes open it further, overlapping notes slide. "
      "The squelching line of acid house and techno. Mono", [24, 60], LOOSE("A saw or a square: position 0.67 is the saw, 1 the square."),
      {"squelch": "opens the filter and lets the envelope dig deeper", "square": "from the saw to the square"},
      tables={"a": BASIC}, osc=[O(SAW, 0.9, random_phase=0.0)],
      filter=F("lp24", 260, 0.78, drive_db=8, keytrack=0.3), env={"amp": ENV(0.002, 0.25, 0.75, 0.05), "env2": ENV(0.001, 0.18, 0.0, 0.12, curve=3)},
      macros=[{"name": "squelch", "value": 0.3}, {"name": "square", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 2.6), M("velocity", "filter.cutoff", 1.8), M("squelch", "filter.cutoff", 2.4), M("square", "osc1.position", 0.333)],
      voice=MONO(0.07), velocity=0.5)

synth("round-bass", "圆润的模拟贝斯", "bass", "Round analog bass: three oscillators - two saws a few cents apart and a square an octave below - into a 24 dB low-pass that closes quickly after the attack. "
      "The fat mono bass of seventies funk and synth-pop. Mono with glide", [24, 60], LOOSE(),
      {"open": "opens the filter", "bite": "more resonance: a sharper edge on the attack"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, random_phase=0.0), O(SAW, 0.6, fine=8, random_phase=0.0), O(SQ, 0.5, octave=-1, random_phase=0.0)],
      filter=F("lp24", 380, 0.22, drive_db=5, keytrack=0.35), env={"amp": ENV(0.003, 0.3, 0.85, 0.09), "env2": ENV(0.001, 0.22, 0.15, 0.15, curve=2.5)},
      macros=[{"name": "open", "value": 0.0}, {"name": "bite", "value": 0.4}],
      mod=[M("env2", "filter.cutoff", 1.4), M("bite", "filter.resonance", 0.45), M("open", "filter.cutoff", 2.5), M("velocity", "filter.cutoff", 0.8)],
      voice=MONO(0.05))

synth("fm-bass", "调频贝斯", "bass", "FM bass: a sine whose phase is driven by a sine at the same pitch, itself driven by one a twelfth higher; the drive falls away within a fifth of a second, "
      "so every note starts with a hard, woody knock and ends round. The slap-like bass of eighties pop and nineties house", [24, 60], SINES,
      {"knock": "how hard the attack is driven"},
      tables={"a": BASIC}, osc=[O(SIN, 0.9, fm=0.12, random_phase=0.0), O(SIN, 0.0, fm=0.1, random_phase=0.0), O(SIN, 0.0, **ratio(3), random_phase=0.0)],
      sub={"wave": "sine", "level": 0.3, "octave": -1},
      env={"amp": ENV(0.002, 0.9, 0.35, 0.1, curve=2), "env2": ENV(0.0, 0.2, 0.08, 0.1, curve=3)},
      macros=[{"name": "knock", "value": 0.4}],
      mod=[M("env2", "osc1.fm", 0.45), M("env2", "osc2.fm", 0.35), M("knock", "osc1.fm", 0.5), M("velocity", "osc1.fm", 0.35)],
      voice={"polyphony": 4})

synth("rubber-bass", "橡皮贝斯", "bass", "Rubber bass: a square with a little saw under a low-pass with some resonance that an envelope pulls shut, and the pitch dips into every note - short, bouncy, round. "
      "Electro-funk and boogie lines. Mono", [24, 60], LOOSE(),
      {"quack": "more resonance: the filter talks as it closes", "open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SQ, 0.7, random_phase=0.0), O(SAW, 0.35, octave=-1, random_phase=0.0)],
      filter=F("lp24", 300, 0.42, drive_db=4, keytrack=0.4), env={"amp": ENV(0.002, 0.28, 0.4, 0.07, curve=2), "env2": ENV(0.001, 0.16, 0.0, 0.1, curve=2.5), "env3": ENV(0.0, 0.05, 0.0, 0.05, curve=3)},
      macros=[{"name": "quack", "value": 0.2}, {"name": "open", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 2.8), M("env3", "pitch", 2.0), M("quack", "filter.resonance", 0.4), M("open", "filter.cutoff", 2.0), M("velocity", "filter.cutoff", 1.0)],
      voice=MONO(0.03, False))

synth("organ-bass", "风琴贝斯", "bass", "Organ bass: three sines - the note, its octave and the twelfth above - with a short click at the start, like a drawbar organ's lowest keys. "
      "The bouncing bass of nineties house and garage", [24, 64], TIGHT("Sines: it is an organ because the three oscillators are the first three drawbars."),
      {"upper": "more of the octave and the twelfth"},
      tables={"a": BASIC}, osc=[O(SIN, 0.9, random_phase=0.0), O(SIN, 0.45, octave=1, random_phase=0.0), O(SIN, 0.2, **ratio(3), random_phase=0.0)],
      noise={"level": 0.0, "color": "white"}, filter=F("lp12", 2400, 0.0, drive_db=6, keytrack=0.3),
      env={"amp": ENV(0.002, 0.12, 0.8, 0.06), "env2": ENV(0.0, 0.025, 0.0, 0.02, curve=3)},
      macros=[{"name": "upper", "value": 0.3}],
      mod=[M("env2", "noise.level", 0.25), M("env2", "osc3.level", 0.5), M("upper", "osc2.level", 0.5), M("upper", "osc3.level", 0.4)],
      voice={"polyphony": 4})

synth("octave-bass", "八度贝斯", "bass", "Octave bass: a saw and a narrow pulse an octave above it under a low-pass that closes fast; made for lines that jump between a note and its octave. Disco, italo, synthwave", [24, 64],
      LOOSE(), {"open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.75, random_phase=0.0, unison=U(2, 0.05, 1.0, 0.3)), O(SQ, 0.4, octave=1, warp={"mode": "squeeze", "amount": 0.35}, random_phase=0.0)],
      filter=F("lp24", 520, 0.28, drive_db=3, keytrack=0.45), env={"amp": ENV(0.002, 0.35, 0.55, 0.08, curve=2), "env2": ENV(0.001, 0.2, 0.1, 0.12, curve=3)},
      macros=[{"name": "open", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 2.3), M("open", "filter.cutoff", 2.2), M("velocity", "filter.cutoff", 1.0)],
      voice={"polyphony": 4})

# ================================================================ 主音
synth("chip-lead", "芯片方波主音", "lead", "Chip lead: a bare square wave, no filter, a little vibrato after the note has been held a moment. The lead of eight-bit game music; fast arpeggios and trills suit it. Mono",
      [48, 96], TIGHT("A square (or a pulse: turn `thin`)."), {"thin": "narrows the pulse: from a square to a nasal quarter and eighth pulse"},
      tables={"a": BASIC}, osc=[O(SQ, 0.8, warp={"mode": "squeeze", "amount": 0.0}, random_phase=0.0)],
      env={"amp": ENV(0.001, 0.05, 0.9, 0.03)}, lfo=[{"shape": "triangle", "rate": 6.0, "delay": 0.25, "rise": 0.2}],
      macros=[{"name": "thin", "value": 0.0}],
      mod=[M("lfo1", "pitch", 0.22), M("thin", "osc1.warp", 0.7)],
      voice=MONO(0.0, False), velocity=0.3)

synth("glide-lead", "滑音锯齿主音", "lead", "Glide lead: three saws - two a few cents apart and one an octave below - through a 24 dB low-pass with a slow envelope, sliding from note to note, with a vibrato that comes in on held notes; the modulation wheel opens the filter. "
      "The singing mono lead of progressive rock and fusion solos", [36, 96], LOOSE(),
      {"open": "opens the filter", "bark": "more resonance and a harder attack on the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, random_phase=0.3), O(SAW, 0.55, fine=7, random_phase=0.3), O(SAW, 0.4, octave=-1, random_phase=0.3)],
      filter=F("lp24", 1500, 0.3, drive_db=4, keytrack=0.5), env={"amp": ENV(0.006, 0.3, 0.9, 0.12), "env2": ENV(0.01, 0.5, 0.3, 0.2)},
      lfo=[{"shape": "sine", "rate": 5.4, "delay": 0.35, "rise": 0.5}],
      macros=[{"name": "open", "value": 0.0}, {"name": "bark", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 1.5), M("lfo1", "pitch", 0.12), M("wheel", "filter.cutoff", 1.5), M("open", "filter.cutoff", 2.2), M("bark", "filter.resonance", 0.4), M("velocity", "filter.cutoff", 0.8)],
      voice=MONO(0.09))

synth("funk-worm", "放克蠕虫主音", "lead", "Funk worm: a high, thin saw-and-sine line that slides a long way between notes, with a slow wide vibrato. The whining lead that winds over west-coast hip-hop and P-funk. Mono", [48, 100],
      LOOSE("A saw or a sine; brighter tables whine harder."), {"whine": "from the sine towards the saw, and opens the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.45, random_phase=0.0), O(SIN, 0.6, random_phase=0.0)],
      filter=F("lp12", 2400, 0.25, keytrack=0.6), env={"amp": ENV(0.01, 0.2, 0.9, 0.1)}, lfo=[{"shape": "sine", "rate": 5.0, "delay": 0.2, "rise": 0.4}],
      macros=[{"name": "whine", "value": 0.3}],
      mod=[M("lfo1", "pitch", 0.3), M("whine", "osc1.level", 0.4), M("whine", "filter.cutoff", 1.5)],
      voice=MONO(0.16))

synth("hoover", "Hoover 主音", "lead", "Hoover: three stacks of detuned, pulse-width-modulated saws an octave apart, the pitch swooping up into every note, through a chorus. "
      "The roaring, vacuum-cleaner lead of early nineties rave and hardcore", [36, 84], LOOSE(),
      {"roar": "more detune: wider and rougher", "open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(5, 0.32, 0.9, 1.0), warp={"mode": "squeeze", "amount": 0.15}), O(SAW, 0.5, octave=-1, unison=U(3, 0.3, 0.9, 0.8), warp={"mode": "squeeze", "amount": 0.25}),
                               O(SAW, 0.4, octave=1, unison=U(3, 0.35, 0.9, 1.0))],
      filter=F("lp12", 4200, 0.15, drive_db=6, keytrack=0.3), env={"amp": ENV(0.01, 0.3, 0.9, 0.2), "env2": ENV(0.0, 0.16, 0.0, 0.1, curve=1.5)},
      lfo=[{"shape": "triangle", "rate": 1.3, "retrigger": False}, {"shape": "sine", "rate": 0.9, "retrigger": False}],
      macros=[{"name": "roar", "value": 0.0}, {"name": "open", "value": 0.0}],
      mod=[M("env2", "pitch", -7.0), M("lfo1", "osc1.warp", 0.15), M("lfo2", "osc2.warp", 0.2), M("roar", "osc1.detune", 0.4), M("roar", "osc3.detune", 0.4), M("open", "filter.cutoff", 1.5)],
      effects=[CHORUS(0.5, 4, 0.8, 6)], voice={"polyphony": 6})

synth("whistle-lead", "口哨主音", "lead", "Whistle lead: a sine with a breath of filtered noise around it, a slow start and a gentle vibrato that comes in late. Spaghetti-western whistles, eerie film melodies, the solo voice of a quiet song. Mono",
      [60, 108], TIGHT("A sine."), {"breath": "more air around the note"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, random_phase=0.0), O(TRI, 0.08, octave=1, random_phase=0.0)],
      noise={"level": 0.05, "color": "white"}, filter=F("lp12", 1900, 0.3, keytrack=1.0),
      env={"amp": ENV(0.06, 0.2, 0.9, 0.18), "env2": ENV(0.0, 0.12, 0.0, 0.1)}, lfo=[{"shape": "sine", "rate": 5.2, "delay": 0.4, "rise": 0.6}],
      macros=[{"name": "breath", "value": 0.3}],
      mod=[M("lfo1", "pitch", 0.16), M("env2", "noise.level", 0.2), M("env2", "pitch", -0.6), M("breath", "noise.level", 0.25)],
      voice=MONO(0.05))

synth("hollow-lead", "空心主音", "lead", "Hollow lead: a wave of odd harmonics only - woody and hollow like a clarinet - under a soft low-pass, with breath-like vibrato. Mellow solos, new-age and game melodies. Mono",
      [43, 96], LOOSE("A table of odd harmonics (a square, a triangle): even harmonics fill the hollow in."), {"reed": "from a triangle towards a square: brighter, reedier"},
      tables={"a": HOLLOW}, osc=[O(0.25, 0.8, random_phase=0.0)], noise={"level": 0.012, "color": "pink"},
      filter=F("lp12", 1900, 0.12, keytrack=0.6), env={"amp": ENV(0.03, 0.25, 0.85, 0.12), "env2": ENV(0.02, 0.3, 0.4, 0.15)},
      lfo=[{"shape": "sine", "rate": 5.0, "delay": 0.3, "rise": 0.5}], macros=[{"name": "reed", "value": 0.2}],
      mod=[M("lfo1", "pitch", 0.14), M("env2", "filter.cutoff", 0.9), M("reed", "osc1.position", 0.5), M("velocity", "filter.cutoff", 0.9)],
      voice=MONO(0.04))

synth("feedback-lead", "反馈主音", "lead", "Feedback lead: a sine that modulates itself - with no feedback it is a sine, with more it turns into a saw and then into a scream; the modulation wheel and hard playing push it. "
      "A lead that goes from flute-soft to tearing under the hand. Mono", [43, 96], TIGHT("A sine: the feedback makes the harmonics."),
      {"edge": "more feedback: from a sine to a saw to a scream"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, fm=0.05, by=1, random_phase=0.0), O(SIN, 0.3, octave=-1, random_phase=0.0)],
      filter=F("lp12", 6000, 0.1, keytrack=0.4), env={"amp": ENV(0.005, 0.3, 0.9, 0.12), "env2": ENV(0.002, 0.4, 0.3, 0.2)},
      lfo=[{"shape": "sine", "rate": 5.5, "delay": 0.3, "rise": 0.4}], macros=[{"name": "edge", "value": 0.35}],
      mod=[M("edge", "osc1.fm", 0.22), M("env2", "osc1.fm", 0.06), M("wheel", "osc1.fm", 0.12), M("velocity", "osc1.fm", 0.08), M("lfo1", "pitch", 0.12)],
      voice=MONO(0.05))

# ================================================================ 铺底
synth("string-machine", "弦乐机", "pad", "String machine: two stacks of saws an octave apart, a soft start, through a thick three-phase-like chorus. The string ensemble keyboards of the seventies: disco pads, ballads, anything that needs strings that are obviously a synthesizer",
      [36, 96], LOOSE(), {"bow": "darker and softer"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(3, 0.12, 0.8, 0.9)), O(SAW, 0.4, octave=1, unison=U(3, 0.15, 0.8, 1.0))],
      filter=F("lp12", 3600, 0.05, keytrack=0.4), env={"amp": ENV(0.18, 0.5, 0.9, 0.55, curve=1)},
      macros=[{"name": "bow", "value": 0.0}], mod=[M("velocity", "filter.cutoff", 0.5), M("bow", "filter.cutoff", -0.6)],
      effects=[{"type": "eq", "shape": "highpass", "frequency": 140}, CHORUS(0.6, 6, 0.7, 5)], voice={"polyphony": 12})

synth("warm-pad", "暖的慢铺底", "pad", "Warm pad: three saws a few cents apart under a dark 24 dB low-pass that breathes slowly, a slow swell in and a long tail. The pad that sits under everything without being noticed", [36, 96],
      LOOSE(), {"open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.5, unison=U(3, 0.14, 0.8, 0.9)), O(SAW, 0.45, fine=-8, unison=U(2, 0.1, 0.8, 0.7)), O(TRI, 0.4, octave=-1)],
      filter=F("lp24", 850, 0.12, keytrack=0.35), env={"amp": ENV(0.9, 1.2, 0.85, 2.2, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.12, "retrigger": False}], macros=[{"name": "open", "value": 0.0}],
      mod=[M("lfo1", "filter.cutoff", 0.5), M("open", "filter.cutoff", 2.5), M("velocity", "filter.cutoff", 0.6)],
      effects=[CHORUS(0.35, 3, 0.3, 4)], voice={"polyphony": 10})

synth("choir-pad", "合唱铺底", "pad", "Choir pad: vowel-shaped waves, seven voices wide, drifting slowly between 'ah' and 'oh', with a little breath. Synthetic choirs behind a chorus, hymn-like chords", [41, 88],
      TIGHT("A table of vowels: the drift between frames is what makes it sing."), {"vowel": "moves the vowel by hand"},
      tables={"a": VOWELS}, osc=[O(0.1, 0.7, unison=U(7, 0.17, 0.85, 1.0)), O(0.3, 0.3, octave=1, unison=U(3, 0.12, 0.8, 0.8))],
      noise={"level": 0.02, "color": "pink"}, filter=F("lp12", 2800, 0.08, keytrack=0.4), env={"amp": ENV(0.45, 0.8, 0.9, 1.3, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.09, "retrigger": False}, {"shape": "triangle", "rate": 0.13, "retrigger": False}], macros=[{"name": "vowel", "value": 0.0}],
      mod=[M("lfo1", "osc1.position", 0.12), M("lfo2", "osc2.position", 0.15), M("vowel", "osc1.position", 0.8), M("vowel", "osc2.position", 0.6)],
      effects=[CHORUS(0.3, 4, 0.4, 5)], aux=[HALL(3.2, 0.8, 0.45)], send=0.35, voice={"polyphony": 10})

synth("sweep-pad", "扫频铺底", "pad", "Sweep pad: saws under a resonant low-pass that a slow LFO opens and closes once every eight beats, through a phaser. The moving pad of seventies space music and of every build-up", [36, 96],
      LOOSE(), {"depth": "how far the sweep goes"},
      tables={"a": BASIC}, osc=[O(SAW, 0.55, unison=U(5, 0.18, 0.85, 1.0)), O(SQ, 0.3, octave=-1, unison=U(2, 0.1, 0.8, 0.6))],
      filter=F("lp24", 500, 0.5, keytrack=0.3), env={"amp": ENV(0.5, 1.0, 0.9, 1.6, curve=1)},
      lfo=[{"shape": "sine", "beats": 8, "retrigger": False, "bipolar": False}], macros=[{"name": "depth", "value": 0.5}],
      mod=[M("lfo1", "filter.cutoff", 2.2), M("depth", "filter.cutoff", 1.6)],
      effects=[{"type": "phaser", "rate_hz": 0.2, "feedback": 0.45, "mix": 0.45, "stages": 6}], voice={"polyphony": 10})

synth("pwm-pad", "脉宽铺底", "pad", "PWM pad: three pulse waves whose widths are moved by three slow LFOs at different speeds - thick and always in motion without a chorus. The lush pad of early eighties polysynths", [36, 96],
      LOOSE("Any table: the squeeze thins and animates whatever is there."), {"open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SQ, 0.55, warp={"mode": "squeeze", "amount": 0.35}, pan=-0.35), O(SQ, 0.55, fine=6, warp={"mode": "squeeze", "amount": 0.4}, pan=0.35),
                               O(SQ, 0.4, octave=-1, warp={"mode": "squeeze", "amount": 0.3})],
      filter=F("lp24", 1700, 0.15, keytrack=0.45), env={"amp": ENV(0.35, 0.8, 0.9, 1.2, curve=1), "env2": ENV(0.5, 1.0, 0.5, 1.0)},
      lfo=[{"shape": "triangle", "rate": 0.31, "retrigger": False}, {"shape": "triangle", "rate": 0.23, "retrigger": False}, {"shape": "sine", "rate": 0.17, "retrigger": False}],
      macros=[{"name": "open", "value": 0.0}],
      mod=[M("lfo1", "osc1.warp", 0.3), M("lfo2", "osc2.warp", 0.3), M("lfo3", "osc3.warp", 0.25), M("env2", "filter.cutoff", 0.8), M("open", "filter.cutoff", 2.2)],
      voice={"polyphony": 10})

synth("dark-drone", "黑暗的低音铺底", "pad", "Dark drone: low saws and a sub under a nearly closed filter with some resonance that moves very slowly, a bed of noise, a long swell and a long tail. Tension under a scene, intros, the floor of an ambient track",
      [24, 72], LOOSE(), {"open": "opens the filter: from a rumble to a growl"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(3, 0.2, 0.9, 0.8)), O(SAW, 0.45, octave=-1, fine=5, unison=U(2, 0.12, 0.9, 0.5))],
      sub={"wave": "sine", "level": 0.4, "octave": -1}, noise={"level": 0.04, "color": "pink"},
      filter=F("lp24", 280, 0.4, drive_db=6, keytrack=0.2), env={"amp": ENV(1.8, 1.5, 0.9, 3.5, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.05, "retrigger": False}, {"shape": "triangle", "rate": 0.08, "retrigger": False}], macros=[{"name": "open", "value": 0.0}],
      mod=[M("lfo1", "filter.cutoff", 0.9), M("lfo2", "osc1.detune", 0.15), M("open", "filter.cutoff", 2.5)],
      aux=[HALL(5.0, 0.9, 0.6)], send=0.3, voice={"polyphony": 8})

synth("bell-pad", "钟声铺底", "pad", "Bell pad: every note starts with a glassy FM bell and turns into a slow warm pad under it. The digital-meets-analog pad of late eighties ballads and new age", [36, 96],
      LOOSE("table1 is the pad's; the bell is the first layer."), {"open": "opens the pad"},
      layers=[{"base": "yinse:synth/cloudbeer/fm-bell", "gain_db": -9, "send": 0.5},
              {"base": "yinse:synth/cloudbeer/warm-pad", "gain_db": -2, "send": 0.3}],
      aux=[HALL(3.5, 0.85, 0.45)])

# ================================================================ 键盘
synth("fm-epiano", "调频电钢", "keys", "FM electric piano: two pairs of sines - one pair makes the body (a sine driven by a sine at its own pitch), the other the tine (a sine driven by one fourteen times higher, gone in a tenth of a second). "
      "Played harder it gets brighter and barks. The electric piano of eighties ballads", [36, 96], SINES,
      {"tine": "more of the bell-like attack", "bark": "drives the body harder"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, fm=0.06, by=2, random_phase=0.0), O(SIN, 0.0, random_phase=0.0), O(SIN, 0.3, fm=0.05, by=4, random_phase=0.0), O(SIN, 0.0, **ratio(14), random_phase=0.0)],
      env={"amp": ENV(0.002, 2.4, 0.0, 0.35, curve=2.2), "env2": ENV(0.0, 1.2, 0.15, 0.3, curve=2.5), "env3": ENV(0.0, 0.12, 0.0, 0.1, curve=3)},
      macros=[{"name": "tine", "value": 0.4}, {"name": "bark", "value": 0.2}],
      mod=[M("env2", "osc1.fm", 0.18), M("velocity", "osc1.fm", 0.22), M("bark", "osc1.fm", 0.3), M("env3", "osc3.fm", 0.3), M("tine", "osc3.level", 0.3), M("velocity", "osc3.level", 0.25)],
      effects=[{"type": "tremolo", "rate_hz": 4.8, "depth": 0.22, "stereo_phase": 0.5}, CHORUS(0.25, 2, 0.6, 3)], voice={"polyphony": 12}, velocity=0.9)

synth("analog-brass", "模拟铜管", "keys", "Analog brass: two saws a few cents apart under a 24 dB low-pass that opens a moment after the key goes down - the 'blat' of a horn section - and the pitch leans up into the note. "
      "Stabs and fanfares of eighties pop and funk", [36, 90], LOOSE(),
      {"blow": "opens the filter further and faster", "swell": "a slower, softer start"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(2, 0.08, 1.0, 0.6)), O(SAW, 0.55, fine=-7, unison=U(2, 0.06, 1.0, 0.6))],
      filter=F("lp24", 700, 0.12, drive_db=3, keytrack=0.5), env={"amp": ENV(0.02, 0.3, 0.9, 0.18), "env2": ENV(0.07, 0.45, 0.55, 0.2, curve=1), "env3": ENV(0.0, 0.09, 0.0, 0.05)},
      macros=[{"name": "blow", "value": 0.3}, {"name": "swell", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 2.4), M("env3", "pitch", -0.35), M("blow", "filter.cutoff", 1.5), M("velocity", "filter.cutoff", 1.2), M("swell", "filter.cutoff", -1.0)],
      effects=[CHORUS(0.2, 2, 0.5, 3)], voice={"polyphony": 10})

synth("synth-organ", "合成风琴", "keys", "Synth organ: four sines as four drawbars - the sub-octave, the note, the octave and the twelfth - with a key click, through a rotating speaker. Gospel and rock organ chords, reggae skanks", [36, 96],
      TIGHT("Sines: each oscillator is one drawbar."), {"upper": "pulls out the two upper drawbars"},
      tables={"a": BASIC}, osc=[O(SIN, 0.55, octave=-1, random_phase=0.0), O(SIN, 0.7, random_phase=0.0), O(SIN, 0.4, octave=1, random_phase=0.0), O(SIN, 0.25, **ratio(3), random_phase=0.0)],
      noise={"level": 0.0, "color": "white"}, filter=F("lp12", 5200, 0.0, drive_db=5, keytrack=0.2),
      env={"amp": ENV(0.002, 0.1, 1.0, 0.04), "env2": ENV(0.0, 0.02, 0.0, 0.02, curve=3)},
      macros=[{"name": "upper", "value": 0.3}],
      mod=[M("upper", "osc3.level", 0.4), M("upper", "osc4.level", 0.45), M("env2", "noise.level", 0.12), M("env2", "osc4.level", 0.3)],
      effects=[{"type": "rotary", "rate_hz": 6.2, "depth": 0.6, "spread": 0.8, "mix": 0.8}], voice={"polyphony": 12}, velocity=0.15)

synth("clav-keys", "Clav 键盘", "keys", "Clav keys: a narrow pulse through a band-pass that snaps, short and wiry, brighter when hit harder. The percussive keyboard of funk riffs; play it with both hands like a drum", [36, 90],
      LOOSE("A pulse or a saw; the band-pass makes it wiry."), {"bite": "moves the band-pass up: thinner and more biting"},
      tables={"a": BASIC}, osc=[O(SQ, 0.8, warp={"mode": "squeeze", "amount": 0.55}, random_phase=0.0), O(SAW, 0.25, octave=1, random_phase=0.0)],
      filter=F("bp12", 1100, 0.35, keytrack=0.7), env={"amp": ENV(0.001, 0.55, 0.0, 0.06, curve=2.5), "env2": ENV(0.0, 0.09, 0.0, 0.06, curve=3)},
      macros=[{"name": "bite", "value": 0.3}],
      mod=[M("env2", "filter.cutoff", 1.8), M("velocity", "filter.cutoff", 1.4), M("bite", "filter.cutoff", 1.5)],
      voice={"polyphony": 10}, velocity=0.9)

synth("poly-keys", "八十年代复音键盘", "keys", "Poly keys: a saw and a pulse under a 24 dB low-pass with a plucked envelope that leaves some of the note ringing, through a chorus. The all-purpose keyboard sound of early eighties polysynths: comping chords, hooks",
      [36, 96], LOOSE(), {"open": "opens the filter", "ring": "lets more of the note ring after the pluck"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(2, 0.07, 1.0, 0.6)), O(SQ, 0.45, warp={"mode": "squeeze", "amount": 0.3}, fine=5)],
      filter=F("lp24", 650, 0.2, keytrack=0.5), env={"amp": ENV(0.003, 0.7, 0.55, 0.3), "env2": ENV(0.001, 0.35, 0.2, 0.3, curve=2)},
      macros=[{"name": "open", "value": 0.0}, {"name": "ring", "value": 0.3}],
      mod=[M("env2", "filter.cutoff", 2.6), M("velocity", "filter.cutoff", 1.2), M("open", "filter.cutoff", 2.0), M("ring", "filter.cutoff", 1.0)],
      effects=[CHORUS(0.45, 3, 0.6, 4)], voice={"polyphony": 10})

synth("rave-stab", "Rave 和弦刺音", "keys", "Rave stab: one key plays a whole minor chord - three saws at the root, the minor third and the fifth - short, bright and hard. The sampled-chord stab of early nineties rave, house and hardcore: one finger, parallel chords",
      [36, 84], LOOSE("Any bright table; the chord is in the tuning of the three oscillators."), {"major": "raises the third: a major chord", "length": "longer stabs"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(3, 0.12, 0.9, 0.8)), O(SAW, 0.55, semi=3, unison=U(3, 0.12, 0.9, 0.9)), O(SAW, 0.55, semi=7, unison=U(3, 0.12, 0.9, 1.0))],
      filter=F("lp12", 2600, 0.15, drive_db=5, keytrack=0.3), env={"amp": ENV(0.002, 0.3, 0.0, 0.12, curve=2), "env2": ENV(0.0, 0.2, 0.0, 0.1, curve=2)},
      macros=[{"name": "major", "value": 0.0}, {"name": "length", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 1.6), M("major", "osc2.pitch", 1.0), M("length", "filter.cutoff", 1.0), M("velocity", "filter.cutoff", 0.8)],
      effects=[HALL(1.2, 0.5, 0.5, 0.14)], voice={"polyphony": 6})

synth("soft-keys", "柔和的键盘", "keys", "Soft keys: a triangle with a sine under it, a soft hammer of a start and a long fall, barely any brightness. A felt-piano-like keyboard for quiet chords and lullabies", [36, 96],
      LOOSE("A dull table (a triangle, a soft sine)."), {"felt": "darker and softer still"},
      tables={"a": BASIC}, osc=[O(TRI, 0.8, unison=U(2, 0.04, 0.5, 0.4)), O(SIN, 0.45, octave=-1, random_phase=0.0)],
      filter=F("lp12", 1400, 0.0, keytrack=0.6), env={"amp": ENV(0.006, 2.2, 0.0, 0.5, curve=2), "env2": ENV(0.0, 0.4, 0.0, 0.3, curve=2)},
      macros=[{"name": "felt", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 1.2), M("velocity", "filter.cutoff", 1.6), M("felt", "filter.cutoff", -1.2)],
      aux=[HALL(1.6, 0.5, 0.6)], send=0.2, voice={"polyphony": 12}, velocity=0.9)

# ================================================================ 拨弦、钟
synth("synth-harp", "合成竖琴", "pluck", "Synth harp: a pluck whose brightness falls away over a second, soft-edged, with an echo that answers from the other side. Glissandos, arpeggiated chords, the sparkle on top of a ballad", [36, 96],
      LOOSE("Wants a table that is bright at position 1 and dull at 0."), {"length": "lets it ring longer"},
      tables={"a": SAW_OPEN}, osc=[O(0.15, 0.8, unison=U(2, 0.05, 0.5, 0.6)), O(0.3, 0.25, octave=1, fine=3)],
      filter=F("lp12", 700, 0.1, keytrack=0.7), env={"amp": ENV(0.002, 1.6, 0.0, 0.6, curve=2.5), "env2": ENV(0.001, 0.5, 0.0, 0.4, curve=3)},
      macros=[{"name": "length", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 3.2), M("env2", "osc1.position", 0.5), M("velocity", "filter.cutoff", 1.0), M("length", "filter.cutoff", 1.5)],
      effects=[ECHO(0.5, 0.3, 0.18, 3200)], aux=[HALL(2.2, 0.7, 0.5)], send=0.25, voice={"polyphony": 14})

synth("arp-pluck", "琶音短拨弦", "pluck", "Arp pluck: five detuned saws, gone in a sixth of a second, bright and wide. Made to be played fast - sixteenth-note arpeggios of trance and progressive house; an echo fills the gaps", [36, 96],
      LOOSE(), {"length": "longer and brighter notes"},
      tables={"a": BASIC}, osc=[O(SAW, 0.7, unison=U(5, 0.2, 0.85, 1.0)), O(SAW, 0.3, octave=1, unison=U(3, 0.22, 0.85, 1.0))],
      filter=F("lp24", 450, 0.22, keytrack=0.5), env={"amp": ENV(0.002, 0.3, 0.0, 0.16, curve=3), "env2": ENV(0.001, 0.13, 0.0, 0.12, curve=3.5)},
      macros=[{"name": "length", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 4.0), M("velocity", "filter.cutoff", 0.8), M("length", "filter.cutoff", 2.0)],
      effects=[ECHO(0.75, 0.42, 0.22, 4000)], voice={"polyphony": 12})

synth("kalimba", "卡林巴味的", "bell", "Kalimba-like: a sine with a short, inharmonic clank at the start (a second sine about five and a half times higher drives it for a few hundredths of a second) and a quick, soft fall. Thumb-piano patterns, gentle ostinatos",
      [48, 96], SINES, {"clank": "keeps some of the metallic clank ringing through the note"},
      tables={"a": BASIC}, osc=[O(SIN, 0.9, random_phase=0.0), O(SIN, 0.0, **ratio(5.43), random_phase=0.0)],
      env={"amp": ENV(0.001, 0.9, 0.0, 0.3, curve=3), "env2": ENV(0.0, 0.06, 0.0, 0.05, curve=3)},
      macros=[{"name": "clank", "value": 0.0}],
      mod=[M("env2", "osc1.fm", 0.3), M("clank", "osc1.fm", 0.1), M("env2", "osc2.level", 0.12), M("velocity", "osc1.fm", 0.2)],
      aux=[HALL(1.4, 0.5, 0.5)], send=0.18, voice={"polyphony": 12})

synth("tubular-bell", "管钟", "bell", "Tubular bell: a sine driven by a sine three and a half times higher - the ratio that gives the hollow, churchy clang of a struck tube - ringing for seconds. Chimes on the downbeat, endings, carol-like melodies",
      [48, 96], SINES, {"strike": "how hard it is struck: more clang"},
      tables={"a": BASIC}, osc=[O(SIN, 0.85, fm=0.1, random_phase=0.0), O(SIN, 0.12, **ratio(3.5), random_phase=0.0)],
      env={"amp": ENV(0.002, 4.5, 0.0, 2.0, curve=2.5), "env2": ENV(0.0, 2.5, 0.0, 1.5, curve=2.5)},
      macros=[{"name": "strike", "value": 0.4}],
      mod=[M("env2", "osc1.fm", 0.28), M("strike", "osc1.fm", 0.3), M("velocity", "osc1.fm", 0.25)],
      aux=[HALL(3.0, 0.85, 0.4)], send=0.3, voice={"polyphony": 12})

synth("music-box", "音乐盒", "bell", "Music box: high, tiny and bright - a sine an octave up with a short metallic ping from a sine seven times higher, and a little of the written note under it, falling quickly. Lullabies, wind-up melodies, the innocent tune in a dark scene",
      [48, 96], SINES, {"ping": "more of the metallic ping"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, octave=1, fm=0.04, random_phase=0.0), O(SIN, 0.05, **ratio(14), random_phase=0.0), O(SIN, 0.25, random_phase=0.0)],
      env={"amp": ENV(0.001, 1.3, 0.0, 0.5, curve=3), "env2": ENV(0.0, 0.25, 0.0, 0.2, curve=3)},
      macros=[{"name": "ping", "value": 0.4}],
      mod=[M("env2", "osc1.fm", 0.22), M("ping", "osc1.fm", 0.25), M("velocity", "osc1.fm", 0.15)],
      aux=[HALL(1.8, 0.6, 0.4)], send=0.22, voice={"polyphony": 14})

synth("crystal-bell", "水晶钟", "bell", "Crystal bell: two sines ring-modulated and a third driving them from far above - cold, glittering, long - with echoes that scatter upward. The shimmer over an intro, ice and starlight in a film cue",
      [48, 100], SINES, {"frost": "more of the high glitter"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, ring=0.5, fm=0.03, by=2, octave=1, random_phase=0.0), O(SIN, 0.15, fm=0.04, by=3, **ratio(2.76), random_phase=0.0), O(SIN, 0.0, **ratio(9.1), random_phase=0.0)],
      env={"amp": ENV(0.002, 3.5, 0.0, 2.2, curve=3), "env2": ENV(0.0, 0.8, 0.0, 0.6, curve=3)},
      macros=[{"name": "frost", "value": 0.3}],
      mod=[M("env2", "osc2.fm", 0.25), M("frost", "osc2.fm", 0.3), M("env2", "osc1.fm", 0.1), M("velocity", "osc1.fm", 0.1)],
      effects=[{"type": "granular_delay", "position_ms": 350, "spray_ms": 200, "grain_ms": 90, "density_hz": 16, "pitch_semitones": 12, "mix": 0.3}], aux=[HALL(5.0, 0.9, 0.3)], send=0.4, voice={"polyphony": 12})

synth("marimba-synth", "合成马林巴", "bell", "Synth marimba: a sine with a woody knock - driven for a few hundredths of a second by a sine two octaves up, where a marimba bar's second partial is - and a short, round fall. Mallet patterns, minimal-music ostinatos",
      [36, 96], SINES, {"wood": "a harder mallet"},
      tables={"a": BASIC}, osc=[O(SIN, 0.9, fm=0.03, random_phase=0.0), O(SIN, 0.06, **ratio(4), random_phase=0.0)],
      env={"amp": ENV(0.001, 0.7, 0.0, 0.25, curve=3.5), "env2": ENV(0.0, 0.05, 0.0, 0.05, curve=3)},
      macros=[{"name": "wood", "value": 0.4}],
      mod=[M("env2", "osc1.fm", 0.35), M("wood", "osc1.fm", 0.3), M("velocity", "osc1.fm", 0.3), M("env2", "osc2.level", 0.15)],
      aux=[HALL(1.2, 0.5, 0.6)], send=0.15, voice={"polyphony": 12})

synth("vibes-synth", "合成颤音琴", "bell", "Synth vibes: a sine with a soft metallic start (a sine two octaves up drives it briefly) that rings for seconds, its level rising and falling slowly from side to side like a vibraphone's motor. Jazz chords, lounge, dreamy arpeggios",
      [41, 96], SINES, {"mallet": "a harder mallet"},
      tables={"a": BASIC}, osc=[O(SIN, 0.85, fm=0.02, random_phase=0.0), O(SIN, 0.04, **ratio(4), random_phase=0.0)],
      env={"amp": ENV(0.002, 3.2, 0.0, 0.9, curve=2.5), "env2": ENV(0.0, 0.2, 0.0, 0.2, curve=3)},
      macros=[{"name": "mallet", "value": 0.3}],
      mod=[M("env2", "osc1.fm", 0.2), M("mallet", "osc1.fm", 0.3), M("velocity", "osc1.fm", 0.2)],
      effects=[{"type": "tremolo", "rate_hz": 5.0, "depth": 0.35, "stereo_phase": 0.5}], aux=[HALL(2.0, 0.7, 0.45)], send=0.25, voice={"polyphony": 12})

# ================================================================ 一按就走的（带琶音器 / 音序）
synth("berlin-seq", "柏林学派音序", "bass", "Berlin sequence: hold one key and an eight-step line of saw plucks runs under it, with an echo on the dotted eighth that doubles its speed; hold another key and the line moves there. "
      "The hypnotic sequencer bass of seventies electronic music. Play long notes and change them slowly", [24, 72], LOOSE(),
      {"open": "opens the filter: the sequence comes forward"},
      tables={"a": BASIC}, osc=[O(SAW, 0.75, random_phase=0.0), O(SQ, 0.35, octave=-1, random_phase=0.0)],
      filter=F("lp24", 420, 0.3, keytrack=0.4), env={"amp": ENV(0.002, 0.22, 0.0, 0.1, curve=2.5), "env2": ENV(0.001, 0.12, 0.0, 0.1, curve=3)},
      macros=[{"name": "open", "value": 0.2}],
      mod=[M("env2", "filter.cutoff", 2.8), M("open", "filter.cutoff", 2.5), M("velocity", "filter.cutoff", 1.2)],
      arp={"on": True, "mode": "up", "rate": 0.25, "gate": 0.6, "octaves": 1, "steps": [1, 0.6, 0.8, 0.6, 1, 0.6, 0.9, 0.7], "transpose": [0, 0, 12, 0, 7, 0, 12, 10]},
      effects=[ECHO(0.75, 0.4, 0.28, 2600)], voice={"polyphony": 6})

synth("trance-gate", "Trance 门控铺底", "pad", "Trance gate: a wide supersaw chord chopped into sixteenth notes by an LFO in time with the beat. Hold a chord and it pumps; the build-up and breakdown pad of trance", [36, 96],
      LOOSE(), {"open": "opens the filter", "chop": "how deep the gate cuts (1 = silence between the steps; lower, the chord sounds through and only pumps)"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(7, 0.24, 0.85, 1.0)), O(SAW, 0.4, octave=1, unison=U(5, 0.28, 0.85, 1.0))],
      filter=F("lp12", 3000, 0.12, keytrack=0.4), env={"amp": ENV(0.01, 0.4, 0.9, 0.4)},
      lfo=[{"shape": [[0, 1], [0.55, 1], [0.6, 0], [1, 0]], "beats": 0.25, "retrigger": False, "bipolar": False}],
      macros=[{"name": "open", "value": 0.0}, {"name": "chop", "value": 1.0}],
      mod=[M("lfo1", "level", 1.0), M("chop", "level", -1.0), M("open", "filter.cutoff", 2.0), M("velocity", "filter.cutoff", 0.6)],
      effects=[ECHO(0.75, 0.35, 0.2, 5000)], voice={"polyphony": 8})

synth("octave-arp-bass", "八度跳的贝斯", "bass", "Octave-jump bass: hold a key and it jumps between the note and its octave in sixteenth notes. The motor of eighties synth-pop and italo disco; change the held note with the chords", [24, 64],
      LOOSE(), {"open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.75, random_phase=0.0, unison=U(2, 0.05, 1.0, 0.3)), O(SQ, 0.35, warp={"mode": "squeeze", "amount": 0.3}, random_phase=0.0)],
      filter=F("lp24", 600, 0.25, drive_db=3, keytrack=0.45), env={"amp": ENV(0.002, 0.2, 0.3, 0.06, curve=2), "env2": ENV(0.001, 0.12, 0.0, 0.1, curve=3)},
      macros=[{"name": "open", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 2.2), M("open", "filter.cutoff", 2.2), M("velocity", "filter.cutoff", 1.0)],
      arp={"on": True, "mode": "up", "rate": 0.25, "gate": 0.7, "octaves": 1, "steps": [1, 0.7, 0.85, 0.7], "transpose": [0, 12, 0, 12]}, voice={"polyphony": 4})

synth("bell-rain", "钟声的雨", "bell", "Bell rain: hold a chord and its notes fall at random over three octaves as small FM bells, sixteenth notes with a long echo. Sparkle over a pad, the sound of a music box left running", [48, 96],
      SINES, {"metal": "brighter, harder bells"},
      tables={"a": BASIC}, osc=[O(SIN, 0.85, fm=0.08, random_phase=0.0), O(SIN, 0.0, **ratio(3.01), random_phase=0.0)],
      env={"amp": ENV(0.002, 1.1, 0.0, 0.7, curve=3), "env2": ENV(0.0, 0.4, 0.0, 0.3, curve=3)},
      macros=[{"name": "metal", "value": 0.3}],
      mod=[M("env2", "osc1.fm", 0.3), M("metal", "osc1.fm", 0.4), M("velocity", "osc1.fm", 0.2)],
      arp={"on": True, "mode": "random", "rate": 0.25, "gate": 0.9, "octaves": 3, "steps": [1, 0.6, 0, 0.8, 0.5, 0, 0.9, 0.6]},
      effects=[ECHO(0.75, 0.5, 0.35, 5000)], aux=[HALL(4.0, 0.9, 0.35)], send=0.35, voice={"polyphony": 12})

# ================================================================ 音效
synth("riser", "上升", "fx", "Riser: hold a key for four to eight beats - noise through a band-pass and a saw both climb two octaves while they get louder and brighter. Let go on the downbeat. The lift before a drop", [36, 72],
      LOOSE(), {"noise": "more noise, less tone"},
      tables={"a": BASIC}, osc=[O(SAW, 0.4, unison=U(5, 0.3, 0.9, 1.0))], noise={"level": 0.5, "color": "white"},
      filter=F("bp12", 500, 0.45), env={"amp": ENV(3.5, 0.1, 1.0, 0.05, curve=0.6), "env2": ENV(4.0, 0.1, 1.0, 0.05, curve=1)},
      macros=[{"name": "noise", "value": 0.4}],
      mod=[M("env2", "pitch", 24.0), M("env2", "filter.cutoff", 3.5), M("noise", "noise.level", 0.5), M("noise", "osc1.level", -0.3)],
      effects=[HALL(1.5, 0.6, 0.4, 0.2)], voice={"polyphony": 2})

synth("downer", "下降", "fx", "Downer: strike a key and a detuned saw falls two octaves over two seconds through a closing filter, with a tail of reverb. The drop after the peak, the end of a phrase, something powering down", [36, 84],
      LOOSE(), {"length": "a slower, longer fall"},
      tables={"a": BASIC}, osc=[O(SAW, 0.7, unison=U(5, 0.3, 0.9, 1.0)), O(SQ, 0.3, octave=-1)], noise={"level": 0.1, "color": "pink"},
      filter=F("lp24", 300, 0.3), env={"amp": ENV(0.005, 2.2, 0.0, 2.2, curve=1.5), "env2": ENV(0.0, 2.0, 0.0, 2.0, curve=1.5)},
      macros=[{"name": "length", "value": 0.0}],
      mod=[M("env2", "pitch", 24.0), M("env2", "filter.cutoff", 4.5), M("length", "filter.cutoff", 0.5)],
      effects=[HALL(2.5, 0.8, 0.4, 0.25)], voice={"polyphony": 2})

synth("wind", "风", "fx", "Wind: pink noise through a band-pass with resonance that two slow LFOs move unevenly up and down, louder as it rises. Hold a key (higher keys, a higher wind): a storm under a scene, an empty street, the air before the beat comes in",
      [36, 84], LOOSE("Not a table: it is noise through the filter."), {"howl": "more resonance: from air to a whistle"},
      tables={"a": BASIC}, osc=[O(SIN, 0.0)], noise={"level": 0.9, "color": "pink"},
      filter=F("bp12", 700, 0.45, keytrack=1.0), env={"amp": ENV(1.2, 0.5, 1.0, 2.0, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.13, "retrigger": False}, {"shape": "triangle", "rate": 0.31, "retrigger": False}],
      macros=[{"name": "howl", "value": 0.2}],
      mod=[M("lfo1", "filter.cutoff", 1.1), M("lfo2", "filter.cutoff", 0.5), M("lfo1", "level", 0.4), M("howl", "filter.resonance", 0.45)],
      effects=[{"type": "widener", "width": 1.5, "bass_mono_hz": 120}, HALL(2.0, 0.7, 0.5, 0.2)], voice={"polyphony": 3})

synth("laser", "激光", "fx", "Laser: the pitch falls three octaves in a seventh of a second - 'pew'. Game sound effects, disco toms' cousin, fills", [48, 96],
      LOOSE(), {"length": "a slower fall"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, sync=True, random_phase=0.0), O(SIN, 0.4, random_phase=0.0)],
      filter=F("lp12", 6000, 0.2), env={"amp": ENV(0.001, 0.22, 0.0, 0.1, curve=2), "env2": ENV(0.0, 0.14, 0.0, 0.1, curve=2.5)},
      macros=[{"name": "length", "value": 0.0}],
      mod=[M("env2", "pitch", 36.0), M("env2", "osc1.pitch", 12.0), M("length", "pitch", 6.0)],
      effects=[ECHO(0.5, 0.3, 0.15, 5000)], voice={"polyphony": 4})

synth("siren", "警报", "fx", "Siren: a saw that slides up and down a fourth and back, once every two beats, as long as the key is held, into a long echo. Dub sirens, rave signals, alarms", [48, 84],
      LOOSE(), {},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, random_phase=0.0), O(SQ, 0.25, random_phase=0.0)],
      filter=F("lp12", 3000, 0.3, keytrack=0.5), env={"amp": ENV(0.01, 0.1, 1.0, 0.25)},
      lfo=[{"shape": "triangle", "beats": 2, "retrigger": True}],
      mod=[M("lfo1", "pitch", 2.5), M("lfo1", "filter.cutoff", 0.6)],
      effects=[ECHO(0.75, 0.55, 0.35, 2500), HALL(2.0, 0.7, 0.5, 0.15)], voice=MONO(0.0, False))

synth("sub-boom", "低音轰响", "fx", "Sub boom: a sine that falls an octave and a half into a long, low ring, with a burst of noise at the start and a dark hall behind it. The impact under a hit point, a downbeat that the room feels", [24, 55],
      TIGHT("A sine."), {"crack": "a brighter, harder impact"},
      tables={"a": WARM}, osc=[O(0.1, 1.0, random_phase=0.0, phase=0.0)], noise={"level": 0.0, "color": "white"},
      filter=F("lp12", 700, 0.0, drive_db=8), env={"amp": ENV(0.002, 3.5, 0.0, 1.5, curve=2), "env2": ENV(0.0, 0.12, 0.0, 0.1, curve=3), "env3": ENV(0.0, 0.05, 0.0, 0.05, curve=2)},
      macros=[{"name": "crack", "value": 0.4}],
      mod=[M("env2", "pitch", 18.0), M("env3", "noise.level", 0.5), M("crack", "filter.cutoff", 1.6), M("env3", "filter.cutoff", 3.0)],
      effects=[HALL(3.5, 0.9, 0.7, 0.25)], voice=MONO(0.0, False), velocity=0.3)

# ================================================================ 校音量、出试听（要装着 muser）
N = lambda p, s, l, v=0.8: {"pitch": p, "start": round(s, 3), "length": round(l, 3), "velocity": v}
def phrase(name, kind, rng, arp, mono):
    """这一类的一句：（音符, 速度, 多少拍）。音高落在这件音色的音域里。"""
    lo, hi = rng; mid = (lo + hi) // 2
    if arp or name == "trance-gate":      # 按住一个和弦换一次
        r = max(lo, min(hi - 19, mid - 8)); ch = lambda root: [root, root + 7] if kind == "bass" else [root, root + 3, root + 7, root + 10]
        return [N(p, 0, 7.9) for p in ch(r)] + [N(p, 8, 7.9) for p in ch(r - 2 if r - 2 >= lo else r + 5)], 118, 16
    if kind == "bass":
        r = max(lo, min(hi - 12, 33)); line = [(0, 0, .5), (0, .75, .25), (12, 1, .5), (0, 1.5, .5), (0, 2.5, .5), (7, 3, .5), (10, 3.5, .5)]
        return [N(r + d + (0 if b < 2 else -2 if b == 2 else 3), b * 4 + s, l * (1.15 if mono else 0.9), 0.95 if s in (0, 3) else 0.7) for b in range(4) for d, s, l in line], 112, 16
    if kind == "lead":
        r = max(lo + 3, min(hi - 14, 69)); mel = [(0, 0, 1.5), (3, 1.5, .5), (5, 2, 1), (7, 3, 1), (10, 4, 1.5), (7, 5.5, .5), (5, 6, 2), (3, 8, 1), (5, 9, 1), (7, 10, .5), (12, 10.5, 1.5), (10, 12, 1), (7, 13, 1), (5, 14, 2)]
        return [N(r + d, s, l * (1.05 if mono else 0.95), 0.85) for d, s, l in mel], 104, 16
    if kind == "pad":
        r = max(lo, min(hi - 19, 48)); return [N(r + d, i * 8, 7.9, 0.75) for i, ch in enumerate(([0, 7, 12, 15, 19], [-4, 3, 8, 12, 15], [-2, 5, 10, 14, 17], [-7, 5, 8, 12, 17])) for d in ch if lo <= r + d <= hi], 84, 34
    if kind == "keys":
        r = max(lo, min(hi - 24, 50)); out = []
        for i, (ch, top) in enumerate((([0, 7, 10, 14], [17, 19, 22]), ([-2, 5, 9, 12], [17, 16, 12]), ([-4, 3, 7, 10], [15, 17, 19]), ([-5, 2, 5, 11], [14, 17, 23]))):
            out += [N(r + d, i * 4, 1.4, 0.6) for d in ch] + [N(r + d, i * 4 + 2.5, 1.0, 0.5) for d in ch] + [N(r + d, i * 4 + 1 + k, 0.9, (0.95, 0.6, 0.85)[k]) for k, d in enumerate(top)]
        return out, 96, 17
    if kind in ("pluck", "bell"):
        r = max(lo, min(hi - 26, 57)); out = []
        for b, ch in enumerate(([0, 3, 7, 12, 15, 12, 7, 3], [-4, 0, 3, 8, 12, 8, 3, 0], [-2, 2, 5, 10, 14, 10, 5, 2], [-7, 0, 5, 8, 12, 17, 20, 24])):
            out += [N(r + d, b * 4 + k * 0.5, 0.45, 0.9 if k % 4 == 0 else 0.65) for k, d in enumerate(ch)]
        return out, 108, 18
    hold = {"riser": 8, "wind": 10, "siren": 8}.get(name, 1)      # 音效：一下，或者按住
    r = max(lo, min(hi, (lo + hi) // 2)); return [N(r, 0, hold, 0.85)] + ([N(r + 5, hold + 3, 1, 0.85)] if hold == 1 else []), 120, hold + 6
def render(name, kind, rng, arp, mono, out):
    notes, tempo, beats = phrase(name, kind, rng, arp, mono)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "p.muser.json")
        json.dump({"schema_version": 1, "name": name, "tempo": tempo, "tracks": [{"name": name, "instrument": "yinse:synth/%s/%s" % (OWNER, name), "clips": [{"start": 0, "length": beats, "notes": notes}]}]}, open(p, "w"))
        r = subprocess.run(["muser", "render", p, "-o", out, "--tail", "3"], capture_output=True, text=True, env={**os.environ, "MUSER_YINSE_PATH": ROOT})
        if r.returncode or "could not be loaded" in r.stdout + r.stderr: raise SystemExit("%s: %s" % (name, (r.stdout + r.stderr)[-600:]))
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float([l for l in err.splitlines() if l.strip().startswith("I:")][-1].split()[1]); pk = float([l for l in err.splitlines() if "Peak:" in l][-1].split()[1])
    return I, pk
KIND_ZH = {"bass": "1-贝斯", "lead": "2-主音", "pad": "3-铺底", "keys": "4-键盘", "pluck": "5-拨弦和钟", "bell": "5-拨弦和钟", "fx": "6-音效"}
if __name__ == "__main__":
    print(len(ALL), "instruments written:", ", ".join("%s %d" % (k, sum(1 for a in ALL if a[1] == k)) for k in ("bass", "lead", "pad", "keys", "pluck", "bell", "fx")))
    if "--calibrate" in sys.argv:
        tmp = os.path.join(tempfile.gettempdir(), "classics-cal.wav")
        for a in ALL:      # 很短、很尖的音：峰值不过 -3 dBFS，响度就低一些
            I, pk = render(*a, tmp); LEVELS[a[0]] = round(max(-18.0, min(18.0, LEVELS.get(a[0], 0.0) + min(-19.0 - I, -3.0 - pk))), 1); print("%-18s %6.1f LUFS, peak %5.1f  →  level %+.1f dB" % (a[0], I, pk, LEVELS[a[0]]))
        json.dump(LEVELS, open(LEVELS_FILE, "w"), indent=1, sort_keys=True); print("levels saved: run again to write the files with them")
    if "--audition" in sys.argv:
        base = os.path.expanduser(sys.argv[sys.argv.index("--audition") + 1]); zh = {}
        for n in os.listdir(os.path.join(ROOT, "instruments", "synth", OWNER)):
            f = os.path.join(ROOT, "instruments", "synth", OWNER, n, n + ".yinse.json")
            if os.path.exists(f): zh[n] = json.load(open(f)).get("zh", n)
        for i, a in enumerate(ALL):
            d = os.path.join(base, KIND_ZH[a[1]]); os.makedirs(d, exist_ok=True)
            I, pk = render(*a, os.path.join(d, "%02d-%s（%s）.wav" % (i + 1, zh[a[0]], a[0]))); print("%-18s %6.1f LUFS, peak %5.1f dBFS" % (a[0], I, pk))
