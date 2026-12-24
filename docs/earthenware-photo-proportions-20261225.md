# Photo-guided proportions diagnostic — 2026-12-25 JST

User requested evaluating reconstruction from images. Both official public-domain
Met 36.1.109 photos were retrieved as 800×1000 catalog images for local reference only,
https://www.metmuseum.org/art/collection/search/552612 . No museum image bytes,
texture or third-party mesh included in repository. They are two uncalibrated views;
neither metric reconstruction, true camera poses, nor hidden cavity can be recovered
from this alone.

Measured approximate 2D visible silhouettes, RGB R−B thresholds 25/30/35, R−G
at least max(8, threshold/2); largest connected foreground, interior fill. Ratios
normalized by detected image height. At threshold 30:
- Met view1 W/H .779; widths at normalized height from bottom .10/.25/.50/.75/.90/.96:
  .552/.714/.767/.564/.339/.411.
- Met view2 W/H .772; widths .541/.709/.766/.550/.334/.395.
- Actual current V5+desert textured front Blender render W/H .758; widths
  .512/.701/.754/.560/.323/.407.
Threshold25–35 stable approx W/H 0.778–.779, .769–.772, .758,
but threshold20 incorrectly includes a little more background and varies significantly for museum images.
Camera pose, lens, exposure, and segmentation are unknown/different: these are comparative image
ratios, not actual diameter, height or a traced mesh. They suggest future examination of the lower
belly width versus height and neck width; do not blindly fit the silhouette or claim the shape
from these two views is fully reconstructed.

For genuine photogrammetry, COLMAP CPU feature extraction/matching and sparse structure are
supported, but its dense stereo stage requires CUDA or a separate implementation: official
https://colmap.github.io/tutorial and https://github.com/colmap/colmap/blob/main/doc/faq.rst .
Meshroom CPU-only draft meshing is less detailed: official
https://meshroom-manual.readthedocs.io/en/latest/getting-started/requirements.html .
Current cloud environment has no colmap, pycolmap, cv2 or open3d installed; no new dependency installed.
Bonn archaeological raw photograph archive Inv30 uses CC BY-NC-SA, unsuitable for commercial use:
https://doi.org/10.60507/FK2/SBBP9G . Zenodo multimodal ceramic sherd research archive
https://zenodo.org/records/20920595 uses CC BY-SA; suitable for comparative research subject
to terms, not imported into this MIT asset. Need rights-compatible real multi-angle dataset
and a bounded benchmark before choosing an actual reconstruction path; model/texture/photo
copying remains forbidden for the separate bible-props handmade benchmark.
