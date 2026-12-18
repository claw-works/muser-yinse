# 效果器的数据

除了乐器，库里还放音箱、箱体和踏板的数据。muser 里是算法（前级、音色电路、后级、箱体、哇音的滤波器怎么算），这里的一件是某一台设备的数。
放在 `effects/<类>/<作者>/<名>/<名>.yinse.json`，旁边一个 `meta.json`；工程里写成 `yinse:<类>/<作者>/<名>`。

| 类 | 怎么用 | 格式 |
|---|---|---|
| `amp` 音箱 | `{ "type": "amp", "model": "yinse:amp/freepats/clean" }` | `muser-yinse-amp` |
| `cabinet` 箱体 | 音箱上写 `"cabinet": "yinse:cabinet/freepats/combo-1x12"`，或单独一个 `{ "type": "cabinet", "ir": "yinse:cabinet/…" }` | `muser-yinse-cabinet` |
| `pedal` 踏板 | `{ "type": "wah", "model": "yinse:pedal/cloudbeer/wah" }` | `muser-yinse-wah` |
| `pedal` 弹簧混响箱 | `{ "type": "spring_reverb", "model": "yinse:pedal/cloudbeer/spring-tank" }` | `muser-yinse-spring` |
| `pedal` 旋转音箱 | `{ "type": "rotary", "model": "yinse:pedal/cloudbeer/rotary-speaker" }` | `muser-yinse-rotary` |
| `pedal` fuzz | `{ "type": "distortion", "model": "yinse:pedal/cloudbeer/germanium-fuzz" }` | `muser-yinse-fuzz` |

什么放在这里：muser 里是算法、再加上"某一台设备的数"的效果器。只有算法和旋钮的（延迟、移调、图示均衡、音量渐入、回授……）没有可放的东西，只在 muser 里。

```bash
muser yinse search amp                 # 库里有哪些
muser yinse install amp/freepats/clean # 装一台音箱，它的箱体一起装
muser yinse list                       # 本机有哪些
```

工程里写的那一件本机没装，不会渲染不了：muser 用引擎里朴素的音箱 / 箱体 / 哇音顶上，并打印一行警告，里面有安装的命令。

## 音箱（`muser-yinse-amp`）

```json
{
  "format": "muser-yinse-amp", "version": 1, "name": "Lead",
  "stages": ["soft", "tanh", "tanh"],
  "drive_db": [12, 46],
  "bias": 0.08,
  "input": { "low_cut_hz": 110, "low_shelf_db": -8, "mid_push": [1000, 6] },
  "tone": { "mid": [700, 1], "presence": [3000, 3] },
  "voice": [[200, -3, 1.0], [500, 7, 0.8], [1300, -5, 1.0], [2700, 2, 0.8], [7500, -5, 0.7]],
  "cabinet": "yinse:cabinet/cloudbeer/stack-4x12"
}
```

- `stages`：前级的几级削波，按顺序，`soft`（软削）或 `tanh`；1 到 6 级。
- `drive_db`：增益旋钮在 0 和 10 时前级一共推多少 dB（各级平分）。负的是留余量：清音音箱在正中以下是干净的。
- `bias`：进第一级的直流偏置（不对称，偶次谐波）。
- `input`：进前级之前——高通、450 Hz 的低架（负的：把低频让出去，重失真才不糊）、一个中频的峰 `[Hz, dB]`。让出去的低频，音色电路补回八成。
- `tone`：音色电路在正中时的样子——中频旋钮动的那一段 `[Hz, dB]`，后级 presence 的那一段 `[Hz, dB]`。旋钮每格 2 dB，在这个底子上加减。
- `voice`：前级之后固定的几段 `[Hz, dB, Q]`，旋钮动不了：这台音箱自己的性格。对着录音拟合出来的东西放这里。
- `cabinet`：工程里写 `"cabinet": "auto"` 时用哪只箱体。要在同一个库里。

响度由 muser 对每个增益位置自动补偿，这里不用对电平。

## 箱体（`muser-yinse-cabinet`）

```json
{ "format": "muser-yinse-cabinet", "version": 1, "name": "Open 1x12 combo",
  "filters": [ { "shape": "highpass", "hz": 80, "q": 0.9 }, { "shape": "peak", "hz": 125, "q": 1.3, "gain_db": 6 },
               { "shape": "lowpass", "hz": 5500, "q": 0.8 }, { "shape": "lowpass", "hz": 5500, "q": 0.8 } ] }
```

至多 16 个滤波器，按顺序过：`highpass`、`lowpass`、`peak`、`low_shelf`、`high_shelf`。几个滤波器只有喇叭的大轮廓，没有细的峰谷；
把量出来的频响存成一张表的格式在计划里。

## 哇音踏板（`muser-yinse-wah`）

```json
{ "format": "muser-yinse-wah", "version": 1, "name": "Classic wah", "low_hz": 400, "high_hz": 2200, "peak_db": 12 }
```

踏板在脚跟、脚尖时峰各在哪儿，峰比原来的声音高多少。

## 弹簧混响箱（`muser-yinse-spring`）

```json
{ "format": "muser-yinse-spring", "version": 1, "name": "Three-spring tank",
  "springs_ms": [37, 43, 51], "allpass": 0.6, "low_cut_hz": 120, "loop_tone_hz": 6100, "stereo_offset": 0.07 }
```

- `springs_ms`：一到六根弹簧，每根绕一圈多少毫秒（10 – 150）。长短不一的几根，尾巴更密。
- `allpass`（0.3 – 0.8）：频散滤波器的系数；越大，一下脆响被拉成的那声"啾"越长。
- `low_cut_hz`：换能器带不动的低频，这以下进不了弹簧。
- `loop_tone_hz`：声音每绕一圈过一次的低通；越低尾巴暗得越快。
- `stereo_offset`（0 – 0.3）：右声道的弹簧长多少；0 是单声道的弹簧箱。

响多久、最高到哪儿、滴水多少是效果器的旋钮（`decay_seconds`、`tone_hz`、`drip`），不是弹簧箱的数据。

## 旋转音箱（`muser-yinse-rotary`）

```json
{ "format": "muser-yinse-rotary", "version": 1, "name": "Rotary speaker",
  "crossover_hz": 800, "horn_travel_ms": 0.3, "horn_depth_db": 7.96, "drum_depth_db": 4.44, "drum_ratio": 0.85 }
```

- `crossover_hz`：这以上给号角，以下给鼓。
- `horn_travel_ms`：号角口朝话筒来回摆多远，按声音走的时间算（单边；0.3 ms 是十厘米）：音高摆动的深浅。
- `horn_depth_db`、`drum_depth_db`：背着话筒时各轻多少（效果器的 `depth` 开到 1 的时候）。
- `drum_ratio`：鼓的转速是号角的几分之几。

## fuzz 踏板（`muser-yinse-fuzz`）

给 `distortion` 用：`"model": "yinse:pedal/…"`（这时 `mode` 不用；`drive_db`、`tone_hz`、`low_cut_hz`、`cabinet` 和响度补偿还是效果器上的）。要能读失真模型的 muser（claw-works/muser#5）。

```json
{ "format": "muser-yinse-fuzz", "version": 1, "name": "Three-transistor germanium fuzz",
  "stages": [ { "curve": "tanh", "share": 0.25, "bias": 0.1 }, { "curve": "soft", "share": 0.35, "bias": 0.25 }, { "curve": "soft", "share": 0.4, "bias": 0.35 } ],
  "input": [ { "shape": "low_shelf", "hz": 220, "q": 0.7, "gain_db": -4 }, { "shape": "peak", "hz": 900, "q": 0.8, "gain_db": 3 } ],
  "between": [ { "shape": "highpass", "hz": 60, "q": 0.7 }, { "shape": "lowpass", "hz": 6000, "q": 0.7 } ] }
```

- `stages`：一到四级削波，串在一起（一级一个晶体管）。`curve` 是 `soft` / `tanh` / `hard`；`share`：这一级分到多少驱动（加起来是 1）；`bias`：工作点偏多少，以这一级的削波电平为单位（两边削得不一样，出偶次谐波）。偏置加在驱动之后，小信号照样过去：渐弱的长音不会被门掉。
- `input`：第一级之前的滤波器，在效果器的 `low_cut_hz` 高通之后（写法和箱体一样）。
- `between`：每两级之间的滤波器（耦合电容、晶体管自己的高频滚降）。

## meta.json

```json
{
  "name": "clean", "owner": "freepats", "zh": "清音音箱", "family": "amp",
  "description": "A clean combo amp: …",
  "measured": true,
  "basis": "Measured: the same takes of … recorded direct and through a clean amp, compared in third-octave bands; …",
  "source": { "title": "…", "url": "…", "author": "…", "license": "CC0-1.0" }
}
```

`measured` 和 `basis` 必须写：这些数是对着录音量出来的（哪些录音、差多少），还是照这类设备通常的做法定的，直说。
`source.license`：量的时候对着的录音的许可证；不是量的，就是这些数本身的许可证。

## 加一件

写好这两个文件，跑 `uv run python scripts/index.py`（检查，并重写 `index.json`），用 `MUSER_YINSE_PATH=<这个仓库>` 或
`muser yinse install <文件> --as amp/<你>/<名>` 试，再提 pull request。
