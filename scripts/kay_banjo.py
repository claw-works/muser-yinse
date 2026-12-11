#!/usr/bin/env python3
"""FlameStudios Kay 5-String Banjo（Gary Campion，GPL-3.0-or-later，SFZ 由 S. Christian Collins 转换，
https://github.com/sfzinstruments/FlameStudios.Kay5StringBanjo）→ pluck/flamestudios/kay-banjo。

    python3 scripts/kay_banjo.py <Kay5StringBanjo 的本地目录>

照它的 "FS KayBanjo (release mw1).sfz"（展开 #include / #define，<master> 的 tune 按弦）：
  - 四根长弦，每个键 soft、hard 两个采样：soft 是 1-84 的力度（SFZ 在 1-64 上另加一个随力度开的低通，这里不照做），hard 是 85-127；
    记在层的正中间，音量 = 采样的 volume + 弦的 volume + 力度的平方；
  - 键 67（G4）照 SFZ 默认（C2 键位开关）用第五弦（短弦）的；第一弦的 G4 录得低了 22 音分（D2 键位开关才用它），不用；
  - tune 照 SFZ（每根弦一个），量过不会把音推远；松键 ampeg_release=0.5 → `--release 0.5`；
  - misc/ 里的泛音、闷音采样不用（muser 自己算 harmonic / mute / dead）。
授权：GPL-3.0-or-later，**没有** FreePats 那种"用它做的音乐不受 GPL 约束"的例外条款；见乐器旁边的 LICENSE.txt。"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, warnings
import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcsl import cents_off, NAMES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = "pluck/flamestudios/kay-banjo"
SFZ = "FS KayBanjo (release mw1).sfz"


def expand(path, root, defines):
    """#include（相对乐器根目录）和 #define 展开成一段文字。"""
    out = []
    for line in open(path, errors="ignore").read().splitlines():
        line = re.sub(r"//.*", "", line)
        m = re.match(r'\s*#define\s+(\$\w+)\s+(\S+)', line)
        if m:
            defines[m[1]] = m[2]; continue
        # 一行里可以是 #include 后面再跟 opcode（`#include "data/5p43.sfzh"  key=67`）：被包含的内容里每个 <region> 都带上这些 opcode
        m = re.match(r'\s*(.*?)#include\s+"([^"]+)"(.*)', line)
        if m:
            before, inc, after = m[1], m[2], m[3]
            body = expand(os.path.join(root, inc), root, defines)
            if after.strip() and "<region>" in body:
                body = body.replace("<region>", "<region> " + after.strip() + " ")
            elif after.strip():
                body = body + " " + after.strip()
            out.append(before + " " + body); continue
        out.append(line)
    text = "\n".join(out)
    for k, v in sorted(defines.items(), key=lambda x: -len(x[0])):
        text = text.replace(k, v)
    return text


def regions(root):
    """展开后的 SFZ → region 列表（control / global / master / group 一层层继承）。"""
    text = expand(os.path.join(root, SFZ), root, {}); ctx = {"control": {}, "global": {}, "master": {}, "group": {}}; cur = None; out = []
    for t in re.split(r"(<\w+>)", text):
        m = re.fullmatch(r"<(\w+)>", t)
        if m:
            cur = m[1]
            if cur == "master": ctx["master"], ctx["group"] = {}, {}
            if cur == "group": ctx["group"] = {}
            continue
        if cur is None: continue
        ops = dict((k, v.strip()) for k, v in re.findall(r"(\w+)=((?:(?!\s+\w+=).)*)", t.replace("\n", " ")))
        if cur == "region":
            r = {**ctx["global"], **ctx["master"], **ctx["group"], **ops}
            r["_path"] = os.path.join(root, ctx["control"].get("default_path", ""), r["sample"]); out.append(r)
        elif cur in ctx:
            # 同一个头下面先后两段（`<master> #include …` 展开成好几行）：合并
            ctx[cur].update(ops)
    return out


def muser(*a):
    r = subprocess.run(["muser", *a], capture_output=True, text=True)
    if r.returncode:
        sys.exit("muser %s failed: %s" % (" ".join(a[:3]), (r.stdout + r.stderr)[-600:]))
    return r.stdout + r.stderr


def main(src):
    work = tempfile.mkdtemp(); used = {}; skipped = []
    for r in regions(src):
        if "misc/" in r["sample"]: continue
        lo, hi = int(r.get("lovel", 1)), int(r.get("hivel", 127))
        if hi <= 64: continue                                                 # 1-64 那一层是 65-84 的同一个 soft 采样加低通：合在 soft 里
        k = int(r.get("pitch_keycenter", r.get("key", r.get("lokey"))))
        string5 = r["sample"].startswith("string5/")
        if string5 and k != 67: continue                                      # 第五弦拉到 F2-A2、F6-A6 的那两份（D2 键位开关）不要
        if not string5 and r.get("sw_lolast") == "d2": continue             # 第一弦的 G4：见上
        art = ""
        layer = "soft" if lo < 85 else "hard"
        used.setdefault((k, layer, art), r)
    n = 0; vols = []; tunes = {}
    for (k, layer, art), r in sorted(used.items()):
        at = 0.33 if layer == "soft" else 0.83                                # 1-84 和 85-127 的正中间
        g = float(r.get("volume", 0)) + 40 * np.log10(at)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); sr, y = wavfile.read(r["_path"])
        y = y.astype(np.float64) / (np.iinfo(y.dtype).max if y.dtype.kind == "i" else 1.0) * 10 ** (g / 20)
        tune = float(r.get("tune", 0)); raw = cents_off(y, sr, k)
        if tune and raw is not None and abs(raw + tune) > abs(raw) + 15: tune = 0.0
        tunes.setdefault(r["sample"].split("/")[0], []).append(tune)
        name = "%d_v%.2f%s.wav" % (k, at, "_art-" + art if art else "")
        wavfile.write(os.path.join(work, name), int(round(sr * 2 ** (tune / 1200))), y.astype(np.float32)); n += 1; vols.append(g)
    top = max(np.abs(wavfile.read(os.path.join(work, f))[1]).max() for f in os.listdir(work))
    for f in os.listdir(work):                                                # 整件一起缩到不削波
        sr, y = wavfile.read(os.path.join(work, f)); wavfile.write(os.path.join(work, f), sr, (y / top * 0.9).astype(np.float32))
    out_dir = os.path.join(ROOT, "instruments", REL); os.makedirs(out_dir, exist_ok=True); name = REL.split("/")[-1]; out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", work, "-o", out, "--name", "FlameStudios Kay 5-string banjo", "--release", "0.5")
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    t = json.load(open(out)); ps = sorted({round(x["pitch"]) for x in t["notes"] if not x.get("articulation")}); rng = "%s%d-%s%d" % (NAMES[ps[0] % 12], ps[0] // 12 - 1, NAMES[ps[-1] % 12], ps[-1] // 12 - 1)
    tn = ", ".join("%s %+.0f" % (s, np.median(v)) for s, v in sorted(tunes.items()))
    meta = {
        "name": name, "owner": "flamestudios", "zh": "五弦班卓", "family": "pluck",
        "description": "Five-string banjo (a Kay, closed back), open G tuning: %d recordings, %d pitches (%s), two dynamics; notes stop when they end (0.5 s). G4 is the short fifth string (the thumb's drone), as in the library's default." % (n, len(ps), rng),
        "source": {
            "title": "FlameStudios Kay 5-String Banjo (SFZ by S. Christian Collins, \"FS KayBanjo (release mw1).sfz\")", "url": "https://github.com/sfzinstruments/FlameStudios.Kay5StringBanjo",
            "author": "Gary Campion (FlameStudios); SFZ conversion and sample editing by S. Christian Collins", "license": "GPL-3.0-or-later",
            "license_note": "GPL-3.0-or-later with no exception for music made with it: unlike the FreePats instruments in this library, these samples carry no clause that keeps a composition using them out of the GPL. "
                            "This table is derived from the samples and is under the same license. Taken in by the library's maintainer's decision; if you publish music made with it, read LICENSE.txt beside this file first.",
        },
        "extracted": {
            "muser": muser("--version").split()[-1], "date": datetime.date.today().isoformat(), "recordings": n, "compare_db": db, "table_version": t.get("version", 1),
            "command": "python3 scripts/kay_banjo.py <Kay5StringBanjo>  # muser yinse extract --release 0.5",
            "notes": "Keys, levels and tuning follow the library's \"FS KayBanjo (release mw1).sfz\": soft samples for velocities 1-84, hard ones for 85-127, each entered at the middle of its range with its `volume` and velocity squared "
                     "(the SFZ also closes a low-pass filter on the softest third, 1-64; that is not reproduced, the soft layer is only quieter there). Per-string `tune` as in the SFZ (%s cents). "
                     "Release 0.5 s as in the SFZ (its mod wheel lengthens it to 10 s; here notes stop in 0.5 s). Not used: the harmonics and muted-string samples (muser makes `harmonic`, `mute` and `dead` itself), "
                     "the first string's G4 (the SFZ's D2 keyswitch; recorded 22 cents flat) and the fifth-string copies that keyswitch stretches to F2-A2 and F6-A6. Key 67 is the fifth string, as in the SFZ's default. The original GigaSampler recordings were clipped in places and made in a noisy room; some of that is still in the samples." % tn,
        },
    }
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    lic = open(os.path.join(src, "LICENSE.txt"), errors="ignore").read()
    open(os.path.join(out_dir, "LICENSE.txt"), "w").write(
        "This instrument table was extracted from the samples of the FlameStudios Kay 5-String Banjo (SFZ conversion by S. Christian Collins,\n"
        "https://github.com/sfzinstruments/FlameStudios.Kay5StringBanjo). It is a modified form of those samples and is distributed under the\n"
        "same license, the GNU General Public License, version 3 or later: https://www.gnu.org/licenses/gpl-3.0.txt\n\n"
        "Unlike the FreePats instruments in this library, there is NO special exception for compositions made with these sounds.\n\n"
        "The license of the samples, as distributed:\n\n" + lic)
    if os.environ.get("KEEP"): print("recordings kept in", work)
    else: shutil.rmtree(work)
    print("%s: %s, %d recordings, %.2f dB" % (REL, rng, n, db))
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "index.py")], check=True)


if __name__ == "__main__":
    main(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Music/Samples/kay-banjo"))
