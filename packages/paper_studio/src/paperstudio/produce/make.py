"""One command from script to upload pack. Every step is skipped when its inputs have not changed.

  python -m paperstudio.produce.make <slug> [...]      build these episodes
  python -m paperstudio.produce.make --pending         build what episodes/queue.json lists and has no passing report yet
         [--out DIR] [--max-minutes N] [--workers N] [--preview] [--list]

Steps: check -> assets -> characters -> voice -> stills -> render -> qa -> pack -> report.
  --preview      stop after the contact sheet: a minute-scale look before paying for the render
  --max-minutes  start no new episode after this long (the running one finishes)

Results:
  <out>/videos/EPA09_de_soto_v1.mp4           finished video
  <out>/youtube/EPA09_de-soto/                metadata, thumbnail, subtitles: what publish.upload expects
  <out>/work/<slug>/contact.jpg, qa.json      for the reviewer
  reports/<slug>.json (in the repo)           proof of the build: commit it, `--pending` reads it
Nothing here uploads or publishes. Exit code: 0 all built, 1 something failed (the rest still run).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .check import ROOT, _chars, check_episode, handles
from .fetch import default_cache, fetch

SRC = Path(__file__).resolve().parents[1]
PUBLISHED_CODE = {"first-americans": "EP001"}  # on the channel under this code; its script still says EP-T01


class StepError(Exception):
    def __init__(self, step: str, detail: str):
        super().__init__(f"{step}: {detail}")
        self.step, self.detail = step, detail


# ------------------------------------------------------------------ keys and bookkeeping
def digest(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.read_bytes() if isinstance(p, Path) else str(p).encode())
        h.update(b"\0")
    return h.hexdigest()[:16]


def code_files(*names: str) -> list[Path]:
    """Python files (or whole folders) whose change must redo a step."""
    out: list[Path] = []
    for n in names:
        p = SRC / n
        out += sorted(p.rglob("*.py")) if p.is_dir() else [p]
    return out


def content_key(ep: Path) -> str:
    """What the writer controls. A code change alone does not put a finished episode back in the queue."""
    return digest(ep / "script.json", ep / "youtube.json")


def episode_code(script: dict, slug: str) -> str:
    return PUBLISHED_CODE.get(slug) or script["id"].replace("-", "")


def load_json(p: Path, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def next_version(slug: str, key: str, root: Path = ROOT) -> int:
    """Same content keeps its number; changed content gets the next one, so the uploader picks the new file."""
    done = load_json(root / "episodes" / "queue.json", {}).get("delivered_versions", {}).get(slug, 0)
    rep = load_json(root / "reports" / f"{slug}.json", {})
    last = max(done, rep.get("version", 0))
    return last if rep.get("content_key") == key and last else last + 1


def pending(root: Path = ROOT) -> list[str]:
    out = []
    for slug in load_json(root / "episodes" / "queue.json", {}).get("render", []):
        rep = load_json(root / "reports" / f"{slug}.json", {})
        if not (rep.get("status") == "ok" and rep.get("content_key") == content_key(root / "episodes" / slug)):
            out.append(slug)
    return out


class Build:
    def __init__(self, slug: str, out: Path, cache: Path, workers: int):
        self.slug, self.out, self.cache, self.workers = slug, out, cache, workers
        self.ep = ROOT / "episodes" / slug
        if not (self.ep / "script.json").exists():
            raise StepError("check", f"no episode '{slug}'")
        self.script = load_json(self.ep / "script.json", {})
        self.work = out / "work" / slug
        self.work.mkdir(parents=True, exist_ok=True)
        self.chars = self.work / "chars"
        self.stamps = load_json(self.work / "stamps.json", {})
        self.steps: list[dict] = []
        self.key = content_key(self.ep)
        self.version = next_version(slug, self.key)
        self.code = episode_code(self.script, slug)
        self.video = out / "videos" / f"{self.code}_{slug.replace('-', '_')}_v{self.version}.mp4"
        self.pack = out / "youtube" / f"{self.code}_{slug}"

    # one step: skip if the same inputs already produced these outputs
    def step(self, name: str, key: str, outputs: list[Path], run) -> None:
        t0 = time.perf_counter()
        if self.stamps.get(name) == key and all(o.exists() for o in outputs):
            self.steps.append({"step": name, "skipped": True, "seconds": 0})
            print(f"[{self.slug}] {name}: unchanged, skipped", flush=True)
            return
        print(f"[{self.slug}] {name} ...", flush=True)
        run()
        missing = [o.name for o in outputs if not o.exists()]
        if missing:
            raise StepError(name, f"did not write {missing}")
        self.stamps[name] = key
        (self.work / "stamps.json").write_text(json.dumps(self.stamps, indent=1))
        self.steps.append({"step": name, "skipped": False, "seconds": round(time.perf_counter() - t0, 1)})
        print(f"[{self.slug}] {name}: {self.steps[-1]['seconds']}s", flush=True)

    def module(self, step: str, *args) -> None:
        """Run a pipeline module in its own process, so its memory is returned before the next step."""
        log = self.work / f"{step}.log"
        env = dict(os.environ, PAPERSTUDIO_CACHE=str(self.cache), PYTHONUTF8="1")
        with log.open("w", encoding="utf-8") as f:
            r = subprocess.run([sys.executable, "-m", *map(str, args)], stdout=f, stderr=subprocess.STDOUT, env=env, check=False)
        if r.returncode:
            tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:])
            raise StepError(step, f"exit code {r.returncode} (killed, probably out of memory)\n{tail}" if r.returncode < 0
                            else f"exit code {r.returncode}\n{tail}")

    def run(self, preview: bool = False) -> dict:
        ep, work = self.ep, self.work
        issues = check_episode(ep)
        errors = [i for i in issues if i.level == "error"]
        self.warnings = len(issues) - len(errors)
        if errors:
            raise StepError("check", "\n".join(f"{i.code} [{i.where}] {i.message}" for i in errors))
        assets = fetch(self.cache)
        geo, model, voices = (assets[k] for k in ("geo/ne_50m_land.geojson", "models/kokoro-v1.0.onnx", "models/voices-v1.0.bin"))

        script, tl = ep / "script.json", work / "timeline.json"
        used = set(_chars(load_json(ep / "script.json", {}))) | set(_chars(load_json(ep / "youtube.json", {})))
        thumb = load_json(ep / "youtube.json", {})["thumbnail"].get("char") or []
        used |= {c for c in ([thumb] if isinstance(thumb, str) else thumb) if c}
        specs = sorted(p for p in ROOT.glob("characters/*/*.json") if load_json(p, {})["handle"] in used)
        style = sorted((ROOT / "style_packs").rglob("*.json"))
        k_chars = digest(*specs, *style, *code_files("charkit.py", "paper.py", "style.py"))
        self.step("characters", k_chars, [self.chars / c for c in sorted(used & handles())], lambda: self._characters(specs))

        k_voice = digest(script, *code_files("narrate.py"))
        self.step("voice", k_voice, [tl], lambda: self.module("voice", "paperstudio.narrate", script, work, "--model", model, "--voices", voices))

        art = [*style, *code_files("episode", "paper.py", "style.py", "charkit.py", "motion.py", "narrate.py")]
        k_film = digest(script, tl, k_chars, geo, *art)
        base = ["paperstudio.episode.render", ep, work, self.video, "--chars", self.chars, "--geo", geo, "--workers", self.workers]
        self.step("stills", k_film, [work / "contact.jpg"], lambda: self._stills(base))
        if preview:
            return self.report("preview")

        def render() -> None:
            if self.stamps.get("render_started") != k_film:  # chunks from other inputs must not be reused
                shutil.rmtree(work / "chunks", ignore_errors=True)
                (work / "video_silent.mp4").unlink(missing_ok=True)
                self.stamps["render_started"] = k_film
                (work / "stamps.json").write_text(json.dumps(self.stamps, indent=1))
            self.video.parent.mkdir(parents=True, exist_ok=True)
            self.module("render", *base)

        self.step("render", k_film, [self.video], render)
        k_qa = digest(k_film, *code_files("produce/qa.py"))
        self.step("qa", k_qa, [work / "qa.json"], self._qa)
        self.step("pack", digest(k_film, ep / "youtube.json", *code_files("publish")),
                  [self.pack / f for f in ("metadata.json", "thumbnail_4k.jpg", "thumbnail_1280.jpg", "subtitles.en.srt", "subtitles.vi.srt")],
                  lambda: self._pack(work / "subtitles.en.srt"))
        return self.report("ok")

    # ---------------------------------------------------------------- step bodies
    def _characters(self, specs: list[Path]) -> None:
        todo = self.work / "char_specs"
        shutil.rmtree(todo, ignore_errors=True)
        todo.mkdir()
        for p in specs:
            shutil.copy(p, todo / p.name)
        self.module("characters", "paperstudio.charkit", todo, self.chars)

    def _stills(self, base: list) -> None:
        from PIL import Image, ImageDraw

        shutil.rmtree(self.work / "stills", ignore_errors=True)
        self.module("stills", *base, "--stills", 2)
        # script order, not file-name order (scene ids like S02b were added later)
        files = [f for sc in self.script["scenes"] for k in range(2) if (f := self.work / "stills" / f"{sc['id']}_{k}.jpg").exists()]
        cols, w, h = 4, 480, 270
        sheet = Image.new("RGB", (cols * w, -(-len(files) // cols) * h), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(files):
            x, y = i % cols * w, i // cols * h
            sheet.paste(Image.open(f).resize((w, h)), (x, y))
            d.rectangle([x, y, x + 70, y + 16], fill=(20, 20, 20))
            d.text((x + 4, y + 2), f.stem, fill=(255, 255, 255))
        sheet.save(self.work / "contact.jpg", quality=85)

    def _qa(self) -> None:
        from .qa import run_qa

        res = run_qa(self.video, self.work)
        (self.work / "qa.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        if not res["passed"]:
            raise StepError("qa", "\n".join(f"{c['id']}: {c['detail']}" for c in res["checks"] if not c["ok"]))

    def _pack(self, srt: Path) -> None:
        self.module("pack", "paperstudio.publish.youtube", self.ep, srt, self.pack)
        self.module("thumbnail", "paperstudio.publish.thumbnail", self.ep, self.video, self.chars, self.pack / "thumbnail_4k.jpg")
        # publish.thumbnail names its small copy after the big one; publish.upload looks for thumbnail_1280.jpg
        (self.pack / "thumbnail_4k_1280.jpg").replace(self.pack / "thumbnail_1280.jpg")
        for lang in ("en", "vi"):
            shutil.copy(self.work / f"subtitles.{lang}.srt", self.pack)

    def report(self, status: str, error: StepError | None = None) -> dict:
        tl = load_json(self.work / "timeline.json", {})
        rep = {"slug": self.slug, "code": self.code, "status": status, "version": self.version, "content_key": self.key,
               "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "warnings": getattr(self, "warnings", None),
               "duration_s": tl.get("duration_s"), "words": tl.get("words"), "steps": self.steps}
        if status == "ok":
            rep |= {"video": self.video.name, "bytes": self.video.stat().st_size, "sha256": hashlib.file_digest(self.video.open("rb"), "sha256").hexdigest(),
                    "qa": load_json(self.work / "qa.json", {})["checks"]}
        if error:
            rep["error"] = {"step": error.step, "detail": re.sub(re.escape(str(Path.home())), "~", error.detail)}
        if status != "preview":
            (ROOT / "reports").mkdir(exist_ok=True)
            (ROOT / "reports" / f"{self.slug}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--pending", action="store_true")
    ap.add_argument("--list", action="store_true", help="print the pending episodes and stop")
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--max-minutes", type=float, default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    if a.list:
        print("\n".join(pending()))
        return
    slugs = a.slugs or (pending() if a.pending else ap.error("name an episode, or use --pending"))
    out, cache = a.out.resolve(), default_cache().resolve()
    t0, failed, results = time.monotonic(), False, []
    for i, slug in enumerate(slugs):
        if i and a.max_minutes and (time.monotonic() - t0) / 60 >= a.max_minutes:
            print(f"time budget reached, left for next time: {', '.join(slugs[i:])}", flush=True)
            break
        b = None
        try:
            b = Build(slug, out, cache, a.workers)
            results.append(b.run(a.preview))
        except StepError as e:
            failed = True
            print(f"[{slug}] FAILED {e}", flush=True)
            results.append(b.report("failed", e) if b else {"slug": slug, "status": "failed"})
    for r in results:
        took = sum(s["seconds"] for s in r.get("steps", [])) / 60
        print(f"{r['status']:8} {r['slug']:26} {(r.get('duration_s') or 0) / 60:5.1f} min video, {took:5.1f} min work  {r.get('video', '')}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
