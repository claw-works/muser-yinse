# muser-yinse

[English](README.md) | 简体中文

[muser](https://github.com/claw-works/muser) 的音色库：从录音里提取出来的乐器，和音箱、箱体、踏板的数据（`*.yinse.json`）。每件乐器只是一组量出来的数——
敲的拨的是分音表（频率、衰减、起音噪声），吹的拉的是每个音高每层力度的泛音、噪声、起音和揉音，打击乐是每件的共振和分频带噪声——
没有音频，十几到几百 KB。

| 想做什么 | 看 |
|---|---|
| 用这里的乐器 | 下面的[用法](#用法)和[乐器](#乐器) |
| 用这里的音箱、箱体、踏板 | [效果器的数据](#效果器的数据)；格式见 [docs/effects.zh-CN.md](docs/effects.zh-CN.md) |
| 把自己的录音做成乐器 | [docs/extracting.zh-CN.md](docs/extracting.zh-CN.md)：录什么、怎么录、命令、怎么检查 |
| 拿采样库做一整套，或者提取出来听着不对 | [docs/refining.zh-CN.md](docs/refining.zh-CN.md)：精修 |
| 把乐器放进这个库 | [CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md) |

## 用法

```bash
muser yinse search                       # 看这里有哪些
muser yinse install strike/grand-piano   # 装一件到本机的 yinse 音色库
```

也可以用整个库：`git clone` 这个仓库，把它放进 `MUSER_YINSE_PATH`（可以用路径分隔符写多个库）。

```json
{ "instrument": "yinse:strike/grand-piano" }
```

`yinse:<类>/<名>` 在 `MUSER_YINSE_PATH` 的每个库里找 `instruments/<类>/<名>/<名>.yinse.json`。也可以直接写文件路径。
`muser instruments yinse:strike/grand-piano` 看音域和有哪些演奏法。

## 乐器

| 写法 | 乐器 | 音域 | 录音来源 · 许可证 |
|---|---|---|---|
| `yinse:strike/grand-piano` | [三角钢琴](instruments/strike/grand-piano/)（雅马哈 C5，有制音器） | A0-C8 | Alexander Holm 的 Salamander Grand Piano · CC BY 3.0 |
| `yinse:strike/meta/upright-piano` | [立式钢琴](instruments/strike/meta/upright-piano/)，88 键全，四层力度，立体声 | A0-C8 | Meta Piano（Meta Open Sound）· CC0 |
| `yinse:blow/commons/soprano-sheng` | [笙](instruments/blow/commons/soprano-sheng/)（三十六簧高音笙）：能同时吹几个音 | G3-F#6 | Wikimedia Commons 上 S099001 的录音 · CC0 |
| `yinse:blow/ixox/flute` | [长笛](instruments/blow/ixox/flute/)：长音，轻中重三层，连奏 | C4-A6 | Xavier Hosxe 的 Ixox Flute · CC BY 4.0 |
| `yinse:blow/karoryfer/bear-sax` | [上低音萨克斯](instruments/blow/karoryfer/bear-sax/)（1926 年的 Conn）：长音，轻重两层，连奏 | C#2-G#4 | Karoryfer Samples 的 Bear Sax · CC0 |
| `yinse:blow/mtg/soprano-sax` · `alto-sax` · `tenor-sax` · `baritone-sax` | [高音](instruments/blow/mtg/soprano-sax/)、[中音](instruments/blow/mtg/alto-sax/)、[次中音](instruments/blow/mtg/tenor-sax/)、[上低音](instruments/blow/mtg/baritone-sax/)萨克斯：长音，轻重两层（上低音三层），连奏 | G#3-E6 · C#3-A5 · G#2-E5 · C2-A4 | MTG Solo Saxophones（MTG-UPF，kinwie 做的 SFZ）· CC BY 4.0 |
| `yinse:blow/karoryfer/weresax` | [中音萨克斯](instruments/blow/karoryfer/weresax/)：长音，轻重两层，连奏 | C#3-G#5 | Karoryfer Samples 的 Weresax · CC0 |
| `yinse:blow/karoryfer/war-tuba` | [大号](instruments/blow/karoryfer/war-tuba/)：长音，一层，连奏 | F1-G3 | Karoryfer Samples 的 War Tuba · CC0 |
| `yinse:bow/karoryfer/cello` · `cello-staccato` | [大提琴](instruments/bow/karoryfer/cello/)（拉奏）：长音，四层力度，揉弦；[断奏](instruments/bow/karoryfer/cello-staccato/)（每个音是一下短弓） | C2-C6 | Karoryfer x bigcat cello · CC0 |
| `yinse:bow/karoryfer/meatbass` | [低音提琴](instruments/bow/karoryfer/meatbass/)（拉奏）：长音，五层力度 | A0-A4 | Karoryfer Samples 的 Meatbass · CC0 |
| `yinse:pluck/karoryfer/cello-pizz` · `meatbass-pizz` | [大提琴](instruments/pluck/karoryfer/cello-pizz/)、[低音提琴](instruments/pluck/karoryfer/meatbass-pizz/)拨弦 | C2-C5 · A0-C4 | Karoryfer x bigcat cello、Meatbass · CC0 |
| `yinse:pluck/karoryfer/darkblack-bass` · `babyblue-bass` | 电贝司：[指弹](instruments/pluck/karoryfer/darkblack-bass/)（四层力度；鬼音、断奏、琴桥后拨弦）、[拨片](instruments/pluck/karoryfer/babyblue-bass/)（两层），按实际音高 | B0-D#4 | Karoryfer Samples 的 Black And Blue Basses · CC0 |
| `yinse:pluck/freepats/electric-guitar-di` · `yinse:pluck/karoryfer/emily-guitar-di` | 直录的电吉他，后面接音箱（muser 的 `amp` 效果器）：[Fender 一类，桥位拾音器](instruments/pluck/freepats/electric-guitar-di/)（轻拨、正常拨两层）、[Epiphone 平卷弦，双拾音器](instruments/pluck/karoryfer/emily-guitar-di/)（四层力度）。闷音、哑音、泛音由 muser 算出来 | C2-C#6 · C#2-D6 | FreePats Electric Guitar FSBS (direct) · Karoryfer Emilyguitar · CC0 |
| `yinse:pluck/freepats/classical-guitar` | [古典吉他](instruments/pluck/freepats/classical-guitar/)，尼龙弦，一层力度 | E2-C6 | FreePats Spanish classical guitar · CC0 |
| `yinse:pluck/meta/nylon-guitar` | [古典吉他](instruments/pluck/meta/nylon-guitar/)，尼龙弦，立体声；轻的音是指弹，响的是拨片 | E2-B5 | Meta Nylon Guitar（Meta Open Sound）· CC0 |
| `yinse:pluck/meta/steel-guitar` | [钢弦木吉他（民谣吉他）](instruments/pluck/meta/steel-guitar/)，立体声，三层力度 | E2-C6 | Meta Steel Guitar（Meta Open Sound）· CC0 |
| `yinse:pluck/freepats/steel-string-guitar` | [钢弦木吉他（民谣吉他）](instruments/pluck/freepats/steel-string-guitar/)（一把 Seagull），单声道，部分音有两层力度 | E2-C6 | FreePats FSS Steel-String Guitar（FlameStudios）· GPL-3.0-or-later 加 FreePats 的例外条款：用它做的音乐不受 GPL 约束 |
| `yinse:pluck/itsclipping/guitar-banjo` | [吉他班卓（六弦班卓）](instruments/pluck/itsclipping/guitar-banjo/)：SX 的六弦班卓，班卓的鼓面和琴身、吉他的六根弦和定弦；一个力度；录的时候整体偏高，逐音校正到了键上 | D#2-B4 | itsclipping 的 ganjo（sfzinstruments）· CC0 |
| `yinse:pluck/flamestudios/kay-banjo` | [五弦班卓](instruments/pluck/flamestudios/kay-banjo/)（一把 Kay，开放 G 定弦），两层力度；松键止音 | D3-C6 | FlameStudios Kay 5-String Banjo（sfzinstruments）· GPL-3.0-or-later，**没有例外条款**：用它做的音乐可能受 GPL 约束，见它旁边的 `LICENSE.txt` |
| `yinse:blow/cloudbeer/bangdi` · `qudi` · `xiao` | [梆笛](instruments/blow/cloudbeer/bangdi/)、[曲笛](instruments/blow/cloudbeer/qudi/)、[洞箫](instruments/blow/cloudbeer/xiao/)：长音，轻中重三层，连奏，揉音 | G4-C7 · E4-G6 · G3-D6 | muser 内置的模型，由 muser 演奏 · CC0 |
| `yinse:blow/cloudbeer/cornet` | [短号](instruments/blow/cloudbeer/cornet/)：比小号圆、暗；照一段演奏录音手工做的（泛音和揉音是量的，其余借 VSCO 小号），一层力度，没有气声 | G3-A#5 | 手工拟合 · CC0 |
| `yinse:kit/muldjord/rock-kit` | [MuldjordKit 摇滚 / 金属套鼓](instruments/kit/muldjord/rock-kit/)：两个底鼓、中国镲，17 件，三层力度 | 键 35-59 | MuldjordKit 3（DrumGizmo.org）· CC BY 4.0 |
| `yinse:kit/tchackpoum/tchimera` | [Tchimera 套鼓](instruments/kit/tchackpoum/tchimera/)：摇滚 / 流行套鼓，20 件，三层力度；键位是它自己的（见它的页面） | 键 23-59 | Tchimera Drum Kit，Vincent Sermone 录的采样 · CC BY-SA 4.0（用它做的音乐不用署名） |
| `yinse:kit/virtuosity/drums` | [Virtuosity 爵士套鼓](instruments/kit/virtuosity/drums/)：套鼓加 GM 打击乐，41 件，自动提取 | 键 35-83 | Versilian Studios / Karoryfer Samples 的 Virtuosity Drums · CC0 |
| `yinse:kit/cloudbeer/acoustic-drums` | [原声套鼓](instruments/kit/cloudbeer/acoustic-drums/)，手工拟合（0.6.0 及以前 muser 内置的 `yinse.strike.drums`） | 键 35-59 | 一套采样放克鼓、Virtuosity Drums、VCSL · Apache-2.0 |
| `yinse:kit/cloudbeer/jingju-luogu` | [京剧锣鼓](instruments/kit/cloudbeer/jingju-luogu/)，手工拟合（0.6.0 及以前 muser 内置的 `yinse.strike.luogu`） | 键 36-81 | 京剧与鼓乐的录音 · Apache-2.0 |

### VSCO 2 Community Edition 管弦乐团

从 Versilian Studios 的 [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE)（CC0）提取的 50 件乐器，都在 `vsco` 名下，由 [`scripts/vsco.py`](scripts/vsco.py) 一条命令做出来：

- **拉弦（声部每个音四个人；`-spiccato` 跳弓、`-tremolo` 震音各是一件）**（`yinse:bow/vsco/…`）：[`cellos`](instruments/bow/vsco/cellos/)、[`cellos-spiccato`](instruments/bow/vsco/cellos-spiccato/)、[`cellos-tremolo`](instruments/bow/vsco/cellos-tremolo/)、[`contrabass`](instruments/bow/vsco/contrabass/)、[`contrabass-spiccato`](instruments/bow/vsco/contrabass-spiccato/)、[`contrabass-tremolo`](instruments/bow/vsco/contrabass-tremolo/)、[`contrabass-vib`](instruments/bow/vsco/contrabass-vib/)、[`violas`](instruments/bow/vsco/violas/)、[`violas-spiccato`](instruments/bow/vsco/violas-spiccato/)、[`violas-tremolo`](instruments/bow/vsco/violas-tremolo/)、[`violin`](instruments/bow/vsco/violin/)、[`violin-spiccato`](instruments/bow/vsco/violin-spiccato/)、[`violin-tremolo`](instruments/bow/vsco/violin-tremolo/)、[`violins`](instruments/bow/vsco/violins/)、[`violins-spiccato`](instruments/bow/vsco/violins-spiccato/)、[`violins-tremolo`](instruments/bow/vsco/violins-tremolo/)
- **木管、铜管、管风琴**（`yinse:blow/vsco/…`）：[`bassoon`](instruments/blow/vsco/bassoon/)、[`bassoon-vib`](instruments/blow/vsco/bassoon-vib/)、[`clarinet`](instruments/blow/vsco/clarinet/)、[`flute`](instruments/blow/vsco/flute/)、[`flute-exp`](instruments/blow/vsco/flute-exp/)、[`flute-vib`](instruments/blow/vsco/flute-vib/)、[`horn`](instruments/blow/vsco/horn/)、[`horn-mute`](instruments/blow/vsco/horn-mute/)、[`oboe`](instruments/blow/vsco/oboe/)、[`oboe-vib`](instruments/blow/vsco/oboe-vib/)、[`organ-loud`](instruments/blow/vsco/organ-loud/)、[`organ-loud-pedal`](instruments/blow/vsco/organ-loud-pedal/)、[`organ-quiet`](instruments/blow/vsco/organ-quiet/)、[`organ-quiet-pedal`](instruments/blow/vsco/organ-quiet-pedal/)、[`piccolo`](instruments/blow/vsco/piccolo/)、[`trombone`](instruments/blow/vsco/trombone/)、[`trombone-vib`](instruments/blow/vsco/trombone-vib/)、[`trumpet`](instruments/blow/vsco/trumpet/)、[`trumpet-harmon`](instruments/blow/vsco/trumpet-harmon/)、[`trumpet-straight`](instruments/blow/vsco/trumpet-straight/)、[`trumpet-vib`](instruments/blow/vsco/trumpet-vib/)、[`tuba`](instruments/blow/vsco/tuba/)
- **竖琴与拨弦**（`yinse:pluck/vsco/…`）：[`cellos-pizz`](instruments/pluck/vsco/cellos-pizz/)、[`contrabass-pizz`](instruments/pluck/vsco/contrabass-pizz/)、[`harp`](instruments/pluck/vsco/harp/)、[`violas-pizz`](instruments/pluck/vsco/violas-pizz/)、[`violin-pizz`](instruments/pluck/vsco/violin-pizz/)、[`violins-pizz`](instruments/pluck/vsco/violins-pizz/)
- **键盘打击乐与定音鼓**（`yinse:strike/vsco/…`）：[`glockenspiel`](instruments/strike/vsco/glockenspiel/)、[`marimba`](instruments/strike/vsco/marimba/)、[`timpani`](instruments/strike/vsco/timpani/)、[`tubular-bells`](instruments/strike/vsco/tubular-bells/)、[`xylophone`](instruments/strike/vsco/xylophone/)
- **打击乐**（`yinse:kit/vsco/…`）：[`percussion`](instruments/kit/vsco/percussion/)

带演奏法的完整清单在 [index.json](index.json)。

### 合成器音色

手写的波表合成器音色，没有采样（`yinse:synth/cloudbeer/…`），全部在 [`instruments/synth/cloudbeer/`](instruments/synth/cloudbeer/)。想改哪一件，在 `muser yinse edit` 里打开它，点“制作副本”。

下面这些各演示一种让声音自己动、或者跟着手动的办法，就是给人复制了改的。要 muser 0.10.2 以上：

- 随机落在音阶上（`step` + `snap`）：按住一个键它自己弹：[`wandering-tune`](instruments/synth/cloudbeer/wandering-tune/) 自己走的旋律、[`two-voices`](instruments/synth/cloudbeer/two-voices/) 自己写的二重奏、[`radio-robot`](instruments/synth/cloudbeer/radio-robot/) 收音机里的机器人
- 不重复的动静（`wander`、`chaos`）：[`living-pad`](instruments/synth/cloudbeer/living-pad/) 活着的铺底、[`restless-bass`](instruments/synth/cloudbeer/restless-bass/) 坐不住的低音
- 一个振荡器在几张波表之间飘（`drift`）：[`drifting-crowd`](instruments/synth/cloudbeer/drifting-crowd/) 飘着的人群、[`ripple-glass`](instruments/synth/cloudbeer/ripple-glass/) 一圈圈的涟漪
- 两个波合成一个（`join`）：[`folded-bass`](instruments/synth/cloudbeer/folded-bass/) 折叠低音、[`interlocked-reeds`](instruments/synth/cloudbeer/interlocked-reeds/) 咬在一起的簧片
- 按压；弯音轮弯音色：[`press-deeper`](instruments/synth/cloudbeer/press-deeper/) 越按越深、[`bend-the-color`](instruments/synth/cloudbeer/bend-the-color/) 弯的是音色
- 六个包络；左右相位：[`unfolding-flower`](instruments/synth/cloudbeer/unfolding-flower/) 一瓣一瓣打开、[`turning-room`](instruments/synth/cloudbeer/turning-room/) 房间在转
- 四角各一件声音（`vector`）：[`four-weathers`](instruments/synth/cloudbeer/four-weathers/) 四种天气、[`corner-steps`](instruments/synth/cloudbeer/corner-steps/) 四角跳格子

### Versilian Community Sample Library

从 [Versilian Community Sample Library](https://github.com/sgossner/VCSL)（CC0）提取的 84 件乐器，owner 都是 `vcsl`，由一条命令做出来：[`scripts/vcsl.py`](scripts/vcsl.py)。其中 `marimba`、`xylophone`、`glockenspiel`、`timpani`、`concert-harp` 和 `strike/vsco/marimba`、`xylophone`、`glockenspiel`、`timpani`、`pluck/vsco/harp` 是同一批录音，用得更多：马林巴 30 个采样（VSCO 那件的 10 个都在里面），木琴 16 个（8 个都在）另有软槌、硬槌，钟琴 18 个（6 个都在），定音鼓 15 个（14 个里有 8 个），竖琴 45 个、两层力度（23 个里有 20 个）。两边都保留，VSCO 那几件不变。

- **羽管键琴**（`yinse:pluck/vcsl/…`；没有强弱，松键止音；`-4` 是 4 尺弦，比按的键高八度：另开一轨写同样的音就是"联键"）：[`english-harpsichord`](instruments/pluck/vcsl/english-harpsichord/)、[`english-harpsichord-lute`](instruments/pluck/vcsl/english-harpsichord-lute/)、[`flemish-harpsichord`](instruments/pluck/vcsl/flemish-harpsichord/)、[`flemish-harpsichord-4`](instruments/pluck/vcsl/flemish-harpsichord-4/)、[`french-harpsichord`](instruments/pluck/vcsl/french-harpsichord/)、[`italian-harpsichord`](instruments/pluck/vcsl/italian-harpsichord/)、[`harpsichord`](instruments/pluck/vcsl/harpsichord/)（库里没写产地），还有拨的索尔特里琴：[`psaltery`](instruments/pluck/vcsl/psaltery/)
- **巴洛克竖笛和文艺复兴管风琴**（`yinse:blow/vcsl/…`；`-vib` 带采样里量到的气颤，`-staccato` 每个音都是短短的一下吐音；管风琴的音栓 `-8`、`-4`、`-4-8`、`-full` 能弹和弦）：[`alto-recorder`](instruments/blow/vcsl/alto-recorder/)、[`alto-recorder-vib`](instruments/blow/vcsl/alto-recorder-vib/)、[`bass-recorder`](instruments/blow/vcsl/bass-recorder/)、[`bass-recorder-vib`](instruments/blow/vcsl/bass-recorder-vib/)、[`renaissance-organ-4`](instruments/blow/vcsl/renaissance-organ-4/)、[`renaissance-organ-8`](instruments/blow/vcsl/renaissance-organ-8/)、[`renaissance-organ-full`](instruments/blow/vcsl/renaissance-organ-full/)、[`soprano-recorder`](instruments/blow/vcsl/soprano-recorder/)、[`tenor-recorder`](instruments/blow/vcsl/tenor-recorder/)、[`tenor-recorder-vib`](instruments/blow/vcsl/tenor-recorder-vib/)、[`soprano-recorder-staccato`](instruments/blow/vcsl/soprano-recorder-staccato/)、[`alto-recorder-staccato`](instruments/blow/vcsl/alto-recorder-staccato/)、[`tenor-recorder-staccato`](instruments/blow/vcsl/tenor-recorder-staccato/)、[`bass-recorder-staccato`](instruments/blow/vcsl/bass-recorder-staccato/)、[`renaissance-organ-4-8`](instruments/blow/vcsl/renaissance-organ-4-8/)
- **拇指琴和越南筝**（`yinse:pluck/vcsl/…`；音准照库里放出来的，不是十二平均律；越南筝能用 `"tremolo": true` 和 `"articulation": "vibrato"`，从它自己的轮指、揉弦采样量出来的）：[`kalimba-kenya`](instruments/pluck/vcsl/kalimba-kenya/)、[`kalimba-tanzania`](instruments/pluck/vcsl/kalimba-tanzania/)、[`mbira-mavembe`](instruments/pluck/vcsl/mbira-mavembe/)、[`mbira-nyamaropa`](instruments/pluck/vcsl/mbira-nyamaropa/)、[`nyunga-nyunga`](instruments/pluck/vcsl/nyunga-nyunga/)、[`dan-tranh`](instruments/pluck/vcsl/dan-tranh/)
- **竖琴和 Strumstick**（`yinse:pluck/vcsl/…`）：[`concert-harp`](instruments/pluck/vcsl/concert-harp/)、[`folk-harp`](instruments/pluck/vcsl/folk-harp/)、[`strumstick`](instruments/pluck/vcsl/strumstick/)
- **槌击乐器、钟和定音鼓**（`yinse:strike/vcsl/…`；一种槌一件；木琴、钟琴、管状钟琴按记谱音高排，响的比键高八度）：[`balafon`](instruments/strike/vcsl/balafon/)、[`balafon-soft`](instruments/strike/vcsl/balafon-soft/)、[`balafon-hard`](instruments/strike/vcsl/balafon-hard/)、[`vibraphone`](instruments/strike/vcsl/vibraphone/)、[`vibraphone-hard`](instruments/strike/vcsl/vibraphone-hard/)、[`xylophone`](instruments/strike/vcsl/xylophone/)、[`xylophone-soft`](instruments/strike/vcsl/xylophone-soft/)、[`xylophone-hard`](instruments/strike/vcsl/xylophone-hard/)、[`marimba`](instruments/strike/vcsl/marimba/)、[`glockenspiel`](instruments/strike/vcsl/glockenspiel/)、[`tubular-glockenspiel`](instruments/strike/vcsl/tubular-glockenspiel/)、[`tubular-bells`](instruments/strike/vcsl/tubular-bells/)、[`tubular-bells-2`](instruments/strike/vcsl/tubular-bells-2/)、[`tubular-bells-3`](instruments/strike/vcsl/tubular-bells-3/)、[`hand-chimes`](instruments/strike/vcsl/hand-chimes/)、[`timpani`](instruments/strike/vcsl/timpani/)、[`timpani-2`](instruments/strike/vcsl/timpani-2/)
- **口琴、陶笛和萨克斯**（`yinse:blow/vcsl/…`；独奏，重叠的音连起来；`-vib` 带采样里量到的颤音，`-staccato` 每个音都是短短的一下）：[`harmonica`](instruments/blow/vcsl/harmonica/)、[`harmonica-vib`](instruments/blow/vcsl/harmonica-vib/)、[`harmonica-f`](instruments/blow/vcsl/harmonica-f/)、[`harmonica-f-vib`](instruments/blow/vcsl/harmonica-f-vib/)、[`harmonica-f-handvib`](instruments/blow/vcsl/harmonica-f-handvib/)、[`harmonica-f-staccato`](instruments/blow/vcsl/harmonica-f-staccato/)、[`chromatic-harmonica`](instruments/blow/vcsl/chromatic-harmonica/)、[`chromatic-harmonica-vib`](instruments/blow/vcsl/chromatic-harmonica-vib/)、[`ocarina`](instruments/blow/vcsl/ocarina/)、[`ocarina-vib`](instruments/blow/vcsl/ocarina-vib/)、[`ocarina-small`](instruments/blow/vcsl/ocarina-small/)、[`ocarina-small-staccato`](instruments/blow/vcsl/ocarina-small-staccato/)、[`saxello`](instruments/blow/vcsl/saxello/)、[`saxello-vib`](instruments/blow/vcsl/saxello-vib/)、[`saxello-staccato`](instruments/blow/vcsl/saxello-staccato/)、[`tenor-sax`](instruments/blow/vcsl/tenor-sax/)、[`tenor-sax-vib`](instruments/blow/vcsl/tenor-sax-vib/)、[`tenor-sax-staccato`](instruments/blow/vcsl/tenor-sax-staccato/)、[`harmonica-f-accented`](instruments/blow/vcsl/harmonica-f-accented/)、[`chromatic-harmonica-accented`](instruments/blow/vcsl/chromatic-harmonica-accented/)（`-accented`：每个音都是短促的重音）
- **钢琴和 FM 键盘**（`yinse:strike/vcsl/…`；松键止音，延音踏板能留住；`tx81z-fm-piano` 比按的键低八度、`tx81z-clavisynth` 高八度，合成器的这两个音色本来就这样）：[`grand-piano-kawai`](instruments/strike/vcsl/grand-piano-kawai/)、[`grand-piano-kawai-legacy`](instruments/strike/vcsl/grand-piano-kawai-legacy/)、[`grand-piano-steinway`](instruments/strike/vcsl/grand-piano-steinway/)、[`upright-piano-knight`](instruments/strike/vcsl/upright-piano-knight/)、[`upright-piano-yamaha`](instruments/strike/vcsl/upright-piano-yamaha/)、[`tx81z-piano`](instruments/strike/vcsl/tx81z-piano/)、[`tx81z-fm-piano`](instruments/strike/vcsl/tx81z-fm-piano/)、[`tx81z-clavisynth`](instruments/strike/vcsl/tx81z-clavisynth/)
- **弓拉和摩擦的**（`yinse:bow/vcsl/…`；索尔特里琴是独奏，颤音琴和酒杯能出和弦；`-spiccato` 每个音都是短短的一弓）：[`bowed-psaltery`](instruments/bow/vcsl/bowed-psaltery/)、[`bowed-psaltery-spiccato`](instruments/bow/vcsl/bowed-psaltery-spiccato/)、[`bowed-vibraphone`](instruments/bow/vcsl/bowed-vibraphone/)、[`wine-glasses`](instruments/bow/vcsl/wine-glasses/)、[`wine-glasses-fast`](instruments/bow/vcsl/wine-glasses-fast/)
- **打击乐**（`yinse:kit/vcsl/…`；一个键一种打法，轻重是这个键上的力度层；GM 里有的照 GM 的键，其余放在 81 以上或 35 以下，键位表在各自的页面上）：[`orchestral-percussion`](instruments/kit/vcsl/orchestral-percussion/)（100 件：大鼓、八面军鼓、通鼓、踩镲、对镲和吊镲、锣、三角铁、铃鼓、牛铃、阿哥哥铃、响棒、木鱼、刹车鼓和别的小件金属、木头）、[`hand-drums`](instruments/kit/vcsl/hand-drums/)（31 件：邦戈、康加、达布卡、框鼓、卡洪、沙锤、拍手）。滚奏、摇、刮、弓拉的没做（写在各自的 meta.json 里）。

### 其他免费 SFZ 音源

从其他免费 SFZ 音源（大多来自 [sfzinstruments](https://github.com/sfzinstruments)）转来的 89 件，由一条命令做出来：[`scripts/sfzlib.py`](scripts/sfzlib.py)。每个目录的 `meta.json` 和 `LICENSE.txt` 写着出处、commit 和许可证；CC BY 的要署名：

- **二胡**（`yinse:bow/karoryfer/…`，CC0；独奏，重叠的音连奏；录音不带颤音，`vibrato_depth` 加）：[`erhu`](instruments/bow/karoryfer/erhu/)、[`erhu-staccato`](instruments/bow/karoryfer/erhu-staccato/)（每个音一个短弓）、[`erhu-sul-tasto`](instruments/bow/karoryfer/erhu-sul-tasto/)（靠指板拉，音色柔）。已知问题：音头和连奏处有录音里没有的低频闷响（引擎的事，记在 [TODO.md](TODO.md)）。
- **弓拉、拨奏的低音**（Karoryfer，CC0）：[`ergo`](instruments/bow/karoryfer/ergo/)（Ergo 电立式贝斯，弓拉，独奏；最低一根弦降到 E0）、[`ergo-pizz`](instruments/pluck/karoryfer/ergo-pizz/)（拨）。两件对比分数都偏高（5-6.5 dB），原因还没找到。
- **拨弦**（`yinse:pluck/karoryfer/…`，CC0）：[`lyre`](instruments/pluck/karoryfer/lyre/)（十弦中世纪里拉琴，指弹）和 [`lyre-nail`](instruments/pluck/karoryfer/lyre-nail/)（指甲弹）、[`hungarian-zither`](instruments/pluck/karoryfer/hungarian-zither/)（匈牙利齐特琴的旋律弦）、[`bass-tagelharpa`](instruments/pluck/karoryfer/bass-tagelharpa/)（低音塔格尔哈帕琴，拨；高音比录音响得久）。
- **电钢琴**（`yinse:strike/…`）：[`cp80`](instruments/strike/gregsullivan/cp80/)（雅马哈 CP80）、[`pianet-t`](instruments/strike/gregsullivan/pianet-t/)（Hohner Pianet T）、[`wurlitzer`](instruments/strike/gregsullivan/wurlitzer/)（Wurlitzer EP200），都是 Greg Sullivan 录的，CC BY 3.0；[`rhodes`](instruments/strike/jlearman/rhodes/)（1977 年的 Rhodes Mark I，Jeff Learman 录，CC BY 4.0）。
- **钢鼓和手碟**（`yinse:strike/…`）：[`steel-drum`](instruments/strike/jlearman/steel-drum/)（C 调半音阶高音钢鼓，Unlicense）、[`hang`](instruments/strike/freepats/hang/)（D 小调手碟，只有它自己的九个音，FreePats，CC0）。
- **手风琴、风笛、人声**（`yinse:blow/…`，CC0）：[`button-accordion`](instruments/blow/freepats/button-accordion/)（Hohner，右手，两组簧片拍频）、[`bagpipe`](instruments/blow/freepats/bagpipe/)（G 调风笛的旋律管）和 [`bagpipe-drones`](instruments/blow/freepats/bagpipe-drones/)（它的两根持续低音管，在旋律下面按住长音）、[`voice-a`](instruments/blow/karoryfer/voice-a/)（男声唱 a，C2-A#3，无颤音；连奏）。
- **手鼓和身体打击乐**（`yinse:kit/karoryfer/…`，CC0；用各音源自己的键位，每件的页面上有键位表）：[`bobobo`](instruments/kit/karoryfer/bobobo/)（加纳的五只鼓）、[`cajon`](instruments/kit/karoryfer/cajon/)（卡洪鼓）、[`body-percussion`](instruments/kit/karoryfer/body-percussion/)（跺脚、拍身体、拍手、响指、弹脸颊：26 种）。
- **西塔琴和沙奈管**（`yinse:pluck/raikar/sitar`、`yinse:blow/raikar/shehnai`；CC0，Narayan Bhagawan Raikar 博士录的，来自 [Discord SFZ GM Bank](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank)）：[`sitar`](instruments/pluck/raikar/sitar/)（C2-G5，录了白键，共鸣弦一起响；滑音用弯音）、[`shehnai`](instruments/blow/raikar/shehnai/)（C3-C6，独奏，连奏）。
- **FreePats 等的另几件**（CC0）：[`ukulele`](instruments/pluck/freepats/ukulele/)（次中音尤克里里，尼龙弦，C4-C6；可以顶替卡瓦金纽）、[`honky-tonk-piano`](instruments/strike/freepats/honky-tonk-piano/)（老立式钢琴，几根弦彼此略不齐）、[`water-glasses`](instruments/strike/freepats/water-glasses/)（按水量调音的水杯，敲）、[`guzheng`](instruments/pluck/sparklecatta/guzheng/)（古筝）、[`squidpipes`](instruments/blow/karoryfer/squidpipes/) 和 [`squidpipes-dirty`](instruments/blow/karoryfer/squidpipes-dirty/)（Karoryfer 的风笛旋律管，干净的和粗的）。
- **合唱**（`yinse:blow/thepok/…`；CC BY 4.0，署名："Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok"；能弹和弦）：每个采样是 3-10 个真人一起唱的声部，四个声部 × 五个无词元音，三个力度：[`choir-soprano-ah`](instruments/blow/thepok/choir-soprano-ah/), [`choir-soprano-oh`](instruments/blow/thepok/choir-soprano-oh/), [`choir-soprano-oo`](instruments/blow/thepok/choir-soprano-oo/), [`choir-soprano-ee`](instruments/blow/thepok/choir-soprano-ee/), [`choir-soprano-eh`](instruments/blow/thepok/choir-soprano-eh/), [`choir-alto-ah`](instruments/blow/thepok/choir-alto-ah/), [`choir-alto-oh`](instruments/blow/thepok/choir-alto-oh/), [`choir-alto-oo`](instruments/blow/thepok/choir-alto-oo/), [`choir-alto-ee`](instruments/blow/thepok/choir-alto-ee/), [`choir-alto-eh`](instruments/blow/thepok/choir-alto-eh/), [`choir-tenor-ah`](instruments/blow/thepok/choir-tenor-ah/), [`choir-tenor-oh`](instruments/blow/thepok/choir-tenor-oh/), [`choir-tenor-oo`](instruments/blow/thepok/choir-tenor-oo/), [`choir-tenor-ee`](instruments/blow/thepok/choir-tenor-ee/), [`choir-tenor-eh`](instruments/blow/thepok/choir-tenor-eh/), [`choir-bass-ah`](instruments/blow/thepok/choir-bass-ah/), [`choir-bass-oh`](instruments/blow/thepok/choir-bass-oh/), [`choir-bass-oo`](instruments/blow/thepok/choir-bass-oo/), [`choir-bass-ee`](instruments/blow/thepok/choir-bass-ee/), [`choir-bass-eh`](instruments/blow/thepok/choir-bass-eh/)。
- **打击乐套件**（用各库自己的键位，列在各套件的页面上）：[`taiko`](instruments/kit/sccollins/taiko/)（日本太鼓；CC BY-SA 4.0）、[`world-percussion`](instruments/kit/freepats/world-percussion/)（弗拉门戈卡洪、邦戈、蛋形沙锤、铃鼓、响板、沙锤、达布卡；CC0）、[`avl-percussion`](instruments/kit/avl/avl-percussion/)（卡洪、木鱼、拍手、响指、邦戈、沙锤、铃鼓、牛铃、响棒、水杯；CC BY-SA 3.0），还有 MuseScore 的行进打击乐（CC0）：[`marching-snare`](instruments/kit/musescore/marching-snare/)、[`marching-snare-line`](instruments/kit/musescore/marching-snare-line/)、[`marching-tenors`](instruments/kit/musescore/marching-tenors/)、[`marching-bass-line`](instruments/kit/musescore/marching-bass-line/)、[`marching-cymbals`](instruments/kit/musescore/marching-cymbals/)。
- **另几架钢琴**（`yinse:strike/…`）：[`osiris-piano`](instruments/strike/karoryfer/osiris-piano/)（三角钢琴，Karoryfer，CC0）、[`headroom-piano`](instruments/strike/bengtnilsson/headroom-piano/)（Yamaha C3 三角钢琴，近距离话筒，Bengt Nilsson 录，CC BY 4.0）、[`splendid-grand-piano`](instruments/strike/akai/splendid-grand-piano/)（施坦威三角钢琴，公有领域）、[`kamoe-upright-piano`](instruments/strike/washiyamagiken/kamoe-upright-piano/)（滨松加茂江艺术中心的立式钢琴，CC BY-SA 4.0）、[`upright-piano-kw`](instruments/strike/freepats/upright-piano-kw/)（客厅里的 Kawai 立式钢琴，FreePats，CC0）。
- **低音提琴和贝斯**（CC0）：D. Smolken 的 [`double-bass-arco`](instruments/bow/dsmolken/double-bass-arco/)（1958 年 Otto Rubner 低音提琴，弓奏，C1-A4；独奏、连音）和 [`double-bass-pizz`](instruments/pluck/dsmolken/double-bass-pizz/)（拨弦，C1-A3）；Karoryfer 的 [`sneakybass`](instruments/pluck/karoryfer/sneakybass/)（低音提琴轻轻地拨）、[`big-little-bass`](instruments/pluck/karoryfer/big-little-bass/)（木贝斯，高把位）、[`growlybass`](instruments/pluck/karoryfer/growlybass/)（Squier Jazz Bass，手指）、[`pastabass`](instruments/pluck/karoryfer/pastabass/)（Squier Bass VI 六弦贝斯）、[`fashionbass`](instruments/pluck/karoryfer/fashionbass/)（五度定弦的贝斯）、[`swagbass`](instruments/pluck/karoryfer/swagbass/)（旧的平缠弦）。
- **吉他**（`yinse:pluck/karoryfer/…`，CC0）：[`archtop-guitar`](instruments/pluck/karoryfer/archtop-guitar/)（弓形面板吉他，话筒录）和 [`archtop-guitar-pickup`](instruments/pluck/karoryfer/archtop-guitar-pickup/)（同一把吉他的拾音器）、[`gretsch-guitar`](instruments/pluck/karoryfer/gretsch-guitar/)（空心电吉他 Gretsch Anniversary，直录）和 [`hofner-guitar`](instruments/pluck/karoryfer/hofner-guitar/)（空心电吉他 Hofner Club，直录）：两把空心电吉他是干的直录信号，后面要接音箱效果。
- **竖琴和陶笛**：[`celtic-harp`](instruments/pluck/versilian/celtic-harp/)（Etherealwinds Harp II CE，C2-A6；CC BY 4.0，署名："Etherealwinds Harp 2 CE by Versilian Studios, CC BY 4.0"）、[`ocarina`](instruments/blow/freepats/ocarina/)（F#4-E6，FreePats，CC0）。
- **鼓组**（用各库自己的键位，列在各套件的页面上；所有话筒按库默认的那样混在一起）：Karoryfer 的（CC0）[`unruly-drums`](instruments/kit/karoryfer/unruly-drums/)（鼓棒）、[`unruly-drums-brushes`](instruments/kit/karoryfer/unruly-drums-brushes/)（鼓刷）、[`big-rusty-drums`](instruments/kit/karoryfer/big-rusty-drums/)、[`swirly-drums`](instruments/kit/karoryfer/swirly-drums/)（行进大鼓当底鼓）、[`gogodze-drums`](instruments/kit/karoryfer/gogodze-drums/)（七十年代的声音）、[`hat-with-the-phat`](instruments/kit/karoryfer/hat-with-the-phat/)（两片叮叮镲做的巨型踩镲）；[`drs-kit`](instruments/kit/drumgizmo/drs-kit/)（摇滚鼓组，CC BY 4.0，署名："DRSKit by the DrumGizmo team and Jes Eiler (DRSDrums), CC BY 4.0"）、[`naked-drums`](instruments/kit/wilkinsonaudio/naked-drums/)（CC BY 4.0，署名："Naked Drums by Wilkinson Audio, CC BY 4.0"）、[`salamander-drums`](instruments/kit/alexanderholm/salamander-drums/)（CC BY-SA 3.0）、[`sams-sonor`](instruments/kit/samgreene/sams-sonor/)（Sonor Force 3001，CC BY-SA 4.0）、[`ludwig-black-cortex`](instruments/kit/samuelsantana/ludwig-black-cortex/)（七十年代末的 Ludwig，MIT）、[`cabasa`](instruments/kit/kinwie/cabasa/)（卡巴萨，CC BY 4.0，署名："Dim Cabasa by kinwie, CC BY 4.0"）。

### Freesound 上的录音

[Freesound](https://freesound.org) 上以 CC0 或 CC BY 发布的单音、单击，按量出来的音高放到键上（或从一段长录音里切出来），由 [`scripts/sfzlib.py`](scripts/sfzlib.py) 转换；[`scripts/freesound.py`](scripts/freesound.py) 能重新下载（要一个免费的 Freesound 账号）并重切。每件的 `meta.json` 列着用到的声音：

- **森巴** [`samba`](instruments/kit/freesound/samba/)（苏尔多开放 / 闷音、卡夏、潘德罗、坦博林开放 / 闷音、阿哥哥、沙铃、奎卡高 / 低；21 件，键 35-82；署名："Samba percussion from Freesound: CWBudde, Paulo_Gonçalves, reinsamba (CC BY 4.0); MeanRaccoon, plotzki, Sassaby, BlueCircleSounds, CamTarn (CC0)"）。
- **塔布拉鼓** [`tabla`](instruments/kit/mmiron/tabla/)（左手 bayan 的击法在键 36-39，右手 dayan 在 48-58；mmiron，CC0）。
- **拨的**：[`gayageum`](instruments/pluck/spt3125/gayageum/)（韩国伽倻琴，23 根弦，C2-D5；CC0）、[`kanun`](instruments/pluck/barisbozkurt/kanun/)（土耳其卡农琴 kanun / qanun，F3-D#6，从一段半音阶里切出来；CC0）、[`baglama`](instruments/pluck/fcerim/baglama/)（短颈萨兹，G2-E4，只取离平均律 30 音分以内的品；CC0）。
- **敲的**：[`celesta`](instruments/strike/pjcohen/celesta/)（钢片琴，G2-G6；CC BY 4.0，署名："Celesta by pjcohen (freesound.org), CC BY 4.0"）、[`music-box`](instruments/strike/folkman/music-box/)（D 调八音盒音梳，D5-E7；CC0）。
- **吹的**：[`harmonium`](instruments/blow/cabledmess/harmonium/)（印度风琴，C2-D5，能弹和弦；CC0）、[`melodica`](instruments/blow/fese/melodica/)（Hohner 口风琴，C4-C6；CC BY 4.0，署名："Melodica by fese (freesound.org), CC BY 4.0"）。

### 其他来源：教堂管风琴的音栓、爪哇甘美兰

- **教堂管风琴，一个音栓一件**（`yinse:blow/palo/…`；CC BY-SA 2.5，要署名，见下；能弹和弦）：瑞典 Bureå 教堂 1967 年 Hammarberg 造的管风琴，Lars Palo 为 GrandOrgue 每根管子都录了，由 [`scripts/organ.py`](scripts/organ.py) 做出来：[`church-organ-principal-8`](instruments/blow/palo/church-organ-principal-8/), [`church-organ-gedakt-8`](instruments/blow/palo/church-organ-gedakt-8/), [`church-organ-octave-4`](instruments/blow/palo/church-organ-octave-4/), [`church-organ-trumpet-8`](instruments/blow/palo/church-organ-trumpet-8/), [`church-organ-mixture`](instruments/blow/palo/church-organ-mixture/), [`church-organ-subbas-16`](instruments/blow/palo/church-organ-subbas-16/)。换音栓 = 把几个音栓放在几条轨上弹同样的音（Principal 8' + Octave 4' + Mixture 是主音栓合奏；Gedakt 8' 单独是柔和的长笛；Trumpet 8' 是簧管）。键照管风琴的习惯（4' 和混合音栓比键高），只有脚键盘的 16' 写它实际响的音高（C1-F3）。署名："Bureå Church organ samples by Lars Palo (familjenpalo.se), CC BY-SA 2.5"。
- **爪哇甘美兰**（`yinse:strike/cdm/…`、`yinse:kit/cdm/gamelan-percussion`；Artistic License 2.0）：葡萄牙波尔图音乐厅（Casa da Música）的甘美兰，Digitopia 录的，由 [`scripts/gamelan.py`](scripts/gamelan.py) 做出来；每件分 pelog、slendro 两套，用这套甘美兰自己的音高（不是十二平均律）：每个音放在离它最近的键上，每件的 meta.json 里有音号 → 键的表和差几音分。萨隆（demung、barung、peking）: [`saron-demung-pelog`](instruments/strike/cdm/saron-demung-pelog/), [`saron-demung-slendro`](instruments/strike/cdm/saron-demung-slendro/), [`saron-barung-pelog`](instruments/strike/cdm/saron-barung-pelog/), [`saron-barung-slendro`](instruments/strike/cdm/saron-barung-slendro/), [`saron-peking-pelog`](instruments/strike/cdm/saron-peking-pelog/), [`saron-peking-slendro`](instruments/strike/cdm/saron-peking-slendro/); 博南： [`bonang-barung-pelog`](instruments/strike/cdm/bonang-barung-pelog/), [`bonang-barung-slendro`](instruments/strike/cdm/bonang-barung-slendro/), [`bonang-panerus-pelog`](instruments/strike/cdm/bonang-panerus-pelog/), [`bonang-panerus-slendro`](instruments/strike/cdm/bonang-panerus-slendro/); 根德尔： [`gender-barung-pelog`](instruments/strike/cdm/gender-barung-pelog/), [`gender-barung-slendro`](instruments/strike/cdm/gender-barung-slendro/), [`gender-panerus-pelog`](instruments/strike/cdm/gender-panerus-pelog/), [`gender-panerus-slendro`](instruments/strike/cdm/gender-panerus-slendro/); 甘邦（木琴）： [`gambang-pelog`](instruments/strike/cdm/gambang-pelog/), [`gambang-slendro`](instruments/strike/cdm/gambang-slendro/); 克农： [`kenong-pelog`](instruments/strike/cdm/kenong-pelog/), [`kenong-slendro`](instruments/strike/cdm/kenong-slendro/); 肯普尔： [`kempul-pelog`](instruments/strike/cdm/kempul-pelog/), [`kempul-slendro`](instruments/strike/cdm/kempul-slendro/)；还有 [`gamelan-percussion`](instruments/kit/cdm/gamelan-percussion/)（大锣 gong ageng、中锣 gong suwukan、kendhang 鼓的几种打法、kethuk、kempyang）。

### 没写许可证的

这些库在 GitHub 上公开放出，但没写许可证（Clavinet 的 README 写的是 "License is unknown"）。维护者决定先收进来；作者或权利人有异议就删（提 issue）。它们的 `meta.json` 写 `"license": "unknown"`，`LICENSE.txt` 里也写明了：用它们做的音乐要发表或商用，请自己先跟来源确认。由 [`scripts/sfzlib.py`](scripts/sfzlib.py) 做出来：

- S. Christian Collins 从老的 GigaSampler 音源转成 SFZ 的（`yinse:…/sccollins/…`）：[`ovation-guitar`](instruments/pluck/sccollins/ovation-guitar/)（Ovation 钢弦木吉他，E2-B4）、[`mandolin`](instruments/pluck/sccollins/mandolin/)（曼陀林，G3-A6）、[`lap-harp`](instruments/pluck/sccollins/lap-harp/)（拨片弹的膝上竖琴，C4-E5）、[`steel-pan`](instruments/strike/sccollins/steel-pan/)（double second 钢鼓，F#3-B5）、[`marimba-terkelsen`](instruments/strike/sccollins/marimba-terkelsen/)（马林巴，C3-C7，三个力度）。
- [`clavinet`](instruments/pluck/jlearman/clavinet/)（Clavinet，F1-E6，五个力度）、[`tanbur`](instruments/pluck/behdad/tanbur/)（库尔德坦布尔，C3-C4）、[`trumpet-fortissimo`](instruments/blow/g8009/trumpet-fortissimo/)（小号，F3-D5，五个力度）、[`fire-lyre`](instruments/pluck/drmarkreuter/fire-lyre/)（小里拉琴，D4-E5）、[`toy-piano`](instruments/strike/drmarkreuter/toy-piano/)（玩具钢琴，C4-F5）、[`low-whistle`](instruments/blow/triyop/low-whistle/)（D 调低音哨笛，D4-F#5）、[`viola-da-gamba`](instruments/bow/bobobo/viola-da-gamba/)（维奥尔琴，弓奏，C3-A4）。

## 效果器的数据

音箱、箱体、踏板的数据也在这个库里（`effects/`），写法和乐器一样是 `yinse:…`。muser 里是算法，这里是每一台设备的数；格式和怎么加一件见 [docs/effects.zh-CN.md](docs/effects.zh-CN.md)。

```bash
muser yinse search amp                  # 看有哪些
muser yinse install amp/freepats/clean  # 装一台音箱（它的箱体一起装）
```

```json
{ "type": "amp", "model": "yinse:amp/freepats/clean", "gain": 5 }
```

| 写法 | 是什么 | 依据 | 许可证 |
|---|---|---|---|
| `yinse:amp/cloudbeer/bass` | [贝斯音箱](effects/amp/cloudbeer/bass/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:amp/cloudbeer/crunch` | [过载音箱（经典摇滚）](effects/amp/cloudbeer/crunch/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:amp/cloudbeer/lead` | [主音音箱](effects/amp/cloudbeer/lead/) | 量出来的 | Apache-2.0 |
| `yinse:amp/freepats/clean` | [清音音箱](effects/amp/freepats/clean/) | 量出来的 | CC0-1.0 |
| `yinse:amp/freepats/metal` | [金属音箱（高增益）](effects/amp/freepats/metal/) | 量出来的 | CC0-1.0 |
| `yinse:cabinet/cloudbeer/bass` | [贝斯箱体](effects/cabinet/cloudbeer/bass/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:cabinet/cloudbeer/stack-4x12` | [封闭式 4x12 箱体](effects/cabinet/cloudbeer/stack-4x12/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:cabinet/freepats/combo-1x12` | [开放式 1x12 箱体](effects/cabinet/freepats/combo-1x12/) | 量出来的 | CC0-1.0 |
| `yinse:pedal/cloudbeer/wah` | [哇音踏板](effects/pedal/cloudbeer/wah/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:pedal/cloudbeer/spring-tank` | [三根弹簧的混响箱](effects/pedal/cloudbeer/spring-tank/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:pedal/cloudbeer/rotary-speaker` | [旋转音箱](effects/pedal/cloudbeer/rotary-speaker/) | 通常的做法，没量过 | Apache-2.0 |
| `yinse:pedal/cloudbeer/germanium-fuzz` | [三个锗管的法兹](effects/pedal/cloudbeer/germanium-fuzz/)，给 `distortion` 用（`"model"`；要 claw-works/muser#5） | 照通常的电路，没量过哪一块 | Apache-2.0 |

每一件旁边的 `meta.json` 里写着依据（`basis`）：对着哪些录音量的、差多少，或者是照这类设备通常的做法定的。

## 目录

```
instruments/
  strike/ pluck/     敲的、拨的：钢琴、竖琴、拨弦、木琴、钟、定音鼓……（格式 muser-yinse-modal）
  blow/ bow/         拖长音的：管乐、簧管、风琴 / 拉弦（muser-yinse-held）
  kit/               打击乐套件：很多件，各占鼓键（muser-yinse-kit）
  <类>/<作者>/<名>/
    <名>.yinse.json  muser yinse extract 的输出
    meta.json        名字、录音来源与许可证、怎么提取的
    README.md        （可选）
effects/
  amp/ cabinet/ pedal/   音箱、箱体、踏板的数据（muser-yinse-amp / -cabinet / -wah / -spring / -rotary）
  <类>/<作者>/<名>/
    <名>.yinse.json  这一台设备的数
    meta.json        名字、是不是量出来的（measured）、依据（basis）、来源与许可证
docs/                提取、精修、效果器数据的格式
scripts/index.py     检查 meta.json，生成 index.json
scripts/vsco.py      从 VSCO 2 CE 做出 instruments/*/vsco/ 的全部乐器
scripts/cello.py     从 Karoryfer x bigcat cello 做出 bow/karoryfer/cello、cello-staccato
scripts/alive.py     做“会自己动”的那批合成器音色
scripts/voices.py    用振荡器做美声的人声（独唱两件，合唱四个声部）、呼麦和泛音歌手·清唱
index.json           全部乐器和效果器数据的清单
local/               中间的录音、处理记录（不进仓库）
```

`yinse:<类>/<作者>/<名>`（作者那一级可以没有）在本机的音色库和 `MUSER_YINSE_PATH` 的每个库里找。

## 许可证

仓库里的脚本和文档：MIT 或 Apache-2.0（任选）。每件乐器、每个效果器的许可证跟随它的来源；`instruments/` 和 `effects/` 下每个目录都有自己的 `LICENSE.txt`：来源、作者、许可证、许可证要你做什么、建议的署名（由 `scripts/index.py` 按 `meta.json` 生成）。大多数是 CC0 或 CC BY（钢鼓是 Unlicense，公有领域）；CC BY、CC BY-SA 的要署名，写法见各自的 `LICENSE.txt`。GPL 的乐器，`LICENSE.txt` 里是条款全文：FreePats 的带着一条例外，用它做的音乐不受 GPL 约束；Kay 五弦班卓（`pluck/flamestudios/kay-banjo`）没有这条例外，用它做的音乐要发表，先看它的条款。

"没写许可证的"那几件许可证不明：作者有异议前先留着，`LICENSE.txt` 里写着，用它们做的音乐要发表，先跟来源确认。
