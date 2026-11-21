#!/usr/bin/env python3
"""从 VSCO 2 Community Edition（CC0，https://github.com/sgossner/VSCO-2-CE）的 SFZ 采样库做出 instruments/*/vsco/ 下的全部乐器。

    VSCO_DIR=~/Music/Samples/VSCO-2-CE-1.1.0 python3 scripts/vsco.py            # 全部
    VSCO_DIR=… python3 scripts/vsco.py violin violin-tremolo harp                # 只做这几件
    VSCO_DIR=… python3 scripts/vsco.py --list

要 muser（`MUSER=` 指定可执行文件，默认 PATH 里的）、ffmpeg、numpy、scipy。中间的录音（带上了音量的单音，立体声）写在 `local/vsco/`
（不进仓库），做完一件就删；`KEEP=1` 留着（全留下有好几个 GB），可以自己再跑 `muser yinse compare`、对着听。
做法和为什么这么做见 docs/refining.zh-CN.md。

不是让采样器把库弹一遍再量，而是直接读 SFZ、拿采样文件：
- 每个音高、每个力度层取第一个轮换的采样；
- 采样在库里的音量（`volume`）和力度的平方（采样器默认的力度响应）都算进去——拖长音的乐器每个采样在它那一层的
  下沿、上沿各记一次，各个力度上和采样器放出来的一样响；
- 保留立体声（两支话筒各量各的）；
- 按奏法选提取的方式：长音 `--held`，合奏 `--ensemble`，跳弓 `--strokes`，震音 `--tremolo`，拨弦和敲击是普通的提取，打击乐 `--kit`。
"""
import collections, json, os, re, shutil, subprocess, sys
import numpy as np
import scipy.io.wavfile as wav

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VSCO = os.path.expanduser(os.environ.get("VSCO_DIR", "~/Music/Samples/VSCO-2-CE-1.1.0")).rstrip("/") + "/"
MUSER = os.environ.get("MUSER", "muser")
WORK = ROOT + "/local/vsco/"
OUT = ROOT + "/instruments/"
NOTE = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
SOURCE = {"url": "https://github.com/sgossner/VSCO-2-CE", "author": "Versilian Studios (Sam Gossner and contributors)", "license": "CC0-1.0"}
LEVELS = "Levels are what the library plays: its per-sample volume and velocity tracking are applied, every sample entered at the bottom and the top of its velocity range."

# (SFZ, 乐器, 英文名, 中文名, 提取的选项)
HELD = [
    ("BassoonSus", "blow/vsco/bassoon", "bassoon", "大管", ()), ("BassoonVib", "blow/vsco/bassoon-vib", "bassoon (vibrato)", "大管（揉音）", ()),
    ("ClarinetSus", "blow/vsco/clarinet", "clarinet", "单簧管", ()), ("FHornSus", "blow/vsco/horn", "French horn", "圆号", ()),
    ("FHornMute", "blow/vsco/horn-mute", "French horn (stopped)", "圆号（阻塞音）", ()),
    ("FluteSusNV", "blow/vsco/flute", "flute (no vibrato)", "长笛（不揉）", ()), ("FluteSusVib", "blow/vsco/flute-vib", "flute (vibrato)", "长笛（揉音）", ()),
    ("FluteExpVib", "blow/vsco/flute-exp", "flute (expressive vibrato)", "长笛（表情揉音）", ()),
    ("OboeSusNV", "blow/vsco/oboe", "oboe (no vibrato)", "双簧管（不揉）", ()), ("OboeSusVib", "blow/vsco/oboe-vib", "oboe (vibrato)", "双簧管（揉音）", ()),
    ("PiccoloSus", "blow/vsco/piccolo", "piccolo", "短笛", ()),
    ("TromboneSus", "blow/vsco/trombone", "trombone", "长号", ()), ("TromboneVib", "blow/vsco/trombone-vib", "trombone (vibrato)", "长号（揉音）", ()),
    ("TrumpetSus", "blow/vsco/trumpet", "trumpet", "小号", ()), ("TrumpetSusVib", "blow/vsco/trumpet-vib", "trumpet (vibrato)", "小号（揉音）", ()),
    ("TrumpetHarmonMuteSus", "blow/vsco/trumpet-harmon", "trumpet (harmon mute)", "小号（哈蒙弱音器）", ()),
    ("TrumpetStraightMuteSus", "blow/vsco/trumpet-straight", "trumpet (straight mute)", "小号（直式弱音器）", ()),
    ("TubaSus", "blow/vsco/tuba", "tuba", "大号", ()),
    ("OrganLoud", "blow/vsco/organ-loud", "organ (loud)", "管风琴（强）", ("--poly",)), ("OrganQuiet", "blow/vsco/organ-quiet", "organ (quiet)", "管风琴（弱）", ("--poly",)),
    ("OrganLoudPedal", "blow/vsco/organ-loud-pedal", "organ pedal (loud)", "管风琴脚键盘（强）", ("--poly",)),
    ("OrganQuietPedal", "blow/vsco/organ-quiet-pedal", "organ pedal (quiet)", "管风琴脚键盘（弱）", ("--poly",)),
    ("SViolinVib", "bow/vsco/violin", "solo violin (vibrato)", "独奏小提琴（揉弦）", ("--poly",)),
    ("ContrabassSusNV", "bow/vsco/contrabass", "solo contrabass (no vibrato)", "独奏低音提琴（不揉）", ("--poly",)),
    ("ContrabassSusVB", "bow/vsco/contrabass-vib", "solo contrabass (vibrato)", "独奏低音提琴（揉弦）", ("--poly",)),
    ("ViolinEnsSusVib", "bow/vsco/violins", "violin section", "小提琴组", ("--ensemble", "4")),
    ("ViolaEnsSusVib", "bow/vsco/violas", "viola section", "中提琴组", ("--ensemble", "4")),
    ("CelloEnsSusVib", "bow/vsco/cellos", "cello section", "大提琴组", ("--ensemble", "4")),
]
TREMOLO = [
    ("SViolinTrem", "bow/vsco/violin-tremolo", "solo violin, tremolo", "独奏小提琴震音", ("--poly", "--tremolo")),
    ("ViolinEnsTrem", "bow/vsco/violins-tremolo", "violin section, tremolo", "小提琴组震音", ("--ensemble", "4", "--tremolo")),
    ("ViolaEnsTrem", "bow/vsco/violas-tremolo", "viola section, tremolo", "中提琴组震音", ("--ensemble", "4", "--tremolo")),
    ("CelloEnsTrem", "bow/vsco/cellos-tremolo", "cello section, tremolo", "大提琴组震音", ("--ensemble", "4", "--tremolo")),
    ("ContrabassTrem", "bow/vsco/contrabass-tremolo", "solo contrabass, tremolo", "独奏低音提琴震音", ("--poly", "--tremolo")),
]
# (长音的 SFZ, 跳弓的 SFZ, …)
STROKES = [
    ("SViolinVib", "SViolinSpic", "bow/vsco/violin-spiccato", "solo violin, spiccato", "独奏小提琴跳弓", ("--poly",)),
    ("ViolinEnsSusVib", "ViolinEnsSpic", "bow/vsco/violins-spiccato", "violin section, spiccato", "小提琴组跳弓", ("--ensemble", "4")),
    ("ViolaEnsSusVib", "ViolaEnsSpic", "bow/vsco/violas-spiccato", "viola section, spiccato", "中提琴组跳弓", ("--ensemble", "4")),
    ("CelloEnsSusVib", "CelloEnsSpic", "bow/vsco/cellos-spiccato", "cello section, spiccato", "大提琴组跳弓", ("--ensemble", "4")),
    ("ContrabassSusNV", "ContrabassSpic", "bow/vsco/contrabass-spiccato", "solo contrabass, spiccato", "独奏低音提琴跳弓", ("--poly",)),
]
MODAL = [
    ("Harp", "pluck/vsco/harp", "harp", "竖琴"), ("SViolinPizz", "pluck/vsco/violin-pizz", "solo violin, pizzicato", "独奏小提琴拨弦"),
    ("ViolinEnsPizz", "pluck/vsco/violins-pizz", "violin section, pizzicato", "小提琴组拨弦"), ("ViolaEnsPizz", "pluck/vsco/violas-pizz", "viola section, pizzicato", "中提琴组拨弦"),
    ("CelloEnsPizz", "pluck/vsco/cellos-pizz", "cello section, pizzicato", "大提琴组拨弦"), ("ContrabassPizz", "pluck/vsco/contrabass-pizz", "solo contrabass, pizzicato", "独奏低音提琴拨弦"),
    ("Glockenspiel", "strike/vsco/glockenspiel", "glockenspiel", "钟琴"), ("Marimba", "strike/vsco/marimba", "marimba", "马林巴"),
    ("Xylophone", "strike/vsco/xylophone", "xylophone", "木琴"), ("TubularBells", "strike/vsco/tubular-bells", "tubular bells", "管钟"), ("Timpani", "strike/vsco/timpani", "timpani", "定音鼓"),
]
# 打击乐里是"一下"的那些（滚奏、摇、刮、渐强、弓拉的不做）：键 → (件名, 中文)
KIT = {36: ("bass_drum", "大鼓"), 37: ("snare_taps", "小军鼓轻点"), 38: ("snare", "小军鼓"), 40: ("snare_off", "小军鼓（松开响弦）"), 46: ("gong", "大锣"), 49: ("crash", "对镲"),
       51: ("sus_cymbal", "吊镲（槌）"), 54: ("tambourine", "铃鼓"), 56: ("cowbell", "牛铃"), 59: ("sus_cymbal_stick", "吊镲（鼓棒）"), 60: ("quinto_tap", "高音康加轻拍"),
       61: ("quinto", "高音康加"), 62: ("conga_tap", "康加轻拍"), 63: ("conga", "康加"), 64: ("tumba_tap", "低音康加轻拍"), 65: ("tumba", "低音康加"), 67: ("anvil", "铁砧"),
       68: ("brake_drum", "刹车鼓"), 72: ("guiro", "刮瓜"), 75: ("claves", "响棒"), 76: ("log_drum_high", "木鼓（高）"), 77: ("log_drum_low", "木鼓（低）"),
       78: ("triangle_small_muted", "小三角铁（捂住）"), 79: ("triangle_small", "小三角铁"), 80: ("triangle_large_muted", "大三角铁（捂住）"), 81: ("triangle_large", "大三角铁"),
       82: ("sleigh_bells", "雪橇铃"), 83: ("bell_tree_1", "音树 1"), 84: ("bell_tree_2", "音树 2"), 85: ("bell_tree_3", "音树 3"), 86: ("bell_tree_4", "音树 4"), 94: ("vibra_ring", "振铃")}


def parse(name):
    """一个 SFZ → region 列表（带上 control / global / group 里继承下来的 opcode），`_path` 是采样文件。"""
    text = re.sub(r"//[^\n]*", "", open(VSCO + name, errors="ignore").read())
    ctx, out, cur = {"control": {}, "global": {}, "group": {}}, [], None
    for t in re.split(r"(<\w+>)", text):
        m = re.fullmatch(r"<(\w+)>", t)
        if m:
            cur = m[1]
            if cur == "group":
                ctx["group"] = {}
            continue
        if cur is None:
            continue
        ops = dict((k, v.strip()) for k, v in re.findall(r"(\w+)=((?:(?!\s+\w+=).)*)", t.replace("\n", " ").replace("\r", " ")))
        if cur == "region":
            r = {**ctx["global"], **ctx["group"], **ops}
            r["_path"] = os.path.normpath(VSCO + (ctx["control"].get("default_path", "") + r["sample"]).replace("\\", "/"))
            out.append(r)
        elif cur in ctx:
            ctx[cur].update(ops)
    return out


def key(v):
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    m = re.fullmatch(r"([a-gA-G])([#b]?)(-?\d)", v)
    return NOTE[m[1].lower()] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


def layers(sfz, edges):
    """每个音高的各个力度层：(键, 力度 0…1, 增益 dB, 采样)。`edges`：每个采样在它那一层的下沿、上沿各记一次（不然只记正中间）。"""
    by = collections.OrderedDict()
    for r in parse(sfz + ".sfz"):
        if int(r.get("seq_position", 1)) != 1:  # 轮换的采样只要第一个
            continue
        k = key(r.get("pitch_keycenter", r.get("key", r.get("lokey", "60"))))
        by.setdefault(k, collections.OrderedDict()).setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    out = []
    for k, ls in sorted(by.items()):
        split = {v: r for v, r in ls.items() if v != (0, 127)} or ls  # 既有整段 0–127 的又有分层的：分层的优先
        seen = {}
        for (lo, hi), r in sorted(split.items(), key=lambda x: (x[0][1], x[0][0])):  # 重叠的层（0–41 和 0–62）上沿一样的留一个
            seen.setdefault(hi, (lo, hi, r))
        for lo, hi, r in seen.values():
            for at in ((max(lo, 13) / 127, hi / 127) if edges else ((lo + hi) / 2 / 127,)):
                at = round(at, 2)
                out.append((k, at, float(r.get("volume", 0)) + 40 * np.log10(at), r["_path"]))  # 库里的音量 + 力度的平方
    return out


def load(path):
    tmp = WORK + ".x.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", "48000", "-c:a", "pcm_f32le", tmp], check=True, stderr=subprocess.DEVNULL)
    x = wav.read(tmp)[1].astype(float)
    os.remove(tmp)
    return np.stack([x, x], 1) if x.ndim == 1 else x[:, :2]


def notes(folder, sfz, edges=False):
    """把一个 SFZ 的采样写成 `<键>_v<力度>.wav`（立体声，带上库里的音量），返回个数。"""
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    n = 0
    for k, at, gain, path in layers(sfz, edges):
        x = load(path) * 10 ** (gain / 20)
        if len(x) < 48000:  # 很短的拨弦：补静音到一秒
            x = np.concatenate([x, np.zeros((48000 - len(x), 2))])
        wav.write(f"{folder}/{k}_v{at:.2f}.wav", 48000, x.astype(np.float32))
        n += 1
    return n


def muser(*args):
    r = subprocess.run([MUSER, "yinse", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"muser yinse {' '.join(args[:3])} …: {(r.stdout + r.stderr).strip()[-400:]}")
    return r.stdout + r.stderr


def finish(rel, zh, description, title, recordings, command, remarks, folder, kind="table_version", version=1, compare=None):
    """对着录音比一遍（`compare` 给了就用给的），写 meta.json。"""
    name = rel.split("/")[-1]
    out = f"{OUT}{rel}/{name}.yinse.json"
    if compare is None:
        compare = float(muser("compare", out, folder).strip().split("\n")[-1].split()[3])
    meta = {"name": name, "owner": "vsco", "zh": zh, "family": rel.split("/")[0], "description": description,
            "source": {"title": f"VSCO 2: Community Edition 1.1.0 ({title})", **SOURCE},
            "extracted": {"muser": muser_version(), "date": __import__("datetime").date.today().isoformat(), "recordings": recordings, "compare_db": compare,
                          kind: version, "command": command, "notes": remarks}}
    open(f"{OUT}{rel}/meta.json", "w").write(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    print(f"{rel}: {recordings} recordings, {compare:.2f} dB, {os.path.getsize(out) // 1024} KB", flush=True)
    if not os.environ.get("KEEP"):
        for d in (folder, folder + "-long"):
            shutil.rmtree(d, ignore_errors=True)


def muser_version():
    return subprocess.run([MUSER, "--version"], capture_output=True, text=True).stdout.split()[-1]


def output(rel):
    os.makedirs(OUT + rel, exist_ok=True)
    return f"{OUT}{rel}/{rel.split('/')[-1]}.yinse.json"


def held(sfz, rel, en, zh, options):
    folder = WORK + rel.split("/")[-1]
    n = notes(folder, sfz, edges=True)
    muser("extract", "--held", folder, "-o", output(rel), "--name", "VSCO 2 CE " + en, *options)
    t = json.load(open(output(rel)))
    how = ("every note is played tremolo, the bow going back and forth about %.0f times a second, uneven as measured" % t["tremolo"]["rate_hz"] if t.get("tremolo")
           else "every note is played by four voices slightly apart in pitch (a section)" if t.get("ensemble")
           else "every note is a new bow stroke; overlapping notes sound together" if rel.startswith("bow") else "plays several notes at once" if "--poly" in options
           else "a solo instrument: overlapping notes are slurred")
    vibrato = (f" Vibrato as measured in the samples by default ({t['vibrato_cents']:g} cents, {t['vibrato_hz']:g} Hz): change it with `vibrato_depth`." if t.get("vibrato_cents")
               else "" if t.get("tremolo") else " Plays straight by default (`vibrato_depth` adds vibrato).")
    finish(rel, zh, f"{en[0].upper() + en[1:]}: sustained notes, {len(t['notes'])} sampled pitches; {how}.{vibrato}", sfz + ".sfz", n,
           "python3 scripts/vsco.py " + rel.split("/")[-1] + "  # muser yinse extract --held " + " ".join(options),
           LEVELS + " Only the first four seconds of each (long) sample are measured.", folder)


def strokes(long_sfz, short_sfz, rel, en, zh, options):
    name = rel.split("/")[-1]
    long_folder, short_folder = WORK + name + "-long", WORK + name
    n, m = notes(long_folder, long_sfz, edges=True), notes(short_folder, short_sfz)
    muser("extract", "--held", long_folder, "-o", output(rel), "--name", "VSCO 2 CE " + en, "--strokes", short_folder, *options)
    t = json.load(open(output(rel)))
    # 音色是长音那一件的：对比的数字也用它的（先做长音那一件）。
    sustained = next(r for s, r, *_ in HELD if s == long_sfz)
    base = json.load(open(f"{OUT}{sustained}/meta.json"))["extracted"]["compare_db"]
    finish(rel, zh, f"{en[0].upper() + en[1:]}: every note is one short bounced stroke ({t['stroke_s'] * 1000:.0f} ms, then it dies away) whatever its written length.",
           f"{short_sfz}.sfz, timbre from {long_sfz}.sfz", n + m, f"python3 scripts/vsco.py {name}  # muser yinse extract --held <long> --strokes <spiccato> " + " ".join(options),
           "The timbre is the sustained samples' (the strokes are too short to measure harmonics from); the attack, the length of a stroke and its decay are measured from the spiccato samples. "
           "The comparison figure is the sustained instrument's: a stroke cannot be compared with a long note.",
           long_folder, compare=base)
    shutil.rmtree(short_folder, ignore_errors=True) if not os.environ.get("KEEP") else None


def modal(sfz, rel, en, zh):
    folder = WORK + rel.split("/")[-1]
    n = notes(folder, sfz)
    muser("extract", folder, "-o", output(rel), "--name", "VSCO 2 CE " + en)
    finish(rel, zh, f"{en[0].upper() + en[1:]}: {n} recordings; notes ring on after they end.", sfz + ".sfz", n, "python3 scripts/vsco.py " + rel.split("/")[-1] + "  # muser yinse extract",
           "Levels are what the library plays at the middle of each velocity layer." + (" The drum's pitch glide and uneven overtones fit the string model poorly." if "timpani" in rel else ""), folder,
           version=2)


def kit():
    rel, folder = "kit/vsco/percussion", WORK + "percussion"
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    by = collections.OrderedDict()
    for r in parse("GM-StylePerc.sfz"):
        k = key(r.get("key", r.get("pitch_keycenter", r.get("lokey", "0"))))
        if k in KIT and int(r.get("seq_position", 1)) == 1:
            by.setdefault(k, collections.OrderedDict()).setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    n = 0
    for k, ls in by.items():
        for (lo, hi), r in ls.items():
            at = round((lo + hi) / 2 / 127, 2) if (lo, hi) != (0, 127) else 0.8
            x = load(r["_path"]) * 10 ** ((float(r.get("volume", 0)) + 40 * np.log10(at)) / 20)
            wav.write(f"{folder}/{k}_{KIT[k][0]}_v{at:.2f}.wav", 48000, x[: 8 * 48000].astype(np.float32))  # 最多留八秒
            n += 1
    json.dump({"name": "VSCO 2 CE percussion", "pieces": {name: {"key": k, "zh": zh} for k, (name, zh) in KIT.items()}}, open(folder + "/kit.json", "w"), ensure_ascii=False, indent=1)
    muser("extract", "--kit", folder, "-o", output(rel), "--name", "VSCO 2 CE percussion")
    finish(rel, "交响打击乐", "Orchestral and Latin percussion: bass drum, snare (snares on and off, taps), gong, crash and suspended cymbals, tambourine, cowbell, congas, anvil, "
           "brake drum, guiro, claves, log drums, triangles, sleigh bells, bell tree, vibra ring. Up to three velocity layers.", "GM-StylePerc.sfz", n, "python3 scripts/vsco.py percussion  # muser yinse extract --kit",
           "Sounds that are not single hits are left out: rolls, shakes, the bass-drum rubs, gong scrape, cymbal crescendos and bowed cymbal, ratchets. "
           "Cymbals and gong ring as long as the samples but are the least close in timbre.", folder, kind="kit_version")


def main():
    jobs = collections.OrderedDict()
    for sfz, rel, en, zh, options in HELD + TREMOLO:
        jobs[rel.split("/")[-1]] = lambda a=(sfz, rel, en, zh, options): held(*a)
    for long_sfz, short_sfz, rel, en, zh, options in STROKES:
        jobs[rel.split("/")[-1]] = lambda a=(long_sfz, short_sfz, rel, en, zh, options): strokes(*a)
    for sfz, rel, en, zh in MODAL:
        jobs[rel.split("/")[-1]] = lambda a=(sfz, rel, en, zh): modal(*a)
    jobs["percussion"] = kit
    wanted = sys.argv[1:]
    if wanted == ["--list"]:
        print("\n".join(jobs))
        return
    unknown = [n for n in wanted if n not in jobs]
    if unknown:
        sys.exit(f"no such instrument: {', '.join(unknown)} (see --list)")
    if not os.path.isdir(VSCO):
        sys.exit(f"VSCO 2 CE not found at {VSCO}: set VSCO_DIR")
    os.makedirs(WORK, exist_ok=True)
    for name in wanted or jobs:
        jobs[name]()
    subprocess.run([sys.executable, ROOT + "/scripts/index.py"], check=True)


if __name__ == "__main__":
    main()
