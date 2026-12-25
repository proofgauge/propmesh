# Independent 320px width-gate readback

Stored lower58c339c8… and candidate50904dd01…: 28,965 chart vertices at y≤.180m exact, all Y/Z/index/UV/color bytes exact. 56,605 wholly-below-cutoff triangles unchanged; 618 changed triangles cross the cutoff (min y=.177940905m). Do not imply every continuous surface point below .180m is invariant; the original low-belly/ground diagnostic region is much farther below.

All actual PNG/reference hashes checked. Three strict width-mean regressions are attributable to one/two integer contour pixel changes after thresholding (therefore fixed original HOLD):
- front threshold30: widths 81,78,80,91,96,99,99 →81,79,79,91,96,99,99; mean error +.056948px.
- reverse threshold30: only rim .94 width96→97; mean error +.135468px.
- reverse threshold36: only neck .88 width78→79; mean error +.142857px.

Independent nominal actual orthographic triangle-edge intersection at those row heights (diagnostic, not a new render): front neck actual projected width deltas +.024084/.016253/.007359px; reverse −.023889/−.013492/−.008898px; lip ~0. Max absolute ideal normalized q delta .024816px. Threshold24 reverse height changes238→239px, shifting sample rows; analytic sampled width can shift up to1.639px. The measured raster width has integer/normalization sensitivity. These facts do not reverse the preregistered result or justify a posthoc tolerance. Future experiments should predeclare analytic projection/coverage measurement plus independent actual images. No 640 candidate render, geometry retry, or full art adoption.
