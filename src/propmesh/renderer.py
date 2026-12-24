"""CPU-only dark-studio 3D perspective renderer for propmesh."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from .generator import MeshData, generate_prop
from .presets import PRESET_LIST, get_preset

_FONT_CANDIDATES_BOLD = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
)
_FONT_CANDIDATES_MONO = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = _FONT_CANDIDATES_BOLD if bold else _FONT_CANDIDATES_MONO
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _make_studio_bg(width: int, height: int, accent_rgb: tuple[int, int, int]) -> Image.Image:
    """Deep dark-studio gradient with subtle radial spotlight."""
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    r = 7.0 + 11.0 * y
    g = 11.0 + 16.0 * y
    b = 20.0 + 26.0 * y

    dist2 = (x * 0.85) ** 2 + ((y - 0.46) * 1.45) ** 2
    spot = np.exp(-dist2 * 3.2)
    r = r + spot * (14.0 + accent_rgb[0] * 0.06)
    g = g + spot * (20.0 + accent_rgb[1] * 0.07)
    b = b + spot * (32.0 + accent_rgb[2] * 0.09)

    arr = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=2).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def _camera_matrices(
    target: np.ndarray,
    radius: float,
    azimuth_deg: float,
    pitch_deg: float,
    fov_deg: float = 36.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    az = math.radians(azimuth_deg)
    el = math.radians(max(-10.0, min(80.0, pitch_deg)))
    dist = radius / math.sin(math.radians(fov_deg * 0.5)) * 0.96

    cam_dir = np.array(
        [
            math.cos(el) * math.sin(az),
            math.sin(el),
            math.cos(el) * math.cos(az),
        ],
        dtype=np.float64,
    )
    cam_pos = target + cam_dir * dist
    forward = target - cam_pos
    forward /= np.linalg.norm(forward)
    world_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    right = np.cross(forward, world_up)
    right /= max(float(np.linalg.norm(right)), 1e-9)
    up = np.cross(right, forward)
    up /= max(float(np.linalg.norm(up)), 1e-9)
    return cam_pos, right, up, forward, math.radians(fov_deg)


def _project_points(
    pts: np.ndarray,
    cam_pos: np.ndarray,
    right: np.ndarray,
    up: np.ndarray,
    forward: np.ndarray,
    fov_rad: float,
    width: int,
    height: int,
    y_shift_px: float = 0.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rel = pts - cam_pos[None, :]
    cx = rel @ right
    cy = rel @ up
    cz = rel @ forward
    focal = (0.5 * min(width, height)) / math.tan(fov_rad * 0.5)
    safe_z = np.maximum(cz, 1e-3)
    sx = width * 0.5 + (cx / safe_z) * focal
    sy = height * 0.5 - (cy / safe_z) * focal + y_shift_px
    return sx, sy, cz


def _draw_studio_grid(
    draw: ImageDraw.ImageDraw,
    radius: float,
    cam_pos: np.ndarray,
    right: np.ndarray,
    up: np.ndarray,
    forward: np.ndarray,
    fov_rad: float,
    width: int,
    height: int,
    y_shift_px: float,
) -> None:
    """Draw a subtle studio blueprint grid floor at y = 0."""
    extent = radius * 1.65
    n_lines = 10
    coords = np.linspace(-extent, extent, n_lines + 1)

    for idx, c in enumerate(coords):
        is_major = idx in (0, n_lines // 2, n_lines)
        col = (34, 58, 86) if is_major else (20, 36, 56)
        p_a = np.array([[c, 0.0, -extent], [c, 0.0, extent]], dtype=np.float64)
        sx, sy, cz = _project_points(p_a, cam_pos, right, up, forward, fov_rad, width, height, y_shift_px)
        if cz[0] > 0.1 and cz[1] > 0.1:
            draw.line([(float(sx[0]), float(sy[0])), (float(sx[1]), float(sy[1]))], fill=col, width=1)
        p_b = np.array([[-extent, 0.0, c], [extent, 0.0, c]], dtype=np.float64)
        sx, sy, cz = _project_points(p_b, cam_pos, right, up, forward, fov_rad, width, height, y_shift_px)
        if cz[0] > 0.1 and cz[1] > 0.1:
            draw.line([(float(sx[0]), float(sy[0])), (float(sx[1]), float(sy[1]))], fill=col, width=1)


def render_prop(
    mesh: MeshData,
    *,
    width: int = 960,
    height: int = 640,
    azimuth: float | None = None,
    pitch: float | None = None,
    show_hud: bool = True,
    compact_hud: bool = False,
) -> Image.Image:
    """Render a MeshData in a dark studio with 3-point lighting & emissive glow."""
    preset_info = get_preset(mesh.preset)
    az = preset_info.default_azimuth if azimuth is None else float(azimuth)
    el = preset_info.default_pitch if pitch is None else float(pitch)
    accent_rgb = _hex_to_rgb(preset_info.accent_hex)

    img = _make_studio_bg(width, height, accent_rgb)
    draw = ImageDraw.Draw(img, "RGB")

    v = mesh.vertices.astype(np.float64)
    f = mesh.faces
    v_min = v.min(axis=0)
    v_max = v.max(axis=0)
    target = 0.5 * (v_min + v_max)
    radius = max(1.0, float(np.linalg.norm(v_max - v_min)) * 0.52)

    cam_pos, right, up, forward, fov_rad = _camera_matrices(target, radius, az, el, fov_deg=35.0)
    y_shift = height * 0.015 if show_hud else 0.0

    _draw_studio_grid(draw, radius, cam_pos, right, up, forward, fov_rad, width, height, y_shift)

    sx, sy, cz = _project_points(v, cam_pos, right, up, forward, fov_rad, width, height, y_shift)

    f0, f1, f2 = f[:, 0], f[:, 1], f[:, 2]
    p0, p1, p2 = v[f0], v[f1], v[f2]
    tri_center = (p0 + p1 + p2) / 3.0
    face_n = np.cross(p1 - p0, p2 - p0)
    fn_len = np.linalg.norm(face_n, axis=1, keepdims=True)
    valid = (fn_len[:, 0] > 1e-10) & (cz[f0] > 0.1) & (cz[f1] > 0.1) & (cz[f2] > 0.1)
    face_n = np.where(fn_len > 1e-10, face_n / np.maximum(fn_len, 1e-10), 0.0)

    v_norm_avg = (mesh.normals[f0] + mesh.normals[f1] + mesh.normals[f2]) / 3.0
    vn_len = np.linalg.norm(v_norm_avg, axis=1, keepdims=True)
    shade_n = np.where(vn_len > 1e-6, v_norm_avg / np.maximum(vn_len, 1e-6), face_n)

    view_dir = cam_pos[None, :] - tri_center
    view_dist = np.linalg.norm(view_dir, axis=1, keepdims=True)
    view_u = view_dir / np.maximum(view_dist, 1e-6)

    tri_em = (mesh.emissive[f0] + mesh.emissive[f1] + mesh.emissive[f2]) / 3.0
    facing = np.sum(face_n * view_u, axis=1)
    keep = valid & ((facing > -0.05) | (tri_em > 0.2))

    flip_mask = facing < 0.0
    shade_n = np.where(flip_mask[:, None], -shade_n, shade_n)

    # 3-Point Studio Lighting (key + cyan rim + warm fill)
    key_dir = right * 0.58 + up * 0.68 - forward * 0.45
    key_dir /= np.linalg.norm(key_dir)
    rim_dir = -right * 0.72 + up * 0.46 + forward * 0.52
    rim_dir /= np.linalg.norm(rim_dir)
    fill_dir = -right * 0.35 - up * 0.65 - forward * 0.65
    fill_dir /= np.linalg.norm(fill_dir)

    ndotl_key = np.maximum(0.0, shade_n @ key_dir)
    ndotl_rim = np.maximum(0.0, shade_n @ rim_dir)
    ndotl_fill = np.maximum(0.0, shade_n @ fill_dir)

    half_vec = key_dir[None, :] + view_u
    half_vec /= np.maximum(np.linalg.norm(half_vec, axis=1, keepdims=True), 1e-6)
    spec = np.maximum(0.0, np.sum(shade_n * half_vec, axis=1)) ** 24.0

    ndotv = np.clip(np.sum(shade_n * view_u, axis=1), 0.0, 1.0)
    fresnel = (1.0 - ndotv) ** 2.6

    tri_col = (mesh.colors[f0] + mesh.colors[f1] + mesh.colors[f2]) / 3.0

    ambient = np.array([0.14, 0.17, 0.23], dtype=np.float64)
    key_col = np.array([1.02, 0.99, 0.95], dtype=np.float64)
    rim_col = np.array([0.22, 0.80, 1.00], dtype=np.float64)
    fill_col = np.array([0.42, 0.32, 0.24], dtype=np.float64)

    lit = (
        tri_col
        * (
            ambient[None, :]
            + ndotl_key[:, None] * key_col[None, :] * 0.92
            + ndotl_fill[:, None] * fill_col[None, :] * 0.38
            + ndotl_rim[:, None] * rim_col[None, :] * 0.42
        )
        + spec[:, None] * np.array([0.42, 0.45, 0.50])[None, :]
        + fresnel[:, None] * rim_col[None, :] * 0.16
    )

    lit = lit * (1.0 - tri_em[:, None] * 0.75) + tri_col * (tri_em[:, None] * 1.18)
    lit_u8 = np.clip(lit * 255.0, 0, 255).astype(np.uint8)

    tri_z = (cz[f0] + cz[f1] + cz[f2]) / 3.0
    kept_idx = np.nonzero(keep)[0]
    order = kept_idx[np.argsort(-tri_z[kept_idx])]

    glow_img = Image.new("RGB", (width, height), (0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_img, "RGB")
    has_glow = False

    for fi in order:
        a, b_i, c_i = int(f0[fi]), int(f1[fi]), int(f2[fi])
        poly = (
            (float(sx[a]), float(sy[a])),
            (float(sx[b_i]), float(sy[b_i])),
            (float(sx[c_i]), float(sy[c_i])),
        )
        rgb = (int(lit_u8[fi, 0]), int(lit_u8[fi, 1]), int(lit_u8[fi, 2]))
        draw.polygon(poly, fill=rgb)
        if tri_em[fi] > 0.35:
            has_glow = True
            glow_draw.polygon(poly, fill=rgb)

    if has_glow:
        blur_r = max(2.5, min(width, height) * 0.014)
        bloom = glow_img.filter(ImageFilter.GaussianBlur(radius=blur_r))
        img = ImageChops.add(img, bloom, scale=1.25)
        draw = ImageDraw.Draw(img, "RGB")

    if show_hud:
        _draw_hud(img, draw, mesh, preset_info, accent_rgb, compact=compact_hud)

    return img


def _draw_hud(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    mesh: MeshData,
    preset_info: object,
    accent_rgb: tuple[int, int, int],
    *,
    compact: bool = False,
) -> None:
    w, h = img.size
    pad = max(12, int(w * 0.022))

    tick = max(10, int(min(w, h) * 0.028))
    tick_col = (44, 72, 102)
    for x0, y0, dx, dy in (
        (pad // 2, pad // 2, tick, tick),
        (w - pad // 2, pad // 2, -tick, tick),
        (pad // 2, h - pad // 2, tick, -tick),
        (w - pad // 2, h - pad // 2, -tick, -tick),
    ):
        draw.line([(x0, y0), (x0 + dx, y0)], fill=tick_col, width=1)
        draw.line([(x0, y0), (x0, y0 + dy)], fill=tick_col, width=1)

    title_sz = max(15, int(h * (0.044 if not compact else 0.048)))
    sub_sz = max(10, int(h * (0.022 if not compact else 0.025)))
    stat_sz = max(10, int(h * (0.022 if not compact else 0.024)))
    font_title = _load_font(title_sz, bold=True)
    font_sub = _load_font(sub_sz, bold=False)
    font_stat = _load_font(stat_sz, bold=False)

    draw.rectangle([pad, pad, pad + 4, pad + title_sz + sub_sz + 8], fill=accent_rgb)
    draw.text((pad + 12, pad - 1), preset_info.title.upper(), fill=(238, 244, 252), font=font_title)
    draw.text((pad + 12, pad + title_sz + 4), preset_info.prop_class, fill=accent_rgb, font=font_sub)

    key_txt = preset_info.key
    k_bbox = draw.textbbox((0, 0), key_txt, font=font_sub)
    kw = k_bbox[2] - k_bbox[0]
    kh = k_bbox[3] - k_bbox[1]
    rx0 = w - pad - kw - 14
    ry0 = pad
    draw.rectangle([rx0, ry0, w - pad, ry0 + kh + 10], fill=(13, 22, 36), outline=(38, 60, 88))
    draw.text((rx0 + 7, ry0 + 4), key_txt, fill=(165, 196, 224), font=font_sub)

    bar_h = stat_sz + 16
    bar_y0 = h - bar_h - (pad // 2)
    draw.rectangle([pad, bar_y0, w - pad, bar_y0 + bar_h], fill=(9, 15, 26), outline=(30, 50, 74))

    dx, dy, dz = mesh.dimensions_m
    if compact:
        stats = (
            f"SEED {mesh.seed}  |  {mesh.vertex_count:,}V / {mesh.face_count:,}T  |  "
            f"{mesh.part_count} PARTS  |  {dx:.1f}x{dy:.1f}x{dz:.1f}m"
        )
    else:
        stats = (
            f"SEED {mesh.seed}   |   VERTS {mesh.vertex_count:,}   |   TRIS {mesh.face_count:,}   |   "
            f"PARTS {mesh.part_count}   |   DIM {dx:.1f} x {dy:.1f} x {dz:.1f} m"
        )
    draw.text((pad + 10, bar_y0 + 7), stats, fill=(195, 214, 232), font=font_stat)


def render_proof_sheet(output_path: str | Path, *, seed: int = 42) -> Path:
    """Render a 3x2 comparison proof sheet of all 6 modular prop presets."""
    panel_w, panel_h = 620, 410
    gap = 12
    header_h = 64
    cols, rows = 3, 2
    sheet_w = cols * panel_w + (cols + 1) * gap
    sheet_h = header_h + rows * panel_h + (rows + 1) * gap

    sheet = Image.new("RGB", (sheet_w, sheet_h), (6, 10, 18))
    draw = ImageDraw.Draw(sheet, "RGB")

    font_h1 = _load_font(26, bold=True)
    font_h2 = _load_font(14, bold=False)
    draw.rectangle([0, 0, sheet_w, header_h], fill=(10, 17, 30))
    draw.line([(0, header_h - 1), (sheet_w, header_h - 1)], fill=(36, 62, 92), width=2)
    draw.text((gap + 4, 14), "PROPMESH v1.0.0", fill=(240, 246, 255), font=font_h1)
    draw.text(
        (gap + 312, 22),
        "Procedural 3D Modular Urban, Architectural & Sci-Fi Props Generator  |  glTF 2.0 (.glb) & .obj/.mtl  |  MIT License",
        fill=(136, 178, 214),
        font=font_h2,
    )

    for idx, preset in enumerate(PRESET_LIST):
        mesh = generate_prop(preset.key, seed=seed)
        panel = render_prop(
            mesh,
            width=panel_w,
            height=panel_h,
            show_hud=True,
            compact_hud=True,
        )
        col = idx % cols
        row = idx // cols
        px = gap + col * (panel_w + gap)
        py = header_h + gap + row * (panel_h + gap)
        sheet.paste(panel, (px, py))
        draw.rectangle([px, py, px + panel_w - 1, py + panel_h - 1], outline=(32, 54, 80), width=1)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, format="PNG", optimize=True)
    return out


def render_demo_gif(
    output_path: str | Path,
    *,
    width: int = 480,
    height: int = 270,
    fps: int = 10,
    seed: int = 42,
) -> Path:
    """Render a smooth 3D studio turntable GIF cycling across featured props."""
    featured = ("cyber-streetlight", "torii-lantern", "hydroponic-pod", "vending-kiosk")
    frames_per_ship = 14
    frames: list[Image.Image] = []

    for key in featured:
        mesh = generate_prop(key, seed=seed)
        p = get_preset(key)
        for i in range(frames_per_ship):
            az = (p.default_azimuth + (360.0 * i) / frames_per_ship) % 360.0
            frame = render_prop(
                mesh,
                width=width,
                height=height,
                azimuth=az,
                pitch=p.default_pitch,
                show_hud=True,
                compact_hud=True,
            )
            frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE, colors=192))

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    duration_ms = max(40, int(round(1000.0 / fps)))
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
    )
    return out
