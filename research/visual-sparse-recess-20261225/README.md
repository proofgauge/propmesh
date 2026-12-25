# Propmesh — sparse local clay-recess visual trial (2026-12-25)

**Verdict: HOLD.** One real 640 px Blender Cycles CPU render, 32 sample cap, same stored camera and soft B lighting as the preceding A17-S visual preview. Actual render time 38.593 s. No re-render or production integration. Geometry remains the existing shoulder research mesh. This is a visual experiment, not a physical or historical calibration.

![Real pottery, previous candidate and new sparse-recess candidate](comparison.jpg)

[New original actual render](marks-soft-front-640.png) · [Previous actual A17-S 640 preview](../visual-museum-comparison-20261225/a17-s-soft-front-640.png) · [Exact executed source](render_marks.py)

The previous and current renders have the same framing, geometry, light, resolution and sampling configuration. The display comparison resizes the museum photo and both renders to equal apparent jar height; no color retouch. The museum photograph's camera and illumination are unknown.

## Visible outcome
- A few subtle short dark traces are now visible around the central/left belly. Their presence is a small useful change, but they read as soft smudges at normal viewing size, not convincing crisp short recesses or chipped pits.
- The real jar still looks much more naturally varied: scattered broken pores, sharper tool traces, patches of exposed grain, and a noticeably gritty lip. The new render remains overly uniform orange clay with smooth rim and shoulder.
- Shape and lighting remained unchanged. Subjective visual quality is around 6/10 and not a clear enough improvement to adopt. No blinded pass is claimed.

The candidate adds one authored sparse-recess package: 10 short irregular grooves and 20 small pits grouped on the existing A17-S target band, with local intrinsic pigment darkening, increased roughness, and shallow height connected to the original shader normal via a Blender Bump node. It is virtual surface relief, not drilled geometry; values are authored, not measured ancient damage. No source-image texture, painted lighting/shadows, or AO baked into color. Existing A17-S target excludes the rim and neck.

Generated own material maps: [base color](marks-base.png), [metal/roughness](marks-mr.png), [16-bit height PNG](marks-height.png). Exact source uses existing private own research shoulder GLB, previous maps/material assignment and B light helper, which are not all distributed here. The prior sources and HOLDs are preserved.

## Real object and reuse terms
The Metropolitan Museum of Art, [Globular necked jar of desert clay, object 36.1.109](https://www.metmuseum.org/art/collection/search/552612), Egypt, ca. 3850–2960 BCE, Rogers Fund, 1936, [reference view 1218756](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image). Item is explicitly Public Domain; [Met Open Access policy](https://www.metmuseum.org/hubs/open-access) makes its public-domain images available under CC0 including commercial use. Verified 2026-12-25. Reference image used only for visual comparison, not in generation.

## Next design (not yet executed here)
Do not just amplify all dark marks or add uniform random noise. Try one sparse worn-surface treatment: a few larger, irregularly bounded exposed-clay patches with locally changed grain/roughness and small chipped recesses, including an independently authored finer patch treatment on the currently too-smooth rim. Retain the body shape and compare one actual still under the same camera/light.
