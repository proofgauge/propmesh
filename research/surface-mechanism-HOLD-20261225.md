# Surface mechanisms after lower-shape relative GO

# A8 covariance mechanism — numerical PASS, art HOLD
2026-12-25 JST. One old lower geometry A and one B color-only candidate.
Actual B SHA58d0c45bfcadbd5226547f66a5bba888d4e3205ff1fd8d9a01220849122e07a2,
preflight original build evidence preserved separately from render
evidence. All old glTF binary bytes exactly preserved; only appended
baseColor map reference changes. Linear RGB mean shift max6.27e-6,
Y RMSE .00070469, total chroma RMS .03121992→.03124422, two axis
shares .50126/.49874, abs correlations ≤.03941, spectral discrepancy
.02550, gamut shortening .0833% texels. All predeclared gates passed.
Actual 4 native320 full jar renders in 21.148s wall, same camera/lights/
geometry/normal and roughness. Direct review of both directions:
candidate introduces broad oversaturated yellow/pink/green patches,
reads like dyed surface, not fired clay. This is a clear artistic
regression despite matching statistical energy and luma. Preserve
A8 failure, do not adjust balancing amplitudes or use B as baseline.
This mechanism is not a measured mineral or historical pigment recipe.
Next independent question is whether *correlated* hue-lightness
firing direction based on published colorimetry improves without
inventing arbitrary rainbow directions. Keep lower exact shape and
old material for the next test.

Independent readback (no new renders): actual original binary prefix
5,812,284 bytes exactly equal; JSON only material-reference and added
bufferView/image/texture/length changes. Independent full-FFT spectral
error2.6053% (<4%). All 4 image hashes, baseline render image pixels
bitwise same as prior. Matched normalized central ROI Y MAE .94/.94
display levels, RGB MAE5.10/4.30; chroma G-.5(R+B) 2–4px band
A .063/.054→B1.757/1.623, ref .442/.458; 4–8px A .041/.035→
B1.853/1.711, ref .314/.342. Chroma became far too patchy while
fine luma remains below reference. Independent art HOLD: decorated
surface, not clay, no adoption/retune. Prior lower reference unchanged.


# A9 correlated firing-trend comparator — numerical PASS, art provisional HOLD
2026-12-25 JST. Distinct source correlation from original lower
reference, not A8 amplitude tweak. Exact candidate SHA
f785f320b81ba69040789e8d49ccf123bf986721d0a901bc97ba44e1f525429b.
All old binary bytes exact; only appended baseColor texture reference.
Source ΔLab proxy -3.90/+7.63/+5.74 (De Bonis 2017 SO other
clay and different observer; signs/slopes only, no source color
absolute transfer or historical firing estimate). Own broad L driver
RMS .8272, exact pre-quant L, highpass reconstruction max2.665e-15,
no out-of-gamut pixels, actual linear Y RMSE .00060533,
mean Lab change +.00491,+.00889,+.01078, max mean RGB delta
.0006713. All predeclared gates PASS.
Actual 4 native320 CPU2 matched full jar images wall19.997s.
Fixed central ROI display-channel MAE2.01/2.067, luma MAE
.615/.621, no max-channel difference>10 levels. No A8 rainbow.
Direct front/reverse review: color differs gently in reddish and
muted orange broad patches; physical restraint improves over A8
but the original lower comparison already has plausible muted color.
The real object's fine irregular granular texture, pores, scrapes and
worn material remain absent. No decisive naturalness/texture gain;
independent art review pending. No repeat, no production.

Independent verification: 1,048,576 texels rederived with independent
Lab equations exactly same quantized RGB bytes; actual old binary
prefix5,812,284B and old PNGs/material/geometry unchanged. Actual
quantized L* RMSE .06730/max .17970. Our highpass addend was preserved
before quantization but Gaussian isn't projector; actual recomputed
highpass a*/b* difference RMS at sigma1 .0826/.0936, sigma4 .1539/.1585,
sigma16 .5720/.4508. Four files exact; old lower PNG pixels match
preceding copy. Independent normalized apparent 176px width center
ROI RGB MAE2.074/1.998, Y .609/.571. Green-relative 2–4px RMS
A .063/.054→B .143/.142 vs Met .442/.458; 4–8px .041/.035→
.277/.259 vs Met .314/.342; 8–16 B .432/.394 exceeds Met .247/.293.
Fine luma .5–1px A1.076/1.057→B1.071/1.053 remains below Met
1.558/1.791. No direct source calibrated fit; actual optical
conditions differ. Independent art HOLD: muted color much more
plausible than A8 but no meaningful surface/aging improvement relative
to original; stop color-only route. Maintain lower accepted shape,
do not combine this with any future pore effect.


# Numeric 3-D pore comparator actual readback — HOLD for physical reference/appearance
2026-12-25. One predeclared numeric trial only, no rendering or new dependencies. Source and physical scope as PLAN.md. Run CPU1 (all thread env variables1), 8.750747s wall, 8.675029s process CPU, maxRSS187.082MiB, actual graph extraction within budget. All eight analytic controls passed. No repeated trial, no tuned porosity beyond prescribed matched marginal.

Large pilot 1.92mm cylinder, 5,561,856 ROI voxels, both A/B exact1,696,366 void voxels (30.49999856% by construction). Half cylinder uses same field/cutoff; φA30.6021%, φB31.0494%. These are authored voxels at 10µm pitch, not actual reconstructed CT grid.

| ROI | Connectivity | A ROI-boundary-touch % of void | B ROI-boundary-touch % of void |
|---|---|---:|---:|
| Large | 6 | 22.1939 | 99.5018 |
| Large | 18 | 99.8252 | 99.6656 |
| Large | 26 | 99.9913 | 99.7252 |
| Half | 6 | 36.4296 | 99.5264 |
| Half | 18 | 99.8207 | 99.7449 |
| Half | 26 | 99.9920 | 99.7959 |

6-face B has 1,355 components vs A314,563, one z-spanning component containing 99.1717% of void vs none for A; B largest1.682315mm3 vs A.024680mm3. B 6-face boundary-connected 30.3480 vol% (not surface area) and closed .15196 vol%, ratio199.7059 far greater than source mean20.3; source's actual segmentation, ROI size and connectivity rules not known. Neither model reproduces source network. B advantage sign reverses with 18/26 neighbours (edge/corner connections), so predeclared uniform advantage false. Correlation robustly changes morphology with the specific six-face rule; not a physical match across rules. No retune to source 29%.

Large synthetic z=0 plane void area fraction A31.0653%, B30.7512%, 4-connectivity opening components A3,695 and B234; middle plane30.6856%/30.6234%. These are synthetic body cuts only, not actual exposed ceramic surfaces or real exterior hole measurements. Analytic control of 10^3 box with 296 connected cells and just one mouth verified exact 29.6% bulk accessible vs 1% top plane.

Central 64^3 cube graph only, face connections and authored watershed (distance to solid centers, crop boundary treated as solid). A 80,141 void, 15,430 connected components, 15,449 pore basins, 19 edges, mean degree .002460, isolated-node fraction99.8123%; B82,059 void, 58 components, 1,637 basins, 4,050 edges, mean degree4.94808, isolated3.2987%. B graph resembles a connected network under this extraction but is NOT Dragonfly's pore graph, nor evidence for source Table5 topology. The connected-component bounding-box extents are only geometric bounds, not exact Feret. Source graph max/mean/SD and isolated counts cannot identify covariance, node placement, throats or true surface. Pilot volume and segmentation differ; no archaeological reconstruction, no artifact/visual quality claim, no material adoption.

Exact immutable actual products: PLAN SHA2566ca4b4d462c5b10a9dca06407aedaad1c17aecd7db6a26f244c372b8baf56551; probe bac269df013fd7215f0b2a3fb62e3f46d54fca55ef0ed76e45b8a2ee8cc0fe3b; actual-volume dc32f27d27117a0a96671ef9e8fbc41c03113b95b19c835c642645b87cc950b1 (77,858,008 B); actual-graph bd96fd6492d46c885fd737c064834c229d07519030bd74af383b684c4fce8974 (4,621,638 B); evidence 7ddf413ee08c3bfa05f361c3e93ecb00cc6b7e47b7d6145fc225ec9c99bae21d. All read back exactly. Separate read-only verification of saved arrays (source verify_saved.py preserved from inline check) used direct threshold/ROI, independent ROI face boundary and flood propagation 12/12, graph partitions/marker IDs/volume and independently assembled graph shared-face counts 2/2; 4.805s measured Python wall, exit0. No stochastic generation, simulation or rendering during readback. This resolves all numeric extraction tests within scope only. Physical and artistic HOLD, no next parameter trial.
