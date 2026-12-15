"""Bureå 教堂管风琴（Lars Palo 录的 GrandOrgue 采样，CC BY-SA 2.5 瑞典）→ 一个音栓一件 yinse。

    python3 scripts/organ.py [名字 ...]        # 不给名字就全做；做完跑 index.py

采样：$SAMPLES/burea-church/BureaChurch.orgue（zip），要用的音栓解到 $SAMPLES/burea-church/x/。
每根管子一个文件，只用标准 .organ 里用到的那些（主键盘 C2-G6 = 36-91，脚键盘 C2-F4 = 36-65；扩展版多录的低八度不用）（WavPack，文件名 = 键号 + 音名，GrandOrgue 的写法：036 是 8' 的 C、也是脚键盘最低的 C），
文件里的 `cue` 标记是放开键以后的余响从哪开始：取到这里为止（持续的部分，3.5-11 s），末尾 20 ms 淡出。
键照管风琴的习惯：按哪个键写哪个音，16' 比键低一个八度、4' 高一个八度、混合音栓是好几排更高的管子一起响（都写在 meta.json 里）。
一个音栓一种力度（管风琴没有力度）；能同时弹好几个音（--poly）。"""
import datetime, glob, json, os, re, shutil, struct, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfzlib import muser, ROOT, SAMPLES, NAMES  # noqa: E402

X = os.path.join(SAMPLES, "burea-church", "x")
SRC = dict(title="Bureå Church organ, GrandOrgue sample set (BureaChurch.orgue, sampled 2010, updated 2023)", url="https://familjenpalo.se/vpo/about-burea-church/",
           author="Lars Palo (recording); organ by Nils Hammarberg, 1967, Bureå Church, Sweden", license="CC-BY-SA-2.5",
           license_note="CC BY-SA 2.5 Sweden (https://creativecommons.org/licenses/by-sa/2.5/se/), as the sample set's .organ file and download page say. "
                        "Changed: each pipe's sustained part taken (up to its release marker), extracted into partial tables.")

# 名字: (目录, 英文, 中文, 音高说明, 键的范围)
STOPS = {
    "church-organ-principal-8": ("HVPrincipal8", "Church organ, Principal 8' (great)", "教堂管风琴：主音栓 Principal 8'（主键盘）", "sounds at the key", (36, 91)),
    "church-organ-gedakt-8": ("HVGedakt8", "Church organ, Gedakt 8' (great; a stopped flute)", "教堂管风琴：加盖长笛 Gedakt 8'（主键盘）", "sounds at the key", (36, 91)),
    "church-organ-octave-4": ("HVOktava4", "Church organ, Oktava 4' (great; the principal an octave up)", "教堂管风琴：八度音栓 Oktava 4'（主键盘）", "sounds an octave above the key", (36, 91)),
    "church-organ-trumpet-8": ("HVTrumpet8", "Church organ, Trumpet 8' (great; a reed stop)", "教堂管风琴：小号音栓 Trumpet 8'（主键盘，簧管）", "sounds at the key", (36, 91)),
    "church-organ-mixture": ("HVMixtur", "Church organ, Mixtur V (great; five ranks of high pipes per key)", "教堂管风琴：混合音栓 Mixtur V（主键盘，每键五根高音管）",
                             "five ranks of pipes above the key at once (octaves and fifths, from 1 1/3' at the bottom, breaking back an octave higher up the keyboard): add it to the principals, not alone", (36, 91)),
    "church-organ-subbas-16": ("PEDSubbas16", "Church organ, Subbas 16' (pedal; a stopped bass)", "教堂管风琴：脚键盘低音 Subbas 16'", "written at the pitch it sounds, C1-F3 (on the organ these are the pedal keys C2-F4: a 16' stop sounds an octave below its key)", (36, 65)),
}


NOTE = {"church-organ-mixture": " It compares higher than the single-rank stops (about 5 dB against 1.4-1.9): not looked into yet; likely the five ranks beating slightly against each other, which a frame-by-frame comparison counts."}


def cue(p):
    """WavPack 文件里包着原来 wav 的头：取 `cue ` 的第一个点（放开键的地方）。"""
    b = open(p, "rb").read(); i = b.find(b"cue ")
    if i < 0: return None
    n = struct.unpack("<I", b[i + 8:i + 12])[0]
    return struct.unpack("<II4sIII", b[i + 12:i + 36])[5] if n else None


def decode(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", "44100", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def kname(k): return "%s%d" % (NAMES[k % 12], k // 12 - 1)


def build(name):
    d, en, zh, pitch, lim = STOPS[name]; work = tempfile.mkdtemp(); data = []
    odf = open(os.path.join(X, "BureaChurch.organ"), encoding="latin-1").read()
    used = set(re.findall(r"=%s\\(\d{3}-[A-G]#?\.wav)" % d, odf))          # 标准 .organ 用到的管子（不要 _1 之类的备份、扩展版的低八度）
    for p in sorted(glob.glob(os.path.join(X, d, "*.wav"))):
        k = int(os.path.basename(p)[:3])
        if os.path.basename(p) not in used or (lim and not lim[0] <= k <= lim[1]): continue
        if "16'" in en: k -= 12                                            # 16'：放在它实际响的音高上（谐波是那个低八度的谐波，放在键上会丢掉一半）
        y = decode(p); c = cue(p)
        if c and c < len(y): y = y[:c]
        f = int(0.02 * 44100); y[-f:] *= np.linspace(1, 0, f)[:, None]
        data.append((k, y))
    top = max(np.abs(y).max() for _, y in data)
    for k, y in data: wavfile.write(os.path.join(work, "%d_v0.80.wav" % k), 44100, (y / top * 0.9).astype(np.float32))
    out_dir = os.path.join(ROOT, "instruments", "blow", "palo", name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", "--held", "--poly", work, "-o", out, "--name", en)
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    ks = [k for k, _ in data]; rng = "%s-%s" % (kname(min(ks)), kname(max(ks))); secs = [len(y) / 44100 for _, y in data]
    meta = dict(name=name, owner="palo", zh=zh, family="blow",
                description="%s: every pipe sampled, %d keys (%s; %s); plays chords. One stop: put several on tracks with the same notes to register (Principal 8' + Oktava 4' + Mixtur for a principal chorus, Gedakt 8' alone for a soft flute, Subbas 16' in the pedal)." % (en, len(ks), rng, pitch),
                source=dict(SRC), extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=len(data), compare_db=db, table_version=json.load(open(out)).get("version", 1),
                                                  command="python3 scripts/organ.py %s  # muser yinse extract --held --poly" % name,
                                                  notes="One recording per pipe, the sustained part up to the release marker the sample set puts in each file (%.1f-%.1f s), 20 ms fade at the cut; the church's release tails are not used (muser's reverb stands in). Keys as an organist plays them: %s." % (min(secs), max(secs), pitch) + NOTE.get(name, "")))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    shutil.rmtree(work)
    print("%-26s %s  %d pipes  %.2f dB" % (name, rng, len(data), db), flush=True)


if __name__ == "__main__":
    for nm in sys.argv[1:] or list(STOPS): build(nm)
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "index.py")], check=True)
