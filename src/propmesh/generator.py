"""Pure-Python + NumPy procedural hard-surface 3D prop mesh generator."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .presets import get_preset

# Declarative prop material palette: (name, diffuse_rgb, specular_rgb, shininess, emissive_strength)
MATERIALS: tuple[tuple[str, tuple[float, float, float], tuple[float, float, float], float, float], ...] = (
    ("gunmetal", (0.30, 0.33, 0.38), (0.55, 0.58, 0.62), 72.0, 0.0),
    ("concrete", (0.62, 0.61, 0.58), (0.20, 0.20, 0.20), 12.0, 0.0),
    ("painted_steel", (0.80, 0.82, 0.85), (0.70, 0.72, 0.75), 80.0, 0.0),
    ("vermilion", (0.86, 0.24, 0.10), (0.45, 0.25, 0.18), 48.0, 0.0),
    ("granite", (0.56, 0.55, 0.52), (0.22, 0.22, 0.22), 14.0, 0.0),
    ("container_red", (0.66, 0.27, 0.16), (0.30, 0.22, 0.18), 30.0, 0.0),
    ("container_blue", (0.16, 0.36, 0.58), (0.30, 0.40, 0.55), 34.0, 0.0),
    ("vending_red", (0.80, 0.10, 0.12), (0.55, 0.30, 0.30), 70.0, 0.0),
    ("white_panel", (0.90, 0.91, 0.93), (0.60, 0.62, 0.66), 60.0, 0.0),
    ("glass", (0.42, 0.66, 0.78), (0.85, 0.95, 1.00), 120.0, 0.10),
    ("foliage", (0.24, 0.62, 0.22), (0.30, 0.50, 0.25), 20.0, 0.0),
    ("solar_cell", (0.10, 0.20, 0.52), (0.50, 0.62, 0.88), 90.0, 0.0),
    ("glow_cyan", (0.25, 0.92, 1.00), (0.80, 0.95, 1.00), 120.0, 0.95),
    ("glow_warm", (1.00, 0.74, 0.34), (1.00, 0.90, 0.65), 80.0, 0.90),
    ("glow_magenta", (1.00, 0.22, 0.72), (1.00, 0.65, 0.88), 100.0, 0.92),
    ("glow_green", (0.55, 1.00, 0.35), (0.80, 1.00, 0.70), 80.0, 0.88),
    ("wood_dark", (0.30, 0.20, 0.13), (0.18, 0.14, 0.10), 16.0, 0.0),
    ("black", (0.10, 0.11, 0.13), (0.30, 0.30, 0.32), 40.0, 0.0),
    ("regolith", (0.56, 0.30, 0.19), (0.14, 0.10, 0.08), 8.0, 0.0),
)

(
    MAT_GUNMETAL,
    MAT_CONCRETE,
    MAT_STEEL,
    MAT_VERMILION,
    MAT_GRANITE,
    MAT_CONT_RED,
    MAT_CONT_BLUE,
    MAT_VENDING,
    MAT_WHITE,
    MAT_GLASS,
    MAT_FOLIAGE,
    MAT_SOLAR,
    MAT_GLOW_CYAN,
    MAT_GLOW_WARM,
    MAT_GLOW_MAGENTA,
    MAT_GLOW_GREEN,
    MAT_WOOD,
    MAT_BLACK,
    MAT_REGOLITH,
) = range(len(MATERIALS))

@dataclass
class MeshData:
    """Hard-surface 3D triangle mesh with per-vertex normals, sRGB colors, emissive mask, and material IDs."""

    vertices: np.ndarray  # (N, 3) float32
    faces: np.ndarray  # (M, 3) uint32
    normals: np.ndarray  # (N, 3) float32
    colors: np.ndarray  # (N, 3) float32 in [0, 1] sRGB
    emissive: np.ndarray  # (N,) float32 in [0, 1]
    material_ids: np.ndarray  # (M,) uint8
    part_count: int
    preset: str
    seed: int
    dimensions_m: tuple[float, float, float]

    @property
    def vertex_count(self) -> int:
        return int(self.vertices.shape[0])

    @property
    def face_count(self) -> int:
        return int(self.faces.shape[0])


def _rot_matrix(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    mx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    my = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    mz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    return mz @ my @ mx


def _basis_from_axis(axis: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    a = np.asarray(axis, dtype=np.float64)
    norm = float(np.linalg.norm(a))
    if norm < 1e-9:
        return (
            np.array([1.0, 0.0, 0.0]),
            np.array([0.0, 1.0, 0.0]),
            np.array([0.0, 0.0, 1.0]),
        )
    y_dir = a / norm
    up = np.array([0.0, 1.0, 0.0]) if abs(y_dir[1]) < 0.92 else np.array([1.0, 0.0, 0.0])
    x_dir = np.cross(up, y_dir)
    x_dir /= max(float(np.linalg.norm(x_dir)), 1e-9)
    z_dir = np.cross(x_dir, y_dir)
    z_dir /= max(float(np.linalg.norm(z_dir)), 1e-9)
    return x_dir, y_dir, z_dir


def _compute_smooth_normals(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    acc = np.zeros_like(verts, dtype=np.float64)
    np.add.at(acc, faces[:, 0], fn)
    np.add.at(acc, faces[:, 1], fn)
    np.add.at(acc, faces[:, 2], fn)
    lens = np.linalg.norm(acc, axis=1, keepdims=True)
    lens = np.where(lens < 1e-9, 1.0, lens)
    return (acc / lens).astype(np.float32)


def _split_flat(
    verts: np.ndarray,
    faces: np.ndarray,
    colors: np.ndarray,
    emissive: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Split vertices per triangle for razor-sharp hard-surface flat normals."""
    fv = verts[faces]  # (M, 3, 3)
    fn = np.cross(fv[:, 1] - fv[:, 0], fv[:, 2] - fv[:, 0])
    lens = np.linalg.norm(fn, axis=1, keepdims=True)
    lens = np.where(lens < 1e-9, 1.0, lens)
    fn = fn / lens
    m = faces.shape[0]
    out_v = fv.reshape(-1, 3).astype(np.float32)
    out_n = np.repeat(fn, 3, axis=0).astype(np.float32)
    out_c = colors[faces].reshape(-1, 3).astype(np.float32)
    out_e = emissive[faces].reshape(-1).astype(np.float32)
    out_f = np.arange(m * 3, dtype=np.uint32).reshape(m, 3)
    return out_v, out_f, out_n, out_c, out_e


class MeshBuilder:
    """Accumulates procedural hard-surface 3D parts into a unified MeshData."""

    def __init__(self) -> None:
        self._verts: list[np.ndarray] = []
        self._faces: list[np.ndarray] = []
        self._normals: list[np.ndarray] = []
        self._colors: list[np.ndarray] = []
        self._emissive: list[np.ndarray] = []
        self._mat_ids: list[np.ndarray] = []
        self._v_offset = 0
        self.part_count = 0

    def add_raw(
        self,
        verts: np.ndarray,
        faces: np.ndarray,
        color: tuple[float, float, float] | np.ndarray,
        mat_id: int,
        *,
        smooth: bool = False,
        emissive: float | np.ndarray = 0.0,
        orient_center: np.ndarray | None = None,
    ) -> None:
        if len(faces) == 0 or len(verts) == 0:
            return
        v = np.asarray(verts, dtype=np.float64)
        f = np.asarray(faces, dtype=np.uint32).copy()

        # Optional outward winding guarantee relative to a reference center
        if orient_center is not None:
            c = np.asarray(orient_center, dtype=np.float64)
            v0, v1, v2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            fn = np.cross(v1 - v0, v2 - v0)
            tri_c = (v0 + v1 + v2) / 3.0
            dot = np.sum(fn * (tri_c - c), axis=1)
            flip = dot < 0.0
            if np.any(flip):
                f[flip, 1], f[flip, 2] = f[flip, 2].copy(), f[flip, 1].copy()

        n_verts = v.shape[0]
        if isinstance(color, np.ndarray) and color.ndim == 2:
            col = np.clip(color.astype(np.float32), 0.0, 1.0)
        else:
            col = np.tile(np.asarray(color, dtype=np.float32), (n_verts, 1))

        if isinstance(emissive, np.ndarray):
            em = np.clip(emissive.astype(np.float32), 0.0, 1.0)
        else:
            em = np.full(n_verts, float(emissive), dtype=np.float32)

        if smooth:
            out_v = v.astype(np.float32)
            out_f = f
            out_n = _compute_smooth_normals(v, f)
            out_c = col
            out_e = em
        else:
            out_v, out_f, out_n, out_c, out_e = _split_flat(v, f, col, em)

        self._verts.append(out_v)
        self._faces.append(out_f + np.uint32(self._v_offset))
        self._normals.append(out_n)
        self._colors.append(out_c)
        self._emissive.append(out_e)
        self._mat_ids.append(np.full(out_f.shape[0], mat_id, dtype=np.uint8))
        self._v_offset += out_v.shape[0]
        self.part_count += 1

    def add_box(
        self,
        center: tuple[float, float, float] | np.ndarray,
        size: tuple[float, float, float],
        mat_id: int,
        color: tuple[float, float, float] | None = None,
        *,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        emissive: float | None = None,
        subdiv: tuple[int, int, int] = (1, 1, 1),
    ) -> None:
        sx, sy, sz = size
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        nx, ny, nz = max(1, subdiv[0]), max(1, subdiv[1]), max(1, subdiv[2])

        verts_list: list[np.ndarray] = []
        faces_list: list[np.ndarray] = []
        offset = 0

        def add_quad_grid(
            origin: np.ndarray,
            u_vec: np.ndarray,
            v_vec: np.ndarray,
            nu: int,
            nv: int,
        ) -> None:
            nonlocal offset
            us = np.linspace(0.0, 1.0, nu + 1)
            vs = np.linspace(0.0, 1.0, nv + 1)
            uu, vv = np.meshgrid(us, vs, indexing="ij")
            pts = (
                origin[None, :]
                + uu.ravel()[:, None] * u_vec[None, :]
                + vv.ravel()[:, None] * v_vec[None, :]
            )
            verts_list.append(pts)
            fs = []
            for i in range(nu):
                for j in range(nv):
                    a = offset + i * (nv + 1) + j
                    b = a + (nv + 1)
                    c = b + 1
                    d = a + 1
                    fs.append([a, b, c])
                    fs.append([a, c, d])
            faces_list.append(np.asarray(fs, dtype=np.uint32))
            offset += pts.shape[0]

        # 6 faces
        add_quad_grid(np.array([-hx, -hy, hz]), np.array([sx, 0, 0]), np.array([0, sy, 0]), nx, ny)
        add_quad_grid(np.array([hx, -hy, -hz]), np.array([-sx, 0, 0]), np.array([0, sy, 0]), nx, ny)
        add_quad_grid(np.array([hx, -hy, hz]), np.array([0, 0, -sz]), np.array([0, sy, 0]), nz, ny)
        add_quad_grid(np.array([-hx, -hy, -hz]), np.array([0, 0, sz]), np.array([0, sy, 0]), nz, ny)
        add_quad_grid(np.array([-hx, hy, hz]), np.array([sx, 0, 0]), np.array([0, 0, -sz]), nx, nz)
        add_quad_grid(np.array([-hx, -hy, -hz]), np.array([sx, 0, 0]), np.array([0, 0, sz]), nx, nz)

        v = np.vstack(verts_list)
        f = np.vstack(faces_list)
        if rot != (0.0, 0.0, 0.0):
            v = v @ _rot_matrix(*rot).T
        c_arr = np.asarray(center, dtype=np.float64)
        v = v + c_arr
        col = color if color is not None else MATERIALS[mat_id][1]
        em = emissive if emissive is not None else MATERIALS[mat_id][4]
        self.add_raw(v, f, col, mat_id, smooth=False, emissive=em, orient_center=c_arr)

    def add_frustum(
        self,
        p0: tuple[float, float, float] | np.ndarray,
        p1: tuple[float, float, float] | np.ndarray,
        r0: float,
        r1: float,
        segs: int,
        mat_id: int,
        color: tuple[float, float, float] | None = None,
        *,
        cap0: bool = True,
        cap1: bool = True,
        smooth: bool = True,
        emissive: float | None = None,
        rings: int = 1,
    ) -> None:
        a = np.asarray(p0, dtype=np.float64)
        b = np.asarray(p1, dtype=np.float64)
        axis = b - a
        length = float(np.linalg.norm(axis))
        if length < 1e-6:
            return
        x_dir, y_dir, z_dir = _basis_from_axis(axis)
        segs = max(5, int(segs))
        rings = max(1, int(rings))
        angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        ca, sa = np.cos(angles), np.sin(angles)

        ring_pts = []
        for k in range(rings + 1):
            t = k / rings
            pos = a + axis * t
            rad = r0 * (1.0 - t) + r1 * t
            pts = pos[None, :] + rad * (ca[:, None] * x_dir[None, :] + sa[:, None] * z_dir[None, :])
            ring_pts.append(pts)
        verts = np.vstack(ring_pts)
        faces = []
        for k in range(rings):
            base = k * segs
            nxt = (k + 1) * segs
            for i in range(segs):
                ni = (i + 1) % segs
                faces.append([base + i, base + ni, nxt + ni])
                faces.append([base + i, nxt + ni, nxt + i])

        col = color if color is not None else MATERIALS[mat_id][1]
        em = emissive if emissive is not None else MATERIALS[mat_id][4]
        mid = 0.5 * (a + b)
        self.add_raw(verts, np.asarray(faces, dtype=np.uint32), col, mat_id, smooth=smooth, emissive=em, orient_center=mid)

        # Flat caps for crisp cylinder ends
        if cap0 and r0 > 1e-5:
            cv = np.vstack([a[None, :], ring_pts[0]])
            cf = [[0, 1 + (i + 1) % segs, 1 + i] for i in range(segs)]
            self.add_raw(cv, np.asarray(cf, dtype=np.uint32), col, mat_id, smooth=False, emissive=em, orient_center=mid)
        if cap1 and r1 > 1e-5:
            cv = np.vstack([b[None, :], ring_pts[-1]])
            cf = [[0, 1 + i, 1 + (i + 1) % segs] for i in range(segs)]
            self.add_raw(cv, np.asarray(cf, dtype=np.uint32), col, mat_id, smooth=False, emissive=em, orient_center=mid)

    def add_lathe(
        self,
        profile_ry: list[tuple[float, float]],
        segs: int,
        mat_id: int,
        color: tuple[float, float, float] | None = None,
        *,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        smooth: bool = True,
        emissive: float | None = None,
        phi_start: float = 0.0,
        phi_end: float = 2.0 * math.pi,
        cap_bottom: bool = False,
        cap_top: bool = False,
    ) -> None:
        """Surface of revolution around local Y axis from (radius, y) profile points."""
        segs = max(6, int(segs))
        full = abs((phi_end - phi_start) - 2.0 * math.pi) < 1e-4
        angles = np.linspace(phi_start, phi_end, segs, endpoint=not full)
        n_ang = len(angles)
        ca, sa = np.cos(angles), np.sin(angles)

        rings = []
        for r, y in profile_ry:
            pts = np.stack([r * ca, np.full(n_ang, y), r * sa], axis=1)
            rings.append(pts)
        verts = np.vstack(rings)
        faces = []
        n_rings = len(profile_ry)
        step_limit = n_ang if full else n_ang - 1
        for k in range(n_rings - 1):
            b0 = k * n_ang
            b1 = (k + 1) * n_ang
            for i in range(step_limit):
                ni = (i + 1) % n_ang
                faces.append([b0 + i, b0 + ni, b1 + ni])
                faces.append([b0 + i, b1 + ni, b1 + i])

        rm = _rot_matrix(*rot)
        c_arr = np.asarray(center, dtype=np.float64)
        verts_w = verts @ rm.T + c_arr
        y_mid = 0.5 * (profile_ry[0][1] + profile_ry[-1][1])
        ref_center = np.array([0.0, y_mid, 0.0]) @ rm.T + c_arr

        col = color if color is not None else MATERIALS[mat_id][1]
        em = emissive if emissive is not None else MATERIALS[mat_id][4]
        self.add_raw(
            verts_w,
            np.asarray(faces, dtype=np.uint32),
            col,
            mat_id,
            smooth=smooth,
            emissive=em,
            orient_center=ref_center if full else None,
        )

        if full and cap_bottom and profile_ry[0][0] > 1e-5:
            b_pt = np.array([[0.0, profile_ry[0][1], 0.0]]) @ rm.T + c_arr
            cv = np.vstack([b_pt, rings[0] @ rm.T + c_arr])
            cf = [[0, 1 + (i + 1) % n_ang, 1 + i] for i in range(n_ang)]
            self.add_raw(cv, np.asarray(cf, dtype=np.uint32), col, mat_id, smooth=False, emissive=em, orient_center=ref_center)
        if full and cap_top and profile_ry[-1][0] > 1e-5:
            t_pt = np.array([[0.0, profile_ry[-1][1], 0.0]]) @ rm.T + c_arr
            cv = np.vstack([t_pt, rings[-1] @ rm.T + c_arr])
            cf = [[0, 1 + i, 1 + (i + 1) % n_ang] for i in range(n_ang)]
            self.add_raw(cv, np.asarray(cf, dtype=np.uint32), col, mat_id, smooth=False, emissive=em, orient_center=ref_center)

    def add_torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        major_segs: int,
        minor_segs: int,
        mat_id: int,
        color: tuple[float, float, float] | None = None,
        *,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        smooth: bool = True,
        emissive: float | None = None,
    ) -> None:
        major_segs = max(12, int(major_segs))
        minor_segs = max(6, int(minor_segs))
        u = np.linspace(0.0, 2.0 * math.pi, major_segs, endpoint=False)
        v = np.linspace(0.0, 2.0 * math.pi, minor_segs, endpoint=False)
        uu, vv = np.meshgrid(u, v, indexing="ij")
        x = (major_r + minor_r * np.cos(vv)) * np.cos(uu)
        y = minor_r * np.sin(vv)
        z = (major_r + minor_r * np.cos(vv)) * np.sin(uu)
        verts = np.stack([x.ravel(), y.ravel(), z.ravel()], axis=1)
        faces = []
        for i in range(major_segs):
            ni = (i + 1) % major_segs
            for j in range(minor_segs):
                nj = (j + 1) % minor_segs
                a = i * minor_segs + j
                b = ni * minor_segs + j
                c = ni * minor_segs + nj
                d = i * minor_segs + nj
                faces.append([a, b, c])
                faces.append([a, c, d])
        rm = _rot_matrix(*rot)
        c_arr = np.asarray(center, dtype=np.float64)
        verts_w = verts @ rm.T + c_arr
        col = color if color is not None else MATERIALS[mat_id][1]
        em = emissive if emissive is not None else MATERIALS[mat_id][4]
        self.add_raw(verts_w, np.asarray(faces, dtype=np.uint32), col, mat_id, smooth=smooth, emissive=em)

    def add_sphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        lat_segs: int,
        lon_segs: int,
        mat_id: int,
        color: tuple[float, float, float] | None = None,
        *,
        smooth: bool = True,
        emissive: float | None = None,
        hemisphere: bool = False,
        scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        lat_segs = max(4, int(lat_segs))
        lon_segs = max(8, int(lon_segs))
        t_min = 0.0 if hemisphere else -0.5 * math.pi
        lats = np.linspace(t_min, 0.5 * math.pi, lat_segs + 1)
        profile = [(max(1e-4, radius * math.cos(a)), radius * math.sin(a)) for a in lats]
        # Build with optional ellipsoid scale
        angles = np.linspace(0.0, 2.0 * math.pi, lon_segs, endpoint=False)
        ca, sa = np.cos(angles), np.sin(angles)
        rings = [
            np.stack([r * ca * scale_xyz[0], np.full(lon_segs, y * scale_xyz[1]), r * sa * scale_xyz[2]], axis=1)
            for r, y in profile
        ]
        verts = np.vstack(rings)
        faces = []
        for k in range(len(profile) - 1):
            b0, b1 = k * lon_segs, (k + 1) * lon_segs
            for i in range(lon_segs):
                ni = (i + 1) % lon_segs
                faces.append([b0 + i, b0 + ni, b1 + ni])
                faces.append([b0 + i, b1 + ni, b1 + i])
        c_arr = np.asarray(center, dtype=np.float64)
        verts_w = verts + c_arr
        col = color if color is not None else MATERIALS[mat_id][1]
        em = emissive if emissive is not None else MATERIALS[mat_id][4]
        self.add_raw(verts_w, np.asarray(faces, dtype=np.uint32), col, mat_id, smooth=smooth, emissive=em, orient_center=c_arr)

    def build(self, preset: str, seed: int, scale: float) -> MeshData:
        verts = np.vstack(self._verts).astype(np.float32)
        faces = np.vstack(self._faces).astype(np.uint32)
        normals = np.vstack(self._normals).astype(np.float32)
        colors = np.vstack(self._colors).astype(np.float32)
        emissive = np.concatenate(self._emissive).astype(np.float32)
        mat_ids = np.concatenate(self._mat_ids).astype(np.uint8)

        # Apply overall scale and ground-align so min Y = 0
        if abs(scale - 1.0) > 1e-6:
            verts = verts * np.float32(scale)
        min_v = verts.min(axis=0)
        max_v = verts.max(axis=0)
        # Center X and Z, sit bottom at Y = 0
        shift = np.array(
            [0.5 * (min_v[0] + max_v[0]), min_v[1], 0.5 * (min_v[2] + max_v[2])],
            dtype=np.float32,
        )
        verts = verts - shift
        dims = verts.max(axis=0) - verts.min(axis=0)
        return MeshData(
            vertices=verts,
            faces=faces,
            normals=normals,
            colors=colors,
            emissive=emissive,
            material_ids=mat_ids,
            part_count=self.part_count,
            preset=preset,
            seed=seed,
            dimensions_m=(float(dims[0]), float(dims[1]), float(dims[2])),
        )




# ---------------------------------------------------------------------------
# 6 Modular Urban, Architectural & Sci-Fi Prop Builders
# ---------------------------------------------------------------------------

Color = tuple[float, float, float]


def _seg(detail: float, base: int, lo: int = 6) -> int:
    return max(lo, int(round(base * detail)))


def _beam(
    b: MeshBuilder,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    mat_id: int,
    color: Color | None = None,
    segs: int = 8,
) -> None:
    b.add_frustum(p0, p1, radius, radius, segs, mat_id, color, smooth=False)


def _bottle(b: MeshBuilder, x: float, y: float, z: float, color: Color, h: float = 0.16) -> None:
    b.add_frustum((x, y, z), (x, y + h * 0.72, z), 0.032, 0.032, 8, MAT_GLASS, color, smooth=True)
    b.add_frustum((x, y + h * 0.72, z), (x, y + h, z), 0.013, 0.013, 6, MAT_GLASS, color, smooth=True)


def _build_cyber_streetlight(b: MeshBuilder, rng: np.random.Generator, span: float, detail: float) -> None:
    s = _seg(detail, 16, 8)
    accent_cyan = rng.random() < 0.85
    glow_mat = MAT_GLOW_CYAN if accent_cyan else MAT_GLOW_MAGENTA
    pole_h = 6.2
    # Base plinth & pole
    b.add_lathe([(0.34, 0.0), (0.34, 0.10), (0.28, 0.16), (0.22, 0.55), (0.17, 0.62)], s, MAT_GUNMETAL, cap_bottom=True)
    b.add_frustum((0.0, 0.55, 0.0), (0.0, pole_h, 0.0), 0.13, 0.085, s, MAT_GUNMETAL)
    for yy in (1.6, 3.4):
        b.add_frustum((0.0, yy, 0.0), (0.0, yy + 0.08, 0.0), 0.15, 0.15, s, MAT_STEEL, smooth=False)
    # Glowing vertical accent strip on the pole
    b.add_box((0.0, 3.1, 0.115), (0.035, 3.6, 0.02), glow_mat)
    # Junction / control box on the pole
    b.add_box((0.0, 1.15, -0.20), (0.36, 0.62, 0.26), MAT_GUNMETAL)
    b.add_box((0.0, 1.15, -0.335), (0.28, 0.50, 0.02), MAT_BLACK)
    b.add_box((0.08, 1.32, -0.35), (0.05, 0.05, 0.01), MAT_GLOW_GREEN)
    # Cantilever arm sweeping out to +X
    arm_len = 2.3 * span
    b.add_frustum((0.0, pole_h - 0.05, 0.0), (0.55, pole_h + 0.55, 0.0), 0.08, 0.07, s, MAT_GUNMETAL)
    b.add_frustum((0.55, pole_h + 0.55, 0.0), (arm_len, pole_h + 0.62, 0.0), 0.07, 0.055, s, MAT_GUNMETAL)
    _beam(b, (0.0, pole_h - 0.9, 0.0), (0.75, pole_h + 0.5, 0.0), 0.03, MAT_GUNMETAL, segs=6)
    # Lamp head with glowing LED underside
    hx = arm_len + 0.25
    hy = pole_h + 0.58
    b.add_box((hx, hy + 0.04, 0.0), (1.05, 0.16, 0.46), MAT_GUNMETAL)
    b.add_box((hx, hy - 0.08, 0.0), (0.92, 0.09, 0.38), glow_mat, emissive=0.95)
    b.add_box((hx, hy - 0.13, 0.0), (0.80, 0.02, 0.30), MAT_WHITE, (0.92, 0.99, 1.0), emissive=1.0)
    b.add_box((hx - 0.55, hy - 0.02, 0.0), (0.18, 0.10, 0.16), MAT_GUNMETAL)
    # Holographic signage bracket & panel
    sx = 1.35 * span
    b.add_box((sx, pole_h + 0.50, 0.0), (0.06, 0.22, 0.06), MAT_STEEL)
    sign_col: Color = (0.20, 0.85, 1.0) if accent_cyan else (1.0, 0.25, 0.75)
    b.add_box((sx, pole_h - 0.25, 0.0), (0.86, 1.30, 0.05), glow_mat, sign_col, emissive=0.80)
    b.add_box((sx, pole_h + 0.42, 0.0), (0.92, 0.06, 0.08), MAT_GUNMETAL)
    b.add_box((sx, pole_h - 0.92, 0.0), (0.92, 0.06, 0.08), MAT_GUNMETAL)
    # Hologram glyph bars on the sign face
    for k in range(3):
        yy = pole_h - 0.02 - k * 0.30
        b.add_box((sx, yy, 0.032), (0.58 - 0.12 * k, 0.07, 0.012), MAT_WHITE, (0.85, 1.0, 1.0), emissive=1.0)
        b.add_box((sx, yy, -0.032), (0.58 - 0.12 * k, 0.07, 0.012), MAT_WHITE, (0.85, 1.0, 1.0), emissive=1.0)


_DRINK_COLORS: tuple[Color, ...] = (
    (0.95, 0.30, 0.25),
    (0.30, 0.65, 0.95),
    (0.95, 0.80, 0.25),
    (0.35, 0.85, 0.45),
    (0.95, 0.55, 0.80),
    (0.90, 0.90, 0.92),
)


def _build_vending_kiosk(b: MeshBuilder, rng: np.random.Generator, span: float, detail: float) -> None:
    body_col: Color = (0.82, 0.10, 0.12) if rng.random() < 0.6 else (0.10, 0.42, 0.78)
    # Kiosk floor slab
    b.add_box((0.15, 0.04, 0.0), (3.6, 0.08, 2.2), MAT_CONCRETE)
    # Vending machine body
    mw, mh, md = 1.15, 1.85, 0.78
    mx = -0.62
    b.add_box((mx, 0.08 + mh / 2, -0.35), (mw, mh, md), MAT_VENDING, body_col)
    b.add_box((mx, 0.08 + mh + 0.04, -0.35), (mw + 0.06, 0.08, md + 0.06), MAT_WHITE)
    front_z = -0.35 + md / 2
    # Illuminated display window with rows of drinks
    win_w, win_h = mw * 0.62, mh * 0.56
    win_cx = mx - mw * 0.16
    win_cy = 0.08 + mh * 0.62
    b.add_box((win_cx, win_cy, front_z + 0.005), (win_w + 0.05, win_h + 0.05, 0.02), MAT_WHITE)
    b.add_box((win_cx, win_cy, front_z + 0.012), (win_w, win_h, 0.015), MAT_WHITE, (0.98, 0.98, 0.95), emissive=0.55)
    rows = 3
    cols = 4
    for r in range(rows):
        yy = win_cy - win_h / 2 + 0.06 + r * (win_h / rows)
        b.add_box((win_cx, yy - 0.01, front_z + 0.03), (win_w - 0.04, 0.015, 0.03), MAT_STEEL)
        for c in range(cols):
            xx = win_cx - win_w / 2 + (c + 0.5) * win_w / cols
            col = _DRINK_COLORS[int(rng.integers(0, len(_DRINK_COLORS)))]
            _bottle(b, xx, yy, front_z + 0.03, col)
    # Selection button column
    bx = mx + mw * 0.33
    for r in range(5):
        yy = 0.08 + mh * 0.40 + r * 0.17
        b.add_box((bx, yy, front_z + 0.012), (0.16, 0.09, 0.02), MAT_GLOW_WARM if r % 2 == 0 else MAT_GLOW_CYAN)
    # Retrieval flap
    b.add_box((mx - 0.05, 0.08 + 0.30, front_z + 0.012), (0.70, 0.26, 0.02), MAT_BLACK)
    # Second machine beside it (slimmer)
    mx2 = 0.62
    b.add_box((mx2, 0.08 + mh * 0.47, -0.38), (0.95, mh * 0.94, 0.72), MAT_WHITE)
    fz2 = -0.38 + 0.36
    b.add_box((mx2, 0.08 + mh * 0.58, fz2 + 0.01), (0.78, mh * 0.52, 0.015), MAT_GLOW_CYAN, (0.55, 0.92, 1.0), emissive=0.75)
    for r in range(3):
        for c in range(4):
            xx = mx2 - 0.30 + c * 0.20
            yy = 0.08 + mh * 0.40 + r * 0.17
            col = _DRINK_COLORS[int(rng.integers(0, len(_DRINK_COLORS)))]
            _bottle(b, xx, yy, fz2 + 0.025, col, h=0.13)
    b.add_box((mx2, 0.08 + 0.28, fz2 + 0.01), (0.55, 0.22, 0.02), MAT_BLACK)
    # Kiosk posts and roof
    roof_y = 2.55
    for px, pz in ((-1.55, 0.95), (1.85, 0.95), (-1.55, -0.95), (1.85, -0.95)):
        b.add_box((px, 0.08 + roof_y / 2, pz), (0.10, roof_y, 0.10), MAT_GUNMETAL)
    b.add_box((0.15, roof_y + 0.14, 0.0), (3.75, 0.12, 2.35), MAT_GUNMETAL)
    # Illuminated sign band on the roof fascia
    b.add_box((0.15, roof_y + 0.30, 0.0), (3.4, 0.26, 2.0), MAT_GUNMETAL, (0.16, 0.18, 0.22))
    for sz in (-1.0, 1.0):
        b.add_box((0.15, roof_y + 0.30, sz * 1.01), (3.1, 0.20, 0.02), MAT_VENDING, body_col, emissive=0.55)
        b.add_box((0.15, roof_y + 0.30, sz * 1.025), (2.4, 0.09, 0.012), MAT_WHITE, (1.0, 0.97, 0.90), emissive=0.95)
    # Striped awning sloping forward
    n_stripes = 9
    aw = 3.7 / n_stripes
    for k in range(n_stripes):
        xx = 0.15 - 1.85 + (k + 0.5) * aw
        col = (0.92, 0.16, 0.18) if k % 2 == 0 else (0.95, 0.95, 0.93)
        b.add_box((xx, roof_y - 0.10, 1.32), (aw, 0.03, 0.62), MAT_WHITE, col, rot=(-0.42, 0.0, 0.0))
        b.add_box((xx, roof_y - 0.26, 1.60), (aw, 0.10, 0.02), MAT_WHITE, col)
    # Bench / counter
    b.add_box((1.35, 0.50, 0.55), (0.70, 0.06, 0.45), MAT_WOOD)
    for lx in (1.08, 1.62):
        b.add_box((lx, 0.28, 0.55), (0.05, 0.42, 0.40), MAT_GUNMETAL)


def _build_shipping_container(b: MeshBuilder, rng: np.random.Generator, span: float, detail: float) -> None:
    length, height, width = 6.058, 2.591, 2.438
    palette = (MAT_CONT_RED, MAT_CONT_BLUE, MAT_STEEL)
    mat = palette[int(rng.integers(0, 3))]
    base_col = MATERIALS[mat][1]
    if mat == MAT_STEEL:
        base_col = (0.30, 0.50, 0.36)
    cy = height / 2
    # Main body (slightly inset so ribs & castings stand proud)
    b.add_box((0.0, cy, 0.0), (length - 0.16, height - 0.12, width - 0.12), mat, base_col)
    rib_col = tuple(min(1.0, c * 1.12) for c in base_col)
    shade_col = tuple(c * 0.78 for c in base_col)
    n_ribs = _seg(detail, 22, 10)
    xs = np.linspace(-length / 2 + 0.25, length / 2 - 0.25, n_ribs)
    for x in xs:
        for sz in (-1.0, 1.0):
            b.add_box((float(x), cy, sz * (width / 2 - 0.035)), (0.10, height - 0.30, 0.07), mat, rib_col)
    n_roof = _seg(detail, 20, 8)
    for x in np.linspace(-length / 2 + 0.3, length / 2 - 0.3, n_roof):
        b.add_box((float(x), height - 0.035, 0.0), (0.11, 0.07, width - 0.30), mat, shade_col)
    # Top & bottom side rails
    for sy in (0.07, height - 0.07):
        for sz in (-1.0, 1.0):
            b.add_box((0.0, sy, sz * (width / 2 - 0.04)), (length - 0.1, 0.14, 0.08), mat, shade_col)
    # 8 corner castings with lifting holes
    for sx in (-1.0, 1.0):
        for sy in (0.0, 1.0):
            for sz in (-1.0, 1.0):
                cxx = sx * (length / 2 - 0.089)
                cyy = 0.059 + sy * (height - 0.118)
                czz = sz * (width / 2 - 0.081)
                b.add_box((cxx, cyy, czz), (0.178, 0.118, 0.162), MAT_GUNMETAL, (0.36, 0.36, 0.38))
                b.add_box((cxx + sx * 0.09, cyy, czz), (0.01, 0.05, 0.08), MAT_BLACK)
    # Door end (+X): two door leaves, lock bars, hinges
    dx = length / 2 - 0.03
    for sz in (-1.0, 1.0):
        b.add_box((dx, cy, sz * width / 4), (0.05, height - 0.30, width / 2 - 0.16), mat, rib_col)
        for k in range(3):
            zz = sz * (0.22 + k * 0.34)
            b.add_frustum((dx + 0.05, 0.10, zz), (dx + 0.05, height - 0.10, zz), 0.022, 0.022, 8, MAT_STEEL, smooth=False)
            for yy in (0.32, height - 0.32):
                b.add_box((dx + 0.07, yy, zz), (0.05, 0.10, 0.08), MAT_GUNMETAL)
            b.add_box((dx + 0.08, 1.15 + 0.1 * k, zz + 0.06), (0.03, 0.04, 0.26), MAT_STEEL)
        for yy in (0.45, cy, height - 0.45):
            b.add_box((dx + 0.03, yy, sz * (width / 2 - 0.12)), (0.06, 0.10, 0.18), MAT_GUNMETAL)
    # Back end corrugation
    bx = -length / 2 + 0.03
    for z in np.linspace(-width / 2 + 0.22, width / 2 - 0.22, 9):
        b.add_box((bx, cy, float(z)), (0.06, height - 0.30, 0.10), mat, rib_col)


def _stone_lantern(b: MeshBuilder, x: float, z: float, h: float, detail: float) -> None:
    s = _seg(detail, 8, 6)
    y = 0.0
    b.add_lathe([(0.34 * h / 2.2, 0.0), (0.34 * h / 2.2, 0.10 * h), (0.20 * h / 2.2, 0.14 * h)], s, MAT_GRANITE, smooth=False, cap_bottom=True)
    y = 0.14 * h
    b.add_frustum((x, y, z), (x, y + 0.36 * h, z), 0.075 * h, 0.07 * h, s, MAT_GRANITE, smooth=False)
    y += 0.36 * h
    b.add_lathe([(0.10 * h, 0.0), (0.24 * h, 0.05 * h), (0.24 * h, 0.09 * h)], s, MAT_GRANITE, center=(x, y, z), smooth=False)
    y += 0.09 * h
    # Fire box (hibukuro) with glowing paper core and stone corner posts
    box_h = 0.20 * h
    b.add_box((x, y + box_h / 2, z), (0.24 * h, box_h, 0.24 * h), MAT_GLOW_WARM, (1.0, 0.80, 0.42), emissive=0.95)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.add_box((x + sx * 0.12 * h, y + box_h / 2, z + sz * 0.12 * h), (0.05 * h, box_h, 0.05 * h), MAT_GRANITE)
    for sz in (-1.0, 1.0):
        b.add_box((x, y + box_h / 2, z + sz * 0.125 * h), (0.16 * h, 0.03 * h, 0.012 * h), MAT_GRANITE)
        b.add_box((x + sz * 0.125 * h, y + box_h / 2, z), (0.012 * h, 0.03 * h, 0.16 * h), MAT_GRANITE)
    y += box_h
    # Roof (kasa) with upturned eaves and jewel finial
    b.add_lathe(
        [(0.30 * h, 0.0), (0.31 * h, 0.03 * h), (0.22 * h, 0.07 * h), (0.10 * h, 0.13 * h), (0.05 * h, 0.15 * h)],
        s * 1 if s >= 8 else s,
        MAT_GRANITE,
        center=(x, y, z),
        smooth=False,
        cap_top=True,
    )
    y += 0.15 * h
    b.add_sphere((x, y + 0.04 * h, z), 0.05 * h, 5, 8, MAT_GRANITE, smooth=False)


def _build_torii_lantern(b: MeshBuilder, rng: np.random.Generator, span: float, detail: float) -> None:
    s = _seg(detail, 16, 10)
    half_w = 2.1 * span
    col_h = 4.2
    red: Color = (0.86, 0.24, 0.10)
    black: Color = (0.08, 0.08, 0.09)
    for sx in (-1.0, 1.0):
        x = sx * half_w
        b.add_frustum((x, 0.0, 0.0), (x, 0.45, 0.0), 0.30, 0.29, s, MAT_BLACK, black)  # kamebara base
        b.add_frustum((x, 0.45, 0.0), (x, col_h, 0.0), 0.22, 0.19, s, MAT_VERMILION, red)
    # Nuki (lower tie beam) protruding past the pillars
    nuki_y = 3.05
    b.add_box((0.0, nuki_y, 0.0), (2 * half_w + 0.9, 0.26, 0.20), MAT_VERMILION, red)
    # Gakuzuka central strut with plaque
    b.add_box((0.0, (nuki_y + 3.85) / 2 + 0.1, 0.0), (0.22, 3.85 - nuki_y, 0.16), MAT_VERMILION, red)
    b.add_box((0.0, nuki_y + 0.45, 0.11), (0.36, 0.50, 0.04), MAT_BLACK, black)
    b.add_box((0.0, nuki_y + 0.45, 0.135), (0.26, 0.40, 0.01), MAT_GLOW_WARM, (0.95, 0.82, 0.45), emissive=0.35)
    # Shimaki + kasagi top lintels; kasagi ends curve upward
    top_y = 4.0
    lint_half = half_w + 0.75
    b.add_box((0.0, top_y, 0.0), (2 * lint_half - 0.3, 0.22, 0.30), MAT_VERMILION, red)
    n_seg = 12
    xs = np.linspace(-lint_half, lint_half, n_seg + 1)
    for i in range(n_seg):
        x0, x1 = float(xs[i]), float(xs[i + 1])
        xm = 0.5 * (x0 + x1)
        t = abs(xm) / lint_half
        lift = 0.22 * max(0.0, t - 0.55) ** 2 / 0.45**2
        slope = math.copysign(0.9 * max(0.0, t - 0.55), xm)
        b.add_box((xm, top_y + 0.24 + lift, 0.0), ((x1 - x0) * 1.02, 0.24, 0.40), MAT_BLACK, (0.12, 0.10, 0.10), rot=(0.0, 0.0, slope))
    # Stone lanterns flanking the gate
    lat_x = half_w + 1.55
    for sx in (-1.0, 1.0):
        _stone_lantern(b, sx * lat_x, 0.35, 2.3, detail)
    # Stone approach path slabs
    for k in range(3):
        b.add_box((0.0, 0.03, 0.9 + k * 0.75), (1.4, 0.06, 0.6), MAT_GRANITE)


def _pv_panel(b: MeshBuilder, center: tuple[float, float, float], size: tuple[float, float], tilt: float, detail: float) -> None:
    w, d = size
    cx, cy, cz = center
    b.add_box(center, (w, 0.06, d), MAT_STEEL, (0.75, 0.77, 0.80), rot=(tilt, 0.0, 0.0))
    nx = _seg(detail, 6, 3)
    nz = _seg(detail, 4, 2)
    ct, st = math.cos(tilt), math.sin(tilt)
    for i in range(nx):
        for j in range(nz):
            lx = -w / 2 + (i + 0.5) * w / nx
            lz = -d / 2 + (j + 0.5) * d / nz
            # local offset rotated about X by tilt
            oy = -lz * st + 0.035 * ct
            oz = lz * ct + 0.035 * st
            b.add_box((cx + lx, cy + oy, cz + oz), (w / nx * 0.90, 0.012, d / nz * 0.88), MAT_SOLAR, rot=(tilt, 0.0, 0.0))


def _build_mars_solar_tower(b: MeshBuilder, rng: np.random.Generator, span: float, detail: float) -> None:
    s = _seg(detail, 18, 10)
    # Regolith pad and foundation
    b.add_lathe([(2.3, 0.0), (2.2, 0.10), (1.6, 0.16)], s * 2, MAT_REGOLITH, smooth=False, cap_bottom=True)
    b.add_lathe([(0.95, 0.10), (0.95, 0.40), (0.70, 0.50)], s, MAT_WHITE, smooth=False)
    # Lattice mast: 4 legs + cross braces
    mast_top = 6.4
    leg_r = 0.42
    legs = [(leg_r * math.cos(a), leg_r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 4, endpoint=False) + math.pi / 4]
    for lx, lz in legs:
        _beam(b, (lx * 1.3, 0.45, lz * 1.3), (lx * 0.7, mast_top, lz * 0.7), 0.045, MAT_WHITE, segs=6)
    n_br = _seg(detail, 6, 3)
    for k in range(n_br):
        y0 = 0.45 + (mast_top - 0.45) * k / n_br
        y1 = 0.45 + (mast_top - 0.45) * (k + 1) / n_br
        f0 = 1.3 - 0.6 * k / n_br
        f1 = 1.3 - 0.6 * (k + 1) / n_br
        for i in range(4):
            ax, az = legs[i]
            bx_, bz_ = legs[(i + 1) % 4]
            _beam(b, (ax * f0, y0, az * f0), (bx_ * f1, y1, bz_ * f1), 0.022, MAT_GUNMETAL, segs=5)
            _beam(b, (ax * f0, y0, az * f0), (bx_ * f0, y0, bz_ * f0), 0.022, MAT_GUNMETAL, segs=5)
    b.add_frustum((0.0, 0.45, 0.0), (0.0, mast_top, 0.0), 0.16, 0.12, s, MAT_GUNMETAL)
    # Equipment module at base
    b.add_box((1.25, 0.62, 0.9), (0.9, 0.9, 0.8), MAT_WHITE)
    b.add_box((1.25, 0.70, 1.31), (0.5, 0.3, 0.02), MAT_GLOW_CYAN)
    # Angled PV wings on a horizontal boom (large cobalt arrays)
    boom_y = 3.3
    wing_span = 2.6 * span
    b.add_frustum((-wing_span - 0.7, boom_y, 0.0), (wing_span + 0.7, boom_y, 0.0), 0.08, 0.08, 8, MAT_GUNMETAL)
    tilt = -0.62
    for sx in (-1.0, 1.0):
        _pv_panel(b, (sx * (wing_span / 2 + 0.62), boom_y + 0.55, 0.0), (wing_span, 2.0), tilt, detail)
        _beam(b, (sx * 0.35, boom_y - 1.1, 0.0), (sx * (wing_span * 0.7), boom_y + 0.35, 0.0), 0.035, MAT_GUNMETAL, segs=6)
    # Top platform
    b.add_frustum((0.0, mast_top, 0.0), (0.0, mast_top + 0.18, 0.0), 0.55, 0.55, 12, MAT_GUNMETAL, smooth=False)
    # Large solar-concentrator dish mounted on top, tilted up toward the sun
    dish_y = mast_top + 1.55
    tilt_d = 0.95  # rotation about X: dish axis points up and toward +Z
    prof = [(0.05 + 1.55 * t, 0.55 * t * t) for t in np.linspace(0.0, 1.0, 8)]
    b.add_lathe([(r, y - 0.05) for r, y in prof], s * 2, MAT_GUNMETAL, (0.40, 0.42, 0.46),
                center=(0.0, dish_y, 0.0), rot=(tilt_d, 0.0, 0.0), smooth=True)
    b.add_lathe(prof, s * 2, MAT_STEEL, (0.95, 0.93, 0.86), center=(0.0, dish_y, 0.0), emissive=0.22, rot=(tilt_d, 0.0, 0.0), smooth=True)
    b.add_lathe([(1.60, 0.50), (1.62, 0.58)], s * 2, MAT_WHITE, center=(0.0, dish_y, 0.0), rot=(tilt_d, 0.0, 0.0), smooth=False)
    axis = np.array([0.0, math.cos(tilt_d), math.sin(tilt_d)])
    base = np.array([0.0, dish_y, 0.0])
    for ang in (0.0, 2.094, 4.189):
        rim = base + _rot_matrix(tilt_d, 0.0, 0.0) @ np.array([1.5 * math.cos(ang), 0.52, 1.5 * math.sin(ang)])
        _beam(b, tuple(rim), tuple(base + axis * 1.55), 0.022, MAT_GUNMETAL, segs=5)
    b.add_sphere(tuple(base + axis * 1.55), 0.16, 6, 10, MAT_GLOW_WARM, emissive=0.9)
    _beam(b, (0.0, mast_top + 0.1, 0.0), (0.0, dish_y, 0.0), 0.09, MAT_WHITE, segs=8)
    # Comms relay mast with beacon rising behind the dish
    ant_base = dish_y + 0.2
    b.add_frustum((0.0, mast_top + 0.1, -0.45), (0.0, ant_base + 2.0, -0.45), 0.05, 0.025, 8, MAT_WHITE)
    b.add_lathe([(0.03, 0.0), (0.42, 0.10), (0.45, 0.14)], s, MAT_WHITE,
                center=(0.0, ant_base + 0.9, -0.45), rot=(1.25, 0.0, 0.0))
    b.add_sphere((0.0, ant_base + 2.12, -0.45), 0.15, 6, 10, MAT_GLOW_CYAN, emissive=1.0)
    b.add_torus((0.0, ant_base + 1.6, -0.45), 0.28, 0.025, 18, 6, MAT_GLOW_MAGENTA, emissive=0.8)


def _build_hydroponic_pod(b: MeshBuilder, rng: np.random.Generator, span: float, detail: float) -> None:
    s = _seg(detail, 28, 16)
    radius = 1.25
    half_len = 1.9 * span
    axis_y = radius + 0.55
    # Support cradles / legs
    for sx in (-1.0, 1.0):
        x = sx * half_len * 0.62
        b.add_box((x, 0.12, 0.0), (0.5, 0.24, 2.4), MAT_GUNMETAL)
        for sz in (-1.0, 1.0):
            b.add_box((x, 0.55, sz * 1.0), (0.30, 0.9, 0.22), MAT_GUNMETAL, rot=(sz * -0.35, 0.0, 0.0))
    # Horizontal cylinder along X: build via lathe rotated so local Y -> X
    rot_x = (0.0, 0.0, -math.pi / 2)
    # Opaque floor deck inside the tube
    b.add_box((0.0, axis_y - radius * 0.55, 0.0), (2 * half_len - 0.1, 0.08, radius * 1.55), MAT_STEEL, (0.55, 0.58, 0.62))
    # Tiered grow trays with plants and glowing grow lights
    tiers = 3
    for k in range(tiers):
        yy = axis_y - radius * 0.5 + k * 0.62
        tray_w = radius * 1.35 - k * 0.25
        for sz in (-1.0, 1.0):
            zz = sz * (tray_w / 2 + 0.05)
            b.add_box((0.0, yy, zz), (2 * half_len - 0.5, 0.08, 0.42), MAT_WHITE)
            b.add_box((0.0, yy + 0.05, zz), (2 * half_len - 0.6, 0.03, 0.36), MAT_WOOD, (0.20, 0.16, 0.10))
            n_plants = _seg(detail, 7, 4)
            for i in range(n_plants):
                px = -half_len + 0.45 + i * (2 * half_len - 0.9) / max(1, n_plants - 1)
                ph = 0.16 + 0.08 * float(rng.random())
                b.add_sphere((px, yy + 0.08 + ph * 0.6, zz), ph, 4, 7, MAT_FOLIAGE, scale_xyz=(1.0, 0.8, 1.0),
                             color=(0.20 + 0.15 * float(rng.random()), 0.55 + 0.2 * float(rng.random()), 0.18))
            # Grow-light strip above each tray (magenta/violet horticulture LEDs)
            if k < tiers:
                b.add_box((0.0, yy + 0.56, zz), (2 * half_len - 0.6, 0.035, 0.16), MAT_GLOW_MAGENTA)
    # Transparent-look shell: pale glass panels between structural ribs (ribs drawn as hoops & longerons)
    b.add_lathe([(radius, -half_len), (radius, half_len)], s, MAT_GLASS, (0.50, 0.74, 0.84),
                center=(0.0, axis_y, 0.0), rot=rot_x, smooth=True)
    n_hoops = _seg(detail, 7, 4)
    for x in np.linspace(-half_len, half_len, n_hoops + 2)[1:-1]:
        b.add_torus((float(x), axis_y, 0.0), radius + 0.02, 0.045, s, 6, MAT_WHITE, rot=(0.0, 0.0, math.pi / 2))
    for a in np.linspace(0.0, 2 * math.pi, 8, endpoint=False):
        yy = axis_y + (radius + 0.02) * math.sin(a)
        zz = (radius + 0.02) * math.cos(a)
        if math.sin(a) < -0.75:
            continue
        _beam(b, (-half_len, yy, zz), (half_len, yy, zz), 0.035, MAT_WHITE, segs=6)
    # End caps: domed pressure bulkheads with airlock door
    for sx in (-1.0, 1.0):
        x = sx * half_len
        b.add_lathe([(radius + 0.05, -0.08), (radius + 0.05, 0.08)], s, MAT_WHITE, center=(x, axis_y, 0.0), rot=rot_x, smooth=False)
        b.add_sphere((x, axis_y, 0.0), radius, 8, s, MAT_STEEL, (0.78, 0.80, 0.84), hemisphere=False, scale_xyz=(0.35, 1.0, 1.0))
    # Airlock door on +X end
    ex = half_len + radius * 0.35
    b.add_frustum((ex - 0.02, axis_y - 0.1, 0.0), (ex + 0.10, axis_y - 0.1, 0.0), 0.55, 0.55, s, MAT_WHITE, smooth=False)
    b.add_frustum((ex + 0.10, axis_y - 0.1, 0.0), (ex + 0.14, axis_y - 0.1, 0.0), 0.42, 0.42, s, MAT_GUNMETAL, smooth=False)
    b.add_torus((ex + 0.15, axis_y - 0.1, 0.0), 0.16, 0.025, 14, 6, MAT_GLOW_CYAN, rot=(0.0, 0.0, math.pi / 2), emissive=0.9)
    # Status light strip along the base
    b.add_box((0.0, axis_y - radius - 0.02, radius * 0.75), (2 * half_len - 0.3, 0.05, 0.05), MAT_GLOW_GREEN)


_BUILDERS = {
    "cyber-streetlight": _build_cyber_streetlight,
    "vending-kiosk": _build_vending_kiosk,
    "shipping-container": _build_shipping_container,
    "torii-lantern": _build_torii_lantern,
    "mars-solar-tower": _build_mars_solar_tower,
    "hydroponic-pod": _build_hydroponic_pod,
}


def _rgb_to_hsv(c: np.ndarray) -> np.ndarray:
    mx = c.max(axis=1)
    mn = c.min(axis=1)
    d = mx - mn
    h = np.zeros_like(mx)
    nz = d > 1e-8
    r, g, bch = c[:, 0], c[:, 1], c[:, 2]
    idx = nz & (mx == r)
    h[idx] = ((g[idx] - bch[idx]) / d[idx]) % 6.0
    idx = nz & (mx == g) & (mx != r)
    h[idx] = (bch[idx] - r[idx]) / d[idx] + 2.0
    idx = nz & (mx == bch) & (mx != r) & (mx != g)
    h[idx] = (r[idx] - g[idx]) / d[idx] + 4.0
    s = np.where(mx > 1e-8, d / np.maximum(mx, 1e-8), 0.0)
    return np.stack([h / 6.0, s, mx], axis=1)


def _hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    h = (hsv[:, 0] % 1.0) * 6.0
    s = hsv[:, 1]
    v = hsv[:, 2]
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    out = np.zeros_like(hsv)
    table = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
    for k, (cc0, cc1, cc2) in enumerate(table):
        m = i == k
        out[m, 0], out[m, 1], out[m, 2] = cc0[m], cc1[m], cc2[m]
    return out


def _apply_finish(mesh: MeshData, weathering: float, hue: float) -> None:
    """Apply seeded weathering (grime/rust tint on non-emissive surfaces) and emissive accent hue shift."""
    if weathering > 1e-4:
        rng = np.random.default_rng(mesh.seed * 7919 + 17)
        noise = rng.random(mesh.vertex_count).astype(np.float32)
        y = mesh.vertices[:, 1]
        low = 1.0 - np.clip(y / max(float(y.max()), 1e-6), 0.0, 1.0)
        amount = np.clip(weathering * (0.35 + 0.45 * noise + 0.35 * low), 0.0, 0.85) * (mesh.emissive < 0.3)
        grime = np.array([0.36, 0.27, 0.19], dtype=np.float32)
        mesh.colors = (mesh.colors * (1.0 - amount[:, None]) + grime[None, :] * amount[:, None]).astype(np.float32)
    if abs(hue) > 1e-4:
        mask = mesh.emissive > 0.3
        if np.any(mask):
            hsv = _rgb_to_hsv(mesh.colors[mask].astype(np.float64))
            hsv[:, 0] = hsv[:, 0] + hue
            mesh.colors[mask] = _hsv_to_rgb(hsv).astype(np.float32)


def generate_prop(
    preset: str = "vending-kiosk",
    *,
    seed: int = 42,
    scale: float = 1.0,
    span: float = 1.0,
    detail: float = 1.0,
    weathering: float = 0.0,
    hue: float = 0.0,
) -> MeshData:
    """Generate a deterministic hard-surface 3D modular prop mesh."""
    get_preset(preset)  # validates preset key
    scale = float(np.clip(scale, 0.25, 4.0))
    span = float(np.clip(span, 0.5, 2.0))
    detail = float(np.clip(detail, 0.5, 1.5))
    weathering = float(np.clip(weathering, 0.0, 1.0))
    hue = float(hue) % 1.0

    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    builder = MeshBuilder()
    _BUILDERS[preset](builder, rng, span, detail)
    mesh = builder.build(preset=preset, seed=int(seed), scale=scale)
    _apply_finish(mesh, weathering, hue)
    return mesh
