# Museum-style lighting-only diagnostic (2026-12-25)

**Lighting diagnosis only; object art HOLD.** Actual 320 × 320 CPU Blender render at 32 spp of the old physically incised shape and unchanged material, UV, normals, camera and colour transfer. Prior B remains fixed. Only stage sweep reflectance .24 to .42, key area width 2.4H to 1.15H, and view exposure +0.45 EV differ. The same neutral white source position/power, passive card, geometry and the rest of the scene are retained. Nothing is baked into the object. This is an authored test light, not measurement or reconstruction of the museum photograph's lighting. Original GLB and main are untouched. Reproduction needs previously generated local assets named in the script, not included.

- Actual image `museum-light-320.png` — 155182 bytes, SHA-256 `fb0810c71ba49e63c317f3b6827ff7ff117fc2bef607edc70dcab8e5c0cacfd4`.
- Exact executed source `render_museum_light.py` — 18520 bytes, SHA-256 `2d3c338f3e586e9314849c59fb4b5f9be2ca0d0035b79d0f741d07baac2a35e2`. Actual render 11.11 seconds, not an end-to-end benchmark.
- Comparison `comparison-320.jpg` — SHA-256 `e8ab4c63682c169a1b2401560e08792158826bac2a5ca20a470d3f478fbebcc3`. Both model previews actually rendered native 320, same shape/material/camera. Lighting differs; crop/scale only for equal apparent height. Real photo light and camera unknown.
- Prior object trial [320/640 source, actual renders and review](https://github.com/proofgauge/propmesh/tree/dcd09116d52ef6c63ea2b91da05666566416508c/research/visual-physical-incisions-20261225) remains best shape; no new object variation in this diagnostic.

Visual judgement: more legible shoulder/mouth profile, brighter sweep/background, lighter overall clay. However, the object still lacks the reference's natural local pores, trimming marks, short scratches, and nonuniform grains and patches. The new image can read a little too pale/washed. Lighting improves presentation to a degree but does not fix the clay's surface deficit. No claim of improved object, photographic accuracy or art acceptance. No second render.

Worst remaining object problems, worst first:
1. Real aged clay has much more varied granular material, tiny voids and local workmanship. The model is still nearly smooth at the practical image size even under this more directional illumination.
2. Surface colour and appearance remain comparatively homogeneous; the museum object's actual pigment/photography are not calibrated.
3. Rim/neck finish and lip remain too regular and newly made. Distinct modelling of material composition should be explored independently instead of more tiny scratches/spot-tuning on the whole jar.

Reference: The Metropolitan Museum of Art, Vessel 36.1.109, Rogers Fund, 1936. [Collection item](https://www.metmuseum.org/art/collection/search/552612), [image](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image), [Open Access/CC0](https://www.metmuseum.org/hubs/open-access), viewed 2026-12-25. Public Domain record. Used only for visual comparison: no copied geometry, colour sampling for material, shading, texture or source lighting. 
