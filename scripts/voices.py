#!/usr/bin/env python3
"""美声的人声（默认唱"啊"，`open` 和 `front` 换元音）：独唱两件（女、男），合唱四件（女高、女低、男高、男低）。全是振荡器，没有采样，Apache-2.0。文件是 "version": 3。
一个人 = 声带（锯齿波，加一点气）→ 用力大小（低通）→ 口腔（五个串联的低通，每个的共振是一个共振峰，频率不跟着音高走）→ 歌手共振峰（3 千赫上下提一把）。
元音是两个动作：`open` 嘴张多大（管第一共振峰）、`front` 舌头多靠前（管第二共振峰）。两个都是直线，所以哪个元音到哪个元音都走直路，中间不会冒出别的元音
（试过一个旋钮排成乌哦啊诶衣一条路：从哦到诶要绕过啊，听着像哇音踏板）。各元音的响度按共振峰算出来补平。揉音的深浅用每件合成器都有的 `motion`（-1 是直声）。
`opera` 从平常的嗓子拧到美声：共振峰挪过去、上面三个挤到一起、那一把提起来。一个声部是四个人：嗓子大小、揉音快慢、开口早晚、音准、站的位置都不一样。

还有呼麦（`throat-singer`）：两层，低音（压紧的嗓子）和哨音（一个极尖、跟着音高走的共振，从低音自己的泛音里挑一个）。各唱法的泛音高低照真人演唱的录音量过再调的（只量数，没有用录音）。泛音歌手·清唱（`overtone-singer-clear`）也是这样两层，嗓子是松的。

  uv run python scripts/voices.py                    写出全部（音量用 scripts/classics.levels.json 里量好的）
  zsh -c 'source ~/.env; uv run python scripts/voices.py --calibrate'          每件唱一段，量响度，记进 levels.json；再跑一遍上面那句写进文件
  zsh -c 'source ~/.env; uv run python scripts/voices.py --audition <文件夹>'   每件出一段试听
  MUSER=<路径>  用哪个 muser（默认 PATH 里的）
然后  uv run python scripts/index.py"""
import json, math, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import classics as c
from classics import O, M, F, ENV, HALL, TIGHT, N, BASIC, SAW

FIRST = len(c.ALL)
VIA = lambda source, target, amount, via: {**M(source, target, amount), "via": via}
# 五个共振峰（Hz）和它们的宽度（Hz）：平常的嗓子 / 美声
WOMAN = ([880, 1330, 3150, 3750, 4900], [100, 120, 95, 120, 250]); MAN = ([680, 1120, 2650, 3000, 3500], [80, 95, 95, 110, 170])
LOWER = lambda f, by: ([round(x * by) for x in f[0]], f[1])
OPERA = {"woman": ([780, 1180, 2850, 3250, 3800], [100, 110, 85, 95, 140]), "man": ([600, 1000, 2500, 2850, 3250], [75, 85, 75, 80, 110]),
         "soprano": ([780, 1180, 2850, 3250, 3800], [170, 150, 85, 95, 140]), "alto": ([700, 1100, 2700, 3100, 3650], [120, 120, 90, 100, 140]),
         "tenor": ([600, 1000, 2500, 2850, 3250], [75, 85, 75, 80, 110]), "bass": ([560, 930, 2350, 2700, 3050], [75, 85, 80, 85, 120])}
# 嘴闭着（open 0）时：第一共振峰；第二、第三共振峰在舌头靠后（乌）和靠前（衣）时各是多少。张到头（open 1, front AH）就是 OPERA 里的"啊"
MOUTH = {"woman": (370, (750, 2350), (2780, 3000)), "alto": (345, (710, 2200), (2640, 2850)), "man": (305, (680, 2050), (2420, 2650)), "bass": (285, (640, 1900), (2280, 2500))}
AH = 0.06
VOWELS = {"oo": (0, 0), "oh": (0.45, 0), "ah": (1, AH), "eh": (0.45, 0.65), "ee": (0, 1)}
MACROS = {"open": "how wide the mouth is. With `front` it makes the vowel (open, front): oo 0, 0 - oh 0.45, 0 - ah 1, 0.06 - eh 0.45, 0.65 - ee 0, 1. Automate both, a fifth of a second from vowel to vowel",
          "front": "how far forward the tongue is: 0 oo and oh, 1 ee", "opera": "from an everyday voice (0) to an operatic one (1): darker vowel, and the ring around 3 kHz that carries over an orchestra", "breath": "how much air there is in the voice"}

def heard(fs, qs, ring, key):
    """这个元音在离 C4 `key` 个八度的音上有多响（锯齿波过五个共振，照 LUFS 的加权：1.5 千赫以上重 4 dB，揉音上下半个音里平均）。"""
    total = 0.0
    for cents in range(-60, 61, 15):
        f0 = 261.63 * 2 ** (key + cents / 1200)
        for n in range(1, int(9000 / f0) + 1):
            f = n * f0; u = (f / 1500) ** 4; a = math.sqrt(1 + 1.51 * u / (1 + u)) / n
            for c0, q in zip(fs, qs): u = f / c0; a /= math.hypot(1 - u * u, u / q)
            g, u = 10 ** (ring[1] / 40), f / ring[0]; a *= math.hypot(1 - u * u, u * g / 1.8) / math.hypot(1 - u * u, u / g / 1.8)
            total += a * a
    return math.sqrt(total)

def least(rows):
    """最小二乘：rows 是（一行系数, 右边）；正规方程加消元。"""
    n = len(rows[0][0]); m = [[sum(a[i] * a[j] for a, _ in rows) + (1e-3 if i == j else 0) for j in range(n)] + [sum(a[i] * b for a, b in rows)] for i in range(n)]
    for i in range(n):
        top = max(range(i, n), key=lambda r: abs(m[r][i])); m[i], m[top] = m[top], m[i]
        for r in range(n):
            if r != i: q = m[r][i] / m[i][i]; m[r] = [x - q * y for x, y in zip(m[r], m[i])]
    return [round(m[i][n] / m[i][i], 3) for i in range(n)]

def singer(plain, form, ring, vib, rate, scoop, mouth, keys, *, loud=0.0, size=1.0, late=0.0, fine=0, pan=0.0, i=0, choir=False):
    """`ring`：(歌手共振峰的频率, 提多少 dB)；`loud`：每高一个八度响多少（女声唱高了基频正落在第一共振峰上，不压就突然响十几 dB）。"""
    (f0, b0), (f1, b1) = plain, form
    q0, q1 = [f / b for f, b in zip(f0, b0)], [f / b for f, b in zip(f1, b1)]
    fx = [{"type": "eq", "shape": "lowpass", "frequency": round(f * size, 1), "q": round(q, 2)} for f, q in zip(f0, q0)]
    fx += [{"type": "eq", "shape": "highpass", "frequency": 60 if choir else 90, "q": 0.7}, {"type": "eq", "shape": "peak", "frequency": round(ring[0] * size), "q": 1.8, "gain_db": 0}]
    # 头三个共振峰 = 闭嘴靠后的值 + open 的一份 + front 的一份；嘴闭着的时候第一共振峰也宽一点
    low = [(mouth[0], 0.0), *((back, ahead - back) for back, ahead in mouth[1:])]; wide = min(3.5, q1[0]); vowel = []
    low = [(b, f1[n] - b - AH * t, t) for n, (b, t) in enumerate(low)]
    for n, (b, o, t) in enumerate(low):
        fx[n]["frequency"] = round((b + f0[n] - f1[n]) * size, 1); vowel += [M(k, "effects%d.frequency" % (n + 1), round(a * size, 1)) for k, a in (("open", o), ("front", t)) if a]
    fx[0]["q"] = round(wide + q0[0] - q1[0], 2); vowel.append(M("open", "effects1.q", round(q1[0] - wide, 2)))
    # 响度：五个元音、半路上和角落里几处、音域里六个音一起配（最小二乘），配成 1、open、front、open²、front²、open×front 和 音高 ×（1、open、front、音高）的和
    rows = []
    for k in [(keys[0] + (keys[1] - keys[0]) * i / 5 - 60) / 12 for i in range(6)]:
        ah = heard(f1, q1, ring, k)
        for o, t in [*VOWELS.values(), (0.45, 0.33), (0, 0.5), (1, 0.5), (1, 1), (0.45, 1)]:          # 后面几个是半路上和角落里：不配的话转的时候会塌下去，甚至没声
            r = heard([b + o * x + t * y for b, x, y in low] + f1[3:], [wide + o * (q1[0] - wide), *q1[1:]], ring, k) / ah
            w = (5 if (o, t) == VOWELS["ah"] else 1 if (o, t) in VOWELS.values() else 0.5) / (1.2 + loud * k)          # "啊"是默认的，要最准
            rows.append(([w * r * v for v in (1, o, t, o * o, o * t, k, k * o, k * t, t * t, k * k)], w * (1.2 + loud * k) * (1 - r)))
    g = least(rows); vowel += [M("open", "level", g[1]), M("front", "level", g[2]), VIA("open", "level", g[3], "open"), VIA("open", "level", g[4], "front"), VIA("key", "level", g[6], "open"), VIA("key", "level", g[7], "front"), VIA("front", "level", g[8], "front"), VIA("key", "level", g[9], "key")]
    morph = [M("opera", "effects%d.frequency" % (n + 1), round((b - a) * size, 1)) for n, (a, b) in enumerate(zip(f0, f1))] + [M("opera", "effects%d.q" % (n + 1), round(b - a, 2)) for n, (a, b) in enumerate(zip(q0, q1))]
    lfo = [{"shape": "sine", "rate": rate, "delay": round(0.12 + 0.06 * i, 2), "rise": 0.4, "phase": round(0.23 * i, 2)}, {"shape": "sine", "rate": round(rate * 0.87, 2), "delay": 0.3, "rise": 0.6, "phase": round(0.37 * i, 2)},
           *[{"shape": "wander", "rate": round(r + s * i, 2), "retrigger": False} for r, s in ((1.3, 0.17), (7, 0.9), (3.1, 0.3))]]
    return {"tables": {"a": BASIC}, "osc": [O(SAW, 0.5, random_phase=1.0, fine=fine, pan=pan)], "noise": {"level": 0.0, "color": "pink"},
            "filter": F("lp12", 3200, 0.0, keytrack=0.3),
            "env": {"amp": ENV(round((0.13 if choir else 0.095) + late, 3), 0.4, 0.93, 0.2 if choir else 0.14, curve=1.5), "env2": ENV(0.0, round(0.16 + late, 3), 0.0, 0.05, curve=2), "env3": ENV(0.02, 0.12, 0.0, 0.05, curve=2),
                    "env4": ENV(round(0.16 + late, 3), 0.1, 1.0, 0.15, curve=1), "env5": ENV(1.4, 0.1, 1.0, 0.3, curve=0), "env6": ENV(0.0, 0.0, 1.0, 20.0, curve=0)},
            "lfo": lfo, "macros": [{"name": "open", "value": 1.0}, {"name": "front", "value": AH}, {"name": "opera", "value": 1.0}, {"name": "breath", "value": 0.2}],
            "mod": [M("lfo1", "pitch", vib), M("lfo2", "pitch", round(vib * 0.2, 3)), M("lfo3", "pitch", 0.07), M("lfo4", "pitch", 0.05), M("env2", "pitch", -scoop), VIA("env2", "pitch", round(scoop * 0.7, 3), "random"),
                    M("breath", "noise.level", 0.015), VIA("env3", "noise.level", 0.06, "breath"), M("env4", "filter.cutoff", 1.3), M("velocity", "filter.cutoff", 1.0), M("lfo5", "filter.cutoff", 0.25), M("lfo5", "level", 0.08),
                    M("env5", "level", 0.2), M("env5", "filter.cutoff", 0.5), M("opera", "filter.cutoff", 0.4), M("env6", "level", g[0]), M("key", "level", round(loud + g[5], 3)), *morph, *vowel, M("opera", "effects7.gain_db", ring[1])],
            "voice": {"polyphony": 6} if choir else {"mono": True, "legato": True, "glide": 0.07}, "effects": fx, "send": 0.42 if choir else 0.3, **({"gain_db": -6} if choir else {})}

# 四个人：嗓子大小、揉音快慢、开口晚多少、音差（音分）、站的位置
PEOPLE = [(1, 5.6, 0, 0, -0.3), (1.04, 5.95, 0.035, 6, 0.1), (0.965, 5.25, 0.06, -7, 0.3), (1.015, 5.45, 0.02, 3, -0.1)]
def section(plain, form, ring, vib, at, mouth, keys, **k):
    return [singer(plain, form, ring, round(vib * (1 + 0.12 * (i - 1.5)), 3), rate, 0.4 + 0.2 * i, mouth, keys, size=size, late=late, fine=fine, pan=round(at + p, 2), i=i, choir=True, **k) for i, (size, rate, late, fine, p) in enumerate(PEOPLE)]

FIT = TIGHT("Keep the saw: the vocal folds. The vowel is made by the resonances after it, so another wave changes the throat, not the word.")
SOLO = lambda who, more: ("%s singing bel canto on \"ah\" (or, with `open` and `front`, oo, oh, eh, ee): a saw through five resonances that stay where they are while the pitch moves - vocal folds and a mouth, no recording. Overlapping notes are sung on one breath and slide into each other; "
                          "after a gap the voice starts afresh, from a little below the note. Long notes swell. %s One note at a time. For the other sounds of a choir use the `bel-canto-` sections" % (who, more))
GROUP = lambda who, more: ("%s of an opera chorus on \"ah\" (or, with `open` and `front`, oo, oh, eh, ee): four singers on every note, each with a throat, a vibrato, a moment of entering and a place on the stage of their own; oscillators, no recording. Play chords. %s" % (who, more))
synth = lambda *a, **k: c.synth(*a, version=3, date="2026-12-25", **k)
synth("bel-canto-woman", "美声女声独唱", "lead", SOLO("A woman", "Above F5 the vowel fades, as it does in every soprano."), [57, 84], FIT, MACROS, layers=[singer(WOMAN, OPERA["woman"], (3200, 11), 0.62, 6.0, 0.7, MOUTH["woman"], (60, 84), loud=-0.38)], aux=[HALL(2.6, 0.85, 0.5)])
synth("bel-canto-man", "美声男声独唱", "lead", SOLO("A tenor", "Strongest from C4 to A4."), [45, 72], FIT, MACROS, layers=[singer(MAN, OPERA["man"], (2850, 15), 0.58, 5.6, 0.7, MOUTH["man"], (48, 72))], aux=[HALL(2.6, 0.85, 0.5)])
CHOIR = dict(aux=[HALL(3.2, 0.9, 0.5)])
synth("bel-canto-sopranos", "美声合唱：女高音", "pad", GROUP("The sopranos", "The top line of a mixed choir, or both upper parts of a women's choir."), [60, 84], FIT, MACROS, layers=section(WOMAN, OPERA["soprano"], (3200, 8), 0.42, -0.45, MOUTH["woman"], (60, 84), loud=-0.38), **CHOIR)
synth("bel-canto-altos", "美声合唱：女低音", "pad", GROUP("The altos", "The warm middle, under the sopranos."), [53, 76], FIT, MACROS, layers=section(LOWER(WOMAN, 0.93), OPERA["alto"], (3000, 9), 0.38, 0.4, MOUTH["alto"], (55, 76), loud=-0.15), **CHOIR)
synth("bel-canto-tenors", "美声合唱：男高音", "pad", GROUP("The tenors", "They shine from E4 up."), [48, 72], FIT, MACROS, layers=section(MAN, OPERA["tenor"], (2850, 11), 0.4, -0.15, MOUTH["man"], (50, 72)), **CHOIR)
synth("bel-canto-basses", "美声合唱：男低音", "pad", GROUP("The basses", "Down to D2; single notes or open fifths at the bottom, chords only above C3."), [38, 64], FIT, MACROS, layers=section(LOWER(MAN, 0.92), OPERA["bass"], (2550, 11), 0.36, 0.2, MOUTH["bass"], (40, 64)), **CHOIR)

# ================================================================ 呼麦
def throat():
    gallop = {"shape": [[0, 0.7], [0.06, 1], [0.3, 0.3], [0.42, 0.4], [0.5, 0.95], [0.62, 0.45], [0.75, 0.8], [0.88, 0.25], [1, 0.7]], "beats": 1, "bipolar": False, "retrigger": False}
    roll = {"shape": [[0, 1], [0.18, 0.85], [0.42, 0.1], [0.55, 0.05], [0.8, 0.75], [1, 1]], "beats": 0.5, "bipolar": False, "retrigger": False}
    wander = lambda rate: {"shape": "wander", "rate": rate, "retrigger": False}
    eq = lambda shape, f, q, g=None: {"type": "eq", "shape": shape, "frequency": f, "q": q, **({} if g is None else {"gain_db": g})}
    # 两层是同一个嗓子：音高的动静一样；`deep` 从本音换到低八度（假声带隔一下才合一次）
    both = [M("lfo1", "pitch", 0.09), M("lfo2", "pitch", 0.05), M("lfo3", "pitch", 0.035), M("env2", "pitch", -0.8), M("deep", "osc1.level", -0.45), M("deep", "osc2.level", 0.5)]
    layer = lambda **k: {"tables": {"a": BASIC}, "osc": [O(SAW, 0.5, random_phase=0.0), O(SAW, 0.0, octave=-1, random_phase=0.0)], "lfo": [{"shape": "sine", "rate": 5.0, "delay": 0.8, "rise": 1.2}, wander(1.1), wander(6.5), gallop, roll, wander(3.3)],
                         "macros": [{"name": n, "value": v} for n, v in (("tone", 0.5), ("whistle", 0.8), ("deep", 0.0), ("roll", 0.0))], "voice": {"mono": True, "legato": True, "glide": 0.09}, **k}
    sway = lambda target, source, by, deep, up: [VIA(source, target, deep, by), M(by, target, up - deep)]          # LFO 是 0…1：在 1 的时候比平时响 up，在 0 的时候轻 deep - up
    drone = layer(noise={"level": 0.0008, "color": "pink"}, filter=F("lp12", 4600, 0.0, keytrack=0.2, drive_db=4), env={"amp": ENV(0.07, 0.3, 0.92, 0.16, curve=1), "env2": ENV(0.0, 0.14, 0.0, 0.05, curve=2)}, send=0.12,
        effects=[eq("lowpass", 420, 11), eq("lowpass", 1050, 3), eq("lowpass", 2800, 14), eq("lowpass", 3250, 26), eq("lowpass", 3900, 12), eq("highpass", 280, 0.7), eq("peak", 1300, 0.6, 0)],
        mod=[*both, M("whistle", "level", -0.8), M("deep", "level", 0.3), M("lfo3", "level", 0.08), M("lfo6", "level", 0.12), *sway("level", "lfo4", "wheel", 0.9, 0.25), *sway("effects7.gain_db", "lfo5", "roll", 17, 4), M("whistle", "effects6.frequency", -110),
             # 低沉喉音：两个共振差一个八度，跟着 tone 走
             M("deep", "effects1.frequency", 72), VIA("tone", "effects1.frequency", 200, "deep"), M("deep", "effects1.q", 5), M("deep", "effects2.frequency", -110), VIA("tone", "effects2.frequency", 500, "deep"), M("deep", "effects2.q", 19)])
    whistle = layer(filter=F("bp12", 1046.5, 0.98, keytrack=1.0), env={"amp": ENV(0.3, 0.3, 1.0, 0.12, curve=1), "env2": ENV(0.0, 0.14, 0.0, 0.05, curve=2), "env3": ENV(0.0, 0.0, 1.0, 20.0, curve=0)}, send=0.16, gain_db=-2,
        effects=[eq("highpass", 350, 0.7), eq("peak", 3200, 2, 6), eq("peak", 1500, 0.3, 0), eq("peak", 1500, 0.3, 0)],
        mod=[*both, M("tone", "filter.cutoff", 2.0), M("env3", "level", -1.0), M("whistle", "level", 3.0), VIA("tone", "level", 1.5, "whistle"), M("lfo6", "level", 0.25), *sway("effects3.gain_db", "lfo5", "roll", 20, 5), *sway("effects4.gain_db", "lfo4", "wheel", 32, 6)])
    return [drone, whistle]
TONE = ", ".join("%d = %.2f" % (n, (math.log2(n) - 2) / 2) for n in (6, 7, 8, 9, 10, 11, 12, 13, 14, 16))
synth("throat-singer", "呼麦", "lead", "Throat singer: one person, two notes. The key is the drone, a tight throat; above it a whistle, which is no second note but one harmonic of the drone picked out by a very sharp resonance - so it is always in tune with the key, and its melody is played with `tone`, "
      "not with the keys. Styles of Tuva: khoomei (`whistle` 0.3), sygyt (1), kargyraa (`deep` 1, `whistle` 0 - 0.3), borbangnadyr (`roll` 1), ezengileer (the modulation wheel up: the gait of a horse, one stride a beat). Hold one key for a whole phrase, C3 - F3. One note at a time", [41, 57],
      TIGHT("Keep the saw: every harmonic has to be there to be picked."),
      {"tone": "which harmonic of the key whistles: " + TONE + ". 6 8 9 10 12 are a pentatonic scale. Automate it in steps with a slide of about a tenth of a beat; with `deep` it moves the vowel as well", "whistle": "how loud the whistle is; the drone steps back as it grows", "deep": "from the drone to a growl an octave below it", "roll": "the harmonics roll like a stream, twice a beat"},
      layers=throat(), aux=[HALL(1.6, 0.6, 0.5)])

# ================================================================ 泛音歌手·清唱
def clear():
    """当代欧洲那种复调泛音唱法：嗓子松、干净，基音和泛音各唱一条旋律。和呼麦一样是两层同一个嗓子，数是照真人的示范量的：泛音比基音响 5…9 dB、晚 0.2…0.3 秒出来，换音滑 0.15 秒，揉音 5.3 Hz。"""
    walk, points = [(0, 4), (3, 5), (5, 6), (8, 5), (10, 8), (13, 6), (15, 5), (16, 4)], [[0, 0.0]]          # 自己爬的路：第几拍到第几个泛音，每一级都停住
    for (_, a), (at, b) in zip(walk, walk[1:]): points += [[round((at - 0.35) / 16, 4), round(math.log2(a / 4) / 2, 4)], [round(at / 16, 4), round(math.log2(b / 4) / 2, 4)]]
    eq = lambda shape, f, q, g=None: {"type": "eq", "shape": shape, "frequency": f, "q": q, **({} if g is None else {"gain_db": g})}
    both = [M("lfo1", "pitch", 0.17), M("lfo2", "pitch", 0.05), M("lfo3", "pitch", 0.025), M("env2", "pitch", -0.35)]
    layer = lambda **k: {"tables": {"a": BASIC}, "osc": [O(SAW, 0.5, random_phase=0.0)],
                         "lfo": [{"shape": "sine", "rate": 5.3, "delay": 0.4, "rise": 1.0}, *[{"shape": "wander", "rate": r, "retrigger": False} for r in (0.9, 5.5, 2.7)], {"shape": points, "beats": 16, "bipolar": False, "retrigger": True}],
                         "macros": [{"name": n, "value": v} for n, v in (("climb", 0.0), ("wander", 1.0), ("whistle", 0.7), ("breath", 0.2))], "voice": {"mono": True, "legato": True, "glide": 0.14}, **k}
    scoop = ENV(0.0, 0.2, 0.0, 0.05, curve=2)
    voice = layer(noise={"level": 0.0, "color": "pink"}, filter=F("lp12", 340, 0.0, keytrack=1.0), env={"amp": ENV(0.16, 0.4, 0.95, 0.3, curve=1), "env2": scoop}, send=0.3, effects=[eq("highpass", 90, 0.7)],
        mod=[*both, M("breath", "noise.level", 0.05), M("velocity", "filter.cutoff", 0.35), M("lfo4", "level", 0.1)])
    # 越高的泛音在锯齿波里越弱：`climb` 一边往上挑一边补响
    whistle = layer(filter=F("bp12", 1046.5, 0.98, keytrack=1.0), env={"amp": ENV(0.45, 0.3, 1.0, 0.3, curve=1), "env2": scoop, "env3": ENV(0.0, 0.0, 1.0, 20.0, curve=0)}, send=0.36, gain_db=-5,
        effects=[eq("highpass", 500, 0.7), eq("peak", 3450, 5, 11), eq("lowpass", 3000, 0.8)],
        mod=[*both, M("env3", "level", -1.0), M("whistle", "level", 1.5), M("climb", "filter.cutoff", 2.0), M("wheel", "filter.cutoff", 2.0), VIA("lfo5", "filter.cutoff", 2.0, "wander"), VIA("climb", "level", 3.4, "whistle"), VIA("lfo5", "level", 2.38, "wander"), M("key", "level", -0.5), M("lfo4", "level", 0.15)])
    return [voice, whistle]
CLIMB = ", ".join("%d = %.2f" % (n, (math.log2(n) - 2) / 2) for n in (4, 5, 6, 7, 8, 9, 10))
synth("overtone-singer-clear", "泛音歌手·清唱", "lead", "Overtone singer, clear voice: one relaxed, clean voice singing two melodies at once - the keys sing the lower one, `climb` the upper one, a glassy whistle that is always one harmonic of the key. Left alone it climbs by itself, a step every few beats. "
      "To write both lines set `wander` to 0 and automate `climb`: hold the key and climb the harmonics; or hold the upper note while the key moves (G6 is harmonic 8 of G3, 6 of C4, 5 of E-flat 4, 4 of G4); or move them in opposite directions. Overlapping notes are sung on one breath. "
      "G3 - G4 is home. One note at a time. For a dark drone use `overtone-singer`, for a pressed throat and a piercing whistle `throat-singer`", [48, 67],
      TIGHT("Keep the saw: every harmonic has to be there to be picked."),
      {"climb": "which harmonic of the key whistles: " + CLIMB + ". Automate it in steps with a slide of about 0.15 s, with `wander` at 0", "wander": "how much the whistle climbs by itself; 0 leaves it to `climb`", "whistle": "how loud the whistle is", "breath": "how much air there is in the voice"},
      layers=clear(), aux=[HALL(2.6, 0.85, 0.5)])

MINE = c.ALL[FIRST:]
if __name__ == "__main__":
    print(len(MINE), "instrument(s) written:", ", ".join(a[0] for a in MINE))
    ARIA = [(55, 0, 1.5), (60, 1.5, .5), (64, 2, 2), (62, 4, 1), (60, 5, .5), (59, 5.5, .5), (60, 6, 1.6), (57, 8, 1), (62, 9, 1), (65, 10, 2), (64, 12, .5), (62, 12.5, .5), (60, 13, .5), (59, 13.5, .5), (62, 14, 1.6),
            (60, 16, 1), (64, 17, 1), (67, 18, 1.5), (65, 19.5, .5), (69, 20, 3), (67, 23, .6), (65, 24, 1), (64, 25, 1), (62, 26, 1), (59, 27, 1), (60, 28, 4)]
    solo = lambda up: [N(p + up, s, l + (0.04 if any(abs(s + l - t) < 0.01 for _, t, _ in ARIA) else 0), round(0.6 + 0.012 * (p - 55), 2)) for p, s, l in ARIA]
    chords = lambda *rows: [N(p, i * 4, 3.8, 0.55 + 0.07 * i) for i, row in enumerate(rows) for p in row]
    PHRASES = {"bel-canto-woman": (solo(12), 66, 33), "bel-canto-man": (solo(0), 66, 33),
               "bel-canto-sopranos": (chords([62, 69], [67, 71], [71, 74], [74, 79], [73, 81], [74, 78]), 60, 25), "bel-canto-altos": (chords([54, 62], [59, 62], [62, 67], [67, 71], [64, 73], [66, 74]), 60, 25),
               "bel-canto-tenors": (chords([50, 57], [55, 59], [59, 62], [62, 67], [61, 69], [62, 66]), 60, 25), "bel-canto-basses": (chords([38, 45], [43, 50], [47, 54], [52, 59], [45, 52], [38, 50]), 60, 25)}
    steps, at, tune = [], 0, []
    for n, l in ((9, 4), (10, 1), (12, 3), (10, 1), (9, 1), (8, 2), (9, 4), (12, 2), (13, 1), (12, 1), (10, 2), (9, 1), (10, 1), (8, 2), (9, 1), (8, 1), (6, 4)):
        x = (math.log2(n) - 2) / 2; steps += [[at - 0.04, steps[-1][1]], [at + 0.05, x]] if steps else [[0, x]]; at += l
    PHRASES["throat-singer"] = ([N(52, 0, 15.6), N(52, 16, 15.6)], 84, 33, {"tone": steps, "whistle": [[0, 0.1], [2.5, 1], [32, 1]]})
    steps, at, tune = [], 0, []
    for p, n, l in ((60, 4, 2), (60, 5, 1), (60, 6, 3), (60, 5, 1), (60, 8, 2), (60, 6, 1), (60, 5, 2), (60, 4, 4), (60, 6, 3), (63, 5, 3), (60, 6, 2), (55, 8, 4), (60, 6, 4), (60, 4, 2), (58, 5, 2), (56, 6, 2), (55, 8, 3), (55, 9, 1), (55, 8, 1), (55, 6, 1), (55, 5, 2), (60, 4, 2), (60, 5, 1), (60, 6, 5)):
        x = (math.log2(n) - 2) / 2; steps += [[at - 0.03, steps[-1][1]], [at + 0.1, x]] if steps else [[0, x]]
        if tune and tune[-1][0] == p: tune[-1][2] += l
        else: tune.append([p, at, l])
        at += l
    PHRASES["overtone-singer-clear"] = ([N(p, s, l + 0.05, 0.72) for p, s, l in tune], 66, at + 1, {"climb": steps, "wander": [[0, 0]]})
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
        with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(3) as ex:
            for n, (I, pk) in zip(names, ex.map(lambda n: render(n, os.path.join(d, n + ".wav")), names)):
                c.LEVELS[n] = round(max(-18.0, min(18.0, c.LEVELS.get(n, 0.0) + min(-19.0 - I, -3.0 - pk))), 1); print("%-18s %6.1f LUFS, peak %5.1f  →  level %+.1f dB" % (n, I, pk, c.LEVELS[n]))
        json.dump(c.LEVELS, open(c.LEVELS_FILE, "w"), indent=1, sort_keys=True); print("levels saved: run again to write the files with them")
    if "--audition" in sys.argv:
        base = os.path.expanduser(sys.argv[sys.argv.index("--audition") + 1]); os.makedirs(base, exist_ok=True)
        zh = lambda n: json.load(open(os.path.join(c.ROOT, "instruments", "synth", c.OWNER, n, n + ".yinse.json")))["zh"]
        with ThreadPoolExecutor(3) as ex:
            for n, r in zip(names, ex.map(lambda x: render(x[1], os.path.join(base, "%02d-%s（%s）.wav" % (x[0], zh(x[1]), x[1]))), enumerate(names, 1))): print("%-18s %6.1f LUFS, peak %5.1f dBFS" % (n, *r))
