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
  弓拉的独奏乐器更明显：karoryfer 二胡（`bow/karoryfer/erhu*`）每个音起音后 0.1-0.2 s 就有一下（比整体低 17 dB），两个音连着时 erhu-sul-tasto 到 +2 dB；
  原录音 120 Hz 以下什么都没有。提取出来的起音过冲很大（`onset` +10.6 / +18 dB，干净的 VSCO 小提琴是 +5.9）。吹的独奏（萨克斯、长笛、竖笛）没有。
- [~] **几件对比分数偏高、原因待查**（不改提取器，记着）：Ergo 电立式贝斯 ergo 6.49 dB / ergo-pizz 5.20 dB（音高对、长时间频谱 150 Hz 以上差 1 dB 内、包络也对得上）；
  bass-tagelharpa 6.01 dB（D3 以上原录音半秒降 50 dB，提取出来只降 8-20 dB）。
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
Ixox Flute（CC BY 4.0）· MTG Solo Sax（CC BY 4.0）· ganjo（CC0）· FlameStudios Kay 五弦班卓（GPL，无例外）· Wikimedia Commons 笙（CC0）·
scripts/sfzlib.py 转的 22 件（2026-12-13）：Karoryfer 的二胡、里拉琴、齐特琴、塔格尔哈帕琴、Ergo、人声、bobobo / 卡洪 / 身体打击乐（CC0），FreePats 的手风琴、手碟、风笛（CC0），
Greg Sullivan 电钢琴三件（CC BY 3.0），Jeff Learman 的 Rhodes（CC BY 4.0）和钢鼓（Unlicense）

## 待查、待转的其他来源

2026-12-13 调研的结果（完整的表和许可证原文的出处在本机 `local/survey-sfzinstruments.md`、`local/survey-other.md`，不进仓库）。
Freesound 的下载要登录（账号或 API key），转之前要先解决这一步。

### 要转（按优先级，独特的音色在前）

- [x] 二胡 · [sfzinstruments/aliexpress-erhu](https://github.com/sfzinstruments/aliexpress-erhu) · CC0 · bow （scripts/sfzlib.py：erhu、erhu-staccato、erhu-sul-tasto；SFZ 比实际高八度放，已按谐波放回；有低频闷响，见上）
- [x] 匈牙利齐特琴 · [sfzinstruments/hungarian_zither](https://github.com/sfzinstruments/hungarian_zither) · CC0 · pluck （hungarian-zither，旋律弦 G4-C7）
- [ ] 伽倻琴（23 根弦各一个音）· [Freesound spt3125 kayageum1](https://freesound.org/people/spt3125/packs/1534/) · CC0 · pluck
- [ ] 甘美兰（Casa da Música，两种音阶、281 下）· [Freesound Digitopia_CdM](https://freesound.org/people/Digitopia_CdM/packs/16058/) · CC BY · strike / kit
- [x] 按键手风琴 · [FreePats Button Accordion HN](https://freepats.zenvoid.org/Organ/accordion.html) · CC0 · blow （button-accordion，两组簧片按 `--ensemble 2` 做）
- [x] 手碟（Hang D 小调）· [FreePats Hang](https://freepats.zenvoid.org/ChromaticPercussion/hang.html) · CC0 · strike （hang，只有九个音）
- [x] 中世纪里拉琴（10 个音高）· [sfzinstruments/cithara-barbarica](https://github.com/sfzinstruments/cithara-barbarica) · CC0 · pluck （lyre、lyre-nail，E4-A5）
- [x] 低音塔格尔哈帕琴（拨）· [sfzinstruments/Karoryfer.HorsePulse](https://github.com/sfzinstruments/Karoryfer.HorsePulse) · CC0 · pluck （bass-tagelharpa，6.01 dB：D3 以上提取出来比录音响得久，提取器的事，记在 meta 里）
- [x] 钢鼓 · [sfzinstruments/jlearman.SteelDrum](https://github.com/sfzinstruments/jlearman.SteelDrum) · Unlicense · strike （steel-drum；高音区最轻那层里别的音的共鸣比本音还响，录音本来如此）
- [x] 电钢琴：Yamaha CP80、Hohner Pianet T、Wurlitzer EP200 · [sfzinstruments/GregSullivan.E-Pianos](https://github.com/sfzinstruments/GregSullivan.E-Pianos) · CC BY · strike （cp80、pianet-t、wurlitzer）
- [x] Rhodes Mark I · [sfzinstruments/jlearman.jRhodes3d](https://github.com/sfzinstruments/jlearman.jRhodes3d) · CC BY 4.0（仓库的 LICENSE 2026-11-22 从 NC 改过来的，官网还写着 NC：以仓库为准，记下提交）· strike （rhodes，commit 4508215）
- [ ] 钢片琴 celesta · [Freesound pjcohen](https://freesound.org/people/pjcohen/packs/23108/)（CC BY，49 个音）、[stamperadam](https://freesound.org/people/stamperadam/packs/6166/)（CC0，轻重两层）· strike
- [ ] 八音盒 · [Freesound folkman](https://freesound.org/people/folkman/packs/4540/)（CC0）、[UbikPhonik](https://freesound.org/people/UbikPhonik/packs/11206/)（CC BY）· strike
- [ ] 印度风琴 harmonium · [Freesound cabled_mess](https://freesound.org/people/cabled_mess/packs/29512/) · CC0 · blow
- [ ] 西塔琴、Shehnai · [sfzinstruments/Discord-SFZ-GM-Bank](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank)（只取文件头写着 CC0 的这两件）· pluck / blow
- [ ] 土耳其萨兹 baglama（含微分音）· [Freesound fcerim](https://freesound.org/people/fcerim/packs/40093/) · CC0 · pluck
- [ ] 塔布拉鼓 · [Freesound mmiron](https://freesound.org/people/mmiron/packs/8162/)（CC0，26 种击法）+ [ajaysm](https://freesound.org/people/ajaysm/packs/10737/)（CC BY）· kit
- [~] 风笛 · [FreePats Bagpipe](https://freepats.zenvoid.org/Ethnic/bagpipe.html)（CC0）、[sfzinstruments/karoryfer.squidpipes](https://github.com/sfzinstruments/karoryfer.squidpipes)、[karoryfer.cowsynth](https://github.com/sfzinstruments/karoryfer.cowsynth)（CC0）· blow —— FreePats 的做了（bagpipe 旋律管、bagpipe-drones 持续低音管），squidpipes 还没做
- [ ] 晶体管风琴 Unitra · [sfzinstruments/karoryfer.caveman-cosmonaut](https://github.com/sfzinstruments/karoryfer.caveman-cosmonaut) · CC0 · blow
- [ ] 锣 tam-tam（15 个力度）· [Freesound pjcohen](https://freesound.org/people/pjcohen/packs/23301/) · CC BY · strike / kit
- [ ] 扬琴类 hammered dulcimer · [Freesound iternetcone](https://freesound.org/people/iternetcone/packs/19445/) · CC BY · strike
- [x] 电立式贝斯（拨、弓）· [sfzinstruments/karoryfer.ergo](https://github.com/sfzinstruments/karoryfer.ergo) · CC0 · pluck / bow （ergo 6.49 dB、ergo-pizz 5.20 dB：音高对、长时间的频谱差 1 dB 内，分数为什么高还没查出来）
- [ ] 西非鼓 djembe / dunun · Hydrogen circAfrique v4 · CC BY-SA 3.0 · kit
- [x] 加纳 bobobo 鼓 · [sfzinstruments/karoryfer.gogodze-phu-vol-i](https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i) · CC0 · kit （bobobo 9 种；同一个库里的卡洪鼓也做了：cajon，只用电容话筒那一路，手指滚奏没做）
- [ ] 口弦、敲水杯、老钢琴（honky-tonk）、尤克里里、世界打击乐 · FreePats（都是 CC0）
- [x] 人声"啊"· [sfzinstruments/legato_vocal_tutorial](https://github.com/sfzinstruments/legato_vocal_tutorial) · CC0 · blow （voice-a：文件名和键都比实际高八度，按谐波放回 C2-A#3，8.05→2.81 dB）
- [~] 身体打击乐、巨型踩镲 · sfzinstruments/body_percussion、Karoryfer.TheHatWithThePhat · CC0 · kit —— 身体打击乐做了（body-percussion，26 种），巨型踩镲还没做
- [ ] 再往后：sfzinstruments 里其余的钢琴、吉他、贝斯、鼓组（和库里重复多）；DrumGizmo 的 CrocellKit、Aasimonster 等（CC BY 4.0）；
  玩具钟琴、玩具甘美兰、口风琴；爱荷华大学 MIS（crotales、tam-tam、中音 / 低音长笛）；NSynth（CC BY 4.0，16 kHz）

### 不清楚，先不收（要问作者或再查）

- [ ] S. Christian Collins 转的 11 套 GigaSampler 老音源，哪里都没写许可证：Terkelsen 曼陀林和马林巴、克鲁姆管、膝上竖琴、教堂管风琴、羽管键琴、Ovation 吉他、钢鼓等
- [ ] EthanWiner.Soundfonts（"royalty free, use in any way"，没有具体许可证）· SMDrums（只说 free）· 爱荷华大学 MIS（"可以下载用于任何项目，没有限制"，没写能不能再分发衍生数据）
- [ ] GeneralUser GS、FluidR3、MuseScore_General：自己的许可证是 MIT 之类，但有一部分采样来源不明
- [ ] Hydrogen 里只写了 "GPL"、没写版本和例外的鼓组；Freesound 上 Hypnotriod 的笛子（来源不明，有些半音是移调出来的）
- [ ] 没查到的：linuxaudio.org 的存档（许可证在 .7z 里，本机没有 7z）、musical-artifacts.com（要手动浏览）

### 不收

- [-] G-Town 教堂（CC Sampling+）· Maestro Concert Grand（保留所有权利）· Rickenbacker 4001（改过的 CC BY-NC-SA，禁止放进采样库）· Kudu 号角（禁止收进合集）
- [-] Philharmonia（不许原样提供）· Sonatina（CC Sampling+）· Pianobook（EULA 禁止再分发）· Amethyst Grand（CC BY-ND）· Dehli Musikk（采样是付费的）
- [-] Freesound 上 tarane468 的二胡、kankles、竖琴、乌德琴（录的是免费 VST 和 Motif 的音色，不是真乐器，版权不清）
- [-] 没找到能收的单音采样：古筝、琵琶、扬琴、三弦、筝（koto）、三味线、乌德琴、特雷门琴（Wikimedia Commons 只有演奏录音）
