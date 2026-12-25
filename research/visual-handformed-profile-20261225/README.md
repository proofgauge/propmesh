# Propmesh — one hand-formed-profile visual prototype (2026-12-25)

**Shape checkpoint: modest improvement in this view; full artwork HOLD.** Actual one-image 640 px Blender Cycles CPU preview, same stored camera and soft B lighting, same A17-S material, sample cap 32; 44.208 s render. No retuning or production integration.

![Reference and two same-camera render profiles](comparison.jpg)

[Actual new image](handformed-soft-front-640.png) · [Executed source](render_handformed.py) · [Previous A17-S render](../visual-museum-comparison-20261225/a17-s-soft-front-640.png)

The museum image is scaled to the previous apparent jar height. Both rendered views use the exact same image framing/crop; the new shape is not separately size-normalized. Photo lighting, viewing angle and physical calibration are unknown.

## Visual assessment
- The new body is subtly taller-looking and narrower (height essentially held), and the bottom sits slightly more broadly/flatly. This is closer to the hand-formed, egg-shaped silhouette of the reference than the previous bulbous body.
- Some lip asymmetry is visible. The subtle neck crease and broad shallow hand-tool dents are still hard to see from the front, whereas the real pottery shows a clear neck/shoulder joining line and several short interrupted rough incisions.
- Overall surface and material still look too uniform and smooth. No bad deformation is apparent from this one front photograph-like view, but neither other views nor actual physical shell certification were performed for the changed preview. Subjective overall visual impression about 6–6.5/10, artwork HOLD. Shape alternative is worth preserving for future work, not merged.

## Scope
The actual source performs one small authored deformation of the native imported old mesh for the preview only: local narrower body, subtle asymmetric shoulder, broader/flattened base, shallow irregular neck crease, mildly altered lip cross-section and five restrained tool-smoothed geometric dents. It retains its original topology, existing UV and A17-S material. The renderer adjusts normals to follow the new shape; no photographic texture or copied geometry was used. The original GLB and old material assets are unchanged on disk. Actual reported maximum vertex movement was about 3.93 mm (preview sanity, not a scientific collision or archaeological validation). The exact executed driver depends on existing private research source data; no distributable new GLB has been produced. This is a deliberate method change after three surface-only attempts were held.

## Reference
The Metropolitan Museum of Art, [Globular necked jar of desert clay, object 36.1.109](https://www.metmuseum.org/art/collection/search/552612), Egypt, ca. 3850–2960 BCE, Rogers Fund, 1936; [view 1218756](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image), Public Domain, [Met Open Access/CC0 policy](https://www.metmuseum.org/hubs/open-access), verified 2026-12-25. Used as a visual source only.

Next method to consider separately: actual resolved short V/U-shaped tool incisions and a few irregular chipped recesses, along with a more legible hand-formed neck seam, on the chosen stable geometry with held material. No repeated grain-only tuning.
