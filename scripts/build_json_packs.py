#!/usr/bin/env python3
"""Build compact gzipped road JSON packs from province PBFs (or full Iran extract)."""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROVINCES_FILE = ROOT / "provinces.json"
VERSIONS_FILE = ROOT / "versions.json"
IRAN_PBF = ROOT / "iran-latest.osm.pbf"
GEOFABRIK = "https://download.geofabrik.de/asia/iran-latest.osm.pbf"
SKIP = {
    "footway", "pedestrian", "path", "steps", "cycleway",
    "bridleway", "corridor", "construction", "proposed", "elevator",
}


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.check_call(cmd)


def ensure_tools() -> None:
    subprocess.check_call(["osmium", "--version"], stdout=subprocess.DEVNULL)


def download_iran() -> None:
    if IRAN_PBF.exists() and IRAN_PBF.stat().st_size > 50_000_000:
        return
    run(["curl", "-L", "--fail", "--retry", "3", "-o", str(IRAN_PBF), GEOFABRIK])


def extract_pbf(pid: str, bbox: list[float]) -> Path:
    DATA.mkdir(parents=True, exist_ok=True)
    clipped = DATA / f"{pid}-clip.osm.pbf"
    out = DATA / f"{pid}-roads.osm.pbf"
    bbox_str = ",".join(str(x) for x in bbox)
    run(["osmium", "extract", "--bbox", bbox_str, "--strategy", "complete_ways", "-o", str(clipped), "-O", str(IRAN_PBF)])
    run(["osmium", "tags-filter", str(clipped), "w/highway", "-o", str(out), "-O"])
    clipped.unlink(missing_ok=True)
    return out


def pbf_to_json_gz(pbf: Path, pid: str) -> tuple[Path, int]:
    import osmium

    class H(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.roads = []

        def way(self, w):
            if "highway" not in w.tags:
                return
            hw = w.tags["highway"]
            if hw in SKIP:
                return
            try:
                lats, lons = [], []
                for n in w.nodes:
                    if n.location.valid():
                        lats.append(n.location.lat)
                        lons.append(n.location.lon)
                if not lats:
                    return
                self.roads.append(
                    {
                        "i": int(w.id),
                        "h": hw,
                        "n": w.tags.get("name:fa") or w.tags.get("name") or w.tags.get("ref"),
                        "s": w.tags.get("maxspeed"),
                        "a": round(sum(lats) / len(lats), 6),
                        "o": round(sum(lons) / len(lons), 6),
                    }
                )
            except Exception:
                pass

    h = H()
    h.apply_file(str(pbf), locations=True)
    payload = {"v": 1, "province": pid, "count": len(h.roads), "roads": h.roads}
    gz_path = DATA / f"{pid}-roads.json.gz"
    with gzip.open(gz_path, "wt", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    return gz_path, len(h.roads)


def main() -> None:
    ensure_tools()
    # install python osmium if missing
    try:
        import osmium  # noqa: F401
    except ImportError:
        run([sys.executable, "-m", "pip", "install", "--quiet", "osmium"])

    download_iran()
    provinces = json.loads(PROVINCES_FILE.read_text(encoding="utf-8"))["provinces"]
    tag = datetime.now(timezone.utc).strftime("%Y%m%d")
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    repo = os.environ.get("GITHUB_REPOSITORY", "babakriazi/Hud2-Offline-Data")
    result = {
        "generated_at": generated,
        "version_tag": tag,
        "source": GEOFABRIK,
        "provinces": {},
    }
    for p in provinces:
        pid = p["id"]
        print("===", pid, flush=True)
        pbf = extract_pbf(pid, p["bbox"])
        gz, count = pbf_to_json_gz(pbf, pid)
        size_mb = round(gz.stat().st_size / (1024 * 1024), 2)
        result["provinces"][pid] = {
            "id": pid,
            "name_fa": p.get("name_fa"),
            "name_en": p.get("name_en"),
            "version": tag,
            "updated": generated[:10],
            "size_mb": size_mb,
            "count": count,
            "file": gz.name,
            "url": f"https://github.com/{repo}/releases/download/v{tag}/{gz.name}",
        }
        print(" ", count, "roads", size_mb, "MB", flush=True)

    VERSIONS_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Wrote", VERSIONS_FILE)


if __name__ == "__main__":
    main()
