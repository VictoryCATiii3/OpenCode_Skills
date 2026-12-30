---
name: nanogpt-media-generation
description: Generate images and videos through NanoGPT's API using the bundled stdlib-only CLI. Use when a user wants to create or edit images (text-to-image, image-to-image/reference edits), generate or extend video (image-to-video, first/last frame transitions, extend an existing clip), or discover/pick image+video models and pricing. Triggers include "generate an image", "make a picture", "animate this photo", "image to video", "extend this clip", "NanoGPT image", "NanoGPT video", or when the agent's built-in image/video tools are unavailable or restricted. No dependencies beyond Python 3.
---

# NanoGPT Media Generation

Two small scripts in `scripts/` call NanoGPT's API (image + video) from the shell with only the Python standard library.
They work around a common snag: an agent's built-in image/video tools may not be wired to a real provider.
All you need is a NanoGPT API key (https://nano-gpt.com).

## First: find the key

`nanogpt_media.py` looks for the key in this order — it never prints it:

1. `--key <key>` on the command line
2. `NANOGPT_API_KEY` environment variable
3. `./.nanogpt_key`, `~/.nanogpt_key`, `~/.config/nanogpt/key` (plain-text files)
4. `./.env` with a line `NANOGPT_API_KEY=sk-...`

Do not hardcode the key into shared files; the user pastes it once wherever their setup expects it.
Keys look like `sk-...` (44 chars). `scripts/check_setup.py` verifies the key and prints whether the endpoints answer.

## The CLI

```
python scripts/nanogpt_media.py image  ...   # text-to-image and image-to-image
python scripts/nanogpt_media.py video  ...   # image-to-video, transitions, extend
python scripts/nanogpt_media.py models ...   # browse models + pricing
python scripts/nanogpt_media.py usage  ...   # spend so far on this key
```

### Images

```
python scripts/nanogpt_media.py image \
  --model bytedance/seedream-v5.5 --out ./out/image.png \
  --prompt "..." --aspect 4:3 --resolution 1k
```

- `--model` (default `bytedance/seedream-v5.5`, ~$0.02)
- `--aspect`: 1:1 4:3 16:9 9:16 3:2 2:3 auto (check per-model support)
- `--resolution`: `1k`, `2k`, or model-specific (some models use WxH, e.g. `2304*1728`)
- `--n`: number of images (files get `_1`, `_2`, … suffixes)
- `--ref PATH|URL` (repeatable): reference image -> **image-to-image** / edit. Use `bytedance/seedream-v5.5/edit` (~$0.028) or another edit-capable model.
- `--seed`, `--quality`, `--format png|jpeg|webp`
- `--mock` prints the request instead of sending it (good before spending for the first time).

### Video

```
python scripts/nanogpt_media.py video \
  --model pruna-ai/p-video/image-to-video \
  --image ./out/image.png --duration 5 --resolution 720p \
  --out ./out/clip.mp4 --prompt "..."
```

`video` submits the job, polls `/api/video/status` every 5 s, prints status lines, and downloads the finished file.

- `--image`: start frame (standard image-to-video)
- `--last-image`: end frame for models that support first+last frame
- `--video PATH|URL`: source clip for extend / edit models
- `--duration`, `--resolution` (480p / 720p / 1080p — check the model)
- `--set key=value` (repeatable): extra model fields, e.g. `--set generateAudio=false` or `--set save_audio=false`
- `--timeout`: seconds to wait for the job (default 900)
- `--mock`: show what would be submitted
- Video generation is **paid and slow** (seconds to minutes per clip). A job that reports `FAILED` is normally refunded automatically. Don't submit the same paid request twice if a submit call times out.

### Models and pricing

```
python scripts/nanogpt_media.py models --type image --filter seedream
python scripts/nanogpt_media.py models --type video --filter kling
```

Model ids can be yours to pick. Read `references/models.md` for a vetted shortlist of good image and video models and what to watch for (prompt tricks, blocked inputs, cheap vs. premium).

## Workflow guidance

1. **Check setup first** (`check_setup.py`) if the key is new or the endpoints might be down.
2. **Realistic budgets**: image = a few cents; video = 5–100+ cents per clip. Mention the cost before generating many clips; user may be watching their balance.
3. **Aspect follows the input image** for image-to-video — set `--aspect` on the still.
4. **One generation = one image/video per call.** For several, loop the CLI over a list.
5. **Preview cheaply**: AI can't watch/watch video directly — render a contact sheet to sanity check with ffmpeg:
   `ffmpeg -i clip.mp4 -vf "fps=1,scale=480:-1,tile=5x1" -frames:v 1 sheet.png` (or at 2 fps for more detail), then look at that.
6. **Let the user review** generated media; be explicit what was a guess and what you actually checked.

Read `references/models.md` for model picks and prompts. Read `references/api.md` only if you need to write custom HTTP calls beyond the CLI.

## Privacy / content

- This skill is generic: no content constraints are baked in. NanoGPT hosts general-purpose and uncensored models alike — choose models and prompts appropriate to the user's request and context. Always keep adult content to clearly adult fictional subjects; do not depict real people without consent-appropriate handling.
- Image and video jobs run on NanoGPT's servers: do not send secrets, identification documents or private data in prompts unless the user says it's fine.
