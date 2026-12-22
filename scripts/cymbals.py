#!/usr/bin/env python3
"""已经在库里的鼓组，只重做开镲、吊镲、中国镲（按频带照录音的起伏量，套件格式第 2 版），别的鼓件一个数都不动。

  python3 scripts/cymbals.py rock-kit big-rusty-drums
  KEEP=1 …            单击的录音留着（对比用）

录音：Muldjord 的在 $SAMPLES/muldjordkit（FreePats 版）；Big Rusty Drums 在 $SAMPLES/karoryfer.big-rusty-drums（只要 Programs 和用到的几个采样文件夹）。
要 muser 0.10.2 以上。每件还是原来那几个力度、原来的音量（`levels`）；DRSKit 整套重做，在 sfzlib.py 里。
"""
import json, os, re, shutil, sys, tempfile, datetime
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfzlib as z

SR = 48000


def level(x):
    """头 0.6 秒多响（dB），和提取器算 `levels` 的办法一样。"""
    on = max(0, int(np.argmax(np.abs(x).max(1) > 0.05 * np.abs(x).max())) - 48); return 10 * np.log10(np.mean(x[on:on + int(0.6 * SR)] ** 2) + 1e-20)


def cc_gain(r):
    """`amplitude_ccN`（百分数）× 这个 CC 的默认值：话筒的混音。"""
    g = 1.0
    for k, v in r.items():
        m = re.fullmatch(r"amplitude_(?:on)?cc(\d+)", k)
        if m: g *= float(v) / 100 * r["_cc"].get(int(m[1]), 0) / 127
    return g


def muldjord(piece):
    """这件的每个力度层用哪一下：原来的 `levels` 说这一层比最重的轻多少，就找轻这么多的那一下（文件夹里 3 到 56 下）。"""
    folder = {"open_hat": "HihatOpen", "crash": "CrashR", "crash2": "CrashL", "china": "China"}[piece["name"]]
    d = os.path.join(z.SAMPLES, "muldjordkit", "samples", folder)
    hits = [z.load_any(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".flac")]; db = np.array([level(x) for x in hits])
    want = np.array([l[1] for l in piece["levels"]]); return [hits[int(np.argmin(np.abs(db - db.max() - (w - want[-1]))))] for w in want]


def rusty(piece):
    """每个力度层的头一个轮换，两路话筒照库默认的音量混（原来的提取是一样响地混的）。"""
    spec = z.KITS["big-rusty-drums"]; d = os.path.join(z.SAMPLES, spec["dir"]); by = {}
    for r in z.regions(os.path.join(d, spec["sfz"]), os.path.join(d, spec["base"])):
        if not z.kit_skip(r, spec) and z.keynum(r.get("pitch_keycenter", r.get("key", r.get("lokey", 60)))) == piece["keys"][0]:
            by.setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), []).append(r)
    out = []
    for _, rs in sorted(by.items()):
        ys = [z.load_any(r["_path"], int(r.get("offset", 0)))[:10 * SR] * cc_gain(r) for r in rs]; x = np.zeros((max(map(len, ys)), 2))
        for y in ys: x[: len(y)] += y
        out.append(x)
    return out


KITS = {
    "rock-kit": dict(path="muldjord/rock-kit", names=("open_hat", "crash", "crash2", "china"), hits=muldjord),
    "big-rusty-drums": dict(path="karoryfer/big-rusty-drums", names=("hi_hat_open", "crash"), hits=rusty, chokes={"hi_hat_tight_shank": [46]}),
}
NOTE = " The open hi-hat, crashes and china were measured again on %s, band by band (shimmer, kit version 2), with `python3 scripts/cymbals.py %s`; the other pieces are as first extracted."


def main(name):
    k = KITS[name]; folder = os.path.join(z.ROOT, "instruments", "kit", k["path"]); path = os.path.join(folder, name + ".yinse.json"); kit = json.load(open(path))
    work = tempfile.mkdtemp(); todo = [p for p in kit["pieces"] if p["name"] in k["names"]]; names = {}
    for p in todo:
        hits = k["hits"](p); assert len(hits) == len(p["levels"]), "%s: %d hits, %d levels" % (p["name"], len(hits), len(p["levels"]))
        for x, (at, db) in zip(hits, p["levels"]):                            # 照原来的音量放：这件和别的鼓件的比例不变
            wavfile.write(os.path.join(work, "%d_%s_v%.2f.wav" % (p["keys"][0], p["name"], at)), SR, (x * 10 ** ((db - level(x)) / 20)).astype(np.float32))
    json.dump({"pieces": {p["name"]: {"key": p["keys"][0], "shimmer": True} for p in todo}}, open(os.path.join(work, "kit.json"), "w"))
    out = os.path.join(work, "new.yinse.json"); z.muser("yinse", "extract", "--kit", work, "-o", out); new = json.load(open(out)); by = {p["keys"][0]: p for p in new["pieces"]}
    for p in kit["pieces"]:
        if p in todo: p["velocities"], p["levels"] = by[p["keys"][0]]["velocities"], by[p["keys"][0]]["levels"]; p.pop("parts", None)
        extra = k.get("chokes", {}).get(p["name"])
        if extra: p["chokes"] = extra
    kit["version"] = new["version"]; json.dump(kit, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    text = z.muser("yinse", "compare", path, work); print(text)
    meta_path = os.path.join(folder, "meta.json"); meta = json.load(open(meta_path)); e = meta["extracted"]; e["kit_version"] = kit["version"]
    note = NOTE % (datetime.date.today(), name); e["notes"] = re.sub(r" The open hi-hat, crashes and china were measured again on .*? as first extracted\.", "", e["notes"]) + note
    json.dump(meta, open(meta_path, "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("recordings kept in", work)
    else: shutil.rmtree(work)
    print(name, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    for n in sys.argv[1:] or KITS: main(n)
