# Directional daylight check of the same retained midpoint jar (2026-12-25)

**Lighting diagnosis only; art HOLD.** One actual 320 × 320 CPU Blender whole-object side-light check using exactly the retained C/D midpoint shape and all current authored clay colour/roughness/height/normal fields, same alternate B camera (-35° azimuth, +22° elevation). Stage uses neutral sweep, authored white SUN directional source (0.53° angular size, strength 3.0) and neutral ambient fill, no reflector card. The old benchmark uses original physical B softbox/passive card. Geometry, material, source field and camera unchanged; no real weather/date/location, source-light reconstruction, baked shadow, retouching or source photography. Original assets/main untouched.

- Actual `midpoint-daylight-320.png` — 135813 bytes, SHA-256 `a4a4f316a0f5c261fea996751fbd7b07b9403fc0f91ee3c8ff74e0f4a6d585bf`; 23.46 s actual render, initial field/mesh construction separate.
- Executed source `render_midpoint_daylight.py` — 49682 bytes, SHA-256 `3006e9d46cf64f34104217139d574d2efac5e1133148de11723debae90f98fa7`. Requires earlier local authored inputs. Only stage illumination/reflector changes from fixed midpoint whole source.
- `comparison-320.jpg` — SHA-256 `c272de6c2659a8ab298d6dbe8761a306677866fd6f296306dbb3133a927cda58`. Old actual B 640 downsampled to 320 versus actual native directional 320. Explicit resolution and stage differences; both same model/camera. No colour/lighting edits.
- [Retained midpoint whole softbox benchmark](https://github.com/proofgauge/propmesh/tree/a4a231f190947ad59ff36afa916b47c0c69441f2/research/visual-neck-join-midpoint-20261225) stays primary; this diagnostic does not replace or cherry-pick the previous evaluation.

Direct visual diagnosis: stronger shadow and directional side illumination reveal the physical opening and inner wall, subdued forming line, overall granular clay, and some short local marks that were less obvious under B. On the other hand the lit side is still quite uniform; the shoulder near the shadow feels slightly banded and medium-scale local pitting/wear is weak against the actual reference exterior. These new visual impressions are lighting response, not new object improvements. No change to the current art-HOLD result and no higher render planned for this diagnosis.

Worst remaining intrinsic observations:
1. More tangible medium-sized clay weathering and heterogeneous material exposure are needed; many fine grains read much smaller than the reference's locally distinctive pits, irregular losses and abrasions.
2. Broad intrinsic clay finish remains comparatively uniform even under this directional check; avoid copying photographed colour or arbitrary dark patches.
3. Scene appearance/production resource usability remain open. Studio/side-light response is not historical illumination or production acceptance.

Earlier exterior reference: Metropolitan Museum of Art, Globular necked jar of desert clay 36.1.109, Rogers Fund, 1936. [Object](https://www.metmuseum.org/art/collection/search/552612), [Open Access/CC0](https://www.metmuseum.org/hubs/open-access), Public Domain, viewed 2026-12-25. Photo not used as a surface/lighting input, not part of this actual-light A/B.
