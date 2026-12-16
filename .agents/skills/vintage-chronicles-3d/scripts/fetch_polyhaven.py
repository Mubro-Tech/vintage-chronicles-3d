#!/usr/bin/env python3
"""Zero-key downloader & local cache for Poly Haven CC0 HDRIs and PBR textures."""
import argparse
import json
import urllib.request
from pathlib import Path

API_BASE = "https://api.polyhaven.com/files"


def download_file(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": "VintageChronicles3D/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            f.write(chunk)
    return dest


def fetch_hdri(asset_id: str, res: str, out_dir: Path) -> dict:
    req = urllib.request.Request(f"{API_BASE}/{asset_id}", headers={"User-Agent": "VintageChronicles3D/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    block = data.get("hdri", {})
    if res not in block:
        res = sorted(block.keys())[0]
    fmt = "hdr" if "hdr" in block[res] else list(block[res].keys())[0]
    dest = out_dir / "hdris" / f"{asset_id}_{res}.{fmt}"
    download_file(block[res][fmt]["url"], dest)
    return {"hdri": str(dest)}


def fetch_texture(asset_id: str, res: str, out_dir: Path) -> dict:
    req = urllib.request.Request(f"{API_BASE}/{asset_id}", headers={"User-Agent": "VintageChronicles3D/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    result = {}
    aliases = {
        "diffuse": ["Diffuse", "col", "albedo"],
        "roughness": ["Rough", "roughness"],
        "normal": ["nor_gl", "Normal", "nor_dx"],
        "displacement": ["Displacement", "disp"],
    }
    for key, cands in aliases.items():
        for cand in cands:
            if cand in data:
                rdict = data[cand]
                r_use = res if res in rdict else sorted(rdict.keys())[0]
                fmt = "jpg" if "jpg" in rdict[r_use] else list(rdict[r_use].keys())[0]
                dest = out_dir / "textures" / asset_id / f"{asset_id}_{key}_{r_use}.{fmt}"
                download_file(rdict[r_use][fmt]["url"], dest)
                result[key] = str(dest)
                break
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--type", choices=["hdri", "texture"], required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--res", default="1k")
    p.add_argument("--out", default="assets_cache")
    a = p.parse_args()
    out = Path(a.out)
    res = fetch_hdri(a.id, a.res, out) if a.type == "hdri" else fetch_texture(a.id, a.res, out)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()