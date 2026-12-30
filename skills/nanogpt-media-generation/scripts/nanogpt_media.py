#!/usr/bin/env python3
"""nanogpt_media.py — NanoGPT image + video generation CLI (stdlib only).

Subcommands:
  image   generate or edit images through POST /api/v1/images
  video   generate, animate, transition, or extend videos
  models  list available image/video models with pricing
  usage   show today's spend / totals for this key

Key: pass --key, or set NANOGPT_API_KEY, or put the key in one of
  ./.nanogpt_key   ~/.nanogpt_key   ~/.config/nanogpt/key
  ./.env  (a line: NANOGPT_API_KEY=sk-...)

Examples:
  python nanogpt_media.py image --model bytedance/seedream-v5.5 --out lady.png \
      --prompt "portrait photo of a woman in a green hoodie" --aspect 4:3
  python nanogpt_media.py image --model bytedance/seedream-v5.5/edit --out lady2.png \
      --ref lady.png --prompt "same woman, now smiling"
  python nanogpt_media.py video --model pruna-ai/p-video/image-to-video \
      --image lady.png --duration 5 --resolution 720p --out clip.mp4 --prompt "she listens..."
  python nanogpt_media.py models --type video --filter pruna
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("NANOGPT_API_URL", "https://api.nano-gpt.com")


# ---------------------------------------------------------------- key lookup
def _read_env_file(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line.lower().startswith("nanogpt_api_key"):
                    _, _, v = line.partition("=")
                    v = v.strip().strip('"').strip("'")
                    if v:
                        return v
    except OSError:
        pass
    return None


def get_key(cli_key: str | None) -> str:
    if cli_key:
        return cli_key.strip()
    env = os.environ.get("NANOGPT_API_KEY")
    if env:
        return env.strip()
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(os.getcwd(), ".nanogpt_key"),
        os.path.join(home, ".nanogpt_key"),
        os.path.join(home, ".config", "nanogpt", "key"),
        os.path.join(home, ".config", "nanogpt", "api_key"),
    ]
    for p in candidates:
        try:
            with open(p, "r", encoding="utf-8") as f:
                k = f.read().strip()
            if k:
                return k
        except OSError:
            pass
    for envfile in (os.path.join(os.getcwd(), ".env"), os.path.join(home, ".env")):
        k = _read_env_file(envfile)
        if k:
            return k
    raise SystemExit(
        "No NanoGPT API key found. Set NANOGPT_API_KEY, pass --key, or save your key\n"
        "to ./.nanogpt_key (plain text) or add NANOGPT_API_KEY=sk-... to ./.env .\n"
        "Get a key at https://nano-gpt.com (Settings / API)."
    )


# ---------------------------------------------------------------- http helpers
def _request(method: str, url: str, key: str | None, payload: dict | None = None, timeout: int = 120):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if key:
        headers["x-api-key"] = key
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            try:
                return json.loads(body.decode("utf-8"))
            except ValueError:
                return {"raw": body.decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {e.code}: {detail[:900]}")


def _data_url(path: str) -> str:
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode("ascii")


def _download(url: str, out_path: str, key: str | None = None, timeout: int = 300) -> int:
    # Signed NanoGPT content URLs redirect (307) to storage; do NOT send auth headers there.
    if url.startswith("/"):
        url = API + url
    req = urllib.request.Request(url)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with urllib.request.urlopen(req, timeout=timeout) as r, open(out_path, "wb") as f:
        n = 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
            n += len(chunk)
    return n


def _out_with_index(out: str, i: int, total: int) -> str:
    if total <= 1 or i == 0 and total == 1:
        return out
    root, ext = os.path.splitext(out)
    return f"{root}_{i + 1}{ext}"


# ---------------------------------------------------------------- commands
def cmd_image(args) -> int:
    payload: dict = {"model": args.model, "prompt": args.prompt, "n": args.n}
    if args.aspect:
        payload["aspect_ratio"] = args.aspect
    if args.resolution:
        payload["resolution"] = args.resolution
    if args.format:
        payload["output_format"] = args.format
    if args.quality:
        payload["quality"] = args.quality
    if args.seed is not None:
        payload["seed"] = args.seed
    if args.ref:
        missing = [r for r in args.ref if not os.path.exists(r) and not r.startswith(("http://", "https://", "data:"))]
        if missing:
            raise SystemExit("--ref path not found: " + ", ".join(missing))
        payload["input_references"] = [
            {"type": "image_url", "image_url": {"url": _data_url(r) if os.path.exists(r) else r}}
            for r in args.ref
        ]

    key = get_key(args.key)
    if args.mock:
        shown = dict(payload)
        if "input_references" in shown:
            shown["input_references"] = f"<{len(shown['input_references'])} reference image(s)>"
        print(json.dumps(shown, indent=2, ensure_ascii=False))
        return 0

    print(f"generating image with {args.model} ...")
    res = _request("POST", f"{API}/api/v1/images", key, payload, timeout=300)
    items = res.get("data") or []
    if not items:
        raise SystemExit("No image data in response: " + json.dumps(res)[:700])
    for i, item in enumerate(items):
        dest = _out_with_index(args.out, i, len(items))
        if item.get("b64_json"):
            blob = base64.b64decode(item["b64_json"])
            os.makedirs(os.path.dirname(os.path.abspath(dest)) or ".", exist_ok=True)
            with open(dest, "wb") as f:
                f.write(blob)
            print(f"saved {dest} ({len(blob)} bytes)")
        elif item.get("url"):
            n = _download(item["url"], dest)
            print(f"saved {dest} ({n} bytes, from url)")
        else:
            print("unknown item shape:", list(item.keys()))
    for k in ("cost", "remainingBalance", "paymentSource"):
        if k in res:
            print(f"  {k}: {res[k]}")
    return 0


def cmd_video(args) -> int:
    payload: dict = {"model": args.model, "prompt": args.prompt}
    if args.image:
        payload["imageDataUrl"] = _data_url(args.image)
    if args.last_image:
        payload["last_image"] = _data_url(args.last_image)
    if args.video:
        payload["videoDataUrl"] = _data_url(args.video) if os.path.exists(args.video) else args.video
    if args.duration:
        payload["duration"] = args.duration
    if args.resolution:
        payload["resolution"] = args.resolution
    if args.aspect:
        payload["aspect_ratio"] = args.aspect
    if args.seed is not None:
        payload["seed"] = args.seed
    for item in (args.set or []):
        k, _, v = item.partition("=")
        low = v.strip().lower()
        if low in ("true", "false"):
            val: object = low == "true"
        else:
            try:
                val = int(v)
            except ValueError:
                try:
                    val = float(v)
                except ValueError:
                    val = v
        payload[k.strip()] = val

    key = get_key(args.key)
    if args.mock:
        shown = dict(payload)
        for k in ("imageDataUrl", "last_image", "videoDataUrl"):
            if k in shown and isinstance(shown[k], str) and len(shown[k]) > 200:
                shown[k] = shown[k][:60] + f"...<{len(shown[k])} chars>"
        print(json.dumps(shown, indent=2, ensure_ascii=False))
        return 0

    print(f"submitting video job: {args.model} ...")
    try:
        sub = _request("POST", f"{API}/api/generate-video", key, payload, timeout=120)
    except SystemExit as e:
        print(f"{e}", file=sys.stderr)
        return 2
    err = sub.get("error")
    if err and not sub.get("runId"):
        print("submission error:", json.dumps(err)[:600], file=sys.stderr)
        return 2
    print("submission:", json.dumps(
        {k: sub[k] for k in sub if k in ("runId", "id", "status", "cost", "remainingBalance", "withoutAudio", "video_url")},
        ensure_ascii=False,
    )[:500])

    if args.image and not os.path.exists(args.image):
        raise SystemExit(f"--image not found: {args.image}")
    if args.last_image and not os.path.exists(args.last_image):
        raise SystemExit(f"--last-image not found: {args.last_image}")
    if args.video and not os.path.exists(args.video) and not args.video.startswith(("http://", "https://")):
        raise SystemExit(f"--video not found: {args.video}")
    url = sub.get("video_url") or (sub.get("output") or {}).get("video", {}).get("url")
    run_id = sub.get("runId") or sub.get("id")
    if not url:
        if not run_id:
            print("no runId in response, cannot poll. Response: " + json.dumps(sub)[:700], file=sys.stderr)
            return 2
        deadline = time.time() + args.timeout
        time.sleep(4)
        while time.time() < deadline:
            try:
                st = _request("GET", f"{API}/api/video/status?" + urllib.parse.urlencode({"requestId": run_id}), key, timeout=60)
            except SystemExit as e:
                print("poll error, retrying:", str(e)[:150], file=sys.stderr)
                time.sleep(5)
                continue
            d = st.get("data") or {}
            status = str(d.get("status") or st.get("status") or "").upper()
            print(" status:", status)
            if status == "COMPLETED":
                url = (d.get("output") or {}).get("video", {}).get("url") or st.get("video_url") or (d.get("output") or {}).get("video", {}).get("videoUrl")
                if not url:
                    print("COMPLETED without URL: " + json.dumps(st)[:700], file=sys.stderr)
                    return 2
                print(" runId:", run_id)
                break
            if status in ("FAILED", "CANCELED", "CANCELLED", "ERROR"):
                print("job ended: " + json.dumps(st)[:700], file=sys.stderr)
                return 2
            time.sleep(5)
        else:
            print(f"Timed out. The job may still finish; re-check runId={run_id} later.", file=sys.stderr)
            return 2

    n = _download(url, args.out)
    print(f"saved {args.out} ({n} bytes)")
    return 0


def _price_summary(price: dict) -> str:
    if not isinstance(price, dict) or not price:
        return str(price)
    for key in ("minimum", "per_second", "price_per_second", "per_video", "per_requested_second", "base_price"):
        v = price.get(key)
        if v is not None:
            return str(v)
    # per-resolution dicts / notes
    for key in ("per_second_by_resolution", "per_video_by_mode", "text_to_video_per_second", "image_to_video_per_second"):
        v = price.get(key)
        if isinstance(v, dict) and v:
            return f"{key}: " + compact(v)
    if price.get("note"):
        return str(price["note"])[:80]
    return compact(price)[:80]


def compact(d: dict) -> str:
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False)


def cmd_models(args) -> int:
    kind = args.type or "image"
    url = f"{API}/api/v1/images/models" if kind == "image" else f"{API}/api/v1/video-models"
    key = get_key(args.key)
    res = _request("GET", url, key, timeout=90)
    rows = res.get("data") or []
    filt = (args.filter or "").lower()
    for m in rows:
        mid = str(m.get("id", ""))
        if filt and filt not in mid.lower() and filt not in str(m.get("name", "")).lower():
            continue
        caps = m.get("capabilities") or {}
        notes = []
        if kind == "video":
            for f in ("image_to_video", "text_to_video", "video_to_video"):
                if caps.get(f):
                    notes.append(f.replace("_to_", ">"))
        print(f"{mid:52s} | {str(m.get('name', ''))[:30]:30s} | " + (",".join(notes) + " | " if notes else "") + _price_summary(m.get("pricing")))
    return 0


def cmd_usage(args) -> int:
    key = get_key(args.key)
    u = _request("GET", f"{API}/api/v1/usage", key, timeout=60)
    tot = u.get("totals") or {}
    print("totals:", json.dumps(tot)[:400])
    if args.by_model:
        for row in u.get("byModel", []) or []:
            print(f"{row.get('model', '?'):42s} reqs {row.get('requests')} cost ${row.get('costUsd')}")
    return 0


# ---------------------------------------------------------------- cli
def main() -> int:
    ap = argparse.ArgumentParser(description="NanoGPT image/video CLI")
    ap.add_argument("--key", help="NanoGPT API key (defaults to NANOGPT_API_KEY / .nanogpt_key / .env)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("image", help="generate or edit images")
    pi.add_argument("--model", default="bytedance/seedream-v5.5")
    pi.add_argument("--prompt", required=True)
    pi.add_argument("--out", required=True)
    pi.add_argument("--aspect", default=None, help="e.g. 1:1, 4:3, 16:9, 9:16, 3:2, 2:3, auto")
    pi.add_argument("--resolution", default="1k", help="1k, 2k or model-specific (e.g. 2304*1728)")
    pi.add_argument("--ref", action="append", default=[], help="reference image path/URL (repeatable)")
    pi.add_argument("--n", type=int, default=1)
    pi.add_argument("--format", dest="format", default=None, help="png/jpeg/webp")
    pi.add_argument("--quality", default=None)
    pi.add_argument("--seed", type=int, default=None)
    pi.add_argument("--mock", action="store_true")

    pv = sub.add_parser("video", help="generate / animate / transition / extend video")
    pv.add_argument("--model", required=True)
    pv.add_argument("--prompt", required=True)
    pv.add_argument("--out", required=True)
    pv.add_argument("--image", help="start frame (image-to-video)")
    pv.add_argument("--last-image", help="end frame for first/last-frame models (many use last_image)")
    pv.add_argument("--video", help="source video path/URL for extend/edit models")
    pv.add_argument("--duration", default=None)
    pv.add_argument("--resolution", default=None)
    pv.add_argument("--aspect", default=None)
    pv.add_argument("--seed", type=int, default=None)
    pv.add_argument("--set", action="append", default=[], help="extra body field key=value (repeatable)")
    pv.add_argument("--timeout", type=int, default=900)
    pv.add_argument("--mock", action="store_true")

    pm = sub.add_parser("models", help="list image or video models")
    pm.add_argument("--type", choices=["image", "video"], default="image")
    pm.add_argument("--filter", default=None)

    pu = sub.add_parser("usage", help="usage totals")
    pu.add_argument("--by-model", action="store_true")

    args = ap.parse_args()
    if args.cmd == "image":
        return cmd_image(args)
    if args.cmd == "video":
        return cmd_video(args)
    if args.cmd == "models":
        return cmd_models(args)
    return cmd_usage(args)


if __name__ == "__main__":
    raise SystemExit(main())
