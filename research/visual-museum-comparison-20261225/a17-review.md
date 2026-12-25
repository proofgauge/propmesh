# A17-S single-image visual trial — 2026-12-25

**Art verdict: HOLD, roughly 6/10 (subjective visual impression, not a formal blinded score).** The root rendered this one actual 640 × 640 front view, Blender 4.3.2 Cycles CPU2, 32 sample cap, fixed seed 20261225 and the established soft B lighting. Actual render elapsed 45.115 s, image SHA-256 `f1638aa526a0d92cda8ad5472c300f2229a2dc500e83fafbd7baac05cc964f9f`. No other render, retune, proof loop or production adoption.

![New material compared to real museum pot at equal apparent height](a17-vs-met-640.jpg)

[Original actual 640px preview](a17-s-soft-front-640.png) · [Exact executed compact visual driver](render_one.py) · [Previous visual comparison](comparison.jpg)

Museum photo: [The Met, Globular necked jar of desert clay, 36.1.109, ca. 3850–2960 BCE, Egypt, Rogers Fund, 1936](https://www.metmuseum.org/art/collection/search/552612), view [1218756](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image). Item marked Public Domain; [Met Open Access policy](https://www.metmuseum.org/hubs/open-access) CC0 confirms unrestricted commercial use. Verified 2026-12-25. Equal apparent height 460 px, crop/resize only, no grading or texture retouch. The real camera and lighting are uncalibrated and unknown.

## Worst remaining visual issues
1. **Surface hierarchy:** the real jar has irregular dark pores, short tool/scrape traces, exposed grains, and scattered localized abrasions. The candidate shows some light flecks and mildly varied grain but still reads as uniform orange clay, with little convincing short recess detail.
2. **Volume and light:** soft light improves the old harsh horizontal band, but the lower right and under-lip remain broadly dark and smooth. The museum light cannot be assumed identical.
3. **Pottery form:** the broad proportions are close and the rim has some variation, but the candidate still appears slightly wide, the throat and shoulder unusually smooth, and the lower form/edge wear too regular.

The earlier 320 px image and the actual 640 px candidate differ in resolution; more visible flecks alone are not a controlled material improvement. No independent historical/artistic pass is claimed.

## Material and reproduction scope
The driver imported the existing research shoulder GLB (SHA-256 `1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed`) once; reused stored actual imported mesh position/loop order and saved target-face material assignments (22,045 faces); cloned the surface material using own A17-S candidate base-color and roughness maps, retained the original normal texture and existing Blender renderer-only G orientation adapter. Geometry unchanged. The driver relies on private, already existing research input assets and B soft-stage helper; they are not redistributed here. Exact driver SHA-256 `1ce609ea392674092a64dd6e314828b06b9b9b25fa082318aa44501594b72f12`. No claim of a standalone distributable asset.

**Next one visual change:** sparse localized, asymmetric short recess/scuff and tiny pit detail with intrinsic pigment/roughness linked to a shallow height/bump map (no painted lighting or shadow), same current geometry and 640 camera/light. This is a future trial, not a completed improvement.
