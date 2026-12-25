# Lower-body geometry-only comparison (320px)
2026-12-25 JST. Based on original Met36.1.109 official photographs
https://www.metmuseum.org/art/collection/search/552612, both locally
inspected, no image/texture/geometry copied. Real calibrated dimensions
and camera unknown. Prior axial and new lower exact GLBs verified.
Fixed scene bounds, mirror front/reverse camera and lights, native
4×320, same Cycles CPU2 16spp seed17; wall18.4143s. No surface edit.
All 18 lower-row comparisons (3 heights × 3 threshold settings ×
2 render directions) are closer to **both** real photographs' apparent
normalized widths. At threshold30 front, widths 5%/10%/20% of height
from bottom change .674/.779/.921 → .577/.698/.868; refs
.582/.709/.869 and .587/.701/.864. Reverse .679/.784/.921 →
.574/.700/.868. This is a screen-space apparent width comparison,
not real size or reconstruction. Largest connected red-brown region
and bbox computed, lower shadow/projection thresholds explicit.
Direct imagery: lower-body is now more ovoid with a narrower bottom,
preserves rim/neck silhouette and material. No obvious heel pinch
in the four actual renders. Relative geometry gain, independent visual
review pending. Overall scene still rough synthetic appearance
(surface too homogeneously brown, dark lower gradient, rim regular);
not an art or historical pass.
Separate independent exact finite-mesh audit passed 79,360tri,
523,940 closed-AABB candidate pairs complete, 0 forbidden intersections.
Exact >.5mm distance between 37,600 outer and 35,680 inner surfaces,
23,217 enlarged pairs; joined lip excluded. All upper positions/N/T
byte identical, UV/color/index/images frozen. Technical GO for this
one mesh, not other seeds or physical construction. Main unchanged.

Independent visual/metric review: all 36 (18 rows against both refs)
improved, 320px mean absolute contour error .0727075→.00617182,
max .09823→.01359. No pinched heel/upper regression. Overall W/H
still too high (.797–.805 vs refs .761–.781), no authentic
granular variation/edge wear, dark lower lighting, art remains HOLD.
Based on this pass, render same 4 views at 640 native (only resolution
changed); 56.066s CPU wall. All 36 comparisons again closer,
mean .0781425→.00621691, max .109759→.0171661. Direct review confirms
narrower round bottom and unchanged upper/texture; no surface art
gain asserted. Maintain lower as comparison best, not production
(main unchanged). Other seeds not tested. Worst three remaining:
uniform surface texture/lack of actual irregular granular wear;
overwide overall profile; overly regular collar/rim/neck and dark
underside transition. No blind-human score, not a historical replica.


## Independent exact geometry proof (scope)
# Propmesh exact finite shell and wall-gap proof (2026-12-25 JST)
Read-only independent verification of three stored production-independent scenic jar GLBs. No generation, retuning, raw asset sharing, repository/main/branch changes, or rendering. Source in exact_shell_proof.py, readback exact 13,953 UTF-8 bytes, SHA256 fce413d89b56903421fbc9bf312355c3988a61133b61fea32758e5fa2e476e3e. Functions only, no implicit I/O beyond supplied file reads. To reproduce from the shared workspace:
```
units(); broad_units(); thickness_units()
for p in ['propmesh-rim-review/base.glb','propmesh-rim-review/axial.glb','propmesh-earthenware-lower-form-research/lower.glb']:
    v,f,h=rd(p); link_check(v,f); assert check_mesh(v,f,h); assert thickness(v,f,h)
```
Input exact hashes:
- base.glb 59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814
- axial.glb a5a2189a57ec59bc812eb3694377c311a87a62b5a46df634729b95a079a70f16
- lower.glb 58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114
- axial and lower stored glTF index buffer bytes identical, SHA 9a2a850ab256becd7768f12bcbdd5bb29a82f75fdda3d91ebcb7454ddff81d2f, 238,080 indices.
- lower build_lower.py 39512a93077c03aafeb48370e0a6a9b5e18144801eea488e2abbebba80ff3b2c; PLAN.md 6e6d65c70e17adf75c167b904ffe0a319e10cd710e9ec5b1f627a63d1c8eab02; build-evidence.json 7fb22935d9ac2cf66055e98a3992445f36f3c134bbc1691cc402a9429c501226.

All actual positions are stored float32 exact dyadic. Weld by numeric point equality (signed zero geometrically equal), all finite and used; common integer coordinate scale 2^139. Every face exact nondegenerate. Exactly 39,682 welded vertices / 79,360 oriented triangles / 119,040 edges; two opposite-oriented incidences per edge, Euler2, every vertex link is one cycle, and connected mesh. Closed inclusive exact power-of-two floor bins (256/m, input f32 cast exact f64, finite |x|<4) ensure every overlapping AABB pair shares at least a bin. Closed endpoint comparison before unique pair IDs; candidate limits fail closed. For noncoplanar nonincident triangles, integer plane side tests and exact rational line-interval overlap. Coplanar nonincident exact 2D projection SAT including boundary touch. Shared edge noncoplanar intersects exactly the edge; coplanar test opposite-side. Shared vertex use other-plane distance signs and exact opposite-ray test; coplanar cone ray test includes boundary rays. Any disallowed contact is failure; legal shared simplex only. Permutation/orientation 72*16=1,152 synthetic tests passed; eight independent brute-force inclusive broad tests including cell boundary; eight exact distance strict/equality synthetic controls.

Actual counts (base / axial / lower):
- Broad buckets 27,814 / 27,847 / 27,100; entries 309,686 / 309,879 / 301,367; raw candidate comparisons 2,184,793 / 2,183,044 / 2,107,242.
- All closed-AABB unordered unique pairs 523,245 / 523,631 / 523,940.
- All three: shared edge 119,040 (118,880 noncoplanar, 160 coplanar), shared vertex 380,960 (12,560 coplanar); respectively vertex plane-side 334,590 / 334,562 / 334,284, opposite ray 33,810 / 33,838 / 34,116.
- Nonincident 23,245 / 23,631 / 23,940: plane-side 15,144 / 15,250 / 15,709, exact line intervals 8,101 / 8,381 / 8,231. Zero forbidden intersections/touches for every mesh. Actual broad+topology-edge+classification wall 11.27585 / 14.17305 / 8.07970 seconds (vertex-link check separately).
- Wall lower-bound exact on predefined 37,600 outer side+base and 35,680 inner side+cavity floor only, transition lip 6,080 faces excluded (source 118 outer, 18 lip,112 inner rings, 160 sectors, same stored indices). AABBs enlarged by conservative dyadic 1/1024m rounded outward. All cross set candidates: 22,436 / 22,436 / 23,217; every single pair certified by exact face-normal projection gap, no edge-axis or feature fallback required. For integer axis n, scale S, projected closed interval gap g, strict >0.0005m iff g>0 and (2000g)^2>|n|² S². All omitted pairs separated along an axis by >1/1024m. Wall 2.25398 / 2.04241 / 3.06362 seconds. All three technically pass exact finite PL self-incidence and >.5mm gap for specified disjoint surface sets.
- Actual lower source geometry has all prior upper source shape/basis untouched; no independent visual judgment here. Finite proof is stronger than prior practical Blender BVH (which misses coplanar and assumed distance-query error), but says nothing about physical clay stress/manufacturability, true surface minimum thickness near joined lip, physical finite-thickness collision of directly adjacent faces, analytic unsampled surface, other seeds/segment counts, or art quality. Not a general untrusted GLB parser; tightly fixed repository-generated GLBs and triangle order, malformed/budget exceeded remain HOLD. Optional exact feature fallback is unit-tested but unused on these actual meshes. No commercial or final artistic pass.


## Large render evidence
```json
{
  "bounds_frozen_from_base": [
    [
      -0.0954383984208107,
      -0.09772039949893951,
      0.0
    ],
    [
      0.09664406627416611,
      0.09886481612920761,
      0.2390013188123703
    ]
  ],
  "ortho_scale": 0.32504179358482366,
  "inputs": {
    "axial": "a5a2189a57ec59bc812eb3694377c311a87a62b5a46df634729b95a079a70f16",
    "lower": "58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114"
  },
  "renders": [
    {
      "file": "axial-+1.png",
      "seconds": 10.216692834997957,
      "sha256": "968c881fc600473ba693e02f11f28bdc13ecb1241988e00cac86629177cf514a"
    },
    {
      "file": "lower-+1.png",
      "seconds": 12.156163497995294,
      "sha256": "1ca477ccc9e70b0cf1883c1cc5ab86193d8b495d793ccf80c7e111c94ceb066e"
    },
    {
      "file": "axial--1.png",
      "seconds": 14.057175645000825,
      "sha256": "11f434e22c502e1e5190d41d263721f37030a5ba1464068caffa0244cec489aa"
    },
    {
      "file": "lower--1.png",
      "seconds": 16.629386732995044,
      "sha256": "9ba4917a7e21882a3351064723bd8f581e25c6bd0126ea28a249ff3469a0fa24"
    }
  ],
  "wall_s": 56.06607267399522
}
```
