"""Upload finished episodes to YouTube as PRIVATE drafts, with everything from the upload pack.

  uv run --extra youtube python -m paperstudio.publish.upload <pack_dir> <videos_dir> --client-secret <client_secret.json>
         [--only EPA02] [--skip EP001] [--dry-run]

<pack_dir>   the unzipped upload pack: one folder per episode (EP001_first-americans/ ...) holding metadata.json,
             thumbnail_4k.jpg / thumbnail_1280.jpg, subtitles.en.srt, subtitles.vi.srt
<videos_dir> the MP4s (EP001_first_americans_v4.mp4 ...); the highest _vN per episode code is used

Every video goes up as private, not made for kids, category Education, English, with the Vietnamese title and
description as a localisation, then the thumbnail and both caption tracks. Nothing is ever made public: review
each video on YouTube, then switch it to Public or schedule it in Studio.

Progress is saved to <pack_dir>/upload_state.json after every step, so a rerun (after a network drop, or the next
day if the daily quota runs out) carries on where it stopped and never uploads the same video twice.
The Google sign-in happens once in your browser; the token is kept next to the client secret file (token.json).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
EDUCATION = "27"
THUMB_MAX = 2 * 1024 * 1024  # thumbnails.set limit
CAPTIONS = (("en", "English"), ("vi", "Tiếng Việt"))
VERSION = re.compile(r"_v(\d+)\.mp4$", re.IGNORECASE)


# ------------------------------------------------------------------ plan (no network)
def pick_video(videos: Path, code: str) -> Path | None:
    found = sorted(videos.glob(f"{code}_*.mp4"), key=lambda p: int(m.group(1)) if (m := VERSION.search(p.name)) else 0)
    return found[-1] if found else None


def pick_thumb(ep: Path) -> Path | None:
    for name in ("thumbnail_4k.jpg", "thumbnail_1280.jpg"):
        p = ep / name
        if p.exists() and p.stat().st_size <= THUMB_MAX:
            return p
    return None


def video_body(meta: dict, desc_en: str, desc_vi: str) -> dict:
    return {
        "snippet": {"title": meta["title_en"], "description": desc_en,
                    "tags": [t.strip() for t in meta["tags"].split(",") if t.strip()],
                    "categoryId": EDUCATION, "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False,
                   "embeddable": True, "license": "youtube"},
        "localizations": {"vi": {"title": meta["title_vi"], "description": desc_vi}},
    }


def plan(pack: Path, videos: Path, only: set[str] | None, skip: set[str] | None = None) -> list[dict]:
    items = []
    for ep in sorted(p for p in pack.iterdir() if p.is_dir() and (p / "metadata.json").exists()):
        code = ep.name.split("_")[0]
        if (only and code not in only) or (skip and code in skip):
            continue
        meta = json.loads((ep / "metadata.json").read_text(encoding="utf-8"))
        item = {"code": code, "dir": ep, "video": pick_video(videos, code), "thumb": pick_thumb(ep),
                "captions": {lang: ep / f"subtitles.{lang}.srt" for lang, _ in CAPTIONS},
                "body": video_body(meta, meta["description_en"], meta["description_vi"])}
        missing = [k for k in ("video", "thumb") if item[k] is None]
        missing += [f"subtitles.{lang}.srt" for lang, p in item["captions"].items() if not p.exists()]
        item["missing"] = missing
        items.append(item)
    return items


# ------------------------------------------------------------------ YouTube
def service(client_secret: Path):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token = client_secret.with_name("token.json")
    creds = Credentials.from_authorized_user_file(str(token), SCOPES) if token.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        creds = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES).run_local_server(port=0)
    token.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def _resumable(request, label: str):
    from googleapiclient.errors import HttpError

    response, tries = None, 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                print(f"  {label}: {int(status.progress() * 100)}%", flush=True)
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and tries < 6:
                tries += 1
                time.sleep(2 ** tries)
                continue
            raise
        except OSError:  # dropped connection: the resumable session continues from the last chunk
            if tries >= 6:
                raise
            tries += 1
            time.sleep(2 ** tries)
    return response


def upload_one(yt, item: dict, state: dict, save) -> None:
    from googleapiclient.http import MediaFileUpload

    st = state.setdefault(item["code"], {})
    if "video_id" not in st:
        media = MediaFileUpload(str(item["video"]), mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True)
        req = yt.videos().insert(part="snippet,status,localizations", body=item["body"], media_body=media)
        st["video_id"] = _resumable(req, item["video"].name)["id"]
        st["file"] = item["video"].name
        save()
    vid = st["video_id"]
    if not st.get("thumbnail"):
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(item["thumb"]), mimetype="image/jpeg")).execute()
        st["thumbnail"] = True
        save()
    for lang, name in CAPTIONS:
        if st.get(f"captions_{lang}"):
            continue
        media = MediaFileUpload(str(item["captions"][lang]), mimetype="application/octet-stream")
        body = {"snippet": {"videoId": vid, "language": lang, "name": name, "isDraft": False}}
        yt.captions().insert(part="snippet", body=body, media_body=media).execute()
        st[f"captions_{lang}"] = True
        save()
    print(f"  done: https://studio.youtube.com/video/{vid}/edit (private)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pack", type=Path)
    ap.add_argument("videos", type=Path)
    ap.add_argument("--client-secret", type=Path, default=None)
    ap.add_argument("--only", default=None, help="comma-separated episode codes, e.g. EP001,EPA02")
    ap.add_argument("--skip", default=None, help="comma-separated codes already on the channel (uploaded by hand)")
    ap.add_argument("--dry-run", action="store_true", help="check files and print the plan; no sign-in, no upload")
    a = ap.parse_args()
    items = plan(a.pack, a.videos, set(a.only.split(",")) if a.only else None, set(a.skip.split(",")) if a.skip else None)
    state_path = a.pack / "upload_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    for it in items:
        done = state.get(it["code"], {}).get("video_id")
        print(f"{it['code']}: {it['video'].name if it['video'] else '-'} | {it['body']['snippet']['title']}"
              + (f" | already uploaded ({done})" if done else "") + (f" | MISSING {it['missing']}" if it["missing"] else ""))
    if any(it["missing"] for it in items):
        sys.exit("Some files are missing (see above). Nothing was uploaded.")
    if a.dry_run or not items:
        return
    if not a.client_secret or not a.client_secret.exists():
        sys.exit("Give --client-secret <path to client_secret.json> (see the setup guide).")

    def save():
        state_path.write_text(json.dumps(state, indent=1), encoding="utf-8")

    from googleapiclient.errors import HttpError

    yt = service(a.client_secret)
    for it in items:
        print(f"{it['code']}: uploading", flush=True)
        try:
            upload_one(yt, it, state, save)
        except HttpError as e:
            reason = str(e)
            if "quotaExceeded" in reason or "uploadLimitExceeded" in reason:
                sys.exit(f"YouTube's daily quota is used up. Progress is saved; run the same command again tomorrow.\n{reason}")
            if "thumbnail" in reason.lower() and "permission" in reason.lower():
                sys.exit("Custom thumbnails need a verified channel (Studio > Settings > Channel > Feature eligibility).")
            raise
    print("All done. Every video is PRIVATE: watch them on YouTube, then publish or schedule in Studio.")


if __name__ == "__main__":
    main()
