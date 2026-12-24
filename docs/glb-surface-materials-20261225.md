# Opt-in grouped surface GLB export — 2026-12-25 JST

Scope: preserve authored geometry, oriented face indices, normals, linearized vertex base colors and face material IDs; separate material primitives and actual glTF emissiveFactor on uniformly strongly luminous triangles. The original valid GLB remains byte-identical as the default. New CLI/Python option only. No dependency, workflow, network, extra spend, external photograph/model, or runtime Studio change. This technical candidate is not photorealistic or a commercial art pass.

## Standard and design
The [Khronos glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), read 2026-12-25 JST, defines a separate material per primitive, COLOR_0 as a linear multiplier of physical base color, and emissiveFactor as a separate linear RGB factor (sections 3.6.2.2, 3.7.2.1, 3.9.2, 5.19.8). Existing GLB had one metallicFactor .42/roughness .40, boosted vertex color but no emissiveFactor. OBJ already held material labels. New GLB groups triangles with shared POSITION/NORMAL/COLOR_0 (buffer bytes unchanged except COLOR_0 now reflects actual original source color rather than the artificial legacy boost), exact original oriented indices retained in material buckets, aligned index accessors and bounded factors. Legacy primitive and its original byte order stay intact.

Material roughness/metallic values are ours, categorical art proxies, not measured values; the painted metals/wood/stone/glazing are dielectric. Bare gunmetal proxy is metallic. Opaque glass remains opaque. For authored strong luminous masks (> canonical float32 0.3), require uniform intensity and source color within each triangle; group by source face material, authored intensity and computed linear RGB factor. Weak stylized accents (including old glazing .1) are not literal lights. Mixed luminous gradients are rejected rather than silently averaged. Emission appearance in many viewers is supported, lighting surrounding objects is renderer-dependent. No emissive textures, new extension, measured radiance, or calibrated PBR claim.

## Verification
Exact base 4dad65c54f652d7337bfe4517bcbcfadc1ddf814. Final source blobs exporter c658500e…, CLI ee74758e…, tests eaf1c464…; 27 actual pytest selected (17 existing non-socket + 10 new) pass, environment pre-existing deprecation warning only. Two existing server socket tests deliberately not executed; no server launched. Independent reviewer reproduced six generated presets, verified whole oriented (source material, face index) multisets, all positions/normals/base-color bytes and legacy file bytes. Normal max length error 5.96e-8. Independent tiny malformed cases 43 + 5 flag cases reject before mkdir/write, no warnings; threshold and nextafter checked, no complex coercion. Source-facing arrays must be real numeric, finite, float32-representable, valid shape/index/material range and normalized normals. Final manual spec check, **official Khronos validator not installed/executed**.

| Preset | Old bytes | New bytes | Primitives / luminous groups |
|---|---:|---:|---:|
| cyber-streetlight | 67892 | 71376 | 8 / 5 |
| vending-kiosk | 183248 | 189448 | 14 / 6 |
| shipping-container | 197112 | 198452 | 4 / 0 |
| torii-lantern | 138916 | 140868 | 5 / 2 |
| mars-solar-tower | 325768 | 329640 | 9 / 4 |
| hydroponic-pod | 299100 | 302888 | 9 / 3 |

Seed 42, hue .25, weathering .4. Actual Blender4.3.2 glTF import+CPU Cycles real frames 640x480 16spp, no denoise (first run failed because this build lacks OIDN; retried with both matched without denoise), one mesh and exact bounds in each pair. Vending 1→14 materials, torii 1→5. Same scene camera, lights and seed; root/reviewer observed clearer glowing sign and lantern, more distinguished material response, not a geometry change. Existing hue .25 deliberately shifts luminous colors; no color correction. Whole RGB MAE 5.308/255 vending and 1.847/255 torii, includes path-tracing noise, not a quality score.

![Actual Blender matched render: left original, right opt-in; vending above, torii below](qa/surface-materials-comparison-20261225.jpg)

Optional reproduction: create the four GLBs beside tools/qa/render_surface.py with the above seed/hue/weathering through the old/default/new CLI option, names vending-kiosk-legacy.glb, vending-kiosk-surface.glb, torii-lantern-legacy.glb, torii-lantern-surface.glb; invoke existing Blender -b -t 2 --python tools/qa/render_surface.py. No Blender dependency added to normal package. The test script outputs locally only.

## Worst remaining issues, worst first
1. Geometry is visibly simplified miniature/stage scenery; not photoreal, not compared blind against real target photographs.
2. Real measured surface roughness, weathering microstructure, transmitted glass and emissive texture gradients absent; palette numbers are ours.
3. General glTF viewer compatibility/real surrounding illumination and atomic I/O fault handling remain unverified, official validator not available.
Scope limited; no claimed 7/10 independent human threshold, no default look change.
