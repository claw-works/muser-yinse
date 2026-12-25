#!/usr/bin/env python3
"""波表合成器的第四批："活的声音"——每一件把 muser 0.10.2 的一样新东西摆在明处：不重复的随机（wander / step / chaos）、
落在音阶上（snap）、层间飘荡（drift）、两个振荡器合并（join）、四角（vector）、按压、弯音轮、六个包络、左右相位。
是给人"制作副本"再改的起点：参数写得少，宏都接在最要紧的那一下上。没有采样，Apache-2.0。文件是 "version": 3。

  uv run python scripts/alive.py                    写出全部（音量用 scripts/classics.levels.json 里量好的）
  zsh -c 'source ~/.env; uv run python scripts/alive.py --calibrate'          每件弹一段，量响度，记进 levels.json；再跑一遍上面那句写进文件
  zsh -c 'source ~/.env; uv run python scripts/alive.py --audition <文件夹>'   每件出一段试听
  MUSER=<路径>  用哪个 muser（默认 PATH 里的）
然后  uv run python scripts/index.py"""
import functools, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import classics as c
from classics import O, U, M, F, ENV, ratio, HALL, ECHO, CHORUS, LOOSE, TIGHT, MONO, N, W, BASIC, SAW_OPEN, VOWELS, GLASS, HOLLOW, WARM, HVOICE, SIN, TRI, SAW, SQ

FIRST = len(c.ALL)
synth = functools.partial(c.synth, version=3, date="2026-12-25")
PENTA, MINOR = [0, 3, 5, 7, 10], [0, 2, 3, 5, 7, 8, 10]
VIA = lambda source, target, amount, via, **k: {**M(source, target, amount), "via": via, **k}
RND = lambda shape, rate=None, beats=None, **k: {"shape": shape, **({"beats": beats} if beats else {"rate": rate}), **k}
STRIKE = lambda beats: {"shape": [[0, 0], [0.03, 1], [0.35, 0.45], [1, 0]], "beats": beats, "bipolar": False}      # 每走一步敲一下
def AFTER(step, total=4):
    """前 `step` 拍是 0，以后一直是 1：第一步先让按的那个音自己响。接在 `via` 上，什么速度都准。"""
    x = step / total
    return {"shape": [[0, 0], [x - 0.001, 0], [x, 1], [1, 1]], "beats": total, "once": True, "bipolar": False}
DRIFT = lambda tables, mode, rate, layer=0.5, depth=1.0, spread=1.0: {"tables": tables, "mode": mode, "layer": layer, "depth": depth, "rate": rate, "spread": spread}

# ================================================================ 随机 + 音阶：按住一个键，它自己弹
synth("wandering-tune", "自己走的旋律", "pluck", "Wandering tune: hold one key and it plays a melody of its own - the note you pressed first, then every half beat another note of the minor pentatonic scale above or below it, never the same twice. "
      "Hold two keys and two melodies talk to each other. For a scene that must not repeat, or to find a tune you would not have written", [48, 84],
      TIGHT("Sines: they make the small bell."), {"ground": "the key itself, an octave lower, hums under the tune", "glass": "brighter, harder bells"},
      tables={"a": BASIC}, osc=[O(SIN, 0.0, fm=0.02, random_phase=0.0, snap={"notes": PENTA}), O(SIN, 0.0, **ratio(3.0), random_phase=0.0), O(SIN, 0.0, octave=-1, fine=3, random_phase=0.0)],
      env={"amp": ENV(0.002, 0.3, 1.0, 0.5, curve=2)},
      lfo=[RND("step", beats=0.5), STRIKE(0.5), AFTER(0.5)], macros=[{"name": "ground", "value": 0.2}, {"name": "glass", "value": 0.3}],
      mod=[VIA("lfo1", "osc1.pitch", 13.0, "lfo3"), M("lfo2", "osc1.level", 0.8), M("ground", "osc3.level", 0.5), M("lfo2", "osc1.fm", 0.12), VIA("lfo2", "osc1.fm", 0.3, "glass"), M("velocity", "osc1.fm", 0.1)],
      effects=[ECHO(0.75, 0.35, 0.22, 4500)], aux=[HALL(2.8, 0.8, 0.4)], send=0.2, voice={"polyphony": 8})

synth("two-voices", "自己写的二重奏", "keys", "Two voices: hold one key and two players improvise around it - a quick one above in half beats, a slow one an octave below in steps of two beats, both in the natural minor of the key you hold. "
      "Change the key when the harmony changes. For another scale, edit `snap` of oscillators 1 and 2", [48, 76],
      LOOSE("Oscillator 1's table is the quick voice, 2's the slow one."), {"above": "how loud the quick voice is", "below": "how loud the slow voice is"},
      tables={"a": BASIC, "h": HOLLOW}, osc=[O(TRI, 0.0, octave=1, random_phase=0.0, pan=0.35, snap={"notes": MINOR}), O(0.2, 0.0, table="h", octave=-1, random_phase=0.0, pan=-0.3, snap={"notes": [0, 3, 5, 7]})],
      filter=F("lp12", 2600, 0.1, keytrack=0.3), env={"amp": ENV(0.004, 0.3, 1.0, 0.6)},
      lfo=[RND("step", beats=0.5), RND("step", beats=2), STRIKE(0.5), {**STRIKE(2), "shape": [[0, 0], [0.02, 1], [0.5, 0.6], [1, 0]]}, AFTER(0.5), AFTER(2, 8)],
      macros=[{"name": "above", "value": 0.5}, {"name": "below", "value": 0.6}],
      mod=[VIA("lfo1", "osc1.pitch", 9.0, "lfo5"), VIA("lfo2", "osc2.pitch", 8.0, "lfo6"), VIA("lfo3", "osc1.level", 0.9, "above"), VIA("lfo4", "osc2.level", 1.1, "below"), M("velocity", "filter.cutoff", 0.8)],
      effects=[ECHO(0.75, 0.3, 0.15, 4000)], aux=[HALL(2.2, 0.7, 0.5)], send=0.18, voice={"polyphony": 6})

synth("radio-robot", "收音机里的机器人", "fx", "Radio robot: two waves compared bit by bit (xor), the second one jumping over a whole-tone scale every quarter beat - a machine reading out numbers. Hold a key for the message; short notes are single beeps", [36, 84],
      LOOSE(), {"digits": "how much of the bitwise sound there is", "tuning": "opens the band: from a small speaker to full range"},
      tables={"a": BASIC}, osc=[O(TRI, 0.7, random_phase=0.0, join={"mode": "xor", "amount": 0.3}), O(SAW, 0.0, random_phase=0.0, octave=1, snap={"notes": [0, 2, 4, 6, 8, 10]})],
      filter=F("bp12", 1300, 0.15, keytrack=0.3), env={"amp": ENV(0.002, 0.1, 0.9, 0.05)},
      lfo=[RND("step", beats=0.25), RND("step", beats=0.5), {"shape": [[0, 0], [0.7, 0], [0.8, 1], [1, 1]], "beats": 0.25, "bipolar": False}],
      macros=[{"name": "digits", "value": 0.5}, {"name": "tuning", "value": 0.2}],
      mod=[M("lfo1", "osc2.pitch", 12.0), M("lfo2", "filter.cutoff", 0.9), M("digits", "osc1.join", 0.6), M("tuning", "filter.cutoff", 1.5), M("tuning", "filter.resonance", -0.15), M("lfo3", "level", -0.9)],
      effects=[ECHO(0.5, 0.25, 0.12, 3000)], voice={"polyphony": 4})

# ================================================================ 随机：慢慢地，让一个音活着
synth("living-pad", "活着的铺底", "pad", "Living pad: three saws whose tuning, brightness and place each drift at random, every note its own way, like an old analog synthesizer warming up. No two chords are alike and nothing repeats. "
      "The plain pad to reach for when `warm-pad` is too still", [36, 96], LOOSE(), {"age": "how unsteady it is: 0 new, 1 needs a repair", "open": "opens the filter"},
      tables={"a": BASIC}, osc=[O(SAW, 0.45, unison=U(3, 0.08, 0.8, 0.9)), O(SAW, 0.45, fine=5), O(SQ, 0.25, octave=-1)],
      filter=F("lp24", 900, 0.15, drive_db=3, keytrack=0.4), env={"amp": ENV(0.6, 1.0, 0.85, 1.6, curve=1)},
      lfo=[RND("wander", 0.5), RND("wander", 0.37), RND("wander", 0.29), RND("wander", 0.45), RND("wander", 0.2)],
      macros=[{"name": "age", "value": 0.35}, {"name": "open", "value": 0.2}],
      mod=[VIA("lfo1", "osc1.pitch", 0.35, "age"), VIA("lfo2", "osc2.pitch", 0.35, "age"), VIA("lfo3", "osc3.pitch", 0.25, "age"), M("lfo4", "filter.cutoff", 0.7), M("lfo5", "osc1.pan", 0.5), M("lfo2", "osc2.pan", -0.5),
           M("open", "filter.cutoff", 2.5), M("velocity", "filter.cutoff", 0.8)],
      effects=[CHORUS(0.3)], aux=[HALL(3.0, 0.8, 0.5)], send=0.25, voice={"polyphony": 10})

synth("restless-bass", "坐不住的低音", "bass", "Restless bass: a saw and a square through a resonant filter that a chaotic motion pulls about - it circles for a while, then suddenly swings to the other side. The bottom stays put (a sine under it); the growl on top never repeats. Mono", [24, 60],
      LOOSE(), {"temper": "how violently the filter is thrown about", "bite": "more resonance"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, random_phase=0.0), O(SQ, 0.4, fine=7, random_phase=0.0)], sub={"wave": "sine", "level": 0.45, "octave": 0},
      filter=F("lp24", 420, 0.35, drive_db=8, keytrack=0.4), env={"amp": ENV(0.003, 0.3, 0.9, 0.08), "env2": ENV(0.001, 0.2, 0.0, 0.1, curve=2.5)},
      lfo=[RND("chaos", 3.0, retrigger=False)], macros=[{"name": "temper", "value": 0.6}, {"name": "bite", "value": 0.3}],
      mod=[VIA("lfo1", "filter.cutoff", 3.4, "temper"), VIA("lfo1", "osc1.position", -0.5, "temper"), M("env2", "filter.cutoff", 1.2), M("bite", "filter.resonance", 0.6), M("velocity", "filter.cutoff", 0.8)], voice=MONO(0.05))

# ================================================================ 层间飘荡：一个振荡器，好几张波表
synth("drifting-crowd", "飘着的人群", "pad", "Drifting crowd: every note is five voices, and each voice drifts on its own through five wavetables - a sine, vowels, a saw, glass, a hollow pipe. A crowd in fog: now it sings, now it shimmers, now it hums. "
      "Slow chords, long scenes", [36, 90], LOOSE("Layer 1 of the stack; the four above it are in `osc1.drift.tables`."), {"stray": "how far from the middle of the stack the voices stray", "open": "opens the filter"},
      tables={"a": WARM}, osc=[O(0.3, 0.7, unison=U(5, 0.12, 0.9, 1.0), drift=DRIFT([VOWELS, HVOICE, GLASS, HOLLOW], "wander", 0.35, 0.5, 0.3))],
      filter=F("lp12", 2600, 0.05, keytrack=0.4), env={"amp": ENV(0.8, 1.0, 0.9, 2.2, curve=1)}, lfo=[RND("wander", 0.25)],
      macros=[{"name": "stray", "value": 0.7}, {"name": "open", "value": 0.2}], mod=[M("stray", "osc1.drift", 0.7), M("lfo1", "osc1.position", 0.3), M("open", "filter.cutoff", 2.0), M("velocity", "filter.cutoff", 0.6)],
      aux=[HALL(4.5, 0.9, 0.4)], send=0.32, voice={"polyphony": 8})

synth("ripple-glass", "一圈圈的涟漪", "keys", "Ripple glass: the harmonics of each note drift one after another, low to high, between a sine, glass and a saw - a ripple running up through the sound as it rings. A keyboard for slow broken chords; long notes show it best", [42, 90],
      LOOSE("Layer 1; the two above it are in `osc1.drift.tables`."), {"sway": "the whole tone leans to and fro between the layers, about once a second", "glass": "more of the upper layers"},
      tables={"a": BASIC}, osc=[O(SIN, 0.75, unison=U(3, 0.06, 0.8, 0.9), drift=DRIFT([GLASS, SAW_OPEN], "ripple", 0.4, 0.35, 0.7, 0.6)), O(SIN, 0.2, octave=1, random_phase=0.0)],
      filter=F("lp12", 3800, 0.05, keytrack=0.4), env={"amp": ENV(0.004, 3.5, 0.35, 1.6, curve=2)},
      lfo=[{"shape": "sine", "rate": 0.9, "retrigger": True}], macros=[{"name": "sway", "value": 0.0}, {"name": "glass", "value": 0.2}],
      mod=[VIA("lfo1", "osc1.layer", 0.9, "sway"), M("glass", "osc1.layer", 0.7), M("velocity", "osc1.layer", 0.15), M("velocity", "filter.cutoff", 0.8)],
      aux=[HALL(3.2, 0.8, 0.4)], send=0.25, voice={"polyphony": 12})

# ================================================================ 合并：两个振荡器按一条规矩变成一个波
synth("folded-bass", "折叠低音", "bass", "Folded bass: two sines added, and whatever is too big folded back in - no filter at all, yet it opens and shuts like one with a vowel in it. Each note starts folded tight and relaxes; the modulation wheel folds it by hand. Mono", [24, 60],
      TIGHT("Sines (or nearly): the fold makes the harmonics."), {"fold": "how deep it stays folded", "pulse": "the fold breathes on the half beat"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, random_phase=0.0, join={"mode": "fold", "amount": 0.1}), O(SIN, 0.0, **ratio(2.0), random_phase=0.0)], sub={"wave": "sine", "level": 0.25, "octave": 0},
      env={"amp": ENV(0.002, 0.4, 0.8, 0.08), "env2": ENV(0.0, 0.35, 0.0, 0.1, curve=2.5)}, lfo=[{"shape": "sine", "beats": 0.5, "retrigger": True}],
      macros=[{"name": "fold", "value": 0.25}, {"name": "pulse", "value": 0.0}],
      mod=[M("env2", "osc1.join", 0.45), M("fold", "osc1.join", 0.6), VIA("lfo1", "osc1.join", 0.3, "pulse"), M("wheel", "osc1.join", 0.5), M("velocity", "osc1.join", 0.15)], voice=MONO(0.05))

synth("interlocked-reeds", "咬在一起的簧片", "keys", "Interlocked reeds: at every moment only the higher of two waves is heard, a saw and one a twelfth above it - they interlock into one reedy tone between an accordion and a clarinet, beating slowly. Plays chords; the wheel changes how tightly they bite", [40, 88],
      LOOSE(), {"bite": "how tightly the two are locked", "air": "breath in the sound"},
      tables={"a": BASIC}, osc=[O(SAW, 0.55, pan=-0.25, join={"mode": "compare", "amount": 0.4}), O(TRI, 0.0, octave=1, semi=7, fine=3), O(SAW, 0.4, fine=6, pan=0.25, by=4, join={"mode": "compare", "amount": 0.4}), O(TRI, 0.0, octave=1, fine=-3)],
      noise={"level": 0.0, "color": "pink"}, filter=F("lp12", 2800, 0.05, keytrack=0.4), env={"amp": ENV(0.03, 0.4, 0.9, 0.15, curve=1)},
      lfo=[RND("wander", 0.6)], macros=[{"name": "bite", "value": 0.5}, {"name": "air", "value": 0.05}],
      mod=[M("bite", "osc1.join", 0.5), M("bite", "osc3.join", 0.5), M("lfo1", "osc1.join", 0.15), M("lfo1", "osc3.join", -0.15), M("wheel", "osc1.join", -0.6), M("wheel", "osc3.join", -0.6), M("air", "noise.level", 0.2), M("velocity", "filter.cutoff", 1.0)],
      aux=[HALL(1.8, 0.6, 0.5)], send=0.15, voice={"polyphony": 10})

# ================================================================ 演奏：按压、弯音轮
synth("press-deeper", "越按越深", "lead", "Press deeper: a soft, round lead that waits for you. Press on into the key (aftertouch) and it opens, folds into a cry and starts to shake; let up and it calms down. In a song draw `pressure` on the long notes. "
      "On a keyboard without aftertouch the modulation wheel does the same. Mono, slides when notes overlap", [48, 88], LOOSE(), {"cry": "how far pressing takes it"},
      tables={"a": BASIC}, osc=[O(TRI, 0.7, random_phase=0.0, join={"mode": "fold", "amount": 0.0}), O(SAW, 0.15, fine=5, random_phase=0.0)],
      filter=F("lp12", 1100, 0.12, keytrack=0.5), env={"amp": ENV(0.02, 0.3, 0.9, 0.2, curve=1)}, lfo=[{"shape": "sine", "rate": 5.4}, RND("wander", 0.8)],
      macros=[{"name": "cry", "value": 0.6}],
      mod=[*[m for s in ("pressure", "wheel") for m in (VIA("lfo1", "pitch", 0.45, s), M(s, "filter.cutoff", 1.8), VIA(s, "osc1.join", 0.7, "cry"), M(s, "osc2.level", 0.3))], M("lfo2", "pitch", 0.04), M("velocity", "filter.cutoff", 0.8)],
      effects=[ECHO(0.75, 0.3, 0.15, 3500)], aux=[HALL(2.2, 0.7, 0.5)], send=0.18, voice=MONO(0.06))

synth("bend-the-color", "弯的是音色", "lead", "Bend the color: the pitch wheel does not bend the pitch - it bends the sound. Pushed up, the tone climbs through glass to a bright saw; pulled down, it closes into a vowel and a hum. In a song a note's `bend` does it (2 = all the way up, -2 = all the way down), "
      "so a held note can change its face in the middle and stay in tune", [45, 88], LOOSE("Layer 1, the darkest; the four above it are in `osc1.drift.tables`."), {"shimmer": "the color trembles by itself"},
      tables={"a": WARM}, osc=[O(0.2, 0.75, unison=U(3, 0.07, 0.8, 0.8), drift=DRIFT([VOWELS, HOLLOW, GLASS, SAW_OPEN], "none", 0.5, 0.5, 0.0, 0.0))], pitch_bend=0.0,
      filter=F("lp12", 2400, 0.1, keytrack=0.4), env={"amp": ENV(0.01, 0.3, 0.9, 0.25)}, lfo=[RND("wander", 2.5)], macros=[{"name": "shimmer", "value": 0.2}],
      mod=[M("bend", "osc1.layer", 0.5), M("bend", "filter.cutoff", 2.2), VIA("lfo1", "osc1.layer", 0.5, "shimmer"), M("velocity", "filter.cutoff", 0.8)],
      effects=[ECHO(0.75, 0.3, 0.15, 4000)], aux=[HALL(2.4, 0.7, 0.5)], send=0.2, voice={"polyphony": 8})

# ================================================================ 六个包络：一个音里先后发生的事
synth("unfolding-flower", "一瓣一瓣打开", "pad", "Unfolding flower: hold a note and it opens petal by petal - first a hum, after a second its octave, then a fifth above that, then a bright third high up, and last the filter lets the light in. Six seconds to full bloom; let go and it folds up. "
      "Each petal has its own envelope (`env2` … `env6`): change the attacks to change the order", [36, 79], LOOSE("Something with harmonics: the filter opens on them."), {"bloom": "how loud the late petals are", "light": "how bright it is when open"},
      tables={"a": BASIC, "g": GLASS}, osc=[O(0.5, 0.5, unison=U(2, 0.05, 0.9, 0.6)), O(0.5, 0.0, octave=1, pan=-0.4), O(TRI, 0.0, octave=1, semi=7, fine=2, pan=0.4), O(0.3, 0.0, table="g", octave=2, semi=4, fine=-14)],
      filter=F("lp12", 450, 0.05, keytrack=0.4), env={"amp": ENV(0.3, 1.0, 1.0, 2.4, curve=1), **{"env%d" % (i + 2): ENV(a, 1.0, 1.0, 2.0 - i * 0.3, curve=1) for i, a in enumerate((2.0, 3.6, 5.2, 6.5))}, "env6": ENV(0.01, 0.6, 0.0, 0.3, curve=2)},
      lfo=[RND("wander", 0.3), RND("wander", 0.23)], macros=[{"name": "bloom", "value": 0.6}, {"name": "light", "value": 0.5}],
      mod=[VIA("env2", "osc2.level", 0.7, "bloom", curve=0.7), VIA("env3", "osc3.level", 0.7, "bloom", curve=0.7), VIA("env4", "osc4.level", 0.6, "bloom", curve=0.7), VIA("env5", "filter.cutoff", 6.0, "light", curve=0.7), M("env6", "filter.cutoff", 1.0), M("lfo1", "osc2.pan", 0.3), M("lfo2", "osc3.pan", 0.3), M("velocity", "filter.cutoff", 0.5)],
      aux=[HALL(4.0, 0.85, 0.4)], send=0.3, voice={"polyphony": 10})

# ================================================================ 相位：左右耳各听一点不同的
synth("turning-room", "房间在转", "pad", "Turning room: the left and right ear hear the same wave a little apart, and the distance slowly turns - the sound revolves around your head without getting louder or softer. A second copy slides through the first and carves moving hollows. Best on headphones", [36, 90],
      LOOSE("Anything rich: the hollows need harmonics."), {"turn": "how far it turns", "hollow": "how deep the hollows are"},
      tables={"a": SAW_OPEN}, osc=[O(0.6, 0.5, random_phase=0.0), O(0.6, 0.0, random_phase=0.0)],
      filter=F("lp12", 2200, 0.05, keytrack=0.4), env={"amp": ENV(0.4, 1.0, 0.9, 1.6, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.2, "retrigger": False}, {"shape": "triangle", "rate": 0.11, "retrigger": False}, RND("wander", 0.3, retrigger=False)], macros=[{"name": "turn", "value": 0.7}, {"name": "hollow", "value": 0.7}],
      mod=[VIA("lfo1", "osc1.stereo", 0.25, "turn"), VIA("lfo1", "osc1.pan", 0.4, "turn"), VIA("lfo1", "osc2.stereo", -0.2, "turn"), M("lfo2", "osc2.phase", 0.5), M("hollow", "osc2.level", 0.45), M("lfo3", "filter.cutoff", 0.5), M("velocity", "filter.cutoff", 0.6)],
      aux=[HALL(2.8, 0.8, 0.5)], send=0.2, voice={"polyphony": 10})

# ================================================================ 四角：四件声音，一个点在中间走
L = lambda **k: k
OPEN = [{"name": "open", "value": 0.2}]
CORNER = lambda table, position, cutoff, uni, attack=0.4, gain=0.0, mod=(), send=0.28, **k: L(tables={"a": table}, osc=[O(position, 0.6, unison=uni, **k)], filter=F("lp12", cutoff, 0.08, keytrack=0.4), env={"amp": ENV(attack, 1.0, 0.9, 1.6, curve=1)},
                                                                         macros=OPEN, mod=[M("open", "filter.cutoff", 2.0), M("velocity", "filter.cutoff", 0.6), *mod], gain_db=gain, send=send, voice={"polyphony": 8})
synth("four-weathers", "四种天气", "pad", "Four weathers: a sound in each corner - warm strings, a choir, glass, a dark hollow wind pipe - and a point that circles among them once every eight beats, so a held chord is never one thing. "
      "The modulation wheel shortens the round trip to a standstill in the middle: all four at once", [36, 90], LOOSE("Layer 1's table: the strings' corner."), {"open": "opens the filter of all four"},
      layers=[CORNER(BASIC, SAW, 1500, U(5, 0.16, 0.85, 1.0)) | L(mod=[M("open", "filter.cutoff", 2.0), M("velocity", "filter.cutoff", 0.6), M("wheel", "vector.depth", -1.0)]), CORNER(HVOICE, 0.3, 2400, U(5, 0.14, 0.85, 1.0)),
              CORNER(GLASS, 0.6, 4200, U(3, 0.1, 0.85, 1.0), octave=1), CORNER(HOLLOW, 0.5, 1300, U(3, 0.1, 0.85, 0.8))],
      vector={"path": "circle", "beats": 8, "x": 0.5, "y": 0.5, "depth": 1}, aux=[HALL(3.2, 0.85, 0.45)])

synth("corner-steps", "四角跳格子", "pad", "Corner steps: hold a chord and it becomes a rhythm - four sounds (a saw, a pulse, a vowel, glass an octave up), and on every quarter beat only one of them is heard. It stays on the song's grid whenever you press. "
      "A sequencer of colors instead of notes", [40, 84], LOOSE("Layer 1's table: the first step."), {"open": "opens the filter of all four"},
      layers=[CORNER(BASIC, SAW, 1100, U(5, 0.16, 0.85, 1.0), 0.01, send=0.15), CORNER(BASIC, SQ, 2400, U(2, 0.06, 0.9, 0.6), 0.01, send=0.15, warp={"mode": "squeeze", "amount": 0.35}),
              CORNER(VOWELS, 0.2, 3200, U(3, 0.1, 0.85, 1.0), 0.01, send=0.15), CORNER(GLASS, 0.7, 5000, U(2, 0.06, 0.9, 1.0), 0.01, send=0.15, octave=1)],
      vector={"path": "step", "beats": 1, "x": 0.5, "y": 0.5, "depth": 1}, effects=[ECHO(0.75, 0.3, 0.16, 4500)], aux=[HALL(1.8, 0.7, 0.5)])

MINE = c.ALL[FIRST:]
if __name__ == "__main__":
    print(len(MINE), "instrument(s) written:", ", ".join(a[0] for a in MINE))
    chords = lambda beats=8, root=48, shapes=([0, 7, 12, 15], [-4, 3, 8, 12], [-2, 5, 10, 14], [-7, 5, 8, 12]): [N(root + d, i * beats, beats - 0.1, 0.75) for i, ch in enumerate(shapes) for d in ch]
    bend = lambda n, *pts: {**n, "bend": [list(p) for p in pts]}
    BASS = [N(33 + d, b * 4 + s, l, v) for b, r in enumerate((0, 0, -4, -2)) for d, s, l, v in ((r, 0, 1.6, .9), (r + 12, 1.75, .3, .7), (r, 2, 1.1, .8), (r + 7, 3.25, .8, .75))]
    TUNE = [N(69, 0, 3.0), N(72, 3, 1.0), N(76, 4, 4.0), N(74, 8, 2.0), N(72, 10, 2.0), N(69, 12, 6.0)]
    PRESS = {"pressure": [[0, 0], [1, 0], [3, 0.6], [3.2, 0], [5, 0], [7.5, 1], [8, 0.1], [12, 0], [13, 0], [16.5, 1], [18, 0]]}
    # 每件一段：（音符, 速度, 多少拍, 画的自动化）
    PHRASES = {
        "wandering-tune": ([N(57, 0, 15.8), N(60, 16, 15.8), N(48, 16, 15.8, 0.6)], 100, 32), "two-voices": ([N(57, 0, 15.8), N(53, 16, 7.8), N(55, 24, 7.8)], 96, 32),
        "radio-robot": ([N(57, 0, 6), N(57, 7, 0.2), N(64, 7.5, 0.2), N(50, 8, 7.5)], 112, 16), "living-pad": (chords(), 84, 32), "restless-bass": (BASS + [N(33, 16, 7.8)], 112, 24),
        "drifting-crowd": (chords(), 76, 32), "folded-bass": (BASS + [N(33, 16, 7.8)], 112, 24, {"pulse": [[0, 0], [16, 0], [17, 1], [24, 1]]}),
        "ripple-glass": ([N(p, i * 4 + k * 0.5, 4 - k * 0.5, 0.75) for i, ch in enumerate(([50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [53, 60, 65, 69, 72], [48, 55, 60, 64, 67])) for k, p in enumerate(ch)], 84, 17),
        "interlocked-reeds": ([N(50 + d, i * 4, 3.8, 0.7) for i, ch in enumerate(([0, 7, 12, 15], [-2, 5, 10, 14], [-4, 3, 8, 12], [-5, 2, 7, 11])) for d in ch] + [N(74 + d, k * 2, 1.9, 0.9) for k, d in enumerate((0, 3, 5, 2, 3, 0, 2, -1))], 92, 17),
        "press-deeper": (TUNE, 84, 19, PRESS),
        "bend-the-color": ([bend(N(57, 0, 7.8), (0, 0), (2, 0), (5, 2), (7.5, 0)), bend(N(64, 8, 7.8), (0, 0), (3, -2), (7, 2)), *[bend(N(p, 16, 7.8, 0.7), (0, -2), (6, 2)) for p in (57, 64, 69)]], 92, 25),
        "unfolding-flower": ([N(p, 0, 15) for p in (45, 57)] + [N(p, 16, 15) for p in (41, 53, 60)], 90, 33), "turning-room": (chords(), 80, 32), "four-weathers": (chords(16, 48, ([0, 7, 12, 15], [-4, 3, 8, 12])), 100, 32), "corner-steps": (chords(), 116, 32),
    }
    def render(name, out):
        notes, tempo, beats, *auto = PHRASES[name]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.muser.json")
            json.dump({"schema_version": 1, "name": name, "tempo": tempo, "tracks": [{"name": name, "instrument": "yinse:synth/%s/%s" % (c.OWNER, name), "clips": [{"start": 0, "length": beats, "notes": notes}],
                       "automation": [{"target": "instrument", "param": k, "shape": "points", "points": pts} for k, pts in (auto[0] if auto else {}).items()]}]}, open(p, "w"))
            r = subprocess.run([os.environ.get("MUSER", "muser"), "render", p, "-o", out, "--tail", "4"], capture_output=True, text=True, env={**os.environ, "MUSER_YINSE_PATH": c.ROOT})
            if r.returncode or "could not be loaded" in r.stdout + r.stderr: raise SystemExit("%s: %s" % (name, (r.stdout + r.stderr)[-900:]))
        err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float([l for l in err.splitlines() if l.strip().startswith("I:")][-1].split()[1]), float([l for l in err.splitlines() if "Peak:" in l][-1].split()[1])
    names = [a[0] for a in MINE]
    if "--calibrate" in sys.argv:
        with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(4) as ex:
            for n, (I, pk) in zip(names, ex.map(lambda n: render(n, os.path.join(d, n + ".wav")), names)):
                c.LEVELS[n] = round(max(-18.0, min(18.0, c.LEVELS.get(n, 0.0) + min(-19.0 - I, -3.0 - pk))), 1); print("%-18s %6.1f LUFS, peak %5.1f  →  level %+.1f dB" % (n, I, pk, c.LEVELS[n]))
        json.dump(c.LEVELS, open(c.LEVELS_FILE, "w"), indent=1, sort_keys=True); print("levels saved: run again to write the files with them")
    if "--audition" in sys.argv:
        base = os.path.expanduser(sys.argv[sys.argv.index("--audition") + 1]); os.makedirs(base, exist_ok=True)
        zh = lambda n: json.load(open(os.path.join(c.ROOT, "instruments", "synth", c.OWNER, n, n + ".yinse.json")))["zh"]
        with ThreadPoolExecutor(4) as ex:
            for n, r in zip(names, ex.map(lambda x: render(x[1], os.path.join(base, "%02d-%s（%s）.wav" % (x[0], zh(x[1]), x[1]))), enumerate(names, 1))): print("%-18s %6.1f LUFS, peak %5.1f dBFS" % (n, *r))
