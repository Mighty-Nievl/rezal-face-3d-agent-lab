#!/usr/bin/env python3
"""Inspeksi GLB tanpa dependensi eksternal: node, mesh, morph, ukuran."""
import json, os, struct, sys

def load_gltf(path):
    data = open(path, "rb").read()
    if data[:4] != b"glTF":
        raise SystemExit(f"Bukan GLB: {path}")
    length = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20:20 + length]), len(data)

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pakai: inspect_glb.py <file.glb>")
    gltf, size = load_gltf(sys.argv[1])
    nodes = [n.get("name", "") for n in gltf.get("nodes", [])]
    morphs = []
    for mesh in gltf.get("meshes", []):
        names = mesh.get("extras", {}).get("targetNames", [])
        morphs.extend(names)
    print(json.dumps({
        "file": sys.argv[1], "bytes": size,
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
        "nodes": nodes, "morphs": sorted(set(morphs)),
    }, indent=2))

if __name__ == "__main__":
    main()
