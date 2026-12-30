# Model picks and prompt notes (NanoGPT, late 2026)

Check live prices/availability with `nanogpt_media.py models`. IDs below were valid in Dec 2026.

## Images — good defaults

| Model id | What | Price | Notes |
|---|---|---|---|
| `bytedance/seedream-v5.5` | text-to-image | ~$0.02 (1k) | fast, realistic, great default. 4:3 ✓, 2k ~$0.035. |
| `bytedance/seedream-v5.5/edit` | image-to-image with `--ref` | ~$0.028 | keeps identity and scene. |
| `bytedance/seedream-v5.0-pro/edit` | premium edit | ~$0.09 | highest quality. |
| `qwen-image-3-uncensored` | uncensored t2i | ~$0.04 | no identity input. |
| `qwen-edit-uncensored` | uncensored edit (`--ref`) | ~$0.04 | use `--aspect auto`. |
| `bytedance/seedream-v4.5`, `hidream-o1-image`, `gpt-image-2.6-flare` | other t2i | ~$0.04–0.09 | |
| `cyberrealistic-pony-v9`, `realpony-xl`, `crystal-clear-xl` | cheap SDXL/Pony style | ~$0.005 | prompt tags; only 1 ref; inconsistent identity. |

Prompt tips (images):
- Describe subject, style, light, composition, camera, mood. "no text, no watermark, no logos" helps for clean stills.
- To reuse a character across pictures: generate the first image, then use an edit/i2i model with `--ref first.png` and say "keep the same person, exact same face and hair … now wearing …".
- For exact output size: sometimes a model's native size (e.g. hidream `2304*1728`) is set through its own `--resolution` value — `models` shows supported values only via catalog API; simplest is to keep `1k` / `2k`.

## Video — good defaults (5 s tests, cheap → premium)

| Model id | What it does | Price (5 s) | Notes |
|---|---|---|---|
| `grok-imagine-video-1.5-lite` | i2v / t2v | ~$0.16 | 480p/720p/1080p, 4–15 s. |
| `pruna-ai/p-video/image-to-video` | i2v | ~$0.10 | good quality per dollar; `--set save_audio=false`; "locked-off static camera" prompt prevents camera moves. |
| `pruna-ai/p-video-2/image-to-video` | i2v (uncensored) | ~$0.125 | accepts adult/nude inputs; gentle prompt wording; **$0.025–0.05/s**. |
| `minimax/h3-lite` | i2v + first/last frame + refs | ~$0.17–0.21 | `--last-image` for transitions; 480p/768p, 4–15 s. |
| `kling/v4.5-preview` | i2v/t2v | ~$0.33 | cinematic, often moves camera unless told static. |
| `bytedance/seedance-2.5-flash` | t2v/i2v/reference | ~$0.45+ | 720p, up to 30 s. |
| `bytedance/seedance-2.5-spicy` | uncensored | ~$0.90 | high quality. |
| `wan-26-flash` | i2v/t2v | ~$0.125 no-audio | 30 fps, sharp; often animates speaking unless told mouth stays closed. |
| `tbc/mischief-1` | i2v cheap | ~$0.05 | 16 fps, often looks down. |

**Extend / loop / transition**
- `pixelcut/looping-video` (photo → seamless loop; first and last frame match the input image) ~$0.40/5 s; `--set motion=subtle --set include_audio=false`, 480p/768p/1080p, 5–15 s.
- `grok-imagine-video-extend` (`--video clip.mp4` + prompt + duration) — appends chunks; ~$0.40/5 s at 720p.
- `wan-25-extend`, `alibaba/wan-3.0/video-extend`, `bytedance-seedance-2-0-video-extend` — other extend options (~$0.1–0.25/s).
- `minimax/h3-lite --last-image end.png` — natural start→end frame transition.

Prompt tricks (learned):
- "Subtle, natural human micro-movements only" / "subtle natural motion" → good restraint.
- "Locked-off static camera, no zoom, no push-in, no camera movement" → stops camera moves (Kling, P-Video).
- "Mouth stays closed and completely still — no talking, no lip movement" → stops unintended "talking" (Wan, Mischief).
- "No text, no captions, no logos."
- Aspect follows the input image for i2v.
- Avoid "no talking" as the only negative — explicitly say "mouth closed".
- In any paid-budget setup, start with 1–2 `--mock` runs, then one real cheap job, then batch.

## Not every model is worth it: keep tests short and cheap

- Cheapest useful for stills: ~$0.02.
- Cheapest useful video: ~$0.05–0.16 per 5 s.
- Remember to check output format/aspect/size via ffprobe/ffmpeg (`ffprobe -v error -show_entries stream=width,height,r_frame_rate:format=duration -of csv=p=0 file.mp4`).
