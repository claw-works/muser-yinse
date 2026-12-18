"""The drum machines of the library: instruments/drum/cloudbeer/<name>/. 库里的鼓机。

    uv run python scripts/drums.py && uv run python scripts/index.py

A drum machine is a file of recipes (format muser-yinse-drum): every piece is a few decaying tones, a handful of pulse oscillators through band-pass
filters (the metal of hats and cymbals) and filtered noise. No samples. The numbers were measured from recordings of the machines and are written
down in local/notes/. 一台鼓机 = 每个鼓件一小段合成的配方，没有采样；数是照录音量出来的。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER, DATE = "cloudbeer", "2026-12-16"


def machine(name, zh, desc, basis, pieces, level_db=0.0, measured=True, source=None):
    d = os.path.join(ROOT, "instruments", "drum", OWNER, name)
    os.makedirs(d, exist_ok=True)
    p = {"format": "muser-yinse-drum", "version": 1, "name": name, "zh": zh, "description": desc, "level_db": level_db, "pieces": pieces}
    json.dump(p, open(os.path.join(d, name + ".yinse.json"), "w"), ensure_ascii=False, indent=1)
    meta = {"name": name, "owner": OWNER, "zh": zh, "family": "drum", "description": desc,
            "source": source or {"title": "Written for muser: synthesis recipes, no samples", "author": "cloudbeer", "license": "Apache-2.0"},
            "measured": measured, "basis": basis, "made": {"date": DATE, "notes": "Each piece: tones, pulse oscillators through band-passes, filtered noise; numbers fitted to measurements."}}
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False, indent=2)
    print("drum", name, len(pieces), "pieces")


# —— 606 ——
# 六个脉冲振荡器的频率：从开镲、吊镲的录音里量的（每个都找到 7–18 条谐波线，三段录音里差不到 0.3 Hz）。
# 低次只有奇数谐波、高次奇偶都有：占空比离一半差一点。
M606 = [387.3, 476.3, 600.1, 691.4, 790.0, 1258.2]
# 占空比：参考里高处的线（第 5–18 次谐波）奇数的强、偶数的弱（偶 / 奇的能量 0.1–0.6），照这个算出来离一半差 1%–2%。
# 头一版写的 0.47 差了 3%：到第十几次谐波正好翻过来，偶数的反而强——听起来像高了一截、发"当"。
# 抖和沙：参考的镲有三成的能量不在谐波线上（开镲 −5 dB、闭镲 −12 dB），线之间的底比最强的线低 31 dB 上下。
# 振荡器不抖的话是纯的线谱（底低 80 dB）——听着单薄、发亮、像钟。抖千分之十一，底和"线之间的能量"就都对上了。
metal = lambda bands, hp=5200, level=1.0, lp=17000, hiss=0.15: {"hz": M606, "duty": 0.485, "bands": bands, "highpass": hp, "lowpass": lp, "level": level,
                                                               "jitter": 0.011, "hiss": hiss, "hiss_hz": 20000}
machine("606", "606 鼓机", "After the TR-606 (1981): thin, crisp, a little toy-like - the short kick, the snappy snare, the hats made of six pulse oscillators; "
        "acid, electro, synth-pop, anything that wants a light machine under it. Seven pieces, each tunable",
        "Measured from the 'Drum Machines - 606' instrument of the Kontakt factory library (single hits rendered key by key): the six oscillator frequencies of the "
        "hats and the cymbal from their spectral lines, the pitch and decay of kick, snare and toms, the decay of every band. Compared piece by piece; "
        "the comparison and what still differs are in local/notes/.",
        [
            {"name": "kick", "zh": "底鼓", "keys": [36, 35], "level_db": 2.0, "velocity": 0.6,
             "tones": [{"hz": 58.5, "bend": 0.0, "decay": 0.27, "level": 1.0}, {"hz": 127, "decay": 0.045, "level": 0.4}]},
            {"name": "snare", "zh": "军鼓", "keys": [38, 40], "velocity": 0.7,
             "tones": [{"hz": 197, "bend": 8.5, "bend_s": 0.013, "decay": 0.15, "level": 1.0}],
             "noise": [{"filter": "bandpass", "hz": 3200, "q": 0.6, "decay": 0.19, "level": 2.8}]},
            {"name": "tom_low", "zh": "低通鼓", "keys": [45, 41, 43], "velocity": 0.6,
             "tones": [{"hz": 131, "bend": 4.2, "bend_s": 0.045, "decay": 0.36, "level": 1.0}, {"hz": 262, "bend": 4.2, "bend_s": 0.045, "decay": 0.3, "level": 0.04}, {"hz": 393, "bend": 4.2, "bend_s": 0.045, "decay": 0.25, "level": 0.03}]},
            {"name": "tom_high", "zh": "高通鼓", "keys": [50, 47, 48], "velocity": 0.6,
             "tones": [{"hz": 188, "bend": 0.0, "decay": 0.26, "level": 1.0}, {"hz": 376, "decay": 0.22, "level": 0.07}, {"hz": 564, "decay": 0.18, "level": 0.05}]},
            {"name": "hat", "zh": "闭镲", "keys": [42, 44], "choke": "hat", "velocity": 0.7, "level_db": 9.0,
             "metal": metal([{"filter": "highpass", "hz": 5900, "q": 1.4, "decay": 0.115, "level": 1.0}], hp=5900)},
            # 开镲：6.8 kHz 的带通托住金属声，敲下去时 6.94 kHz 还有一小段更窄的共鸣。高处另留一路沙声。
            # 单独敲在 565 ms 开始收，140 ms 淡完；踩闭镲仍由 choke 立刻掐住。
            {"name": "open_hat", "zh": "开镲", "keys": [46], "choke": "hat", "gate": 0.565, "gate_release": 0.14,
             "velocity": 0.7, "level_db": 8.0,
             "metal": {"hz": M606, "duties": [0.495, 0.497, 0.474, 0.479, 0.486, 0.467],
                       "bands": [{"filter": "bandpass", "hz": 6820, "q": 3.9, "decay": 0.41, "decay2": 3.74, "mix2": 0.84, "level": 1.0},
                                 {"filter": "highpass", "hz": 12750, "q": 2.65, "order": 2, "decay": 0.41, "decay2": 3.74, "mix2": 0.84, "level": 0.266},
                                 {"filter": "bandpass", "hz": 6940, "q": 10.9, "decay": 0.335, "level": 1.22}],
                       "highpass": 6870, "lowpass": 21500, "level": 1.58, "jitter": 0.0247, "hiss": 0.272, "hiss_hz": 20000}},
            {"name": "cymbal", "zh": "吊镲", "keys": [49, 51, 57], "velocity": 0.7, "level_db": 7.0,
             # 两路：头上那一下只有 5 kHz 以上（切得陡，落得快）；尾巴另走一路，从 4.5 kHz 起慢慢往下带一点中频，拖两秒。
             # 头一版两路用同一个包络，中频在头上就响——那一声"当"。
             "metal": metal([{"filter": "highpass", "hz": 5200, "q": 1.2, "order": 2, "decay": 0.14, "level": 1.0},
                             {"filter": "highpass", "hz": 6000, "q": 0.6, "decay": 2.2, "level": 0.24}], hp=1500, lp=12000, hiss=0.2),
             # 参考的吊镲从 500 Hz 起有一层平的底（比最强的线低 35–45 dB），不走镲的高通：一点点宽的噪声，跟着尾巴落
             "noise": [{"filter": "highpass", "hz": 700, "q": 0.7, "decay": 1.8, "level": 0.008}]},
        ], level_db=6.0)


# —— 808 ——
# 参考：Michael Fischer 1994 年从一台 TR-808（序列号 103852）上直接录的那套采样（116 个，旋钮位置写在文件名里），旋钮都在中间的那些。
# 录音只用来量，不进库。量法和对照在 local/notes/808-鼓机.md。搭法起初照 io-808（Vincent Riemer，MIT），数都换成了量出来的。
# 六个脉冲振荡器（从吊镲、开镲的谱线里找的）；牛铃用的就是其中 558.5 和 823.8 两个。第一个是方波，另外五个占空比偏 3.5%（它们高处的线偶数次强）。
B808 = [346.9, 486.5, 558.5, 630.6, 823.8, 852.0]
D808 = [0.5, 0.465, 0.465, 0.46, 0.46, 0.465]
def m808(bands, hp, lp=0, hiss=0.18, level=1.0):
    return {"hz": B808, "duties": D808, "bands": bands, "highpass": hp, "lowpass": lp, "level": level, "jitter": 0.011, "hiss": hiss, "hiss_hz": 20000}
def tom(hz, decay, start=0.4):   # 通鼓、康加：一个音（起头高一点点），带一点二次泛音和很轻的一层噪声
    # 参考的通鼓不是纯正弦：基音上面每半个倍频程都有 −30 dB 上下的东西（二到五次泛音）
    return {"tones": [{"hz": hz, "bend": start, "bend_s": 0.02, "decay": decay, "level": 1.0}] + [{"hz": k * hz, "decay": decay * 0.7, "level": lv} for k, lv in ((2, 0.04), (3, 0.035), (4, 0.03), (5, 0.022))],
            "noise": [{"filter": "lowpass", "hz": 700, "q": 0.7, "decay": decay * 0.6, "level": 0.05}]}
# 各件的音量：参考那套是每件的音量旋钮都拧到头录的（每个文件的峰值差不多一样高）。头一版我没管各件之间的比例，军鼓最响、底鼓和通鼓低 5–8 dB、
# 镲低十几 dB。现在照"旋钮都到头"来：鼓（底鼓、军鼓、通鼓、康加、拍手、边击）峰值一样高；镲、牛铃、响棒、沙锤比它们低 4 dB（自己定的，不然镲太抢）。
LEVEL808 = {"kick": 4.3, "snare": -3.5, "rim": 3.3, "clap": 12.3, "tom_low": 4.5, "tom_mid": 4.5, "tom_high": 4.5, "conga_low": 4.2, "conga_mute": 4.3, "conga_high": 4.2,
            "hat": 13.0, "open_hat": 17.5, "crash": 17.0, "cowbell": 4.2, "clave": 0.6, "maracas": -0.4}
LEVEL808_ALL = 0.3
KIT808 = {}
def levelled(pieces):
    for p in pieces:
        p["level_db"] = LEVEL808[p["name"]]
        KIT808[p["name"]] = p
    return pieces
machine("808", "808 鼓机", "After the TR-808 (1980): the long low kick, the snare of two tones and a hiss, hats and cymbal from six pulse oscillators, the cowbell, the clap; "
        "hip-hop, trap, electro, R&B, house. Sixteen pieces, each tunable; knobs of the machine at their middle",
        "Measured from Michael Fischer's 1994 sample set, recorded directly from a TR-808 (serial no. 103852), the files with the knobs at their middle: "
        "the six oscillator frequencies of hats, cymbal and cowbell from their spectral lines, pitch and decay of every drum, the spectrum and the level over time "
        "of every piece. Compared piece by piece; what still differs is in local/notes/. The structure started from io-808 by Vincent Riemer (MIT).",
        levelled([
            {"name": "kick", "zh": "底鼓", "keys": [36, 35], "level_db": 3.0, "velocity": 0.6,
             "tones": [{"hz": 50, "bend": 3.4, "bend_s": 0.035, "decay": 1.4, "level": 1.0}]},
            {"name": "snare", "zh": "军鼓", "keys": [38, 40], "velocity": 0.7,
             "tones": [{"hz": 172, "bend": 1.0, "bend_s": 0.003, "decay": 0.2, "level": 1.0}, {"hz": 339, "decay": 0.15, "level": 0.15}],
             "noise": [{"filter": "bandpass", "hz": 3800, "q": 0.7, "decay": 0.2, "level": 2.4}]},
            {"name": "rim", "zh": "边击", "keys": [37], "velocity": 0.6,
             "tones": [{"hz": 477, "decay": 0.025, "level": 1.0}, {"hz": 924, "decay": 0.02, "level": 0.32}, {"hz": 1271, "decay": 0.02, "level": 0.12}, {"hz": 1714, "decay": 0.02, "level": 0.45},
                       {"hz": 2160, "decay": 0.018, "level": 0.18}, {"hz": 2978, "decay": 0.015, "level": 0.1}],
             "noise": [{"filter": "bandpass", "hz": 1500, "q": 0.3, "decay": 0.008, "level": 1.2}]},
            {"name": "clap", "zh": "拍手", "keys": [39], "velocity": 0.7,
             "noise": [{"filter": "bandpass", "hz": 1000, "q": 1.5, "decay": 0.16, "decay2": 1.3, "mix2": 0.08, "level": 1.6, "bursts": 3, "burst_ms": 12}]},
            {"name": "tom_low", "zh": "低通鼓", "keys": [45, 41, 43], "velocity": 0.6, **tom(89, 0.6)},
            {"name": "tom_mid", "zh": "中通鼓", "keys": [47, 48], "velocity": 0.6, **tom(136, 0.4)},
            {"name": "tom_high", "zh": "高通鼓", "keys": [50], "velocity": 0.6, **tom(190, 0.3)},
            {"name": "conga_low", "zh": "低康加", "keys": [64], "velocity": 0.6, "tones": [{"hz": 201, "decay": 0.53, "level": 1.0}]},
            {"name": "conga_mute", "zh": "中康加", "keys": [62], "velocity": 0.6, "tones": [{"hz": 281, "decay": 0.27, "level": 1.0}]},
            {"name": "conga_high", "zh": "高康加", "keys": [63], "velocity": 0.6, "tones": [{"hz": 413, "decay": 0.24, "level": 1.0}]},
            {"name": "hat", "zh": "闭镲", "keys": [42, 44], "choke": "hat", "velocity": 0.7, "level_db": 8.0,
             # 头 30 毫秒里参考有三四成的能量挤在 6.5–7 kHz（一个窄的共鸣），不是平着铺开的：一路底（高通）加一路 6.8 kHz 上下的窄带通
             "metal": m808([{"filter": "highpass", "hz": 7200, "q": 1.0, "order": 2, "level": 1.0, "decay": 0.125},
                            {"filter": "bandpass", "hz": 6800, "q": 8, "level": 1.5, "decay": 0.125}], 4500)},
            {"name": "open_hat", "zh": "开镲", "keys": [46], "choke": "hat", "gate": 0.36, "velocity": 0.7, "level_db": 7.0,
             "metal": m808([{"filter": "highpass", "hz": 7200, "q": 1.0, "order": 2, "level": 1.0, "decay": 0.2, "decay2": 1.9, "mix2": 0.8},
                            {"filter": "bandpass", "hz": 6700, "q": 12, "level": 3.6, "decay": 0.2, "decay2": 1.9, "mix2": 0.8},
                            {"filter": "highpass", "hz": 10000, "q": 0.8, "order": 2, "level": 0.2, "decay": 0.2, "decay2": 1.9, "mix2": 0.8},
                            {"filter": "bandpass", "hz": 8500, "q": 8, "level": -1.6, "decay": 0.2, "decay2": 1.9, "mix2": 0.8}], 4500)},
            {"name": "crash", "zh": "吊镲", "keys": [49, 51, 57], "velocity": 0.7, "level_db": 6.0,
             "metal": m808([{"filter": "highpass", "hz": 6000, "q": 1.0, "order": 2, "level": 1.0, "decay": 0.22, "decay2": 2.6, "mix2": 0.3},
                            {"filter": "bandpass", "hz": 6800, "q": 14, "level": 2.0, "decay": 0.22, "decay2": 2.6, "mix2": 0.3},
                            {"filter": "highpass", "hz": 2800, "q": 0.7, "decay": 4.0, "level": 0.14}], 1500)},
            {"name": "cowbell", "zh": "牛铃", "keys": [56], "velocity": 0.6, "level_db": 2.0,
             "metal": {"hz": [558.5, 823.8], "duty": 0.5, "bands": [{"filter": "bandpass", "hz": 900, "q": 3.0, "decay": 0.06, "decay2": 0.75, "mix2": 0.2}], "highpass": 0, "level": 1.0}},
            {"name": "clave", "zh": "响棒", "keys": [75], "velocity": 0.6, "tones": [{"hz": 2422, "decay": 0.065, "level": 1.0}]},
            {"name": "maracas", "zh": "沙锤", "keys": [70], "velocity": 0.7, "gate": 0.012, "noise": [{"filter": "highpass", "hz": 7000, "q": 1.0, "decay": 0.12, "level": 0.8}]},
        ]), level_db=LEVEL808_ALL,
        source={"title": "Synthesis recipes written for muser, no samples; the structure after io-808 by Vincent Riemer (https://github.com/vincentriemer/io-808)",
                "author": "cloudbeer; io-808 (c) 2016 Vincent Riemer", "license": "MIT"})


# —— 909（鼓的部分）——
# 参考：oramics/sampled 里的 "TR-909 Detroit"（F9 Audio 的免费包，说明写着真机、过 API 和 Neve 的话放录的；没有明确的许可，只用来量，不进库）。
# 原机的底鼓、军鼓、通鼓、拍手、边击是电路；闭镲、开镲、吊镲、叮叮镲是芯片里的真镲采样——合成不出来，借库里一套真鼓的镲（见下）。
# 中通鼓那套里没有：取高低两个之间。量法和对照在 local/notes/909-鼓机.md。
def tom909(hz, gate, bend=3.6):
    # 参考的通鼓先慢慢落、然后收得快（像被门掐了一下）：一个长的衰减加一个 gate
    t = lambda k, lv, d=0.75: {"hz": k * hz, "bend": bend, "bend_s": 0.03, "decay": d, "level": lv}
    return {"gate": gate, "gate_release": 0.15, "tones": [t(1, 1.0), t(2, 0.2, 0.6), t(3, 0.24, 0.5), t(0.68, 0.3)],
            "noise": [{"filter": "lowpass", "hz": 900, "q": 0.7, "decay": 0.03, "level": 0.2}]}
# 镲：原机是芯片里的真镲采样过一个包络。这里借库里一套真鼓（muldjord 的 rock-kit，是从录音里量出来的分音表）的镲，套上照参考量的衰减和 gate。
# 挑它是因为四件的频谱和参考最像（和 tchimera、acoustic-drums 比过）。
RK = "yinse:kit/muldjord/rock-kit"
borrowed = [
    {"name": "hat", "zh": "闭镲", "keys": [42, 44], "choke": "hat", "velocity": 0.7, "level_db": 4.6, "borrow": {"instrument": RK, "key": 42, "decay": 0.14, "highpass": 500}},
    {"name": "open_hat", "zh": "开镲", "keys": [46], "choke": "hat", "gate": 0.19, "gate_release": 0.05, "velocity": 0.7, "level_db": -0.5, "borrow": {"instrument": RK, "key": 46, "decay": 1.2, "highpass": 500}},
    {"name": "crash", "zh": "吊镲", "keys": [49, 57], "gate": 0.68, "gate_release": 0.12, "velocity": 0.7, "level_db": 2.1, "borrow": {"instrument": RK, "key": 49, "decay": 6.0, "highpass": 900}},
    {"name": "ride", "zh": "叮叮镲", "keys": [51, 53], "velocity": 0.7, "level_db": 4.7, "borrow": {"instrument": RK, "key": 51, "decay": 2.5, "highpass": 1800}},
]
# 各件峰值一样高（和 808 一个规矩）
LEVEL909 = {"kick": 2.1, "snare": -4.0, "rim": -1.7, "clap": 13.2, "tom_low": 3.9, "tom_mid": 3.9, "tom_high": 3.9}
def levelled909(pieces):
    for p in pieces:
        p["level_db"] = LEVEL909[p["name"]]
    return pieces
machine("909", "909 鼓机", "After the TR-909 (1983), the drums: the kick that drops two octaves in a twentieth of a second, the bright snare, toms, clap and rim shot; house, techno, "
        "trance. Eleven pieces. Its hats and cymbals were samples of real cymbals in the machine: here they are the cymbals of a real kit in this library under the 909's envelopes",
        "Measured from the 'TR-909 Detroit' samples (oramics/sampled; a TR-909 recorded through API and Neve preamps, so with their colour): pitch and decay of kick, snare, "
        "toms and rim shot, the spectrum and the level over time of every piece. The mid tom is not in that set: it sits between the two that are. Hats, crash and ride borrow the cymbals of yinse:kit/muldjord/rock-kit "
        "(partials measured from recordings), shaped with the decays and gates measured from the same samples. That kit is CC-BY-4.0 (MuldjordKit by Lars Muldjord, DrumGizmo.org; FreePats version): "
        "music made with this 909's cymbals owes it the credit.",
        levelled909([
            {"name": "kick", "zh": "底鼓", "keys": [36, 35], "velocity": 0.6,
             # 参考的音高头 10 毫秒几乎不动（165 Hz 上下），然后才往下落：另加一个很短的 160 Hz 的音顶住开头
             "tones": [{"hz": 43.5, "bend": 23.0, "bend_s": 0.028, "decay": 0.8, "level": 1.0}, {"hz": 160, "bend": 2.0, "bend_s": 0.02, "decay": 0.045, "level": 0.8}, {"hz": 87, "bend": 25.5, "bend_s": 0.024, "decay": 0.5, "level": 0.07},
                       {"hz": 130.5, "bend": 25.5, "bend_s": 0.024, "decay": 0.5, "level": 0.09},
                       # 起头那一下不是纯正弦：往下滑的那几十毫秒里带着二、三次泛音
                       {"hz": 87, "bend": 25.5, "bend_s": 0.024, "decay": 0.07, "level": 0.4}, {"hz": 130.5, "bend": 25.5, "bend_s": 0.024, "decay": 0.06, "level": 0.15}],
             "noise": [{"filter": "bandpass", "hz": 1500, "q": 0.3, "decay": 0.012, "level": 0.5}]},
            {"name": "snare", "zh": "军鼓", "keys": [38, 40], "gate": 0.11, "gate_release": 0.03, "velocity": 0.7,
             "tones": [{"hz": 182, "bend": 14.5, "bend_s": 0.005, "decay": 0.28, "level": 1.0}, {"hz": 360, "bend": 14.5, "bend_s": 0.005, "decay": 0.2, "level": 0.4}],
             "noise": [{"filter": "bandpass", "hz": 5500, "q": 0.6, "decay": 0.28, "level": 5.0}, {"filter": "bandpass", "hz": 1500, "q": 0.5, "decay": 0.28, "level": 1.2}]},
            {"name": "rim", "zh": "边击", "keys": [37], "velocity": 0.6,
             "tones": [{"hz": 215, "decay": 0.09, "level": 1.0}, {"hz": 170, "decay": 0.09, "level": 0.5}, {"hz": 497, "decay": 0.09, "level": 0.6}, {"hz": 480, "decay": 0.09, "level": 0.4},
                       {"hz": 528, "decay": 0.08, "level": 0.3}, {"hz": 809, "decay": 0.07, "level": 0.2}, {"hz": 1040, "decay": 0.06, "level": 0.15}],
             "noise": [{"filter": "bandpass", "hz": 2500, "q": 0.3, "decay": 0.02, "level": 0.25}]},
            {"name": "clap", "zh": "拍手", "keys": [39], "velocity": 0.7,
             "noise": [{"filter": "bandpass", "hz": 850, "q": 1.0, "decay": 0.1, "decay2": 0.75, "mix2": 0.2, "level": 1.6, "bursts": 3, "burst_ms": 11}]},
            {"name": "tom_low", "zh": "低通鼓", "keys": [45, 41, 43], "velocity": 0.6, **tom909(85, 0.17)},
            {"name": "tom_mid", "zh": "中通鼓", "keys": [47, 48], "velocity": 0.6, **tom909(105, 0.16)},
            {"name": "tom_high", "zh": "高通鼓", "keys": [50], "velocity": 0.6, **tom909(128, 0.15)},
        ]) + borrowed, level_db=-1.5,
        source={"title": "Synthesis recipes written for muser, no samples", "author": "cloudbeer", "license": "Apache-2.0"})
