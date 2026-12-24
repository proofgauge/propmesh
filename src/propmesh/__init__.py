"""propmesh: Procedural 3D modular urban, architectural & sci-fi props mesh generator."""

from .exporter import export_glb, export_obj, mesh_to_glb_bytes, mesh_to_obj_mtl
from .generator import MeshData, generate_prop
from .presets import PRESETS, PropPreset, get_preset, list_presets
from .renderer import render_demo_gif, render_proof_sheet, render_prop

__all__ = [
    "PRESETS",
    "MeshData",
    "PropPreset",
    "export_glb",
    "export_obj",
    "generate_prop",
    "get_preset",
    "list_presets",
    "mesh_to_glb_bytes",
    "mesh_to_obj_mtl",
    "render_demo_gif",
    "render_proof_sheet",
    "render_prop",
]

__version__ = "1.0.0"
