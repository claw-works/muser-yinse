#!/usr/bin/env python3
"""sfzinstruments 的 ganjo（SX 六弦班卓 / 吉他班卓，itsclipping 录的，CC0，https://github.com/sfzinstruments/ganjo）→ pluck/itsclipping/guitar-banjo。

    python3 scripts/ganjo.py <ganjo 的本地目录>        # git clone https://github.com/sfzinstruments/ganjo

照它的 ganjo.sfz：每个键取第一个轮换（seq_position=1）；键是 pitch_keycenter（文件名比实际高一个八度：D#3 那个文件在键 39 = D#2）；
松键止音 ampeg_release=0.25 → `--release 0.25`。
这把琴录的时候整体偏高 30-50 音分，SFZ 里没有 tune：照原样放，和别的乐器合不上。这里每个采样按量到的基音改到它的键上
（声明的采样率乘一个比例，数据不动），量不到基音的（太弱）在高八度上量。每个采样都被归一化到同样的峰值，各音之间原来的响度没有了。"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, warnings
import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcsl import parse, cents_off, NAMES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = "pluck/itsclipping/guitar-banjo"


def muser(*a):
    r = subprocess.run(["muser", *a], capture_output=True, text=True)
    if r.returncode:
        sys.exit("muser %s failed: %s" % (" ".join(a[:3]), (r.stdout + r.stderr)[-600:]))
    return r.stdout + r.stderr


def main(src):
    regions = [r for r in parse(os.path.join(src, "ganjo.sfz")) if int(r.get("seq_position", 1)) == 1]
    work = tempfile.mkdtemp(); fixes = []
    for r in regions:
        k = int(r.get("pitch_keycenter", r.get("key", r.get("lokey"))))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); sr, y = wavfile.read(r["_path"])
        y = y.astype(np.float64) / (np.iinfo(y.dtype).max if y.dtype.kind == "i" else 1.0)
        c = cents_off(y, sr, k)
        if c is None or abs(c) > 100:                                          # 基音太弱：在高八度上量
            c = cents_off(y, sr, k + 12)
        c = 0.0 if c is None or abs(c) > 100 else c; fixes.append(c)
        wavfile.write(os.path.join(work, "%d_v0.70.wav" % k), int(round(sr * 2 ** (-c / 1200))), (y * 0.9).astype(np.float32))
    out_dir = os.path.join(ROOT, "instruments", REL); os.makedirs(out_dir, exist_ok=True); name = REL.split("/")[-1]; out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", work, "-o", out, "--name", "Guitar banjo (SX, six strings)", "--release", "0.25")
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    t = json.load(open(out)); ps = sorted({round(n["pitch"]) for n in t["notes"]}); rng = "%s%d-%s%d" % (NAMES[ps[0] % 12], ps[0] // 12 - 1, NAMES[ps[-1] % 12], ps[-1] // 12 - 1)
    meta = {
        "name": name, "owner": "itsclipping", "zh": "吉他班卓（六弦班卓）", "family": "pluck",
        "description": "Guitar banjo (an SX six-string banjo: a banjo's head and body, a guitar's six strings and tuning): %d recordings, one per key (%s), one dynamic; notes stop when they end." % (len(regions), rng),
        "source": {"title": "ganjo (SFZ by itsclipping)", "url": "https://github.com/sfzinstruments/ganjo", "author": "itsclipping", "license": "CC0-1.0"},
        "extracted": {
            "muser": muser("--version").split()[-1], "date": datetime.date.today().isoformat(), "recordings": len(regions), "compare_db": db, "table_version": t.get("version", 1),
            "command": "python3 scripts/ganjo.py <ganjo>  # muser yinse extract --release 0.25",
            "notes": "Keys follow the library's ganjo.sfz (the file names are an octave above the key), the first of each key's round robins; release 0.25 s as in the SFZ. "
                     "Tuning: the banjo was recorded %+.0f to %+.0f cents sharp (median %+.0f) and the SFZ has no correction; every sample is retuned to its key by its measured fundamental. "
                     "Levels: every sample in the library is normalised to the same peak, so the instrument has no measured difference in loudness from note to note, and only one dynamic: louder and softer come from muser's velocity response, not from recordings. "
                     "No fifth (drone) string, no rolls or slides: it is a guitar tuned instrument with a banjo's sound." % (min(fixes), max(fixes), float(np.median(fixes))),
        },
    }
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"):
        print("recordings kept in", work)
    else:
        shutil.rmtree(work)
    print("%s: %s, %d recordings, %.2f dB" % (REL, rng, len(regions), db))
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "index.py")], check=True)


if __name__ == "__main__":
    main(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Music/Samples/ganjo"))
