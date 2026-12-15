"""给乐器写一段几秒的演示工程：instruments/<family>/<owner>/<name>/demo.muser.json，并试着渲染一遍（检查出声、不报错）。

    python3 scripts/demo_projects.py <family/owner/name> ...       # 例：strike/cdm/saron-barung-pelog kit/cdm/gamelan-percussion
    MUSER_YINSE_PATH=. muser render instruments/<…>/demo.muser.json -o demo.mp3

有音高的：把录过的音从低到高走一遍再下来，最后一个和弦（能弹和弦的）或长音；打击乐：每件敲一下，再来两小节。"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def project(spec):
    d = os.path.join(ROOT, "instruments", spec); name = spec.rsplit("/", 1)[1]
    t = json.load(open(os.path.join(d, name + ".yinse.json"))); fam = spec.split("/")[0]
    notes = []
    if fam == "kit":
        keys = sorted({p["keys"][0] for p in t["pieces"]})
        notes += [dict(pitch=k, start=i * 0.5, length=0.45, velocity=0.8) for i, k in enumerate(keys)]
        t0 = len(keys) * 0.5 + 1
        for i in range(16):
            k = keys[0] if i % 4 == 0 else keys[(i * 5) % len(keys)]
            notes.append(dict(pitch=k, start=t0 + i * 0.5, length=0.45, velocity=0.9 if i % 4 == 0 else 0.6))
        tempo = 100
    else:
        ps = sorted({round(n["pitch"]) for n in t["notes"]})
        if len(ps) > 12: ps = ps[:: max(1, len(ps) // 10)]
        held = t.get("format") == "muser-yinse-held"
        step = 1.0 if held else 0.5
        walk = ps + ps[-2::-1]
        notes = [dict(pitch=p, start=i * step, length=step * (1.02 if held else 0.95), velocity=0.75) for i, p in enumerate(walk)]
        t0 = len(walk) * step
        mid = ps[len(ps) // 2]
        chord = [mid] + [p for p in ps if p in (mid + 4, mid + 7, mid + 3)][:2] if not t.get("mono") else [mid]
        notes += [dict(pitch=p, start=t0, length=3, velocity=0.8) for p in chord]
        tempo = 90
    end = max(n["start"] + n["length"] for n in notes) + 2
    return dict(name="demo: " + name, tempo=tempo, master_gain_db=-3,
                tracks=[dict(name=name, instrument="yinse:" + spec, clips=[dict(start=0, length=end, notes=notes)])],
                master_effects=[{"type": "reverb", "mix": 0.18}, {"type": "limiter", "ceiling_db": -1.0}])


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        p = os.path.join(ROOT, "instruments", spec, "demo.muser.json")
        json.dump(project(spec), open(p, "w"), ensure_ascii=False, indent=1); open(p, "a").write("\n")
        out = os.path.join(tempfile.gettempdir(), spec.replace("/", "_") + ".wav")
        r = subprocess.run(["muser", "render", p, "-o", out], env=dict(os.environ, MUSER_YINSE_PATH=ROOT), capture_output=True, text=True)
        print("%-40s %s" % (spec, "ok" if r.returncode == 0 else "FAILED: " + (r.stdout + r.stderr)[-300:]), flush=True)
