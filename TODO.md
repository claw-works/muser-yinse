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

## muser-atlas《muser虾编蟹讲》要的乐器（2026-12-14 提的，对照 adecb18）

### 07-02 森巴（第一优先）

免费的单音采样几乎都在 Freesound，下载要登录。维护者定了（2026-12-14）：要登录的先不做。

- [ ] 卡瓦奇尼奥 cavaquinho：**哪里都没有**免费的多采样。替代：FreePats 尤克里里（CC0，C4-C6，尼龙弦，比钢弦的卡瓦奇尼奥软）——等维护者定要不要做成替代
- [-] 潘德罗（要登录，先不做） pandeiro（kit）：[Freesound CWBudde 1933](https://freesound.org/people/CWBudde/packs/1933/)（CC BY 4.0：三只鼓 × 拇指低音 / 拍 / 点，9 下）、[MeanRaccoon 45151](https://freesound.org/people/MeanRaccoon/packs/45151/)（CC0，要切）、Paulo_Gonçalves 11555（CC BY，有一段铃片抖动）。没有单独的铃片抖动
- [-] 苏尔多 surdo：没有开放 / 闷音成对、也没有第一 / 第二苏尔多两个音高的免费录音（只有一下处理过的 CC0 单击、几下 alfaia）。先不做，除非接受"凑"
- [-] 坦博林（要登录，先不做） tamborim：MeanRaccoon 45151（CC0，两只鼓的整段击打，要切；开放 / 闷音没标）
- [-] 奎卡（要登录，先不做） cuíca：[Freesound reinsamba 1339](https://freesound.org/people/reinsamba/packs/1339/)（CC BY 4.0，13 段尖叫声）、Commons Cuica01 / 02（CC BY-SA 3.0，不用登录）。只能做成几个单音，在 muser 里用弯音滑
- [ ] 七弦吉他 / 低到 B1 的尼龙弦吉他：没有。最低的是 Freesound Kyster 7398（CC BY 4.0，降 D 到 D2）。替代：把现有尼龙弦吉他最低几个录音移调补到 B1（标明是移调的）——等维护者定
- [ ] 同时找到的：阿哥哥铃 20 层力度（pjcohen 23370，CC BY）、caixa（Sassaby 28352，CC0）、chocalho（CamTarn 31232，CC0）、repinique（BeppeB，CC0）。库里 `kit/vcsl/orchestral-percussion` 已有阿哥哥（67/68）、沙锤类

### 管风琴分音栓（第二优先）

- [x] 瑞典 Bureå 教堂管风琴（Lars Palo，CC BY-SA 2.5 瑞典；scripts/organ.py）：`blow/palo/church-organ-principal-8`（1.35 dB）、`-gedakt-8`（1.44）、`-octave-4`（1.48）、`-trumpet-8`（1.89）、`-mixture`（5.08，偏高，没细查）、`-subbas-16`（1.57，写实际音高 C1-F3）
- [ ] 同一个作者的 Norrfjärden（CC BY-SA 4.0，巴洛克风格，2 GB）、Piteå（法式簧管）可以再做一套；Sonus Paradisi、Piotr Grabowski、virtual-organs.nl 都禁止再分发或商用，不收

### 以后几卷

- [x] 西塔琴 `pluck/raikar/sitar`（4.36 dB）、沙奈管 `blow/raikar/shehnai`（0.79 dB）：Discord SFZ GM Bank 里写着 CC0 的两件（scripts/sfzlib.py）
- [x] 甘美兰（Casa da Música，Artistic 2.0；scripts/gamelan.py）：萨隆三种、博南两种、根德尔两种、甘邦、克农、肯普尔，各 pelog / slendro（20 件，1.85-4.41 dB），加一套锣鼓 `kit/cdm/gamelan-percussion`（4.17 dB）。音高用它自己的，不是平均律，meta 里有音号 → 键的表
- [-] 塔布拉 tabla（mmiron 8162 CC0 26 种击法 + ajaysm CC BY）、坦普拉 tanpura（luckylittleraven CC0）、乌德琴 oud（hammondman CC0，G2-F5 约 12 个音，来路没写）、卡农琴 qanun（barisbozkurt 211133 CC0，一整段要切）：都在 Freesound，要登录，先不做
- [-] 鲁特琴 lute、雅乐的筚篥 / 龙笛、滑棒吉他、恰朗戈、里克手鼓 riq：没找到能收的单音采样（riq 的替代：FreePats World Percussion 的铃鼓、darbuka，CC0）
- [-] 科拉琴 kora：只有 [SP-Kora](https://github.com/NeoSoundFonts/SP-Kora)（CC0）的 4 个音高（F#2-C#3），撑不起 21 根弦的音域，不做
- [~] 雅乐的笙 shō：用库里的 `blow/commons/soprano-sheng`（E3-B6，能弹和弦）顶替可以：同是自由簧、竹管，shō 的音域 A4-F#6 在里面；合竹（aitake）就是 5-6 个音的和弦。差别：shō 声音更柔、几乎没有起音，换和弦时音一个个挪过去（te-utsuri）——在 muser 里 `attack` 调到 3-5、和弦里的音错开几十毫秒进出
- [-] 图瓦呼麦：做不成单音采样（一个人同时唱基音和泛音旋律），不做

## 已经收了的其他来源

VSCO 2 CE（CC0）· Virtuosity Drums（CC0）· MuldjordKit（CC BY 4.0）· Tchimera（CC BY-SA 4.0）· Salamander Grand（CC BY 3.0）· Meta Open Sound（CC0）·
FreePats：西班牙古典吉他（CC0）、FSBS 电吉他（CC0）、FSS 钢弦吉他（GPL + 例外）· Karoryfer：Bear Sax、Weresax、War Tuba、Meatbass、Black And Blue Basses、Emilyguitar、bigcat cello（CC0）·
Ixox Flute（CC BY 4.0）· MTG Solo Sax（CC BY 4.0）· ganjo（CC0）· FlameStudios Kay 五弦班卓（GPL，无例外）· Wikimedia Commons 笙（CC0）·
scripts/sfzlib.py 转的 22 件（2026-12-13）：Karoryfer 的二胡、里拉琴、齐特琴、塔格尔哈帕琴、Ergo、人声、bobobo / 卡洪 / 身体打击乐（CC0），FreePats 的手风琴、手碟、风笛（CC0），
Greg Sullivan 电钢琴三件（CC BY 3.0），Jeff Learman 的 Rhodes（CC BY 4.0）和钢鼓（Unlicense）·
Discord SFZ GM Bank 的西塔琴、沙奈管（CC0）· Bureå 教堂管风琴 6 个音栓（Lars Palo，CC BY-SA 2.5）· Casa da Música 甘美兰 21 件（Artistic 2.0）

## 待查、待转的其他来源

2026-12-13 调研的结果（完整的表和许可证原文的出处在本机 `local/survey-sfzinstruments.md`、`local/survey-other.md`，不进仓库）。
Freesound 的下载要登录（账号或 API key），转之前要先解决这一步。

### 要转（按优先级，独特的音色在前）

- [x] 二胡 · [sfzinstruments/aliexpress-erhu](https://github.com/sfzinstruments/aliexpress-erhu) · CC0 · bow （scripts/sfzlib.py：erhu、erhu-staccato、erhu-sul-tasto；SFZ 比实际高八度放，已按谐波放回；有低频闷响，见上）
- [x] 匈牙利齐特琴 · [sfzinstruments/hungarian_zither](https://github.com/sfzinstruments/hungarian_zither) · CC0 · pluck （hungarian-zither，旋律弦 G4-C7）
- [ ] 伽倻琴（23 根弦各一个音）· [Freesound spt3125 kayageum1](https://freesound.org/people/spt3125/packs/1534/) · CC0 · pluck
- [x] 甘美兰（Casa da Música，两种音阶、281 下）· [Freesound Digitopia_CdM](https://freesound.org/people/Digitopia_CdM/packs/16058/) · CC BY · strike / kit —— 用了 GitHub 上的同一套（digitopia/CDM-GAMELAN-SAMPLE-LIBRARY，Artistic 2.0，不用登录）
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
- [x] 西塔琴、Shehnai · [sfzinstruments/Discord-SFZ-GM-Bank](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank)（只取文件头写着 CC0 的这两件）· pluck / blow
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
