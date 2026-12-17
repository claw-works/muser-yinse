"""The racks of the library: instruments/rack/cloudbeer/<name>/. 库里的机架。

    uv run python scripts/racks.py && uv run python scripts/index.py

A rack is several devices wired together and played as one instrument (format muser-yinse-rack): instruments, effects, mixers, math on two
sounds, LFOs, followers; cables carry sound from device to device and control signals to knobs. 一台机架 = 几台设备用线连起来，当一件乐器用。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER, DATE = "cloudbeer", "2026-12-14"
SRC = {"title": "Written for muser: devices of this library wired together, no samples", "author": "cloudbeer", "license": "Apache-2.0"}
S = "yinse:synth/cloudbeer/"


def rack(name, zh, desc, rng, macros_doc, level_db=0.0, **body):
    d = os.path.join(ROOT, "instruments", "rack", OWNER, name)
    os.makedirs(d, exist_ok=True)
    p = {"format": "muser-yinse-rack", "version": 1, "name": name, "zh": zh, "description": desc, "range": rng, "level_db": level_db, **body}
    json.dump(p, open(os.path.join(d, name + ".yinse.json"), "w"), ensure_ascii=False, indent=1)
    meta = {"name": name, "owner": OWNER, "zh": zh, "family": "rack", "description": desc, "source": SRC, "macros": macros_doc,
            "made": {"date": DATE, "notes": "Written by hand as a muser-yinse-rack file; levelled so that a phrase at velocity 0.8 sits near -19 LUFS."}}
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False, indent=2)
    print("rack", name)


# 拨一下，铺底就起来一下、换一下颜色：follower 听着拨弦有多响，去推铺底的音量和波表位置
rack("breathing-keys", "会呼吸的键盘", "A pluck over a pad that breathes with it: every plucked note lifts the pad and pushes it along its wavetable for a moment (a follower listens to the pluck); "
     "echo and a hall behind both. Ballads, ambient, film", [36, 96],
     {"space": "more echo and more hall", "breath": "how far a plucked note lifts and colours the pad"},
     macros=[{"name": "space", "value": 0.3}, {"name": "breath", "value": 0.6}],
     devices=[
         {"id": "pluck", "type": "instrument", "instrument": S + "pluck", "transpose": 12},
         {"id": "pad", "type": "instrument", "instrument": S + "evolving-pad", "params": {"position1": -0.1, "level_db": -6}, "gain_db": -2},
         {"id": "ear", "type": "follower", "attack": 0.004, "release": 0.5},
         {"id": "depth", "type": "mix", "gain_db": 0},
         {"id": "echo", "type": "effect", "effect": {"type": "delay", "time_beats": 0.75, "feedback": 0.4, "mix": 0.15}},
         {"id": "hall", "type": "effect", "effect": {"type": "reverb", "size": 0.85, "decay_seconds": 4.0, "mix": 0.2}},
     ],
     cables=[
         {"from": "pluck", "to": "echo"}, {"from": "echo", "to": "hall"}, {"from": "pad", "to": "hall"}, {"from": "hall", "to": "out"},
         # 拨弦先过一个音量旋钮（breath 管它），再给 follower 听；follower 推铺底
         {"from": "pluck", "to": "depth"}, {"from": "depth", "to": "ear"},
         {"from": "breath", "to": "depth.gain_db", "amount": 12}, {"from": "ear", "to": "pad.position1", "amount": 0.8}, {"from": "ear", "to": "pad.level_db", "amount": 9},
         {"from": "space", "to": "echo.mix", "amount": 0.4}, {"from": "space", "to": "hall.mix", "amount": 0.4},
     ])

# 中央 C 以下是贝斯、以上是主音，各走各的效果
rack("split-stage", "左手贝斯右手主音", "Two instruments on one keyboard: below middle C a reese bass through overdrive, from middle C up a sync lead through an echo; "
     "one LFO slowly opens and closes both. For playing a whole part with two hands", [24, 96],
     {"dirt": "how hard the bass is driven", "echo": "how much echo on the lead"},
     macros=[{"name": "dirt", "value": 0.3}, {"name": "echo", "value": 0.4}],
     devices=[
         {"id": "bass", "type": "instrument", "instrument": S + "reese-bass", "keys": [0, 59], "params": {"cutoff": 1.0}},
         {"id": "lead", "type": "instrument", "instrument": S + "sync-lead", "keys": [60, 127], "params": {"cutoff": 1.0}, "gain_db": -2},
         {"id": "drive", "type": "effect", "effect": {"type": "distortion", "mode": "distortion", "drive_db": 4, "tone_hz": 5000, "mix": 1.0}},
         {"id": "tape", "type": "effect", "effect": {"type": "delay", "time_beats": 0.5, "feedback": 0.35, "mix": 0.1}},
         {"id": "tide", "type": "lfo", "shape": "triangle", "beats": 8},
     ],
     cables=[
         {"from": "bass", "to": "drive", "gain_db": 12}, {"from": "drive", "to": "out", "gain_db": -3}, {"from": "lead", "to": "tape"}, {"from": "tape", "to": "out"},
         {"from": "tide", "to": "bass.cutoff", "amount": 0.5}, {"from": "tide", "to": "lead.cutoff", "amount": 0.4},
         {"from": "dirt", "to": "drive.drive_db", "amount": 36}, {"from": "echo", "to": "tape.mix", "amount": 0.4},
     ])

# 两件乐器相乘：钟和超级锯齿逐个样本乘在一起，旁边留一点原来的锯齿
rack("iron-choir", "铁的合唱", "Two whole instruments multiplied: a supersaw and an FM bell, sample by sample, so every chord rings with the sums and differences of "
     "both; some plain supersaw beside it, a phaser and a hall. Strange, metallic, large", [36, 96],
     {"iron": "more of the multiplied sound, less of the plain saw", "space": "more hall"}, level_db=-12.0,
     macros=[{"name": "iron", "value": 0.6}, {"name": "space", "value": 0.4}],
     devices=[
         {"id": "saw", "type": "instrument", "instrument": S + "supersaw"},
         {"id": "bell", "type": "instrument", "instrument": S + "fm-bell", "transpose": 7},
         {"id": "times", "type": "math", "op": "multiply"},
         {"id": "wet", "type": "mix", "gain_db": 6}, {"id": "dry", "type": "mix", "gain_db": -6},
         {"id": "swirl", "type": "effect", "effect": {"type": "phaser", "rate_hz": 0.2, "depth_octaves": 2.5, "mix": 0.5}},
         {"id": "hall", "type": "effect", "effect": {"type": "reverb", "size": 0.9, "decay_seconds": 5.0, "mix": 0.2}},
     ],
     cables=[
         {"from": "saw", "to": "times.a", "gain_db": 9}, {"from": "bell", "to": "times.b", "gain_db": 9}, {"from": "times", "to": "wet"}, {"from": "saw", "to": "dry"},
         {"from": "wet", "to": "swirl"}, {"from": "dry", "to": "swirl"}, {"from": "swirl", "to": "hall"}, {"from": "hall", "to": "out"},
         {"from": "iron", "to": "wet.gain_db", "amount": 10}, {"from": "iron", "to": "dry.gain_db", "amount": -18}, {"from": "space", "to": "hall.mix", "amount": 0.5},
     ])
