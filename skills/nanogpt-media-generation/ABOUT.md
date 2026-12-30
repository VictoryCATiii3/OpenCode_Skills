# skills/nanogpt-media-generation

A **generic, standalone skill** for agents that have a NanoGPT API key and want to make images or videos.

## Contents

```
nanogpt-media-generation/
├── SKILL.md                     # how/when to use; CLI usage; workflow guidance
├── scripts/
│   ├── nanogpt_media.py         # stdlib-only CLI: image | video | models | usage
│   └── check_setup.py           # verifies key + endpoints
└── references/
    ├── api.md                   # raw API notes (image + video), custom calls
    └── models.md                # vetted model picks + prompt tips + prices
```

## Install (for another agent)

- Copy the folder into the agent's skills directory, or install `dist/nanogpt-media-generation.skill` (zip).
- On this machine it is also installed at `C:\Users\Victor\.agents\skills\nanogpt-media-generation\`.

## Key

The scripts look for the key automatically (`NANOGPT_API_KEY`, `./.nanogpt_key`, `~/.nanogpt_key`, `~/.config/nanogpt/key`, or a `.env` with `NANOGPT_API_KEY=...`). No key is shipped inside the skill.

## Quick test

```bash
python scripts/check_setup.py
python scripts/nanogpt_media.py image --model bytedance/seedream-v5.5 --out test.png --prompt "a calm landscape, oil painting" --aspect 16:9
python scripts/nanogpt_media.py video --model pruna-ai/p-video/image-to-video --image test.png --duration 5 --resolution 720p --out test.mp4 --prompt "slow camera drift over the landscape"
```

Tested here (2026-12-28): image via `bytedance/seedream-v5.5` ✅ ($0.02) and video via `tbc/mischief-1` ✅ ($0.015). `models` and `usage` verified.

## Packaging

`dist/nanogpt-media-generation.skill` (13 KB) was built with the bundled `skill-creator` packaging script and passed validation.
