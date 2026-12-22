#!/usr/bin/env python3
"""别的 SFZ 音源（不是 VCSL、VSCO 的）→ yinse。每件一条，写在下面的 LIBS 里：来源、许可证、用哪个 SFZ（或它 #include 的映射文件）、怎么取。

    python3 scripts/sfzlib.py <名字…>          # 不写名字 = 全做
    SAMPLES=~/Music/Samples（默认）：每个来源 git clone 到 $SAMPLES/<dir> 下（见各条的 url）

和 scripts/vcsl.py 的第二批同一个做法：
  - 每个键、每个力度层取第一个轮换（seq_position=1）；松键的（trigger=release）、只在某个 CC 下才响的不用；
  - 音量 = SFZ 的 volume + 力度的平方（amp_veltrack 写了 0 就不跟力度）；敲、拨的记在层的正中间，长音的记在层的下沿和上沿；
  - tune 照 SFZ（把采样率乘 2^(tune/1200)，数据不动），但把音推得更远的不照它；offset 照它；
  - 敲、拨的 ampeg_release 不超过 2 秒就 `--release` 它；
  - `shift`：SFZ 把采样放在比实际低几个八度的键上（靠它自己的"八度"控制器挪回来）时，这里放回实际的音高（量谐波定的，不信文件名），写在 meta 里；
  - CC 条件按默认值判断（<control> 的 set_ccN，没写的是 0）；`cc`：替库定几个 CC 的默认值（选话筒之类）；
  - 套件（KITS）：`auto` 自动取键和名字；`cc_defaults` CC 条件按默认值判断而不是一律不要；`mics_on` 把当门用的话筒音量 CC 全开；`hdcc` 门照 set_hdccN 的默认值开关（DRSKit：串音默认关着，用 `mics_on` 会把它们全打开）；`pans` 照库里的声像摆各路单声道的话筒；`switches` 只要键位开关默认的那种打法；`hat_chokes` 合上的踩镲掐断每一个开着的；
    `mix` 同一下的几路话筒加在一起；`aria_labels` 用 master_label / group_label 当名字；`strip` 名字里去掉的部分（正则）；`rename` {键: 名字}。
Freesound 的录音（scripts 外的 local/fs.py 下载、local/fs_sfz.py 按量出的音高写成 SFZ，放在 $SAMPLES/freesound 下）也走这里，每条的 url 是 Freesound 的页面。"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, warnings
import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcsl import cents_off, NAMES, load_any, note_levels  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.expanduser(os.environ.get("SAMPLES", "~/Music/Samples"))
KAR = dict(author="Karoryfer Samples (D. Smolken)", license="CC0-1.0")
FP = dict(license="CC0-1.0")

# 名字: dict(fam, owner, dir（$SAMPLES 下）, sfz（相对 dir）, base（采样路径相对的目录，默认 sfz 所在的目录）, mode=modal|held, en, zh, opts, shift, title, url, author, license, note, keep(region)->bool, strokes, stroke_base)
ERHU_KNOWN = ' Known problem (muser 0.9 engine or extractor, reported, not fixed here): rendered notes carry low-frequency thumps that the recordings do not have (they have nothing below 120 Hz): about 17 dB below the overall level 0.1-0.2 s into every note, and on slurs between touching notes much louder (up to +2 dB on erhu-sul-tasto). The extracted attack overshoot is large (`onset` +10.6 dB, +18 dB on sul tasto; the VSCO violin, which renders clean, has +5.9 dB).'

LIBS = {
    "erhu": dict(known=True, fam="bow", owner="karoryfer", dir="aliexpress-erhu", sfz="Programs/modules/maps/erhu_sus_map.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.03"],
                 en="Erhu (a cheap one, played by a violinist), long bows", zh="二胡（长弓）",
                 shift_note=" (the file names are an octave above that: erhu_d5 sounds D4, the open inner string)", title="aliexpress-erhu (SFZ, long samples: erhu_sus_map.sfz)", url="https://github.com/sfzinstruments/aliexpress-erhu", **KAR,
                 note=" Recorded straight (the library adds its vibrato with an LFO): muser's `vibrato_depth` adds it here. One dynamic: the library's dynamics are a CC1 volume, not recordings."),
    "erhu-staccato": dict(known=True, fam="bow", owner="karoryfer", dir="aliexpress-erhu", sfz="Programs/modules/maps/erhu_sus_map.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.03"],
                          strokes="Programs/modules/maps/erhu_stac_map.sfz", stroke_base="erhu",
                          en="Erhu, short bows", zh="二胡（短弓）",
                          title="aliexpress-erhu (SFZ, long and short samples: erhu_sus_map.sfz, erhu_stac_map.sfz)", url="https://github.com/sfzinstruments/aliexpress-erhu", **KAR),
    "erhu-sul-tasto": dict(known=True, fam="bow", owner="karoryfer", dir="aliexpress-erhu", sfz="Programs/modules/maps/erhu_st_map.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.03"],
                           en="Erhu, sul tasto (bowed over the neck end: softer, fewer high partials)", zh="二胡（靠指板拉，音色柔）",
                           title="aliexpress-erhu (SFZ, sul tasto samples: erhu_st_map.sfz)", url="https://github.com/sfzinstruments/aliexpress-erhu", **KAR),
    "hungarian-zither": dict(fam="pluck", owner="karoryfer", dir="hungarian_zither", sfz="Programs/mappings/mel.sfz", base="Programs", shift=24, opts=["--release", "0.3"],
                             en="Hungarian zither (a prime zither in G), the melody strings plucked", zh="匈牙利齐特琴（旋律弦，拨）",
                             title="hungarian_zither (SFZ, melody samples: mappings/mel.sfz)", url="https://github.com/sfzinstruments/hungarian_zither", **KAR,
                             note=" Melody strings only: the library's down and up strums (all strings, drones included, one per key) are not single notes and are not made here. Notes stop 0.3 s after they end, as the library's melody program does."),
    "button-accordion": dict(fam="blow", owner="freepats", dir="button-accordion-HN", sfz="PRESET Button Accordion HN tuned.sfz", mode="held", opts=["--ensemble", "2"],
                             en="Button accordion (Hohner), treble side", zh="按键手风琴（Hohner，右手）",
                             title="Button Accordion HN (FreePats, SFZ+FLAC 2024-03-29, \"PRESET Button Accordion HN tuned.sfz\")", url="https://freepats.zenvoid.org/Organ/accordion.html",
                             author="recorded by Jeff Stauffer; samples processed and sound bank made by michael02022 for the FreePats project", **FP,
                             note=" Every note sounds two reeds of about the same strength, a few hertz apart (122/123 Hz on B2, 291/295 Hz on D4, 518/525 Hz on C5): the accordion's beating. It is extracted as an ensemble of two (`--ensemble 2`), as far apart as measured; the beats do not fall at the same moments as in the recordings, which the frame-by-frame comparison counts (6.0 dB as one voice, 4.6 dB as two)."
                                  " Seventeen sampled pitches, B2-G5 (the file names are an octave above the key, the library maps them so); the notes between are muser's. The release samples (the bellows closing) are not used."),
    "hang": dict(fam="strike", owner="freepats", dir="hang-D-minor", sfz="Hang-D-minor 20220330.sfz",
                 en="Hang (handpan) in D minor, played with the hands", zh="手碟（Hang，D 小调）",
                 title="Hang D minor (FreePats, SFZ+FLAC 2022-03-30)", url="https://freepats.zenvoid.org/ChromaticPercussion/hang.html",
                 author="hang played by Mar; recorded by Gonzalo and Roberto (roberto@zenvoid.org) for the FreePats project", **FP,
                 note=" Only the hang's own nine notes are recorded (A3 D4 E4 F4 G4 A4 Bb4 C5 D5; the library's README also lists C4, which is not in it); the library leaves the other keys silent, because every note carries the others resonating in D minor and shifting it would shift that chord too. "
                      "muser fills the other keys from the nearest recorded note anyway: keep to the nine. The first of each note's five random takes is used. Notes ring on (the library releases them in 8 s)."),
    # ---- 第二批（2026-12-13）----
    "lyre": dict(fam="pluck", owner="karoryfer", dir="cithara-barbarica", sfz="Programs/02-cithara_barbarica_finger.sfz", base="Programs", shift=12,
                 en="Cithara barbarica (a ten-string medieval lyre, metal strings), plucked with the fingers", zh="中世纪里拉琴（十弦，金属弦，指弹）",
                 title="cithara-barbarica (SFZ, 02-cithara_barbarica_finger.sfz, commit a47c10d)", url="https://github.com/sfzinstruments/cithara-barbarica", **KAR,
                 note=" Ten strings, ten pitches (E4 F#4 G#4 B4 C#5 D#5 E5 F#5 G#5 A5; the top string's file is named b5 but it is tuned to A, as the library maps it): the keys between are muser's, from the neighbouring strings."),
    "lyre-nail": dict(fam="pluck", owner="karoryfer", dir="cithara-barbarica", sfz="Programs/03-cithara_barbarica_nail.sfz", base="Programs", shift=12,
                      en="Cithara barbarica (a ten-string medieval lyre), plucked with the nails", zh="中世纪里拉琴（指甲弹）",
                      title="cithara-barbarica (SFZ, 03-cithara_barbarica_nail.sfz, commit a47c10d)", url="https://github.com/sfzinstruments/cithara-barbarica", **KAR,
                      note=" Ten strings, ten pitches (E4-A5, the same tuning as `lyre`): the keys between are muser's, from the neighbouring strings."),
    "bass-tagelharpa": dict(fam="pluck", owner="karoryfer", dir="Karoryfer.HorsePulse", sfz="Programs/03-pluck.sfz", base="Programs", keep=lambda r, k: "/fx/" not in r["_path"].replace("\\", "/"),
                            en="Bass tagelharpa (a bowed lyre with horsehair strings), plucked", zh="低音塔格尔哈帕琴（马尾弦，拨）",
                            title="Horse Pulse (SFZ, 03-pluck.sfz, commit 6f4749d)", url="https://github.com/sfzinstruments/Karoryfer.HorsePulse", **KAR,
                            note=" The library's scrapes, nail plucks, flams and effects are not made here. Known: from D3 up the recordings die away fast (about 50 dB down in half a second) but the extracted notes ring on much longer (only 8-20 dB down), so those notes compare at 5-18 dB and the mean is high; the low notes compare at about 1 dB. An extractor matter (the decay fit on these short, noisy horsehair notes), left for muser."),
    "steel-drum": dict(fam="strike", owner="jlearman", dir="jlearman.SteelDrum", sfz="jSteelDrum.sfz",
                       en="Steel drum (a chromatic C tenor pan)", zh="钢鼓（C 调高音钢鼓）",
                       title="jSteelDrum version 2 (SFZ, jSteelDrum.sfz, commit dc15a36)", url="https://github.com/sfzinstruments/jlearman.SteelDrum", author="Jeff Learman", license="Unlicense",
                       note=" The first of each layer's random takes is used. On the softest layer of the upper notes the other pan notes ringing in sympathy are as loud as the struck note or louder (as recorded: Bb5 soft is mostly 263-347 Hz), so those notes sound blurred; the louder layers are clean."),
    "cp80": dict(fam="strike", owner="gregsullivan", dir="GregSullivan.E-Pianos", sfz="CP80/CP80.sfz",
                 en="Yamaha CP80 electric grand piano", zh="雅马哈 CP80 电三角钢琴",
                 title="E-Pianos: Yamaha CP80 (SFZ, CP80.sfz, commit 8c3e581)", url="https://github.com/sfzinstruments/GregSullivan.E-Pianos", author="Greg Sullivan", license="CC-BY-3.0"),
    "pianet-t": dict(fam="strike", owner="gregsullivan", dir="GregSullivan.E-Pianos", sfz="Pianet T/Pianet T.sfz",
                     en="Hohner Pianet T (type 2) electric piano", zh="Hohner Pianet T 电钢琴",
                     title="E-Pianos: Hohner Pianet T (SFZ, Pianet T.sfz, commit 8c3e581)", url="https://github.com/sfzinstruments/GregSullivan.E-Pianos", author="Greg Sullivan", license="CC-BY-3.0",
                     note=" The release samples (the reed damped) are not used."),
    "wurlitzer": dict(fam="strike", owner="gregsullivan", dir="GregSullivan.E-Pianos", sfz="Wurlitzer EP200/Wurlitzer EP200.sfz",
                      en="Wurlitzer EP200 electric piano", zh="Wurlitzer EP200 电钢琴",
                      title="E-Pianos: Wurlitzer EP200 (SFZ, Wurlitzer EP200.sfz, commit 8c3e581)", url="https://github.com/sfzinstruments/GregSullivan.E-Pianos", author="Greg Sullivan", license="CC-BY-3.0"),
    "rhodes": dict(fam="strike", owner="jlearman", dir="jlearman.jRhodes3d", sfz="jRhodes3d-st.sfz",
                   en="Rhodes Mark I Stage 73 electric piano (1977)", zh="Rhodes Mark I 电钢琴（1977）",
                   title="jRhodes3d (SFZ, jRhodes3d-st.sfz, commit 4508215 of 2026-11-22)", url="https://github.com/sfzinstruments/jlearman.jRhodes3d", author="Jeff Learman", license="CC-BY-4.0",
                   note=" Licence: the samples are CC BY 4.0 by the repository's LICENSE since 2026-11-22 (before, CC BY-NC; the sfzinstruments website still says NC). The credit the author asks for: \"jRhodes3d - github.com/sfzinstruments/jlearman.jRhodes3d\"."),
    "ergo": dict(fam="bow", owner="karoryfer", dir="karoryfer.ergo", sfz="ergo_arco.sfz", mode="held", opts=["--glide", "0.04"],
                 en="Ergo electric upright bass, bowed", zh="Ergo 电立式贝斯（弓拉）",
                 title="Ergo (SFZ, ergo_arco.sfz, commit c3232f0)", url="https://github.com/sfzinstruments/karoryfer.ergo", **KAR,
                 note=" The lowest string is tuned down to E0 (21 Hz, measured: its fundamental is in the recordings). Known: it compares high (about 6.5 dB arco, 5.2 dB pizz) though the pitches are right and the long-term spectrum is within about 1 dB of the recording from 150 Hz up and the envelope follows it; where the difference comes from is not found yet (left for muser)."),
    "ergo-pizz": dict(fam="pluck", owner="karoryfer", dir="karoryfer.ergo", sfz="ergo_pizz.sfz",
                      en="Ergo electric upright bass, plucked", zh="Ergo 电立式贝斯（拨）",
                      title="Ergo (SFZ, ergo_pizz.sfz, commit c3232f0)", url="https://github.com/sfzinstruments/karoryfer.ergo", **KAR,
                 note=" The lowest string is tuned down to E0 (21 Hz, measured: its fundamental is in the recordings). Known: it compares high (about 6.5 dB arco, 5.2 dB pizz) though the pitches are right and the long-term spectrum is within about 1 dB of the recording from 150 Hz up and the envelope follows it; where the difference comes from is not found yet (left for muser)."),
    "voice-a": dict(fam="blow", owner="karoryfer", dir="legato_vocal_tutorial", sfz="Programs/02-basic_monophonic_no_vibrato_a.sfz", base="Programs", mode="held", shift=-12, opts=["--glide", "0.06"],
                    shift_note=" (the file names follow the keys: vowel_a_c4 sounds C3, 131 Hz)",
                    en="Voice singing \"a\" (from Karoryfer's Hadzi-Fia), no vibrato", zh="人声（唱 a，无颤音）",
                    title="legato_vocal_tutorial (SFZ, the \"a\" vowel sustains of Hadzi-Fia: 02-basic_monophonic_no_vibrato_a.sfz, commit fac6461)", url="https://github.com/sfzinstruments/legato_vocal_tutorial", **KAR,
                    note=" One vowel only, sung straight (the library has no vibrato samples: `vibrato_depth` adds it). The library's legato transition samples are not used; muser slurs overlapping notes itself."),
    "bagpipe": dict(fam="blow", owner="freepats", dir="bagpipe", sfz="Bagpipe 20260806.sfz", mode="held", opts=["--glide", "0.005"], keep=lambda r, k: k >= 60,
                    en="Bagpipe in G (by Remy Dubois, built by Olle Geris), the chanter", zh="风笛（G 调，旋律管）",
                    title="Bagpipe (FreePats, SFZ+FLAC 2026-08-06)", url="https://freepats.zenvoid.org/Ethnic/bagpipe.html",
                    author="recorded by Gilles Sadowski; FreePats project", **FP,
                    note=" The chanter only: the two drones are `bagpipe-drones` (play both instruments together for the full sound)."),
    "bagpipe-drones": dict(fam="blow", owner="freepats", dir="bagpipe", sfz="Bagpipe 20260806.sfz", mode="held", opts=["--poly"], keep=lambda r, k: k < 60,
                           en="Bagpipe in G, the drones (G2 the low drone, G3 the high one)", zh="风笛（G 调，持续低音管）",
                           title="Bagpipe (FreePats, SFZ+FLAC 2026-08-06)", url="https://freepats.zenvoid.org/Ethnic/bagpipe.html",
                           author="recorded by Gilles Sadowski; FreePats project", **FP,
                           note=" The two drones, tuned to G: play G2 and G3 (other keys transpose them, as in the library). Plays several notes at once, under `bagpipe` (the chanter) on another track."),
    "sitar": dict(fam="pluck", owner="raikar", dir="discord-gm-bank/repo/Discord GM/Melodic/105-Sitar", sfz="Sitar.sfz",
                  en="Sitar", zh="西塔琴",
                  title="Discord SFZ GM Bank, 105-Sitar (Sitar.sfz, commit 7a9c478)", url="https://github.com/sfzinstruments/Discord-SFZ-GM-Bank/tree/master/Discord%20GM/Melodic/105-Sitar",
                  author="Dr. Narayan Bhagawan Raikar", license="CC0-1.0",
                  note=" White keys only (C2-G5, one take each, one dynamic): the black keys are muser's, from the neighbours. The recordings carry the sympathetic strings and the jawari buzz; the SFZ's low-pass filter (6 kHz with an envelope) is not applied. The library's meend (slide) samples are not used: bend with pitch bend in muser."),
    "shehnai": dict(fam="blow", owner="raikar", dir="discord-gm-bank/repo/Discord GM/Melodic/112-Shanai", sfz="Shanai.sfz", mode="held", shift=24, opts=["--glide", "0.04"],
                    shift_note=" (the SFZ's Shn01 sits on C1 and sounds C3)",
                    en="Shehnai", zh="沙奈管（印度双簧管，shehnai）",
                    title="Discord SFZ GM Bank, 112-Shanai (Shanai.sfz, commit 7a9c478)", url="https://github.com/sfzinstruments/Discord-SFZ-GM-Bank/tree/master/Discord%20GM/Melodic/112-Shanai",
                    author="Dr. Narayan Bhagawan Raikar", license="CC0-1.0",
                    note=" White keys only (one take each, one dynamic): the black keys are muser's. The SFZ's 5 kHz low-pass filter is not applied."),
    "ukulele": dict(fam="pluck", owner="freepats", dir="ukulele1", sfz="Ukulele 20260811.sfz", keep=lambda r, k: k >= 58,
                    en="Tenor ukulele (a Flight), nylon strings", zh="尤克里里（次中音，尼龙弦）",
                    title="Ukulele (FreePats, SFZ 2026-08-11, commit 86d345f)", url="https://github.com/freepats/ukulele1", author="FreePats project", **FP,
                    note=" Every other semitone recorded (C4-C6, one dynamic), the rest muser's. The library's body tap and chuck (keys 47-48) are not made. It can stand in for a cavaquinho (D4 G4 B4 D5), with softer, nylon-string tone."),
    "honky-tonk-piano": dict(fam="strike", owner="freepats", dir="old-piano-FB", sfz="PianoFB 20200401.sfz",
                             en="Honky-tonk upright piano (a Francis Bacon player piano)", zh="酒吧钢琴（Francis Bacon 自动钢琴，琴弦略不齐）",
                             title="Piano FB (FreePats, SFZ 2020-04-01, commit 9707673)", url="https://github.com/freepats/old-piano-FB", author="FreePats project", **FP,
                             note=" Every key recorded, one dynamic, on a portable recorder: an old player piano whose unisons are out of tune with each other (the honky-tonk beat is in the recordings)."),
    "water-glasses": dict(fam="strike", owner="freepats", dir="glass", sfz="Glass-20191227.sfz",
                          en="Water glasses, struck", zh="敲水杯",
                          title="Glass (FreePats, SFZ 2019-12-27, commit 8b2fd2c)", url="https://github.com/freepats/glass", author="FreePats project", **FP,
                          note=" Glasses tuned by their water, struck; the first of each note's random takes."),
    "guzheng": dict(fam="pluck", owner="sparklecatta", dir="xsxb-guzheng/r", sfz="guzheng.sfz",
                    en="Guzheng (Chinese zither), plucked", zh="古筝（拨弦）",
                    title="XSXB-Band-Samples, guzheng (guzheng.sfz, commit 4ce222e; cut from Freesound #396868 by Pufermufin, CC0)", url="https://github.com/sparklecatta-lang/XSXB-Band-Samples",
                    author="sparklecatta-lang (像素小宝); recording by Pufermufin (Freesound)", license="CC0-1.0",
                    note=" Pentatonic, as the strings are tuned (D G A B D E ... from D2 to D6, 15 pitches): the other keys are muser's, from the neighbouring strings. Cut from one played recording, so the notes were up to about 40 cents off; the SFZ's `tune` corrections are applied."),
    "squidpipes": dict(fam="blow", owner="karoryfer", dir="karoryfer.squidpipes", sfz="Programs/mappings/long_clean.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.005"],
                       shift_note=" (the file g4_long_clean sits on key 43 and sounds G3)",
                       en="Squidpipes (bagpipe chanter with a squid's mantle for a bag), clean", zh="鱿鱼风笛（旋律管，干净的音）",
                       title="Squidpipes (SFZ, long_clean.sfz, commit b258528)", url="https://github.com/sfzinstruments/karoryfer.squidpipes", **KAR,
                       note=" The chanter's long notes, clean. The drone is not made (the library plays it from keyswitches); `squidpipes-dirty` is the rougher-reeded take."),
    "squidpipes-dirty": dict(fam="blow", owner="karoryfer", dir="karoryfer.squidpipes", sfz="Programs/mappings/long_dirty.sfz", base="Programs", mode="held", shift=12, opts=["--glide", "0.005"],
                             shift_note=" (the file g4_long_dirty sits on key 43 and sounds G3)",
                             en="Squidpipes (bagpipe chanter), dirty", zh="鱿鱼风笛（旋律管，粗的音）",
                             title="Squidpipes (SFZ, long_dirty.sfz, commit b258528)", url="https://github.com/sfzinstruments/karoryfer.squidpipes", **KAR,
                             note=" The chanter's long notes, played rough."),
    "steel-pan": dict(fam="strike", owner="sccollins", dir="Kastendieck.SteelDrum", sfz="Steel Drum.sfz",
        en="Steel pan (double seconds)", zh="钢鼓（double second 双鼓）",
        title="Kastendieck.SteelDrum (SFZ conversion of a GigaSampler library, commit 6995b58)", url="https://github.com/sfzinstruments/Kastendieck.SteelDrum",
        author="M. Kastendieck; SFZ conversion by S. Christian Collins", license="unknown",
        note=" Every third semitone or so (11 notes, F#3-B5), three dynamics; the rest muser's. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "ovation-guitar": dict(fam="pluck", owner="sccollins", dir="OvationGuitar", sfz="Ovation Guitar (mw1 for 12-string).sfz", shift=-12, shift_note=" (the SFZ puts the low E on key 52; it sounds E2)",
        en="Acoustic guitar (an Ovation), steel strings", zh="木吉他（Ovation 钢弦）",
        title="OvationGuitar (SFZ conversion of a GigaSampler library, commit 770c5ca)", url="https://github.com/sfzinstruments/OvationGuitar",
        author="unknown (GigaSampler library); SFZ conversion by S. Christian Collins", license="unknown",
        note=" Every semitone E2-B4, one dynamic. The 12-string layer the SFZ adds on the mod wheel is not used. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "lap-harp": dict(fam="pluck", owner="sccollins", dir="PickedLapharp", sfz="Lapharppick.sfz",
        en="Lap harp (a dulcimer-like zither), picked", zh="膝上竖琴（类扬琴的齐特琴，拨片弹）",
        title="PickedLapharp (SFZ conversion of a GigaSampler library, commit 2b686e1)", url="https://github.com/sfzinstruments/PickedLapharp",
        author="Ken Theriot (contributor); SFZ conversion by S. Christian Collins", license="unknown",
        note=" Ten notes C4-E5, two dynamics; the rest muser's. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "mandolin": dict(fam="pluck", owner="sccollins", dir="Terkelsen.Mandolin", sfz="Terkelsen's Mandolin.sfz", shift=12, shift_note=" (the SFZ puts the open G on key 43; it sounds G3)",
        en="Mandolin", zh="曼陀林",
        title="Terkelsen.Mandolin (SFZ conversion of a GigaSampler library, commit e16c316)", url="https://github.com/sfzinstruments/Terkelsen.Mandolin",
        author="Lars Terkelsen (contributor); SFZ conversion by S. Christian Collins", license="unknown",
        note=" Every semitone G3-A6, two dynamics. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "marimba-terkelsen": dict(fam="strike", owner="sccollins", dir="Terkelsen.Marimba", sfz="Terkelsen's Marimba.sfz", shift=24, shift_note=" (the SFZ puts the low C on key 24; it sounds C3)",
        en="Marimba (Terkelsen's)", zh="马林巴（Terkelsen 采样）",
        title="Terkelsen.Marimba (SFZ conversion of a GigaSampler library, commit 473e8dc)", url="https://github.com/sfzinstruments/Terkelsen.Marimba",
        author="Lars Terkelsen (contributor); SFZ conversion by S. Christian Collins", license="unknown",
        note=" Every third semitone or so C3-C7, three dynamics. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "clavinet": dict(fam="pluck", owner="jlearman", dir="stevie-clavinet", sfz="Stevie Clavinet.sfz",
        en="Clavinet (Stevie Clavinet)", zh="击弦电钢琴 Clavinet",
        title="stevie-clavinet (SFZ, commit 0a1263c)", url="https://github.com/jlearman/stevie-clavinet",
        author="anonymous (musical-artifacts.com artifact 646), modified by Jeff Learman", license="unknown",
        note=" Every key F1-E6, five dynamics; the key-release clicks are not used. The library's README says \"License is unknown.\" The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "tanbur": dict(fam="pluck", owner="behdad", dir="tanbur", sfz="tanbour.sfz", keep=lambda r, k: k <= 60,
        en="Tanbur (Kurdish long-necked lute)", zh="坦布尔（库尔德长颈鲁特）",
        title="Tanbur-Multisample-for-Serum-2 (SFZ, commit 9523e66)", url="https://github.com/behdad-bahadivand-chegini/Tanbur-Multisample-for-Serum-2",
        author="Behdad Bahadivand Chegini", license="unknown",
        note=" Single notes C3-C4, one per semitone, one dynamic; the library's two-note samples above them are not single notes and are not used. The open drone string rings through every recording; it is lost here, since only the played note's partials are kept. The README names a LICENSE file that is not in the repository. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "trumpet-fortissimo": dict(fam="blow", owner="g8009", dir="Fortissimo/Fortissimo/Trumpet", sfz="Programs/Legato.sfz", mode="held", opts=["--glide", "0.03"],
        en="Trumpet (Fortissimo)", zh="小号（Fortissimo）",
        title="Fortissimo, Trumpet (SFZ: Programs/Legato.sfz, commit 2bd8294)", url="https://github.com/G8009/Fortissimo",
        author="G8009 (Fortissimo)", license="unknown",
        note=" Fifteen notes F3-D5, five dynamics (p to ff); the SFZ's sample paths with a stray leading backslash are read as relative. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "fire-lyre": dict(fam="pluck", owner="drmarkreuter", dir="abominableInstruments/Fire-lyre/instruments", sfz="Fire_Lyre.sfz",
        en="Lyre (Fire Lyre), plucked", zh="里拉琴（Fire Lyre，拨弦）",
        title="abominableInstruments, Fire-lyre (Fire_Lyre.sfz, commit b39275e)", url="https://github.com/drmarkreuter/abominableInstruments",
        author="Dr Mark Reuter (abominableInstruments)", license="unknown",
        note=" Seven strings D4-E5, the first of each string's takes; the rest muser's. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "toy-piano": dict(fam="strike", owner="drmarkreuter", dir="abominableInstruments/Toy Piano/instruments", sfz="SFZ_toy piano.sfz",
        en="Toy piano", zh="玩具钢琴",
        title="abominableInstruments, Toy Piano (SFZ_toy piano.sfz, commit b39275e)", url="https://github.com/drmarkreuter/abominableInstruments",
        author="Dr Mark Reuter (abominableInstruments)", license="unknown",
        note=" Every semitone C4-F5, one take each. The struck rods are inharmonic, so muser's harmonic partials only approximate them. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "low-whistle": dict(fam="blow", owner="triyop", dir="FairyLowDWhistle", sfz="FairyLowDWhistle-body.sfz", mode="held", shift=24, opts=["--glide", "0.04"],
        shift_note=" (the SFZ puts the low D on key 38; it sounds D4)",
        en="Low whistle in D (a Susato Kildare)", zh="低音哨笛（D 调，Susato Kildare）",
        title="FairyLowDWhistle (body variant: FairyLowDWhistle-body.sfz, commit d1c4c13)", url="https://github.com/TriYop/FairyLowDWhistle",
        author="TriYop", license="unknown",
        note=" Ten notes D4-F#5 (the whistle's two registers), one dynamic, the first of each note's takes; the legato samples are not used. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "viola-da-gamba": dict(fam="bow", owner="bobobo", dir="gamba", sfz="violaDaGamba.sfz", mode="held", opts=["--glide", "0.03"],
        en="Viola da gamba (bowed viol)", zh="维奥尔琴（古大提琴，弓奏）",
        title="SFZ-Viola-Da-Gamba (sfz/violadagamba.zip, commit fae8c61)", url="https://github.com/bobobo-git/SFZ-Viola-Da-Gamba",
        author="bobobo-git; samples from Bigcat Instruments' GM set for Kontakt", license="unknown",
        note=" Every semitone C3-A4, one dynamic. The source states no license: taken in by the maintainer's decision, removed if the author objects (see LICENSE.txt)."),
    "osiris-piano": dict(fam="strike", owner="karoryfer", dir="Osiris_Piano", sfz="Programs/01-natural.sfz", base="Programs",
        en="Grand piano (Osiris Piano)", zh="三角钢琴（Osiris）",
        title="Osiris Piano (SFZ, 01-natural.sfz, commit 18c6afc)", url="https://github.com/sfzinstruments/Osiris_Piano",
        author="Versilian Studios and Karoryfer Samples", license="CC0-1.0",
        note=" Every other key or so (52 notes A0-C8), the first microphone only, sustain pedal up, two dynamics; the library's pedal-down, sympathetic-resonance and noise samples are not used."),
    "headroom-piano": dict(fam="strike", owner="bengtnilsson", dir="BengtNilsson.HeadroomPiano", sfz="Headroom Piano (NoFX).sfz", base="", cc={74: 127},
        en="Grand piano (Headroom Piano, a Yamaha C3)", zh="三角钢琴（Headroom，Yamaha C3）",
        title="Headroom Piano (SFZ conversion by kinwie, Headroom Piano (NoFX).sfz, commit 2a7df3f)", url="https://github.com/sfzinstruments/BengtNilsson.HeadroomPiano",
        author="Bengt Nilsson; SFZ by kinwie", license="CC-BY-4.0",
        note=" Every third key (30 notes A0-C8), five dynamics, the close microphones only (the library's Decca tree pair is not used). Credit: \"Headroom Piano by Bengt Nilsson, CC BY 4.0\"."),
    "splendid-grand-piano": dict(fam="strike", owner="akai", dir="SplendidGrandPiano", sfz="Splendid Grand Piano.sfz", base="",
        en="Grand piano (Splendid Grand, a Steinway)", zh="三角钢琴（Splendid Grand，施坦威）",
        title="Splendid Grand Piano (SFZ by kinwie, commit 1c595d8)", url="https://github.com/sfzinstruments/SplendidGrandPiano",
        author="AKAI (samples, released into the public domain in 2000); SFZ by kinwie", license="public-domain",
        note=" 62 notes B0-C8, four dynamics, sustain pedal up."),
    "kamoe-upright-piano": dict(fam="strike", owner="washiyamagiken", dir="kamoepiano301", sfz="kamoepiano301.sfz",
        en="Upright piano (kamoepiano301, Hamamatsu Kamoe Art Center)", zh="立式钢琴（kamoepiano301，滨松加茂江艺术中心）",
        title="kamoepiano301 (SFZ, commit ac08783)", url="https://github.com/washiyamagiken/kamoepiano301",
        author="washiyamagiken (Kamoe Art Center artist-in-residence 2025)", license="CC-BY-SA-4.0",
        note=" Every third key (30 notes A0-C8), many dynamics (the library has seven)."),
    "upright-piano-kw": dict(fam="strike", owner="freepats", dir="upright-piano-KW", sfz="UprightPianoKW-20220221.sfz",
        en="Upright piano (a Kawai, in a living room)", zh="立式钢琴（Kawai，客厅里录的）",
        title="Upright piano KW (FreePats, SFZ 2022-02-21, commit 570f6c6)", url="https://github.com/freepats/upright-piano-KW", author="FreePats project (Gonzalo and Roberto)", **FP,
        note=" 38 notes A0-C8, two dynamics."),
    "ocarina": dict(fam="blow", owner="freepats", dir="ocarina1", sfz="Ocarina 20241002.sfz", mode="held", opts=["--glide", "0.04"],
        en="Ocarina", zh="陶笛",
        title="Ocarina (FreePats, SFZ 2024-10-02, commit 241bdfd)", url="https://github.com/freepats/ocarina1", author="FreePats project (played by Xavimart)", **FP,
        note=" Twelve notes F#4-E6, one dynamic; the rest muser's."),
    "celtic-harp": dict(fam="pluck", owner="versilian", dir="Harp", sfz="library/Original Files/Harp_Normal.sfz", base="library/Samples/Harp",
        en="Celtic harp (Etherealwinds Harp II CE)", zh="凯尔特竖琴",
        title="Free Multisampled Celtic Harp (Floe's version of Versilian Studios' Etherealwinds Harp 2 CE, Harp_Normal.sfz, commit a18f700)", url="https://github.com/floe-audio/Harp",
        author="Versilian Studios (Etherealwinds Harp 2: Community Edition); Floe version by the Floe team", license="CC-BY-4.0",
        note=" Every semitone C2-A6, two dynamics, the first of each note's takes. Credit: \"Etherealwinds Harp 2 CE by Versilian Studios, CC BY 4.0\"."),
    "double-bass-arco": dict(fam="bow", owner="dsmolken", dir="dsmolken.double-bass", sfz="d_smolken_rubner_bass_arco.sfz", mode="held", opts=["--glide", "0.04"],
        keep=lambda r, k: k <= 69 and k != 58,
        en="Double bass, bowed (a 1958 Otto Rubner)", zh="低音提琴（弓奏，1958 年 Otto Rubner）",
        title="D. Smolken's double bass (SFZ, d_smolken_rubner_bass_arco.sfz, commit c2985eb)", url="https://github.com/sfzinstruments/dsmolken.double-bass",
        author="D. Smolken (Karoryfer Samples)", license="CC0-1.0",
        note=" Fifteen notes C1-A4, several dynamics, down-bows; the library's bow noises (keys 84-107) are not used, nor its C4 sample, which sits on key 58."),
    "double-bass-pizz": dict(fam="pluck", owner="dsmolken", dir="dsmolken.double-bass", sfz="d_smolken_rubner_bass_pizz.sfz", keep=lambda r, k: k <= 57,
        en="Double bass, pizzicato (a 1958 Otto Rubner)", zh="低音提琴（拨弦，1958 年 Otto Rubner）",
        title="D. Smolken's double bass (SFZ, d_smolken_rubner_bass_pizz.sfz, commit c2985eb)", url="https://github.com/sfzinstruments/dsmolken.double-bass",
        author="D. Smolken (Karoryfer Samples)", license="CC0-1.0",
        note=" Eleven notes C1-A3, several dynamics; the library's slaps, thumps and string noises (keys 72-110) are not used."),
    "sneakybass": dict(fam="pluck", owner="karoryfer", dir="karoryfer.sneakybass", sfz="Programs/02-sneakybass_pluck.sfz", base="Programs", shift=-12,
        shift_note=" (the SFZ puts the low C on key 36; it sounds C1)",
        en="Double bass, pizzicato, played very quietly (Sneakybass)", zh="低音提琴（拨弦，轻轻地弹）",
        title="Sneakybass (SFZ, 02-sneakybass_pluck.sfz, commit cc1a67e)", url="https://github.com/sfzinstruments/karoryfer.sneakybass", **KAR,
        note=" Every semitone C1-C4, one dynamic: a 1958 Otto Rubner bass, fifths tuning, played very softly (\"late night practice\")."),
    "big-little-bass": dict(fam="pluck", owner="karoryfer", dir="karoryfer.big-little-bass", sfz="Programs/01-big_little_pluck.sfz", base="Programs", shift=-12,
        shift_note=" (the SFZ puts the low B on key 35; it sounds B0)",
        en="Acoustic bass guitar played high on the neck (Big Little Bass)", zh="木贝斯（多在高把位弹，音短而圆）",
        title="Big Little Bass (SFZ, 01-big_little_pluck.sfz, commit 4e92bdf)", url="https://github.com/sfzinstruments/karoryfer.big-little-bass", **KAR,
        note=" Every semitone B0-F#4, two dynamics: a Washburn AB95 hollowbody bass with a very thick low string, played mostly above the 12th fret."),
    "growlybass": dict(fam="pluck", owner="karoryfer", dir="karoryfer.growlybass", sfz="growlybass_clean.sfz", shift=-12, keep=lambda r, k: k <= 63,
        shift_note=" (the SFZ puts the low C# on key 37; it sounds C#1)",
        en="Electric bass (a Squier Jazz Bass, fingers)", zh="电贝斯（Squier Jazz Bass，手指）",
        title="Growlybass (SFZ, growlybass_clean.sfz, commit 4f48326)", url="https://github.com/sfzinstruments/karoryfer.growlybass", **KAR,
        note=" Every third semitone C#1-D#4, five dynamics, recorded direct; the library's string scrapes are not used."),
    "pastabass": dict(fam="pluck", owner="karoryfer", dir="karoryfer.pastabass", sfz="spaghetti.sfz", shift=-12,
        shift_note=" (the SFZ puts the low C# on key 37; it sounds C#1)",
        en="Six-string bass (a Squier Bass VI, roundwound)", zh="六弦贝斯（Squier Bass VI，圆缠弦）",
        title="Pastabass (SFZ, spaghetti.sfz, commit 90135cd)", url="https://github.com/sfzinstruments/karoryfer.pastabass", author="Karoryfer Samples (recorded by spacecoyote, mapped by D. Smolken)", license="CC0-1.0",
        note=" Every third semitone C#1-C#5, three dynamics, recorded direct."),
    "fashionbass": dict(fam="pluck", owner="karoryfer", dir="karoryfer.fashionbass", sfz="fashionbass_clean.sfz", keep=lambda r, k: 24 <= k <= 69,
        en="Electric bass in fifths (a Killer KB-Simmony)", zh="电贝斯（五度定弦，Killer KB-Simmony）",
        title="Fashionbass (SFZ, fashionbass_clean.sfz, commit 0703973)", url="https://github.com/sfzinstruments/karoryfer.fashionbass", **KAR,
        note=" Every third semitone C1-A4, five dynamics, recorded direct, neck pickup; the low string tuned down to F#0 and A0 and the noises are not used."),
    "swagbass": dict(fam="pluck", owner="karoryfer", dir="karoryfer.swagbass", sfz="swagbass_clean.sfz", keep=lambda r, k: 24 <= k <= 69,
        en="Electric bass with old flatwound strings (Swagbass)", zh="电贝斯（旧的平缠弦）",
        title="Swagbass (SFZ, swagbass_clean.sfz, commit 9d10fca)", url="https://github.com/sfzinstruments/karoryfer.swagbass", **KAR,
        note=" Every third semitone C1-A4, four dynamics, fifths tuning, dead d'Addario Chromes: a dull, thumpy tone. The low string tuned down to A and the noises are not used."),
    "archtop-guitar": dict(fam="pluck", owner="karoryfer", dir="karoryfer.shinyguitar", sfz="Programs/acoustic_one.sfz", base="Samples", cc={100: 127},
        en="Archtop guitar, microphone (Shinyguitar)", zh="弓形面板吉他（话筒录的）",
        title="Shinyguitar (SFZ, acoustic_one.sfz, commit 57243cc)", url="https://github.com/sfzinstruments/karoryfer.shinyguitar", **KAR,
        note=" Every third semitone C#2-C6, four dynamics, the microphone signal."),
    "archtop-guitar-pickup": dict(fam="pluck", owner="karoryfer", dir="karoryfer.shinyguitar", sfz="Programs/electric_one.sfz", base="Samples",
        en="Archtop guitar, magnetic pickup (Shinyguitar)", zh="弓形面板吉他（拾音器录的）",
        title="Shinyguitar (SFZ, electric_one.sfz, commit 57243cc)", url="https://github.com/sfzinstruments/karoryfer.shinyguitar", **KAR,
        note=" Every third semitone C#2-C6, four dynamics, the magnetic pickup signal, recorded direct (for an amp after it)."),
    "gretsch-guitar": dict(fam="pluck", owner="karoryfer", dir="karoryfer.black-and-green-guitars", sfz="Programs/04-green_twang.sfz", base="Programs", keep=lambda r, k: "_p_rr" not in r["_path"],
        en="Hollow-body electric guitar (a green Gretsch Anniversary)", zh="空心电吉他（Gretsch Anniversary）",
        title="Black And Green Guitars (SFZ, 04-green_twang.sfz, commit b3b3249)", url="https://github.com/sfzinstruments/karoryfer.black-and-green-guitars", author="Karoryfer Samples (recorded by Brian Wood)", license="CC0-1.0",
        note=" Every semitone E2-D6, two dynamics (mf and f; the soft layer is left out, its high notes sit in the hum of the pickup), recorded direct (for an amp after it)."),
    "hofner-guitar": dict(fam="pluck", owner="karoryfer", dir="karoryfer.black-and-green-guitars", sfz="Programs/07-black_twang.sfz", base="Programs",
        en="Hollow-body electric guitar (a black Hofner Club)", zh="空心电吉他（Hofner Club）",
        title="Black And Green Guitars (SFZ, 07-black_twang.sfz, commit b3b3249)", url="https://github.com/sfzinstruments/karoryfer.black-and-green-guitars", author="Karoryfer Samples (recorded by Brian Wood)", license="CC0-1.0",
        note=" Every semitone E2-D6, three dynamics, recorded direct (for an amp after it)."),
    "gayageum": dict(fam="pluck", owner="spt3125", dir="freesound", sfz="kayageum.sfz", base="",
        en="Gayageum (Korean zither), plucked", zh="伽倻琴（韩国筝，拨弦）",
        title="kayageum1 (Freesound pack 1534)", url="https://freesound.org/people/spt3125/packs/1534/", author="spt3125 (Freesound)", license="CC0-1.0",
        note=" Its 23 strings, one each, C2-D5 in the natural scale (white keys); the black keys are muser's. Plucked medium-loud with a finger and left to ring."),
    "celesta": dict(fam="strike", owner="pjcohen", dir="freesound", sfz="celesta-pjcohen.sfz", base="",
        en="Celesta", zh="钢片琴",
        title="Celesta (Freesound pack 23108)", url="https://freesound.org/people/pjcohen/packs/23108/", author="Paul J. Cohen (pjcohen, Freesound)", license="CC-BY-4.0",
        note=" Every semitone G2-G6 as the files are named (one take each, one dynamic). Credit: \"Celesta by pjcohen (freesound.org), CC BY 4.0\"."),
    "harmonium": dict(fam="blow", owner="cabledmess", dir="freesound", sfz="harmonium.sfz", base="", mode="held", opts=["--poly"],
        en="Harmonium (Indian hand-pumped reed organ)", zh="印度风琴（手风箱簧风琴）",
        title="Harmonium (Freesound pack 29512)", url="https://freesound.org/people/cabled_mess/packs/29512/",
        author="cabled_mess (cut), from a recording by donyaquick (Euterpea Studio, Yale), Freesound", license="CC0-1.0",
        note=" Every semitone C2-C5 (39 keys), one take each, as the files are named; plays chords. The instrument's drone stops are not used."),
    "music-box": dict(fam="strike", owner="folkman", dir="freesound", sfz="musicbox-folkman.sfz", base="",
        en="Music box comb (in D)", zh="八音盒（D 调音梳）",
        title="Music Box In the Key of D (Freesound pack 4540)", url="https://freesound.org/people/folkman/packs/4540/", author="folkman (Freesound)", license="CC0-1.0",
        note=" Its sixteen teeth, D5-E7 in D major (D E F# G A B C#); the other keys are muser's. The file names count octaves of the comb from its lowest D."),
    "baglama": dict(fam="pluck", owner="fcerim", dir="freesound", sfz="baglama.sfz", base="",
        en="Baglama (short-neck saz, Turkish long-necked lute)", zh="巴格拉玛（短颈萨兹，土耳其长颈鲁特）",
        title="Baglama Notes (Freesound pack 40093)", url="https://freesound.org/people/fcerim/packs/40093/", author="fcerim (Freesound)", license="CC0-1.0",
        note=" G2-E4, one take per fret, one dynamic; only the frets within 30 cents of equal temperament: the baglama's microtonal frets (the files named ...2 / ...3) are left out, so makam intervals need pitch bend. The library's files are MP3 (lossy)."),
    "kanun": dict(fam="pluck", owner="barisbozkurt", dir="freesound", sfz="kanun.sfz", base="",
        en="Kanun (qanun, Turkish plucked zither)", zh="卡农琴（kanun / qanun，土耳其拨弦齐特琴）",
        title="kanun_moderate_Chromatic_moreIsolated (Freesound 211133)", url="https://freesound.org/s/211133/", author="Barış Bozkurt (barisbozkurt, Freesound)", license="CC0-1.0",
        note=" Every semitone F3-D#6, one take each, cut from one recording of the whole chromatic range played note by note (onset to the next note, at most 4 s). The kanun's mandal (microtonal levers) are not recorded: makam intervals need pitch bend. The recording is MP3 (lossy)."),
    "melodica": dict(fam="blow", owner="fese", dir="freesound", sfz="melodica.sfz", base="", mode="held", opts=["--glide", "0.03"],
        en="Melodica (a Hohner)", zh="口风琴（Hohner）",
        title="melodica (Freesound pack 1425)", url="https://freesound.org/people/fese/packs/1425/", author="fese (Freesound)", license="CC-BY-4.0",
        note=" Four notes per octave C4-C6 (C E G Bb), one dynamic; the rest muser's. The file names are an octave below the sound and use the German b (B flat). Credit: \"Melodica by fese (freesound.org), CC BY 4.0\"."),
    "choir-soprano-ah": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="S_ah.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, soprano section, singing \"ah\"", zh="合唱：女高音声部，唱\"ah\"（啊）",
                     title="epic-choir v1.0 (S_ah.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-soprano-oh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="S_oh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, soprano section, singing \"oh\"", zh="合唱：女高音声部，唱\"oh\"（哦）",
                     title="epic-choir v1.0 (S_oh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-soprano-oo": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="S_oo.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, soprano section, singing \"oo\"", zh="合唱：女高音声部，唱\"oo\"（乌）",
                     title="epic-choir v1.0 (S_oo.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-soprano-ee": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="S_ee.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, soprano section, singing \"ee\"", zh="合唱：女高音声部，唱\"ee\"（衣）",
                     title="epic-choir v1.0 (S_ee.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-soprano-eh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="S_eh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, soprano section, singing \"eh\"", zh="合唱：女高音声部，唱\"eh\"（诶）",
                     title="epic-choir v1.0 (S_eh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-alto-ah": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="A_ah.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, alto section, singing \"ah\"", zh="合唱：女低音声部，唱\"ah\"（啊）",
                     title="epic-choir v1.0 (A_ah.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-alto-oh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="A_oh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, alto section, singing \"oh\"", zh="合唱：女低音声部，唱\"oh\"（哦）",
                     title="epic-choir v1.0 (A_oh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-alto-oo": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="A_oo.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, alto section, singing \"oo\"", zh="合唱：女低音声部，唱\"oo\"（乌）",
                     title="epic-choir v1.0 (A_oo.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-alto-ee": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="A_ee.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, alto section, singing \"ee\"", zh="合唱：女低音声部，唱\"ee\"（衣）",
                     title="epic-choir v1.0 (A_ee.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-alto-eh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="A_eh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, alto section, singing \"eh\"", zh="合唱：女低音声部，唱\"eh\"（诶）",
                     title="epic-choir v1.0 (A_eh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-tenor-ah": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="T_ah.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, tenor section, singing \"ah\"", zh="合唱：男高音声部，唱\"ah\"（啊）",
                     title="epic-choir v1.0 (T_ah.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-tenor-oh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="T_oh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, tenor section, singing \"oh\"", zh="合唱：男高音声部，唱\"oh\"（哦）",
                     title="epic-choir v1.0 (T_oh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-tenor-oo": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="T_oo.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, tenor section, singing \"oo\"", zh="合唱：男高音声部，唱\"oo\"（乌）",
                     title="epic-choir v1.0 (T_oo.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-tenor-ee": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="T_ee.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, tenor section, singing \"ee\"", zh="合唱：男高音声部，唱\"ee\"（衣）",
                     title="epic-choir v1.0 (T_ee.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-tenor-eh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="T_eh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, tenor section, singing \"eh\"", zh="合唱：男高音声部，唱\"eh\"（诶）",
                     title="epic-choir v1.0 (T_eh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-bass-ah": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="B_ah.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, bass section, singing \"ah\"", zh="合唱：男低音声部，唱\"ah\"（啊）",
                     title="epic-choir v1.0 (B_ah.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-bass-oh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="B_oh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, bass section, singing \"oh\"", zh="合唱：男低音声部，唱\"oh\"（哦）",
                     title="epic-choir v1.0 (B_oh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-bass-oo": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="B_oo.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, bass section, singing \"oo\"", zh="合唱：男低音声部，唱\"oo\"（乌）",
                     title="epic-choir v1.0 (B_oo.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-bass-ee": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="B_ee.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, bass section, singing \"ee\"", zh="合唱：男低音声部，唱\"ee\"（衣）",
                     title="epic-choir v1.0 (B_ee.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
    "choir-bass-eh": dict(fam="blow", owner="thepok", dir="epic-choir", sfz="B_eh.sfz", mode="held", opts=["--ensemble", "5"],
                     en="Choir, bass section, singing \"eh\"", zh="合唱：男低音声部，唱\"eh\"（诶）",
                     title="epic-choir v1.0 (B_eh.sfz, commit 38df98f)", url="https://github.com/thepok/epic-choir",
                     author="thepok (epic-choir), from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, https://doi.org/10.5281/zenodo.1442513)", license="CC-BY-4.0",
                     note=" Every sample is 3-10 real singers of the VocalSet dataset, each placed in a simulated hall and summed (a section, not one voice copied); one sample per whole tone, the library repitched them by up to 1 semitone. Three dynamics (p, mf, f; the library crossfades them on CC1, here they are velocity layers). Wordless vowels only. Credit: \"Choir samples derived from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018), CC BY 4.0, https://doi.org/10.5281/zenodo.1442513, epic-choir by thepok\"."),
}


def keynum(v):
    """SFZ 的键：数字，或者音名（c4 = 60，c#4 / db4）。"""
    v = str(v).strip()
    if re.fullmatch(r"-?\d+", v): return int(v)
    m = re.fullmatch(r"([a-gA-G])([#b]?)(-?\d+)", v)
    if not m: raise ValueError("not a key: %r" % v)
    return 12 * (int(m[3]) + 1) + "c d ef g a b".index(m[1].lower()) + {"#": 1, "b": -1, "": 0}[m[2]]


def expand(path, base, seen=(), defs=None):
    """#include（相对 base）展开、#define 换掉（按出现的先后：后面的 #define 覆盖前面的，#include 的路径里也换），注释去掉。"""
    defs = {} if defs is None else defs; out = []
    def sub(t):                                                               # $NAME 换成定义的值（$DIRX 里没定义的部分留着）
        def one(m):
            k = next((k for k in sorted(defs, key=len, reverse=True) if m[0].startswith(k)), None)
            return defs[k] + m[0][len(k):] if k else m[0]
        return re.sub(r"\$\w+", one, t)
    for line in re.sub(r"/\*.*?\*/", " ", open(path, errors="ignore").read(), flags=re.S).splitlines():   # /* … */ 块注释
        line = re.sub(r"//.*", "", line)
        for piece in re.split(r'(#define\s+\$\w+\s+[^\s<]+|#include\s+"[^"]+")', line):   # 指令可以在一行中间（Headroom 的 <region> #define … #include …）
            m = re.fullmatch(r'#define\s+(\$\w+)\s+([^\s<]+)', piece)
            if m: defs[m[1]] = sub(m[2]); continue
            m = re.fullmatch(r'#include\s+"([^"]+)"', piece)
            if m:
                inc = ci_path(os.path.normpath(os.path.join(base, sub(m[1]).replace("\\", "/"))))
                if os.path.isfile(inc) and inc not in seen: out.append(expand(inc, base, seen + (inc,), defs))
                continue
            out.append(sub(piece))
    return "\n".join(out)


def ci_path(p):
    """路径不在就逐级不分大小写地找（Windows 上做的库，Bass/ 写成 bass/ 之类）。"""
    if os.path.exists(p): return p
    head, parts = os.sep if p.startswith(os.sep) else "", [x for x in p.split(os.sep) if x]
    cur = head or "."
    for x in parts:
        nxt = os.path.join(cur, x)
        if not os.path.exists(nxt) and os.path.isdir(cur):
            nxt = next((os.path.join(cur, y) for y in os.listdir(cur) if y.lower() == x.lower()), nxt)
        cur = nxt
    return cur


def regions(sfz, base):
    text = expand(sfz, base); ctx = {"control": {}, "global": {}, "master": {}, "group": {}}; cur = None; out = []
    for t in re.split(r"(<\w+>)", text):
        m = re.fullmatch(r"<(\w+)>", t)
        if m:
            cur = m[1]
            if cur == "global": ctx["global"], ctx["master"], ctx["group"] = {}, {}, {}
            if cur == "master": ctx["master"], ctx["group"] = {}, {}
            if cur == "group": ctx["group"] = {}
            continue
        if cur is None: continue
        ops = dict(("sample" if k.lower() == "sample" else k, v.strip()) for k, v in re.findall(r"(\w+)=((?:(?!\s+\w+=).)*)", t.replace("\n", " ").replace("\r", " ")))
        if cur == "region":
            r = {**ctx["global"], **ctx["master"], **ctx["group"], **ops}
            r["_cc"] = {int(k[6:]): float(v) for k, v in ctx["control"].items() if k.startswith("set_cc") and k[6:].isdigit()}
            r["_hdcc"] = {int(k[8:]): float(v) for k, v in ctx["control"].items() if k.startswith("set_hdcc") and k[8:].isdigit()}   # 0 … 1 的写法
            if r.get("sample", "").startswith("*"): continue
            r["_path"] = ci_path(os.path.normpath(os.path.join(base, (ctx["control"].get("default_path", "") + r["sample"]).replace("\\", "/").lstrip("/")))); 
            if not os.path.exists(r["_path"]):                                # 改过目录的版本（Floe 的竖琴：default_path 没跟着改）：采样直接在 base 下
                alt = ci_path(os.path.join(base, os.path.basename(r["sample"].replace("\\", "/"))))
                if os.path.exists(alt): r["_path"] = alt
            out.append(r)
        elif cur in ctx: ctx[cur].update(ops)
    return out


def cc_ok(r, over=None):
    """CC 都在默认值（<control> 里 set_ccN 的，没写的是 0）时这个 region 响不响：踏板踩下才响的、要开某个话筒才响的，按默认的来。CC1 的交叉淡化另算。"""
    for k, v in r.items():
        m = re.fullmatch(r"(lo|hi)cc(\d+)", k)
        if not m or m[2] == "1": continue
        x = {**r["_cc"], **{n: 127 * y for n, y in r["_hdcc"].items()}, **(over or {})}.get(int(m[2]), 0) if r.get("_use_hdcc") else {**r["_cc"], **(over or {})}.get(int(m[2]), 0)
        if (m[1] == "lo" and x < float(v)) or (m[1] == "hi" and x > float(v)): return False
    return True


def switched_off(r):
    """键位开关（keyswitch）停在默认的那个键时，这个 region 不响：同一个键上的另一种打法（DRSKit 的细棒），不能和默认的叠在一起。"""
    if "sw_default" not in r: return False
    x = keynum(r["sw_default"])
    if "sw_last" in r and keynum(r["sw_last"]) != x: return True
    return ("sw_lolast" in r and x < keynum(r["sw_lolast"])) or ("sw_hilast" in r and x > keynum(r["sw_hilast"]))


def pan_of(r):
    """这个 region 默认摆在哪儿（-1 左 … 1 右）：`pan` 加上各个 CC（在默认值上）推的 `pan_onccN`；曲线 1 是 -1 … 1，别的当 0 … 1。"""
    p = float(r.get("pan", 0))
    for k, v in r.items():
        m = re.fullmatch(r"pan_(?:on)?cc(\d+)", k)
        if not m: continue
        n = int(m[1]); x = r["_hdcc"].get(n, r["_cc"].get(n, 0) / 127)
        p += float(v) * (2 * x - 1 if r.get("pan_curvecc%d" % n) == "1" else x)
    return max(-1.0, min(1.0, p / 100))


def layered(spec, sfz, edges):
    """[(键, 力度 0…1, 增益 dB, region)]，和 vcsl.layered 一样的取法。"""
    d = os.path.join(SAMPLES, spec["dir"]); base = os.path.join(d, spec.get("base", os.path.dirname(sfz)))
    by, seen_paths = {}, set()
    for r in regions(os.path.join(d, sfz), base):
        if r.get("trigger") in ("release", "release_key", "legato") or int(r.get("seq_position", 1)) != 1 or float(r.get("lorand", 0)) > 0: continue
        if any(k.startswith(("on_locc", "on_hicc")) for k in r): continue
        if not cc_ok(r, spec.get("cc")): continue                             # spec 的 cc：替库定 CC 的默认值（选哪个话筒之类）
        for a in ("xfout", "xfin"):                                          # CC1 上的力度层交叉淡化（epic-choir）：当作力度层
            if a + "_locc1" in r and a + "_lovel" not in r: r[a + "_lovel"], r[a + "_hivel"] = r[a + "_locc1"], r[a + "_hicc1"]
        if "xfout_lovel" in r and "xfin_lovel" in r:                         # 中间一层：两头的中点之间
            r["lovel"], r["hivel"] = str((int(r["xfin_lovel"]) + int(r["xfin_hivel"])) // 2 + 1), str((int(r["xfout_lovel"]) + int(r["xfout_hivel"])) // 2)
        elif "xfout_lovel" in r: r["lovel"], r["hivel"] = r.get("lovel", "0"), str((int(r["xfout_lovel"]) + int(r["xfout_hivel"])) // 2)
        elif "xfin_lovel" in r: r["lovel"], r["hivel"] = str((int(r["xfin_lovel"]) + int(r["xfin_hivel"])) // 2 + 1), r.get("hivel", "127")
        k = keynum(r.get("pitch_keycenter", r.get("key", r.get("lokey", 60)))) + spec.get("shift", 0)
        if spec.get("keep") and not spec["keep"](r, k): continue
        if r["_path"] in seen_paths: continue                                 # 同一个采样映射了几遍（单声部 / 多声部、几个声部）：只要一次
        seen_paths.add(r["_path"])
        by.setdefault(k, {}).setdefault((int(r.get("lovel", 0)), int(r.get("hivel", 127))), r)
    out = []
    for k, ls in sorted(by.items()):
        split = {v: r for v, r in ls.items() if v != (0, 127)} or ls; seen = {}
        for (lo, hi), r in sorted(split.items(), key=lambda x: (x[0][1], x[0][0])): seen.setdefault(hi, (lo, hi, r))
        for lo, hi, r in seen.values():
            for at in (((max(lo, 13) / 127, hi / 127) if hi - lo >= 8 else (hi / 127,)) if edges else ((lo + hi) / 2 / 127,)):   # 很窄的层（ff 125-127）只取上沿：下沿会和下一层的上沿撞在同一个力度上
                at = round(at, 2); vt = float(r.get("amp_veltrack", 100)) / 100
                out.append((k, at, float(r.get("volume", 0)) + 20 * np.log10(1 - vt + vt * at * at), r))
    return out


def write_notes(spec, sfz, work, edges, strokes=False):
    items = layered(spec, sfz, edges); loaded, skipped, short, looped = [], [], [], []
    for k, at, g, r in items:
        p = r["_path"]
        if p.lower().endswith(".wav"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore"); sr, y = wavfile.read(p)
            y = (y.astype(np.float64) / float(2 ** (8 * y.dtype.itemsize - 1)) if y.dtype.kind == "i" else y.astype(np.float64))[int(r.get("offset", 0)):]
        elif "loop_end" in r:                                                 # 循环的采样：照原采样率读，循环点才对得上
            sr = int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split()[0])
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-"], capture_output=True, check=True).stdout
            y = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)[int(r.get("offset", 0)):]
        else: sr, y = 48000, load_any(p, int(r.get("offset", 0)))
        if "loop_end" in r and r.get("loop_mode", "loop_continuous") in ("loop_continuous", "loop_sustain"):
            # 采样器按住键时把 loop_start..loop_end 一遍遍放下去：照这样放到 4 秒（长音提取要 2 秒以上），数据不改
            off = int(r.get("offset", 0)); ls, le = int(r["loop_start"]) - off, int(r["loop_end"]) - off + 1
            if 0 <= ls < le <= len(y) and len(y) < 4 * sr:
                head, loop = y[:le], y[ls:le]; y = np.concatenate([head] + [loop] * int(np.ceil((4 * sr - len(head)) / len(loop))))[:4 * sr]; looped.append(1)
        y = y * 10 ** (g / 20)
        if len(y) < 0.35 * sr and not strokes: short.append("%s%d (%.2f s)" % (NAMES[k % 12], k // 12 - 1, len(y) / sr)); continue
        tune = float(r.get("tune", 0))
        if tune:
            raw = cents_off(y, sr, k)
            if raw is not None and abs(raw + tune) > abs(raw) + 15: skipped.append("%s%d (%+.0f, the sample is %+.0f)" % (NAMES[k % 12], k // 12 - 1, tune, raw)); tune = 0
        loaded.append((k, at, int(round(sr * 2 ** (tune / 1200))), y, tune))
    top = max(np.abs(y).max() for _, _, _, y, _ in loaded)
    for k, at, sr, y, _ in loaded: wavfile.write(os.path.join(work, "%d_v%.2f.wav" % (k, at)), sr, (y / top * 0.9).astype(np.float32))
    vols = [float(r.get("volume", 0)) for *_, r in items]
    return dict(looped=len(looped), n=len(loaded), tuned=sum(1 for *_, t in loaded if t), skipped=sorted(set(skipped)), short=short, vol=(min(vols), max(vols)),
                rel=[float(r["ampeg_release"]) for *_, r in items if "ampeg_release" in r])


def muser(*a):
    r = subprocess.run(["muser", *a], capture_output=True, text=True)
    if r.returncode: raise SystemExit("muser %s: %s" % (" ".join(a[:2]), (r.stdout + r.stderr)[-800:]))
    return r.stdout + r.stderr


def build(name):
    spec = LIBS[name]; fam = spec["fam"]; held = spec.get("mode") == "held"; opts = (["--held"] if held else []) + list(spec.get("opts", []))
    work = tempfile.mkdtemp(); info = write_notes(spec, spec["sfz"], work, held); n = info["n"]; short_dir = None
    if spec.get("strokes"):
        short_dir = tempfile.mkdtemp(); n += write_notes(spec, spec["strokes"], short_dir, False, strokes=True)["n"]; opts += ["--strokes", short_dir]
    rnote = ""
    if not held and "--release" not in opts:
        rel = min(info["rel"]) if info["rel"] else None
        if rel is not None and rel <= 2: opts += ["--release", "%g" % rel]; rnote = " Notes stop when they end: the SFZ releases them in %g s." % rel
    out_dir = os.path.join(ROOT, "instruments", fam, spec["owner"], name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", work, "-o", out, "--name", spec["en"], *opts)
    if spec.get("strokes"): db = json.load(open(os.path.join(os.path.dirname(out_dir), spec["stroke_base"], "meta.json")))["extracted"]["compare_db"]
    else: db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1))
    t = json.load(open(out)); ps = sorted({round(x["pitch"]) for x in t["notes"]}); rng = "%s%d-%s%d" % (NAMES[ps[0] % 12], ps[0] // 12 - 1, NAMES[ps[-1] % 12], ps[-1] // 12 - 1)
    lnote = ""
    if held and fam == "blow":                                                # 和 vcsl.py 一样：音域中间的音在参考响度上
        lv = note_levels("yinse:" + out, ps); up = float(np.clip(10 * np.log10(np.mean(10 ** (lv / 10))) - np.median(lv), 0, 12))
        if up >= 1.0:
            t["level_db"] = round(t["level_db"] + up, 1); json.dump(t, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
            lnote = " Level: raised by %.1f dB so that the middle of the range is at the reference level; the notes keep their relative levels." % up
    if held:
        how = "every note is one short stroke (%.0f ms, then it dies away) whatever its written length" % (t["stroke_s"] * 1000) if t.get("stroke_s") else ("plays several notes at once, each by %s voices slightly apart in pitch" % opts[opts.index("--ensemble") + 1] if "--ensemble" in opts else "plays several notes at once") if "--poly" in opts or "--ensemble" in opts else "a solo instrument: overlapping notes are slurred (`\"solo\": 0` in instrument_params for chords)"
        vib = "" if t.get("stroke_s") else (" Vibrato as measured in the samples by default (%g cents, %g Hz): change it with `vibrato_depth`." % (t["vibrato_cents"], t["vibrato_hz"])) if t.get("vibrato_cents") else " Plays straight by default (`vibrato_depth` adds vibrato)."
        desc = "%s: %s, %d sampled pitches (%s); %s.%s" % (spec["en"], "short notes" if t.get("stroke_s") else "sustained notes", len(ps), rng, how, vib)
    else:
        vels = sorted({round(x.get("velocity", 0), 2) for x in t["notes"]})
        desc = "%s: %d recordings, %d pitches (%s), %s.%s" % (spec["en"], n, len(ps), rng, "%d velocity layers" % len(vels) if len(vels) > 1 else "one velocity layer", rnote)
    notes = ("Keys and levels follow the library's SFZ (%s): the first round robin of every key and velocity layer; its `volume` (%.1f to %.1f dB) and velocity squared applied, each sample entered %s."
             % (", ".join(os.path.basename(s) for s in [spec["sfz"]] + ([spec["strokes"]] if spec.get("strokes") else [])), *info["vol"], "at the bottom and the top of its velocity layer" if held else "at the middle of its velocity layer"))
    if spec.get("shift"):
        sh = spec["shift"]; no = abs(sh) // 12
        notes += " The SFZ maps the samples %s %s the pitch they sound%s; here they are at the pitch they sound, measured from their harmonics%s." % (
            "an octave" if no == 1 else "%d octaves" % no, "below" if sh > 0 else "above", " (its octave control moves them back)" if sh > 0 else "", spec.get("shift_note", ""))
    if spec.get("strokes"): notes += " The timbre is the long notes'; the attack, the length of a stroke and its decay are measured from the short samples. The comparison figure is the long-note instrument's (%s)." % spec["stroke_base"]
    if info["tuned"] or info["skipped"]:
        notes += " %d samples carry a `tune` correction in the SFZ; it is applied" % (info["tuned"] + len(info["skipped"])) + (", except where it moves the note further from its key, left as recorded: %s." % ", ".join(info["skipped"]) if info["skipped"] else ".")
    if info["short"]: notes += " Not used, too short to measure: %s." % ", ".join(info["short"])
    if info.get("looped"): notes += " The samples are short (1.4-2 s) and loop while the key is held: their loops are played out to 4 s, as the sampler does, before measuring."
    meta = dict(name=name, owner=spec["owner"], zh=spec["zh"], family=fam, description=desc,
                source=dict(title=spec["title"], url=spec["url"], author=spec["author"], license=spec["license"]),
                extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=n, compare_db=db, table_version=t.get("version", 1),
                               command="python3 scripts/sfzlib.py %s  # muser yinse extract %s" % (name, " ".join("<short samples>" if o == short_dir else o for o in opts)),
                               notes=notes + lnote + spec.get("note", "") + (ERHU_KNOWN if spec.get("known") else "")))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("  recordings kept in", work)
    else:
        shutil.rmtree(work)
        if short_dir: shutil.rmtree(short_dir)
    print("%-22s %s  %d recordings  %.2f dB  %s" % (name, rng, n, db, " ".join(o for o in opts if o != short_dir)), flush=True)


# ---------------------------------------------------------------------------
# 打击乐：一个键一种打法，照库里的键位（它们都是自己的键位，不是 GM 的）；同一个键上的几个力度层是这件的几层，取每层的第一个轮换。
# pieces: {键: (名字, 中文)}；keep(r, k)：哪些 region 要（比如只要一支话筒的）。
KITS = {
    "unruly-drums-brushes": dict(owner="karoryfer", dir="karoryfer.unruly-drums", sfz="Programs/02-kit-brushes.sfz", base="Programs", auto=True, cc_defaults=True, mix=True, keep=lambda r, k: "stir" not in r["_path"],
        en="Drum kit played with brushes (Unruly Drums)", zh="鼓组（鼓刷）",
        title="Unruly Drums (SFZ, 02-kit-brushes.sfz, commit 9bf75c2)", url="https://github.com/sfzinstruments/karoryfer.unruly-drums", **KAR,
        note=" A jazz kit with brushes: three snares (22, 14, 13 inch), kicks, toms, hi-hat, crash, ride, woodblocks and rim clicks, on the library's own keys. All of the library's microphones mixed as it plays them by default. Brush stirs (loops) are not made."),
    "unruly-drums": dict(owner="karoryfer", dir="karoryfer.unruly-drums", sfz="Programs/01-kit-sticks.sfz", base="Programs", auto=True, cc_defaults=True, mix=True,
        en="Drum kit played with sticks (Unruly Drums)", zh="鼓组（鼓棒）",
        title="Unruly Drums (SFZ, 01-kit-sticks.sfz, commit 9bf75c2)", url="https://github.com/sfzinstruments/karoryfer.unruly-drums", **KAR,
        note=" Three snares (22, 14, 13 inch), kicks, toms, hi-hat, cymbals, woodblocks, on the library's own keys; all microphones mixed as the library plays them by default."),
    "big-rusty-drums": dict(owner="karoryfer", dir="karoryfer.big-rusty-drums", sfz="Programs/02-basic.sfz", base="Programs", auto=True, cc_defaults=True, mix=True, rename={34: "hi-hat pedal return", 36: "kick", 37: "snare side stick", 38: "snare center", 39: "snare edge", 40: "snare rimshot", 42: "hi-hat tight", 43: "tom 18", 44: "hi-hat foot chick", 45: "tom 15", 46: "hi-hat open", 47: "tom 14", 49: "crash", 50: "crash choke", 51: "ride", 52: "ride edge", 53: "ride bell", 54: "hi-hat tight shank", 55: "ride edge choke", 56: "hi-hat foot splash"},
        en="Drum kit (Big Rusty Drums)", zh="鼓组（Big Rusty Drums，老鼓）",
        title="Big Rusty Drums (SFZ, 02-basic.sfz, commit f07ce00)", url="https://github.com/sfzinstruments/karoryfer.big-rusty-drums", **KAR,
        note=" On the library's own keys; all microphones mixed as the library plays them by default."),
    "swirly-drums": dict(owner="karoryfer", dir="karoryfer.swirly-drums", sfz="Programs/Basic_kit.sfz", base="Programs", auto=True, cc_defaults=True, mix=True, strip=r"(?i)( vl\d+)?( rr\d+)?( (reso|btm|top))?$", keep=lambda r, k: not re.search(r"stir|flutter", r["_path"]),
        en="Drum kit with a marching kick (Swirly Drums)", zh="鼓组（Swirly Drums，行进大鼓当底鼓）",
        title="Swirly Drums (SFZ, Basic_kit.sfz, commit c40dafe)", url="https://github.com/sfzinstruments/karoryfer.swirly-drums", **KAR,
        note=" On the library's own keys; all microphones mixed as the library plays them by default."),
    "gogodze-drums": dict(owner="karoryfer", dir="karoryfer.gogodze-phu-vol-ii", sfz="Programs/Kit.sfz", base="Programs", auto=True, cc_defaults=True, mix=True, rename={36: "kick", 37: "snare side stick", 38: "snare center", 40: "snare edge", 41: "tom low", 42: "hi-hat tight", 43: "tom mid", 44: "hi-hat foot", 45: "tom high", 46: "hi-hat closed"},
        en="1970s-style drum kit (Gogodze Phu Vol II)", zh="七十年代风格的鼓组（Gogodze Phu Vol II）",
        title="Gogodze Phu Vol II (SFZ, Kit.sfz, commit 69a0274)", url="https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii", **KAR,
        note=" Kick, snare, three toms and hi-hat, \"vaguely trying to sound like the drums on Kim Jung Mi's Now (1973)\"; on the library's own keys, all microphones mixed."),
    "hat-with-the-phat": dict(owner="karoryfer", dir="Karoryfer.TheHatWithThePhat", sfz="Programs/02-basic.sfz", base="Programs", auto=True, cc_defaults=True, mix=True,
        en="Oversized hi-hat made of two ride cymbals (The Hat With The Phat)", zh="巨型踩镲（两片叮叮镲做的）",
        title="The Hat With The Phat (SFZ, 02-basic.sfz, commit afa76f2)", url="https://github.com/sfzinstruments/Karoryfer.TheHatWithThePhat", **KAR,
        note=" Its strokes on the library's own keys; all microphones mixed."),
    "drs-kit": dict(owner="drumgizmo", dir="DrumGizmo.DRSKit", sfz="DrumGizmo/DRSKit/Stereo/DrumGizmo DRSKit.sfz", base="DrumGizmo/DRSKit/Stereo", auto=True, cc_defaults=True, mix=True, aria_labels=True, hdcc=True, pans=True, switches=True, hat_chokes=True,
        en="Rock drum kit (DRSKit)", zh="摇滚鼓组（DRSKit）",
        title="DRSKit v1.0 (SFZ, Stereo/DrumGizmo DRSKit.sfz, commit b014489)", url="https://github.com/sfzinstruments/DrumGizmo.DRSKit",
        author="the DrumGizmo team and Jes Eiler (DRSDrums)", license="CC-BY-4.0",
        note=" On the library's own keys, its stereo mix of the microphones (panned as the library pans them, bleed off as it is by default). Open hi-hats and crashes are measured band by band (shimmer, kit version 2). Credit: \"DRSKit by the DrumGizmo team and Jes Eiler (DRSDrums), CC BY 4.0\"."),
    "naked-drums": dict(owner="wilkinsonaudio", dir="WilkinsonAudio.NakedDrums", sfz="Wilkinson Audio/Naked Drums/Stereo/Naked Drums.sfz", base="Wilkinson Audio/Naked Drums/Stereo", auto=True, cc_defaults=True, mix=True, aria_labels=True, mics_on=True,
        en="Drum kit (Naked Drums)", zh="鼓组（Naked Drums）",
        title="Naked Drums (SFZ by kinwie, Stereo/Naked Drums.sfz, commit 407732a)", url="https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums",
        author="Wilkinson Audio; SFZ by kinwie", license="CC-BY-4.0",
        note=" On the library's own keys, its microphones mixed as it plays them by default. Credit: \"Naked Drums by Wilkinson Audio, CC BY 4.0\"."),
    "salamander-drums": dict(owner="alexanderholm", dir="salamander-drumkit", sfz="ALL.sfz", base="", auto=True, cc_defaults=True, mix=True, strip=r"(?i) oh$",
        en="Drum kit (Salamander Drumkit)", zh="鼓组（Salamander Drumkit）",
        title="Salamander Drumkit (SFZ, ALL.sfz; a mirror, commit bf1f8ec)", url="https://github.com/utkorose/salamander-drumkit",
        author="Alexander Holm", license="CC-BY-SA-3.0",
        note=" On the library's own keys, the microphones mixed as the SFZ plays them. Credit: \"Salamander Drumkit by Alexander Holm, CC BY-SA 3.0\"."),
    "sams-sonor": dict(owner="samgreene", dir="SamsSonor", sfz="SamsSonor.sfz", base="", auto=True, cc_defaults=True, mix=True, aria_labels=True, mics_on=True,
        en="Drum kit (a Sonor Force 3001, Sam's Sonor)", zh="鼓组（Sonor Force 3001）",
        title="SamsSonor (SFZ, commit ef3e320)", url="https://github.com/sfzinstruments/SamsSonor", author="Sam Greene", license="CC-BY-SA-4.0",
        note=" On the library's own keys. Credit: \"Sam's Sonor by Sam Greene, CC BY-SA 4.0\"."),
    "ludwig-black-cortex": dict(owner="samuelsantana", dir="LudwigBlackCortex", sfz="Ludwig Black Cortex.sfz", base="", auto=True, cc_defaults=True, mix=True, strip=r"(?i) a vel\d+ mic .*$",
        en="Drum kit (a late-1970s Ludwig SuperClassic Black Cortex)", zh="鼓组（七十年代末的 Ludwig SuperClassic）",
        title="Ludwig Black Cortex (SFZ, commit b97f9dc)", url="https://github.com/samuelsantanaoficial/LudwigBlackCortex",
        author="Samuel Santana", license="MIT",
        note=" On the library's own keys, the microphones mixed as the SFZ plays them."),
    "cabasa": dict(owner="kinwie", dir="kinwie.dim-cabasa", sfz="Dim Cabasa.sfz", base="", auto=True, cc_defaults=True, mix=True,
        en="Cabasa", zh="卡巴萨（串珠沙铃）",
        title="Dim Cabasa (SFZ, commit 016457e)", url="https://github.com/sfzinstruments/kinwie.dim-cabasa", author="kinwie (played by Dimas Syah)", license="CC-BY-4.0",
        note=" A backward and a forward stroke (General MIDI keys 69 and 70). Credit: \"Dim Cabasa by kinwie, CC BY 4.0\"."),
    "tabla": dict(owner="mmiron", dir="freesound", sfz="tabla-kit.sfz", base="",
        en="Tabla (Indian hand drums): bayan bass strokes and dayan strokes", zh="塔布拉鼓（印度手鼓）：左手低音鼓 bayan、右手高音鼓 dayan 的各种击法（bol）",
        title="tabla bols (Freesound pack 8162)", url="https://freesound.org/people/mmiron/packs/8162/", author="mmiron (Freesound)", license="CC0-1.0",
        pieces={36: ("ghe", "ghe（左鼓开放低音）"), 37: ("ghe_long", "ghe（左鼓，余音长）"), 38: ("ghe_longer", "ghe（左鼓，余音更长）"), 39: ("ke", "ke（左鼓闷击）"),
                48: ("na", "na（右鼓边，响）"), 49: ("na_open", "na（更开放的）"), 50: ("na_sharp", "na（尖的）"), 51: ("tun", "tun（右鼓中心，响）"), 52: ("tun_2", "tun（另一下）"),
                53: ("te", "te（右鼓闷击）"), 54: ("te_ne", "te（ne）"), 55: ("te_middle_finger", "te（中指）"), 56: ("re", "re"), 57: ("tas", "tas（闷击）"), 58: ("dhec", "dhec（闷击）")},
        note=" Keys: bayan (left, bass drum) 36-39, dayan (right) 48-58. Compound bols are two keys at once: dha = na + ghe, dhin = tun + ghe (or na + ghe), dhit = te + ghe. One stroke per key, one dynamic."
             " The pitch-bent ghe (pressing the heel while it rings) is as recorded in 37-38 and cannot be shaped in muser."),
    "samba": dict(owner="freesound", dir="freesound", sfz="samba-kit.sfz", base="",
        en="Samba percussion: surdo, caixa, pandeiro, tamborim, agogo, chocalho, cuica", zh="森巴打击乐：苏尔多、卡夏、潘德罗、坦博林、阿哥哥、沙铃、奎卡",
        title="Freesound recordings, assembled for muser-yinse (2026-12-18)", url="https://freesound.org",
        author="Freesound users CWBudde, Paulo_Gonçalves (pandeiro), MeanRaccoon (tamborim), plotzki (surdo), Sassaby (caixa), BlueCircleSounds (agogo), CamTarn (chocalho), reinsamba (cuica)",
        license="CC-BY-4.0",
        pieces={35: ("surdo_muted", "苏尔多（闷击）"), 36: ("surdo_open", "苏尔多（开放）"), 37: ("caixa_rim", "卡夏（击鼓边）"), 38: ("caixa", "卡夏（军鼓）"), 40: ("caixa_rimshot", "卡夏（边击）"),
                43: ("pandeiro_bass", "潘德罗（拇指低音）"), 44: ("pandeiro_slap", "潘德罗（拍击）"), 45: ("pandeiro_tap", "潘德罗（指尖点）"),
                46: ("pandeiro_jingles_1", "潘德罗（铃片 1）"), 47: ("pandeiro_jingles_2", "潘德罗（铃片 2）"), 48: ("pandeiro_jingles_3", "潘德罗（铃片 3）"),
                49: ("pandeiro_low", "潘德罗（低音，另一只）"), 50: ("pandeiro_trill", "潘德罗（摇铃滚奏）"),
                51: ("tamborim_open", "坦博林（开放）"), 52: ("tamborim_muted", "坦博林（闷击）"), 67: ("agogo_high", "阿哥哥（高）"), 68: ("agogo_low", "阿哥哥（低）"),
                70: ("chocalho_forward", "沙铃（向前推）"), 82: ("chocalho_back", "沙铃（往回拉）"), 78: ("cuica_high", "奎卡（高）"), 79: ("cuica_low", "奎卡（低）")},
        note=" Keys: surdo 35-36, caixa 37-40, pandeiro 43-50, tamborim 51-52, then General MIDI's agogo (67-68), cuica (78-79) and two shaker keys (70, 82). One stroke per key, one dynamic."
             " The surdo, tamborim and cuica hits were cut from longer recordings (onset to the next onset). Sounds used (freesound.org/s/<id>): "
             "pandeiro 31331 31332 31333 (CWBudde, CC BY 4.0), 182565 182566 182567 182569 182570 (Paulo_Gonçalves, CC BY 4.0); tamborim 844754 (MeanRaccoon, CC0); "
             "surdo 36127 (plotzki, CC0); caixa 531784 531785 511274 (Sassaby, CC0); agogo 524019 524022 (BlueCircleSounds, CC0); chocalho 556069 556070 (CamTarn, CC0); cuica 21715 21722 (reinsamba, CC BY 4.0)."
             " Credit: \"Samba percussion from Freesound: CWBudde, Paulo_Gonçalves, reinsamba (CC BY 4.0); MeanRaccoon, plotzki, Sassaby, BlueCircleSounds, CamTarn (CC0)\"."),
    "bobobo": dict(owner="karoryfer", dir="karoryfer.gogodze-phu-vol-i", sfz="Programs/Bobobo.sfz", base="Programs",
                   en="Bobobo drums (five drums from Ghana)", zh="加纳 bobobo 鼓",
                   title="Gogodze Phu Vol I (SFZ, Bobobo.sfz, commit 7452f62)", url="https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i", **KAR,
                   pieces={36: ("bass", "低音鼓"), 38: ("tenor_large", "中音鼓（大）"), 39: ("tenor_large_2", "中音鼓（大，第二种打法）"), 40: ("tenor_small", "中音鼓（小）"),
                           41: ("tenor_small_2", "中音鼓（小，第二种打法）"), 43: ("treble_large", "高音鼓（大）"), 44: ("treble_large_2", "高音鼓（大，第二种打法）"),
                           45: ("treble_small", "高音鼓（小）"), 46: ("treble_small_2", "高音鼓（小，第二种打法）")},
                   note=" The library's keys (36-46), not General MIDI's. One stroke for the bass drum and two for each of the others, as recorded; four velocity layers each. The library's tune, mute and tune-spread controls are not made here."),
    "cajon": dict(owner="karoryfer", dir="karoryfer.gogodze-phu-vol-i", sfz="Programs/Cajon.sfz", base="Programs", keep=lambda r, k: r["_path"].endswith("_cnd.wav") and k != 57,
                  en="Cajon", zh="卡洪鼓",
                  title="Gogodze Phu Vol I (SFZ, Cajon.sfz, commit 7452f62)", url="https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i", **KAR,
                  pieces={48: ("hit_1", "拍击（位置 1，中心）"), 49: ("hit_2", "拍击（位置 2）"), 50: ("hit_3", "拍击（位置 3）"), 51: ("hit_4", "拍击（位置 4）"), 52: ("hit_5", "拍击（位置 5，上沿）"),
                          53: ("side", "侧面拍"), 54: ("side_2", "侧面拍（另一种）"), 55: ("no_snare_1", "拍击（去掉响弦，像康加）"), 56: ("no_snare_2", "拍击（去掉响弦，另一个位置）")},
                  note=" The library's keys (48-56). It records two microphones at once (a dynamic and a condenser) and plays both; here the condenser only. The finger rolls (key 57: held, with a dynamics and a location control) are not single hits and are not made."),
    "body-percussion": dict(owner="karoryfer", dir="body_percussion", sfz="Programs/body.sfz", base="Programs",
                            en="Body percussion (stomps, slaps, claps, snaps)", zh="身体打击乐（跺脚、拍身体、拍手、打响指）",
                            title="body_percussion (SFZ, body.sfz, commit 4ac9d89)", url="https://github.com/sfzinstruments/body_percussion", **KAR,
                            pieces={36: ("heel_l", "脚跟（左）"), 37: ("heel_r", "脚跟（右）"), 38: ("half_stomp_l", "半跺脚（左）"), 39: ("half_stomp_r", "半跺脚（右）"),
                                    40: ("stomp_l", "跺脚（左）"), 41: ("stomp_r", "跺脚（右）"), 42: ("belly_side_l", "拍肚子侧面（左）"), 43: ("belly_side_r", "拍肚子侧面（右）"),
                                    44: ("belly_center_l", "拍肚子中间（左手）"), 45: ("belly_center_r", "拍肚子中间（右手）"), 46: ("chest_thump", "捶胸"), 47: ("chest_side_l", "拍胸口侧面（左）"),
                                    48: ("chest_side_r", "拍胸口侧面（右）"), 49: ("shoulder_l", "拍肩膀（左）"), 50: ("shoulder_r", "拍肩膀（右）"), 51: ("head", "拍头"),
                                    52: ("cheek_l_out", "弹脸颊（左，鼓腮）"), 53: ("cheek_l_in", "弹脸颊（左，吸腮）"), 54: ("cheek_r_out", "弹脸颊（右，鼓腮）"), 55: ("cheek_r_in", "弹脸颊（右，吸腮）"),
                                    56: ("snap_l", "响指（左）"), 57: ("snap_r", "响指（右）"), 58: ("pinky_snap_l", "小指响指（左）"), 59: ("pinky_snap_r", "小指响指（右）"),
                                    60: ("finger_clap", "指拍"), 61: ("hand_clap", "拍手")},
                            note=" The library's keys (36-61). Two velocity layers where the library has them."),
    "taiko": dict(owner="sccollins", dir="Taiko-Drums", sfz="library/SCC Taiko Drums.sfz", auto=True,
                  en="Taiko drums (Japanese)", zh="太鼓（日本）",
                  title="SCC Taiko Drums v1.0, Floe version (SCC Taiko Drums.sfz, commit 98b4bd1)", url="https://github.com/floe-audio/Taiko-Drums",
                  author="S. Christian Collins (programming); samples by Subaqueous (Free Taiko Drum Rack) and Freesound contributors", license="CC-BY-SA-4.0",
                  rename={60: "Taiko 10 single", 65: "Taiko 10"}, pzh={"Taiko Crash": "太鼓（重击）", "Taiko Rims": "敲鼓边", "Taiko Sticks": "鼓槌互击"},
                  note=" Ten drums and their rims and sticks; the library puts each drum on a pair of keys (white and black) for rolls, here the white key only. The recordings carry their room."),
    "world-percussion": dict(owner="freepats", dir="world-percussion", sfz="WorldPercussion 20200905.sfz", auto=True, keep=lambda r, k: k not in (60, 62, 63, 64, 65, 66),
                             en="World percussion: flamenco cajon, bongos, egg shaker, tambourine, castanets, maracas, darbuka", zh="世界打击乐：弗拉门戈卡洪、邦戈、蛋形沙锤、铃鼓、响板、沙锤、达布卡",
                             title="World Percussion (FreePats, SFZ 2020-09-05, commit e54eb29)", url="https://github.com/freepats/world-percussion", author="Xavimart, Gonzalo and Roberto; FreePats project", **FP,
                             note=" The library's claves and congas (keys 60, 62-66) are made from VCSL samples, already in `kit/vcsl/*`: not made here."),
    "avl-percussion": dict(owner="avl", dir="avl-percussions", sfz="AVL_Drumkits_Percussion-1.0.sfz", auto=True,
                           en="AVL percussion: cajon, woodblock, claps, snaps, bongos, maracas, tambourine, cowbell, claves, water glass", zh="AVL 打击乐：卡洪、木鱼、拍手、响指、邦戈、沙锤、铃鼓、牛铃、响棒、水杯",
                           title="AVL Drumkits Percussion 1.0 (SFZ, commit 86e91b9)", url="https://github.com/studiorack/avl-percussions", author="Glen MacArthur (AV Linux)", license="CC-BY-SA-3.0",
                           note=" Five velocity layers each."),
    "marching-snare": dict(owner="musescore", dir="mdl", sfz="resources/sound/MDL_Snare.sfz", base="resources/sound", auto=True, keys=(57, 76),
               en='Marching snare (solo)', zh='行进军鼓（独奏）',
               title="MuseScore Drumline 1.3 (MDL_Snare.sfz, commit b01159c)", url="https://github.com/musescore/mdl",
               author="S. Christian Collins (programming); recorded by Amir Oosman and S. Christian Collins", license="CC0-1.0",
               note=' Single strokes only: the sustained buzz roll (a looped sample) is not made. The samples are Ogg Vorbis (lossy) in the library.'),
    "marching-snare-line": dict(owner="musescore", dir="mdl", sfz="resources/sound/MDL_SnareLine.sfz", base="resources/sound", auto=True, keys=(57, 77),
               en='Marching snare line (several snares in unison)', zh='行进军鼓组（几面齐奏）',
               title="MuseScore Drumline 1.3 (MDL_SnareLine.sfz, commit b01159c)", url="https://github.com/musescore/mdl",
               author="S. Christian Collins (programming); recorded by Amir Oosman and S. Christian Collins", license="CC0-1.0",
               note=' The snare-line strokes only (keys 57-77); the metronome, claps, bells and drum-set cymbals on the lower keys come from other kits and are not made. The buzz roll is not made. The samples are Ogg Vorbis (lossy) in the library.'),
    "marching-tenors": dict(owner="musescore", dir="mdl", sfz="resources/sound/MDL_Tenors.sfz", base="resources/sound", auto=True, keys=(45, 107),
               en='Marching tenors (quads: four drums and two spocks)', zh='行进多音鼓（四只鼓加两只小鼓）',
               title="MuseScore Drumline 1.3 (MDL_Tenors.sfz, commit b01159c)", url="https://github.com/musescore/mdl",
               author="S. Christian Collins (programming); recorded by Amir Oosman and S. Christian Collins", license="CC0-1.0",
               note=' Drums 1-4 from high to low and the two small spock drums, each with hits, rim shots, rims, crushes, rods, dreads, stick shots and more. Rolls are not made. The samples are Ogg Vorbis (lossy) in the library.'),
    "marching-bass-line": dict(owner="musescore", dir="mdl", sfz="resources/sound/MDL_BassLine.sfz", base="resources/sound", auto=True, stem_names="bass drum", keys=(48, 106),
               en='Marching bass drums (five pitched drums)', zh='行进大鼓组（五只不同音高）',
               title="MuseScore Drumline 1.3 (MDL_BassLine.sfz, commit b01159c)", url="https://github.com/musescore/mdl",
               author="S. Christian Collins (programming); recorded by Amir Oosman and S. Christian Collins", license="CC0-1.0",
               note=' Bass drums 1-5 from high to low: hits, rims, crushes, sticks-in, hand mutes; where the library maps the same drum to two keys, the lower key only. Rolls are not made. The samples are Ogg Vorbis (lossy) in the library.'),
    "marching-cymbals": dict(owner="musescore", dir="mdl", sfz="resources/sound/MDL_CymbalLine.sfz", base="resources/sound", auto=True, stem_names="cymbals", keys=(36, 100),
               en='Marching cymbal line (crash pairs, chokes, sizzles, suspended cymbal)', zh='行进镲组（对镲、闷镲、嘶嘶声、吊镲）',
               title="MuseScore Drumline 1.3 (MDL_CymbalLine.sfz, commit b01159c)", url="https://github.com/musescore/mdl",
               author="S. Christian Collins (programming); recorded by Amir Oosman and S. Christian Collins", license="CC0-1.0",
               note=' Strokes the library keeps on several keys are made once. The whale call (a looped scrape) is not made. The samples are Ogg Vorbis (lossy) in the library. Known: cymbals compare high (6.0 dB): the 64-partial limit makes crashes thinner than recorded (as in `kit/vcsl/orchestral-percussion`; in TODO.md).'),
}


def comment_labels(sfz):
    """每个采样文件名 → 它前面最近的一行注释（库给这件起的名字）；`//+` 标签、注释掉的 opcode 不算。"""
    lab, cur = {}, None
    for ln in open(sfz, errors="ignore").read().split("\n"):
        t = ln.strip()
        if t.startswith("//") and "=" not in t and not t.startswith("//+"):
            c = re.sub(r"^[/\s*\-=+#]+|[\s*\-=+#]+$", "", t)
            if c and not re.match(r"(?i)^(sfz|created|by |www|http|licen|programming|musescore|this file|auto-generated)", c): cur = c
        for m in re.finditer(r"(?i)sample=([^\n]*?\.(?:wav|flac|ogg))", t): lab.setdefault("/".join(m[1].replace("\\", "/").split("/")[-2:]), cur)
    return lab


def kit_skip(r, spec=None):
    """不是单击的 region：放开键才响的、轮换的第二个以后、随机的、循环的（滚奏）、要踩 CC 才响的。
    spec 有 cc_defaults 时：CC 条件按默认值判断（cc_ok，话筒音量、踏板之类的 CC 都在默认位置时响的就要），不是一律不要。"""
    if r.get("trigger") in ("release", "release_key") or int(r.get("seq_position", 1)) != 1 or float(r.get("lorand", 0)) > 0: return True
    if r.get("loop_mode", "") in ("loop_continuous", "loop_sustain"): return True
    if spec and spec.get("switches") and switched_off(r): return True
    if spec and spec.get("cc_defaults"):
        over = dict(spec.get("cc") or {}); r["_use_hdcc"] = bool(spec.get("hdcc"))
        if spec.get("mics_on"):                                               # 话筒音量 CC 当门用的库（locc=1：音量大于 0 才响），GUI 才把它们推上去：这里全开
            over.update({int(k[4:]): 127 for k, v in r.items() if re.fullmatch(r"locc\d+", k) and float(v) <= 1 and k != "locc1" and int(k[4:]) not in over})
        return any(k.startswith(("on_locc", "on_hicc")) for k in r) or not cc_ok(r, over)
    for k, v in r.items():
        if k.startswith(("on_locc", "on_hicc")): return True
        if re.fullmatch(r"locc\d+", k) and float(v) > 0: return True
        if re.fullmatch(r"hicc\d+", k) and float(v) < 127: return True
    return False


def auto_pieces(spec, regs):
    """{键: (名字, 中文)}：名字取库里的注释（太笼统的取采样文件名），同一组采样放在几个键上的只要最低的那个键。"""
    lab = comment_labels(os.path.join(SAMPLES, spec["dir"], spec["sfz"])); keys = {}
    for r in regs:
        if kit_skip(r, spec): continue
        k = keynum(r.get("pitch_keycenter", r.get("key", r.get("lokey", 60))))
        lo, hi = spec.get("keys", (0, 127))
        if lo <= k <= hi and not (spec.get("keep") and not spec["keep"](r, k)): keys.setdefault(k, []).append(r)
    tail = lambda r: "/".join(r["_path"].split("/")[-2:])
    keys_of = {}
    for k, rs in keys.items(): keys_of.setdefault(lab.get(tail(rs[0])), set()).add(k)
    out, sigs, used = {}, set(), set()
    for k, rs in sorted(keys.items()):
        sig = tuple(sorted(r["_path"] for r in rs))
        if sig in sigs: continue
        sigs.add(sig); f = os.path.basename(rs[0]["_path"]); label = lab.get(tail(rs[0])) or ""
        stem = re.sub(r"(?i)([_\- ]?(rr|v|vl|dl|vel)?\d+[a-z]?|[_\-](l|r|p|pp|mp|mf|f|ff))+$", "", os.path.splitext(f)[0])
        if not re.search(r"[a-z]", stem, re.I): stem = os.path.basename(os.path.dirname(rs[0]["_path"])) + " " + stem
        generic = spec.get("stem_names") or not label or re.fullmatch(r"(?i)(rr\d+|loop_mode.*|randomregion.*)", label) or len(keys_of.get(label, ())) > 1
        words = re.sub(r"[_\-]+", " ", re.sub(r"^(sp)?\d+[_\- ]", "", stem)).strip()
        if not generic: en = label
        elif not spec.get("stem_names") and label and re.fullmatch(r"(?i)(drum|spock) \d+", label): en = "%s %s" % (label, words)  # 同一只鼓的几种打法
        else: en = re.sub(r"[_\-]+", " ", stem).strip()
        if spec.get("stem_names") and re.match(r"\d", stem): en = "%s %s" % (spec["stem_names"], re.sub(r"[_\-]+", " ", stem))   # 文件名开头的数字是第几只鼓 / 镲
        else: en = re.sub(r"([a-z])([A-Z])", r"\1 \2", re.sub(r"^\d+[_\- ]+|[_\- ]+$", "", en)).strip() or en
        if spec.get("aria_labels"):                                           # ARIA 的 master_label / group_label（kinwie 转的库）："Snare1 Sidestick"
            en = " ".join(x for x in (rs[0].get("master_label"), rs[0].get("group_label")) if x and not re.fullmatch(r"(?i)v?\d+( one)?", x)) or en
        if spec.get("strip"): en = re.sub(spec["strip"], "", en).strip()
        en = spec.get("rename", {}).get(k, en)
        nm = re.sub(r"[^a-z0-9]+", "_", en.lower()).strip("_") or "piece"
        if nm in used: nm = "%s_%d" % (nm, k)
        used.add(nm); out[k] = (nm, spec.get("pzh", {}).get(k, spec.get("pzh", {}).get(en, en)))
    return out


def build_kit(name):
    spec = KITS[name]; d = os.path.join(SAMPLES, spec["dir"]); base = os.path.join(d, spec.get("base", os.path.dirname(spec["sfz"])))
    by = {}
    regs = regions(os.path.join(d, spec["sfz"]), base)
    if spec.get("auto"): spec["pieces"] = auto_pieces(spec, regs)
    for r in regs:
        if kit_skip(r, spec): continue
        k = keynum(r.get("pitch_keycenter", r.get("key", r.get("lokey", 60))))
        if k not in spec["pieces"] or (spec.get("keep") and not spec["keep"](r, k)): continue
        v = (int(r.get("lovel", 0)), int(r.get("hivel", 127)))
        if spec.get("mix"): by.setdefault(k, {}).setdefault(v, []).append(r)   # 多话筒的库：同一下的几路话筒加在一起（像库自己默认那样一起响）
        else: by.setdefault(k, {}).setdefault(v, [r])
    work = tempfile.mkdtemp(); items = []; pieces = {}
    for k, (piece, zh) in sorted(spec["pieces"].items()):
        ls = by.get(k)
        if not ls: raise SystemExit("%s: no samples for key %d (%s)" % (name, k, piece))
        split = {v: r for v, r in ls.items() if v != (0, 127)} or ls
        for (lo, hi), rs in sorted(split.items()):
            at = 0.8 if (lo, hi) == (0, 127) else round((lo + hi) / 2 / 127, 2); x = np.zeros((0, 2))
            for r in rs:
                vt = float(r.get("amp_veltrack", 100)) / 100
                g = float(r.get("volume", 0)) + 20 * np.log10(1 - vt + vt * at * at)
                y = load_any(r["_path"], int(r.get("offset", 0)))[: 10 * 48000] * 10 ** (g / 20)
                if spec.get("pans"): a = (pan_of(r) + 1) * np.pi / 4; y = y * [2 ** 0.5 * np.cos(a), 2 ** 0.5 * np.sin(a)]   # 单声道的话筒照库里的声像摆
                if len(y) > len(x): x = np.r_[x, np.zeros((len(y) - len(x), 2))]
                x[: len(y)] += y
            items.append((k, piece, at, x))
        pieces[piece] = dict(key=k, zh=zh)
    if spec.get("hat_chokes"):                                                # 合上的踩镲掐断所有开着的（不只是 46 键那一个）
        opened = [p["key"] for n, p in pieces.items() if "hat" in n and "open" in n]
        for n, p in pieces.items():
            if "hat" in n and re.search(r"closed|foot", n): p["chokes"] = opened
    top = max(np.abs(x).max() for *_, x in items)
    items = [it for it in items if np.abs(it[3]).max() > top * 1e-3]   # 低于最响 60 dB 的力度层（veltrack 把最轻一层压没了）不要
    for k, piece, at, x in items: wavfile.write(os.path.join(work, "%d_%s_v%.2f.wav" % (k, piece, at)), 48000, (x / top * 0.9).astype(np.float32))
    json.dump({"name": spec["en"], "pieces": pieces}, open(os.path.join(work, "kit.json"), "w"), ensure_ascii=False, indent=1)
    out_dir = os.path.join(ROOT, "instruments", "kit", spec["owner"], name); os.makedirs(out_dir, exist_ok=True); out = os.path.join(out_dir, name + ".yinse.json")
    muser("yinse", "extract", "--kit", work, "-o", out, "--name", spec["en"])
    db = float(re.search(r"mean spectral difference ([\d.]+) dB", muser("yinse", "compare", out, work)).group(1)); t = json.load(open(out))
    meta = dict(name=name, owner=spec["owner"], zh=spec["zh"], family="kit",
                description="%s: %d pieces, one stroke per key, on the library's own keys (%d-%d). The key table is in the README beside this file." % (spec["en"], len(pieces), min(spec["pieces"]), max(spec["pieces"])),
                source=dict(title=spec["title"], url=spec["url"], author=spec["author"], license=spec["license"]),
                extracted=dict(muser=muser("--version").split()[-1], date=str(datetime.date.today()), recordings=len(items), compare_db=db, kit_version=t.get("version", 1),
                               command="python3 scripts/sfzlib.py %s  # muser yinse extract --kit" % name,
                               notes="Keys and levels follow the library's SFZ (%s): the first round robin of every key and velocity layer; its `volume` and velocity squared applied, each sample entered at the middle of its velocity layer; at most the first 10 s of a sample.%s"
                                     % (os.path.basename(spec["sfz"]), spec.get("note", ""))))
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("  recordings kept in", work)
    else: shutil.rmtree(work)
    print("%-22s %d pieces  %d recordings  %.2f dB" % (name, len(pieces), len(items), db), flush=True)


if __name__ == "__main__":
    for nm in sys.argv[1:] or list(LIBS) + list(KITS):
        (build_kit if nm in KITS else build)(nm)
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "index.py")], check=True)
