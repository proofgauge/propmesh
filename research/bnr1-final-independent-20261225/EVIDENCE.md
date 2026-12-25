# BNR1 final timing-pair independently verified saved output — 2026-12-25
All four 320x320 images, baseline files, source GLB, source/evaluator/serializer manifests, full actual render receipts and raw-per-gate evidence SHA independently verified. Readback 1.614 seconds CPU1; no original evaluator or renderer import/execution, no new mesh/image, no source or old gate changes. Original evaluator failure serialized NumPy int64 and remains FAIL; the independent transport continuation restates same calculated data, its source differs only frozen 5-line prelude and final report call. Original prior failures unchanged. No full commercial or art approval.

Both A images independently parsed with PNG CRC, exact chunk order/payload and original RGBA/IDAT identical except exact five permitted valid Date/four duration tEXt values; no tIME in actual files. Timing stamp consistency, exact value receipts, all other chunks and settings preserved. Original source GLB indexed P/UV and all 238080 actual loop bitangent signs verified independently for each sign. All actual same-sign P/L/UV/N/T/W hashes, graph and pointer/cache before/after and scene witnesses agree across four actual images; only intended G invert graph adds three nodes/six links, old nodes unchanged and original links exactly replaced. Different sign T hashes are deliberately different independently calculated caches; no claim of cross-sign equality. Actual wall time16.844s, no new renderer use.

Independent vectorized triangle pixel-center depth raster sorts by pixel/depth/face (not original incremental loop) and explicit periodic bilinear sampling for authored normal mips. Visible pixels34347/34488; central 13891/13908 directional samples. Level 1 correlation0.8415311374/0.8188220935 and top30 predicted sign0.9880038388/0.9872993051 agree with saved evidence; both level0 and level2 diagnostic values also reproduced. This is a strong local direction-of-effect proxy with simplified illumination, not an actual Cycles per-material AOV, measured photometry, or historical clay map. Prior synthetic AOV proves known component direction. Both old A controls preserve exact old RGBA. All 36 independent contour error samples reproduce the original raw-per-gate numbers exactly, mean both .006171819878964559, all shape, broad, local, and fixed level1 gates unchanged PASS. Broad max normalized luminance difference .0012866667<1/255, local RMS ratios1.0042625/.9984660; band ratios comply; final A/B encoded RGB RMS .00468726/.00421875, changed pixel30398/30134. No interpretation as material spectral measurement.

Direct view of all four saved 320 images: both B show almost the same earth-toned rounded pot as their A controls; the corrected fine local relief follows physically expected direction, but uniform/smooth clay appearance, overly orderly rim/shoulder silhouette and generically digital studio background remain. No meaningful bilateral naturalness gain at native 320, no art adoption, no 640, no source GLB or production changes. Technical renderer-specific adapter proof only, not a general glTF importer bug.

## Independent stdout
```json
{
  "scope": "four saved native320 renders and technical direction comparison PASS, art HOLD; no original evaluator/renderer execution",
  "all_locks_verified": true,
  "render_wall_s": 16.844212591997348,
  "cache": {
    "+1": {
      "A_RGBA_sha": "a8a6b7478665854c2c54378edd0a61b2afe9dabbb6fad6bd1cd04e4e2aa22d40",
      "IDAT_payload_sha": "f44957e11109a49e6ee77af734adc20c60b3a169f927637b049d1ae9cff076e5",
      "cache_arrays": {
        "P": "6a521a98b1857368328ae96fdb8583016dd3c979c8ef1d9fbf87a7ee2543b0ce",
        "L": "399e3df7bb6e9c577f6d4837936f25ac24b4c9795bcc345fb971c3bd0742ab92",
        "UV": "7ebe815a2263cf35d9a534eb1025831520bd422cd2181941c38de2088ec76f9d",
        "N": "44cf6af08f8e6113f465daf76bd07f2627e34b478428d7bfb4308f6f77819b11",
        "T": "873f40b4cad25fd125da22e0f721d256182a2f8d12703f46451b35b67669d5c6",
        "W": "b1017f505c440e8e603dee91b5d5671164cf51db2c0bbaae4685fb51fd6a42b6"
      },
      "changed_AB_pixels": 30398,
      "old_A_exact": true
    },
    "-1": {
      "A_RGBA_sha": "966e56c133597d443d70eb5493e6deeb42990e8df0ec175be0025c6f18d4fec6",
      "IDAT_payload_sha": "839fe4d7439749375ceff56226691f17359389a3993bb4271498b21dc8e300e8",
      "cache_arrays": {
        "P": "6a521a98b1857368328ae96fdb8583016dd3c979c8ef1d9fbf87a7ee2543b0ce",
        "L": "399e3df7bb6e9c577f6d4837936f25ac24b4c9795bcc345fb971c3bd0742ab92",
        "UV": "7ebe815a2263cf35d9a534eb1025831520bd422cd2181941c38de2088ec76f9d",
        "N": "44cf6af08f8e6113f465daf76bd07f2627e34b478428d7bfb4308f6f77819b11",
        "T": "828aa43425b41e3b848a3110dcef664c2369eadff58ff77aa18d35abc7c6a303",
        "W": "b1017f505c440e8e603dee91b5d5671164cf51db2c0bbaae4685fb51fd6a42b6"
      },
      "changed_AB_pixels": 30134,
      "old_A_exact": true
    }
  },
  "results": {
    "+1": {
      "levels": {
        "0": {
          "correlation": 0.8503192331395447,
          "sign": 0.9911228406909789,
          "pixels": 13891,
          "proxy_rms": 0.049081322035658514,
          "actual_rms": 0.015011607776708454
        },
        "1": {
          "correlation": 0.8415311374027805,
          "sign": 0.988003838771593,
          "pixels": 13891,
          "proxy_rms": 0.032796767047798235,
          "actual_rms": 0.015011607776708454
        },
        "2": {
          "correlation": 0.47017649898226893,
          "sign": 0.8085412667946257,
          "pixels": 13891,
          "proxy_rms": 0.01732894360218498,
          "actual_rms": 0.015011607776708454
        }
      },
      "broad_median_deltas": {
        "0.12-0.24": 0.0005505882352941915,
        "0.3-0.42": 0.0,
        "0.48-0.6": 0.00028313725490192176,
        "0.7-0.8": 0.00040901960784311964
      },
      "local_RMS_ratio": 1.004262501653015,
      "band_ratio": [
        1.0001227151437446,
        1.0153146471227574,
        0.9941056608018506,
        1.0071302845881804,
        1.0001480323485117
      ],
      "rgb_diff_RMS": 0.004687261036670294,
      "visible_pixels": 34347
    },
    "-1": {
      "levels": {
        "0": {
          "correlation": 0.8256687659451699,
          "sign": 0.9872993050563144,
          "pixels": 13908,
          "proxy_rms": 0.042792568481634215,
          "actual_rms": 0.013485216994837235
        },
        "1": {
          "correlation": 0.8188220934620603,
          "sign": 0.9872993050563144,
          "pixels": 13908,
          "proxy_rms": 0.029146422661290305,
          "actual_rms": 0.013485216994837235
        },
        "2": {
          "correlation": 0.4927212617413679,
          "sign": 0.8241073568176371,
          "pixels": 13908,
          "proxy_rms": 0.016261188985669115,
          "actual_rms": 0.013485216994837235
        }
      },
      "broad_median_deltas": {
        "0.12-0.24": 0.0008337254901961133,
        "0.3-0.42": 0.0012866666666666027,
        "0.48-0.6": 0.0,
        "0.7-0.8": 0.0
      },
      "local_RMS_ratio": 0.9984659953379234,
      "band_ratio": [
        0.9862028353596616,
        1.0021580990279604,
        1.0083857857292227,
        0.9998206856541083,
        1.0001150680770672
      ],
      "rgb_diff_RMS": 0.0042187548206740035,
      "visible_pixels": 34488
    }
  },
  "lower_mean": [
    0.006171819878964559,
    0.006171819878964559
  ],
  "shape_cases": 6,
  "all36_nonregression_source_axial": true,
  "elapsed_s": 1.6139700729981996
}

```
