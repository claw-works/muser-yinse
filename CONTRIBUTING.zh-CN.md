# 添加一件乐器

[English](CONTRIBUTING.md) | 简体中文

怎么录、怎么提取：[docs/extracting.zh-CN.md](docs/extracting.zh-CN.md)。拿采样库做一整套、提取出来要往下精修：[docs/refining.zh-CN.md](docs/refining.zh-CN.md)。
这里只讲把做好的乐器放进这个库要做什么。

## 能收什么

- **录音的许可证必须允许再分发和衍生作品**：CC0、CC-BY、CC-BY-SA、公有领域、其他允许改编再分发的自由许可证（MIT / Apache、GPL、Artistic 2.0），或你自己录的。乐器是录音的衍生数据：
  商业音源（Kontakt 等）即使免费下载，禁止商用的（CC BY-NC），都不能提取后放进这里。
- CC-BY / CC-BY-SA 的录音，在 `meta.json` 和 README 里写清署名；CC-BY-SA 的乐器同样以 CC-BY-SA 发布。
- 每件乐器的目录里都有一份 `LICENSE.txt`（来源、作者、许可证、要做什么、建议的署名），由 `scripts/index.py` 按 `meta.json` 生成；
  只有来源的条款必须全文附上的（GPL）才自己写，这时第一行不要带生成标记。
- 不放录音本身（`.gitignore` 挡掉了常见的音频格式）。中间的单音、处理记录放在 `local/` 下，那里不进仓库。

## 步骤

1. **放对地方**：`instruments/<类>/<作者>/<名>/<名>.yinse.json`。
   类是 `strike`（敲）、`pluck`（拨）、`blow`（吹）、`bow`（拉）、`kit`（打击乐套件）；作者是录音的来源或你自己（个人或组织），你加的都放在这一个文件夹里。
   同一件乐器的不同奏法各是一件，名字带后缀：`violin`、`violin-spiccato`、`violin-tremolo`、`violin-pizz`。

2. **提取**，并留着录音跑一遍对比：

   ```bash
   muser yinse extract [--held | --kit] <录音> -o instruments/<类>/<作者>/<名>/<名>.yinse.json --name "…"
   muser yinse compare instruments/<类>/<作者>/<名>/<名>.yinse.json <录音>
   ```

3. **meta.json** 写在旁边：

   ```json
   {
     "name": "grand-piano",
     "owner": "…",
     "zh": "三角钢琴",
     "family": "strike",
     "description": "Yamaha C5 grand piano, two AKG C414 in AB about 12 cm above the strings; dampers",
     "source": {
       "title": "Salamander Grand Piano V3 (FreePats SFZ+FLAC 20200602)",
       "url": "https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html",
       "author": "Alexander Holm",
       "license": "CC-BY-3.0"
     },
     "extracted": {
       "muser": "0.6.1", "date": "2026-11-20", "recordings": 90, "compare_db": 2.66, "table_version": 2,
       "command": "muser yinse extract --from sfz:… --pitches 21-108/3 …",
       "notes": "哪些没提取、响度是怎么定的、哪里是自己的判断"
     }
   }
   ```

   - `source.license` 用 [SPDX](https://spdx.org/licenses/) 写法。
   - `compare_db` 是 `muser yinse compare` 最后一行的平均频谱差。
   - `command` 写到别人能照着重做：一条命令做不完的，写脚本（放在 `scripts/` 下），这里写怎么跑脚本。
   - `notes` 写清楚**不是量出来的东西**：自己定的层间响度、没提取的奏法、已知不像的地方。

4. **README.md**（可选）写在乐器的文件夹里：署名、怎么演奏、哪些没有提取。打击乐套件的 README（每件的键、名字、力度层）由 `scripts/index.py` 生成，自己写了的不会被覆盖。

5. **试听**：`MUSER_YINSE_PATH=<这个仓库>`，写一小段用它演奏；有原采样的话对着听（[怎么对着听](docs/refining.zh-CN.md#对着采样器的版本听)）。

6. `python3 scripts/index.py` 检查每个 `meta.json`、重新生成 `index.json`，把新乐器加进 README 的表，提 pull request。

## 打击乐套件

和别的乐器一样放、一样写 meta.json（`"family": "kit"`）。也可以手工拟合，存成同样的格式（一件分几个部分、各有各的力度曲线、EQ、整套的压缩）：
`kit/cloudbeer/acoustic-drums` 和 `kit/cloudbeer/jingju-luogu` 就是。

## 从一个采样库做一整套

`scripts/vsco.py` 是例子（`scripts/cello.py` 是个短的，库里没有力度响应的情况）：读 SFZ、拿采样、按奏法提取、写 meta.json、跑 index.py，一条命令重做 VSCO 的 50 件。
新的库照它写一个 `scripts/<库>.py`，做法见 [docs/refining.zh-CN.md](docs/refining.zh-CN.md)。

## 效果器的数据（音箱、箱体、踏板）

放在 `effects/<类>/<作者>/<名>/`，格式和 `meta.json` 要写什么见 [docs/effects.zh-CN.md](docs/effects.zh-CN.md)。
和乐器不同的一条：`meta.json` 里必须写 `measured`（是不是对着录音量出来的）和 `basis`（对着什么量的、差多少；或者说明是照通常的做法定的）。没量过的也收，但要直说。

## 放在你自己仓库里的音色

大的音色包、个人的音色不必放进这个库。把你的仓库照这个库的样子摆（`instruments/<类>/<作者>/<名字>/`、`wavetables/<作者>/<名字>/`），
把 `scripts/index.py` 拷过去跑一遍，仓库里就有了自己的 `index.json`。之后谁都能从它安装：
`muser yinse install synth/<作者>/<名字> --repo <你>/<仓库>`。

想让别人不写 `--repo` 也找得到，就提一个合并请求把它登记在这里：`uv run python scripts/register.py <你>/<仓库>`（把它的条目记进 `registry.json`），
再跑 `uv run python scripts/index.py`。许可的规矩一样，名字必须是 `yinse:<类>/<作者>/<名字>`，这个库里已经有的名字不能登记。
文件留在你的仓库里，这里只记一笔。
