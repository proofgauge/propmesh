# Local rolled-lip arc-coordinate diagnosis (2026-12-25)

**Art HOLD / not adopted.** One actual 320 × 320 CPU Blender alternate-view render, comparing the retained inner-clay diagnostic with a single local UV correction on the rolled outer lip. Existing global procedural field values, geometry, height, intrinsic colours, roughness, inner field, camera and B light/stage are unchanged. Old v coordinate based on z alone may compress/elongate surface detail where radius changes on the crown. Trial derives an approximate local rolled section from the existing authored geometry in 72 circumferential bins, uses a smooth interpolated r/z arc coordinate on the outer rolled margin and fades it back into the unchanged lower neck/inside. No copied surface data, painted shadow, historical measurement or new mesh. The panel at right is an unchanged studio reflector.

- Actual `rim-arc-uv-320.png` — 160233 bytes, SHA-256 `963438e86316ffdbe2b0d23dd6c7c8f3373bd55459041d954fa5007cc1f7f37e`.
- Executed source `render_rim_arc_uv.py` — 41458 bytes, SHA-256 `d9d810e5e8ad6f94f3aea43d993c367425c0670017e2d22e378b29bed587c3c5`; actual 14.99 s render (not end-to-end benchmark). Previous local authored inputs required; no production asset claim.
- `diagnostic-comparison-320.jpg` — SHA-256 `127db5fb45d91d1f05b39327f9420ce2f7eb5fcee9726faacc52c62147f0b67a`. Matched actual 320 old/new same alternate camera, material field values, geometry, B light. Same mouth crop nearest-neighbour ×2, with no further edits.
- [Prior inner clay 320/640 diagnostic and exact source](https://github.com/proofgauge/propmesh/tree/e0cfb4ce21ab2a5adad190a5ab608f9259aeed53/research/visual-inner-clay-field-20261225) preserved.

Visual judgement: the new rim may be minutely less striated in a few places or simply show changed local texture orientation, but the whole view and even matched mouth crop do not demonstrate a clear practical visual gain. Upper-neck longitudinal bands remain. No obvious new ring, but no meaningful acceptance. This trial does not confirm that local arc coordinate was the dominant cause. Keep better-established prior inner-material candidate, no 640 render and no extra mapping retunes in this trial. Consider a different cause before any next change.

Worst remaining observations:
1. Fine stripe-like appearance of the rolled lip and upper neck still visually suggests overly regular or elongated detail.
2. Real exterior reference shows more varied rough clay and wearing marks than the authored pot; actual historical interior remains unknown.
3. The alternate angle reveals the aperture and wall shape but also the studio card at right; composition and production use are separate from object art. Overall acceptance remains held.

Reference used in earlier side-by-side: Metropolitan Museum of Art, Globular necked jar of desert clay 36.1.109, Rogers Fund, 1936, [object](https://www.metmuseum.org/art/collection/search/552612), [Open Access/CC0](https://www.metmuseum.org/hubs/open-access), read 2026-12-25. Photo is Public Domain, shows no interior, not included in this specific diagnostic or used to construct any material/geometry/light.
