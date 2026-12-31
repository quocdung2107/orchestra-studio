"""Schedule private uploads to go public at set times (YouTube "Schedule"), using the uploader's state file.

  uv run --extra youtube python -m paperstudio.publish.schedule <pack_dir> <schedule.json> --client-secret <client_secret.json>
         [--dry-run]

<schedule.json>: {"EPA02": "2027-01-05T15:00:00Z", ...} (UTC). Video ids come from <pack_dir>/upload_state.json.
Each video stays private until its time, then YouTube makes it public. To cancel or move one, change it in Studio.
Only videos that are still private are touched; a time in the past is refused.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .upload import service


def load_plan(pack: Path, sched: Path) -> list[tuple[str, str, str]]:
    state = json.loads((pack / "upload_state.json").read_text(encoding="utf-8"))
    times = json.loads(sched.read_text(encoding="utf-8"))
    now = dt.datetime.now(dt.UTC)
    out = []
    for code, when in sorted(times.items(), key=lambda kv: kv[1]):
        vid = state.get(code, {}).get("video_id")
        if not vid:
            sys.exit(f"{code}: no uploaded video in upload_state.json")
        t = dt.datetime.fromisoformat(when.replace("Z", "+00:00"))
        if t.tzinfo is None or t <= now:
            sys.exit(f"{code}: {when} must be a future UTC time like 2027-01-05T15:00:00Z")
        out.append((code, vid, t.strftime("%Y-%m-%dT%H:%M:%SZ")))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", type=Path)
    ap.add_argument("schedule", type=Path)
    ap.add_argument("--client-secret", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    items = load_plan(a.pack, a.schedule)
    vn = dt.timezone(dt.timedelta(hours=7))
    for code, vid, when in items:
        local = dt.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(vn)
        print(f"{code} {vid} -> {when} (Vietnam {local:%a %d/%m %H:%M})")
    if a.dry_run:
        return
    yt = service(a.client_secret)
    for code, vid, when in items:
        cur = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
        if cur.get("privacyStatus") != "private":
            print(f"{code}: skipped, already {cur.get('privacyStatus')}")
            continue
        status = {k: cur[k] for k in ("selfDeclaredMadeForKids", "embeddable", "license", "publicStatsViewable",
                                       "containsSyntheticMedia") if k in cur}
        status.update(privacyStatus="private", publishAt=when)
        yt.videos().update(part="status", body={"id": vid, "status": status}).execute()
        print(f"{code}: scheduled {when}")


if __name__ == "__main__":
    main()
