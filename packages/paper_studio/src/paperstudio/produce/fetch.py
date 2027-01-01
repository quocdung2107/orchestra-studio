"""Download the voice model and map data once, pinned by SHA-256.

  python -m paperstudio.produce.fetch [cache_dir]
"""

from __future__ import annotations

import hashlib
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
EARTH = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/"
ASSETS = {
    "models/kokoro-v1.0.onnx": (KOKORO, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "models/voices-v1.0.bin": (KOKORO, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
    "geo/ne_50m_land.geojson": (EARTH, "e874b27a51d146452be360cafb3cc50c86001074a67d534113e6534682f9826b"),
    "geo/ne_50m_lakes.geojson": (EARTH, "d350b75978b26fe839b797c2c529b2fb8f47fb3983c03f4964e36d5df9378a52"),
    "geo/ne_50m_rivers_lake_centerlines.geojson": (EARTH, "f286e0ce978fde999ca2d7a78c764be08542e19b63cded52b05c12d5173ccc51"),
    "geo/ne_50m_admin_1_states_provinces_lines.geojson": (EARTH, "72cca93c850d412628a5da4bc5ebfe21ba4d376eb34611bde6b623ee73f0fdcf"),
}


def default_cache() -> Path:
    return Path(os.environ.get("PAPERSTUDIO_CACHE") or Path.home() / ".cache" / "paperstudio")


def sha256(p: Path) -> str:
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(cache: Path, tries: int = 4) -> dict[str, Path]:
    out = {}
    for rel, (base, digest) in ASSETS.items():
        dest = cache / rel
        out[rel] = dest
        if dest.exists() and sha256(dest) == digest:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        for k in range(tries):
            try:
                urllib.request.urlretrieve(base + dest.name, tmp)
                break
            except (urllib.error.URLError, OSError):
                if k == tries - 1:
                    raise
                time.sleep(2 ** (k + 1))
        if (got := sha256(tmp)) != digest:
            tmp.unlink()
            raise SystemExit(f"{dest.name}: checksum {got[:12]}... is not the pinned one, file refused")
        tmp.replace(dest)
        print("fetched", rel, flush=True)
    return out


if __name__ == "__main__":
    fetch(Path(sys.argv[1]) if len(sys.argv) > 1 else default_cache())
