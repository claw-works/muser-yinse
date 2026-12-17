"""AKWF (Adventure Kid Waveforms) -> wavetables/akwf/<category>/. 把 AKWF 的单周期波形按它的文件夹做成波表。

    git clone --filter=blob:none --sparse --depth 1 https://github.com/KristofferKarlAxelEkstrand/AKWF-FREE.git local/sources/AKWF-FREE
    (cd local/sources/AKWF-FREE && git sparse-checkout set AKWF)
    uv run --with numpy python scripts/akwf.py && uv run python scripts/index.py

AKWF: 4358 one-cycle waveforms of 600 samples by Kristoffer Ekstrand (Adventure Kid), CC0-1.0 (LICENSE.md in that repository).
One folder there = one wavetable here; one file = one frame, kept at its 600 samples (muser resamples a frame when it reads the table).
Inside a table the frames are sorted from dull to bright (centre of the spectrum), so that sweeping the position opens the sound and the
tables can be swapped into instruments that expect that; meta.json lists which file each frame came from. DC is removed and every frame is
brought to the same peak. Stereo files: the left channel.
每个文件夹一张表、每个文件一帧（原样 600 个样本）；表里的帧按从暗到亮排好，meta.json 里记着每帧来自哪个文件。
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "local" / "sources" / "AKWF-FREE" / "AKWF"
OUT = ROOT / "wavetables" / "akwf"
FRAME = 600
# 文件夹 -> (中文名, 说明)。说明照文件夹的名字写；数字的那二十个是作者没分类的。
NAMES = {
    "aguitar": ("木吉他", "acoustic guitar"), "altosax": ("中音萨克斯", "alto saxophone"), "birds": ("鸟叫", "bird calls"), "bitreduced": ("降位", "bit-reduced waves"),
    "bw_blended": ("混合基本波", "basic waves blended into one another"), "bw_perfectwaves": ("标准基本波", "the textbook sine, triangle, square and saw"),
    "bw_saw": ("锯齿", "saws"), "bw_sawbright": ("亮锯齿", "bright saws"), "bw_sawgap": ("带缺口的锯齿", "saws with a gap"), "bw_sawrounded": ("圆角锯齿", "rounded saws"),
    "bw_sin": ("正弦", "sines and near-sines"), "bw_squ": ("方波", "squares and pulses"), "bw_squrounded": ("圆角方波", "rounded squares"), "bw_tri": ("三角波", "triangles"),
    "c604": ("C604", "the C604 set"), "cello": ("大提琴", "cello"), "clarinett": ("单簧管", "clarinet"), "clavinet": ("击弦古钢琴", "clavinet"), "dbass": ("低音提琴", "double bass"),
    "distorted": ("失真", "distorted waves"), "ebass": ("电贝斯", "electric bass"), "eguitar": ("电吉他", "electric guitar"), "eorgan": ("电风琴", "electric organ"),
    "epiano": ("电钢琴", "electric piano"), "flute": ("长笛", "flute"), "fmsynth": ("调频合成器", "FM synthesizer"), "granular": ("颗粒", "granular waves"),
    "hdrawn": ("手画的", "hand-drawn waves"), "hvoice": ("人声", "human voice"), "linear": ("折线", "waves made of straight lines"), "oboe": ("双簧管", "oboe"),
    "oscchip": ("芯片振荡器", "oscillator chips"), "overtone": ("泛音", "overtone series"), "piano": ("钢琴", "piano"), "pluckalgo": ("拨弦算法", "plucked-string algorithm"),
    "raw": ("原始", "raw waves"), "sinharm": ("正弦泛音", "sines with a few harmonics"), "snippets": ("片段", "snippets"), "stereo": ("立体声组", "the stereo set (left channel)"),
    "stringbox": ("弦乐盒", "string box"), "symetric": ("对称", "symmetric waves"), "theremin": ("特雷门琴", "theremin"), "vgame": ("电子游戏", "video-game waves"),
    "vgamebasic": ("电子游戏基本波", "basic video-game waves"), "violin": ("小提琴", "violin"),
}


def read(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64).reshape(-1, w.getnchannels())[:, 0] / 32768.0
    if len(x) != FRAME:
        # 都该是 600；不是的照频谱变成 600
        x = np.fft.irfft(np.fft.rfft(x)[: FRAME // 2 + 1] * (FRAME / len(x)), FRAME)
    x = x - x.mean()
    peak = np.abs(x).max()
    return x / peak if peak > 1e-6 else x


def centroid(x: np.ndarray) -> float:
    """频谱的重心在第几个泛音（1 = 只有基音）。"""
    p = np.abs(np.fft.rfft(x))[1:200] ** 2
    return float((p * np.arange(1, len(p) + 1)).sum() / max(p.sum(), 1e-20))


def main() -> int:
    if not SRC.is_dir():
        print(__doc__)
        print(f"missing: {SRC}")
        return 1
    total = tables = 0
    for d in sorted(p for p in SRC.iterdir() if p.is_dir()):
        key = d.name.removeprefix("AKWF_")
        files = sorted(d.glob("*.wav"))
        if not files:
            continue
        frames = [(centroid(x), f.name, x) for f in files for x in [read(f)] if np.abs(x).max() > 1e-6]
        frames.sort(key=lambda t: t[0])
        frames = frames[:256]
        name = f"set-{key}" if key.isdigit() else key.replace("_", "-")
        zh, what = NAMES.get(key, (f"第 {int(key)} 组", f"set {int(key)} of the unsorted waves") if key.isdigit() else (key, key))
        out = OUT / name
        out.mkdir(parents=True, exist_ok=True)
        pcm = (np.concatenate([x for _, _, x in frames]) * 0.98 * 32767.0).round().astype("<i2")
        with wave.open(str(out / f"{name}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(pcm.tobytes())
        lo, hi = frames[0][0], frames[-1][0]
        meta = {
            "name": name, "owner": "akwf", "zh": f"AKWF {zh}", "family": "wavetable",
            "description": f"AKWF {what}: {len(frames)} one-cycle waves, sorted from dull to bright (the centre of the spectrum goes from harmonic {lo:.1f} to {hi:.1f})",
            "frames": len(frames), "frame": FRAME, "bright": "up",
            "source": {"title": "Adventure Kid Waveforms (AKWF)", "author": "Kristoffer Ekstrand (Adventure Kid)", "license": "CC0-1.0",
                       "url": "https://github.com/KristofferKarlAxelEkstrand/AKWF-FREE", "folder": f"AKWF/{d.name}"},
            "made": {"notes": "One file = one frame of 600 samples, as in the source; DC removed, every frame at the same peak, frames sorted by brightness. "
                              "`files` lists the source file of each frame in order.", "files": [n for _, n, _ in frames]},
        }
        (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
        total += len(frames)
        tables += 1
    print(f"{tables} wavetables, {total} frames -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
