"""Casa da Música 爪哇甘美兰（Digitopia，Artistic License 2.0）→ yinse。

    python3 scripts/gamelan.py [名字 ...]        # 不给名字就全做；做完跑 index.py

采样放在 $SAMPLES/cdm-gamelan/repo（GitHub digitopia/CDM-GAMELAN-SAMPLE-LIBRARY 的一份拷贝，commit 记在 $SAMPLES/cdm-gamelan/commit）。
文件名：<乐器><大小><PL|SL><音号><八度>，PL = pelog、SL = slendro，音号 1-7，八度后缀 h 高一个八度、hh 高两个、l 低一个、ll 低两个；
鼓、锣、kethuk、kempyang 另有自己的名字。
甘美兰不是十二平均律：每个音放在离它实测音高最近的键上（同一件里两个音落到同一个键时，偏得多的那个挪到旁边的键），
提取出来的分音比保留它和键的差（几十音分），所以弹那个键就是这件甘美兰本来的音高。每件的 meta.json 和 README 里有音号 → 键的表。"""
import datetime, glob, json, os, re, shutil, sys, tempfile, warnings
import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfzlib import muser, ROOT, SAMPLES, NAMES  # noqa: E402

REPO = os.path.join(SAMPLES, "cdm-gamelan", "repo")
WAV = glob.glob(os.path.join(REPO, "Gamelao_CdM", "WAV", "*"))[0] if os.path.isdir(REPO) else ""
COMMIT = open(os.path.join(SAMPLES, "cdm-gamelan", "commit")).read().strip() if os.path.exists(os.path.join(SAMPLES, "cdm-gamelan", "commit")) else "?"
SRC = dict(title="Casa da Música Virtual Gamelan (CDM-GAMELAN-SAMPLE-LIBRARY, commit %s)" % COMMIT,
           url="https://github.com/digitopia/CDM-GAMELAN-SAMPLE-LIBRARY", author="Digitopia - Casa da Música (Porto)", license="Artistic-2.0")
LARAS = {"PL": ("pelog", "pelog（七声）"), "SL": ("slendro", "slendro（五声）")}
OCT = {"": 0, "h": 1, "hh": 2, "l": -1, "ll": -2}

# 名字: (目录, 文件名前缀, 英文, 中文, 备注)
PITCHED = {}
for laras in ("PL", "SL"):
    ln, lz = LARAS[laras]
    for size, en, zh in (("D", "Saron demung (the large saron, an octave below the barung)", "大萨隆（demung）"),
                         ("B", "Saron barung", "萨隆（barung）"), ("P", "Saron peking (the small saron, an octave above the barung)", "小萨隆（peking）")):
        PITCHED["saron-%s-%s" % ({"D": "demung", "B": "barung", "P": "peking"}[size], ln)] = ("SARON", "S" + size + laras, en, zh)
    for size, en, zh in (("B", "Bonang barung (the lower row of kettle gongs)", "博南（barung，低音一排小锣）"), ("P", "Bonang panerus (the higher bonang)", "博南（panerus，高音）")):
        PITCHED["bonang-%s-%s" % ({"B": "barung", "P": "panerus"}[size], ln)] = ("BONANG", "B" + size + laras, en, zh)
    for size, en, zh in (("B", "Gender barung (bronze keys over tube resonators)", "根德尔（barung）"), ("P", "Gender panerus (the higher gender)", "根德尔（panerus，高音）")):
        PITCHED["gender-%s-%s" % ({"B": "barung", "P": "panerus"}[size], ln)] = ("GENDER", "G" + size + laras, en, zh)
    PITCHED["gambang-" + ln] = ("GAMBANG", "G" + laras, "Gambang (wooden xylophone)", "甘邦（木琴）")
    PITCHED["kenong-" + ln] = ("KENONG", "K" + laras, "Kenong (large kettle gongs, let ring)", "克农（大坐锣，任其延音）")
    PITCHED["kempul-" + ln] = ("GONG", "GK" + laras, "Kempul (small hanging gongs)", "肯普尔（小吊锣）")
for k, (d, pre, en, zh) in list(PITCHED.items()):
    ln = k.rsplit("-", 1)[1]
    PITCHED[k] = (d, pre, "%s, %s tuning" % (en, ln), "%s，%s" % (zh, LARAS["PL" if ln == "pelog" else "SL"][1]))

KIT = {  # 键: (目录/文件, 名字, 中文)
    36: ("GONG/GAf.wav GONG/GAp.wav", "gong_ageng", "大锣 gong ageng"),
    38: ("GONG/GSf.wav GONG/GSp.wav", "gong_suwukan", "中锣 gong suwukan"),
    40: ("DRUMS/KENDHANG AGENG/DHA.wav", "kendhang_ageng_dha", "大鼓 kendhang ageng：dha"),
    41: ("DRUMS/CIBLON_TAMBOR_MEDIO/DLANG.wav", "ciblon_dlang", "中鼓 ciblon：dlang"),
    42: ("DRUMS/CIBLON_TAMBOR_MEDIO/LUNG.wav", "ciblon_lung", "中鼓 ciblon：lung"),
    43: ("DRUMS/CIBLON_TAMBOR_MEDIO/TAK.wav", "ciblon_tak", "中鼓 ciblon：tak"),
    44: ("DRUMS/CIBLON_TAMBOR_MEDIO/THUNG.wav", "ciblon_thung", "中鼓 ciblon：thung"),
    45: ("DRUMS/CIBLON_TAMBOR_MEDIO/TONG.wav", "ciblon_tong", "中鼓 ciblon：tong"),
    46: ("DRUMS/KETIPUNG_TAMBOR PEQUENO/DHUNG.wav", "ketipung_dhung", "小鼓 ketipung：dhung"),
    47: ("DRUMS/KETIPUNG_TAMBOR PEQUENO/TAK.wav", "ketipung_tak", "小鼓 ketipung：tak"),
    48: ("KETHUK/KtPL6.wav", "kethuk_pelog", "kethuk（pelog 6，捂住）"),
    49: ("KETHUK/KtPL6s.wav", "kethuk_pelog_open", "kethuk（pelog 6，任其延音）"),
    50: ("KETHUK/KtSL2.wav", "kethuk_slendro", "kethuk（slendro 2，捂住）"),
    51: ("KETHUK/KtSL2s.wav", "kethuk_slendro_open", "kethuk（slendro 2，任其延音）"),
    52: ("KEMPYANG/KpPL6.wav", "kempyang_pelog", "kempyang（pelog 6，捂住）"),
    53: ("KEMPYANG/KpPL6s.wav", "kempyang_pelog_open", "kempyang（pelog 6，任其延音）"),
    54: ("KEMPYANG/KpSL1.wav", "kempyang_slendro", "kempyang（slendro 1，捂住）"),
    55: ("KEMPYANG/KpSL1s.wav", "kempyang_slendro_open", "kempyang（slendro 1，任其延音）"),
}


def load(p):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); sr, y = wavfile.read(p)
    y = y.astype(np.float64) / (32768.0 if y.dtype == np.int16 else 1.0)
    return sr, y


def spectrum(y, sr):
    m = y.mean(1) if y.ndim > 1 else y
    a = int(np.argmax(np.abs(m))) + int(0.05 * sr); x = m[a:a + sr]; N = 1 << 18
    mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), N)); f = np.fft.rfftfreq(N, 1 / sr); db = 20 * np.log10(mag / mag.max() + 1e-12)
    pk, _ = find_peaks(db, height=-30, distance=int(8 / (sr / N)))
    return [(f[p], db[p]) for p in pk if f[p] > 60]


def base_f(peaks):
    """没有八度后缀的那个：比最响的低不到 6 dB 的峰里最低的一个（锣、钟常常是第二、第三分音最响）。"""
    return min(f for f, d in peaks if d > -6)


def near(peaks, want):
    c = [(f, d) for f, d in peaks if abs(1200 * np.log2(f / want)) < 150 and d > -25]
    return max(c, key=lambda x: x[1])[0] if c else want


def files(d, pre):
    out = []
    for p in sorted(glob.glob(os.path.join(WAV, d, pre + "*.wav"))):
        m = re.fullmatch(re.escape(pre) + r"(\d)(hh|h|ll|l)?([sfp]?)\.wav", os.path.basename(p))
        if m: out.append((p, int(m[1]), m[2] or "", m[3]))
    return out


def plan(name):
    d, pre, en, zh = PITCHED[name]
    fs = files(d, pre)
    if d == "KENONG": fs = [x for x in fs if x[3] == "s"]          # s = 任其延音；不带 s 的是捂住的
    peaks = {p: spectrum(*load(p)[::-1]) for p, *_ in fs}
    base = {}
    for p, n, o, _ in fs:
        if o == "" and n not in base: base[n] = base_f(peaks[p])
    for p, n, o, _ in fs:                                          # 只有带后缀的音号：从它推回去
        if n not in base: base[n] = base_f(peaks[p]) / 2 ** OCT[o]
    ns = sorted(base)                                              # 音号往上是一级比一级高、都在第一个音以上一个八度之内：锣的音高常量成差八度，折回来
    for a, b in zip(ns, ns[1:]):
        while base[b] <= base[a]: base[b] *= 2
        while base[b] >= 2 * base[ns[0]]: base[b] /= 2
    notes = []
    for p, n, o, v in fs:
        f = near(peaks[p], base[n] * 2 ** OCT[o]); notes.append(dict(path=p, num=n, oct=OCT[o], v=v, f=f, midi=69 + 12 * np.log2(f / 440)))
    keys = {}                                                      # (音号, 八度) → 键；撞了的挪开
    groups = {}
    for x in notes: groups.setdefault((x["num"], x["oct"]), []).append(x["midi"])
    want = sorted(((np.mean(v), g) for g, v in groups.items()))
    used = {}
    for m, g in want:
        k = int(round(m))
        if k in used:
            other = used[k]; om = dict((gg, mm) for mm, gg in want)[other]
            if abs(m - k) > abs(om - k): k = k + (1 if m > k else -1)
            else: used[k + (1 if om > k else -1)] = other; keys[other] = k + (1 if om > k else -1)
        used[k] = g; keys[g] = k
    for x in notes: x["key"] = keys[(x["num"], x["oct"])]; x["cents"] = round(100 * (x["midi"] - x["key"]))
    return notes


def kname(k): return "%s%d" % (NAMES[k % 12], k // 12 - 1)


def build(name):
    d, pre, en, zh = PITCHED[name]; laras = name.rsplit("-", 1)[1]
    notes = plan(name); work = tempfile.mkdtemp(); top = 0; data = []
    for x in notes:
        sr, y = load(x["path"]); vel = {"f": 0.9, "p": 0.4}.get(x["v"], 0.75); data.append((x, sr, y, vel)); top = max(top, np.abs(y).max())
    for x, sr, y, vel in data:
        wavfile.write(os.path.join(work, "%d_v%.2f.wav" % (x["key"], vel)), sr, (y / top * 0.9).astype(np.float32))
    out_dir = os.path.join(ROOT, "instruments", "strike", "cdm", name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", work, "-o", out, "--name", en)
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    seen = {}
    for x in sorted(notes, key=lambda x: x["key"]): seen.setdefault((x["num"], x["oct"]), x)
    mark = {0: "", 1: "'", 2: "''", -1: ",", -2: ",,"}
    table = ", ".join("%d%s = %s (%+d cents)" % (x["num"], mark[x["oct"]], kname(x["key"]), x["cents"]) for x in seen.values())
    ks = sorted({x["key"] for x in notes}); vels = sorted({x["v"] for x in notes})
    rng = "%s-%s" % (kname(ks[0]), kname(ks[-1]))
    meta = dict(name=name, owner="cdm", zh=zh, family="strike",
                description="%s: %d pitches (%s), %s. Played on the key nearest each gong's or key's own pitch, in the gamelan's own tuning (not equal temperament): the table is in meta.json's notes and in the README." % (
                    en, len(seen), rng, "two dynamics (f, p)" if len(vels) > 1 else "one dynamic"),
                source=dict(SRC), extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=len(notes), compare_db=db, table_version=json.load(open(out)).get("version", 1),
                                                  command="python3 scripts/gamelan.py %s  # muser yinse extract" % name,
                                                  notes="Pitch numbers (the gamelan's own names; ' an octave up, , an octave down) → keys, with how far the recording is from the key: %s. "
                                                        "Measured from the recordings (the strongest partial within 1.5 semitones of the pitch the file name gives); the instrument plays them at that pitch. "
                                                        "One take per note; the library's other takes and damped strokes are not used." % table + (" The kenong are the let-ring strokes (`s` in the library's names); the damped ones are not used." if d == "KENONG" else "")))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    shutil.rmtree(work)
    print("%-26s %-8s %2d pitches %2d recordings %.2f dB   %s" % (name, rng, len(seen), len(notes), db, table), flush=True)


def build_kit():
    name = "gamelan-percussion"; work = tempfile.mkdtemp(); items = []; pieces = {}
    for k, (fs, piece, zh) in sorted(KIT.items()):
        for p in fs.split(" ") if fs.startswith("GONG/") else [fs]:
            sr, y = load(os.path.join(WAV, p)); v = {"f": 0.9, "p": 0.4}.get(os.path.basename(p)[-5], 0.75) if p.startswith("GONG/") else 0.75
            items.append((k, piece, v, sr, y[: 20 * sr]))
        pieces[piece] = dict(key=k, zh=zh)
    top = max(np.abs(y).max() for *_, y in items)
    for k, piece, v, sr, y in items: wavfile.write(os.path.join(work, "%d_%s_v%.2f.wav" % (k, piece, v)), sr, (y / top * 0.9).astype(np.float32))
    json.dump({"name": "Gamelan gongs, drums and time-keepers", "pieces": pieces}, open(os.path.join(work, "kit.json"), "w"), ensure_ascii=False, indent=1)
    out_dir = os.path.join(ROOT, "instruments", "kit", "cdm", name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", "--kit", work, "-o", out, "--name", "Gamelan gongs, drums and time-keepers")
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    meta = dict(name=name, owner="cdm", zh="甘美兰的锣、鼓和报时小锣", family="kit",
                description="Javanese gamelan percussion: gong ageng and gong suwukan (f and p), the kendhang drums (ageng, ciblon, ketipung: their strokes by name), kethuk and kempyang (pelog and slendro, damped and let ring). %d pieces on keys 36-55; the key table is in the README beside this file." % len(pieces),
                source=dict(SRC), extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=len(items), compare_db=db, kit_version=json.load(open(out)).get("version", 1),
                                                  command="python3 scripts/gamelan.py %s  # muser yinse extract --kit" % name,
                                                  notes="One take per stroke (the gongs: forte and piano as two velocity layers); at most the first 20 s of a gong. The kempul (pitched hanging gongs) are the instruments `kempul-pelog` and `kempul-slendro`."))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    shutil.rmtree(work)
    print("%-26s %d pieces %d recordings %.2f dB" % (name, len(pieces), len(items), db), flush=True)


if __name__ == "__main__":
    import subprocess
    for nm in sys.argv[1:] or list(PITCHED) + ["gamelan-percussion"]:
        build_kit() if nm == "gamelan-percussion" else build(nm)
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "index.py")], check=True)
