# Propmesh — physical tool incision preview, failed material transfer (2026-12-25)

**FAILED / HOLD, not a valid visual quality comparison.** One actual 320 px Blender Cycles preview under the previous stored soft-light camera/rig, actual render 10.160 s. The vessel became nearly black because the new preview mesh omitted the original vertex-color attribute used by the imported material. The physical-tool-mark appearance must not be judged from this failed image.

![Failed transfer, shown beside the earlier image and real reference](comparison-failed.jpg)

[Failed actual image](incisions-soft-front-320.png) · [Exact executed source, failed](render_incisions.py) · [Prior hand-formed preview](../visual-handformed-profile-20261225/handformed-soft-front-640.png)

## Scope and failure diagnosis
The trial used the existing hand-formed geometry, two rounds of midpoint triangle subdivision (1,269,760 preview-only triangles), ten authored short geometric V/U cuts, four small chips and an irregular neck groove; old camera/light/material graph retained. These geometry sizes were authored, not measured museum damage. The actual preview rendered successfully but did not retain the pigment appearance.

One concrete source defect: the original shoulder glTF has `COLOR_0` float VEC3 values all equal to one; prior native import used a white RGBA `Color` attribute. In the actual old material node graph, the `ShaderNodeVertexColor` ("Color Attribute", unnamed/active layer) connects to the B color input of a multiply node, which combines the pigment image with vertex color and feeds Principled Base Color. The failed newly constructed mesh transferred UV, normals and material index, not this original color attribute. This directly explains the observed near-black base color. A separately authorized one-time correction will carry the original same-name/domain/type white color along to the subdivided mesh; no color grading or exposure change. Causality has not been validated by that new render yet.

Prior hand-formed and A17-S results remain intact, no new production asset, no adoption/main change. For delivery visibility this failed image is intentionally retained.

## Reference
The Metropolitan Museum of Art, [Globular necked jar of desert clay, 36.1.109](https://www.metmuseum.org/art/collection/search/552612), Egypt, ca. 3850–2960 BCE, Rogers Fund, 1936; [view 1218756](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image). Item marked Public Domain and [Met Open Access CC0 policy](https://www.metmuseum.org/hubs/open-access), verified 2026-12-25. Reference solely for comparison, not an input to geometry, material, or lighting.
