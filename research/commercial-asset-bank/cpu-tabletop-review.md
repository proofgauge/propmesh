# Local CPU tabletop composition — independent review

**2026-12-25 JST. Technical composition demonstration only; modern neutral static arrangement.** Not an ancient reconstruction, not a commercial-production quality pass, not a legal clearance, and not a licensed-source exception for Bible-props. This research note contains scalar evidence and source links only; no original asset, texture, photo, or derived image is published.

## Source objects and measured integration

Four independently verified 1K glTF packages from the existing eight-item CC0 cache, no new media acquisition. Source policy: [Poly Haven CC0 license](https://polyhaven.com/license); individual original-asset records below. Credit retained voluntarily; exact package metadata/receipts and original SHA-256 records remain in the separate authorized private cache.

| Original asset | Creator and source | Native dimensions in Blender, m (X×Y×Z) | Original glTF triangle count |
|---|---|---|---:|
| Wooden Table 02 | Serhii Khromov · [source](https://polyhaven.com/a/wooden_table_02) | 1.134417 × 0.706025 × 0.799543 | 196 |
| Antique Ceramic Vase 01 | James Ray Cock · [source](https://polyhaven.com/a/antique_ceramic_vase_01) | 0.255030 × 0.255030 × 0.439553 | 9,408 |
| Wicker Basket 02 | Kuutti Siitonen · [source](https://polyhaven.com/a/wicker_basket_02) | 0.346917 × 0.254451 × 0.200458 | 17,850 |
| Wooden Bowl 02 | Kuutti Siitonen · [source](https://polyhaven.com/a/wooden_bowl_02) | 0.130713 × 0.124540 × 0.073098 | 4,666 |

Total original asset geometry: 32,120 triangles, 18,150 exported vertices, 5 mesh primitives; additional studio floor is original simple geometry. Original models remained unscaled, unrotated and unmodified; only top-level imported object-group translations placed the three props, preserving relative child transforms and source shaders. No simplification or rebaking. The basket and its lid are a single authored two-mesh arrangement for this test; their relative contact/structure is not a new validation.

In Blender 4.3.2 the actual table maximum height was 0.799417734 m. Its central flat two-triangle projected rectangle was approximately X ±0.529725 m and Y ±0.315529 m. The three prop XY bounding-box centers were set to (−0.28, +0.06), (+0.25, +0.06), and (+0.02, −0.18) m respectively; their minima were translated to 1 µm above the table's maximum vertex height. Floor plane 1 µm below the native table minimum. The independent dry import used the same positions and verified the actual world-coordinate geometry and vertical ray casts to the table triangles.

| Prop | Clearance to central flat rectangle | Bottom-near vertices (≤0.1 mm above prop minimum) | Min vertical gap from actual table ray hit |
|---|---:|---:|---:|
| Vase | 122.210 mm | 48 | 1.073 µm |
| Basket | 106.267 mm | 2 | 1.132 µm |
| Bowl | 73.259 mm | 16 | 1.132 µm |

Pairwise separating-axis AABB gaps (vase/basket, vase/bowl, basket/bowl): 229.027 mm, 107.128 mm, 50.505 mm. Each item remains inside the flat-top rectangle and above the table maximum. The positive micrometer-scale clearance avoids numerical overlap; it is an intentional nearly-contacting placement, not exact physical contact, friction, balance, or a simulation. AABB separation proves no interpenetration **between the newly placed separate prop groups**; it does not prove self-contact or the original basket/lid arrangement. The two near-bottom basket vertices warrant particular caution for load/stability claims.

## Actual CPU image and independent visual readback

An actual offline Cycles CPU render was performed and then independently opened, visually inspected and verified with PIL. **640×480 RGB PNG, 16 samples, 2 fixed CPU threads, seed 42, no denoising/adaptive sampling, bounce limit 6, AgX, orthographic camera, three broad area lights and neutral rough floor/world.** The actual script asserts online access off and disables automatic script execution. Camera direction normalized (2, −3, 2.1) from the composition center; camera fit gives 15% projected margin; exposure/materials were not tuned for a desired period or photorealistic look.

- Actual render wall time including PNG save: **15.574688735 s**, root execution result/log. The Cycles progress log reports maximum displayed memory peak 99.16M; this is not process-level peak RSS. No repeated benchmark or LOD comparison.
- Image length 546,368 bytes; local image SHA-256: `10175051484d34cd06b9c89bc0f5edbd8b2ab27af9bcffe9f7b561b1cd8c6336`. The PNG is intentionally not included in this branch.
- Source script SHA-256: `a8a470ede6aff4816ca7f9a19ea7a19f92a3062beadbc0bed17275e3365629ad`. Render log SHA-256: `fb18ae168b891700bbf27b0211a8cd7fdb67a32e951d191304fdfa129fc11013`. Both refer to local research evidence, not files distributed by this note.
- The original asset hashes used by the renderer matched after completion. Independent read-only re-verification after the render covered all 40 files across all 8 cache packages (14,564,682 bytes), actual provider MD5/size and receipt SHA-256 matches, no unexpected dependencies or symlinks.

The image shows a wooden table at coherent real-world proportions, a tall white-and-blue vase on its left, a light woven basket and propped lid on its right, and a small reddish wooden bowl toward the front. Each object is legible and distinct. Contact shadows, visible floors, and the common light model make the scene spatially coherent at this scale, with no obvious floating or newly introduced visual interpenetration in the one chosen view. The independent placement evidence is numerical; this visual observation alone cannot certify all contacts or views. No historical identity is implied by the vase's modern-looking decoration or the other objects.

### Three worst visual limitations (worst first)

1. The table surface shows broad bright gloss and strongly visible speckling, giving a wet/plastic impression rather than reliably dry wood. Distinguish source roughness/material behavior from low-sample Monte Carlo noise with a matched-light comparative render; do not alter the source preemptively.
2. The neutral background/floor and contact-shadow penumbra contain obvious grain from the low-cost 16-sample configuration. In an approximate smooth background patch (x=28..87, y=28..87), adjacent horizontal 8-bit RGB-average absolute differences had median 1.667 and p95 5.333; this is a local spatial-variation proxy, not a true stochastic-noise estimate because gradient and renderer reconstruction are not isolated. A matched higher-sample comparison is needed.
3. The 196-triangle table's simplified leg/edge geometry, wicker detail, and tiny wooden bowl rim are not convincing in a production close-up at this resolution. The original bowl shows a small rim opening in the separate preview; do not invent a repair without provenance. The basket/lid is correctly recognizable but fine fiber/contact detail is unresolved. The single static orthographic composition lacks narrative/lived context.

**Judgment:** successful low-cost technical integration of four locally available real CC0 asset packages; useful as a reproducible neutral scale/contact/material composition test and proof that local cache import can feed a CPU renderer. **HOLD** for commercial-production art quality, ancient authenticity, close-view quality, third-party rights approval, material realism, and repeated performance or decimation acceptance. Future work should compare matched sample counts, preserve light/material controls, and validate approved scene-specific visual quality rather than increase asset counts or adjust historical claims. No paid operation, account acceptance, source-file changes, raw redistribution, or integration into main occurred.
