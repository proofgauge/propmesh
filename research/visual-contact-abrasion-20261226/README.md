# One controlled curved-clay swept contact trial — HOLD

2026-12-26 JST. These are two actual matched Cycles 320×320 renders, not a production model or a pass. The retained midpoint jar remains the candidate; this intervention is rejected and the wear family is stopped. No main change.

![Actual A/B and two comparison crops](comparison-320.jpg)

## Visual observation versus authored hypothesis

The two exterior views of the Metropolitan Museum of Art's jar (36.1.109, Rogers Fund, 1936) show distinguishable scratches, grains/pits and locally nonuniform areas, especially on the lower belly. The actual cause of the darkness and unevenness cannot be determined from photographs: contact/abrasion, firing, soil and other histories are not diagnosed. No physical scale or lighting calibration was obtained.

Source: [Met object 552612](https://www.metmuseum.org/art/collection/search/552612); [Open Access policy](https://www.metmuseum.org/hubs/open-access). Both exterior reference images are marked Public Domain / CC0, verified on 2026-12-25. The crops are enlarged for visual comparison; no reference photograph or data was used to generate the model, textures, or lighting.

The one authored experiment starts from the exact prior midpoint geometry/material source and uses a single finite-width gently curving sweep over the old convex body. The contact is approximated by restricting removal to reachable positive asperities of the existing physical relief height field; the existing valleys are not filled. Contact geometry and trajectory sizes are ours, not archaeological measurements. Existing base RGB, medium physical incisions, actual mesh, other surfaces, lighting and camera are unchanged. Existing matte roughness decreases locally only in relation to removed asperities. No new random pores, discoloration, white rims, artificial shadows or copying. The sub-mm relief is in shader Bump, not actual new mesh displacement.

A and B use identical authored 50 mm near-camera framing, one neutral area light, CPU Cycles 4.3.2, 2 threads, 32 samples, same seed. Actual intervention: 14,100 relief texels removed, max 0.148 mm in existing height map. A elapsed render 18.938 s; B 19.964 s, plus common source generation. Both raw PNGs are retained.

## Judgment

HOLD. B has slightly smoother localized central clay relief, but actual 320px A/B shows no clear improvement in recognizable historical surface wear. It would not justify more smoothing, stronger contact, whole-object 640 render or adoption. Existing midpoint 7.0/6.9 subjective reviews remain HOLD and unchanged.

Three outstanding visual issues, worst first:

1. Real object has stronger spatially heterogeneous surface history; the procedural material is still comparatively uniform. Photo colour/lighting and the actual causes are unknown.
2. Real short scratches, irregular mineral grains, exposed pits and other readable marks are more distinct and varied at close range.
3. Current overall form still has a comparatively regular neck/shoulder and rim; no further geometry trial was tested in this comparison.

## Reproduction

The archived runner reads existing retained local research source and pinned artifacts; the exact generated Python is saved as well. No dependency or third-party assets were added. It refuses output overwrite; requires the existing Blender 4.3.2 research environment and old research assets. Example:
```sh
blender -b --python-exit-code 1 --python run_contact_abrasion_pair.py -- ROOT OUTPUT_A.png OUTPUT_B.png
```
where output files share an existing fresh output folder.

Prior relative-best archive: [midpoint full](https://github.com/proofgauge/propmesh/tree/a4a231f190947ad59ff36afa916b47c0c69441f2/research/visual-neck-join-midpoint-20261225) and [front benchmark](https://github.com/proofgauge/propmesh/tree/fcf889f4936caeec5dbaad6785f3e230dd71993e/research/visual-midpoint-front-benchmark-20261225).

| Artifact | SHA-256 |
| --- | --- |
| contact-A-320.png | 3bf8f3657e071306aafb0aca8bf400b3f85d65a3ee825483baa963a95ceda810 |
| contact-B-320.png | bbded07a0f8f7d9023ceeb4c4ea9f57e4c801d13452035060e6146eed2a6619a |
| generated_contact_abrasion_pair.py | d938da12c9781ad8ca6fc0fb436e484c0764a7a7d0151a26e9550113a964a2b9 |
| run_contact_abrasion_pair.py | 9ed479421aac9244ce31a56d7926164ddf62332cd4b7ae67c4085d64cd55aaac |
| comparison-320.jpg | 822b829b37fac1f9fde12388809bde4043f6251b1a2e0f565b2aca0d4f0e65cc |
