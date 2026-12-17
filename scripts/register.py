"""Register another repository's sounds in registry.json. 把别人仓库里的乐器、波表登记到 registry.json。

    uv run python scripts/register.py <owner/name[@branch] | folder> [--only synth/someone/pad ...] [--remove]

The other repository is laid out like this one (instruments/<family>/<owner>/<name>/, wavetables/<owner>/<name>/) and has an index.json
written by its own copy of scripts/index.py. This reads that index and copies the entries here; then run scripts/index.py.
另一个仓库的摆法和这个库一样，有它自己的 index.json；这里读它、把条目记下来，之后跑 scripts/index.py。
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_index(repo: str) -> dict:
    if Path(repo).is_dir():
        return json.loads((Path(repo) / "index.json").read_text())
    name, _, branch = repo.partition("@")
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/{name}/{branch or 'main'}/index.json", timeout=30) as r:
        return json.loads(r.read())


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(__doc__)
        return 2
    repo, remove = args[0], "--remove" in args
    only = [a.removeprefix("yinse:") for a in args[args.index("--only") + 1:] if not a.startswith("--")] if "--only" in args else []
    path = ROOT / "registry.json"
    reg = json.loads(path.read_text())
    reg["libraries"] = [l for l in reg.get("libraries", []) if l.get("repo") != repo]
    if not remove:
        index = read_index(repo)
        lib = {"repo": repo}
        for kind in ("instruments", "wavetables"):
            keep = [{k: e[k] for k in ("spec", "name", "zh", "description", "license", "author", "kb", "frames") if k in e}
                    for e in index.get(kind, []) if not only or e["spec"].removeprefix("yinse:") in only]
            # 只登记带作者名的（yinse:<类>/<作者>/<名字>）：不和这个库里的名字撞
            lib[kind] = [e for e in keep if e["spec"].count("/") == 2]
        if not lib["instruments"] and not lib["wavetables"]:
            print(f"nothing to register in {repo} (names must be yinse:<family>/<owner>/<name>)")
            return 1
        reg["libraries"].append(lib)
        print(f"{repo}: {len(lib['instruments'])} instrument(s), {len(lib['wavetables'])} wavetable(s)")
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n")
    print("now run: uv run python scripts/index.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
