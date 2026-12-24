"""Command-line interface for propmesh."""

from __future__ import annotations

import argparse
from pathlib import Path

from .exporter import export_glb, export_obj
from .generator import generate_prop
from .presets import list_presets
from .renderer import render_demo_gif, render_proof_sheet, render_prop
from .studio import run_studio


def _add_gen_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preset", default="vending-kiosk", help="Prop preset key")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--scale", type=float, default=1.0, help="Overall length/size multiplier")
    parser.add_argument("--span", type=float, default=1.0, help="Arm/wing/length span multiplier")
    parser.add_argument("--detail", type=float, default=1.0, help="Geometry tessellation level (0.5..1.5)")
    parser.add_argument("--weathering", type=float, default=0.0, help="Weathering / grime amount (0..1)")
    parser.add_argument("--hue", type=float, default=0.0, help="Emissive accent hue shift (0..1)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="propmesh",
        description="Procedural 3D modular urban, architectural & sci-fi props mesh generator (.glb / .obj).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List available prop presets")

    p_exp = sub.add_parser("export", help="Generate and export a 3D mesh (.glb or .obj/.mtl)")
    _add_gen_args(p_exp)
    p_exp.add_argument("--format", choices=("glb", "obj"), default="glb", help="Output 3D format")
    p_exp.add_argument("--surface-materials", action="store_true", help="GLB only: opt-in authored materials and light emission")
    p_exp.add_argument("-o", "--output", required=True, help="Output file path")

    p_ren = sub.add_parser("render", help="Render a 3D studio preview PNG")
    _add_gen_args(p_ren)
    p_ren.add_argument("--width", type=int, default=960, help="Image width in pixels")
    p_ren.add_argument("--height", type=int, default=640, help="Image height in pixels")
    p_ren.add_argument("--azimuth", type=float, default=None, help="Camera azimuth in degrees")
    p_ren.add_argument("--pitch", type=float, default=None, help="Camera pitch in degrees")
    p_ren.add_argument("--no-hud", action="store_true", help="Disable telemetry HUD overlay")
    p_ren.add_argument("-o", "--output", required=True, help="Output PNG path")

    p_sheet = sub.add_parser("sheet", help="Render 3x2 proof sheet of all 6 presets")
    p_sheet.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    p_sheet.add_argument("-o", "--output", default="docs/proof-sheet.png", help="Output PNG path")

    p_demo = sub.add_parser("demo", help="Render turntable demo GIF")
    p_demo.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    p_demo.add_argument("-o", "--output", default="docs/demo.gif", help="Output GIF path")

    p_studio = sub.add_parser("studio", help="Launch dark-mode local web studio")
    p_studio.add_argument("--host", default="127.0.0.1", help="Bind host")
    p_studio.add_argument("--port", type=int, default=8765, help="Bind port")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "list":
        for p in list_presets():
            print(f"{p.key:16s} | {p.prop_class:28s} | {p.tagline}")
        return 0

    if args.command == "export":
        if args.surface_materials and args.format != "glb":
            parser.error("--surface-materials is only supported with --format glb")
        mesh = generate_prop(
            args.preset, seed=args.seed, scale=args.scale, span=args.span, detail=args.detail,
            weathering=args.weathering, hue=args.hue,
        )
        if args.format == "glb":
            out = export_glb(mesh, args.output, surface_materials=args.surface_materials)
            print(f"Exported GLB: {out} ({mesh.vertex_count:,} verts, {mesh.face_count:,} tris, {out.stat().st_size:,} bytes)")
        else:
            obj_p, mtl_p = export_obj(mesh, args.output)
            print(f"Exported OBJ: {obj_p} + {mtl_p} ({mesh.vertex_count:,} verts, {mesh.face_count:,} tris)")
        return 0

    if args.command == "render":
        mesh = generate_prop(
            args.preset, seed=args.seed, scale=args.scale, span=args.span, detail=args.detail,
            weathering=args.weathering, hue=args.hue,
        )
        img = render_prop(
            mesh,
            width=args.width,
            height=args.height,
            azimuth=args.azimuth,
            pitch=args.pitch,
            show_hud=not args.no_hud,
        )
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out, format="PNG")
        print(f"Rendered PNG: {out} ({args.width}x{args.height})")
        return 0

    if args.command == "sheet":
        out = render_proof_sheet(args.output, seed=args.seed)
        print(f"Rendered proof sheet: {out}")
        return 0

    if args.command == "demo":
        out = render_demo_gif(args.output, seed=args.seed)
        print(f"Rendered demo GIF: {out} ({out.stat().st_size:,} bytes)")
        return 0

    if args.command == "studio":
        run_studio(host=args.host, port=args.port)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
