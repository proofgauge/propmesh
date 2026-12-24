"""Dark-mode local prop web studio for propmesh (stdlib HTTP server)."""

from __future__ import annotations

import io
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .exporter import mesh_to_glb_bytes, mesh_to_obj_mtl
from .generator import generate_prop
from .presets import PRESET_LIST, get_preset
from .renderer import render_prop


def _studio_html() -> str:
    options = "\n".join(
        f'<option value="{p.key}">{p.title} — {p.prop_class}</option>' for p in PRESET_LIST
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>propmesh Studio — Procedural 3D Modular Props Generator</title>
<style>
  :root {{
    --bg: #060a13; --panel: #0c1424; --border: #1e324d;
    --text: #e6eef8; --muted: #8aa7c7; --accent: #38bdf8;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
    background: var(--bg); color: var(--text); display:flex; min-height:100vh; }}
  aside {{ width: 330px; background: var(--panel); border-right: 1px solid var(--border);
    padding: 20px; display:flex; flex-direction:column; gap:14px; }}
  h1 {{ margin:0; font-size: 20px; letter-spacing: 0.08em; }}
  .sub {{ color: var(--muted); font-size: 12px; margin-top: 2px; }}
  label {{ display:flex; flex-direction:column; gap:5px; font-size: 12px; color: var(--muted); }}
  .row {{ display:flex; justify-content:space-between; color: var(--text); font-weight: 600; }}
  select, input[type=number], input[type=range] {{
    width:100%; background:#08101e; color:var(--text); border:1px solid var(--border);
    border-radius:6px; padding:7px 8px; }}
  input[type=range] {{ padding:0; accent-color: var(--accent); }}
  .btns {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:4px; }}
  button, a.dl {{
    background: #12233c; color: var(--text); border: 1px solid #2b4a70;
    border-radius: 6px; padding: 9px 10px; font-size: 12px; font-weight: 600;
    text-align: center; text-decoration: none; cursor: pointer; }}
  a.dl.primary {{ background: #0ea5e9; border-color: #38bdf8; color: #04101d; grid-column: span 2; }}
  button:hover, a.dl:hover {{ filter: brightness(1.12); }}
  .stats {{ font-family: ui-monospace, monospace; font-size: 11px; color: var(--muted);
    background:#08101e; border:1px solid var(--border); border-radius:6px; padding:10px; line-height:1.6;
    white-space: pre-line; }}
  main {{ flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:24px; }}
  #preview {{ max-width:100%; max-height:86vh; border:1px solid var(--border); border-radius:8px;
    box-shadow: 0 16px 48px rgba(0,0,0,0.6); }}
</style>
</head>
<body>
<aside>
  <div>
    <h1>PROPMESH STUDIO</h1>
    <div class="sub">MIT Commercial-Use 3D Modular Props Generator</div>
  </div>
  <label>Preset
    <select id="preset">{options}</select>
  </label>
  <label><span class="row"><span>Seed</span><span id="v_seed">42</span></span>
    <input id="seed" type="number" value="42" min="0" max="999999" />
  </label>
  <label><span class="row"><span>Scale / Length</span><span id="v_scale">1.00</span></span>
    <input id="scale" type="range" min="0.5" max="2.0" step="0.05" value="1.0" />
  </label>
  <label><span class="row"><span>Span / Width</span><span id="v_span">1.00</span></span>
    <input id="span" type="range" min="0.6" max="1.6" step="0.05" value="1.0" />
  </label>
  <label><span class="row"><span>Weathering</span><span id="v_weather">0.00</span></span>
    <input id="weather" type="range" min="0" max="1" step="0.05" value="0" />
  </label>
  <label><span class="row"><span>Accent Hue Shift</span><span id="v_hue">0.00</span></span>
    <input id="hue" type="range" min="0" max="1" step="0.02" value="0" />
  </label>
  <label><span class="row"><span>Detail Level</span><span id="v_detail">1.00</span></span>
    <input id="detail" type="range" min="0.6" max="1.4" step="0.1" value="1.0" />
  </label>
  <label><span class="row"><span>Camera Pitch</span><span id="v_pitch">20°</span></span>
    <input id="pitch" type="range" min="0" max="60" step="2" value="20" />
  </label>
  <label><span class="row"><span>Turntable Azimuth</span><span id="v_az">38°</span></span>
    <input id="az" type="range" min="0" max="355" step="5" value="38" />
  </label>
  <div class="btns">
    <button id="spinBtn" type="button">Auto-Spin: OFF</button>
    <button id="randBtn" type="button">Random Seed</button>
    <a id="dlGlb" class="dl primary" href="#">Download .GLB (glTF 2.0)</a>
    <a id="dlObj" class="dl" href="#">Download .OBJ</a>
    <a id="dlPng" class="dl" href="#">Download .PNG</a>
  </div>
  <div class="stats" id="stats">Loading telemetry...</div>
</aside>
<main>
  <img id="preview" alt="3D Prop Preview" />
</main>
<script>
const ids = ["preset","seed","scale","span","detail","weather","hue","pitch","az"];
const el = Object.fromEntries(ids.map(k => [k, document.getElementById(k)]));
let spinTimer = null;

function queryStr() {{
  const p = new URLSearchParams({{
    preset: el.preset.value, seed: el.seed.value, scale: el.scale.value,
    span: el.span.value, detail: el.detail.value, weathering: el.weather.value, hue: el.hue.value, pitch: el.pitch.value, azimuth: el.az.value
  }});
  return p.toString();
}}

function refresh() {{
  document.getElementById("v_seed").textContent = el.seed.value;
  document.getElementById("v_scale").textContent = Number(el.scale.value).toFixed(2);
  document.getElementById("v_span").textContent = Number(el.span.value).toFixed(2);
  document.getElementById("v_weather").textContent = Number(el.weather.value).toFixed(2);
  document.getElementById("v_hue").textContent = Number(el.hue.value).toFixed(2);
  document.getElementById("v_detail").textContent = Number(el.detail.value).toFixed(2);
  document.getElementById("v_pitch").textContent = el.pitch.value + "°";
  document.getElementById("v_az").textContent = el.az.value + "°";
  const q = queryStr();
  document.getElementById("preview").src = "/api/render.png?" + q;
  document.getElementById("dlGlb").href = "/api/export.glb?" + q;
  document.getElementById("dlObj").href = "/api/export.obj?" + q;
  document.getElementById("dlPng").href = "/api/render.png?" + q;
  fetch("/api/stats?" + q).then(r => r.json()).then(d => {{
    const dimStr = d.dimensions_m.map(x => x.toFixed(1)).join(" x ");
    document.getElementById("stats").textContent =
      "CLASS: " + d.prop_class + "\n" +
      "VERTS: " + d.vertices.toLocaleString() + " | TRIS: " + d.faces.toLocaleString() + "\n" +
      "PARTS: " + d.parts + " | DIM: " + dimStr + " m";
  }});
}}

ids.forEach(k => el[k].addEventListener("input", refresh));
document.getElementById("randBtn").addEventListener("click", () => {{
  el.seed.value = Math.floor(Math.random() * 99999);
  refresh();
}});
document.getElementById("spinBtn").addEventListener("click", (e) => {{
  if (spinTimer) {{
    clearInterval(spinTimer); spinTimer = null; e.target.textContent = "Auto-Spin: OFF";
  }} else {{
    e.target.textContent = "Auto-Spin: ON";
    spinTimer = setInterval(() => {{
      el.az.value = (Number(el.az.value) + 15) % 360;
      refresh();
    }}, 350);
  }}
}});
refresh();
</script>
</body>
</html>"""


def _parse_params(query: dict[str, list[str]]) -> dict[str, object]:
    preset = query.get("preset", ["vending-kiosk"])[0]
    p_info = get_preset(preset)
    return {
        "preset": preset,
        "seed": int(query.get("seed", ["42"])[0]),
        "scale": float(query.get("scale", ["1.0"])[0]),
        "span": float(query.get("span", ["1.0"])[0]),
        "weathering": float(query.get("weathering", ["0.0"])[0]),
        "hue": float(query.get("hue", ["0.0"])[0]),
        "detail": float(query.get("detail", ["1.0"])[0]),
        "azimuth": float(query.get("azimuth", [str(p_info.default_azimuth)])[0]),
        "pitch": float(query.get("pitch", [str(p_info.default_pitch)])[0]),
    }


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send(self, status: int, content_type: str, body: bytes, filename: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path in ("/", "/index.html"):
            self._send(HTTPStatus.OK, "text/html; charset=utf-8", _studio_html().encode("utf-8"))
            return

        try:
            params = _parse_params(query)
        except (ValueError, KeyError) as exc:
            self._send(HTTPStatus.BAD_REQUEST, "application/json", json.dumps({"error": str(exc)}).encode("utf-8"))
            return

        mesh = generate_prop(
            str(params["preset"]),
            seed=int(params["seed"]),
            scale=float(params["scale"]),
            span=float(params["span"]),
            detail=float(params["detail"]),
            weathering=float(params["weathering"]),
            hue=float(params["hue"]),
        )

        if parsed.path == "/api/stats":
            p_info = get_preset(mesh.preset)
            payload = {
                "preset": mesh.preset,
                "title": p_info.title,
                "prop_class": p_info.prop_class,
                "seed": mesh.seed,
                "vertices": mesh.vertex_count,
                "faces": mesh.face_count,
                "parts": mesh.part_count,
                "dimensions_m": list(mesh.dimensions_m),
            }
            self._send(HTTPStatus.OK, "application/json", json.dumps(payload).encode("utf-8"))
            return

        if parsed.path == "/api/render.png":
            img = render_prop(
                mesh,
                width=840,
                height=560,
                azimuth=float(params["azimuth"]),
                pitch=float(params["pitch"]),
            )
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            self._send(HTTPStatus.OK, "image/png", buf.getvalue())
            return

        if parsed.path == "/api/export.glb":
            data = mesh_to_glb_bytes(mesh)
            self._send(HTTPStatus.OK, "model/gltf-binary", data, filename=f"{mesh.preset}-{mesh.seed}.glb")
            return

        if parsed.path == "/api/export.obj":
            obj_txt, _ = mesh_to_obj_mtl(mesh, mtl_filename=f"{mesh.preset}-{mesh.seed}.mtl")
            self._send(HTTPStatus.OK, "text/plain; charset=utf-8", obj_txt.encode("utf-8"), filename=f"{mesh.preset}-{mesh.seed}.obj")
            return

        self._send(HTTPStatus.NOT_FOUND, "application/json", b'{"error":"not found"}')


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), StudioHandler)


def run_studio(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = create_server(host, port)
    print(f"propmesh studio running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
