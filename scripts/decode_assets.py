#!/usr/bin/env python3
"""Decode aset gzip+base64 dan verifikasi checksum SHA-256."""
import base64, gzip, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    manifest = json.load(open(os.path.join(ROOT, "assets/manifest.json")))
    for asset in manifest["assets"]:
        enc_path = os.path.join(ROOT, asset["encoded_path"])
        out_path = os.path.join(ROOT, asset["decoded_path"])
        raw = gzip.decompress(base64.b64decode(open(enc_path, "rb").read()))
        digest = hashlib.sha256(raw).hexdigest()
        if digest != asset["sha256"] or len(raw) != asset["bytes"]:
            print(f"CHECKSUM GAGAL: {asset['decoded_path']}", file=sys.stderr)
            return 1
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        open(out_path, "wb").write(raw)
        print(f"ok {asset['decoded_path']} {len(raw)} byte")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
