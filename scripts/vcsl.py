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

# ---------------------------------------------------------------------------
# 第二批起：照 SFZ 全读（力度层、轮换、tune、offset），和 scripts/vsco.py 一个做法。上面那 16 件还是 build() 做，结果不变。
#   - 每个键、每个力度层取第一个轮换（seq_position=1）；松键的采样（trigger=release）不用；
#   - 音量 = 库的 volume + 力度的平方（amp_veltrack 默认 100；写了 0 就不跟力度）；敲、拨的记在层的正中间，长音的记在层的下沿和上沿；
#   - tune（音分）：采样文件声明的采样率乘 2^(tune/1200)，音高就和采样器放的一样，数据一点不动；offset：从那一点开始；
#   - 敲、拨的止音：SFZ 的 ampeg_release 不超过 2 秒就 `--release` 它（松键就停），长的（10 多秒）就是一直响完；
#   - GESTURE：同一件乐器的另一个 SFZ，采样名后加 `_tremolo` / `_vibrato` 一起放进去，muser 只量这个动作，不当音色。
# 名字: dict(fam, sfz, mode=modal|held, en, zh, opts=[], gestures={sfz: 动作})
VS = "Idiophones/Struck Idiophones/"; VP = "Idiophones/Plucked Idiophones/"; FA = "Aerophones/Free Aerophones/"; EB = "Aerophones/Edge-blown Aerophones/"; RA = "Aerophones/Reed Aerophones/"
MORE = {
    "kalimba-kenya": dict(fam="pluck", sfz=VP + "Kalimba, Kenya", en="Kalimba (Kenya)", zh="卡林巴（肯尼亚）"),
    "kalimba-tanzania": dict(fam="pluck", sfz=VP + "Kalimba, Tanzania", en="Kalimba (Tanzania)", zh="卡林巴（坦桑尼亚）"),
    "mbira-mavembe": dict(fam="pluck", sfz=VP + "Mbira Mavembe (Gandanga), Zimbabwe, Low G", en="Mbira mavembe (gandanga), Zimbabwe, low G", zh="姆比拉 mavembe（津巴布韦，低音 G）", note=" The buzzers on the instrument (rattles that sound with every note) put about a tenth of the energy between the partials; it is kept only as band noise, so this is the least close of the mbiras."),
    "mbira-nyamaropa": dict(fam="pluck", sfz=VP + "Mbira dzaVadzimu Nyamaropa, Zimbabwe, Low B", en="Mbira dzavadzimu, nyamaropa tuning, Zimbabwe, low B", zh="姆比拉 dzavadzimu（津巴布韦，nyamaropa 定弦，低音 B）"),
    "nyunga-nyunga": dict(fam="pluck", sfz=VP + "Nyunga Nyunga, Mozambique, Low F", en="Nyunga nyunga mbira, Mozambique, low F", zh="纽加纽加姆比拉（莫桑比克，低音 F）", note=" The buzzers on the instrument (rattles that sound with every note) put about a seventh of the energy between the partials; it is kept only as band noise."),
    "balafon": dict(fam="strike", sfz=VS + "Balafon - Traditional Mallet", en="Balafon, traditional mallets", zh="巴拉风（传统槌）"),
    "balafon-soft": dict(fam="strike", sfz=VS + "Balafon - Soft Mallet", en="Balafon, soft mallets", zh="巴拉风（软槌）"),
    "balafon-hard": dict(fam="strike", sfz=VS + "Balafon - Hard Mallet", en="Balafon, hard mallets", zh="巴拉风（硬槌）"),
    "dan-tranh": dict(fam="pluck", sfz=ZI + "Dan Tranh - Normal", en="Dan tranh (Vietnamese zither)", zh="越南筝（弹筝）",
                      gestures={ZI + "Dan Tranh - Tremolo": "tremolo", ZI + "Dan Tranh - Vibrato": "vibrato"}),
    # 敲、拨，有音高的（和 VSCO 那几件有一部分是同一批录音：VCSL 的多了音、力度层、槌）
    "concert-harp": dict(fam="pluck", sfz="Chordophones/Composite Chordophones/Concert Harp", en="Concert harp", zh="竖琴（音乐会）"),
    "folk-harp": dict(fam="pluck", sfz="Chordophones/Composite Chordophones/Folk Harp", en="Folk harp (lever harp)", zh="民间竖琴（勾片竖琴）"),
    "strumstick": dict(fam="pluck", sfz="Chordophones/Composite Chordophones/Strumstick", en="Strumstick (a three-string diatonic fretted instrument, fingerpicked)", zh="Strumstick（三弦自然音阶拨弦琴，指弹）"),
    "vibraphone": dict(fam="strike", sfz=VS + "Vibraphone - Soft Mallets", en="Vibraphone, soft mallets", zh="颤音琴（软槌）"),
    "vibraphone-hard": dict(fam="strike", sfz=VS + "Vibraphone - Hard Mallets", en="Vibraphone, hard mallets", zh="颤音琴（硬槌）"),
    "xylophone": dict(fam="strike", sfz=VS + "Xylophone - Medium Mallets", en="Xylophone, medium mallets", zh="木琴（中硬槌）", note=" Laid out at written pitch, as the library maps it (and as these instruments are written): it sounds an octave above the key."),
    "xylophone-soft": dict(fam="strike", sfz=VS + "Xylophone - Soft Mallets", en="Xylophone, soft mallets", zh="木琴（软槌）", note=" Laid out at written pitch, as the library maps it (and as these instruments are written): it sounds an octave above the key."),
    "xylophone-hard": dict(fam="strike", sfz=VS + "Xylophone - Hard Mallets", en="Xylophone, hard mallets", zh="木琴（硬槌）", note=" Laid out at written pitch, as the library maps it (and as these instruments are written): it sounds an octave above the key."),
    "marimba": dict(fam="strike", sfz=VS + "Marimba", en="Marimba", zh="马林巴"),
    "glockenspiel": dict(fam="strike", sfz=VS + "Glockenspiel", en="Glockenspiel", zh="钟琴", note=" Laid out at written pitch, as the library maps it (and as these instruments are written): it sounds an octave above the key."),
    "tubular-bells": dict(fam="strike", sfz=VS + "Tubular Bells 1", en="Tubular bells (set 1)", zh="管钟（一）", note=" The soft layer is the least close (6-17 dB per note against 3-7 dB for the loud one): the softly struck tubes hardly decay in the first two seconds and the extracted ones fall faster."),
    "tubular-bells-2": dict(fam="strike", sfz=VS + "Tubular Bells 2", en="Tubular bells (set 2)", zh="管钟（二）"),
    "tubular-bells-3": dict(fam="strike", sfz=VS + "Tubular Bells 3 - Legacy", en="Tubular bells (set 3, the library's legacy chimes)", zh="管钟（三）"),
    "tubular-glockenspiel": dict(fam="strike", sfz=VS + "Tubular Glockenspiel", en="Tubular glockenspiel (a small set of tuned tubes)", zh="管状钟琴", note=" Laid out at written pitch, as the library maps it (and as these instruments are written): it sounds an octave above the key."),
    "hand-chimes": dict(fam="strike", sfz=VS + "Hand Chimes", en="Hand chimes (tuned tubular hand bells)", zh="手钟（管式手铃）"),
    "timpani": dict(fam="strike", sfz="Membranophones/Struck Membranophones/Timpani 1 - Hit", en="Timpani (set 1), single hits", zh="定音鼓（一）"),
    "timpani-2": dict(fam="strike", sfz="Membranophones/Struck Membranophones/Timpani 2 - Scale", en="Timpani (set 2), single hits", zh="定音鼓（二）"),
    # 吹的：独奏（重叠的音连起来）；跳音 = 长音的音色 + 短音量出来的"一下"（base 是它的长音那一件，先做）
    "harmonica": dict(fam="blow", mode="held", sfz=[(FA + "Harmonica-Hohner-Special20-C - Soft", 0, 63), (FA + "Harmonica-Hohner-Special20-C - Normal", 64, 127)],
                      en="Diatonic harmonica in C (Hohner Special 20)", zh="十孔口琴（C 调，Hohner Special 20）",
                      layers_note="The library's Soft and Normal samples are two articulations; here they are the two velocity layers of one instrument (Soft below velocity 64, Normal above), each at the level the library plays it."),
    "harmonica-vib": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Special20-C - Vib", en="Diatonic harmonica in C (Hohner Special 20), with vibrato", zh="十孔口琴（C 调，带颤音）"),
    "harmonica-f": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Special20-F - Normal", en="Diatonic harmonica in F (Hohner Special 20)", zh="十孔口琴（F 调）"),
    "harmonica-f-vib": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Special20-F - Vib", en="Diatonic harmonica in F (Hohner Special 20), with vibrato", zh="十孔口琴（F 调，带颤音）"),
    "harmonica-f-handvib": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Special20-F - HandVib", en="Diatonic harmonica in F (Hohner Special 20), hand vibrato (the cupped hands opening and closing)", zh="十孔口琴（F 调，手颤音）"),
    "harmonica-f-staccato": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Special20-F - Normal", strokes=FA + "Harmonica-Hohner-Special20-F - Stac", base="harmonica-f",
                                 en="Diatonic harmonica in F (Hohner Special 20), staccato", zh="十孔口琴（F 调，断音）"),
    "chromatic-harmonica": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Super64 - Normal", en="Chromatic harmonica (Hohner Super 64)", zh="半音阶口琴（Hohner Super 64）"),
    "chromatic-harmonica-vib": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Super64 - Vib", en="Chromatic harmonica (Hohner Super 64), with vibrato", zh="半音阶口琴（带颤音）"),
    "ocarina": dict(fam="blow", mode="held", sfz=EB + "Ocarina, Typical - Sus", en="Ocarina", zh="陶笛"),
    "ocarina-vib": dict(fam="blow", mode="held", sfz=EB + "Ocarina, Typical - SusVib", en="Ocarina, with vibrato", zh="陶笛（带气颤）"),
    "ocarina-small": dict(fam="blow", mode="held", sfz=EB + "Ocarina, Small - Sustain", en="Small ocarina", zh="小陶笛"),
    "ocarina-small-staccato": dict(fam="blow", mode="held", sfz=EB + "Ocarina, Small - Sustain", strokes=EB + "Ocarina, Small - Staccato", base="ocarina-small", en="Small ocarina, staccato", zh="小陶笛（吐音）"),
    "saxello": dict(fam="blow", mode="held", sfz=RA + "Saxello - Non-Vibrato", en="Saxello (a curved soprano saxophone), no vibrato", zh="萨克塞洛（弯管高音萨克斯，不揉）"),
    "saxello-vib": dict(fam="blow", mode="held", sfz=RA + "Saxello - Vibrato", en="Saxello (a curved soprano saxophone), vibrato", zh="萨克塞洛（揉音）"),
    "saxello-staccato": dict(fam="blow", mode="held", sfz=RA + "Saxello - Non-Vibrato", strokes=RA + "Saxello - Staccato", base="saxello", en="Saxello, staccato", zh="萨克塞洛（吐音）"),
    "tenor-sax": dict(fam="blow", mode="held", sfz=RA + "Tenor Saxophone - Non-Vibrato", en="Tenor saxophone, no vibrato", zh="次中音萨克斯（不揉）"),
    "tenor-sax-vib": dict(fam="blow", mode="held", sfz=RA + "Tenor Saxophone - Vibrato", en="Tenor saxophone, vibrato", zh="次中音萨克斯（揉音）"),
    "tenor-sax-staccato": dict(fam="blow", mode="held", sfz=RA + "Tenor Saxophone - Non-Vibrato", strokes=RA + "Tenor Saxophone - Staccato", base="tenor-sax", en="Tenor saxophone, staccato", zh="次中音萨克斯（吐音）"),
    # 第三批：钢琴、FM 键盘、扬琴类（弓拉、拨的索尔特里琴）、摩擦的、跳音
    "grand-piano-kawai": dict(fam="strike", sfz=ZI + "Grand Piano, Kawai", en="Grand piano (Kawai)", zh="三角钢琴（河合）", note=" Release samples (the dampers falling) are not used; a released note dies in the SFZ's release time."),
    "grand-piano-kawai-legacy": dict(fam="strike", sfz=ZI + "Grand Piano, Kawai - Legacy", en="Grand piano (Kawai, the library's older recording)", zh="三角钢琴（河合，库里较早的一套录音）", note=" Release samples (the dampers falling) are not used; a released note dies in the SFZ's release time."),
    "grand-piano-steinway": dict(fam="strike", sfz=ZI + "Grand Piano, Steinway B", en="Grand piano (Steinway model B)", zh="三角钢琴（施坦威 B 型）", note=" Release samples (the dampers falling) are not used; a released note dies in the SFZ's release time."),
    "upright-piano-knight": dict(fam="strike", sfz=ZI + "Upright Piano, Knight", en="Upright piano (Knight)", zh="立式钢琴（Knight）", note=" Release samples and the pedal noises (regions on CC64) are not used; a released note dies in the SFZ's release time."),
    "upright-piano-yamaha": dict(fam="strike", sfz=ZI + "Upright Piano, Yamaha", en="Upright piano (Yamaha)", zh="立式钢琴（雅马哈）", note=" Sampled every minor third or so (13 pitches): the notes between are muser's, from their neighbours. Release samples are not used."),
    "tx81z-fm-piano": dict(fam="strike", sfz="Electrophones/TX81Z - FM Piano", en="Yamaha TX81Z FM synthesizer, FM Piano patch", zh="雅马哈 TX81Z FM 合成器（FM Piano 音色）", note=" The patch's strongest partial is half the key's frequency (its partials are 0.5, 1.5, 2.5 ... times it): it sounds an octave below the key, as the library maps it and as the synthesizer plays it."),
    "tx81z-piano": dict(fam="strike", sfz="Electrophones/TX81Z - Piano 1", en="Yamaha TX81Z FM synthesizer, Piano 1 patch", zh="雅马哈 TX81Z FM 合成器（Piano 1 音色）"),
    "tx81z-clavisynth": dict(fam="strike", sfz="Electrophones/TX81Z - Clavisynth", en="Yamaha TX81Z FM synthesizer, Clavisynth patch", zh="雅马哈 TX81Z FM 合成器（Clavisynth 音色）", note=" The patch has almost no fundamental (-40 dB) and its partials are even multiples (2, 4, 6 ... times the key's frequency): it sounds an octave above the key, as the library maps it and as the synthesizer plays it."),
    "harpsichord": dict(fam="pluck", sfz=ZI + "Harpsichord, Unk", opts=["--fixed-velocity"], en="Harpsichord (maker not given by the library)", zh="羽管键琴（库里没写产地）", note=" Release samples (the jacks falling back) are not used; the touch changes nothing (`--fixed-velocity`), as on the instrument."),
    "psaltery": dict(fam="pluck", sfz=ZI + "Psaltery, Bowed and Plucked - Pluck", en="Psaltery, plucked", zh="索尔特里琴（拨）"),
    "bowed-psaltery": dict(fam="bow", mode="held", sfz=ZI + "Psaltery, Bowed and Plucked - LongBow", opts=["--glide", "0.03"], en="Bowed psaltery, long bows", zh="弓拉索尔特里琴（长弓）"),
    "bowed-psaltery-spiccato": dict(fam="bow", mode="held", sfz=ZI + "Psaltery, Bowed and Plucked - LongBow", strokes=ZI + "Psaltery, Bowed and Plucked - Spiccato", base="bowed-psaltery", en="Bowed psaltery, spiccato", zh="弓拉索尔特里琴（跳弓）"),
    "bowed-vibraphone": dict(fam="bow", mode="held", sfz=VS + "Vibraphone - Bowed", opts=["--poly"], en="Vibraphone, bowed (a bass bow on the bars)", zh="颤音琴（弓拉）", note=" Six sampled pitches, A2 to E5 in the library's naming (the notes between are muser's)."),
    "wine-glasses": dict(fam="bow", mode="held", sfz="Idiophones/Friction Idiophones/Wine Glasses - Slow", opts=["--poly"], en="Wine glasses, rubbed (slow circles)", zh="摩擦酒杯（慢转）", note=" Four glasses: the notes between and around them are the nearest glass's, retuned. The release samples (the ring after the finger lifts) are not used."),
    "wine-glasses-fast": dict(fam="bow", mode="held", sfz="Idiophones/Friction Idiophones/Wine Glasses - Fast", opts=["--poly"], en="Wine glasses, rubbed (fast circles)", zh="摩擦酒杯（快转）", note=" Four glasses: the notes between and around them are the nearest glass's, retuned. The release samples (the ring after the finger lifts) are not used."),
    "renaissance-organ-4-8": dict(fam="blow", mode="held", sfz=EB + "Renaissance Organ - 4'+8'", opts=["--poly"], en="Renaissance organ, 8' and 4' stops", zh="文艺复兴管风琴（8 尺加 4 尺）"),
    "harmonica-f-accented": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Special20-F - Normal", strokes=FA + "Harmonica-Hohner-Special20-F - Accented", base="harmonica-f", en="Diatonic harmonica in F (Hohner Special 20), accented", zh="十孔口琴（F 调，重音）"),
    "chromatic-harmonica-accented": dict(fam="blow", mode="held", sfz=FA + "Harmonica-Hohner-Super64 - Normal", strokes=FA + "Harmonica-Hohner-Super64 - Accented", base="chromatic-harmonica", en="Chromatic harmonica (Hohner Super 64), accented", zh="半音阶口琴（重音）"),
    "soprano-recorder-staccato": dict(fam="blow", mode="held", sfz=REC + "Baroque Soprano Recorder - Sustain", strokes=REC + "Baroque Soprano Recorder - Staccato", base="soprano-recorder", opts=["--glide", "0.005"], en="Soprano recorder (baroque), staccato", zh="高音竖笛（巴洛克，吐音）"),
    "alto-recorder-staccato": dict(fam="blow", mode="held", sfz=REC + "Baroque Alto Recorder - Sustain", strokes=REC + "Baroque Alto Recorder - Staccato", base="alto-recorder", opts=["--glide", "0.005"], en="Alto recorder (baroque), staccato", zh="中音竖笛（巴洛克，吐音）"),
    "tenor-recorder-staccato": dict(fam="blow", mode="held", sfz=REC + "Baroque Tenor Recorder - Sustain", strokes=REC + "Baroque Tenor Recorder - Staccato", base="tenor-recorder", opts=["--glide", "0.005"], en="Tenor recorder (baroque), staccato", zh="次中音竖笛（巴洛克，吐音）"),
    "bass-recorder-staccato": dict(fam="blow", mode="held", sfz=REC + "Baroque Bass Recorder - Sustain", strokes=REC + "Baroque Bass Recorder - Staccato", base="bass-recorder", opts=["--glide", "0.005"], en="Bass recorder (baroque), staccato", zh="低音竖笛（巴洛克，吐音）"),
}

def parse(path):
    """一个 SFZ → region 列表（继承 control / global / group 的 opcode），`_path` 是采样文件。"""
    text = re.sub(r"//[^\n]*", "", open(path, errors="ignore").read()); ctx, out, cur = {"control": {}, "global": {}, "group": {}}, [], None
    for t in re.split(r"(<\w+>)", text):
        m = re.fullmatch(r"<(\w+)>", t)
        if m:
            cur = m[1]; ctx["group"] = {} if cur == "group" else ctx["group"]; continue
        if cur is None: continue
        ops = dict((k, v.strip()) for k, v in re.findall(r"(\w+)=((?:(?!\s+\w+=).)*)", t.replace("\n", " ").replace("\r", " ")))
        if cur == "region":
            r = {**ctx["global"], **ctx["group"], **ops}; r["_path"] = os.path.normpath(os.path.join(os.path.dirname(path), (ctx["control"].get("default_path", "") + r["sample"]).replace("\\", "/"))); out.append(r)
        elif cur in ctx: ctx[cur].update(ops)
    return out

def layered(vcsl, sfzdir, sfz, edges, vel=None):
    """[(键, 力度 0…1, 增益 dB, region)]。`vel`=(lovel, hivel)：把这个 SFZ 整个当作那一层（两个 SFZ 是同一件乐器的轻、响两种吹法时）。"""
    by = {}
    for r in parse(os.path.join(sfzdir, sfz + ".sfz")):
        if r.get("trigger") == "release" or int(r.get("seq_position", 1)) != 1 or "on_locc64" in r or "on_hicc64" in r: continue   # 松键的、踏板声的不用
        if vel: r["lovel"], r["hivel"] = str(vel[0]), str(vel[1])
        elif "xfout_lovel" in r: r["lovel"], r["hivel"] = r.get("lovel", "0"), str((int(r["xfout_lovel"]) + int(r["xfout_hivel"])) // 2)       # 力度交叉渐变的两层（竖琴、马林巴…）：
        elif "xfin_lovel" in r: r["lovel"], r["hivel"] = str((int(r["xfin_lovel"]) + int(r["xfin_hivel"])) // 2 + 1), r.get("hivel", "127")  # 以渐变的正中间为界
        r["_path"] = os.path.join(vcsl, os.path.relpath(r["_path"], sfzdir))
        if not os.path.exists(r["_path"]):                                   # SFZ 和文件名大小写不一致的（Dan Tranh 的 b2_mf_1.wav）
            d, f = os.path.split(r["_path"]); r["_path"] = os.path.join(d, next(x for x in os.listdir(d) if x.lower() == f.lower()))
        by.setdefault(int(r.get("pitch_keycenter", r.get("lokey", 60))), {}).setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    out = []
    for k, ls in sorted(by.items()):
        split = {v: r for v, r in ls.items() if v != (0, 127)} or ls; seen = {}
        for (lo, hi), r in sorted(split.items(), key=lambda x: (x[0][1], x[0][0])): seen.setdefault(hi, (lo, hi, r))
        for lo, hi, r in seen.values():
            for at in ((max(lo, 13) / 127, hi / 127) if edges else ((lo + hi) / 2 / 127,)):
                at = round(at, 2); vt = float(r.get("amp_veltrack", 100)) / 100
                out.append((k, at, float(r.get("volume", 0)) + 20 * np.log10(1 - vt + vt * at * at), r))
    return out

def cents_off(y, sr, key):
    """采样的基音比键的音高高多少音分：起音后 1 秒的频谱里、键的音高 ±150 音分内最高的峰。找不到返回 None。"""
    m = y.mean(axis=1) if y.ndim > 1 else y; a = int(np.argmax(np.abs(m))) + int(0.05 * sr); x = m[a:a + sr]
    if len(x) < sr // 4: return None
    n = 1 << 18; mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)); hz = 440 * 2 ** ((key - 69) / 12)
    lo, hi = int(hz * 2 ** (-1.5 / 12) * n / sr), int(hz * 2 ** (1.5 / 12) * n / sr) + 1
    if hi >= len(mag) - 1 or mag[lo:hi].max() < 1e-3 * mag.max(): return None
    i = lo + int(np.argmax(mag[lo:hi])); a_, b_, c_ = np.log(mag[i - 1:i + 2] + 1e-20); p = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_)
    return 1200 * np.log2((i + p) * sr / n / hz)

def sources(spec):
    """spec["sfz"]：一个 SFZ，或 [(SFZ, lovel, hivel), …]。"""
    return [(spec["sfz"],)] if isinstance(spec["sfz"], str) else [tuple(x) for x in spec["sfz"]]

def write_notes(vcsl, sfzdir, spec, work, edges):
    """采样写成 `<键>_v<力度>[_动作].wav`（立体声，带上库的音量、tune、offset），整件一起缩到不削波。返回 (个数, 音量范围, 有 tune 的个数, ampeg_release 列表)。"""
    items = [(k, at, g, r, "") for s, *vel in sources(spec) for k, at, g, r in layered(vcsl, sfzdir, s, edges, vel or None)]
    for s, gesture in spec.get("gestures", {}).items(): items += [(k, at, g, r, "_" + gesture) for k, at, g, r in layered(vcsl, sfzdir, s, edges)]
    loaded = []; skipped = []; short_ones = []
    import warnings
    for k, at, g, r, suf in items:
        if r["_path"].lower().endswith(".wav"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore"); sr, y = wavfile.read(r["_path"])
            y = (y.astype(np.float64) / float(2 ** (8 * y.dtype.itemsize - 1)) if y.dtype.kind == "i" else y.astype(np.float64))[int(r.get("offset", 0)):] * 10 ** (g / 20)
        else: sr, y = 48000, load_any(r["_path"], int(r.get("offset", 0))) * 10 ** (g / 20)   # ogg / mp3（Tubular Bells 3 - Legacy）
        if len(y) < 0.35 * sr and len(items) > 1 and not spec.get("_strokes"):                             # 库里录得太短的（TX81Z Clavisynth 的 C6 轻音 0.29 s，还没衰减完）：提取器要起音后 0.3 s 以上，不用
            short_ones.append("%s%d at velocity %.2f (%.2f s)" % (NAMES[k % 12], k // 12 - 1, at, len(y) / sr)); continue
        tune = float(r.get("tune", 0))
        if tune and not spec.get("unpitched"):
            raw = cents_off(y, sr, k)                                         # 库的 tune 偶尔是错的（把音推得更远）：那样的不照它
            if raw is not None and abs(raw + tune) > abs(raw) + 15: skipped.append("%s%d (%+.0f, the sample is %+.0f)" % (NAMES[k % 12], k // 12 - 1, tune, raw)); r = {**r, "tune": "0"}; tune = 0
        loaded.append((k, at, suf, int(round(sr * 2 ** (tune / 1200))), y))
    spec["_skipped_tune"] = sorted(set(skipped))
    spec["_too_short"] = short_ones
    top = max(np.abs(y).max() for *_, y in loaded); scale = 0.9 / top
    for k, at, suf, sr, y in loaded: wavfile.write(os.path.join(work, "%d_v%.2f%s.wav" % (k, at, suf)), sr, (y * scale).astype(np.float32))
    regs = [r for *_, r, _ in items]
    return (len(loaded), (min(float(r.get("volume", 0)) for r in regs), max(float(r.get("volume", 0)) for r in regs)),
            sum(1 for r in regs if float(r.get("tune", 0))), [float(r["ampeg_release"]) for r in regs if "ampeg_release" in r])

def build_more(vcsl, sfzdir, name):
    spec = MORE[name]; fam = spec["fam"]; held = spec.get("mode") == "held"; opts = (["--held"] if held else []) + list(spec.get("opts", []))
    work = tempfile.mkdtemp(); n, (vlo, vhi), tuned, rels = write_notes(vcsl, sfzdir, spec, work, edges=held)
    if spec.get("strokes"):                                                   # 跳音：音色还是长音的，起音、一下多长、怎么衰减从短音量
        short = tempfile.mkdtemp(); m, *_ = write_notes(vcsl, sfzdir, {"sfz": spec["strokes"], "_strokes": True}, short, edges=False); opts += ["--strokes", short]; n += m
    rnote = ""
    if not held:
        rel = min(rels) if rels else None
        if rel is not None and rel <= 2: opts += ["--release", "%g" % rel]; rnote = " Notes stop when they end: the library's SFZ releases them in %g s." % rel
        else: rnote = " Notes ring on after they end, as in the library's SFZ (release %g s)." % (rel or 0)
    out_dir = os.path.join(os.environ.get("VCSL_OUT", os.path.join(ROOT, "instruments")), fam, "vcsl", name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("extract", work, "-o", out, "--name", "VCSL " + spec["en"], *opts)
    if os.environ.get("KEEP"): print("  recordings kept in", work)
    if spec.get("strokes"):                                                   # 一下跳音没法和长音比：用长音那一件的数字（先做它）
        db = json.load(open(os.path.join(os.path.dirname(out_dir), spec["base"], "meta.json")))["extracted"]["compare_db"]
    else: db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("compare", out, work)).group(1))
    t = json.load(open(out)); ps = sorted({round(x["pitch"]) for x in t["notes"]}); rng = "%s%d-%s%d" % (NAMES[ps[0] % 12], ps[0] // 12 - 1, NAMES[ps[-1] % 12], ps[-1] // 12 - 1)
    vels = sorted({round(x.get("velocity", 0), 2) for x in t["notes"]}) if not held else []
    lnote = ""
    if held and fam == "blow":                                                # 和 build() 一样：让音域中间那个音在参考响度上（高音响得多的乐器不至于常用音区太轻）
        lv = note_levels("yinse:" + out, ps); up = float(np.clip(10 * np.log10(np.mean(10 ** (lv / 10))) - np.median(lv), 0, 12))
        if up >= 1.0:
            t["level_db"] = round(t["level_db"] + up, 1); json.dump(t, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
            lnote = " Level: raised by %.1f dB above muser's usual calibration, so that the middle of the range (the median sampled note), not the loud top, is at the reference level; the notes keep their relative levels (the lowest is %.0f dB below the highest, as the library plays them)." % (up, lv.max() - lv.min())
    if held:
        how = "every note is one short stroke (%.0f ms, then it dies away) whatever its written length" % (t["stroke_s"] * 1000) if t.get("stroke_s") else "plays several notes at once" if "--poly" in opts else "a solo instrument: overlapping notes are slurred (`\"solo\": 0` in instrument_params for chords)"
        vib = "" if t.get("stroke_s") else (" Vibrato as measured in the samples by default (%g cents, %g Hz): change it with `vibrato_depth`." % (t["vibrato_cents"], t["vibrato_hz"])) if t.get("vibrato_cents") else " Plays straight by default (`vibrato_depth` adds vibrato)."
        desc = "%s: %s, %d sampled pitches (%s); %s.%s" % (spec["en"], "staccato" if t.get("stroke_s") else "sustained notes", len(ps), rng, how, vib)
    else: desc = "%s: %d recordings, %d pitches (%s), %s.%s" % (spec["en"], n, len(ps), rng, "%d velocity layers" % len(vels) if len(vels) > 1 else "one velocity layer", rnote)
    if spec.get("gestures"): desc += " %s are measured from the library's %s samples (on the notes: %s)." % (" and ".join(sorted(set(spec["gestures"].values()))).capitalize(), " and ".join(os.path.basename(s).split(" - ")[-1] for s in spec["gestures"]), ", ".join({"tremolo": '`"tremolo": true`', "vibrato": '`"articulation": "vibrato"`', "damp": '`"damp": true`'}[g] for g in sorted(set(spec["gestures"].values()))))
    srcs = [x[0] for x in sources(spec)] + list(spec.get("gestures", {})) + ([spec["strokes"]] if spec.get("strokes") else [])
    notes = ("Keys and levels follow the library's own SFZ (%s, tag v1.2.2-RC): the first round robin of every key and velocity layer; its `volume` (%.1f to %.1f dB here) and velocity squared "
             "(the sampler's default response) applied, each sample entered %s." % (", ".join(os.path.basename(s) + ".sfz" for s in srcs), vlo, vhi, "at the bottom and the top of its velocity layer" if held else "at the middle of its velocity layer"))
    if spec.get("layers_note"): notes += " " + spec["layers_note"]
    if spec.get("strokes"): notes += " The timbre is the sustained samples' (the strokes are too short to measure harmonics from); the attack, the length of a stroke and its decay are measured from the staccato samples. The comparison figure is the sustained instrument's (%s): a stroke cannot be compared with a long note." % spec["base"]
    sk = spec.get("_skipped_tune", [])
    if spec.get("_too_short"): notes += " Not used, too short to measure (the library's recording stops while the note still sounds): %s." % ", ".join(spec["_too_short"])
    if tuned: notes += " %d samples carry a `tune` correction in the SFZ; it is applied, so the instrument plays at the pitch the library does" % tuned + (
        "; except where it moves the note further from its key, which is left as recorded: %s." % ", ".join(sk) if sk else ".")
    if not held:
        cents = [1200 * np.log2(max(x["partials"], key=lambda p: p["amp"])["ratio"]) for x in t["notes"] if x.get("partials")]
        off = [c for c in cents if abs(c) < 100]
        if off and max(abs(c) for c in off) >= 10: notes += " Tuning as the library plays it, not equal temperament: the strongest partial is %+.0f to %+.0f cents from the key's pitch." % (min(off), max(off))
    meta = dict(name=name, owner="vcsl", zh=spec["zh"], family=fam, description=desc,
                source=dict(title="Versilian Community Sample Library: " + ", ".join(os.path.basename(s) + ".sfz" for s in srcs), url="https://github.com/sgossner/VCSL", author="Versilian Studios (Sam Gossner and contributors)", license="CC0-1.0"),
                extracted=dict(muser=subprocess.run(["muser", "--version"], capture_output=True, text=True).stdout.split()[-1], date=str(datetime.date.today()), recordings=n, compare_db=db,
                               table_version=t.get("version", 1), command="python3 scripts/vcsl.py <VCSL> <SFZ> %s  # muser yinse extract %s" % (name, " ".join("<staccato samples>" if o.startswith("/tmp") else o for o in opts)), notes=notes + lnote + spec.get("note", "")))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if not os.environ.get("KEEP"): shutil.rmtree(work); shutil.rmtree(short) if spec.get("strokes") else None
    print("%-26s %s  %d 个录音  %.2f dB  %s" % (name, rng, n, db, " ".join(opts)), flush=True)

# ---------------------------------------------------------------------------
# 打击乐：两套鼓组（`--kit`），一个键一种打法。同一种打法的轻重是这个键上的力度层（SFZ 里本来就是同一个键上的 lovel/hivel）；
# 只有打法不同（鼓心、鼓边、边击、闷音）或者是另一面鼓才分键。键位能照 General MIDI 的照 GM，GM 里没有的放在 82 号以上空着的键。
# 一件 = (键, 名字, 中文, [(SFZ, SFZ 里的键)] 或 [(SFZ, SFZ 里的键, 力度)]——后一种是库里把轻重分成了几个键的，在这里合成一个键的几层)。
# 只做"一下"：滚奏、摇、刮、弓拉、渐强、成串的（风铃、棘轮）做不了，写在 KIT_SKIPPED 里，进 meta.json。
SI = "Idiophones/Struck Idiophones/"; SM = "Membranophones/Struck Membranophones/"
KITS = {
    "orchestral-percussion": dict(en="Orchestral and drum-kit percussion", zh="管弦打击乐与套鼓", pieces=[
        (35, "bass_drum_2", "大鼓（二）", [(SM + "Bass Drum 2", 62)]), (36, "bass_drum", "大鼓", [(SM + "Bass Drum 1", 60)]),
        (37, "side_stick", "军鼓边击（绳绷军鼓）", [(SM + "Snare Drum, Rope Tension", 60)]), (38, "snare", "军鼓", [(SM + "Snare Drum, Modern 1", 61)]),
        (40, "snare_2", "军鼓（二）", [(SM + "Snare Drum, Modern 2", 61)]), (41, "tom_low_mallet", "低音通鼓（槌）", [(SM + "Tom 2", 62)]),
        (42, "closed_hat", "踩镲（闭）", [(SI + "Hi-Hat Cymbal", 42)]), (43, "tom_high_mallet", "高音通鼓（槌）", [(SM + "Tom 1", 62)]),
        (44, "pedal_hat", "踩镲（踩）", [(SI + "Hi-Hat Cymbal", 44)]), (45, "tom_low", "低音通鼓", [(SM + "Tom 2", 64)]),
        (46, "open_hat", "踩镲（开）", [(SI + "Hi-Hat Cymbal", 46)]), (47, "tenor_drum_low", "次中音鼓（低）", [(SM + "Legacy Toms", 60)]),
        (48, "tom_high", "高音通鼓", [(SM + "Tom 1", 64)]), (49, "crash", "对镲", [(SI + "Clash Cymbals 1", 60)]),
        (50, "tenor_drum_high", "次中音鼓（高）", [(SM + "Legacy Toms", 61)]), (51, "ride", "吊镲（鼓棒）", [(SI + "Suspended Cymbal 1", 70)]),
        (52, "crash_short", "对镲（短）", [(SI + "Clash Cymbals 1", 61)]), (53, "ride_bell", "吊镲镲帽", [(SI + "Suspended Cymbal 1", 69)]),
        (54, "tambourine", "铃鼓", [(SI + "Tambourine 1", 60)]), (55, "sus_cymbal_mallet", "吊镲（槌）", [(SI + "Suspended Cymbal 1", 68)]),
        (56, "cowbell", "牛铃", [(SI + "Cowbells", 60)]), (57, "crash_2", "对镲（二）", [(SI + "Clash Cymbals 2", 60)]),
        (58, "vibraslap", "颤击器", [(SI + "Vibraslap", 60)]), (59, "ride_2", "吊镲二（鼓棒）", [(SI + "Suspended Cymbal 2", 68)]),
        (67, "agogo_high", "阿哥哥铃（高）", [(SI + "Agogo Bells", 60)]), (68, "agogo_low", "阿哥哥铃（低）", [(SI + "Agogo Bells", 61)]),
        (73, "guiro_short", "刮瓜（短刮）", [(SI + "Guiro", 61)]), (75, "claves", "响棒", [(SI + "Claves", 60)]),
        (76, "woodblock_high", "木鱼（高）", [(SI + "Woodblock", 60)]), (77, "woodblock_low", "木鱼（低）", [(SI + "Woodblock", 62)]),
        (80, "triangle_muted", "三角铁（捂住）", [(SI + "Triangles", 62)]), (81, "triangle", "三角铁", [(SI + "Triangles", 60)]),
        # GM 里没有的
        (82, "snare_off", "军鼓（松开响弦）", [(SM + "Snare Drum, Modern 1", 60)]), (83, "snare_stick", "军鼓（敲鼓棒）", [(SM + "Snare Drum, Modern 1", 64)]),
        (84, "snare_taps", "军鼓（轻点）", [(SM + "Snare Drum, Modern 1", 65)]), (85, "snare_2_off", "军鼓二（松开响弦）", [(SM + "Snare Drum, Modern 2", 60)]),
        (86, "snare_2_cross_stick", "军鼓二（横棒边击）", [(SM + "Snare Drum, Modern 2", 62)]), (87, "snare_2_stick", "军鼓二（敲鼓棒）", [(SM + "Snare Drum, Modern 2", 65)]),
        (88, "snare_2_taps", "军鼓二（轻点）", [(SM + "Snare Drum, Modern 2", 66)]), (89, "snare_3", "军鼓三", [(SM + "Snare Drum, Modern 3", 60)]),
        (90, "snare_3_cross_stick", "军鼓三（横棒边击）", [(SM + "Snare Drum, Modern 3", 61)]), (91, "snare_3_rimshot", "军鼓三（鼓边重击）", [(SM + "Snare Drum, Modern 3", 62)]),
        (92, "snare_3_stick", "军鼓三（敲鼓棒）", [(SM + "Snare Drum, Modern 3", 64)]), (93, "snare_3_taps", "军鼓三（轻点）", [(SM + "Snare Drum, Modern 3", 65)]),
        (94, "rope_snare_stick", "绳绷军鼓（敲鼓棒）", [(SM + "Snare Drum, Rope Tension", 61)]), (95, "rope_snare_high", "绳绷军鼓（高）", [(SM + "Snare Drum, Rope Tension", 62)]),
        (96, "rope_snare_low", "绳绷军鼓（低）", [(SM + "Snare Drum, Rope Tension", 64)]), (97, "rope_snare_low_off", "绳绷军鼓（低，松开响弦）", [(SM + "Snare Drum, Rope Tension", 63)]),
        (98, "rope_snare_low_tight", "绳绷军鼓（低，响弦绷紧）", [(SM + "Snare Drum, Rope Tension", 65)]),
        (99, "old_snare", "老军鼓", [(SM + "Legacy Snares - OldSnare", 60)]), (100, "old_snare_rim", "老军鼓（鼓边）", [(SM + "Legacy Snares - OldSnare", 61)]),
        (101, "snare_4", "军鼓四", [(SM + "Legacy Snares - drum1", 60)]), (102, "snare_4_off", "军鼓四（松开响弦）", [(SM + "Legacy Snares - drum1", 65)]),
        (103, "snare_4_click", "军鼓四（鼓棒相击）", [(SM + "Legacy Snares - drum1", 61)]), (104, "snare_4_rim", "军鼓四（鼓边）", [(SM + "Legacy Snares - drum1", 66)]),
        (105, "snare_4_rimshot", "军鼓四（鼓边重击）", [(SM + "Legacy Snares - drum1", 67)]), (106, "snare_5", "军鼓五", [(SM + "Legacy Snares - drum2", 61)]),
        (107, "snare_5_off", "军鼓五（松开响弦）", [(SM + "Legacy Snares - drum2", 63)]), (108, "snare_5_click", "军鼓五（鼓棒相击）", [(SM + "Legacy Snares - drum2", 62)]),
        (109, "snare_5_rimshot", "军鼓五（鼓边重击）", [(SM + "Legacy Snares - drum2", 65)]), (110, "marching_snare", "行进军鼓", [(SM + "Legacy Snares - drum3_marching", 60)]),
        (111, "marching_snare_click", "行进军鼓（鼓棒相击）", [(SM + "Legacy Snares - drum3_marching", 61)]), (112, "marching_snare_rimshot", "行进军鼓（鼓边重击）", [(SM + "Legacy Snares - drum3_marching", 62)]),
        (113, "bass_drum_3", "大鼓（三）", [(SM + "Bass Drum 3 - Legacy", 60)]), (114, "bass_drum_3_muted", "大鼓（三，闷音）", [(SM + "Bass Drum 3 - Legacy", 61)]),
        (115, "bass_drum_3_side", "大鼓（三，侧击）", [(SM + "Bass Drum 3 - Legacy", 67)]), (116, "bass_drum_4", "大鼓（四）", [(SM + "Bass Drum 3 - Legacy", 68)]),
        (117, "bass_drum_5", "大鼓（五）", [(SM + "Bass Drum 3 - Legacy", 69)]), (118, "tom_high_rim", "高音通鼓（鼓边）", [(SM + "Tom 1", 61)]),
        (119, "tom_low_rim", "低音通鼓（鼓边）", [(SM + "Tom 2", 61)]), (120, "sus_cymbal_2_mallet", "吊镲二（槌）", [(SI + "Suspended Cymbal 2", 66)]),
        (121, "ride_2_bell", "吊镲二镲帽", [(SI + "Suspended Cymbal 2", 67)]), (122, "hat_loose", "踩镲（半开）", [(SI + "Hi-Hat Cymbal", 43)]),
        (123, "gong", "大锣", [(SI + "Gong 1", 60)]), (124, "gong_2", "大锣（二）", [(SI + "Gong 1", 61)]),
        (125, "gong_3", "大锣（三）", [(SI + "Gong 2", 62, 0.25), (SI + "Gong 2", 60, 0.65), (SI + "Gong 2", 61, 1.0)]),
        (126, "tambourine_2", "铃鼓（二）", [(SI + "Tambourine 2", 60)]), (127, "anvil", "铁砧", [(SI + "Anvil", 60)]),
        (34, "brake_drum", "刹车鼓（锤）", [(SI + "Brake Drum", 61)]), (33, "brake_drum_yarn", "刹车鼓（毛线槌）", [(SI + "Brake Drum", 63)]),
        (32, "brake_drum_2", "刹车鼓（二）", [(SI + "Brake Drum", 66)]), (31, "slapstick", "拍板", [(SI + "Slapstick", 61, 0.4), (SI + "Slapstick", 60, 0.9)]),
        (30, "log_drum_high", "木鼓（高）", [(SI + "Slit Drum", 60)]), (29, "log_drum_low", "木鼓（低）", [(SI + "Slit Drum", 61)]),
        (28, "finger_cymbals", "指钹", [(SI + "Finger Cymbals", 60)]), (27, "sleigh_bells", "雪橇铃", [(SI + "Sleigh Bells", 60)]),
        (26, "sleigh_bells_2", "雪橇铃（二）", [(SI + "Sleigh Bells", 62)]), (25, "hand_bell_1", "尼泊尔手铃 1", [(SI + "Hand Bells, Nepalese", 60)]),
        (24, "hand_bell_2", "尼泊尔手铃 2", [(SI + "Hand Bells, Nepalese", 61)]), (23, "hand_bell_3", "尼泊尔手铃 3", [(SI + "Hand Bells, Nepalese", 62)]),
        (22, "triangle_2", "三角铁（二）", [(SI + "Triangles", 65)]), (21, "triangle_2_muted", "三角铁（二，捂住）", [(SI + "Triangles", 67)]),
        (20, "triangle_3", "三角铁（三）", [(SI + "Triangles", 69)]), (19, "triangle_3_muted", "三角铁（三，捂住）", [(SI + "Triangles", 71)]),
        (18, "cowbell_muted", "牛铃（闷）", [(SI + "Cowbells", 61)]), (17, "cowbell_2", "牛铃（二）", [(SI + "Cowbells", 65)]),
        (16, "cowbell_2_muted", "牛铃（二，闷）", [(SI + "Cowbells", 64)]), (15, "claves_2", "响棒（二）", [(SI + "Claves", 61)]),
        (14, "tambourine_3", "铃鼓（三）", [(SI + "Tambourine 4 - Legacy", 60)]), (13, "tambourine_4", "铃鼓（四）", [(SI + "Tambourine 5 - Legacy", 60)]),
    ], chokes={46: [42, 44], 122: [42, 44]}),
    "hand-drums": dict(en="Hand drums and shakers", zh="手鼓与沙锤", pieces=[
        (39, "hand_clap", "拍手", [(SI + "Claps", 61)]), (60, "bongo_high", "邦戈鼓（高）", [(SM + "Bongos", 60)]), (61, "bongo_low", "邦戈鼓（低）", [(SM + "Bongos", 63)]),
        (62, "conga_high_muted", "康加鼓（高，闷）", [(SM + "Conga", 62)]), (63, "conga_high", "康加鼓（高）", [(SM + "Conga", 63)]), (64, "conga_low", "康加鼓（低）", [(SM + "Conga", 61)]),
        (69, "cabasa", "卡巴萨", [(SI + "Cabasa", 60)]), (70, "maracas", "沙锤", [(SI + "Shaker, Large", 60)]),
        # GM 里没有的
        (82, "bongo_high_muted", "邦戈鼓（高，闷）", [(SM + "Bongos", 61)]), (83, "bongo_low_muted", "邦戈鼓（低，闷）", [(SM + "Bongos", 64)]),
        (84, "conga_low_muted", "康加鼓（低，闷）", [(SM + "Conga", 60)]), (85, "tumba", "通巴鼓", [(SM + "Conga", 65)]), (86, "tumba_muted", "通巴鼓（闷）", [(SM + "Conga", 64)]),
        (87, "darbuka_1", "达布卡 1", [(SM + "Darbuka", 60)]), (88, "darbuka_2", "达布卡 2", [(SM + "Darbuka", 61)]), (89, "darbuka_3", "达布卡 3", [(SM + "Darbuka", 62)]),
        (90, "darbuka_4", "达布卡 4", [(SM + "Darbuka", 63)]), (91, "darbuka_5", "达布卡 5", [(SM + "Darbuka", 64)]),
        (92, "frame_drum_large_hand", "框鼓（大，手）", [(SM + "Frame Drum", 60)]), (93, "frame_drum_large", "框鼓（大）", [(SM + "Frame Drum", 61)]),
        (94, "frame_drum_large_muted", "框鼓（大，闷）", [(SM + "Frame Drum", 62)]), (95, "frame_drum_small_hand", "框鼓（小，手）", [(SM + "Frame Drum", 63)]),
        (96, "frame_drum_small", "框鼓（小）", [(SM + "Frame Drum", 64)]), (97, "frame_drum_small_muted", "框鼓（小，闷）", [(SM + "Frame Drum", 65)]),
        (98, "cajon_1", "卡洪鼓 1", [(SI + "Cajon", 60)]), (99, "cajon_2", "卡洪鼓 2", [(SI + "Cajon", 61)]), (100, "cajon_3", "卡洪鼓 3", [(SI + "Cajon", 62)]),
        (101, "clap", "拍手（另一种）", [(SI + "Claps", 60)]), (102, "shaker_slap", "沙筒（拍）", [(SI + "Shaker, Small", 61)]),
        (103, "shaker_large_down", "大沙筒（下摇一下）", [(SI + "Shaker, Large", 61)]), (104, "shaker_large_up", "大沙筒（上摇一下）", [(SI + "Shaker, Large", 62)]),
    ], chokes={}),
}
KIT_SKIPPED = {
    "orchestral-percussion": "Not done, because they are not single hits (the extractor makes one hit per key: resonances and band noise that decay): rolls (snare, bass drum, toms, timpani, suspended cymbals, tambourines, triangles), "
        "bass-drum rubs and crescendos, bowed and crescendo suspended cymbals, cymbal and gong scrapes, tambourine and sleigh-bell shakes, the long guiro scrapes (Guiro Slow/Med/Fast and the legacy scrapes), "
        "the half-open hi-hat 'HitOC' (open then closed), bowed and suspended brake drum, bell tree strokes and the legacy bell-tree scrapes, mark trees, ratchets, flexatone, cowbell 'Double'. "
        "Also left out, as repeats of a stroke already here: Anvil Hit2 and Hit3, the snare 'click' variants 2 to 4 and the single mp hits of the legacy drum1, the 'sfx click' of drum2, Triangle 'HitFM'. "
        "Tambourine 3 (down/up strokes) is not used. The legacy Toms, Bass Drum 3, Snares, Claves, Guiro, Woodblock, Slapstick, Vibraslap, Finger Cymbals, Mark Trees and Tambourines 3-5 are the VSCO 1 percussion samples (not used elsewhere in this library).",
    "hand-drums": "Not done, because they are not single hits: bongo rolls, small-shaker rolls and back-and-forth shakes, the legacy shaker, cabasa rub. The frame-drum hand strokes (keys 92 and 95) are as quiet as the library plays them, some 25-30 dB below the stick hits: the raw samples are very soft and the library's `volume` for them is at its maximum (+30 dB).",
}
KIT_THIN = " Cymbals, gongs and bells are the least close: the extractor keeps at most 64 resonances per piece plus band noise, so their long, dense ring comes out thinner than recorded (a known limit of the extractor, left as it is)."
KIT_NOTE = (" Up to three velocity layers per piece (the softest, a middle and the loudest of what the library has); their levels are what the library plays (its `volume` and velocity squared).")


def load_any(path, offset=0):
    """wav / mp3 / ogg → 48 kHz 立体声 float（ffmpeg）；`offset`：按原文件的采样点数先截掉开头。"""
    af = ["-af", "atrim=start_sample=%d,asetpts=PTS-STARTPTS" % offset] if offset else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *af, "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def kit_layers(vcsl, sfzdir, src):
    """一件的各层：[(力度, 增益 dB, 采样路径, offset)]。"""
    if len(src[0]) == 3:                                                      # 几个键合成一件的几层
        out = []
        for sfz, k, at in src:
            r = next(r for r in parse(os.path.join(sfzdir, sfz + ".sfz")) if r.get("trigger") != "release" and int(r.get("seq_position", 1)) == 1 and int(r.get("pitch_keycenter", r.get("lokey", -1))) == k)
            out.append((at, float(r.get("volume", 0)) + 40 * np.log10(at), r, sfz))
        return out
    (sfz, k), = src; ls = {}
    for r in parse(os.path.join(sfzdir, sfz + ".sfz")):
        if r.get("trigger") == "release" or int(r.get("seq_position", 1)) != 1 or int(r.get("pitch_keycenter", r.get("lokey", -1))) != k: continue
        ls.setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    out = []
    for (lo, hi), r in sorted(ls.items()):
        at = 0.8 if (lo, hi) == (0, 127) else round((lo + hi) / 2 / 127, 2); vt = float(r.get("amp_veltrack", 100)) / 100
        out.append((at, float(r.get("volume", 0)) + 20 * np.log10(1 - vt + vt * at * at), r, sfz))
    return out


def build_kit(vcsl, sfzdir, name):
    spec = KITS[name]; work = tempfile.mkdtemp(); items = []; pieces = {}
    for key, piece, zh, src in spec["pieces"]:
        ls = kit_layers(vcsl, sfzdir, src)
        if not ls: raise SystemExit("%s: no samples for %s (%s)" % (name, piece, src))
        for at, g, r, sfz in ls:
            p = os.path.join(vcsl, os.path.relpath(r["_path"], sfzdir))
            if not os.path.exists(p):
                d, f = os.path.split(p); p = os.path.join(d, next(x for x in os.listdir(d) if x.lower() == f.lower()))
            x = load_any(p, int(r.get("offset", 0)))[: 10 * 48000] * 10 ** (g / 20)   # 最多留十秒
            items.append((key, piece, at, x))
        pieces[piece] = dict(key=key, zh=zh, **({"chokes": spec["chokes"][key]} if key in spec["chokes"] else {}))
    top = max(np.abs(x).max() for *_, x in items)
    for key, piece, at, x in items:
        f = os.path.join(work, "%d_%s_v%.2f.wav" % (key, piece, at)); i = 1
        while os.path.exists(f): f = os.path.join(work, "%d_%s_v%.2f_%d.wav" % (key, piece, at, i)); i += 1
        wavfile.write(f, 48000, (x / top * 0.9).astype(np.float32))
    json.dump({"name": "VCSL " + spec["en"].lower(), "pieces": pieces}, open(os.path.join(work, "kit.json"), "w"), ensure_ascii=False, indent=1)
    out_dir = os.path.join(os.environ.get("VCSL_OUT", os.path.join(ROOT, "instruments")), "kit", "vcsl", name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("extract", "--kit", work, "-o", out, "--name", "VCSL " + spec["en"].lower())
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("compare", out, work)).group(1))
    t = json.load(open(out)); srcs = sorted({s[0] for *_, src in spec["pieces"] for s in src})
    gm = [k for k, *_ in spec["pieces"] if 35 <= k <= 81]; other = [k for k, *_ in spec["pieces"] if not 35 <= k <= 81]
    meta = dict(name=name, owner="vcsl", zh=spec["zh"], family="kit",
                description="%s: %d pieces, one stroke per key; General MIDI keys where GM has the sound (%d), the rest on keys GM leaves free (%s). The key table is in the README beside this file." % (spec["en"], len(spec["pieces"]), len(gm), "%d-%d" % (min(other), max(other)) if other else "none"),
                source=dict(title="Versilian Community Sample Library: " + ", ".join(os.path.basename(s) + ".sfz" for s in srcs), url="https://github.com/sgossner/VCSL", author="Versilian Studios (Sam Gossner and contributors)", license="CC0-1.0"),
                extracted=dict(muser=subprocess.run(["muser", "--version"], capture_output=True, text=True).stdout.split()[-1], date=str(datetime.date.today()), recordings=len(items), compare_db=db,
                               command="python3 scripts/vcsl.py <VCSL> <SFZ> %s  # muser yinse extract --kit" % name, notes=KIT_SKIPPED[name] + (KIT_THIN if name == "orchestral-percussion" else "") + KIT_NOTE))
    meta["extracted"]["kit_version"] = t.get("version", 1)
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("  recordings kept in", work)
    else: shutil.rmtree(work)
    print("%-26s %d pieces  %d 个录音  %.2f dB" % (name, len(spec["pieces"]), len(items), db), flush=True)


if __name__ == "__main__":
    for n in (sys.argv[3:] or list(TABLE) + list(MORE) + list(KITS)): (build if n in TABLE else build_kit if n in KITS else build_more)(sys.argv[1], sys.argv[2], n)
