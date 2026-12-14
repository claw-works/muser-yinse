#!/usr/bin/env python3
"""别的 SFZ 音源（不是 VCSL、VSCO 的）→ yinse。每件一条，写在下面的 LIBS 里：来源、许可证、用哪个 SFZ（或它 #include 的映射文件）、怎么取。

    python3 scripts/sfzlib.py <名字…>          # 不写名字 = 全做
    SAMPLES=~/Music/Samples（默认）：每个来源 git clone 到 $SAMPLES/<dir> 下（见各条的 url）

和 scripts/vcsl.py 的第二批同一个做法：
  - 每个键、每个力度层取第一个轮换（seq_position=1）；松键的（trigger=release）、只在某个 CC 下才响的不用；
  - 音量 = SFZ 的 volume + 力度的平方（amp_veltrack 写了 0 就不跟力度）；敲、拨的记在层的正中间，长音的记在层的下沿和上沿；
  - tune 照 SFZ（把采样率乘 2^(tune/1200)，数据不动），但把音推得更远的不照它；offset 照它；
  - 敲、拨的 ampeg_release 不超过 2 秒就 `--release` 它；
  - `shift`：SFZ 把采样放在比实际低几个八度的键上（靠它自己的"八度"控制器挪回来）时，这里放回实际的音高（量谐波定的，不信文件名），写在 meta 里。"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, warnings
import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcsl import cents_off, NAMES, load_any, note_levels  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.expanduser(os.environ.get("SAMPLES", "~/Music/Samples"))
KAR = dict(author="Karoryfer Samples (D. Smolken)", license="CC0-1.0")
FP = dict(license="CC0-1.0")

# 名字: dict(fam, owner, dir（$SAMPLES 下）, sfz（相对 dir）, base（采样路径相对的目录，默认 sfz 所在的目录）, mode=modal|held, en, zh, opts, shift, title, url, author, license, note, keep(region)->bool, strokes, stroke_base)
ERHU_KNOWN = ' Known problem (muser 0.9 engine or extractor, reported, not fixed here): rendered notes carry low-frequency thumps that the recordings do not have (they have nothing below 120 Hz): about 17 dB below the overall level 0.1-0.2 s into every note, and on slurs between touching notes much louder (up to +2 dB on erhu-sul-tasto). The extracted attack overshoot is large (`onset` +10.6 dB, +18 dB on sul tasto; the VSCO violin, which renders clean, has +5.9 dB).'

LIBS = {
    "erhu": dict(known=True, fam="bow", owner="karoryfer", dir="aliexpress-erhu", sfz="Programs/modules/maps/erhu_sus_map.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.03"],
                 en="Erhu (a cheap one, played by a violinist), long bows", zh="二胡（长弓）",
                 shift_note=" (the file names are an octave above that: erhu_d5 sounds D4, the open inner string)", title="aliexpress-erhu (SFZ, long samples: erhu_sus_map.sfz)", url="https://github.com/sfzinstruments/aliexpress-erhu", **KAR,
                 note=" Recorded straight (the library adds its vibrato with an LFO): muser's `vibrato_depth` adds it here. One dynamic: the library's dynamics are a CC1 volume, not recordings."),
    "erhu-staccato": dict(known=True, fam="bow", owner="karoryfer", dir="aliexpress-erhu", sfz="Programs/modules/maps/erhu_sus_map.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.03"],
                          strokes="Programs/modules/maps/erhu_stac_map.sfz", stroke_base="erhu",
                          en="Erhu, short bows", zh="二胡（短弓）",
                          title="aliexpress-erhu (SFZ, long and short samples: erhu_sus_map.sfz, erhu_stac_map.sfz)", url="https://github.com/sfzinstruments/aliexpress-erhu", **KAR),
    "erhu-sul-tasto": dict(known=True, fam="bow", owner="karoryfer", dir="aliexpress-erhu", sfz="Programs/modules/maps/erhu_st_map.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.03"],
                           en="Erhu, sul tasto (bowed over the neck end: softer, fewer high partials)", zh="二胡（靠指板拉，音色柔）",
                           title="aliexpress-erhu (SFZ, sul tasto samples: erhu_st_map.sfz)", url="https://github.com/sfzinstruments/aliexpress-erhu", **KAR),
    "hungarian-zither": dict(fam="pluck", owner="karoryfer", dir="hungarian_zither", sfz="Programs/mappings/mel.sfz", base="Programs", shift=24, opts=["--release", "0.3"],
                             en="Hungarian zither (a prime zither in G), the melody strings plucked", zh="匈牙利齐特琴（旋律弦，拨）",
                             title="hungarian_zither (SFZ, melody samples: mappings/mel.sfz)", url="https://github.com/sfzinstruments/hungarian_zither", **KAR,
                             note=" Melody strings only: the library's down and up strums (all strings, drones included, one per key) are not single notes and are not made here. Notes stop 0.3 s after they end, as the library's melody program does."),
    "button-accordion": dict(fam="blow", owner="freepats", dir="button-accordion-HN", sfz="PRESET Button Accordion HN tuned.sfz", mode="held", opts=["--ensemble", "2"],
                             en="Button accordion (Hohner), treble side", zh="按键手风琴（Hohner，右手）",
                             title="Button Accordion HN (FreePats, SFZ+FLAC 2024-03-29, \"PRESET Button Accordion HN tuned.sfz\")", url="https://freepats.zenvoid.org/Organ/accordion.html",
                             author="recorded by Jeff Stauffer; samples processed and sound bank made by michael02022 for the FreePats project", **FP,
                             note=" Every note sounds two reeds of about the same strength, a few hertz apart (122/123 Hz on B2, 291/295 Hz on D4, 518/525 Hz on C5): the accordion's beating. It is extracted as an ensemble of two (`--ensemble 2`), as far apart as measured; the beats do not fall at the same moments as in the recordings, which the frame-by-frame comparison counts (6.0 dB as one voice, 4.6 dB as two)."
                                  " Seventeen sampled pitches, B2-G5 (the file names are an octave above the key, the library maps them so); the notes between are muser's. The release samples (the bellows closing) are not used."),
    "hang": dict(fam="strike", owner="freepats", dir="hang-D-minor", sfz="Hang-D-minor 20220330.sfz",
                 en="Hang (handpan) in D minor, played with the hands", zh="手碟（Hang，D 小调）",
                 title="Hang D minor (FreePats, SFZ+FLAC 2022-03-30)", url="https://freepats.zenvoid.org/ChromaticPercussion/hang.html",
                 author="hang played by Mar; recorded by Gonzalo and Roberto (roberto@zenvoid.org) for the FreePats project", **FP,
                 note=" Only the hang's own nine notes are recorded (A3 D4 E4 F4 G4 A4 Bb4 C5 D5; the library's README also lists C4, which is not in it); the library leaves the other keys silent, because every note carries the others resonating in D minor and shifting it would shift that chord too. "
                      "muser fills the other keys from the nearest recorded note anyway: keep to the nine. The first of each note's five random takes is used. Notes ring on (the library releases them in 8 s)."),
    # ---- 第二批（2026-12-13）----
    "lyre": dict(fam="pluck", owner="karoryfer", dir="cithara-barbarica", sfz="Programs/02-cithara_barbarica_finger.sfz", base="Programs", shift=12,
                 en="Cithara barbarica (a ten-string medieval lyre, metal strings), plucked with the fingers", zh="中世纪里拉琴（十弦，金属弦，指弹）",
                 title="cithara-barbarica (SFZ, 02-cithara_barbarica_finger.sfz, commit a47c10d)", url="https://github.com/sfzinstruments/cithara-barbarica", **KAR,
                 note=" Ten strings, ten pitches (E4 F#4 G#4 B4 C#5 D#5 E5 F#5 G#5 A5; the top string's file is named b5 but it is tuned to A, as the library maps it): the keys between are muser's, from the neighbouring strings."),
    "lyre-nail": dict(fam="pluck", owner="karoryfer", dir="cithara-barbarica", sfz="Programs/03-cithara_barbarica_nail.sfz", base="Programs", shift=12,
                      en="Cithara barbarica (a ten-string medieval lyre), plucked with the nails", zh="中世纪里拉琴（指甲弹）",
                      title="cithara-barbarica (SFZ, 03-cithara_barbarica_nail.sfz, commit a47c10d)", url="https://github.com/sfzinstruments/cithara-barbarica", **KAR,
                      note=" Ten strings, ten pitches (E4-A5, the same tuning as `lyre`): the keys between are muser's, from the neighbouring strings."),
    "bass-tagelharpa": dict(fam="pluck", owner="karoryfer", dir="Karoryfer.HorsePulse", sfz="Programs/03-pluck.sfz", base="Programs", keep=lambda r, k: "/fx/" not in r["_path"].replace("\\", "/"),
                            en="Bass tagelharpa (a bowed lyre with horsehair strings), plucked", zh="低音塔格尔哈帕琴（马尾弦，拨）",
                            title="Horse Pulse (SFZ, 03-pluck.sfz, commit 6f4749d)", url="https://github.com/sfzinstruments/Karoryfer.HorsePulse", **KAR,
                            note=" The library's scrapes, nail plucks, flams and effects are not made here. Known: from D3 up the recordings die away fast (about 50 dB down in half a second) but the extracted notes ring on much longer (only 8-20 dB down), so those notes compare at 5-18 dB and the mean is high; the low notes compare at about 1 dB. An extractor matter (the decay fit on these short, noisy horsehair notes), left for muser."),
    "steel-drum": dict(fam="strike", owner="jlearman", dir="jlearman.SteelDrum", sfz="jSteelDrum.sfz",
                       en="Steel drum (a chromatic C tenor pan)", zh="钢鼓（C 调高音钢鼓）",
                       title="jSteelDrum version 2 (SFZ, jSteelDrum.sfz, commit dc15a36)", url="https://github.com/sfzinstruments/jlearman.SteelDrum", author="Jeff Learman", license="Unlicense",
                       note=" The first of each layer's random takes is used. On the softest layer of the upper notes the other pan notes ringing in sympathy are as loud as the struck note or louder (as recorded: Bb5 soft is mostly 263-347 Hz), so those notes sound blurred; the louder layers are clean."),
    "cp80": dict(fam="strike", owner="gregsullivan", dir="GregSullivan.E-Pianos", sfz="CP80/CP80.sfz",
                 en="Yamaha CP80 electric grand piano", zh="雅马哈 CP80 电三角钢琴",
                 title="E-Pianos: Yamaha CP80 (SFZ, CP80.sfz, commit 8c3e581)", url="https://github.com/sfzinstruments/GregSullivan.E-Pianos", author="Greg Sullivan", license="CC-BY-3.0"),
    "pianet-t": dict(fam="strike", owner="gregsullivan", dir="GregSullivan.E-Pianos", sfz="Pianet T/Pianet T.sfz",
                     en="Hohner Pianet T (type 2) electric piano", zh="Hohner Pianet T 电钢琴",
                     title="E-Pianos: Hohner Pianet T (SFZ, Pianet T.sfz, commit 8c3e581)", url="https://github.com/sfzinstruments/GregSullivan.E-Pianos", author="Greg Sullivan", license="CC-BY-3.0",
                     note=" The release samples (the reed damped) are not used."),
    "wurlitzer": dict(fam="strike", owner="gregsullivan", dir="GregSullivan.E-Pianos", sfz="Wurlitzer EP200/Wurlitzer EP200.sfz",
                      en="Wurlitzer EP200 electric piano", zh="Wurlitzer EP200 电钢琴",
                      title="E-Pianos: Wurlitzer EP200 (SFZ, Wurlitzer EP200.sfz, commit 8c3e581)", url="https://github.com/sfzinstruments/GregSullivan.E-Pianos", author="Greg Sullivan", license="CC-BY-3.0"),
    "rhodes": dict(fam="strike", owner="jlearman", dir="jlearman.jRhodes3d", sfz="jRhodes3d-st.sfz",
                   en="Rhodes Mark I Stage 73 electric piano (1977)", zh="Rhodes Mark I 电钢琴（1977）",
                   title="jRhodes3d (SFZ, jRhodes3d-st.sfz, commit 4508215 of 2026-11-22)", url="https://github.com/sfzinstruments/jlearman.jRhodes3d", author="Jeff Learman", license="CC-BY-4.0",
                   note=" Licence: the samples are CC BY 4.0 by the repository's LICENSE since 2026-11-22 (before, CC BY-NC; the sfzinstruments website still says NC). The credit the author asks for: \"jRhodes3d - github.com/sfzinstruments/jlearman.jRhodes3d\"."),
    "ergo": dict(fam="bow", owner="karoryfer", dir="karoryfer.ergo", sfz="ergo_arco.sfz", mode="held", opts=["--glide", "0.04"],
                 en="Ergo electric upright bass, bowed", zh="Ergo 电立式贝斯（弓拉）",
                 title="Ergo (SFZ, ergo_arco.sfz, commit c3232f0)", url="https://github.com/sfzinstruments/karoryfer.ergo", **KAR,
                 note=" The lowest string is tuned down to E0 (21 Hz, measured: its fundamental is in the recordings). Known: it compares high (about 6.5 dB arco, 5.2 dB pizz) though the pitches are right and the long-term spectrum is within about 1 dB of the recording from 150 Hz up and the envelope follows it; where the difference comes from is not found yet (left for muser)."),
    "ergo-pizz": dict(fam="pluck", owner="karoryfer", dir="karoryfer.ergo", sfz="ergo_pizz.sfz",
                      en="Ergo electric upright bass, plucked", zh="Ergo 电立式贝斯（拨）",
                      title="Ergo (SFZ, ergo_pizz.sfz, commit c3232f0)", url="https://github.com/sfzinstruments/karoryfer.ergo", **KAR,
                 note=" The lowest string is tuned down to E0 (21 Hz, measured: its fundamental is in the recordings). Known: it compares high (about 6.5 dB arco, 5.2 dB pizz) though the pitches are right and the long-term spectrum is within about 1 dB of the recording from 150 Hz up and the envelope follows it; where the difference comes from is not found yet (left for muser)."),
    "voice-a": dict(fam="blow", owner="karoryfer", dir="legato_vocal_tutorial", sfz="Programs/02-basic_monophonic_no_vibrato_a.sfz", base="Programs", mode="held", shift=-12, opts=["--glide", "0.06"],
                    shift_note=" (the file names follow the keys: vowel_a_c4 sounds C3, 131 Hz)",
                    en="Voice singing \"a\" (from Karoryfer's Hadzi-Fia), no vibrato", zh="人声（唱 a，无颤音）",
                    title="legato_vocal_tutorial (SFZ, the \"a\" vowel sustains of Hadzi-Fia: 02-basic_monophonic_no_vibrato_a.sfz, commit fac6461)", url="https://github.com/sfzinstruments/legato_vocal_tutorial", **KAR,
                    note=" One vowel only, sung straight (the library has no vibrato samples: `vibrato_depth` adds it). The library's legato transition samples are not used; muser slurs overlapping notes itself."),
    "bagpipe": dict(fam="blow", owner="freepats", dir="bagpipe", sfz="Bagpipe 20260806.sfz", mode="held", opts=["--glide", "0.005"], keep=lambda r, k: k >= 60,
                    en="Bagpipe in G (by Remy Dubois, built by Olle Geris), the chanter", zh="风笛（G 调，旋律管）",
                    title="Bagpipe (FreePats, SFZ+FLAC 2026-08-06)", url="https://freepats.zenvoid.org/Ethnic/bagpipe.html",
                    author="recorded by Gilles Sadowski; FreePats project", **FP,
                    note=" The chanter only: the two drones are `bagpipe-drones` (play both instruments together for the full sound)."),
    "bagpipe-drones": dict(fam="blow", owner="freepats", dir="bagpipe", sfz="Bagpipe 20260806.sfz", mode="held", opts=["--poly"], keep=lambda r, k: k < 60,
                           en="Bagpipe in G, the drones (G2 the low drone, G3 the high one)", zh="风笛（G 调，持续低音管）",
                           title="Bagpipe (FreePats, SFZ+FLAC 2026-08-06)", url="https://freepats.zenvoid.org/Ethnic/bagpipe.html",
                           author="recorded by Gilles Sadowski; FreePats project", **FP,
                           note=" The two drones, tuned to G: play G2 and G3 (other keys transpose them, as in the library). Plays several notes at once, under `bagpipe` (the chanter) on another track."),
}


def keynum(v):
    """SFZ 的键：数字，或者音名（c4 = 60，c#4 / db4）。"""
    v = str(v).strip()
    if re.fullmatch(r"-?\d+", v): return int(v)
    m = re.fullmatch(r"([a-gA-G])([#b]?)(-?\d+)", v)
    if not m: raise ValueError("not a key: %r" % v)
    return 12 * (int(m[3]) + 1) + "c d ef g a b".index(m[1].lower()) + {"#": 1, "b": -1, "": 0}[m[2]]


def expand(path, base, seen=(), defs=None):
    """#include（相对 base）展开、#define 换掉（被包含的文件里定义的，包含它的文件里也算），注释去掉。"""
    top = defs is None; defs = {} if top else defs; out = []
    for line in open(path, errors="ignore").read().splitlines():
        line = re.sub(r"//.*", "", line)
        m = re.match(r'\s*#define\s+(\$\w+)\s+(\S+)', line)
        if m: defs[m[1]] = m[2]; continue
        m = re.match(r'\s*#include\s+"([^"]+)"', line)
        if m:
            inc = os.path.join(base, m[1].replace("\\", "/"))
            if os.path.isfile(inc) and inc not in seen: out.append(expand(inc, base, seen + (inc,), defs))
            continue
        out.append(line)
    text = "\n".join(out)
    if top:
        for k, v in sorted(defs.items(), key=lambda x: -len(x[0])): text = text.replace(k, v)
    return text


def regions(sfz, base):
    text = expand(sfz, base); ctx = {"control": {}, "global": {}, "master": {}, "group": {}}; cur = None; out = []
    for t in re.split(r"(<\w+>)", text):
        m = re.fullmatch(r"<(\w+)>", t)
        if m:
            cur = m[1]
            if cur == "global": ctx["global"], ctx["master"], ctx["group"] = {}, {}, {}
            if cur == "master": ctx["master"], ctx["group"] = {}, {}
            if cur == "group": ctx["group"] = {}
            continue
        if cur is None: continue
        ops = dict((k, v.strip()) for k, v in re.findall(r"(\w+)=((?:(?!\s+\w+=).)*)", t.replace("\n", " ").replace("\r", " ")))
        if cur == "region":
            r = {**ctx["global"], **ctx["master"], **ctx["group"], **ops}
            if r.get("sample", "").startswith("*"): continue
            r["_path"] = os.path.normpath(os.path.join(base, (ctx["control"].get("default_path", "") + r["sample"]).replace("\\", "/"))); out.append(r)
        elif cur in ctx: ctx[cur].update(ops)
    return out


def layered(spec, sfz, edges):
    """[(键, 力度 0…1, 增益 dB, region)]，和 vcsl.layered 一样的取法。"""
    d = os.path.join(SAMPLES, spec["dir"]); base = os.path.join(d, spec.get("base", os.path.dirname(sfz)))
    by, seen_paths = {}, set()
    for r in regions(os.path.join(d, sfz), base):
        if r.get("trigger") == "release" or int(r.get("seq_position", 1)) != 1 or float(r.get("lorand", 0)) > 0: continue
        if any(k.startswith(("on_locc", "on_hicc")) for k in r): continue
        if "xfout_lovel" in r: r["lovel"], r["hivel"] = r.get("lovel", "0"), str((int(r["xfout_lovel"]) + int(r["xfout_hivel"])) // 2)
        elif "xfin_lovel" in r: r["lovel"], r["hivel"] = str((int(r["xfin_lovel"]) + int(r["xfin_hivel"])) // 2 + 1), r.get("hivel", "127")
        k = keynum(r.get("pitch_keycenter", r.get("key", r.get("lokey", 60)))) + spec.get("shift", 0)
        if spec.get("keep") and not spec["keep"](r, k): continue
        if r["_path"] in seen_paths: continue                                 # 同一个采样映射了几遍（单声部 / 多声部、几个声部）：只要一次
        seen_paths.add(r["_path"])
        by.setdefault(k, {}).setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    out = []
    for k, ls in sorted(by.items()):
        split = {v: r for v, r in ls.items() if v != (0, 127)} or ls; seen = {}
        for (lo, hi), r in sorted(split.items(), key=lambda x: (x[0][1], x[0][0])): seen.setdefault(hi, (lo, hi, r))
        for lo, hi, r in seen.values():
            for at in ((max(lo, 13) / 127, hi / 127) if edges else ((lo + hi) / 2 / 127,)):
                at = round(at, 2); vt = float(r.get("amp_veltrack", 100)) / 100
                out.append((k, at, float(r.get("volume", 0)) + 20 * np.log10(1 - vt + vt * at * at), r))
    return out


def write_notes(spec, sfz, work, edges, strokes=False):
    items = layered(spec, sfz, edges); loaded, skipped, short, looped = [], [], [], []
    for k, at, g, r in items:
        p = r["_path"]
        if p.lower().endswith(".wav"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore"); sr, y = wavfile.read(p)
            y = (y.astype(np.float64) / float(2 ** (8 * y.dtype.itemsize - 1)) if y.dtype.kind == "i" else y.astype(np.float64))[int(r.get("offset", 0)):]
        elif "loop_end" in r:                                                 # 循环的采样：照原采样率读，循环点才对得上
            sr = int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split()[0])
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-"], capture_output=True, check=True).stdout
            y = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)[int(r.get("offset", 0)):]
        else: sr, y = 48000, load_any(p, int(r.get("offset", 0)))
        if "loop_end" in r and r.get("loop_mode", "loop_continuous") in ("loop_continuous", "loop_sustain"):
            # 采样器按住键时把 loop_start..loop_end 一遍遍放下去：照这样放到 4 秒（长音提取要 2 秒以上），数据不改
            off = int(r.get("offset", 0)); ls, le = int(r["loop_start"]) - off, int(r["loop_end"]) - off + 1
            if 0 <= ls < le <= len(y) and len(y) < 4 * sr:
                head, loop = y[:le], y[ls:le]; y = np.concatenate([head] + [loop] * int(np.ceil((4 * sr - len(head)) / len(loop))))[:4 * sr]; looped.append(1)
        y = y * 10 ** (g / 20)
        if len(y) < 0.35 * sr and not strokes: short.append("%s%d (%.2f s)" % (NAMES[k % 12], k // 12 - 1, len(y) / sr)); continue
        tune = float(r.get("tune", 0))
        if tune:
            raw = cents_off(y, sr, k)
            if raw is not None and abs(raw + tune) > abs(raw) + 15: skipped.append("%s%d (%+.0f, the sample is %+.0f)" % (NAMES[k % 12], k // 12 - 1, tune, raw)); tune = 0
        loaded.append((k, at, int(round(sr * 2 ** (tune / 1200))), y, tune))
    top = max(np.abs(y).max() for _, _, _, y, _ in loaded)
    for k, at, sr, y, _ in loaded: wavfile.write(os.path.join(work, "%d_v%.2f.wav" % (k, at)), sr, (y / top * 0.9).astype(np.float32))
    vols = [float(r.get("volume", 0)) for *_, r in items]
    return dict(looped=len(looped), n=len(loaded), tuned=sum(1 for *_, t in loaded if t), skipped=sorted(set(skipped)), short=short, vol=(min(vols), max(vols)),
                rel=[float(r["ampeg_release"]) for *_, r in items if "ampeg_release" in r])


def muser(*a):
    r = subprocess.run(["muser", *a], capture_output=True, text=True)
    if r.returncode: raise SystemExit("muser %s: %s" % (" ".join(a[:2]), (r.stdout + r.stderr)[-800:]))
    return r.stdout + r.stderr


def build(name):
    spec = LIBS[name]; fam = spec["fam"]; held = spec.get("mode") == "held"; opts = (["--held"] if held else []) + list(spec.get("opts", []))
    work = tempfile.mkdtemp(); info = write_notes(spec, spec["sfz"], work, held); n = info["n"]; short_dir = None
    if spec.get("strokes"):
        short_dir = tempfile.mkdtemp(); n += write_notes(spec, spec["strokes"], short_dir, False, strokes=True)["n"]; opts += ["--strokes", short_dir]
    rnote = ""
    if not held and "--release" not in opts:
        rel = min(info["rel"]) if info["rel"] else None
        if rel is not None and rel <= 2: opts += ["--release", "%g" % rel]; rnote = " Notes stop when they end: the SFZ releases them in %g s." % rel
    out_dir = os.path.join(ROOT, "instruments", fam, spec["owner"], name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", work, "-o", out, "--name", spec["en"], *opts)
    if spec.get("strokes"): db = json.load(open(os.path.join(os.path.dirname(out_dir), spec["stroke_base"], "meta.json")))["extracted"]["compare_db"]
    else: db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    t = json.load(open(out)); ps = sorted({round(x["pitch"]) for x in t["notes"]}); rng = "%s%d-%s%d" % (NAMES[ps[0] % 12], ps[0] // 12 - 1, NAMES[ps[-1] % 12], ps[-1] // 12 - 1)
    lnote = ""
    if held and fam == "blow":                                                # 和 vcsl.py 一样：音域中间的音在参考响度上
        lv = note_levels("yinse:" + out, ps); up = float(np.clip(10 * np.log10(np.mean(10 ** (lv / 10))) - np.median(lv), 0, 12))
        if up >= 1.0:
            t["level_db"] = round(t["level_db"] + up, 1); json.dump(t, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
            lnote = " Level: raised by %.1f dB so that the middle of the range is at the reference level; the notes keep their relative levels." % up
    if held:
        how = "every note is one short stroke (%.0f ms, then it dies away) whatever its written length" % (t["stroke_s"] * 1000) if t.get("stroke_s") else ("plays several notes at once, each by %s voices slightly apart in pitch" % opts[opts.index("--ensemble") + 1] if "--ensemble" in opts else "plays several notes at once") if "--poly" in opts or "--ensemble" in opts else "a solo instrument: overlapping notes are slurred (`\"solo\": 0` in instrument_params for chords)"
        vib = "" if t.get("stroke_s") else (" Vibrato as measured in the samples by default (%g cents, %g Hz): change it with `vibrato_depth`." % (t["vibrato_cents"], t["vibrato_hz"])) if t.get("vibrato_cents") else " Plays straight by default (`vibrato_depth` adds vibrato)."
        desc = "%s: %s, %d sampled pitches (%s); %s.%s" % (spec["en"], "short notes" if t.get("stroke_s") else "sustained notes", len(ps), rng, how, vib)
    else:
        vels = sorted({round(x.get("velocity", 0), 2) for x in t["notes"]})
        desc = "%s: %d recordings, %d pitches (%s), %s.%s" % (spec["en"], n, len(ps), rng, "%d velocity layers" % len(vels) if len(vels) > 1 else "one velocity layer", rnote)
    notes = ("Keys and levels follow the library's SFZ (%s): the first round robin of every key and velocity layer; its `volume` (%.1f to %.1f dB) and velocity squared applied, each sample entered %s."
             % (", ".join(os.path.basename(s) for s in [spec["sfz"]] + ([spec["strokes"]] if spec.get("strokes") else [])), *info["vol"], "at the bottom and the top of its velocity layer" if held else "at the middle of its velocity layer"))
    if spec.get("shift"):
        sh = spec["shift"]; no = abs(sh) // 12
        notes += " The SFZ maps the samples %s %s the pitch they sound%s; here they are at the pitch they sound, measured from their harmonics%s." % (
            "an octave" if no == 1 else "%d octaves" % no, "below" if sh > 0 else "above", " (its octave control moves them back)" if sh > 0 else "", spec.get("shift_note", ""))
    if spec.get("strokes"): notes += " The timbre is the long notes'; the attack, the length of a stroke and its decay are measured from the short samples. The comparison figure is the long-note instrument's (%s)." % spec["stroke_base"]
    if info["tuned"] or info["skipped"]:
        notes += " %d samples carry a `tune` correction in the SFZ; it is applied" % (info["tuned"] + len(info["skipped"])) + (", except where it moves the note further from its key, left as recorded: %s." % ", ".join(info["skipped"]) if info["skipped"] else ".")
    if info["short"]: notes += " Not used, too short to measure: %s." % ", ".join(info["short"])
    if info.get("looped"): notes += " The samples are short (1.4-2 s) and loop while the key is held: their loops are played out to 4 s, as the sampler does, before measuring."
    meta = dict(name=name, owner=spec["owner"], zh=spec["zh"], family=fam, description=desc,
                source=dict(title=spec["title"], url=spec["url"], author=spec["author"], license=spec["license"]),
                extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=n, compare_db=db, table_version=t.get("version", 1),
                               command="python3 scripts/sfzlib.py %s  # muser yinse extract %s" % (name, " ".join("<short samples>" if o == short_dir else o for o in opts)),
                               notes=notes + lnote + spec.get("note", "") + (ERHU_KNOWN if spec.get("known") else "")))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("  recordings kept in", work)
    else:
        shutil.rmtree(work)
        if short_dir: shutil.rmtree(short_dir)
    print("%-22s %s  %d recordings  %.2f dB  %s" % (name, rng, n, db, " ".join(o for o in opts if o != short_dir)), flush=True)


# ---------------------------------------------------------------------------
# 打击乐：一个键一种打法，照库里的键位（它们都是自己的键位，不是 GM 的）；同一个键上的几个力度层是这件的几层，取每层的第一个轮换。
# pieces: {键: (名字, 中文)}；keep(r, k)：哪些 region 要（比如只要一支话筒的）。
KITS = {
    "bobobo": dict(owner="karoryfer", dir="karoryfer.gogodze-phu-vol-i", sfz="Programs/Bobobo.sfz", base="Programs",
                   en="Bobobo drums (five drums from Ghana)", zh="加纳 bobobo 鼓",
                   title="Gogodze Phu Vol I (SFZ, Bobobo.sfz, commit 7452f62)", url="https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i", **KAR,
                   pieces={36: ("bass", "低音鼓"), 38: ("tenor_large", "中音鼓（大）"), 39: ("tenor_large_2", "中音鼓（大，第二种打法）"), 40: ("tenor_small", "中音鼓（小）"),
                           41: ("tenor_small_2", "中音鼓（小，第二种打法）"), 43: ("treble_large", "高音鼓（大）"), 44: ("treble_large_2", "高音鼓（大，第二种打法）"),
                           45: ("treble_small", "高音鼓（小）"), 46: ("treble_small_2", "高音鼓（小，第二种打法）")},
                   note=" The library's keys (36-46), not General MIDI's. One stroke for the bass drum and two for each of the others, as recorded; four velocity layers each. The library's tune, mute and tune-spread controls are not made here."),
    "cajon": dict(owner="karoryfer", dir="karoryfer.gogodze-phu-vol-i", sfz="Programs/Cajon.sfz", base="Programs", keep=lambda r, k: r["_path"].endswith("_cnd.wav") and k != 57,
                  en="Cajon", zh="卡洪鼓",
                  title="Gogodze Phu Vol I (SFZ, Cajon.sfz, commit 7452f62)", url="https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i", **KAR,
                  pieces={48: ("hit_1", "拍击（位置 1，中心）"), 49: ("hit_2", "拍击（位置 2）"), 50: ("hit_3", "拍击（位置 3）"), 51: ("hit_4", "拍击（位置 4）"), 52: ("hit_5", "拍击（位置 5，上沿）"),
                          53: ("side", "侧面拍"), 54: ("side_2", "侧面拍（另一种）"), 55: ("no_snare_1", "拍击（去掉响弦，像康加）"), 56: ("no_snare_2", "拍击（去掉响弦，另一个位置）")},
                  note=" The library's keys (48-56). It records two microphones at once (a dynamic and a condenser) and plays both; here the condenser only. The finger rolls (key 57: held, with a dynamics and a location control) are not single hits and are not made."),
    "body-percussion": dict(owner="karoryfer", dir="body_percussion", sfz="Programs/body.sfz", base="Programs",
                            en="Body percussion (stomps, slaps, claps, snaps)", zh="身体打击乐（跺脚、拍身体、拍手、打响指）",
                            title="body_percussion (SFZ, body.sfz, commit 4ac9d89)", url="https://github.com/sfzinstruments/body_percussion", **KAR,
                            pieces={36: ("heel_l", "脚跟（左）"), 37: ("heel_r", "脚跟（右）"), 38: ("half_stomp_l", "半跺脚（左）"), 39: ("half_stomp_r", "半跺脚（右）"),
                                    40: ("stomp_l", "跺脚（左）"), 41: ("stomp_r", "跺脚（右）"), 42: ("belly_side_l", "拍肚子侧面（左）"), 43: ("belly_side_r", "拍肚子侧面（右）"),
                                    44: ("belly_center_l", "拍肚子中间（左手）"), 45: ("belly_center_r", "拍肚子中间（右手）"), 46: ("chest_thump", "捶胸"), 47: ("chest_side_l", "拍胸口侧面（左）"),
                                    48: ("chest_side_r", "拍胸口侧面（右）"), 49: ("shoulder_l", "拍肩膀（左）"), 50: ("shoulder_r", "拍肩膀（右）"), 51: ("head", "拍头"),
                                    52: ("cheek_l_out", "弹脸颊（左，鼓腮）"), 53: ("cheek_l_in", "弹脸颊（左，吸腮）"), 54: ("cheek_r_out", "弹脸颊（右，鼓腮）"), 55: ("cheek_r_in", "弹脸颊（右，吸腮）"),
                                    56: ("snap_l", "响指（左）"), 57: ("snap_r", "响指（右）"), 58: ("pinky_snap_l", "小指响指（左）"), 59: ("pinky_snap_r", "小指响指（右）"),
                                    60: ("finger_clap", "指拍"), 61: ("hand_clap", "拍手")},
                            note=" The library's keys (36-61). Two velocity layers where the library has them."),
}


def build_kit(name):
    spec = KITS[name]; d = os.path.join(SAMPLES, spec["dir"]); base = os.path.join(d, spec.get("base", os.path.dirname(spec["sfz"])))
    by = {}
    for r in regions(os.path.join(d, spec["sfz"]), base):
        if r.get("trigger") == "release" or int(r.get("seq_position", 1)) != 1 or float(r.get("lorand", 0)) > 0: continue
        k = keynum(r.get("pitch_keycenter", r.get("key", r.get("lokey", 60))))
        if k not in spec["pieces"] or (spec.get("keep") and not spec["keep"](r, k)): continue
        by.setdefault(k, {}).setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    work = tempfile.mkdtemp(); items = []; pieces = {}
    for k, (piece, zh) in sorted(spec["pieces"].items()):
        ls = by.get(k)
        if not ls: raise SystemExit("%s: no samples for key %d (%s)" % (name, k, piece))
        split = {v: r for v, r in ls.items() if v != (0, 127)} or ls
        for (lo, hi), r in sorted(split.items()):
            at = 0.8 if (lo, hi) == (0, 127) else round((lo + hi) / 2 / 127, 2); vt = float(r.get("amp_veltrack", 100)) / 100
            g = float(r.get("volume", 0)) + 20 * np.log10(1 - vt + vt * at * at)
            x = load_any(r["_path"], int(r.get("offset", 0)))[: 10 * 48000] * 10 ** (g / 20)
            items.append((k, piece, at, x))
        pieces[piece] = dict(key=k, zh=zh)
    top = max(np.abs(x).max() for *_, x in items)
    for k, piece, at, x in items: wavfile.write(os.path.join(work, "%d_%s_v%.2f.wav" % (k, piece, at)), 48000, (x / top * 0.9).astype(np.float32))
    json.dump({"name": spec["en"], "pieces": pieces}, open(os.path.join(work, "kit.json"), "w"), ensure_ascii=False, indent=1)
    out_dir = os.path.join(ROOT, "instruments", "kit", spec["owner"], name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", "--kit", work, "-o", out, "--name", spec["en"])
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1)); t = json.load(open(out))
    meta = dict(name=name, owner=spec["owner"], zh=spec["zh"], family="kit",
                description="%s: %d pieces, one stroke per key, on the library's own keys (%d-%d). The key table is in the README beside this file." % (spec["en"], len(pieces), min(spec["pieces"]), max(spec["pieces"])),
                source=dict(title=spec["title"], url=spec["url"], author=spec["author"], license=spec["license"]),
                extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=len(items), compare_db=db, kit_version=t.get("version", 1),
                               command="python3 scripts/sfzlib.py %s  # muser yinse extract --kit" % name,
                               notes="Keys and levels follow the library's SFZ (%s): the first round robin of every key and velocity layer; its `volume` and velocity squared applied, each sample entered at the middle of its velocity layer; at most the first 10 s of a sample.%s"
                                     % (os.path.basename(spec["sfz"]), spec.get("note", ""))))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("  recordings kept in", work)
    else: shutil.rmtree(work)
    print("%-22s %d pieces  %d recordings  %.2f dB" % (name, len(pieces), len(items), db), flush=True)


if __name__ == "__main__":
    for nm in sys.argv[1:] or list(LIBS) + list(KITS):
        (build_kit if nm in KITS else build)(nm)
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "index.py")], check=True)
