# Physical tool-incision preview — color transfer corrected, 320 px

**Small visible progress; full artwork HOLD.** One actual correction run under the same stored soft-light/camera, same incision geometry and material, 320 px, CPU Blender Cycles. Render duration 17.170 s. Actual image SHA-256 `f384893ea2d88b2dd4f71b38d32c21e567c71c96bd9cad489f8e4353fab84bfb`.

![Museum reference, previous hand-formed render, corrected physical incisions](comparison-colorfix-320.jpg)

[Corrected actual 320 image](incisions-colorfix-320.png) · [Exact color-transfer correction source](render_incisions_colorfix.py) · [Original failed black image](comparison-failed.jpg)

Only the missing original vertex color has been restored. The original native color attribute was a constant white `Color`, BYTE_COLOR, CORNER. The correction reattached that layer with its identical white RGBA values on all 3,809,280 subdivided corner entries — midpoint white stays white — and kept the original vertex-color multiplying material graph. The actual orange clay appearance returned. No exposure, light, material, camera, geometry, cut parameters or source-photo changes; the black failure is retained in history. Source SHA-256 `4251e56caac364866632a54445ddd0862b3cae36a1bc261fbe7032aca249d535`.

## Visual verdict
The neck/shoulder forming line can now actually be read at normal 320 px size. A few shallow short cuts/chipped-looking marks are visible along the belly, especially the lower left. This is a modest useful improvement over the earlier barely visible shader-only marks. The overall ceramic surface is still smoother and more uniform than the real object, and the actual cuts remain shallow/soft at this size. No blinded art pass or physical-shell certification. The preceding hand-formed preview was rendered at 640 px and reduced for this comparison, so the resolution difference remains explicit.

A single unchanged-source higher-resolution 640 px review is worth doing only to see whether the now-visible geometric marks read as believable irregular recesses under the same light; no new parameter alterations.

## Source object
[Metropolitan Museum of Art, Globular necked jar of desert clay, 36.1.109](https://www.metmuseum.org/art/collection/search/552612), Egypt, ca. 3850–2960 BCE, Rogers Fund, 1936, [photo view 1218756](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image). Item explicitly Public Domain and [Met Open Access CC0 policy](https://www.metmuseum.org/hubs/open-access), verified 2026-12-25. Photo for comparison only, never input to shape, texture, or lighting; actual camera/light unknown.
