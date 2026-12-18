#!/usr/bin/env python3
"""Freesound 上的录音 → $SAMPLES/freesound，给 scripts/sfzlib.py 用（LIBS / KITS 里 dir="freesound" 的那些）。

    python3 scripts/freesound.py setup              # 下载 scripts/freesound/*.sfz 用到的每个声音、切出 CUTS、把 SFZ 拷过去
    python3 scripts/freesound.py pack <id> | search "<词>" ["<filter>"] | sound <id>   # 找声音
    python3 scripts/freesound.py map <目录> <out.sfz> [--trust-name]                  # 按量出的音高写一个 SFZ（新加的音色用）

下载原始文件要 Freesound 的 OAuth2 令牌（只看、搜不要）：
  1. 在 https://freesound.org/apiv2/apply/ 建一个应用，Callback URL 填 https://freesound.org/home/app_permissions/permission_granted/；
     ~/.config/freesound/credentials（权限 600）两行：client_id=…、client_secret=…
  2. python3 scripts/freesound.py auth：打印授权链接（带 PKCE），在浏览器里同意，把页面上的 code 贴回来；令牌存在 ~/.config/freesound/token.json，过期了自己续。
只收 CC0 和 CC BY 的声音（CC BY-NC 等不收）。文件名 = "<声音 id>__<Freesound 上的名字>"，SFZ 里就这样引用；每个目录的 sounds.json 是声音的元数据（作者、许可证、描述）。

SFZ（scripts/freesound/*.sfz）是这里写的映射：键 = 量出来的音高（map 命令），tune = 拉到这个键差的音分；
CUTS 是从一段长录音里切出来的单下（森巴的坦博林、苏尔多、奎卡，卡农琴的每个音）：起点、长度（秒，48 kHz 单声道），末尾 10 ms 淡出。"""
import base64, hashlib, json, os, re, secrets, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.expanduser(os.environ.get("SAMPLES", "~/Music/Samples"))
DEST = os.path.join(SAMPLES, "freesound")
CFG = os.path.expanduser("~/.config/freesound")
API = "https://freesound.org/apiv2"
FIELDS = "id,name,license,type,samplerate,channels,duration,username,pack,tags,description,url,bitdepth"
OK_LIC = ("creativecommons.org/publicdomain/zero", "creativecommons.org/licenses/by/")

# 切出来的文件（相对 DEST）: (源声音 id, 源目录, 起点秒, 长度秒)
CUTS = {
    "samba/cut/tamborim_open_844754_t55.82.wav": (844754, "samba/tamborim", 55.82, 2.35),
    "samba/cut/tamborim_muted_844754_t83.42.wav": (844754, "samba/tamborim", 83.42, 2.02),
    "samba/cut/surdo_open_36127_t0.53.wav": (36127, "samba/surdo", 0.53, 1.08),
    "samba/cut/surdo_muted_36127_t5.43.wav": (36127, "samba/surdo", 5.43, 0.54),
    "samba/cut/cuica_high_21722_t2.69.wav": (21722, "samba/cuica", 2.69, 0.23),
    "samba/cut/cuica_low_21715_t0.79.wav": (21715, "samba/cuica", 0.79, 0.42),
}
KANUN = [(8.20, 1.54), (9.74, 2.09), (11.83, 2.12), (13.95, 2.05), (16.00, 1.82), (17.82, 2.45), (20.27, 2.14), (22.41, 2.27), (24.68, 2.18),
         (26.86, 2.61), (29.47, 2.35), (31.82, 2.85), (34.67, 2.17), (36.84, 1.90), (38.74, 2.52), (41.26, 2.45), (43.71, 3.05), (46.76, 3.21),
         (49.97, 3.99), (53.96, 2.34), (56.30, 3.54), (59.84, 3.79), (63.63, 2.86), (66.49, 4.0), (71.11, 4.0), (75.91, 4.0), (81.03, 4.0),
         (86.00, 4.0), (90.78, 4.0), (95.50, 4.0), (100.36, 4.0), (105.29, 4.0), (109.41, 4.0), (114.17, 4.0), (119.08, 3.591)]
CUTS.update({"kanun/cut/kanun_t%06.2f.wav" % t: (211133, "kanun", t, n) for t, n in KANUN})


def creds():
    d = {}
    for line in open(os.path.join(CFG, "credentials")):
        if "=" in line: k, v = line.split("=", 1); d[k.strip()] = v.strip().strip('"')
    return d


def save_token(t):
    old = os.umask(0o077); json.dump(t, open(os.path.join(CFG, "token.json"), "w")); os.umask(old)


def token():
    p = os.path.join(CFG, "token.json"); t = json.load(open(p))
    if time.time() - os.path.getmtime(p) > t.get("expires_in", 86400) - 600:
        c = creds()
        body = urllib.parse.urlencode(dict(client_id=c["client_id"], client_secret=c["client_secret"], grant_type="refresh_token", refresh_token=t["refresh_token"])).encode()
        t = json.load(urllib.request.urlopen(API + "/oauth2/access_token/", body)); save_token(t)
    return t["access_token"]


def auth():
    c = creds(); v = secrets.token_urlsafe(64)[:96]
    ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    print("Open in a browser, approve, and paste the code shown:\n%s/oauth2/authorize/?%s" % (API, urllib.parse.urlencode(
        dict(client_id=c["client_id"], response_type="code", state="yinse", code_challenge=ch, code_challenge_method="S256"))))
    code = input("code: ").strip()
    body = urllib.parse.urlencode(dict(client_id=c["client_id"], client_secret=c["client_secret"], grant_type="authorization_code", code=code, code_verifier=v)).encode()
    save_token(json.load(urllib.request.urlopen(API + "/oauth2/access_token/", body))); print("token saved in", CFG)


def req(url, raw=False):
    if not url.startswith("http"): url = API + url
    for _ in range(10):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": "Bearer " + token()}), timeout=120)
            return r if raw else json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429: print("rate limited, waiting", file=sys.stderr); time.sleep(60); continue
            raise SystemExit("HTTP %d %s: %s" % (e.code, url.split("?")[0], e.read()[:300]))
    raise SystemExit("rate limited")


def pages(url):
    while url:
        d = req(url); yield from d["results"]; url = d.get("next")


def short(s):
    lic = re.sub(r".*/(licenses|publicdomain)/", "", s["license"]).strip("/")
    return "%-8d %-50s %-10s %s %s/%s %5.1fs %s" % (s["id"], s["name"][:50], lic, s["type"], s.get("samplerate"), s.get("channels"), s.get("duration", 0), s["username"])


def fname(s):
    fn = "%d__%s" % (s["id"], s["name"].replace("/", "_"))
    return fn if fn.lower().endswith("." + s["type"]) else fn + "." + s["type"]


def get(sid, sub):
    """声音 sid 下载到 DEST/sub/，sounds.json 里记它的元数据。"""
    d = os.path.join(DEST, sub); os.makedirs(d, exist_ok=True); mp = os.path.join(d, "sounds.json")
    meta = {m["id"]: m for m in (json.load(open(mp)) if os.path.exists(mp) else [])}
    s = meta.get(sid) or req("/sounds/%d/?fields=%s" % (sid, FIELDS))
    if not any(x in s["license"] for x in OK_LIC): raise SystemExit("not CC0 / CC BY: " + short(s))
    fn = os.path.join(d, fname(s))
    if not os.path.exists(fn):
        data = req("/sounds/%d/download/" % sid, raw=True).read()
        open(fn + ".part", "wb").write(data); os.replace(fn + ".part", fn); print("ok", short(s))
    s["file"] = os.path.basename(fn); meta[sid] = s
    json.dump(list(meta.values()), open(mp, "w"), indent=1, ensure_ascii=False)
    return fn


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def cut(out, src, start, length):
    from scipy.io import wavfile
    y = load(src); a = int(round(start * 48000)); x = y[a:a + int(round(length * 48000))].copy(); x[-480:] *= np.linspace(1, 0, 480)
    os.makedirs(os.path.dirname(out), exist_ok=True); wavfile.write(out, 48000, x.astype(np.float32))


def setup():
    import shutil
    for f in sorted(os.listdir(os.path.join(ROOT, "scripts", "freesound"))):
        sfz = os.path.join(ROOT, "scripts", "freesound", f)
        for m in re.finditer(r"sample=(.+?)/(\d+)__", open(sfz).read()):
            get(int(m[2]), m[1])
        shutil.copy(sfz, os.path.join(DEST, f))
    for out, (sid, sub, start, length) in CUTS.items():
        p = os.path.join(DEST, out)
        if not os.path.exists(p): cut(p, get(sid, sub), start, length); print("cut", out)


# ---- map：按量出的音高写 SFZ ----
NOTE = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def f0(y, sr=48000, lo=40):
    from scipy.signal import find_peaks
    a = int(np.argmax(np.abs(y))) + int(0.1 * sr); x = y[a:a + sr]
    if len(x) < sr // 8: x = y[int(np.argmax(np.abs(y))):][:sr]
    n = 1 << 18; mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)); fr = np.fft.rfftfreq(n, 1 / sr); db = 20 * np.log10(mag / mag.max() + 1e-12)
    pk, _ = find_peaks(db, height=-35, distance=int(10 / (sr / n))); pk = [p for p in pk if lo < fr[p] < 6000]
    if not pk: return None
    has = lambda f: any(abs(1200 * np.log2(fr[p] / f)) < 30 for p in pk)
    top = fr[max(pk, key=lambda p: db[p])]
    return next((top / h for h in range(6, 0, -1) if top / h > lo and has(top / h) and (has(2 * top / h) or 2 * top / h > 6000)), top)


def name_note(fn):
    m = re.search(r"(?i)(?:^|[_\- ])([a-g])\s*(#|sharp|b(?![a-z]))?\s*(-?\d)(?![0-9])", os.path.splitext(fn)[0].split("__", 1)[-1])
    if not m: return None
    acc = (m[2] or "").lower(); return 12 * (int(m[3]) + 1) + NOTE[m[1].lower()] + (1 if acc in ("#", "sharp") else -1 if acc == "b" else 0)


def map_dir(d, out, trust_name=False):
    regs, seen = [], set()
    for fn in sorted(os.listdir(d)):
        if not re.search(r"\.(wav|flac|aiff?|mp3|ogg)$", fn, re.I): continue
        f = f0(load(os.path.join(d, fn))); m = 69 + 12 * np.log2(f / 440) if f else None; nn = name_note(fn)
        print("%-55s name=%s measured=%s" % (fn[:55], nn, "%.2f" % m if m else "?"))
        if trust_name and nn is not None: regs.append((nn, fn, 0 if m is None or abs(m - nn) > 0.6 else -round((m - nn) * 100)))
        elif m is not None: regs.append((int(round(m)), fn, -round((m - round(m)) * 100)))
    sub = os.path.basename(d.rstrip("/"))
    with open(out, "w") as fo:
        fo.write("// muser-yinse: generated by scripts/freesound.py (map) from %s; key = measured pitch, tune = cents to bring it to the key\n<group> lovel=1 hivel=127\n" % sub)
        for k, fn, tune in sorted(regs):
            if k in seen: print("duplicate key", k, fn); continue
            seen.add(k); fo.write("<region> key=%d tune=%d sample=%s/%s\n" % (k, tune, sub, fn))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "setup"
    if cmd == "setup": setup()
    elif cmd == "auth": auth()
    elif cmd == "sound": print(short(req("/sounds/%s/?fields=%s" % (sys.argv[2], FIELDS))))
    elif cmd == "pack":
        p = req("/packs/%s/" % sys.argv[2]); print(p["name"], "by", p["username"], p["num_sounds"], "sounds")
        for s in pages("/packs/%s/sounds/?page_size=150&fields=%s" % (sys.argv[2], FIELDS)): print(short(s))
    elif cmd == "search":
        q = dict(query=sys.argv[2], page_size=50, fields=FIELDS)
        if len(sys.argv) > 3: q["filter"] = sys.argv[3]
        d = req("/search/text/?" + urllib.parse.urlencode(q)); print(d["count"], "results")
        for s in d["results"]: print(short(s))
    elif cmd == "map": map_dir(sys.argv[2], sys.argv[3], "--trust-name" in sys.argv)
    else: raise SystemExit(__doc__)
