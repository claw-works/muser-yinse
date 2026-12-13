# TODO：待转换的音源

这个库要收的音源、做到哪了、为什么不做。每做完一件，在这里打勾，并在 README 的表里加上它。
许可证的规矩见 [CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)：允许再分发和衍生作品的（CC0、CC BY、CC BY-SA、公有领域、MIT / Apache、GPL）才收；
禁止商用（NC）、禁止演绎（ND）、"免费但不许再分发"、CC Sampling+、商业音源的 EULA 都不收。

状态：`[x]` 做完 · `[ ]` 要做 · `[~]` 做了一部分 / 有问题待定 · `[-]` 不做（写明原因）

## 待定的问题

- [~] **共鸣（resonance）估计**：提取器把"弦的共鸣"夹在 0.3，对不和谐的鼓（定音鼓）和带响片的姆比拉太长，
  `trim_to_recordings` 只好把分音压短。设成 0 时：VCSL timpani 5.02→3.41 dB、timpani-2 4.70→2.63、nyunga-nyunga 4.52→3.58、kalimba-kenya 1.99→1.69；
  VSCO timpani 也是 0.3。改提取器的事，等和 muser 作者商量。
  VCSL 施坦威三角钢琴（3.86 dB）中音区也是这样：58 号键原录音 0.5 s 时降 9 dB，提取出来降 14-16 dB。
- [~] **muser 引擎：solo 模式换音有"啪"声**：`yinse:bow/vsco/violin` 加 `"solo": 1`、速度 230 的八分音符，每次换音 3-7 ms 的点击（150 Hz 以下有能量）；
  不开 solo 就没有，音符重叠也去不掉。不是音色表的问题，等转给 muser 作者。
- [~] **64 个分音的上限**：镲、锣做出来偏薄（orchestral-percussion 的 meta.json 里写了）。不改提取器，记着。

## VCSL（Versilian Community Sample Library，CC0）

- [x] 第一批 16 件、第二批 46 件（含两套打击乐）
- [x] 第三批（scripts/vcsl.py）：钢琴 5 件（河合、河合旧录、施坦威 B、Knight 立式、雅马哈立式）、TX81Z 三个音色、羽管键琴（无名）、
  索尔特里琴（拨、长弓、跳弓）、弓拉颤音琴、摩擦酒杯（慢、快）、文艺复兴管风琴 4'+8'、口琴重音 2 件、竖笛吐音 4 件（共 22 件，VCSL 合计 84 件）。
  弓拉索尔特里琴是库里最不像的弓拉乐器（每个音 5-8 dB），TX81Z FM Piano 比键低八度、Clavisynth 高八度（音色本来如此），都写在各自的 meta.json 里
- [ ] 定音鼓滚奏（Timpani 1 - Roll）：作为 `timpani` 的 tremolo 动作加进去（等共鸣的事定了再一起重做 timpani）
- [-] Pipe Organ：和 VSCO 的管风琴是同一批录音（65/65 个文件一样），已有 `blow/vsco/organ-*`
- [-] Didgeridoo：库里只有"吠声"和整段的乐句，没有单音
- [-] Dan Tranh - Gliss / FX、Timpani 2 - All Samples（和 Scale 重复）、各种 Keyswitch（只是把别的 SFZ 合在一起）
- [ ] 音效类（不是乐器的单音）：Ball Whistle、Train Whistle (Toy)、Siren、Flexatone、Ocean Drum、Bell Tree、Mark Trees、Ratchet——
  滚奏、摇、刮的按规矩不做；哨子、汽笛是"一下"，可以做成一套 `kit/vcsl/sound-effects`，先放着

## 已经收了的其他来源

VSCO 2 CE（CC0）· Virtuosity Drums（CC0）· MuldjordKit（CC BY 4.0）· Tchimera（CC BY-SA 4.0）· Salamander Grand（CC BY 3.0）· Meta Open Sound（CC0）·
FreePats：西班牙古典吉他（CC0）、FSBS 电吉他（CC0）、FSS 钢弦吉他（GPL + 例外）· Karoryfer：Bear Sax、Weresax、War Tuba、Meatbass、Black And Blue Basses、Emilyguitar、bigcat cello（CC0）·
Ixox Flute（CC BY 4.0）· MTG Solo Sax（CC BY 4.0）· ganjo（CC0）· FlameStudios Kay 五弦班卓（GPL，无例外）· Wikimedia Commons 笙（CC0）

## 待查、待转的其他来源

（见下面各表；许可证一栏是核实过的说法。）
