#!/usr/bin/env python3
"""Check NanoGPT API access for image + video generation.

Writes nothing to disk. Exits 0 if the key works and both endpoints answer.

    python check_setup.py            # key from NANOGPT_API_KEY / .nanogpt_key / .env, or --key
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

API = "https://api.nano-gpt.com"


def check(key: str) -> int:
    ok = True
    for name, url in (
        ("image models", f"{API}/api/v1/images/models"),
        ("video models", f"{API}/api/v1/video-models"),
        ("usage", f"{API}/api/v1/usage"),
    ):
        req = urllib.request.Request(url, headers={"x-api-key": key, "Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read()
                n = len(json.loads(body).get("data", [])) if b'"data"' in body else "?"
                print(f"  OK  {name:13s} HTTP {r.status}  ({n} entries)")
        except urllib.error.HTTPError as e:
            ok = False
            print(f"  ERR {name:13s} HTTP {e.code}: {e.read()[:200]!r}")
        except Exception as e:
            ok = False
            print(f"  ERR {name:13s} {e}")
    print("\nResult:", "OK - NanoGPT image + video API is reachable with this key." if ok else "FAILED - something is wrong, see above.")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key")
    a = ap.parse_args()
    if a.key:
        key = a.key.strip()
    else:
        import os
        key = os.environ.get("NANOGPT_API_KEY", "").strip()
        if not key:
            for p in (os.path.join(os.getcwd(), ".nanogpt_key"), os.path.expanduser("~/.nanogpt_key")):
                if os.path.exists(p):
                    key = open(p, encoding="utf-8").read().strip()
                    break
    if not key:
        print("No key given. Use --key or set NANOGPT_API_KEY.")
        return 2
    print(f"key: {key[:3]}…{key[-2:]} (len {len(key)})")
    return check(key)


if __name__ == "__main__":
    raise SystemExit(main())
