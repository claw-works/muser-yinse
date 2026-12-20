#!/usr/bin/env python3
"""muser 自己的怪声音：不是照哪一类现成的合成器音色做的，是用这台合成器才有的东西凑出来的新乐器。Apache-2.0。
  uv run python scripts/originals.py            写出全部
  zsh -c 'source ~/.env; uv run python scripts/originals.py --calibrate'     量响度、调 level_db（记在 classics.levels.json 里）
  zsh -c 'source ~/.env; uv run python scripts/originals.py --audition <文件夹>'
然后  uv run python scripts/index.py"""
import json, math, os, sys, tempfile
import classics as c
from classics import synth, O, U, M, F, ENV, ratio, HALL, TIGHT, BASIC, VOWELS
FIRST = len(c.ALL)

# 会唱歌的锣：敲下去是一面锣——两个不成整数比的正弦相乘（环形调制），敲的那一下再被一个更高的正弦搅一搅；
# 按住不放，锣声落下去的同时，一排元音的波慢慢升上来，像有人接着这个音唱；每个音唱的元音不一样（随机），调制轮能把它从"啊"推到"咿"。
# 松手以后，声音碎成往上飘的小片（粒子延迟高五度）。四个振荡器：1 锣（被 2 乘、被 2 调）、2 锣的另一半（被 4 调）、3 人声、4 敲的那一下。
synth("singing-gong", "会唱歌的锣", "bell", "Singing gong: struck, it is a gong (two sines multiplied, one of them sagging into tune after the strike, with an inharmonic clang on top); held, the gong sinks and a row of vowels rises out of it and goes on singing the note - "
      "a different vowel on every note, and the modulation wheel moves it from 'ah' towards 'ee'. Let go and a few small pieces of it drift upward. Hit harder for more metal; it is fairly dry - turn `space` for a hall. "
      "Slow melodies with long notes, a chord held under a scene, one note at the end of a piece", [36, 84],
      TIGHT("Oscillator 3's table is the voice: any table whose frames differ strongly (vowels) sings; the gong needs its sines."),
      {"voice": "the voice is there from the strike on, instead of rising out of the gong", "metal": "a harder, more clangorous strike"},
      tables={"a": BASIC, "v": VOWELS},
      # 锣：高八度的正弦（2f）乘上三倍的那个（3f）：出来的是差（f，正好是写的那个音）与和（5f）。敲的一瞬间 3f 那个高出大半个半音再落回来——
      # 锣一敲音会飘一下——所以开头是不谐和的，落稳了才和人声对上。
      osc=[O(0.0, 0.15, ring=0.85, fm=0.03, by=2, octave=1, random_phase=0.0),
           O(0.0, 0.2, fm=0.02, by=4, **ratio(3.0), random_phase=0.0),
           O(0.2, 0.0, table="v", unison=U(5, 0.14, 0.85, 1.0)),
           O(0.0, 0.0, **ratio(5.41), random_phase=0.0)],
      # 人声那张表基音弱（元音的鼓包都在上面）：底下垫一个跟着它一起升起来的正弦
      sub={"wave": "sine", "level": 0.0, "octave": 0}, noise={"level": 0.0, "color": "pink"},
      filter=F("lp12", 2600, 0.1, keytrack=0.35),
      env={"amp": ENV(0.002, 3.0, 0.75, 2.6, curve=2), "env2": ENV(0.0, 2.4, 0.0, 1.5, curve=2.2), "env3": ENV(1.6, 1.0, 1.0, 2.2, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.07, "retrigger": False}, {"shape": "sine", "rate": 4.6, "delay": 1.5, "rise": 1.5}],
      macros=[{"name": "voice", "value": 0.0}, {"name": "metal", "value": 0.3}],
      mod=[M("env2", "osc1.level", 1.3), M("env2", "osc2.pitch", 0.7), M("env2", "osc2.level", 0.25), M("env2", "osc2.fm", 0.2), M("metal", "osc2.fm", 0.3), M("velocity", "osc2.fm", 0.25), M("env2", "osc1.fm", 0.08),
           M("env3", "osc3.level", 0.4), M("voice", "osc3.level", 0.4), M("env3", "sub.level", 0.3), M("voice", "sub.level", 0.3), M("env3", "noise.level", 0.02), M("env3", "filter.cutoff", 0.8),
           M("random", "osc3.position", 0.55), M("lfo1", "osc3.position", 0.15), M("wheel", "osc3.position", 0.6), M("lfo2", "osc3.pitch", 0.1)],
      effects=[{"type": "granular_delay", "position_ms": 420, "spray_ms": 260, "grain_ms": 110, "density_hz": 14, "pitch_semitones": 7, "pitch_spray": 5, "mix": 0.14}],
      # 混响只留一点（旁边一路 2.5 秒的厅，分过去的不多）：音和音之间要听得清。要更远、更湿，拧"空间"那个大旋钮
      aux=[HALL(2.5, 0.75, 0.5)], send=0.12, voice={"polyphony": 10})


ECHO, CHORUS, LOOSE, SAW_OPEN, WARM, HOLLOW = c.ECHO, c.CHORUS, c.LOOSE, c.SAW_OPEN, c.WARM, c.HOLLOW
SIN, SAW, SQ = c.SIN, c.SAW, c.SQ
DRY = lambda s=1.6: [HALL(s, 0.6, 0.5)]      # 旁边一路小厅：这一批默认都偏干，要湿拧"空间"

# 铁皮鸟：按住几个键，一群上了发条的鸟乱叫——每一声是一个自己调自己的正弦（越调越尖），音高照一条画好的线拐一下，
# 每一声的高低、尖不尖都随机；琶音器乱着走、有的步子空着，所以叫得不齐。
synth("tin-birds", "铁皮鸟", "fx", "Tin birds: hold a few keys and a flock of clockwork birds calls out of turn - every call is a sine that modulates itself, its pitch bent along a drawn curve, "
      "no two calls alike (pitch and edge are random per call). The keys you hold are where they sing. A dawn chorus for a toy shop, a strange forest, a break in a track", [60, 96],
      TIGHT("A sine: the feedback makes the edge."), {"tin": "more feedback: from whistles to rasping metal"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, fm=0.04, by=1, random_phase=0.0)],
      env={"amp": ENV(0.004, 0.16, 0.0, 0.08, curve=1.5)},
      lfo=[{"shape": [[0, 0.2], [0.25, 1.0], [0.5, 0.35], [0.8, 0.9], [1, 0.0]], "rate": 6.5, "once": True, "bipolar": False}, {"shape": "triangle", "rate": 31.0}],
      macros=[{"name": "tin", "value": 0.3}],
      mod=[M("lfo1", "pitch", 7.0), M("random", "pitch", 6.0), M("random", "osc1.fm", 0.1), M("tin", "osc1.fm", 0.2), M("lfo2", "pitch", 0.4), M("velocity", "osc1.fm", 0.05)],
      arp={"on": True, "mode": "random", "rate": 0.25, "gate": 0.8, "octaves": 2, "steps": [1, 0, 0.7, 0.9, 0, 0, 0.8, 0.5, 0, 1, 0, 0.6, 0, 0, 0.9, 0.4]},
      effects=[ECHO(0.375, 0.25, 0.12, 6000)], voice={"polyphony": 8})

# 泛音歌手：下面一个低低的嗡声，上面一声口哨在它的泛音上一个一个地爬——喉音唱法。口哨不是另一个振荡器：
# 是同一个锯齿波过一个很尖的带通，带通慢慢上下走，走到哪个泛音哪个就响。
synth("overtone-singer", "泛音歌手", "pad", "Overtone singer: a low drone, and above it a whistle that climbs from one of the drone's harmonics to the next - throat singing. The whistle is not a second note: "
      "it is the same saw through a very sharp band-pass that travels slowly; the modulation wheel moves it by hand. Low notes, held long; one voice or two a fifth apart", [31, 60],
      LOOSE("A saw (every harmonic present): the band-pass can only pick out what is there."), {"climb": "moves the whistle up the harmonics by hand"},
      layers=[{"tables": {"a": BASIC}, "osc": [O(SAW, 0.6, random_phase=0.3), O(SQ, 0.3, octave=-1, random_phase=0.3)], "noise": {"level": 0.01, "color": "pink"},
               "filter": F("lp12", 420, 0.15, keytrack=0.4), "env": {"amp": ENV(0.35, 0.6, 0.9, 0.8, curve=1)},
               "lfo": [{"shape": "sine", "rate": 4.3, "delay": 1.0, "rise": 2.0}], "mod": [M("lfo1", "pitch", 0.08)], "voice": {"polyphony": 4}, "send": 0.5},
              {"tables": {"a": BASIC}, "osc": [O(SAW, 0.8, random_phase=0.3)],
               "filter": F("bp12", 1050, 0.95, keytrack=1.0), "env": {"amp": ENV(0.9, 0.6, 1.0, 0.9, curve=1)},
               "lfo": [{"shape": "sine", "rate": 0.09, "retrigger": False}, {"shape": "triangle", "rate": 0.23, "retrigger": False}], "macros": [{"name": "climb", "value": 0.0}],
               "mod": [M("lfo1", "filter.cutoff", 0.9), M("lfo2", "filter.cutoff", 0.3), M("wheel", "filter.cutoff", 1.4), M("climb", "filter.cutoff", 1.4)], "voice": {"polyphony": 4}, "gain_db": -6, "send": 0.6}],
      aux=DRY(2.2))

# 弹珠：按一个键，一颗玻璃珠掉在石板上——弹起来的间隔越来越短、越来越轻，最后停住。弹跳是一条只走一遍的 LFO 画的。
BOUNCES = [(0.0, 1.0), (0.30, 0.8), (0.52, 0.62), (0.68, 0.48), (0.795, 0.37), (0.875, 0.28), (0.93, 0.2), (0.965, 0.13)]
# 每一跳：一下子到顶，在到下一跳之前的六成时间里落到零；下一跳之前再从零起
BOUNCE_SHAPE = []
for i, (x, h) in enumerate(BOUNCES):
    nxt = BOUNCES[i + 1][0] if i + 1 < len(BOUNCES) else 1.0
    BOUNCE_SHAPE += ([[round(x - 0.003, 4), 0.0]] if i else []) + [[x, h], [round(x + 0.6 * (nxt - x), 4), 0.0]]
BOUNCE_SHAPE.append([1.0, 0.0])
synth("bouncing-marble", "弹珠", "bell", "Bouncing marble: one key, and a glass marble drops on stone - it bounces, each bounce sooner and softer than the last, and comes to rest in two seconds. "
      "Each bounce is a small FM ping, duller as they get softer. Hold the key through the bounces. Accents, endings, a playful answer to a phrase", [48, 96],
      TIGHT("Sines."), {"bounce": "at 0 it does not bounce: one ping that rings"},
      tables={"a": BASIC}, osc=[O(SIN, 0.85, fm=0.02, random_phase=0.0), O(SIN, 0.0, **ratio(3.01), random_phase=0.0)],
      env={"amp": ENV(0.001, 0.1, 1.0, 0.25)},
      lfo=[{"shape": BOUNCE_SHAPE, "rate": 1 / 2.2, "once": True, "bipolar": False}],
      macros=[{"name": "bounce", "value": 1.0}],
      mod=[M("lfo1", "level", 1.0), M("bounce", "level", -1.0), M("lfo1", "osc1.fm", 0.35), M("velocity", "osc1.fm", 0.1)],
      aux=DRY(1.2), send=0.2, voice={"polyphony": 8})

# 吹瓶子：没有振荡器在唱——是噪声过一个调在这个音上的、很尖的带通，像对着瓶口吹气。起音有一口气冲过去的声音。
synth("bottle-choir", "吹瓶子", "pad", "Bottle choir: nothing sings here but air - noise through a very sharp band-pass tuned to the note, like blowing across a bottle; a puff at the start, a soft sine underneath to hold the pitch. "
      "Breathy melodies, pan-pipe-like chords, the quiet verse", [41, 88],
      LOOSE("Not a table: it is noise through a filter tuned to the key."), {"air": "a wider filter: more breath, less note"},
      tables={"a": BASIC}, osc=[O(SIN, 0.4, random_phase=0.0)], noise={"level": 0.4, "color": "white"},
      filter=F("bp12", 261.63, 0.955, keytrack=1.0), env={"amp": ENV(0.07, 0.3, 0.9, 0.3, curve=1), "env2": ENV(0.0, 0.09, 0.0, 0.08, curve=2)},
      lfo=[{"shape": "sine", "rate": 0.31, "retrigger": False}, {"shape": "sine", "rate": 4.8, "delay": 0.8, "rise": 1.0}], macros=[{"name": "air", "value": 0.0}],
      mod=[M("env2", "noise.level", 0.25), M("env2", "filter.resonance", -0.15), M("lfo1", "noise.level", 0.06), M("lfo2", "level", 0.08), M("air", "filter.resonance", -0.35), M("air", "noise.level", 0.4), M("velocity", "noise.level", 0.15)],
      aux=DRY(1.8), send=0.2, voice={"polyphony": 8})

# 短波：按住一个键是在拧一台老收音机——元音的波被一个飘来飘去的正弦相乘（听着像外国话、像口哨），信号一阵有一阵没有，底下是沙沙声，
# 整个再压成八位。调制轮是调台的旋钮。
synth("short-wave", "短波", "fx", "Short wave: hold a key and you are turning the dial of an old radio - vowels multiplied by a sine that drifts (voices in no language, whistles), the signal fading in and out, "
      "a little crushed (turn `hiss` for static). The modulation wheel is the tuning dial; every key lands on another station. Under an intro, between two songs, a lost transmission", [36, 84],
      LOOSE("Table 1 is what is being broadcast: vowels speak, other tables give other stations."), {"dial": "turns the dial: the drifting sine moves up", "hiss": "more static"},
      tables={"v": VOWELS, "a": BASIC}, osc=[O(0.2, 0.8, table="v", ring=0.75, by=2, unison=U(2, 0.05, 0.8, 0.6)), O(SIN, 0.0, semi=5, random_phase=0.0)],
      noise={"level": 0.02, "color": "pink"}, filter=F("bp12", 1500, 0.35, keytrack=0.3), env={"amp": ENV(0.3, 0.4, 1.0, 0.6, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.21, "retrigger": False}, {"shape": [[0, 0.9], [0.12, 0.2], [0.2, 1.0], [0.38, 0.7], [0.5, 0.05], [0.63, 0.8], [0.8, 0.4], [0.9, 1.0], [1, 0.9]], "rate": 0.37, "retrigger": False, "bipolar": False},
           {"shape": "triangle", "rate": 1.7, "retrigger": False}],
      macros=[{"name": "dial", "value": 0.0}, {"name": "hiss", "value": 0.0}],
      mod=[M("lfo1", "osc2.pitch", 7.0), M("random", "osc2.pitch", 14.0), M("wheel", "osc2.pitch", 19.0), M("dial", "osc2.pitch", 19.0), M("lfo2", "osc1.level", -0.75), M("lfo3", "osc1.position", 0.45),
           M("lfo2", "filter.cutoff", 0.8), M("hiss", "noise.level", 0.4)],
      effects=[{"type": "bitcrusher", "bits": 10, "downsample": 4, "mix": 0.35}], voice={"polyphony": 4})

# 倒着的琴：每个音都像倒放——从没有慢慢涨起来、越来越亮，涨到头一下子断掉。按下去半秒以后才到最响的地方。
synth("reverse-keys", "倒着的琴", "keys", "Reverse keys: every note plays backwards - it swells out of nothing, brighter and brighter, and stops dead at its peak, half a second after the key goes down "
      "(so play ahead of the beat, or let it drag). Chords that breathe in, a melody heard in a mirror", [36, 96],
      LOOSE("A table that is bright at position 1 and dull at 0: the swell walks along it."), {"length": "a slower swell"},
      tables={"a": SAW_OPEN}, osc=[O(0.0, 0.8, unison=U(3, 0.08, 0.6, 0.8)), O(0.0, 0.3, octave=1, fine=4)],
      filter=F("lp12", 350, 0.12, keytrack=0.5), env={"amp": ENV(0.5, 0.03, 0.0, 0.03, curve=1), "env2": ENV(0.5, 0.03, 0.0, 0.03, curve=1)},
      macros=[{"name": "length", "value": 0.0}],
      mod=[M("env2", "filter.cutoff", 4.0), M("env2", "osc1.position", 0.8), M("env2", "osc2.position", 0.6), M("velocity", "filter.cutoff", 0.6), M("length", "filter.cutoff", -1.0)],
      effects=[HALL(0.9, 0.4, 0.5, 0.12)], voice={"polyphony": 10})

# 蝉：夏天的蝉。很高的、带通滤出来的一条窄声，被一个每秒七十多下的 LFO 切成颗粒（蝉的那种"吱——"），整体慢慢涨、慢慢落。
# 每个键是一只，音高、快慢都不一样；按几个键就是一树。
synth("cicadas", "蝉", "fx", "Cicadas: a summer afternoon. A full buzz - a high rasp over a body in the middle - chopped seventy-odd times a second into the rasp of a cicada, swelling and sinking slowly. "
      "Every key is one insect, each a little different; hold several for a tree full of them. Heat, a courtyard, the long pause before something happens", [60, 96],
      LOOSE(), {"near": "closer: more of the body in the middle and low-middle"},
      tables={"a": BASIC}, osc=[O(SAW, 0.5, octave=2, random_phase=1.0), O(SQ, 0.35, octave=2, semi=1, fine=30, random_phase=1.0), O(SAW, 0.5, random_phase=1.0), O(SQ, 0.4, octave=1, fine=-20, random_phase=1.0)],
      noise={"level": 0.08, "color": "white"},
      filter=F("hp12", 450, 0.1, keytrack=0.25), env={"amp": ENV(0.8, 0.5, 1.0, 1.4, curve=1)},
      lfo=[{"shape": "triangle", "rate": 74.0, "bipolar": False}, {"shape": "sine", "rate": 0.14, "retrigger": False}, {"shape": "sine", "rate": 0.37, "retrigger": False}],
      macros=[{"name": "near", "value": 0.2}],
      mod=[M("lfo1", "level", -0.85), M("lfo2", "level", 0.35), M("lfo3", "filter.cutoff", 0.2), M("random", "pitch", 3.0), M("random", "osc3.level", 0.2), M("near", "osc3.level", 0.4), M("near", "osc4.level", 0.3)],
      effects=[{"type": "widener", "width": 1.5, "bass_mono_hz": 200}], voice={"polyphony": 8})

# 水滴：一个正弦，音高在三十分之一秒里从下面蹿上来——"咚"的一声水滴。每一滴高低差一点；后面有一声回声。
synth("water-drops", "水滴", "bell", "Water drops: a sine whose pitch leaps up into the note in a thirtieth of a second - 'bloop'. No two drops quite alike; one echo answers. "
      "Play it like a mallet instrument: melodies in a cave, dripping patterns, raindrops on a pond", [48, 96],
      TIGHT("A sine."), {"deep": "bigger, deeper drops"},
      tables={"a": BASIC}, osc=[O(SIN, 0.9, random_phase=0.0)],
      filter=F("lp12", 3000, 0.3, keytrack=0.8), env={"amp": ENV(0.001, 0.22, 0.0, 0.15, curve=2), "env2": ENV(0.0, 0.035, 0.0, 0.03, curve=1.5)},
      macros=[{"name": "deep", "value": 0.0}],
      mod=[M("env2", "pitch", -13.0), M("random", "pitch", 0.5), M("env2", "filter.cutoff", -1.0), M("deep", "pitch", -12.0), M("velocity", "filter.cutoff", 0.6)],
      effects=[ECHO(0.375, 0.22, 0.2, 2500)], aux=DRY(1.4), send=0.15, voice={"polyphony": 12})

# 心跳：按住一个低音，它照着拍子"咚、咚——"地跳（每两拍一回，一重一轻）。两下是一条 LFO 画的，每一下音高往下掉一点。
synth("heartbeat", "心跳", "fx", "Heartbeat: hold a low key and it beats in time - two thumps every two beats, the second softer, each falling in pitch. A pulse under a quiet scene; it follows the project's tempo, "
      "so slow the tempo and the heart slows", [24, 48],
      TIGHT("A sine."), {"beat": "at 0 it does not beat: a low hum"},
      tables={"a": WARM}, osc=[O(0.1, 1.0, random_phase=0.0, phase=0.0)],
      filter=F("lp12", 240, 0.0, drive_db=6), env={"amp": ENV(0.002, 0.1, 1.0, 0.15)},
      lfo=[{"shape": [[0, 1.0], [0.07, 0.0], [0.17, 0.0], [0.175, 0.7], [0.24, 0.0], [1, 0.0]], "beats": 2, "retrigger": True, "bipolar": False}],
      macros=[{"name": "beat", "value": 1.0}],
      mod=[M("lfo1", "level", 1.0), M("beat", "level", -1.0), M("lfo1", "pitch", 7.0), M("lfo1", "filter.cutoff", 1.2)],
      voice={"mono": True, "legato": False, "glide": 0.0}, velocity=0.3)


# ================================================================ 未来的声音：用数学造的
# 这几件的波表是算出来的（scripts/synth.py 里的 table() 写成 wav）；音色的结构也是照一个数学上的想法搭的。
import numpy as np
import synth as first       # 第一批的脚本：借它的 table() 和 additive()（引进来的时候它会把第一批照原样再写一遍）
T, NFRAME = first.T, first.N
PHI = (1 + 5 ** 0.5) / 2

# 质数：只有基音和质数号的泛音（2、3、5、7、11…），一帧比一帧多。合数号的泛音（4、6、8、9…）永远是空的。
def primes_upto(n): return [k for k in range(2, n + 1) if all(k % d for d in range(2, int(k ** 0.5) + 1))]
def prime_frame(top): return first.additive([1.0 if k == 1 else (1.0 / k ** 0.7 if k in primes_upto(top) else 0.0) for k in range(1, top + 1)])
PRIMES = first.table("primes", "质数", "Only the fundamental and the prime-numbered harmonics (2, 3, 5, 7, 11 …), more of them frame by frame: up to the 2nd, 3rd, 5th, 7th, 13th, 23rd, 43rd, 97th. "
                     "The composite harmonics (4, 6, 8, 9 …) are never there: hollow in a way no pipe or string is", [prime_frame(t) for t in (2, 3, 5, 7, 13, 23, 43, 97)], "up",
                     "Additive: harmonic k has amplitude k^-0.7 when k is 1 or a prime, 0 otherwise; eight frames.")

# 分岔：逻辑斯蒂映射 x → r·x·(1−x)。r 小的时候它停在一个数上，r 过了 3 开始在两个数之间跳，然后四个、八个，过了 3.57 就是混沌。
# 每一帧取一个 r，把它跳出来的那串数当成泛音的强弱：位置从 0 到 1，就是从有序走进混沌。
def logistic_frame(r, n=48):
    x = 0.4
    for _ in range(600): x = r * x * (1 - x)
    amps = []
    for k in range(1, n + 1):
        x = r * x * (1 - x); amps.append(x / k ** 0.8)
    return first.additive(amps)
RS = [2.8, 3.05, 3.3, 3.45, 3.5, 3.55, 3.6, 3.68, 3.76, 3.83, 3.9, 3.99]
BIFURCATION = first.table("bifurcation", "分岔", "The logistic map x → r·x·(1−x) as a spectrum: each frame takes one r and uses the numbers the map settles into as the strengths of 48 harmonics. "
                          "Position 0 (r = 2.8, one value): every harmonic alike, a saw. Then two values alternate (odd and even harmonics part ways), four, eight - and past r = 3.57, chaos: "
                          "a different, irregular spectrum in every frame, with the calm window at r = 3.83 on the way", [logistic_frame(r) for r in RS], "none",
                          "Twelve frames for r = " + ", ".join(str(r) for r in RS) + ": 600 iterations to settle, then 48 values as harmonic amplitudes over k^0.8.")

# 分形：魏尔斯特拉斯函数 Σ a^k·cos(2^k·x)——处处连续、处处不可导。泛音只在 1、2、4、8、16…（全是八度），a 越大高处的越多，波形越毛。
def weierstrass_frame(a, n=10): return first.additive([a ** math.log2(k) if (k & (k - 1)) == 0 else 0.0 for k in range(1, 2 ** (n - 1) + 1)])
import math
FRACTAL = first.table("fractal", "分形", "The Weierstrass function Σ a^k·cos(2^k·x) - continuous everywhere, smooth nowhere - as a wave: its harmonics are only the octaves (1, 2, 4, 8 … 512), "
                      "and a (0.3 at position 0 to 0.9 at 1) is how rough it gets. Looked at closely the wave looks the same at every scale; heard, it is a note made only of its own octaves",
                      [weierstrass_frame(a) for a in (0.3, 0.45, 0.6, 0.72, 0.82, 0.9)], "up", "Six frames, a = 0.3, 0.45, 0.6, 0.72, 0.82, 0.9; ten terms each.")

# 窗：一个正弦，从没有到有再到没有（sin² 的形状）。给"无尽上升"用：位置和音高一起走，走到头的时候正好没有声音。
def window_frames(n=17):
    base = np.sin(2 * np.pi * T) + 0.12 * np.sin(2 * np.pi * 3 * T)
    return [base * max(1e-4, math.sin(math.pi * i / (n - 1)) ** 2) for i in range(n)]
WINDOW = first.table("rise-window", "升起又落下的正弦", "A sine (with a little third harmonic) that is silent at position 0, full at 0.5 and silent again at 1 (a sin² window, 17 frames). "
                     "Made for the endless rise: an oscillator whose pitch and position travel together is silent at both ends of its journey", window_frames(), "none",
                     "sin(x) + 0.12·sin(3x), scaled by sin²(π·position); 17 frames.")

# 无尽上升（谢泼德音）：四个振荡器各自在四个八度里往上滑，彼此错开一个八度；每一个滑到最高的时候正好没有声音，从最低处再无声地进来。
# 耳朵听到的是一个一直在升、却永远升不上去的音。每个振荡器一条自己的 LFO（错开四分之一圈），同时管它的音高和它在"窗"那张表上的位置。
def endless(name, zh, desc, shape):
    synth(name, zh, "fx", desc, [36, 84], TIGHT("The window table makes it work: each oscillator has to be silent when it jumps."), {},
          tables={"w": WINDOW}, osc=[O(0.0, 0.7, table="w", octave=-2, random_phase=1.0, pan=(-0.5, 0.2, -0.2, 0.5)[k]) for k in range(4)],
          filter=F("lp12", 6000, 0.0), env={"amp": ENV(0.4, 0.5, 1.0, 0.8, curve=1)},
          lfo=[{"shape": shape, "rate": 1 / 20, "retrigger": False, "bipolar": False, "phase": k / 4} for k in range(4)],
          mod=[m for k in range(4) for m in (M("lfo%d" % (k + 1), "osc%d.pitch" % (k + 1), 48.0), M("lfo%d" % (k + 1), "osc%d.position" % (k + 1), 1.0))],
          aux=DRY(2.0), send=0.2, voice={"polyphony": 4})
endless("endless-rise", "无尽上升", "Endless rise (a Shepard tone): hold a key and the note climbs for as long as you hold it - and never gets any higher. Four voices slide up through four octaves, an octave apart; "
        "each fades out at the top and comes back in, unheard, at the bottom. The key chooses the pitch class; a chord climbs as a chord. Tension that will not resolve, a staircase with no top", "saw_up")
endless("endless-fall", "无尽下降", "Endless fall (a Shepard tone, downward): hold a key and the note sinks for as long as you hold it - and never gets any lower. Four voices slide down through four octaves, an octave apart; "
        "each fades out at the bottom and returns, unheard, at the top. Something that keeps falling; sleep; the end of a long piece", "saw_down")

# 黄金比的钟：四个正弦，频率是 1、φ、φ²、φ³（φ = 1.618…）。φ 是"最无理"的数：这几个音之间永远对不齐、永远不重复，
# 可它们的差和和又落回同一族里（φ² = φ + 1）——所以它不谐和，却自成一体。越高的那个消失得越快。
synth("golden-bell", "黄金比的钟", "bell", "Golden bell: four sines at 1, φ, φ² and φ³ times the note (φ = 1.618…, the golden ratio). No two of them ever line up - φ is the number hardest to approximate by a fraction - "
      "and yet their sums and differences fall back on themselves (φ² = φ + 1), so it is inharmonic and of a piece. The higher ones die away sooner. A bell from no foundry: single strokes, slow melodies", [36, 84],
      TIGHT("Sines: the tuning of the four oscillators is the instrument."), {"shine": "more of the two upper partials"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, fm=0.0, random_phase=0.0), O(SIN, 0.45, **ratio(PHI), random_phase=0.0), O(SIN, 0.0, **ratio(PHI ** 2), random_phase=0.0), O(SIN, 0.0, **ratio(PHI ** 3), random_phase=0.0)],
      env={"amp": ENV(0.002, 5.0, 0.0, 2.5, curve=2.5), "env2": ENV(0.0, 1.8, 0.0, 1.2, curve=2.5), "env3": ENV(0.0, 0.6, 0.0, 0.5, curve=2.5)},
      macros=[{"name": "shine", "value": 0.3}],
      mod=[M("env2", "osc3.level", 0.35), M("env3", "osc4.level", 0.3), M("shine", "osc3.level", 0.15), M("shine", "osc4.level", 0.1), M("env3", "osc1.fm", 0.12), M("velocity", "osc1.fm", 0.1), M("velocity", "osc4.level", 0.15)],
      aux=DRY(2.4), send=0.22, voice={"polyphony": 10})

# 纯律和弦：一个键按下去是泛音列的第 4、5、6、7 个音——纯的大三和弦加一个"自然七度"（7/4，比钢琴上的小七度低三分之一个半音）。
# 这四个音严丝合缝，没有一点拍音，是十二平均律的键盘上弹不出来的。
synth("pure-chord", "纯律和弦", "pad", "Pure chord: one key sounds harmonics 4, 5, 6 and 7 of a note two octaves below - a major chord tuned in whole-number ratios, with the 'natural seventh' (7/4, a third of a semitone flatter than the piano's) on top. "
      "The four lock together without a single beat: a chord a keyboard in equal temperament cannot play. Hold one key at a time; move it slowly", [36, 72],
      LOOSE("A soft table (a triangle, a sine): the beatless fit is easiest to hear with few harmonics."), {"seventh": "how much of the natural seventh there is", "open": "brighter"},
      tables={"a": BASIC}, osc=[O(0.2, 0.6, random_phase=0.0, pan=-0.3), O(0.2, 0.5, **ratio(5 / 4), random_phase=0.0, pan=0.3), O(0.2, 0.5, **ratio(3 / 2), random_phase=0.0, pan=-0.15), O(0.2, 0.2, **ratio(7 / 4), random_phase=0.0, pan=0.15)],
      filter=F("lp12", 2400, 0.0, keytrack=0.4), env={"amp": ENV(0.6, 0.8, 0.9, 1.5, curve=1)},
      macros=[{"name": "seventh", "value": 0.5}, {"name": "open", "value": 0.0}],
      mod=[M("seventh", "osc4.level", 0.45), M("open", "filter.cutoff", 2.0), M("open", "osc1.position", 0.3), M("velocity", "filter.cutoff", 0.5)],
      aux=DRY(2.5), send=0.25, voice={"polyphony": 6})

# 机器的梦：四个正弦围成一圈，每一个被下一个调（1 ← 2 ← 3 ← 4 ← 1）。调得浅是一个干净的音；越调越深，圈里的东西转一圈回来又喂给自己，
# 先是泛音，然后分岔，然后是噪声——一个确定的式子自己变出来的混乱。宏和调制轮管深浅，每个音还随机偏一点。
synth("machine-dream", "机器的梦", "lead", "Machine dream: four sines in a ring, each driven by the next (1 ← 2 ← 3 ← 4 ← 1). Driven lightly it is a clean tone; driven harder, what goes round the ring comes back and feeds itself - "
      "first harmonics, then splitting tones, then noise: disorder from a formula with nothing random in it. The macro and the modulation wheel set how deep; hard playing goes deeper. A lead that can lose its mind and find it again. Mono", [36, 84],
      TIGHT("Sines: the ring makes everything else."), {"dream": "how hard the ring drives itself: from a tone to chaos"},
      tables={"a": BASIC}, osc=[O(SIN, 0.7, fm=0.03, random_phase=0.0), O(SIN, 0.25, fm=0.03, octave=1, random_phase=0.0), O(SIN, 0.0, fm=0.03, **ratio(3.0), random_phase=0.0), O(SIN, 0.15, fm=0.03, octave=-1, random_phase=0.0)],
      filter=F("lp12", 7000, 0.0, keytrack=0.3), env={"amp": ENV(0.005, 0.3, 0.9, 0.15), "env2": ENV(0.0, 0.5, 0.2, 0.3)},
      lfo=[{"shape": "sine", "rate": 0.17, "retrigger": False}], macros=[{"name": "dream", "value": 0.12}],
      # 量过：dream 到 0.3 是越来越亮的、还在调上的音；0.6 开始散（频谱的平坦度 0.14）；1 是噪声（0.33）。深了声音会小，所以跟着补一点音量
      mod=[m for k in range(1, 5) for m in (M("dream", "osc%d.fm" % k, 1.6), M("wheel", "osc%d.fm" % k, 1.2), M("velocity", "osc%d.fm" % k, 0.1))]
          + [M("env2", "osc1.fm", 0.06), M("lfo1", "osc3.fm", 0.04), M("random", "osc2.fm", 0.04), M("dream", "level", 1.0), M("wheel", "level", 0.8)],
      voice={"mono": True, "legato": True, "glide": 0.04})

# 混沌主音：读"分岔"那张表。位置在 0 是一个规规矩矩的锯齿；往上推，泛音先分成两派、四派，然后进了混沌。
# 弹得重、推调制轮都往混沌里走；每个音开头有一下从混沌里落回来。
synth("chaos-lead", "混沌主音", "lead", "Chaos lead: it reads the bifurcation table. At rest it is an orderly saw; push it (the macro, the modulation wheel, a hard key) and its harmonics split into two camps, then four - and then it is over the edge, "
      "in the chaos of the logistic map, a different spectrum at every step. Every note falls back out of chaos into order as it starts. Mono", [36, 84],
      TIGHT("The bifurcation table is the point; another table with very different frames gives another journey."), {"chaos": "from order (0) through the period doublings into chaos (1)"},
      tables={"b": BIFURCATION, "a": BASIC}, osc=[O(0.02, 0.8, table="b", unison=U(2, 0.05, 0.8, 0.5), random_phase=0.0), O(SIN, 0.3, octave=-1, random_phase=0.0)],
      filter=F("lp12", 5200, 0.1, keytrack=0.4), env={"amp": ENV(0.004, 0.3, 0.9, 0.12), "env2": ENV(0.0, 0.35, 0.0, 0.2, curve=2)},
      lfo=[{"shape": "sine", "rate": 5.2, "delay": 0.35, "rise": 0.4}], macros=[{"name": "chaos", "value": 0.15}],
      mod=[M("chaos", "osc1.position", 0.95), M("wheel", "osc1.position", 0.8), M("velocity", "osc1.position", 0.2), M("env2", "osc1.position", 0.35), M("lfo1", "pitch", 0.1)],
      voice={"mono": True, "legato": True, "glide": 0.05})

# 质数风琴：读"质数"那张表——只有质数号的泛音。慢慢从少走到多。
synth("prime-organ", "质数风琴", "keys", "Prime organ: its pipes sound only the prime-numbered harmonics - 2, 3, 5, 7, 11, 13 … - and none of the others. Hollow and a little nasal, like an organ stop that was never built; "
      "the stops are drawn slowly, from the first primes to the ninety-seventh. Chords and slow lines", [36, 96],
      TIGHT("The primes table is the instrument."), {"primes": "how far up the primes it goes"},
      tables={"p": PRIMES}, osc=[O(0.3, 0.7, table="p", unison=U(2, 0.04, 0.6, 0.6)), O(0.15, 0.35, table="p", octave=-1)],
      filter=F("lp12", 6500, 0.0, keytrack=0.3), env={"amp": ENV(0.04, 0.3, 0.95, 0.25)},
      lfo=[{"shape": "sine", "rate": 0.08, "retrigger": False}], macros=[{"name": "primes", "value": 0.2}],
      mod=[M("lfo1", "osc1.position", 0.15), M("primes", "osc1.position", 0.7), M("primes", "osc2.position", 0.5), M("velocity", "osc1.position", 0.15)],
      effects=[CHORUS(0.2, 2, 0.3, 3)], aux=DRY(2.0), send=0.2, voice={"polyphony": 10})

# 分形铺底：读"分形"那张表——泛音只有八度。七个声部，位置慢慢来回走（波形从光滑到毛）。
synth("fractal-pad", "分形铺底", "pad", "Fractal pad: a wave made only of its own octaves (the Weierstrass function), seven voices wide, slowly getting rougher and smoother again. "
      "It has no thirds or fifths inside it at all, so it takes any chord without clouding it: vast, cold, clean. Long chords, wide intervals", [36, 96],
      TIGHT("The fractal table: its octaves-only spectrum is the sound."), {"rough": "how rough the wave gets: more of the high octaves"},
      tables={"f": FRACTAL}, osc=[O(0.25, 0.6, table="f", unison=U(7, 0.15, 0.85, 1.0)), O(0.1, 0.3, table="f", octave=-1, unison=U(3, 0.1, 0.8, 0.7))],
      filter=F("lp12", 5000, 0.0, keytrack=0.3), env={"amp": ENV(0.7, 1.0, 0.9, 1.8, curve=1)},
      lfo=[{"shape": "sine", "rate": 0.06, "retrigger": False}, {"shape": "triangle", "rate": 0.09, "retrigger": False}], macros=[{"name": "rough", "value": 0.2}],
      mod=[M("lfo1", "osc1.position", 0.25), M("lfo2", "osc2.position", 0.2), M("rough", "osc1.position", 0.6), M("rough", "osc2.position", 0.5)],
      aux=DRY(3.0), send=0.25, voice={"polyphony": 10})

# 冰雹音序：按住一个键，它照"3n+1"走：从 27 起，偶数除以二、奇数乘三加一，111 步以后落到 1（没有人证明过它总会落到 1）。
# 每个数换成五声音阶上的一个音（数除以 5 的余数定是哪个音，除以 15 的定在哪个八度），奇数那一步重一点。
def hailstone(n=27):
    out = [n]
    while n != 1: n = n // 2 if n % 2 == 0 else 3 * n + 1; out.append(n)
    return out
HAIL = hailstone(); PENT = [0, 2, 4, 7, 9]
synth("hailstone", "冰雹音序", "pluck", "Hailstone sequence: hold one key and it plays the 3n+1 problem - start at 27; halve an even number, triple an odd one and add one - which wanders up to 9232 and comes down to 1 after 111 steps "
      "(that it always comes down, from any number, has never been proved). Every number is a note of a pentatonic scale on the key you hold, the odd steps accented; then it starts again. "
      "A melody nobody wrote: under a pad, or alone", [48, 84],
      LOOSE("Any soft pluck: the sequence is in the arpeggiator's steps."), {"glass": "brighter, more bell-like notes"},
      tables={"a": BASIC}, osc=[O(SIN, 0.8, fm=0.03, random_phase=0.0), O(SIN, 0.0, **ratio(2.0), random_phase=0.0)],
      env={"amp": ENV(0.002, 0.5, 0.0, 0.3, curve=2.5), "env2": ENV(0.0, 0.15, 0.0, 0.1, curve=2.5)},
      macros=[{"name": "glass", "value": 0.3}],
      mod=[M("env2", "osc1.fm", 0.2), M("glass", "osc1.fm", 0.2), M("velocity", "osc1.fm", 0.25)],
      arp={"on": True, "mode": "up", "rate": 0.25, "gate": 0.8, "octaves": 1, "steps": [1.0 if v % 2 else 0.6 for v in HAIL], "transpose": [PENT[v % 5] + 12 * ((v % 15) // 5) - 12 for v in HAIL]},
      effects=[ECHO(0.75, 0.3, 0.2, 4000)], aux=DRY(1.8), send=0.18, voice={"polyphony": 6})

MINE = c.ALL[FIRST:]
if __name__ == "__main__":
    print(len(MINE), "instrument(s) written:", ", ".join(a[0] for a in MINE))
    N = c.N
    def phrase(name):      # 每件一段：照它该怎么弹来弹
        P = {
            # 慢的、长音：一个音敲下去等它唱起来；一轻一重；最后一个和弦
            "singing-gong": ([N(50, 0, 7, 0.55), N(57, 8, 7, 0.95), N(62, 16, 5, 0.7), N(60, 21, 5, 0.7), N(45, 27, 9, 0.9), N(57, 27.5, 8.5, 0.6), N(64, 28, 8, 0.6)], 72, 38),
            "tin-birds": ([N(p, 0, 7.5) for p in (72, 76, 79)] + [N(p, 8, 7.5) for p in (74, 77, 84)], 104, 17),
            "overtone-singer": ([N(40, 0, 15, 0.8), N(45, 16, 15, 0.8), N(40, 32, 14, 0.8), N(47, 32, 14, 0.7)], 72, 47),
            "bouncing-marble": ([N(60, 0, 5), N(67, 6, 5, 0.6), N(72, 12, 5, 0.95), N(64, 18, 5), N(76, 19, 5)], 120, 25),
            "bottle-choir": ([N(p, s, l, v) for p, s, l, v in ((60, 0, 1.9, 0.8), (62, 2, 1.9, 0.6), (64, 4, 1.9, 0.8), (67, 6, 3.8, 0.9), (57, 10, 6, 0.6), (60, 10, 6, 0.6), (64, 10, 6, 0.6), (72, 12, 4, 0.8))], 84, 17),
            "short-wave": ([N(48, 0, 11), N(57, 12, 5), N(52, 18, 7)], 100, 26),
            "reverse-keys": ([N(50 + d, i * 2, 1.9, 0.8) for i, ch in enumerate(([0, 7, 10, 14], [0, 7, 10, 14], [-2, 5, 9, 12], [-2, 5, 9, 12], [-4, 3, 7, 10], [-4, 3, 7, 10], [-5, 2, 5, 11], [-5, 2, 5, 14])) for d in ch]
                             + [N(74 + d, 16 + k, 0.9, 0.9) for k, d in enumerate((0, 3, 7, 5, 3, 0, -2, 0))], 90, 25),
            "cicadas": ([N(72, 0, 14), N(79, 3, 11), N(84, 6, 8), N(75, 8, 6)], 90, 17),
            "water-drops": ([N(p, s, 0.4, v) for p, s, v in ((72, 0, .9), (79, .5, .6), (76, 1.5, .8), (84, 2, .5), (72, 3, .9), (67, 3.25, .6), (74, 4, .8), (81, 4.75, .6), (77, 5.5, .9), (72, 6, .7), (86, 6.5, .5), (79, 7, .8),
                                                                   (60, 8, .95), (72, 8.5, .6), (67, 9.5, .8), (64, 10, .6), (76, 10.75, .8), (72, 11.5, .9), (60, 12, .95))], 96, 15),
            "heartbeat": ([N(33, 0, 16, 0.8)], 70, 17),
            "endless-rise": ([N(48, 0, 30)], 120, 31), "endless-fall": ([N(48, 0, 30), N(55, 0, 30)], 120, 31),
            "golden-bell": ([N(48, 0, 7, 0.9), N(55, 8, 7, 0.6), N(60, 16, 3.5, 0.8), N(58, 20, 3.5, 0.8), N(53, 24, 8, 0.95)], 80, 34),
            "pure-chord": ([N(48, 0, 7.5), N(53, 8, 7.5), N(46, 16, 7.5), N(48, 24, 9)], 76, 35),
            # 同一句弹三遍，宏从 0 慢慢拧到 1：从干净的音走进混乱，最后一个长音上再拧回来
            "machine-dream": ([N(p, b * 8 + s_, l * 1.05, 0.7) for b in range(3) for p, s_, l in ((57, 0, 2), (60, 2, 1), (64, 3, 1), (62, 4, 2), (69, 6, 2))] + [N(57, 24, 10, 0.7)], 96, 35,
                              {"dream": [[0, 0.0], [8, 0.2], [16, 0.55], [24, 1.0], [26, 1.0], [33, 0.0]]}),
            "chaos-lead": ([N(p, b * 8 + s_, l * 1.05, 0.6) for b in range(3) for p, s_, l in ((57, 0, 2), (60, 2, 1), (64, 3, 1), (62, 4, 2), (69, 6, 2))] + [N(57, 24, 10, 0.6)], 96, 35,
                           {"chaos": [[0, 0.0], [8, 0.25], [16, 0.6], [24, 1.0], [26, 1.0], [33, 0.0]]}),
            "prime-organ": ([N(50 + d, i * 4, 3.9, 0.75) for i, ch in enumerate(([0, 7, 12, 16], [-2, 5, 10, 14], [-4, 3, 8, 12], [-5, 2, 7, 11])) for d in ch] + [N(74 + d, k * 2, 1.9, 0.85) for k, d in enumerate((0, 2, 4, 7, 5, 4, 2, 0))], 84, 17),
            "fractal-pad": ([N(48 + d, i * 8, 7.9, 0.75) for i, ch in enumerate(([0, 7, 12, 19], [-4, 3, 8, 15], [-2, 5, 10, 17], [-7, 5, 12, 17])) for d in ch], 80, 34),
            "hailstone": ([N(60, 0, 28.5)], 120, 30),
        }
        return P[name]
    def render(a, out):
        notes, tempo, beats, *auto = phrase(a[0])      # 第四样（可以没有）：这一段里拧哪个旋钮（自动化）
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.muser.json")
            json.dump({"schema_version": 1, "name": a[0], "tempo": tempo, "tracks": [{"name": a[0], "instrument": "yinse:synth/%s/%s" % (c.OWNER, a[0]), "clips": [{"start": 0, "length": beats, "notes": notes}],
                                                                                                        "automation": [{"target": "instrument", "param": k, "shape": "points", "points": pts} for k, pts in (auto[0] if auto else {}).items()]}]}, open(p, "w"))
            r = c.subprocess.run(["muser", "render", p, "-o", out, "--tail", "6"], capture_output=True, text=True, env={**os.environ, "MUSER_YINSE_PATH": c.ROOT})
            if r.returncode or "could not be loaded" in r.stdout + r.stderr: raise SystemExit("%s: %s" % (a[0], (r.stdout + r.stderr)[-600:]))
        err = c.subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float([l for l in err.splitlines() if l.strip().startswith("I:")][-1].split()[1]), float([l for l in err.splitlines() if "Peak:" in l][-1].split()[1])
    if "--calibrate" in sys.argv:
        for a in MINE:
            I, pk = render(a, os.path.join(tempfile.gettempdir(), "originals-cal.wav")); c.LEVELS[a[0]] = round(max(-18.0, min(18.0, c.LEVELS.get(a[0], 0.0) + min(-19.0 - I, -3.0 - pk))), 1)
            print("%-16s %6.1f LUFS, peak %5.1f  →  level %+.1f dB" % (a[0], I, pk, c.LEVELS[a[0]]))
        json.dump(c.LEVELS, open(c.LEVELS_FILE, "w"), indent=1, sort_keys=True)
    if "--audition" in sys.argv:
        base = os.path.expanduser(sys.argv[sys.argv.index("--audition") + 1]); os.makedirs(base, exist_ok=True)
        for a in MINE:
            zh = json.load(open(os.path.join(c.ROOT, "instruments", "synth", c.OWNER, a[0], a[0] + ".yinse.json"))).get("zh", a[0])
            print(a[0], "%.1f LUFS, peak %.1f dBFS" % render(a, os.path.join(base, "%s（%s）.wav" % (zh, a[0]))))
