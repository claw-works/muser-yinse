# 添加一件乐器

[English](CONTRIBUTING.md) | 简体中文

下面用仓库里的三角钢琴（`instruments/strike/grand-piano/`）做例子。
要录多少个音、怎么检查够不够：[docs/sampling.zh-CN.md](docs/sampling.zh-CN.md)。

1. **先确认许可证**：录音必须允许再分发和衍生作品（见 README）。Salamander Grand Piano 是 CC BY 3.0，署名
   Alexander Holm 就可以收录。

2. **提取**：音色库是 SFZ 的，让 muser 自己演奏来提取（顺便量制音器）：

   ```bash
   mkdir -p instruments/strike/grand-piano
   muser yinse extract --from "sfz:/path/SalamanderGrandPiano-V3+20200602.sfz" \
     --pitches 21-108/3 --velocities 0.3,0.6,0.9 --hold 6 --notes-dir /tmp/piano-notes \
     -o instruments/strike/grand-piano/grand-piano.yinse.json --name "Grand Piano (Salamander, Yamaha C5)"
   muser yinse compare --between instruments/strike/grand-piano/grand-piano.yinse.json /tmp/piano-notes
   ```

   用录音的话，一条命令把一个文件夹变成乐器。录音要这样：

   - 一个文件一个音（wav、flac、aiff、ogg、mp3），只敲或拨一下。音前面有空白没关系；起音后至少要响 0.3 秒，
     有一个文件量不出来，整个提取就停下。
   - 每个音录到自己响完（最多用前 20 秒）。提前剪掉的，余音多长只能估。
   - 干、安静：话筒近、没有混响、上一个音的弦别还在响。一直不变的哼声会被去掉；混响会进到余音里。
   - 要演奏的音域里每 3 到 5 个半音一个（每根弦、每块音板都录更好，用 `--between` 检查），每个音高 2 到 3 种力度。
     立体声、单声道都行；所有的音用同样的话筒位置和增益，不要逐个文件拉满音量：轻重之间差多少就是力度响应。
   - 文件名里写音高（`A4`、`Eb3`、`C#5` 或 MIDI 号）、力度（`v80` 是 0 到 127，`v0.7`，`pp` … `ff`）、演奏法。
     没写音高就从声音里量；没写力度，同一个音高的几个文件按响度从轻到重排。
   - 可选：`mute`、`harmonic`、`back`、`pluck`、`staccato`、`rim`、`soft`、`hard` 或 `art-<名字>` 是别的音色（各录几个音高）；
     轮音（`tremolo`）、带揉音的音（`vibrato`）、用手止住的音（`damp`）各录一个。

   ```text
   A4_v80.wav  A4_v80_mute.wav  D5_tremolo.wav  A4_vibrato.wav  E4_damp.wav  A3_art-fanzhu_v90.wav
   ```

   ```bash
   muser yinse extract ~/recordings/piano -o instruments/strike/grand-piano/grand-piano.yinse.json --name "…"
   muser yinse compare --between instruments/strike/grand-piano/grand-piano.yinse.json ~/recordings/piano
   ```

   也可以把整个采样过程录成**一条音频**，让 muser 自己切（`--split`）：

   ```bash
   muser yinse extract take.wav --split --notes-dir take-notes -o instruments/pluck/guzheng/guzheng.yinse.json --name "…"
   muser yinse compare --between instruments/pluck/guzheng/guzheng.yinse.json take-notes
   ```

   这条音频要这样：

   - 是采样，不是一首曲子：一次只弹一个音，一个接一个，顺序随意。不弹和弦，不在上一个音还响着的时候弹下一个。
   - 每个音让它自己响完再弹下一个，不要用手把弦按住。上一个音落到比它低 20 dB 以下、到下一个音之前至少响了
     0.5 秒的音才会用。
   - 音高要清楚，在 C1 到 E7 之间（音高是量出来的）。钟、音板、鼓这类要一个文件一个音、文件名写音高。
   - 要力度分层，就每个音高弹轻、中、重各一遍，响度至少差 3 dB（差不到 3 dB 的算同一种力度）。
   - 音和音之间保持安静（咳嗽一声会被当成一个音，并把前一个音截短）；一直不变的哼声没关系。
   - 从头到尾话筒位置和增益不变；可以一次给好几条。

   muser 会把找到的每个音列出来，写明用了还是为什么没用。`--notes-dir` 把切出来的单音留下，文件名带音高：
   听几个，不对的删掉或改名，加上 `_mute`、`_v40` 或动作的录音，再对这个文件夹跑一遍 `extract`（不加 `--split`）重建。

   `compare` 逐个录音给出频谱差（2 到 3 dB 算接近）、响度差和衰减；加 `--between` 还给出没录的音高差多少。
   只在自己机器上用，到这里就够了：`muser yinse install <文件> --as strike/my-piano`，然后写
   `"instrument": "yinse:strike/my-piano"`。

3. **meta.json** 写在旁边（字段见 README）：录音来源、作者、SPDX 许可证，以及 `compare` 最后一行的平均频谱差（`compare_db`）。
   参考 [instruments/strike/grand-piano/meta.json](instruments/strike/grand-piano/meta.json)。

4. **README.md** 写在乐器的文件夹里：录音的署名、怎么演奏、哪些没有提取。

5. **试听**：在 muser 里用它演奏一段（`MUSER_YINSE_PATH=<这个仓库>`，`"instrument": "yinse:strike/grand-piano"`）。

6. `uv run python scripts/index.py` 检查每个 `meta.json` 并重新生成 `index.json`，然后提 pull request。

## 添加一套打击乐

一套鼓放在 `instruments/kit/<作者>/<名>/`（作者是你自己或你的组织：你加的都放在这一个文件夹里），演奏时写 `yinse:kit/<作者>/<名>`。从单击的录音里提取：

- 每件单独敲，一个文件一下，录到自己响完；每件三到五种力度，全用同样的话筒位置和增益。最轻、最重和中间的一下各做成一个力度层
  （各是各的音色），所有力度的音量用来定层与层之间多响。
  和别的乐器一样要干、要安静。
- 文件名：`<件名>_v<力度>.wav`（`kick_v100.wav`、`snare_v60.wav`、`open_hat_mf.wav`）。GM 的件名自带键位
  （kick、snare、side_stick、clap、closed_hat、pedal_hat、open_hat、tom_low、tom_mid、tom_high、crash、ride、ride_bell、
  tambourine、cowbell ……）；别的件把键写在名字前面（`49_big_gong_ff.wav`），或者在文件夹里放一个 `kit.json`：
  `{ "name": "My kit", "pieces": { "big_gong": { "key": 49, "zh": "大锣", "chokes": [49] } } }`。

```bash
muser yinse extract --kit ~/recordings/my-kit -o instruments/kit/<you>/my-kit/my-kit.yinse.json --name "My kit"
muser yinse compare instruments/kit/<you>/my-kit/my-kit.yinse.json ~/recordings/my-kit
```

许可证合适的 SFZ 鼓组可以让 muser 自己敲（`kit/virtuosity/drums` 就是这么做的）：

```bash
muser yinse extract --kit --from "sfz:/path/Programs/02-full-kit.sfz" --keys 35-84 \
  --velocities 0.2,0.4,0.6,0.8,0.95 --hold 6 --fallback drums.acoustic --notes-dir /tmp/hits \
  -o instruments/kit/virtuosity/drums/drums.yinse.json
muser yinse compare instruments/kit/virtuosity/drums/drums.yinse.json /tmp/hits
```

鼓和短的打击乐提取出来很接近（`compare` 1-3 dB）；镲是几十个共振加分频带的噪声（5-7 dB，像噪声的声音在这个量法下低不了多少）。
沙沙响的、持续的声音（vibraslap、刮瓜、哨子、滚奏）不适合：不要收，给这一套加一个 `--fallback`。
也可以手工拟合，存成同样的格式（一件分几个部分、各有各的力度曲线、EQ、整套的压缩）：`kit/cloudbeer/acoustic-drums` 和 `kit/cloudbeer/jingju-luogu` 就是。

`meta.json` 和别的乐器一样写（`"family": "kit"`、`"owner": "<作者>"`）；这一套的 README.md（每件的表，来自文件里的 `about`）由 `scripts/index.py` 生成，
自己写了的不会被覆盖。

## 添加一件拖长音的乐器（吹的、拉的）

管乐、簧管、风琴和拉弦乐器放在 `instruments/blow/<作者>/<名>/` 或 `instruments/bow/<作者>/<名>/`。从长音的录音里提取：

- 一个文件一个音，拖两秒以上（三秒更好），尽量平稳、不揉音；音域里每两三个半音一个（每个半音最好：共鸣让相邻的音音色都不一样），
  每个音两三种力度，话筒和增益不变。要干。
- 文件名写音高和力度：`A2_p.wav`、`A2_f.wav`、`C4_v100.wav`（`pp` … `ff`，或 `v0`-`v127`）。
- 每个音自然的开头和结尾留在文件里：起音多快、起音那一下比稳定以后响多少、收得多快，都是从它们量的。

```bash
muser yinse extract --held ~/recordings/my-sax -o instruments/blow/<you>/my-sax/my-sax.yinse.json --name "My sax"
muser yinse compare instruments/blow/<you>/my-sax/my-sax.yinse.json ~/recordings/my-sax
```

SFZ 音色库可以让 muser 自己吹。力度靠控制器、不靠击键力度的音色库，把每一层写出来（`blow/karoryfer/bear-sax` 就是这么做的）：

```bash
muser yinse extract --held --from "sfz:/path/Programs/2-solo-poly.sfz" --pitches 37-68 --hold 3 \
  --layers '[{"at": 0.24, "params": {"cc": {"1": 30}}}, {"at": 1.0, "params": {"cc": {"1": 127}}}]' \
  --notes-dir /tmp/notes -o instruments/blow/karoryfer/bear-sax/bear-sax.yinse.json
```

能同时发几个音的（风琴、合奏）加 `--poly`（默认是独奏乐器，叠着的音是连奏）；弦乐加 `--glide 0.05`（连奏时多快滑到下一个音；管乐是立刻换）。
稳定的那一段和录音差 1-2 dB。还没量的：连奏和音与音之间的过渡（现在是规则）、揉音带来的音色变化、别的奏法（断奏、花舌、泛音）——只有长音。
