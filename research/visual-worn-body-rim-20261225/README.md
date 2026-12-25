# Propmesh — worn body and lip visual trial (2026-12-25)

**Verdict: HOLD, stop further grain-only tuning.** One actual 640 px Blender Cycles CPU preview; same original shoulder geometry, A17-S material baseline, stored camera, soft B lighting, 32 sample cap and seed as preceding visual trials. Actual render 53.253 s, SHA-256 `2684e715ddc5fbf4cfdb849785009cf7cb5c35835c78b273c03b286846974eb0`. No render repetitions or production adoption.

![Museum reference, earlier A17-S, sparse recess and worn body/lip renders](comparison.jpg)

[Original rendered image](worn-soft-front-640.png) · [Exact executed source](render_worn.py) · [Earlier material preview](../visual-museum-comparison-20261225/a17-s-soft-front-640.png) · [Previous sparse recess](../visual-sparse-recess-20261225/marks-soft-front-640.png)

The three renders use the same camera, geometry, light and resolution. The comparison only crops and scales to equal apparent jar size; the photographic light/camera remain unknown.

## Visual assessment
- Two subtle dark mottled/gritty regions on the upper body and more grain at the mouth now appear, confirming a visible local treatment. The body patches nevertheless look like discrete stippled dots rather than the irregular broken/clay-grain texture in the real jar.
- The vessel still appears unusually smooth and uniform in color and broad surface; it does not exhibit the real fragmentary abrasion, sharp shallow gouges, small irregular holes, or overall surface hierarchy. The lip remains machine-like despite some added grain.
- No meaningful overall improvement from the earlier A17-S view. Subjective quality remains around 6/10; no independent formal art pass.

This exact visual-only source uses an own authored object-space material weathering field, six body and four lip worn patches plus uneven lip grain, intrinsic pigment/roughness and shader bump. No image-derived textures, no baked light or shadow, no new geometry, no source photograph copied into the model. It uses previous private research GLB, A17-S map/assignment and B-light helper; no standalone commercial release or guaranteed physical dimensional correspondence.

## Reference
The Metropolitan Museum of Art, [Globular necked jar of desert clay, 36.1.109](https://www.metmuseum.org/art/collection/search/552612), Egypt, ca. 3850–2960 BCE, Rogers Fund, 1936; photograph [view 1218756](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image). Museum item explicitly Public Domain, [Met Open Access policy](https://www.metmuseum.org/hubs/open-access) CC0/unrestricted commercial use, verified 2026-12-25. Reference solely for comparison.

## Next method: workmanship geometry, not further grain tuning
Retain the stable old material. Try one hand-formed silhouette/rim/neck transition and lower foot prototype with restrained asymmetric workshop variation, using authored changes to the existing mesh, keeping the original research asset untouched. Evaluate one actual preview under the same light. Earlier held candidates remain separate; no merging to main.
