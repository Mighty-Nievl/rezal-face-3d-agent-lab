#!/usr/bin/env python3
"""Gerbang output agent: file wajib ada, GLB valid, morph dan node kontrol utuh."""
import hashlib, json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.environ.get("TARGET_VERSION", "v7")
REQUIRED_NODES = ["Kepala", "Rahang", "PupilKiri", "PupilKanan", "KelopakKiri",
                  "KelopakKanan", "AlisKiri", "AlisKanan", "Kacamata", "MulutDalam"]
REQUIRED_MORPHS = ["Senyum", "MulutBuka", "Kedip"]

def fail(msg):
    print(f"GAGAL: {msg}", file=sys.stderr)
    return 1

def main():
    out = os.path.join(ROOT, "output")
    glb = os.path.join(out, f"wajah-rezal-{TARGET}.glb")
    needed = [glb,
              os.path.join(out, f"contact-sheet-{TARGET}.png"),
              os.path.join(out, f"laporan-{TARGET}.md"),
              os.path.join(out, f"statistik-{TARGET}.json")]
    rounds = int(os.environ.get("ROUNDS", "3"))
    needed += [os.path.join(out, f"round-{i}-contact.png") for i in range(1, rounds + 1)]
    for path in needed:
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            return fail(f"output wajib hilang atau kosong: {os.path.relpath(path, ROOT)}")
    data = open(glb, "rb").read()
    if data[:4] != b"glTF":
        return fail("file hasil bukan GLB")
    if len(data) > 9 * 1024 * 1024:
        return fail(f"GLB terlalu besar untuk web: {len(data)} byte")
    length = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + length])
    nodes = {n.get("name", "") for n in gltf.get("nodes", [])}
    missing = [n for n in REQUIRED_NODES if n not in nodes]
    if missing:
        return fail(f"node kontrol hilang: {missing}")
    morphs = set()
    for mesh in gltf.get("meshes", []):
        morphs.update(mesh.get("extras", {}).get("targetNames", []))
    missing = [m for m in REQUIRED_MORPHS if m not in morphs]
    if missing:
        return fail(f"morph hilang: {missing}")
    print(f"LOLOS: {os.path.relpath(glb, ROOT)} {len(data)} byte "
          f"sha256 {hashlib.sha256(data).hexdigest()}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
