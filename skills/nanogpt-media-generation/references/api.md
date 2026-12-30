# NanoGPT media API — notes (for custom calls)

Base URL: `https://api.nano-gpt.com`. Auth: `x-api-key: <key>` or `Authorization: Bearer <key>`.
Only needed if the CLI doesn't cover what you want (e.g. editing, batches, custom bodies).

## Images

- `GET /api/v1/images/models` — full catalog (name, capabilities, supported_parameters, pricing). `?detailed=true` also works.
- `GET /api/v1/images/models/{id}/endpoints` — pricing + exact parameter support for one model.
- `POST /api/v1/images` — normalized generation. Body fields you'll likely use:
  - `model` (required), `prompt`, `n` (1..4), `aspect_ratio`, `resolution`, `quality`, `seed`, `output_format`
  - `input_references`: array of `{"type":"image_url","image_url":{"url": "data:image/png;base64,..."}}` — selects edit mode for i2i-capable models. Also accepts bare URLs or data-URL strings.
  - Do NOT mix `input_references` with legacy alias `imageDataUrl`/`imageDataUrls` (returns `conflicting_image_inputs`).
- Response: `{"data":[{"b64_json": "..."}]}`, plus `cost`, `paymentSource`, `remainingBalance`.
- Legacy OpenAI-compatible: `POST /api/v1/images/generations` (b64/url), `GET /api/v1/image-models`. Normalized is preferred.
- Video frames via a gateway: several models reject certain combos with HTTP 400 **before** charging, e.g. `content_policy_violation` if the prompt asks to remove clothing. A few models accept the job and **fail later** (auto-refund).

## Video

- `GET /api/v1/video-models` — 249 models with `capabilities` (`image_to_video`, `text_to_video`, `video_to_video`, `audio_input`, `audio_generation`, `nsfw`), `supported_parameters.parameters` and `pricing`.
- `POST /api/generate-video` — body: `model`, `prompt`, optional `imageDataUrl`, `last_image`, `videoDataUrl`/`videoUrl`, `duration`, `resolution`, `aspect_ratio`, plus model-specific keys (e.g. `generateAudio`, `save_audio`, `mode`, `motion`, `enable_prompt_expansion`, `seed`).
  - `imageDataUrl` / `videoDataUrl` are base64 data URLs (≤4 MB encoded; larger assets via URL).
  - `imageUrl` / `videoUrl` are public URLs.
  - Returns immediately: `{runId, id, status: "pending", cost, remainingBalance}` or sometimes an immediately completed URL.
- `GET /api/video/status?requestId=<runId>` — `status` one of PENDING / IN_PROGRESS / COMPLETED / FAILED / CANCELED; on completion `data.output.video.url` (a path like `/api/generate-video/content?...&sig=...`).
- Download: fetch `https://api.nano-gpt.com` + that path **without auth headers** — it 307-redirects to R2 storage; auth headers on the redirect get 400.

## Tested behaviours (2026-12)

- Image job normally returns in seconds; video 5 s clip took ~30-120 s.
- Some models accept the job then fail a post check and are **refunded automatically**; some refuse **at submit** with 400 (not charged).
- Video clips need ffmpeg to view a contact sheet (script notes).
- `GET /api/v1/usage` returns today's totals and per-model `costUsd` for the current key.
- `POST /api/v1/images` with `aspect_ratio` outside the model's list → `400 INVALID_IMAGE_PARAMETER`. `qwen-edit-uncensored` needs `aspect_ratio: "auto"`.
- For `seed`-style determinism, note that most models treat seeds as hints; results may still vary.
