#!/usr/bin/env python3
"""美声的人声（默认唱"啊"，`vowel` 换元音）：独唱两件（女、男），合唱四件（女高、女低、男高、男低）。全是振荡器，没有采样，Apache-2.0。文件是 "version": 3。
一个人 = 声带（锯齿波，加一点气）→ 用力大小（低通）→ 口腔（五个串联的低通，每个的共振是一个共振峰，频率不跟着音高走）→ 歌手共振峰（3 千赫上下提一把）。
`vowel` 是一条路：0 乌 · 0.25 哦 · 0.5 啊 · 0.75 诶 · 1 衣，五套共振峰，中间连着过去（每个共振峰是旋钮的一条四次曲线，由几条调制加起来）；各元音的响度按共振峰算出来补平。
`opera` 从平常的嗓子拧到美声：共振峰挪过去、上面三个挤到一起、那一把提起来。一个声部是四个人：嗓子大小、揉音快慢、开口早晚、音准、站的位置都不一样。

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
# 美声的五个元音（乌 哦 啊 诶 衣）的头三个共振峰；"啊"用 OPERA 里的
VOWEL = {"woman": ([390, 540, None, 540, 350], [750, 880, None, 1950, 2350], [2800, 2820, None, 2900, 3000]), "alto": ([360, 500, None, 500, 325], [710, 830, None, 1880, 2200], [2650, 2670, None, 2750, 2850]),
         "man": ([320, 460, None, 450, 295], [680, 800, None, 1650, 2050], [2420, 2450, None, 2550, 2650]), "bass": ([300, 430, None, 420, 275], [640, 750, None, 1580, 1900], [2280, 2310, None, 2400, 2500])}
MACROS = {"vowel": "the vowel, all the way round the mouth: 0 oo, 0.25 oh, 0.5 ah, 0.75 eh, 1 ee, gliding in between: automate it to open a held chord from oo to ah",
          "opera": "from an everyday voice (0) to an operatic one (1): darker vowel, and the ring around 3 kHz that carries over an orchestra", "breath": "how much air there is in the voice", "vibrato": "how wide the vibrato is; 0 is a straight tone"}

def through(ys):
    """过 (0, 0.25, 0.5, 0.75, 1) 这五点的四次曲线：[常数, x, x², x³, x⁴ 的系数]。"""
    out = [0.0] * 5
    for i, y in enumerate(ys):
        poly, down = [1.0], 1.0
        for j in range(5):
            if j != i: poly = [a - j / 4 * b for a, b in zip([0.0] + poly, poly + [0.0])]; down *= (i - j) / 4
        out = [a + y * b / down for a, b in zip(out, poly)]
    return out
def by_vowel(target, ys, digits=1, via=None):
    """旋钮 `vowel` 怎么推 `target`：（vowel = 0 时的值, 几条调制）。调制的 `curve` c 是 x 的 8^c 次方。"""
    k = through(ys)
    return round(k[0], digits), [{**M("vowel", target, round(a, digits)), **({"curve": round(math.log(n, 8), 5)} if n > 1 else {}), **({"via": via} if via else {})} for n, a in enumerate(k[1:], 1)]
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

def singer(plain, form, ring, vib, rate, scoop, vowels, keys, *, loud=0.0, size=1.0, late=0.0, fine=0, pan=0.0, i=0, choir=False):
    """`ring`：(歌手共振峰的频率, 提多少 dB)；`loud`：每高一个八度响多少（女声唱高了基频正落在第一共振峰上，不压就突然响十几 dB）。"""
    (f0, b0), (f1, b1) = plain, form
    q0, q1 = [f / b for f, b in zip(f0, b0)], [f / b for f, b in zip(f1, b1)]
    fx = [{"type": "eq", "shape": "lowpass", "frequency": round(f * size, 1), "q": round(q, 2)} for f, q in zip(f0, q0)]
    fx += [{"type": "eq", "shape": "highpass", "frequency": 60 if choir else 90, "q": 0.7}, {"type": "eq", "shape": "peak", "frequency": round(ring[0] * size), "q": 1.8, "gain_db": 0}]
    # 元音：头三个共振峰的路；第一共振峰低的元音（乌、衣）共振也宽一点
    paths = [[y or f1[n] for y in ys] for n, ys in enumerate(vowels)] + [[f] * 5 for f in f1[3:]]
    narrow = [min(q1[0], q) for q in (5, 6, 99, 6, 5)]; vowel = []
    for n in range(3):
        fx[n]["frequency"], more = by_vowel("effects%d.frequency" % (n + 1), [(y - f1[n] + f0[n]) * size for y in paths[n]]); vowel += more
    fx[0]["q"], more = by_vowel("effects1.q", [q - q1[0] + q0[0] for q in narrow], 2); vowel += more
    # 响度：每个元音在音域两头各差"啊"多少，配成"常数 + 随音高"，再连成旋钮的曲线
    ends = [(k - 60) / 12 for k in keys]; gap = []
    for v in range(5):
        need = [(1.2 + loud * k) * (min(5.0, heard(f1, q1, ring, k) / heard([p[v] for p in paths], [narrow[v], *q1[1:]], ring, k)) - 1) for k in ends]
        slope = (need[1] - need[0]) / (ends[1] - ends[0]); gap.append((need[0] - slope * ends[0], slope))
    (flat, a), (tilt, b) = by_vowel("level", [g[0] for g in gap], 3), by_vowel("level", [g[1] for g in gap], 3, via="key"); vowel += a + b
    morph = [M("opera", "effects%d.frequency" % (n + 1), round((b - a) * size, 1)) for n, (a, b) in enumerate(zip(f0, f1))] + [M("opera", "effects%d.q" % (n + 1), round(b - a, 2)) for n, (a, b) in enumerate(zip(q0, q1))]
    lfo = [{"shape": "sine", "rate": rate, "delay": round(0.12 + 0.06 * i, 2), "rise": 0.4, "phase": round(0.23 * i, 2)}, {"shape": "sine", "rate": round(rate * 0.87, 2), "delay": 0.3, "rise": 0.6, "phase": round(0.37 * i, 2)},
           *[{"shape": "wander", "rate": round(r + s * i, 2), "retrigger": False} for r, s in ((1.3, 0.17), (7, 0.9), (3.1, 0.3))]]
    return {"tables": {"a": BASIC}, "osc": [O(SAW, 0.5, random_phase=1.0, fine=fine, pan=pan)], "noise": {"level": 0.0, "color": "pink"},
            "filter": F("lp12", 3200, 0.0, keytrack=0.3),
            "env": {"amp": ENV(round((0.13 if choir else 0.095) + late, 3), 0.4, 0.93, 0.2 if choir else 0.14, curve=1.5), "env2": ENV(0.0, round(0.16 + late, 3), 0.0, 0.05, curve=2), "env3": ENV(0.02, 0.12, 0.0, 0.05, curve=2),
                    "env4": ENV(round(0.16 + late, 3), 0.1, 1.0, 0.15, curve=1), "env5": ENV(1.4, 0.1, 1.0, 0.3, curve=0), "env6": ENV(0.0, 0.0, 1.0, 20.0, curve=0)},
            "lfo": lfo, "macros": [{"name": "vowel", "value": 0.5}, {"name": "opera", "value": 1.0}, {"name": "breath", "value": 0.2}, {"name": "vibrato", "value": 0.5}],
            "mod": [VIA("lfo1", "pitch", round(vib * 2, 3), "vibrato"), VIA("lfo2", "pitch", round(vib * 0.4, 3), "vibrato"), M("lfo3", "pitch", 0.07), M("lfo4", "pitch", 0.05), M("env2", "pitch", -scoop), VIA("env2", "pitch", round(scoop * 0.7, 3), "random"),
                    M("breath", "noise.level", 0.015), VIA("env3", "noise.level", 0.06, "breath"), M("env4", "filter.cutoff", 1.3), M("velocity", "filter.cutoff", 1.0), M("lfo5", "filter.cutoff", 0.25), M("lfo5", "level", 0.08),
                    M("env5", "level", 0.2), M("env5", "filter.cutoff", 0.5), M("opera", "filter.cutoff", 0.4), M("env6", "level", flat), M("key", "level", round(loud + tilt, 3)), *morph, *vowel, M("opera", "effects7.gain_db", ring[1])],
            "voice": {"polyphony": 6} if choir else {"mono": True, "legato": True, "glide": 0.07}, "effects": fx, "send": 0.42 if choir else 0.3, **({"gain_db": -6} if choir else {})}

# 四个人：嗓子大小、揉音快慢、开口晚多少、音差（音分）、站的位置
PEOPLE = [(1, 5.6, 0, 0, -0.3), (1.04, 5.95, 0.035, 6, 0.1), (0.965, 5.25, 0.06, -7, 0.3), (1.015, 5.45, 0.02, 3, -0.1)]
def section(plain, form, ring, vib, at, vowels, keys, **k):
    return [singer(plain, form, ring, round(vib * (1 + 0.12 * (i - 1.5)), 3), rate, 0.4 + 0.2 * i, vowels, keys, size=size, late=late, fine=fine, pan=round(at + p, 2), i=i, choir=True, **k) for i, (size, rate, late, fine, p) in enumerate(PEOPLE)]

FIT = TIGHT("Keep the saw: the vocal folds. The vowel is made by the resonances after it, so another wave changes the throat, not the word.")
SOLO = lambda who, more: ("%s singing bel canto on \"ah\" (or, with `vowel`, oo, oh, eh, ee): a saw through five resonances that stay where they are while the pitch moves - vocal folds and a mouth, no recording. Overlapping notes are sung on one breath and slide into each other; "
                          "after a gap the voice starts afresh, from a little below the note. Long notes swell. %s One note at a time. For the other sounds of a choir use the `bel-canto-` sections" % (who, more))
GROUP = lambda who, more: ("%s of an opera chorus on \"ah\" (or, with `vowel`, oo, oh, eh, ee): four singers on every note, each with a throat, a vibrato, a moment of entering and a place on the stage of their own; oscillators, no recording. Play chords. %s" % (who, more))
synth = lambda *a, **k: c.synth(*a, version=3, date="2026-12-25", **k)
synth("bel-canto-woman", "美声女声独唱", "lead", SOLO("A woman", "Above F5 the vowel fades, as it does in every soprano."), [57, 84], FIT, MACROS, layers=[singer(WOMAN, OPERA["woman"], (3200, 11), 0.62, 6.0, 0.7, VOWEL["woman"], (62, 81), loud=-0.38)], aux=[HALL(2.6, 0.85, 0.5)])
synth("bel-canto-man", "美声男声独唱", "lead", SOLO("A tenor", "Strongest from C4 to A4."), [45, 72], FIT, MACROS, layers=[singer(MAN, OPERA["man"], (2850, 15), 0.58, 5.6, 0.7, VOWEL["man"], (48, 69))], aux=[HALL(2.6, 0.85, 0.5)])
CHOIR = dict(aux=[HALL(3.2, 0.9, 0.5)])
synth("bel-canto-sopranos", "美声合唱：女高音", "pad", GROUP("The sopranos", "The top line of a mixed choir, or both upper parts of a women's choir."), [60, 84], FIT, MACROS, layers=section(WOMAN, OPERA["soprano"], (3200, 8), 0.42, -0.45, VOWEL["woman"], (62, 81), loud=-0.38), **CHOIR)
synth("bel-canto-altos", "美声合唱：女低音", "pad", GROUP("The altos", "The warm middle, under the sopranos."), [53, 76], FIT, MACROS, layers=section(LOWER(WOMAN, 0.93), OPERA["alto"], (3000, 9), 0.38, 0.4, VOWEL["alto"], (55, 74), loud=-0.15), **CHOIR)
synth("bel-canto-tenors", "美声合唱：男高音", "pad", GROUP("The tenors", "They shine from E4 up."), [48, 72], FIT, MACROS, layers=section(MAN, OPERA["tenor"], (2850, 11), 0.4, -0.15, VOWEL["man"], (50, 69)), **CHOIR)
synth("bel-canto-basses", "美声合唱：男低音", "pad", GROUP("The basses", "Down to D2; single notes or open fifths at the bottom, chords only above C3."), [38, 64], FIT, MACROS, layers=section(LOWER(MAN, 0.92), OPERA["bass"], (2550, 11), 0.36, 0.2, VOWEL["bass"], (40, 62)), **CHOIR)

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
    def render(name, out):
        notes, tempo, beats = PHRASES[name]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.muser.json")
            json.dump({"schema_version": 1, "name": name, "tempo": tempo, "tracks": [{"name": name, "instrument": "yinse:synth/%s/%s" % (c.OWNER, name), "clips": [{"start": 0, "length": beats, "notes": notes}]}]}, open(p, "w"))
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
