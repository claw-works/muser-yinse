#!/usr/bin/env python3
"""Versilian Community Sample Library（CC0）里的乐器 → yinse。
用法：python3 scripts/vcsl.py <VCSL 的本地目录> <VCSL 的 SFZ 所在目录> [名字…]      不写名字 = 下面表里的全做
采样在 master 分支，SFZ 在 v1.2.2-RC 这个 tag 上（"SFZ Build"）。每个采样是哪个键、该补多少音量，照库自己的 SFZ：
  - 键（pitch_keycenter）：VCSL 的文件名比实际低一个八度（它把中央 C 叫 C3），4 尺的音栓按"按的键"来排（响的比键高八度）；
  - 音量（volume）：原始采样各录各的，响度差到 30 dB；库的 SFZ 给每个采样一个补偿，照它补了再提取。
羽管键琴的止音时间：量它自己的 release 采样从最响掉 20 dB 用多久（取中位数），乘 3 当作到 -60 dB。"""
import sys, os, re, glob, json, shutil, subprocess, tempfile, datetime
import numpy as np
from scipy.io import wavfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REC = "Aerophones/Edge-blown Aerophones/"; ZI = "Chordophones/Zithers/"
# 名字: (族, 采样目录, release 目录或 None, 选项, 英文, 中文, SFZ 的名字)
TABLE = {
    "soprano-recorder": ("blow", REC + "Baroque Soprano Recorder/Sustain", None, ["--held", "--glide", "0.005"], "Soprano recorder (baroque)", "高音竖笛（巴洛克）", "Baroque Soprano Recorder - Sustain"),
    "alto-recorder": ("blow", REC + "Baroque Alto Recorder/Sustain", None, ["--held", "--glide", "0.005"], "Alto recorder (baroque)", "中音竖笛（巴洛克）", "Baroque Alto Recorder - Sustain"),
    "alto-recorder-vib": ("blow", REC + "Baroque Alto Recorder/SusVib", None, ["--held", "--glide", "0.005"], "Alto recorder (baroque), with vibrato", "中音竖笛（巴洛克，带气颤）", "Baroque Alto Recorder - SusVib"),
    "tenor-recorder": ("blow", REC + "Baroque Tenor Recorder/Sustain", None, ["--held", "--glide", "0.005"], "Tenor recorder (baroque)", "次中音竖笛（巴洛克）", "Baroque Tenor Recorder - Sustain"),
    "tenor-recorder-vib": ("blow", REC + "Baroque Tenor Recorder/SusVib", None, ["--held", "--glide", "0.005"], "Tenor recorder (baroque), with vibrato", "次中音竖笛（巴洛克，带气颤）", "Baroque Tenor Recorder - SusVib"),
    "bass-recorder": ("blow", REC + "Baroque Bass Recorder/Sustain", None, ["--held", "--glide", "0.005"], "Bass recorder (baroque)", "低音竖笛（巴洛克）", "Baroque Bass Recorder - Sustain"),
    "bass-recorder-vib": ("blow", REC + "Baroque Bass Recorder/SusVib", None, ["--held", "--glide", "0.005"], "Bass recorder (baroque), with vibrato", "低音竖笛（巴洛克，带气颤）", "Baroque Bass Recorder - SusVib"),
    "renaissance-organ-8": ("blow", REC + "Renaissance Organ/8'", None, ["--held", "--poly"], "Renaissance organ, 8' stop", "文艺复兴管风琴（8 尺音栓）", "Renaissance Organ - 8'"),
    "renaissance-organ-4": ("blow", REC + "Renaissance Organ/4'", None, ["--held", "--poly"], "Renaissance organ, 4' stop (sounds an octave above the key)", "文艺复兴管风琴（4 尺音栓，比键高八度）", "Renaissance Organ - 4'"),
    "renaissance-organ-full": ("blow", REC + "Renaissance Organ/Full", None, ["--held", "--poly"], "Renaissance organ, full (8' and 4' together)", "文艺复兴管风琴（全开）", "Renaissance Organ - Full"),
    "french-harpsichord": ("pluck", ZI + "Harpsichord, French/Sustains", ZI + "Harpsichord, French/Releases", ["--fixed-velocity"], "Harpsichord, French, one 8' register", "羽管键琴（法式）", "Harpsichord, French"),
    "flemish-harpsichord": ("pluck", ZI + "Harpsichord, Flemish/Sustains/Low", ZI + "Harpsichord, Flemish/Releases/Low", ["--fixed-velocity"], "Harpsichord, Flemish, 8' register", "羽管键琴（佛兰德式）", "Harpsichord, Flemish - 8'"),
    # 库里目录叫 "High" 的那一组，它的 SFZ 叫 4'
    "flemish-harpsichord-4": ("pluck", ZI + "Harpsichord, Flemish/Sustains/High", ZI + "Harpsichord, Flemish/Releases/High", ["--fixed-velocity"], "Harpsichord, Flemish, 4' register (sounds an octave above the key)", "羽管键琴（佛兰德式，4 尺弦，比键高八度）", "Harpsichord, Flemish - 4'"),
    "italian-harpsichord": ("pluck", ZI + "Harpsichord, Italian/Sustains/stop1", ZI + "Harpsichord, Italian/Releases/stop1", ["--fixed-velocity"], "Harpsichord, Italian, one register", "羽管键琴（意大利式）", "Harpsichord, Italian"),
    "english-harpsichord": ("pluck", ZI + "Harpsichord, English/Sustains/Normal", ZI + "Harpsichord, English/Releases/Normal", ["--fixed-velocity"], "Harpsichord, English (a Zuckermann kit instrument)", "羽管键琴（英式）", "Harpsichord, English - Normal"),
    "english-harpsichord-lute": ("pluck", ZI + "Harpsichord, English/Sustains/Lute", ZI + "Harpsichord, English/Releases/Lute", ["--fixed-velocity"], "Harpsichord, English, the stop the library calls 'Lute'", "羽管键琴（英式，琉特音栓）", "Harpsichord, English - Lute"),
}
# 名字 → 各音响度差保留多少（没写就是 1）。竖笛：库里低音比高音轻 25 dB 上下，合奏里低音声部听不见；
# 听过"照库的 / 减半 / 拉平"三种之后定的减半（2026-12-08）
SLOPE = {n: 0.5 for n in ("soprano-recorder", "alto-recorder", "alto-recorder-vib", "tenor-recorder", "tenor-recorder-vib", "bass-recorder", "bass-recorder-vib")}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

def read(path):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); sr, y = wavfile.read(path)
    y = y.astype(np.float64); y = y.mean(axis=1) if y.ndim > 1 else y
    return sr, y / (np.abs(y).max() + 1e-12)

def release_time(folder):
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "*.wav"))):
        sr, y = read(f); e = np.sqrt(np.convolve(y ** 2, np.ones(sr // 100) / (sr // 100), "same")); pk = int(np.argmax(e)); d = 20 * np.log10(e[pk:] / e[pk] + 1e-9)
        if (d < -20).any(): out.append(np.argmax(d < -20) / sr)
    return (float(np.median(out)), len(out)) if out else (None, 0)

def muser(*a):
    r = subprocess.run(["muser", "yinse", *a], capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit(r.stderr[-800:])
    return r.stdout + r.stderr

def regions(sfz):
    out, grp = [], {}
    for blk in re.split(r"(?=<group>|<region>)", open(sfz).read()):
        kv = dict(re.findall(r"(\w+)=([^\n]+?)(?=\s+\w+=|\n|$)", blk))
        if blk.startswith("<group>"): grp = kv
        elif blk.startswith("<region>"): out.append({**grp, **kv})
    return out

def note_levels(spec, pitches):
    """每个音单独吹 1 秒，量各自多响（dB）。"""
    notes = [dict(start=i * 4, length=2, pitch=p, velocity=0.8) for i, p in enumerate(pitches)]
    with tempfile.TemporaryDirectory() as td:
        json.dump(dict(name="lv", tempo=120, tracks=[dict(name="t", instrument=spec, clips=[dict(start=0, length=len(pitches) * 4 + 4, notes=notes)])]), open(td + "/p.muser.json", "w"))
        subprocess.run(["muser", "render", td + "/p.muser.json", "-o", td + "/p.wav"], capture_output=True, check=True)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); sr, y = wavfile.read(td + "/p.wav")
    y = y.astype(np.float64) / float(2 ** (8 * y.dtype.itemsize - 1)); y = y.mean(axis=1) if y.ndim > 1 else y
    return np.array([10 * np.log10(np.mean(y[int((i * 2 + 0.2) * sr):int((i * 2 + 0.9) * sr)] ** 2) + 1e-12) for i in range(len(pitches))])

def build(vcsl, sfzdir, name):
    fam, src, rel, opts, en, zh, sfz = TABLE[name]
    used = {}
    for g in regions(os.path.join(sfzdir, sfz + ".sfz")):
        if g.get("trigger") == "release": continue
        used.setdefault(int(g["pitch_keycenter"]), g)                       # 同一个键录了几遍的只用第一遍
    work = tempfile.mkdtemp(); parent = os.path.join(vcsl, src.split("/")[0], src.split("/")[1]); loaded = {}; vols = []
    for key, g in used.items():
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); sr, y = wavfile.read(os.path.join(parent, g["sample"]))
        y = y.astype(np.float64) / float(2 ** (8 * y.dtype.itemsize - 1)) * 10 ** (float(g.get("volume", 0)) / 20); loaded[key] = (sr, y); vols.append(float(g.get("volume", 0)))
    # SLOPE：各音之间响度的差保留多少（1 = 照库的；0.5 = 差距减半；0 = 拉平）。只对吹的乐器；用每个采样"持续部分"的响度算
    slope = float(os.environ.get("VCSL_SLOPE", SLOPE.get(name, 1.0))); snote = ""
    if slope != 1.0:
        snote = " The level differences between the notes are kept at %g of what the library plays (in dB, around the median note): as the library plays them the low notes are some 25 dB below the high ones and cannot be heard in an ensemble; chosen by ear among 1, 0.5 and 0." % slope
        def held(y):
            m = y.mean(axis=1) if y.ndim > 1 else y; e = np.sqrt(np.convolve(m ** 2, np.ones(4800) / 4800, "same")); return 20 * np.log10(np.percentile(e, 80) + 1e-12)
        lv = {k_: held(y) for k_, (sr, y) in loaded.items()}; med = float(np.median(list(lv.values())))
        loaded = {k_: (sr, y * 10 ** ((slope - 1.0) * (lv[k_] - med) / 20)) for k_, (sr, y) in loaded.items()}
    top = max(np.abs(y).max() for _, y in loaded.values()); k = 0.9 / top                              # 整件一起缩到不削波（各音之间的比例不动）
    for key, (sr, y) in loaded.items():
        wavfile.write(os.path.join(work, "%s%d.wav" % (NAMES[key % 12], key // 12 - 1)), sr, (y * k * (2 ** 31 - 1)).astype(np.int32))
    out_dir = os.path.join(os.environ.get("VCSL_OUT", os.path.join(ROOT, "instruments")), fam, "vcsl", name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    extra = []; rnote = ""
    if rel:
        t20, n = release_time(os.path.join(vcsl, rel))
        if t20: extra = ["--release", "%.2f" % (3 * t20)]; rnote = " Release time: the library's %d release samples fall 20 dB in %.2f s (median); three times that is taken as the time to -60 dB. The release samples themselves (the quill passing back over the string) are not reproduced." % (n, t20)
    log = muser("extract", work, "-o", out, "--name", name, *opts, *extra)
    cmp_ = muser("compare", out, work); db = float(re.search(r"mean spectral difference ([\d.]+) dB", cmp_).group(1))
    t = json.load(open(out)); lnote = ""
    if fam == "blow":
        # muser 的音量校准是"一段跨两个八度的参考乐句整体 -20 LUFS"。竖笛高音比低音响 20 多 dB，整体响度全由最高那几个音定，
        # 结果常用的中低音区比别的乐器轻十来 dB。这里改成让"中间那个音"和"整段的平均"一样响（各音之间的比例不动）。
        lv = note_levels("yinse:" + out, sorted({round(n["pitch"]) for n in t["notes"]})); up = float(np.clip(10 * np.log10(np.mean(10 ** (lv / 10))) - np.median(lv), 0, 12))
        if up >= 1.0:
            t["level_db"] = round(t["level_db"] + up, 1); json.dump(t, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
            lnote = " Level: raised by %.1f dB above muser's usual calibration, so that the middle of the range (the median sampled note), not the loud top, is at the reference level; the notes keep their relative levels (the lowest is %.0f dB below the highest, as the library plays them)." % (up, lv.max() - lv.min())
    ps = sorted({round(n["pitch"]) for n in t["notes"]}); rng = "%s%d-%s%d" % (NAMES[ps[0] % 12], ps[0] // 12 - 1, NAMES[ps[-1] % 12], ps[-1] // 12 - 1)
    if fam == "blow":
        how = "plays several notes at once" if "--poly" in opts else "a solo instrument: overlapping notes are slurred"
        vib = (" Vibrato as measured in the samples by default (%g cents, %g Hz): change it with `vibrato_depth`." % (t["vibrato_cents"], t["vibrato_hz"])) if t.get("vibrato_cents") else " Plays straight by default (`vibrato_depth` adds vibrato)."
        desc = "%s: sustained notes, %d sampled pitches (%s); %s.%s" % (en, len(ps), rng, how, vib)
    else:
        desc = "%s: %d recordings (%s). No dynamics: every note is equally loud whatever the velocity, as on the instrument; notes stop when they end." % (en, len(used), rng)
    octave = "Keys and levels follow the library's own SFZ (%s.sfz, tag v1.2.2-RC): each sample sits on its pitch_keycenter (the file names are an octave below scientific pitch) and gets its `volume` (%.1f to %.1f dB here; the raw samples differ by up to 30 dB)." % (sfz, min(vols), max(vols))
    if "4'" in sfz: octave += " A 4' stop sounds an octave above the key: the instrument is laid out by key, so it plays an octave above the written note."
    meta = dict(name=name, owner="vcsl", zh=zh, family=fam, description=desc,
                source=dict(title="Versilian Community Sample Library: " + sfz + ".sfz", url="https://github.com/sgossner/VCSL", author="Versilian Studios (Sam Gossner and contributors)", license="CC0-1.0"),
                extracted=dict(muser=subprocess.run(["muser", "--version"], capture_output=True, text=True).stdout.split()[-1], date=str(datetime.date.today()), recordings=len(used), compare_db=db,
                               table_version=t.get("version", 1), command="python3 scripts/vcsl.py <VCSL> <SFZ> %s  # muser yinse extract %s" % (name, " ".join(opts + extra)), notes=octave + snote + rnote + lnote))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2); shutil.rmtree(work)
    print("%-26s %s  %d 个音  %.2f dB  %s" % (name, rng, len(used), db, " ".join(extra)), flush=True)

if __name__ == "__main__":
    for n in (sys.argv[3:] or list(TABLE)): build(sys.argv[1], sys.argv[2], n)
