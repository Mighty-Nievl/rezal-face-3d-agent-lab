#!/usr/bin/env python3
"""Builder wajah Rezal v7. Basis wajib GLB v5.1, bukan v6.

Script ini membaca GLB v5.1, mempertahankan mesh dan siluet lembutnya,
lalu memperbaiki warna kulit/rambut, rongga mata, alis, kacamata, hidung,
bibir, kumis, dan morph. V6 hanya dipelajari untuk ide part mata/kacamata.
"""
import json
import math
import os
import struct
import sys
from collections import OrderedDict

import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "decoded", "models", "wajah-rezal-v5-1.glb")
OUT = os.path.join(ROOT, "output", "wajah-rezal-v7.glb")

# ---------------------------------------------------------------- io helpers
COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2),
        5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load_glb(path):
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + jlen])
    b = data[20 + jlen + 8:]

    def acc(i):
        a = gltf["accessors"][i]
        bv = gltf["bufferViews"][a["bufferView"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        fmt, _ = COMP[a["componentType"]]
        n = NCOMP[a["type"]]
        arr = np.frombuffer(b, dtype=np.dtype(fmt), count=a["count"] * n, offset=off)
        return arr.reshape(a["count"], n) if n > 1 else arr

    meshes = OrderedDict()
    for n in gltf["nodes"]:
        if n.get("mesh") is None:
            continue
        m = gltf["meshes"][n["mesh"]]
        pr = m["primitives"][0]
        pos = acc(pr["attributes"]["POSITION"]).astype(np.float64)
        idx = acc(pr["indices"]).reshape(-1, 3).astype(np.int64)
        col = None
        if "COLOR_0" in pr["attributes"]:
            col = acc(pr["attributes"]["COLOR_0"])[:, :3].astype(np.float64) / 255.0
            col = np.where(col <= 0.0031308, col * 12.92,
                           1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
        meshes[n["name"]] = dict(pos=pos, faces=idx, col=col)
    return gltf, meshes


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-12), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def gauss(x, s):
    return np.exp(-(x / s) ** 2)


def vnorm(a):
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


def compute_normals(v, f):
    v = np.asarray(v, dtype=np.float64)
    f = np.asarray(f, dtype=np.int64)
    n = np.zeros_like(v)
    if len(f) == 0:
        return n
    tri = v[f]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return vnorm(n)


# ------------------------------------------------------------ mesh primitives
def ellipsoid(center, radii, sections=36, stacks=24):
    g = trimesh.creation.uv_sphere(radius=1.0, count=[sections, stacks])
    g.vertices = g.vertices * np.asarray(radii) + np.asarray(center)
    return g


def chaikin(pts, closed=False, iters=2):
    pts = np.asarray(pts, dtype=float)
    for _ in range(iters):
        if closed:
            q = []
            n = len(pts)
            for i in range(n):
                a, b = pts[i], pts[(i + 1) % n]
                q.append(0.75 * a + 0.25 * b)
                q.append(0.25 * a + 0.75 * b)
            pts = np.array(q)
        else:
            q = [pts[0]]
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                q.append(0.75 * a + 0.25 * b)
                q.append(0.25 * a + 0.75 * b)
            q.append(pts[-1])
            pts = np.array(q)
    return pts


def tube(points, radius=0.02, segments=12, closed=False, radii=None, flatten_z=1.0,
         smooth_iters=2, up=(0, 0, 1)):
    pts = np.asarray(points, dtype=float)
    if closed:
        # keep chaikin closed without duplicating point
        pts = chaikin(pts, closed=True, iters=smooth_iters)
        pts = np.vstack([pts, pts[0]])
    else:
        pts = chaikin(pts, closed=False, iters=smooth_iters)
    n = len(pts)
    if radii is None:
        r_arr = np.full(n, radius)
    else:
        r_arr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
    verts, faces = [], []
    up_v = np.asarray(up, dtype=float)
    for i, p in enumerate(pts):
        if closed:
            if i == len(pts) - 1:
                tangent = pts[1] - pts[-2]
            else:
                tangent = pts[(i + 1) % (n - 1)] - pts[(i - 1) % (n - 1)]
        else:
            tangent = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tangent = tangent / (np.linalg.norm(tangent) + 1e-9)
        normal = np.cross(up_v, tangent)
        if np.linalg.norm(normal) < 1e-5:
            normal = np.array([1.0, 0, 0])
        normal /= np.linalg.norm(normal)
        binormal = np.cross(tangent, normal)
        binormal /= np.linalg.norm(binormal)
        for j in range(segments):
            a = 2 * math.pi * j / segments
            off = (math.cos(a) * normal + math.sin(a) * binormal) * r_arr[i]
            off[2] *= flatten_z
            verts.append(p + off)
    if closed:
        rings = n - 1
    else:
        rings = n - 1
    for i in range(rings):
        i2 = (i + 1) % (n if closed else n)
        if closed and i == n - 2:
            i2 = 0
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append([i * segments + j, i2 * segments + j, i2 * segments + j2])
            faces.append([i * segments + j, i2 * segments + j2, i * segments + j2])
    if not closed:
        c0 = len(verts)
        verts.append(pts[0])
        c1 = len(verts)
        verts.append(pts[-1])
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append([c0, j2, j])
            faces.append([c1, (n - 1) * segments + j, (n - 1) * segments + j2])
    return trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)


def grid_mesh(P, close_u=False):
    """P: array (nu, nv, 3) -> Trimesh quad grid."""
    nu, nv = P.shape[0], P.shape[1]
    verts = P.reshape(-1, 3)
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a = i * nv + j
            b = (i + 1) * nv + j
            c = (i + 1) * nv + j + 1
            d = i * nv + j + 1
            faces.append([a, b, c])
            faces.append([a, c, d])
    return trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=False)


# ------------------------------------------------------------ part materials
MAT_SRGB = {
    "KulitRambutVertexColor": ([1, 1, 1], 0.82, 0.0, 1.0),
    "kulitVertex": ([1, 1, 1], 0.80, 0.0, 1.0),
    "kulit": ([0.72, 0.51, 0.375], 0.80, 0.0, 1.0),
    "putihMata": ([0.86, 0.83, 0.77], 0.32, 0.0, 1.0),
    "putihMataVertex": ([1, 1, 1], 0.32, 0.0, 1.0),
    "irisLuar": ([0.10, 0.055, 0.032], 0.30, 0.0, 1.0),
    "irisVertex": ([1, 1, 1], 0.28, 0.0, 1.0),
    "pupil": ([0.026, 0.021, 0.017], 0.24, 0.0, 1.0),
    "highlight": ([1.0, 1.0, 1.0], 0.10, 0.0, 1.0),
    "alis": ([0.295, 0.220, 0.168], 0.90, 0.0, 1.0),
    "rambut": ([0.17, 0.13, 0.105], 0.86, 0.0, 1.0),
    "kumis": ([0.265, 0.190, 0.142], 0.90, 0.0, 1.0),
    "kacamata": ([0.170, 0.134, 0.112], 0.42, 0.0, 1.0),
    "lensa": ([0.90, 0.95, 0.97], 0.90, 0.0, 0.0),
    "bibirVertex": ([1, 1, 1], 0.62, 0.0, 1.0),
    "bibirBawahVertex": ([1, 1, 1], 0.62, 0.0, 1.0),
    "garisMulut": ([0.49, 0.29, 0.255], 0.78, 0.0, 1.0),
    "rongga": ([0.17, 0.042, 0.036], 0.74, 0.0, 1.0),
    "gigiVertex": ([1, 1, 1], 0.36, 0.0, 1.0),
    "gigi": ([0.95, 0.91, 0.82], 0.36, 0.0, 1.0),
    "lidah": ([0.62, 0.26, 0.27], 0.52, 0.0, 1.0),
}

# ------------------------------------------------------------------- build
def build(round_id=1):
    gltf0, meshes0 = load_glb(SRC)
    head0 = meshes0["KepalaMeshNode"]
    pos0 = head0["pos"].copy()
    faces = head0["faces"].copy()
    col0 = head0["col"].copy()
    lum0 = col0.mean(axis=1)

    x0, y0, z0 = pos0[:, 0], pos0[:, 1], pos0[:, 2]
    absx0 = np.abs(x0)
    nrm0 = compute_normals(pos0, faces)

    # ----- masks on original v5.1
    ear_m = ((absx0 > 0.63) & (y0 > -0.47) & (y0 < 0.10) & (z0 > -0.24) & (z0 < 0.27))
    hy = 0.415 - 0.27 * smoothstep(0.30, 0.66, absx0)

    central_face = (absx0 < 0.56) & (z0 > 0.20) & (y0 > -0.86)
    w_top = smoothstep(hy - 0.022, hy + 0.022, y0)
    w_lum = smoothstep(0.42, 0.32, lum0)
    sideburn = (smoothstep(0.53, 0.62, absx0) * smoothstep(0.36, 0.26, z0) *
                smoothstep(-0.12, 0.02, y0) * w_lum)
    w_hair = np.where(central_face, np.maximum(w_top, sideburn), w_lum)
    w_hair = np.where(ear_m, 0.0, w_hair)

    # build adjacency for smoothing
    e = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e = np.vstack([e, e[:, ::-1]])
    for _ in range(2):
        acc = np.zeros_like(w_hair)
        cnt = np.zeros_like(w_hair)
        np.add.at(acc, e[:, 0], w_hair[e[:, 1]])
        np.add.at(cnt, e[:, 0], 1.0)
        w_hair = 0.55 * w_hair + 0.45 * acc / np.maximum(cnt, 1.0)
    w_hair = np.where(ear_m, 0.0, w_hair)
    w_hair = np.clip(w_hair, 0.0, 1.0)
    hair_m = w_hair > 0.5
    skin_m = ~hair_m

    # ----- geometry edits starting from v5.1
    p = pos0.copy()
    x, y, z = p[:, 0], p[:, 1], p[:, 2]

    # (a) fuller lower cheeks & jaw, halus dan tetap dekat siluet v5.1
    wy = smoothstep(0.06, -0.30, y) * (1.0 - smoothstep(-0.66, -0.86, y))
    widen = 0.024 * wy
    widen *= (1.0 - 0.25 * smoothstep(-0.66, -0.86, y))
    wmask = np.where(ear_m, 0.0, 1.0)
    p[:, 0] = p[:, 0] * (1.0 + widen * wmask)

    # (b) dagu sedikit membulat, tidak ditarik tajam
    chin_bottom = smoothstep(-0.70, -0.86, p[:, 1]) * smoothstep(0.0, 0.35, p[:, 2])
    p[:, 1] += 0.007 * chin_bottom

    # (c) hidung lebih lebar dan bulat, cuping menyatu dengan wajah
    nose_w = (gauss(p[:, 0], 0.22) * smoothstep(-0.46, -0.32, p[:, 1]) *
              (1 - smoothstep(-0.18, -0.02, p[:, 1])) *
              smoothstep(0.50, 0.62, p[:, 2]))
    p[:, 0] *= (1.0 + 0.075 * nose_w)
    tip_w = gauss(p[:, 0], 0.105) * gauss(p[:, 1] + 0.275, 0.095) * smoothstep(0.52, 0.64, p[:, 2])
    p[:, 2] += 0.014 * tip_w
    p[:, 1] -= 0.004 * tip_w
    # cuping hidung (alae) sedikit membulat ke depan dan samping
    for cx in (-0.095, 0.095):
        ala = np.exp(-(((p[:, 0] - cx) / 0.052) ** 2 + ((p[:, 1] + 0.325) / 0.045) ** 2)) * smoothstep(0.52, 0.62, p[:, 2])
        p[:, 0] += np.sign(cx) * 0.010 * ala
        p[:, 2] += 0.010 * ala
        p[:, 1] += 0.003 * ala

    # (d) rambut quiff: volume naik lembut, sapuan hangat, tanpa tendril tajam
    phase = (11.0 * x0 + 4.5 * z0 + 1.6 * np.sin(3.2 * y0 + 1.6 * x0) +
             0.6 * np.sin(4.5 * z0 - 2.2 * y0))
    ridge_c = 0.5 + 0.5 * np.sin(phase)
    ridge = smoothstep(0.45, 0.92, ridge_c) - 0.35
    hw = smoothstep(0.30, 0.85, w_hair)
    topw = smoothstep(0.30, 0.70, y0)
    frontw = smoothstep(-0.35, 0.25, z0)
    lift = 0.058 * smoothstep(0.40, 0.82, y0) * (0.55 + 0.45 * frontw) * hw
    p[:, 1] += lift
    p[:, 2] += 0.012 * smoothstep(0.42, 0.78, y0) * frontw * hw
    p[:, 0] += 0.014 * smoothstep(0.42, 0.82, y0) * frontw * hw
    p[:, 2] += 0.005 * ridge * topw * hw
    p[:, 1] += 0.002 * ridge * topw * hw
    p[:, 0] -= 0.002 * ridge * topw * frontw * hw

    # (e) carve eye sockets so new eyes sit in face, not behind skin
    EYE_X = 0.270
    EYE_Y = -0.015
    EYE_Z = 0.585
    for cx in (-EYE_X, EYE_X):
        d = ((p[:, 0] - cx) / 0.190) ** 2 + ((p[:, 1] - EYE_Y) / 0.128) ** 2
        w = (1.0 - np.clip(d, 0.0, 1.0)) ** 2 * smoothstep(0.30, 0.45, p[:, 2])
        p[:, 2] -= 0.045 * w

    # (f) haluskan tendril rambut berlebih tanpa menggeser hairline
    for _ in range(2):
        acc = np.zeros_like(p)
        cnt = np.zeros(len(p))
        np.add.at(acc, e[:, 0], p[e[:, 1]])
        np.add.at(cnt, e[:, 0], 1.0)
        mean_nb = acc / np.maximum(cnt, 1.0)[:, None]
        sm_mask = (w_hair > 0.55) & (p[:, 1] > 0.22) & (np.abs(p[:, 2]) > 0.05)
        p[sm_mask] = 0.55 * p[sm_mask] + 0.45 * mean_nb[sm_mask]
    x, y, z = p[:, 0], p[:, 1], p[:, 2]

    # ----- head vertex colors
    px, py, pz = p[:, 0], p[:, 1], p[:, 2]
    base = np.tile(np.array([0.700, 0.482, 0.352]), (len(p), 1))
    # variasi halus agar tidak plastik
    mott = 1.0 + 0.014 * (np.sin(23.0 * px + 1.7 * np.sin(11.0 * py)) *
                          np.sin(17.0 * py + 2.1 * np.cos(9.0 * pz)))
    base *= mott[:, None]
    base += np.array([0.028, 0.024, 0.018])[None, :] * smoothstep(0.08, 0.38, y0)[:, None]
    base += np.array([-0.028, -0.023, -0.016])[None, :] * smoothstep(-0.25, -0.75, y0)[:, None]
    for cx in (-0.36, 0.36):
        g = np.exp(-(((px - cx) / 0.23) ** 2 + ((py + 0.32) / 0.21) ** 2)) * smoothstep(0.25, 0.45, pz)
        base = base * (1 - 0.20 * g[:, None]) + np.array([0.755, 0.455, 0.345])[None, :] * (0.20 * g[:, None])
    gn = np.exp(-((px / 0.17) ** 2 + ((py + 0.27) / 0.17) ** 2)) * smoothstep(0.50, 0.62, pz)
    base = base * (1 - 0.12 * gn[:, None]) + np.array([0.765, 0.48, 0.34])[None, :] * (0.12 * gn[:, None])
    # bayangan soket lembut
    for cx in (-EYE_X, EYE_X):
        d = ((px - cx) / 0.19) ** 2 + ((py - EYE_Y) / 0.135) ** 2
        g = (1.0 - np.clip(d, 0.0, 1.0)) ** 1.5 * smoothstep(0.45, 0.58, pz)
        base = base * (1 - 0.10 * g[:, None]) + np.array([0.655, 0.45, 0.33])[None, :] * (0.10 * g[:, None])
    # bayangan lembut bawah bibir dan garis nasolabial tipis
    for cx in (-0.145, 0.145):
        nl = np.exp(-(((px - cx) / 0.045) ** 2 + ((py + 0.47) / 0.11) ** 2)) * smoothstep(0.50, 0.58, pz)
        base = base * (1 - 0.07 * nl[:, None]) + np.array([0.62, 0.43, 0.32])[None, :] * (0.07 * nl[:, None])
    base = np.where(ear_m[:, None], np.array([0.72, 0.475, 0.352])[None, :], base)
    inner_ear = ear_m & ((np.abs(np.abs(px) - 0.72) < 0.075) & (np.abs(py + 0.17) < 0.16) & (pz < 0.10))
    base = np.where(inner_ear[:, None], 0.84 * base + 0.16 * np.array([0.62, 0.385, 0.29])[None, :], base)
    for cx in (-0.078, 0.078):
        g = np.exp(-(((px - cx) / 0.032) ** 2 + ((py + 0.365) / 0.022) ** 2)) * smoothstep(0.52, 0.64, pz)
        base = base * (1 - 0.30 * g[:, None]) + np.array([0.45, 0.285, 0.20])[None, :] * (0.30 * g[:, None])
    # stubble dagu halus
    sq = (px / 0.17) ** 2 + ((py + 0.772) / 0.075) ** 2
    stubble_zone = (sq < 1.0) & (pz > 0.28)
    strokes = 0.5 + 0.5 * np.sin(170 * px + 28 * np.sin(44 * py))
    strokes = smoothstep(0.35, 0.88, strokes)
    stw = 0.30 * stubble_zone * (0.45 + 0.55 * strokes) * (1 - smoothstep(0.35, 1.0, sq)) * smoothstep(0.30, 0.45, pz)
    base = base * (1 - stw[:, None]) + np.array([0.43, 0.315, 0.235])[None, :] * stw[:, None]

    # hair color: warm charcoal matte, clumps terbaca, highlight abu hangat
    c = 0.5 + 0.5 * np.sin(phase + 0.4)
    fine = 0.84 + 0.16 * np.sin(3.1 * phase + 1.3)
    hstr = smoothstep(0.38, 0.86, c) ** 1.05
    top_hi = smoothstep(-0.15, 0.35, pz) * smoothstep(0.28, 0.62, py)
    side_hi = 1.0 - 0.50 * smoothstep(0.25, 0.65, np.abs(px)) * (1 - smoothstep(0.3, 0.7, py))
    hi = np.clip(hstr * (0.42 + 0.58 * top_hi) * side_hi, 0, 1)
    dark = np.array([0.135, 0.115, 0.100])
    mid = np.array([0.230, 0.205, 0.182])
    light = np.array([0.500, 0.470, 0.430])
    hc = dark[None, :] * (1 - smoothstep(0.0, 0.45, c))[:, None] + \
        mid[None, :] * smoothstep(0.0, 0.45, c)[:, None]
    hc = hc * (1 - 0.56 * hi[:, None]) + light[None, :] * (0.56 * hi[:, None])
    hc *= fine[:, None]

    col = base * (1 - w_hair[:, None]) + hc * w_hair[:, None]
    col = np.clip(col, 0.02, 0.97)

    # ----- helper for face surface depth after edits
    face_pool = p[(p[:, 2] > 0.15) & (p[:, 1] > -0.90) & (p[:, 1] < 0.45) & (np.abs(p[:, 0]) < 0.72)]

    def surf_z(qx, qy):
        qx = np.atleast_1d(np.asarray(qx, dtype=float))
        qy = np.atleast_1d(np.asarray(qy, dtype=float))
        out = np.zeros(len(qx))
        for i in range(len(qx)):
            d2 = (face_pool[:, 0] - qx[i]) ** 2 + (face_pool[:, 1] - qy[i]) ** 2
            idx = np.argpartition(d2, 10)[:10]
            idx = idx[np.argsort(d2[idx])]
            w = 1.0 / (np.sqrt(d2[idx]) + 0.008)
            out[i] = np.sum(face_pool[idx, 2] * w) / np.sum(w)
        return out

    # ----- morphs regenerated on new head positions
    def morph_senyum(v):
        d = np.zeros_like(v)
        vx, vy, vz = v[:, 0], v[:, 1], v[:, 2]
        for cx in (-0.245, 0.245):
            dist = ((vx - cx) / 0.21) ** 2 + ((vy + 0.525) / 0.19) ** 2
            a = np.exp(-dist * 1.7) * smoothstep(0.22, 0.36, vz)
            d[:, 0] += np.sign(cx) * 0.045 * a
            d[:, 1] += 0.052 * a
            d[:, 2] += 0.009 * a
        cheek = np.exp(-(((np.abs(vx) - 0.40) / 0.25) ** 2 + ((vy + 0.34) / 0.24) ** 2)) * smoothstep(0.25, 0.40, vz)
        d[:, 1] += 0.026 * cheek
        d[:, 2] += 0.014 * cheek
        return d

    def morph_mulut(v):
        d = np.zeros_like(v)
        vx, vy, vz = v[:, 0], v[:, 1], v[:, 2]
        low = smoothstep(-0.505, -0.600, vy)
        mx = 1 - smoothstep(0.24, 0.46, np.abs(vx))
        fr = smoothstep(-0.05, 0.25, vz)
        amt = low * mx * fr
        d[:, 1] -= 0.068 * amt
        d[:, 2] -= 0.015 * amt
        return d

    def morph_kedip(v):
        d = np.zeros_like(v)
        vx, vy, vz = v[:, 0], v[:, 1], v[:, 2]
        for cx in (-EYE_X, EYE_X):
            a = np.exp(-(((vx - cx) / 0.17) ** 2 + ((vy - 0.03) / 0.12) ** 2)) * smoothstep(0.35, 0.50, vz)
            d[:, 1] -= 0.024 * a
        return d

    morphs = OrderedDict([
        ("Senyum", morph_senyum(p)),
        ("MulutBuka", morph_mulut(p)),
        ("Kedip", morph_kedip(p)),
    ])

    # ----- parts list
    parts = []

    def add(name, geom, mat, parent="Kepala", translation=(0, 0, 0), scale=(1, 1, 1),
            colors=None, part_morphs=None):
        if isinstance(geom, trimesh.Trimesh):
            v = np.asarray(geom.vertices, dtype=np.float64)
            f = np.asarray(geom.faces, dtype=np.int64)
        else:
            v, f = geom
        parts.append(dict(name=name, v=v, f=f, mat=mat, parent=parent,
                          translation=np.asarray(translation, float),
                          scale=np.asarray(scale, float), colors=colors,
                          morphs=part_morphs))

    # ---- eyes
    for side, sgn in (("Kiri", -1.0), ("Kanan", 1.0)):
        cx = sgn * EYE_X
        # sclera dengan vertex color lembut (bayangan kelopak atas)
        sg = ellipsoid([0, 0, -0.012], [0.116, 0.064, 0.038], 36, 22)
        sv = np.asarray(sg.vertices)
        scol = np.tile(np.array([0.86, 0.83, 0.775]), (len(sv), 1))
        top_sh = smoothstep(0.005, 0.050, sv[:, 1])
        scol *= (1.0 - 0.15 * top_sh[:, None])
        corner_sh = smoothstep(0.055, 0.115, np.abs(sv[:, 0]))
        scol *= (1.0 - 0.08 * corner_sh[:, None])
        add(f"BolaMata{side}", sg, "putihMataVertex", parent=f"Mata{side}", colors=scol)
        # iris cokelat hangat dengan limbal ring gelap
        add(f"IrisLuar{side}", ellipsoid([0, 0, 0.020], [0.070, 0.070, 0.010], 36, 18),
            "irisLuar", parent=f"Pupil{side}")
        ig = ellipsoid([0, 0, 0.024], [0.059, 0.059, 0.010], 36, 18)
        iv = np.asarray(ig.vertices)
        rr = np.sqrt(iv[:, 0] ** 2 + iv[:, 1] ** 2) / 0.059
        ang = np.arctan2(iv[:, 1], iv[:, 0])
        t = np.clip((rr - 0.40) / 0.60, 0, 1)
        inner_c = np.array([0.50, 0.315, 0.185])
        mid_c = np.array([0.36, 0.215, 0.115])
        edge_c = np.array([0.155, 0.088, 0.050])
        icol = inner_c[None, :] * (1 - smoothstep(0.0, 0.55, t))[:, None] + \
            mid_c[None, :] * smoothstep(0.0, 0.55, t)[:, None]
        icol = icol * (1 - smoothstep(0.55, 1.0, t)[:, None]) + edge_c[None, :] * smoothstep(0.55, 1.0, t)[:, None]
        icol *= (0.90 + 0.10 * np.sin(ang * 18 + rr * 7.0))[:, None]
        add(f"Iris{side}", ig, "irisVertex", parent=f"Pupil{side}", colors=icol)
        add(f"PupilHitam{side}", ellipsoid([0, 0, 0.029], [0.029, 0.029, 0.008], 30, 16),
            "pupil", parent=f"Pupil{side}")
        add(f"KilauMata{side}", ellipsoid([0.020, 0.022, 0.036], [0.0085, 0.0085, 0.004], 18, 12),
            "highlight", parent=f"Pupil{side}")
        add(f"KilauMata2{side}", ellipsoid([-0.020, -0.018, 0.034], [0.0042, 0.0042, 0.0025], 14, 10),
            "highlight", parent=f"Pupil{side}")

        # upper lid (Kelopak): almond shell, tepi atas masuk ke kulit
        # Kedip: contact.html sets scale.y=1.18, position.y=-0.004 (absolute)
        nu, nv = 39, 9
        xs = np.linspace(-0.136, 0.136, nu)
        P = np.zeros((nu, nv, 3))
        for i, lx in enumerate(xs):
            u = abs(lx) / 0.136
            yl = -0.075 - 0.100 * (u ** 1.8)
            yu = 0.065 - 0.010 * (u ** 2) - 0.035 * (u ** 4)
            for j in range(nv):
                v = j / (nv - 1)
                ly = yl + (yu - yl) * v
                lz = (0.0445 - 0.019 * v + 0.006 * math.sin(math.pi * v)
                      + 0.006 * math.sqrt(max(0.0, 1 - (lx / 0.148) ** 2))
                      - 0.004 * smoothstep(0.70, 1.0, v))
                P[i, j] = [lx, ly, lz]
        lid_geom = grid_mesh(P)
        lid_cols = np.zeros((nu * nv, 3))
        skin_lid = np.array([0.73, 0.512, 0.378])
        lash = np.array([0.22, 0.145, 0.105])
        crease = np.array([0.60, 0.42, 0.315])
        for i in range(nu):
            u = abs(xs[i]) / 0.136
            for j in range(nv):
                v = j / (nv - 1)
                wl = (1 - smoothstep(0.0, 0.16, v)) * (1 - 0.40 * u ** 2)
                base_c = skin_lid * (1.0 - 0.04 * smoothstep(0.2, 0.7, v))
                cr = np.exp(-(((v - 0.62) / 0.12) ** 2)) * 0.055 * (1 - 0.4 * u ** 2)
                base_c = base_c * (1 - cr) + crease * cr
                lid_cols[i * nv + j] = base_c * (1 - 0.66 * wl) + lash * (0.66 * wl)
        # rest: scale y 0.45, translation y 0.061 -> menutup sedikit atas iris
        add(f"Kelopak{side}", lid_geom, "kulitVertex", parent=f"Mata{side}",
            translation=(0, 0.061, 0), scale=(1, 0.45, 1), colors=lid_cols)

        # lower lid shell, tepi bawah masuk ke kulit
        nu2, nv2 = 35, 6
        xs2 = np.linspace(-0.132, 0.132, nu2)
        P2 = np.zeros((nu2, nv2, 3))
        for i, lx in enumerate(xs2):
            u = abs(lx) / 0.132
            yup = -0.060 + 0.045 * (u ** 1.8)
            ydn = yup - 0.030 * (1 - 0.35 * u ** 2)
            for j in range(nv2):
                v = j / (nv2 - 1)
                ly = yup + (ydn - yup) * v
                lz = (0.040 - 0.011 * (v ** 1.4)
                      + 0.005 * math.sqrt(max(0.0, 1 - (lx / 0.148) ** 2))
                      + 0.003 * math.sin(math.pi * v))
                P2[i, j] = [lx, ly, lz]
        low_geom = grid_mesh(P2)
        low_cols = np.zeros((nu2 * nv2, 3))
        skin_low = np.array([0.73, 0.512, 0.378])
        lash_low = np.array([0.46, 0.30, 0.215])
        for i in range(nu2):
            u = abs(xs2[i]) / 0.132
            for j in range(nv2):
                v = j / (nv2 - 1)
                wl = (1 - smoothstep(0.0, 0.30, v)) * (1 - 0.40 * u ** 2)
                low_cols[i * nv2 + j] = skin_low * (1 - 0.18 * wl) + lash_low * (0.18 * wl)
        add(f"KelopakBawah{side}", low_geom, "kulitVertex", parent=f"Mata{side}",
            translation=(0, 0, 0), scale=(1, 1, 1), colors=low_cols)

        # ---- brow: massa clay lembut, tebal sedang, relatif lurus, ujung menipis
        sgs = np.linspace(0, 1, 24)
        ctrl_s = np.array([0.0, 0.07, 0.20, 0.42, 0.62, 0.80, 0.92, 1.0])
        ctrl_h = np.array([0.014, 0.028, 0.038, 0.042, 0.039, 0.028, 0.014, 0.003])
        ctrl_b = np.array([0.098, 0.097, 0.096, 0.097, 0.100, 0.102, 0.100, 0.093])
        th = np.interp(sgs, ctrl_s, ctrl_h)
        ybot = np.interp(sgs, ctrl_s, ctrl_b)
        th = np.convolve(np.pad(th, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        ybot = np.convolve(np.pad(ybot, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        bx = sgn * (0.095 + 0.360 * sgs)
        byc = ybot + th / 2.0
        bz = surf_z(bx, byc) + 0.005
        ring_n = 12
        BP = np.zeros((len(sgs), ring_n, 3))
        for i in range(len(sgs)):
            zr = 0.0038 + 0.0080 * (th[i] / 0.042)
            for j in range(ring_n):
                a = 2 * math.pi * j / ring_n
                wob = 1.0 + 0.05 * math.sin(3.0 * sgs[i] + 0.8 * math.sin(a))
                BP[i, j] = [bx[i], byc[i] + (th[i] / 2) * wob * math.sin(a),
                            bz[i] + zr * math.cos(a)]
        bfaces = []
        for i in range(len(sgs) - 1):
            for j in range(ring_n):
                j2 = (j + 1) % ring_n
                bfaces.append([i * ring_n + j, (i + 1) * ring_n + j, (i + 1) * ring_n + j2])
                bfaces.append([i * ring_n + j, (i + 1) * ring_n + j2, i * ring_n + j2])
        bv = np.vstack([BP.reshape(-1, 3), np.array([bx[0], byc[0], bz[0]]),
                        np.array([bx[-1], byc[-1], bz[-1]])])
        c0 = len(BP.reshape(-1, 3))
        c1 = c0 + 1
        for j in range(ring_n):
            j2 = (j + 1) % ring_n
            bfaces.append([c0, j2, j])
            bfaces.append([c1, (len(sgs) - 1) * ring_n + j, (len(sgs) - 1) * ring_n + j2])
        brow = trimesh.Trimesh(vertices=bv, faces=np.array(bfaces), process=False)
        add(f"Alis{side}", brow, "alis", parent="Kepala", translation=(0, 0.58, 0))

    # ---- glasses
    def wrap_z(xx, base=0.652):
        return base - 0.060 * (xx / 0.55) ** 2

    def rounded_rect_pts(cx, cy, w, h, r_top, r_bot, seg=7):
        """Rounded trapezoid-ish rectangle (bottom slightly narrower, corners rounder)."""
        pts = []
        # start top-right corner, go clockwise
        hw_t = w / 2
        hw_b = w / 2 * 0.94
        top = cy + h / 2
        bot = cy - h / 2
        corners = [
            (cx + hw_t - r_top, top - r_top, 90, 0, r_top, "tr"),
            (cx - hw_t + r_top, top - r_top, 180, 90, r_top, "tl"),
            (cx - hw_b + r_bot, bot + r_bot, 270, 180, r_bot, "bl"),
            (cx + hw_b - r_bot, bot + r_bot, 360, 270, r_bot, "br"),
        ]
        # generate in order tr->tl->bl->br continuously
        seq = [
            (cx + hw_t - r_top, top - r_top, 0, 90, r_top),
            (cx - hw_t + r_top, top - r_top, 90, 180, r_top),
            (cx - hw_b + r_bot, bot + r_bot, 180, 270, r_bot),
            (cx + hw_b - r_bot, bot + r_bot, 270, 360, r_bot),
        ]
        for ccx, ccy, a0, a1, r in seq:
            for i in range(seg + 1):
                a = math.radians(a0 + (a1 - a0) * i / seg)
                xx = ccx + r * math.cos(a)
                yy = ccy + r * math.sin(a)
                pts.append([xx, yy, wrap_z(xx)])
        return np.array(pts)

    lens_cx = 0.306
    lens_cy = -0.062
    lens_w, lens_h = 0.448, 0.286
    frame_geoms = []
    frame_paths = []
    for cx in (-lens_cx, lens_cx):
        path = rounded_rect_pts(cx, lens_cy, lens_w, lens_h, 0.086, 0.126, seg=8)
        frame_paths.append(path)
        frame_geoms.append(tube(path, radius=0.0095, segments=12, closed=True, smooth_iters=1))
    # bridge sits on nose bridge, curves forward to inner lens edges
    bridge_pts = [[-0.092, 0.058, wrap_z(0.092)], [-0.050, 0.076, 0.630],
                  [0.0, 0.082, 0.616], [0.050, 0.076, 0.630],
                  [0.092, 0.058, wrap_z(0.092)]]
    frame_geoms.append(tube(bridge_pts, radius=0.0088, segments=12, smooth_iters=2))
    # temples to ears
    for sgn in (-1, 1):
        tpts = [[sgn * (lens_cx + lens_w / 2 - 0.01), lens_cy + 0.085, wrap_z(lens_cx + lens_w / 2 - 0.01) + 0.004],
                [sgn * 0.610, 0.020, 0.470],
                [sgn * 0.675, 0.005, 0.280],
                [sgn * 0.715, -0.030, 0.090],
                [sgn * 0.725, -0.055, 0.020]]
        frame_geoms.append(tube(tpts, radius=0.0090, segments=12, smooth_iters=2))
    frame = trimesh.util.concatenate(frame_geoms)
    add("Kacamata", frame, "kacamata", parent="Kepala", translation=(0, 0.58, 0))

    # lenses (clear, thin fans)
    lens_geoms = []
    for cx in (-lens_cx, lens_cx):
        path = rounded_rect_pts(cx, lens_cy, lens_w - 0.022, lens_h - 0.022, 0.068, 0.106, seg=8)
        # inset 0.011 towards center
        center = np.array([cx, lens_cy, wrap_z(cx) - 0.001])
        verts = np.vstack([center, path - 0.0])
        # shift inset points toward center in xy by 0.011
        dirs = np.array([cx, lens_cy])[None, :] - path[:, :2]
        dirs = dirs / (np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9)
        pth = path.copy()
        pth[:, :2] += dirs * 0.011
        pth[:, 2] = wrap_z(pth[:, 0]) - 0.001
        verts = np.vstack([center, pth])
        n = len(pth)
        faces_l = [[0, j + 1, (j + 1) % n + 1] for j in range(n)]
        lens_geoms.append(trimesh.Trimesh(vertices=verts, faces=np.array(faces_l), process=False))
    add("LensaKacamata", trimesh.util.concatenate(lens_geoms), "lensa",
        parent="Kepala", translation=(0, 0.58, 0))

    # ---- mouth cavity & teeth: MulutDalam di bawah Kepala, scale.y 0.08 -> 1
    # Q coords lokal MulutDalam; saat terbuka world = (x, -0.525 + qy, 0.61 + qz)
    cav = ellipsoid([0.0, -0.005, -0.022], [0.186, 0.082, 0.036], 36, 20)
    add("RonggaMulut", cav, "rongga", parent="MulutDalam",
        translation=(0, 0, 0), scale=(1, 1, 1))

    # gigi atas melengkung, vertex color sugerah gigi
    ntx, nty = 53, 7
    tx = np.linspace(-0.142, 0.142, ntx)
    TP = np.zeros((ntx, nty, 3))
    TC = np.zeros((ntx * nty, 3))
    tooth_base = np.array([0.90, 0.872, 0.790])
    for i, lx in enumerate(tx):
        un = lx / 0.142
        # tepi bawah gigi melengkung: tengah lebih turun, sisi lebih pendek
        y_top = -0.009
        y_bot = -0.056 + 0.009 * (un ** 2)
        for j in range(nty):
            vv = j / (nty - 1)  # 0 bottom, 1 top
            ly = y_bot + (y_top - y_bot) * vv
            lz = 0.0135 - 0.0145 * (un ** 2) - 0.0035 * (1 - vv) ** 2 + 0.0025 * math.sin(math.pi * vv)
            TP[i, j] = [lx, ly, lz]
            c = tooth_base.copy()
            gap = 0.0
            for gx in np.linspace(-0.127, 0.127, 9):
                gap = max(gap, math.exp(-((lx - gx) / 0.0036) ** 2))
            c *= (1.0 - 0.30 * gap)
            c *= 0.86 + 0.14 * vv
            c *= 1.0 - 0.10 * (un ** 4)
            TC[i * nty + j] = c
    add("GigiAtas", grid_mesh(TP), "gigiVertex", parent="MulutDalam",
        translation=(0, 0, 0), scale=(1, 1, 1), colors=TC)

    # lidah lembut di bawah gigi
    nlx, nly = 29, 8
    lx_arr = np.linspace(-0.094, 0.094, nlx)
    ly_arr = np.linspace(-0.074, -0.050, nly)
    LP = np.zeros((nlx, nly, 3))
    LC = np.zeros((nlx * nly, 3))
    for i, lx in enumerate(lx_arr):
        un = lx / 0.094
        half = math.sqrt(max(0.0, 1 - un ** 2))
        for j, ly in enumerate(ly_arr):
            vv = (ly + 0.074) / 0.024
            lz = 0.0005 + 0.0055 * vv * half + 0.0012 * math.sin(math.pi * vv) * half
            LP[i, j] = [lx, ly, lz]
            c = np.array([0.64, 0.285, 0.295]) * (0.88 + 0.12 * vv)
            c *= 0.94 + 0.06 * math.sin(30 * lx + 9 * ly)
            LC[i * nly + j] = c
    add("Lidah", grid_mesh(LP), "lidah", parent="MulutDalam",
        translation=(0, 0, 0), scale=(1, 1, 1), colors=LC)

    # ---- lips: bantal lembut, tepi memudar ke kulit, morph ikut Kepala
    MOUTH_Y = -0.525
    MOUTH_W = 0.246
    SKIN_CORNER = np.array([0.700, 0.482, 0.352])
    LIP_UP = np.array([0.585, 0.335, 0.285])
    LIP_UP_SEAM = np.array([0.485, 0.255, 0.225])
    LIP_LOW = np.array([0.680, 0.420, 0.360])
    LIP_LOW_HI = np.array([0.730, 0.475, 0.405])
    LIP_LOW_SEAM = np.array([0.500, 0.270, 0.240])

    def y_seam(xv):
        return MOUTH_Y + 0.025 * (np.abs(xv) / MOUTH_W) ** 1.8

    nux, nuv = 49, 10
    xs = np.linspace(-MOUTH_W, MOUTH_W, nux)
    P = np.zeros((nux, nuv, 3))
    C = np.zeros((nux * nuv, 3))
    for i, lx in enumerate(xs):
        u = abs(lx) / MOUTH_W
        h_up = 0.050 * max(0.0, 1 - u ** 2) ** 0.72 * (1 - 0.18 * math.exp(-(lx / 0.05) ** 2))
        ys = y_seam(lx)
        ytop = ys + h_up
        corner_w = 1.0 - smoothstep(0.52, 1.0, u)
        for j in range(nuv):
            v = j / (nuv - 1)
            ly = ys + (ytop - ys) * v
            zsurf = surf_z([lx], [ly])[0]
            prof = max(0.0, 1 - u ** 2) ** 0.45
            lz = zsurf + 0.0085 + 0.013 * prof * math.sin(math.pi * v) ** 0.75
            P[i, j] = [lx, ly, lz]
            if v < 0.32:
                lc = LIP_UP_SEAM * (1 - v / 0.32) + LIP_UP * (v / 0.32)
            else:
                top_blend = smoothstep(0.55, 1.0, v)
                lc = LIP_UP * (1 - 0.64 * top_blend) + SKIN_CORNER * (0.64 * top_blend)
            lc = SKIN_CORNER * (1 - corner_w * 0.86) + lc * (corner_w * 0.86)
            C[i * nuv + j] = lc
    up_morphs = OrderedDict([
        ("Senyum", morph_senyum(P)),
        ("MulutBuka", np.zeros_like(P)),
        ("Kedip", np.zeros_like(P)),
    ])
    add("BibirAtas", grid_mesh(P), "bibirVertex", parent="Kepala",
        translation=(0, 0.58, 0), colors=C, part_morphs=up_morphs)

    nlx, nlv = 49, 10
    P = np.zeros((nlx, nlv, 3))
    C = np.zeros((nlx * nlv, 3))
    for i, lx in enumerate(xs):
        u = abs(lx) / MOUTH_W
        h_low = 0.082 * max(0.0, 1 - u ** 2) ** 0.80
        ys = y_seam(lx)
        ybot = ys - h_low
        corner_w = 1.0 - smoothstep(0.52, 1.0, u)
        for j in range(nlv):
            v = j / (nlv - 1)
            ly = ys + (ybot - ys) * v
            zsurf = surf_z([lx], [ly])[0]
            prof = max(0.0, 1 - u ** 2) ** 0.5
            lz = zsurf + 0.0085 + 0.021 * prof * math.sin(math.pi * v) ** 0.8
            P[i, j] = [lx, ly, lz]
            if v < 0.22:
                lc = LIP_LOW_SEAM * (1 - v / 0.22) + LIP_LOW * (v / 0.22)
            else:
                hi = smoothstep(0.20, 0.55, v) * (1 - smoothstep(0.55, 0.95, v))
                lc = LIP_LOW * (1 - 0.32 * hi) + LIP_LOW_HI * (0.32 * hi)
                bot_blend = smoothstep(0.66, 1.0, v)
                lc = lc * (1 - 0.64 * bot_blend) + SKIN_CORNER * (0.64 * bot_blend)
            lc = SKIN_CORNER * (1 - corner_w * 0.86) + lc * (corner_w * 0.86)
            C[i * nlv + j] = lc
    # morph buka: bibir bawah turun, sudut tetap menyatu ke pipi
    low_open = np.zeros_like(P)
    for i, lx in enumerate(xs):
        u = abs(lx) / MOUTH_W
        cf = 1.0 - smoothstep(0.58, 1.0, u)
        for j in range(nlv):
            low_open[i, j, 1] = -0.062 * cf
            low_open[i, j, 2] = -0.006 * cf
    low_morphs = OrderedDict([
        ("Senyum", morph_senyum(P)),
        ("MulutBuka", low_open),
        ("Kedip", np.zeros_like(P)),
    ])
    add("BibirBawah", grid_mesh(P), "bibirBawahVertex", parent="Kepala",
        translation=(0, 0.58, 0), colors=C, part_morphs=low_morphs)

    # mouth seam line subtle
    seam_x = np.linspace(-MOUTH_W + 0.034, MOUTH_W - 0.034, 26)
    seam_y = y_seam(seam_x)
    seam_z = surf_z(seam_x, seam_y) + 0.0105
    seam_pts = np.column_stack([seam_x, seam_y, seam_z])
    seam = tube(seam_pts, radii=[0.0007, 0.0015, 0.0019, 0.0019, 0.0015, 0.0007],
                segments=10, flatten_z=0.32, smooth_iters=2)
    seam_v = np.asarray(seam.vertices)
    seam_morphs = OrderedDict([
        ("Senyum", morph_senyum(seam_v)),
        ("MulutBuka", np.zeros_like(seam_v)),
        ("Kedip", np.zeros_like(seam_v)),
    ])
    add("GarisMulut", seam, "garisMulut", parent="Kepala", translation=(0, 0.58, 0),
        part_morphs=seam_morphs)

    # moustache: tipis alami mengikuti lengkung bibir atas
    for side, sgn in (("Kiri", -1.0), ("Kanan", 1.0)):
        mpts = []
        for t in np.linspace(0, 1, 9):
            lx = sgn * (0.022 + 0.190 * t)
            ly = -0.476 - 0.012 * t + 0.005 * math.sin(math.pi * t) - 0.014 * (t ** 2)
            lz = surf_z([lx], [ly])[0] + 0.0115
            mpts.append([lx, ly, lz])
        mt = tube(mpts, radii=[0.0030, 0.0045, 0.0048, 0.0044, 0.0036, 0.0024, 0.0012],
                  segments=10, flatten_z=0.36, smooth_iters=2)
        mv = np.asarray(mt.vertices)
        mm = OrderedDict([
            ("Senyum", morph_senyum(mv)),
            ("MulutBuka", np.zeros_like(mv)),
            ("Kedip", np.zeros_like(mv)),
        ])
        add(f"Kumis{side}", mt, "kumis", parent="Kepala", translation=(0, 0.58, 0),
            part_morphs=mm)

    # ----- GLB writer
    materials = []
    mat_index = {}

    def get_mat(name):
        if name in mat_index:
            return mat_index[name]
        srgb, rough, metal, alpha = MAT_SRGB[name]
        lin = srgb_to_linear(np.array(srgb))
        m = {"name": name,
             "pbrMetallicRoughness": {
                 "baseColorFactor": [float(lin[0]), float(lin[1]), float(lin[2]), float(alpha)],
                 "roughnessFactor": float(rough), "metallicFactor": float(metal)},
             "doubleSided": True}
        if alpha < 1.0:
            m["alphaMode"] = "BLEND"
        materials.append(m)
        mat_index[name] = len(materials) - 1
        return mat_index[name]

    for k in MAT_SRGB:
        get_mat(k)
    head_mat = mat_index["KulitRambutVertexColor"]

    buffer = bytearray()
    buffer_views = []
    accessors = []

    def add_accessor(arr, comp_type, typ, normalized=False, minmax=False):
        arr = np.ascontiguousarray(arr)
        offset = len(buffer)
        data = arr.tobytes()
        buffer.extend(data)
        while len(buffer) % 4:
            buffer.append(0)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data)})
        ac = {"bufferView": len(buffer_views) - 1, "componentType": comp_type,
              "count": int(len(arr)), "type": typ}
        if normalized:
            ac["normalized"] = True
        if minmax:
            ac["min"] = arr.min(axis=0).astype(float).tolist()
            ac["max"] = arr.max(axis=0).astype(float).tolist()
        accessors.append(ac)
        return len(accessors) - 1

    def normals_for(v, f):
        return compute_normals(v, f)

    gl_meshes = []

    def mesh_entry(name, v, f, mat, normals, colors=None, morph_dict=None):
        v = np.asarray(v, dtype=np.float64)
        n = np.asarray(normals, dtype=np.float64)
        attrs = {"POSITION": add_accessor(v.astype(np.float32), 5126, "VEC3", minmax=True),
                 "NORMAL": add_accessor(n.astype(np.float32), 5126, "VEC3")}
        if colors is not None:
            lin = srgb_to_linear(np.clip(colors, 0, 1))
            rgba = (np.column_stack([lin, np.ones(len(lin))]) * 255).round().astype(np.uint8)
            attrs["COLOR_0"] = add_accessor(rgba, 5121, "VEC4", normalized=True)
        prim = {"attributes": attrs,
                "indices": add_accessor(np.asarray(f, dtype=np.uint32).reshape(-1), 5125, "SCALAR"),
                "material": get_mat(mat), "mode": 4}
        entry = {"name": name, "primitives": [prim]}
        if morph_dict:
            targets = []
            for mn, delta in morph_dict.items():
                targets.append({"POSITION": add_accessor(np.asarray(delta, dtype=np.float32).reshape(-1, 3), 5126, "VEC3")})
            prim["targets"] = targets
            entry["extras"] = {"targetNames": list(morph_dict.keys())}
            entry["weights"] = [0.0] * len(morph_dict)
        gl_meshes.append(entry)
        return len(gl_meshes) - 1

    # head mesh
    head_mesh_idx = mesh_entry("KepalaMeshNode", p, faces, "KulitRambutVertexColor",
                               normals_for(p, faces), colors=col, morph_dict=morphs)
    # part meshes
    part_mesh_idx = {}
    for part in parts:
        v, f = part["v"], part["f"]
        nrm = normals_for(v, f)
        part_mesh_idx[part["name"]] = mesh_entry(part["name"], v, f, part["mat"], nrm,
                                                 colors=part["colors"], morph_dict=part.get("morphs"))

    # nodes
    nodes = []
    node_idx = {}
    PIVOT = np.array([0.0, -0.58, 0.0])

    def add_node(name, parent=None, translation=None, scale=None, mesh=None):
        node = {"name": name}
        if translation is not None:
            node["translation"] = [float(x) for x in translation]
        if scale is not None:
            node["scale"] = [float(x) for x in scale]
        if mesh is not None:
            node["mesh"] = int(mesh)
        nodes.append(node)
        node_idx[name] = len(nodes) - 1
        if parent:
            nodes[node_idx[parent]].setdefault("children", []).append(node_idx[name])
        return node_idx[name]

    add_node("Kepala", translation=PIVOT)
    add_node("KepalaMeshNode", parent="Kepala", translation=-PIVOT, mesh=head_mesh_idx)
    add_node("Rahang", parent="Kepala", translation=(0.0, -0.40 - PIVOT[1], 0.02))
    for side, sgn in (("Kiri", -1.0), ("Kanan", 1.0)):
        cx = sgn * EYE_X
        add_node(f"Mata{side}", parent="Kepala",
                 translation=(cx, EYE_Y - PIVOT[1], EYE_Z))
        add_node(f"Pupil{side}", parent=f"Mata{side}", translation=(0, 0, 0))
    add_node("MulutDalam", parent="Kepala", translation=(0.0, 0.055, 0.61),
             scale=(1.0, 0.08, 1.0))
    for part in parts:
        add_node(part["name"], parent=part["parent"],
                 translation=part["translation"], scale=part["scale"],
                 mesh=part_mesh_idx[part["name"]])

    gltf = {
        "asset": {"version": "2.0", "generator": "Agent Lab v7 dari basis v5.1"},
        "scene": 0,
        "scenes": [{"name": "WajahRezalV7", "nodes": [node_idx["Kepala"]]}],
        "nodes": nodes, "meshes": gl_meshes, "materials": materials,
        "accessors": accessors, "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(buffer)}],
        "extras": {"basis": "wajah-rezal-v5-1.glb", "morphs": list(morphs.keys()),
                   "catatan": "Node hierarchy rig, bukan skin armature. V6 hanya referensi ide part."},
    }
    jb = json.dumps(gltf, separators=(",", ":")).encode()
    while len(jb) % 4:
        jb += b" "
    bb = bytes(buffer)
    while len(bb) % 4:
        bb += b"\x00"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(bb)))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A))
        f.write(jb)
        f.write(struct.pack("<II", len(bb), 0x004E4942))
        f.write(bb)
    print(f"OK round {round_id}: {OUT} {os.path.getsize(OUT)} bytes, "
          f"meshes {len(gl_meshes)}, nodes {len(nodes)}, hair_verts {int(hair_m.sum())}")


if __name__ == "__main__":
    rid = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    build(rid)
