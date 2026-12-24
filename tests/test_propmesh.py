"""Comprehensive test suite for propmesh."""

from __future__ import annotations

import json
import struct
import threading
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pytest

from propmesh import (
    PRESETS,
    export_glb,
    export_obj,
    generate_prop,
    get_preset,
    list_presets,
    mesh_to_glb_bytes,
    render_demo_gif,
    render_proof_sheet,
    render_prop,
)
from propmesh.cli import main as cli_main
from propmesh.studio import create_server


def test_presets_table() -> None:
    presets = list_presets()
    assert len(presets) == 6
    expected = {
        "cyber-streetlight",
        "torii-lantern",
        "vending-kiosk",
        "mars-solar-tower",
        "shipping-container",
        "hydroponic-pod",
    }
    assert set(PRESETS.keys()) == expected
    with pytest.raises(ValueError, match="Unknown preset"):
        get_preset("not-a-ship")


@pytest.mark.parametrize("preset_key", list(PRESETS.keys()))
def test_generate_all_presets_valid_geometry(preset_key: str) -> None:
    mesh = generate_prop(preset_key, seed=42)
    assert mesh.vertex_count > 200
    assert mesh.face_count > 100
    assert mesh.part_count >= 10
    assert mesh.vertices.shape == (mesh.vertex_count, 3)
    assert mesh.normals.shape == (mesh.vertex_count, 3)
    assert mesh.colors.shape == (mesh.vertex_count, 3)
    assert mesh.faces.shape == (mesh.face_count, 3)
    assert np.all(np.isfinite(mesh.vertices))
    assert np.all(np.isfinite(mesh.normals))
    assert int(mesh.faces.max()) < mesh.vertex_count
    # Ground-aligned bottom at y = 0
    assert abs(float(mesh.vertices[:, 1].min())) < 1e-4
    # Normals are unit-length
    norms = np.linalg.norm(mesh.normals, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-3)
    # Non-zero positive dimensions
    assert all(d > 0.5 for d in mesh.dimensions_m)


def test_deterministic_seed_and_parameters() -> None:
    m1 = generate_prop("cyber-streetlight", seed=123, scale=1.0, span=1.0)
    m2 = generate_prop("cyber-streetlight", seed=123, scale=1.0, span=1.0)
    assert np.array_equal(m1.vertices, m2.vertices)
    assert np.array_equal(m1.faces, m2.faces)

    m_scaled = generate_prop("cyber-streetlight", seed=123, scale=2.0, span=1.0)
    assert np.isclose(m_scaled.dimensions_m[1], m1.dimensions_m[1] * 2.0, rtol=1e-3)

    m_wide = generate_prop("hydroponic-pod", seed=123, scale=1.0, span=1.5)
    m_base = generate_prop("hydroponic-pod", seed=123, scale=1.0, span=1.0)
    assert m_wide.dimensions_m[0] > m_base.dimensions_m[0]


@pytest.mark.parametrize("preset_key", ("cyber-streetlight", "mars-solar-tower", "torii-lantern"))
def test_glb_binary_roundtrip_spec(preset_key: str, tmp_path: Path) -> None:
    mesh = generate_prop(preset_key, seed=42)
    glb_path = export_glb(mesh, tmp_path / f"{preset_key}.glb")
    raw = glb_path.read_bytes()
    assert raw == mesh_to_glb_bytes(mesh)

    # Verify 12-byte glTF 2.0 header
    magic, version, total_length = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF"
    assert version == 2
    assert total_length == len(raw)
    assert total_length % 4 == 0

    # Verify JSON chunk
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A
    assert json_len % 4 == 0
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    assert gltf["asset"]["version"] == "2.0"
    assert gltf["accessors"][0]["count"] == mesh.vertex_count
    assert gltf["accessors"][3]["count"] == mesh.face_count * 3
    assert "min" in gltf["accessors"][0] and "max" in gltf["accessors"][0]

    # Verify BIN chunk
    bin_off = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
    assert bin_type == 0x004E4942
    assert bin_len % 4 == 0
    assert bin_off + 8 + bin_len == total_length
    assert gltf["buffers"][0]["byteLength"] == bin_len

    # Parse back positions and indices from BIN chunk and compare
    bin_data = raw[bin_off + 8 :]
    pos_bv = gltf["bufferViews"][0]
    pos_back = np.frombuffer(
        bin_data[pos_bv["byteOffset"] : pos_bv["byteOffset"] + pos_bv["byteLength"]],
        dtype="<f4",
    ).reshape(-1, 3)
    assert np.allclose(pos_back, mesh.vertices, atol=1e-5)

    idx_bv = gltf["bufferViews"][3]
    idx_back = np.frombuffer(
        bin_data[idx_bv["byteOffset"] : idx_bv["byteOffset"] + idx_bv["byteLength"]],
        dtype="<u4",
    ).reshape(-1, 3)
    assert np.array_equal(idx_back, mesh.faces)


def test_obj_mtl_export(tmp_path: Path) -> None:
    mesh = generate_prop("shipping-container", seed=7)
    obj_path, mtl_path = export_obj(mesh, tmp_path / "base.obj")
    assert obj_path.exists() and mtl_path.exists()
    obj_txt = obj_path.read_text(encoding="utf-8")
    mtl_txt = mtl_path.read_text(encoding="utf-8")
    assert f"mtllib {mtl_path.name}" in obj_txt
    assert "usemtl " in obj_txt
    assert obj_txt.count("\nv ") == mesh.vertex_count
    assert obj_txt.count("\nvn ") == mesh.vertex_count
    assert obj_txt.count("\nf ") == mesh.face_count
    assert "newmtl gunmetal" in mtl_txt
    assert "newmtl solar_cell" in mtl_txt


def test_renderer_sheet_and_demo(tmp_path: Path) -> None:
    mesh = generate_prop("vending-kiosk", seed=42)
    img = render_prop(mesh, width=320, height=220)
    assert img.size == (320, 220)
    arr = np.asarray(img)
    assert arr.std() > 15.0  # non-blank shaded scene

    sheet_p = render_proof_sheet(tmp_path / "sheet.png", seed=42)
    assert sheet_p.exists() and sheet_p.stat().st_size > 20_000

    gif_p = render_demo_gif(tmp_path / "demo.gif", width=240, height=135, fps=10, seed=42)
    assert gif_p.exists() and gif_p.stat().st_size > 10_000


def test_cli_commands(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli_main(["list"]) == 0
    out = capsys.readouterr().out
    assert "cyber-streetlight" in out and "mars-solar-tower" in out

    glb_out = tmp_path / "ship.glb"
    assert cli_main(["export", "--preset", "cyber-streetlight", "--format", "glb", "-o", str(glb_out)]) == 0
    assert glb_out.exists() and glb_out.read_bytes()[:4] == b"glTF"

    obj_out = tmp_path / "rover.obj"
    assert cli_main(["export", "--preset", "torii-lantern", "--format", "obj", "-o", str(obj_out)]) == 0
    assert obj_out.exists() and obj_out.with_suffix(".mtl").exists()

    png_out = tmp_path / "drone.png"
    assert cli_main(["render", "--preset", "hydroponic-pod", "--width", "320", "--height", "200", "-o", str(png_out)]) == 0
    assert png_out.exists() and png_out.stat().st_size > 5_000


def test_studio_server_endpoints() -> None:
    server = create_server("127.0.0.1", 0)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/") as r:
            assert r.status == 200
            assert b"PROPMESH STUDIO" in r.read()

        with urllib.request.urlopen(f"{base}/api/stats?preset=mars-solar-tower&seed=42") as r:
            data = json.loads(r.read().decode("utf-8"))
            assert data["preset"] == "mars-solar-tower"
            assert data["faces"] > 500

        with urllib.request.urlopen(f"{base}/api/export.glb?preset=hydroponic-pod&seed=42") as r:
            glb = r.read()
            assert glb[:4] == b"glTF"

        with urllib.request.urlopen(f"{base}/api/render.png?preset=torii-lantern&seed=42") as r:
            png = r.read()
            assert png[:8] == b"\x89PNG\r\n\x1a\n"
    finally:
        server.shutdown()
        server.server_close()


def test_non_degenerate_triangles_and_emissive_accents() -> None:
    for key in PRESETS:
        mesh = generate_prop(key, seed=3)
        tri = mesh.vertices[mesh.faces]
        area2 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        assert float(area2.max()) > 0.0
        assert float(np.mean(area2 > 1e-9)) > 0.95
        if key != "shipping-container":
            assert float(mesh.emissive.max()) > 0.5  # glowing accent details


def test_weathering_and_hue_change_colors_deterministically() -> None:
    base = generate_prop("shipping-container", seed=11)
    worn = generate_prop("shipping-container", seed=11, weathering=0.8)
    worn2 = generate_prop("shipping-container", seed=11, weathering=0.8)
    assert not np.allclose(base.colors, worn.colors)
    assert np.array_equal(worn.colors, worn2.colors)
    assert np.array_equal(base.vertices, worn.vertices)

    lamp = generate_prop("cyber-streetlight", seed=11)
    shifted = generate_prop("cyber-streetlight", seed=11, hue=0.5)
    glow = lamp.emissive > 0.3
    assert glow.any()
    assert not np.allclose(lamp.colors[glow], shifted.colors[glow])


def test_detail_level_changes_tessellation() -> None:
    lo = generate_prop("shipping-container", seed=1, detail=0.5)
    hi = generate_prop("shipping-container", seed=1, detail=1.5)
    assert hi.face_count > lo.face_count


def test_studio_weathering_and_obj_download() -> None:
    server = create_server("127.0.0.1", 0)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/api/export.obj?preset=vending-kiosk&seed=5&weathering=0.5&hue=0.3") as r:
            assert r.status == 200
            assert b"\nv " in r.read()
        with urllib.request.urlopen(f"{base}/api/stats?preset=nope") as r:
            raise AssertionError("expected HTTP error")
    except urllib.error.HTTPError as exc:
        assert exc.code == 400
    finally:
        server.shutdown()
        server.server_close()
