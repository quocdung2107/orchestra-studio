---
name: paper-episode
description: Write, check, build or fix an episode of the paper-cutout history channel (packages/paper_studio). Use for a new episode, a script change, a render, or the nightly build.
---

# Paper episode

You do the parts that need judgment: topic, research, narration, scene choice, looking at the pictures.
Scripts do the rest. If you catch yourself doing a mechanical step by hand twice, add it to `paperstudio.produce`.

All commands run in `packages/paper_studio` with `uv run --extra voice python -m ...`.

## New or changed episode

1. Write `episodes/<slug>/script.json`, `youtube.json`, `FACT_CHECK.md`. Copy the shape of a recent episode;
   the editorial rules and Dung's approval gates are in `docs/paper/SCRIPT_WORKFLOW.md`.
2. `paperstudio.produce.check <slug>`. Fix every error. Weigh every warning: shorten the sentence, or find the source.
3. `paperstudio.produce.make <slug> --preview`, then open `out/work/<slug>/contact.jpg` and look at each scene.
   Fix the script, not the output.
4. Add the slug to `"render"` in `episodes/queue.json`, commit, push. Stop here while Dung is working:
   the full render belongs to the night.

## Night build

`paperstudio.produce.make --pending --max-minutes <budget>`, then commit `reports/`.

- It resumes: after an interruption run the same command again.
- On failure read `error` in `reports/<slug>.json`, then `out/work/<slug>/<step>.log`.
- Never use `--allow-crop` or edit a report to get past a failed check.

## Done means

`reports/<slug>.json` has `"status": "ok"`, and you looked at the contact sheet. QA proves that the file is sound;
it cannot see an ugly or wrong picture. Uploading and publishing are Dung's: see `docs/paper/YOUTUBE_UPLOAD.md`.
