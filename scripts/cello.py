#!/usr/bin/env python3
"""从 Karoryfer x bigcat cello（CC0）做出独奏大提琴：长音 `bow/karoryfer/cello`、断奏 `bow/karoryfer/cello-staccato`。

    CELLO_DIR=~/Music/Samples/karoryfer-bigcat.cello python3 scripts/cello.py

`MUSER=` 指定 muser 可执行文件；要 ffmpeg、numpy、scipy。做法见 docs/refining.zh-CN.md。

这个库的做法和 VSCO 不一样的地方：
- 采样的名字比实际的音高低一个八度（C1 是 C 弦空弦，65 Hz）：音高加 12。
- 四层力度（p、mp、mf、f）是录音自己的响度（p 到 f 差 15 dB 上下），库里没有另外的音量：留着。
  同一层里各个音高响度不齐的，往这一层的中位数拉一半。
- 长音只用下弓（`_d`）；录的是不揉的长音，揉音另外给（15 音分、5.5 Hz）。
- 采样是单声道的。
- 中间的单音写在 local/cello/（不进仓库），做完就删；`KEEP=1` 留着。
"""
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import scipy.io.wavfile as wavfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser(os.environ.get("CELLO_DIR", "~/Music/Samples/karoryfer-bigcat.cello"))
M = os.environ.get("MUSER", "muser")
WORK = ROOT + "/local/cello/"
OUT = ROOT + "/instruments/bow/karoryfer/"
AT = {"p": 0.3, "mp": 0.5, "mf": 0.7, "f": 0.95}
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SOURCE = {"title": "Karoryfer x bigcat cello (SFZ)", "url": "https://github.com/sfzinstruments/karoryfer-bigcat.cello",
          "author": "Karoryfer Samples / bigcat instruments (cello: Kamila Borowiak)", "license": "CC0-1.0"}


def pitch(name):
    m = re.match(r"([A-G])([#b]?)(-?\d)$", name)
    return 12 * (int(m[3]) + 1) + NAMES[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4").astype(float)


def notes(folder, pattern, steady):
    """把一种奏法的采样写成单音：`steady` 是量响度用的那一段（秒，从出声算起）。"""
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    found = []
    for f in sorted(glob.glob(SRC + "/Samples/" + pattern)):
        m = re.match(r"([A-G][#b]?-?\d)_(p|mp|mf|f)_", os.path.basename(f))
        x = load(f)
        on = int(np.argmax(np.abs(x) > 0.05 * np.abs(x).max()))
        part = x[on + int(steady[0] * 48000):on + int(steady[1] * 48000)]
        found.append((pitch(m[1]), m[2], x, float(np.sqrt(np.mean(part * part)))))
    for dyn in AT:
        layer = [n for n in found if n[1] == dyn]
        middle = float(np.median([n[3] for n in layer]))
        for p, _, x, level in layer:
            y = x * (middle / level) ** 0.5
            if len(y) < 48000:
                y = np.concatenate([y, np.zeros(48000 - len(y))])
            wavfile.write(f"{folder}/{p}_v{AT[dyn]:.2f}.wav", 48000, y.astype("f4"))
    return len(found)


def muser(*args):
    r = subprocess.run([M, *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"muser {' '.join(args[:3])} failed: {r.stderr[-400:]}")
    return r.stdout


def finish(name, zh, description, count, command, remarks, folder, compare=None):
    out = f"{OUT}{name}/{name}.yinse.json"
    if compare is None:
        compare = float(muser("yinse", "compare", out, folder).strip().split("\n")[-1].split()[3])
    meta = {"name": name, "owner": "karoryfer", "zh": zh, "family": "bow", "description": description, "source": SOURCE,
            "extracted": {"muser": muser("--version").split()[-1], "date": datetime.date.today().isoformat(), "recordings": count, "compare_db": round(compare, 2),
                          "table_version": 1, "command": command, "notes": remarks}}
    open(f"{OUT}{name}/meta.json", "w").write(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    print(f"bow/karoryfer/{name}: {count} recordings, {compare:.2f} dB, {os.path.getsize(out) // 1024} KB")
    return compare


def main():
    if not os.path.isdir(SRC + "/Samples/sus"):
        sys.exit(f"{SRC}: no Samples/sus here; set CELLO_DIR to the Karoryfer x bigcat cello folder")
    common = ("The layers keep the recordings' own loudness (about 15 dB from p to f); within a layer half of each pitch's deviation from the layer's median is kept. "
              "The samples are named an octave below what they sound (C1 is the open C string, 65 Hz): the instrument plays at sounding pitch. Mono recordings. ")
    long = WORK + "cello"
    count = notes(long, "sus/*_d.wav", (0.5, 2.5))
    os.makedirs(OUT + "cello", exist_ok=True)
    muser("yinse", "extract", "--held", long, "-o", OUT + "cello/cello.yinse.json", "--name", "Karoryfer x bigcat cello", "--vibrato", "15,5.5,0.3", "--poly")
    base = finish("cello", "大提琴",
                  "Cello, bowed long notes at four dynamics (p, mp, mf, f) every minor third from C2 to C6, down-bows. Every note is a new bow stroke "
                  "(overlapping notes sound together, as double stops); vibrato by default (`vibrato_depth`).",
                  count, "CELLO_DIR=<Karoryfer x bigcat cello> python3 scripts/cello.py",
                  common + "The long notes were recorded without vibrato; the default vibrato (15 cents, 5.5 Hz) is a choice, and it moves all harmonics together "
                  "(a real cello's body resonances stay put). Up-bows and the scripted marcato are not extracted; staccato is bow/karoryfer/cello-staccato, "
                  "pizzicato is pluck/karoryfer/cello-pizz.", long)
    short = WORK + "cello-staccato"
    strokes = notes(short, "staccato/*_1.wav", (0.02, 0.2))
    os.makedirs(OUT + "cello-staccato", exist_ok=True)
    muser("yinse", "extract", "--held", long, "--strokes", short, "-o", OUT + "cello-staccato/cello-staccato.yinse.json", "--name", "Karoryfer x bigcat cello, staccato",
          "--vibrato", "0,5.5,0.3", "--poly")
    finish("cello-staccato", "大提琴（断奏）", "Cello, staccato: every note is one short bow stroke, whatever its written length.", strokes,
           "CELLO_DIR=<Karoryfer x bigcat cello> python3 scripts/cello.py",
           common + "The timbre is the sustained samples' (a stroke is too short to measure harmonics from); the attack, the length of a stroke and its decay "
           "are measured from the first round robin of the staccato samples. The comparison figure is the sustained instrument's.", long, compare=base)
    if not os.environ.get("KEEP"):
        shutil.rmtree(WORK, ignore_errors=True)
    subprocess.run([sys.executable, ROOT + "/scripts/index.py"], check=True)


if __name__ == "__main__":
    main()
