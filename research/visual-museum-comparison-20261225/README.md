# Propmesh visual review — 2026-12-25

**Status: existing real renders, artwork HOLD. No new model or render.** This branch is a visual-only checkpoint; it does not modify main, geometry, material, source, or tests. Earlier research and failures are retained.

![Same apparent height: Met reference, soft-light existing render, older 640px render](comparison.jpg)

Two museum views on the left, existing Blender soft-light previews in the middle, and existing 640 px previews of the same research geometry under the old light on the right. The objects were cropped and resized to equal *apparent* height (230 px); no color correction, material retouch, or model alteration. The museum camera angle, light and color calibration are unknown. This is a useful visual comparison, not a claim that photographic illumination or physical dimensions are matched.

## Real object source

The Metropolitan Museum of Art, **Globular necked jar of desert clay**, Predynastic Period, ca. 3850–2960 BCE, from Hierakonpolis (Nekhen), Egypt, pottery, Rogers Fund, 1936, object **36.1.109**. [Official catalogue](https://www.metmuseum.org/art/collection/search/552612) explicitly marks the object images Public Domain. [Met Open Access policy](https://www.metmuseum.org/hubs/open-access) makes public-domain images available under CC0, including commercial use. Confirmed 2026-12-25. The two stored photos visually match the official links [view 1](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218756/main-image) and [view 2](https://collectionapi.metmuseum.org/api/collection/v1/iiif/552612/1218757/main-image). These museum images are reference only; they are not used as textures or copied into the model.

## Three most visible remaining faults (worst first)

1. **Material:** almost uniformly tiny grain and pale speckles. The real jar has scattered dark pits, short rough scratches, abraded worn regions and larger irregular clay texture variations. These are not visible convincingly in the current model.
2. **Lighting and volume:** the old preview has an artificial broad dark band below the middle and a harsh background horizon. The softer neutral stage reduces that band but makes the fine surface read softly and leaves the lower body too dark on one side; localized clay detail is still missing. Real photography lighting is not calibrated.
3. **Form:** the current silhouette is recognizably a necked jar, with a slightly uneven lip, but the neck/shoulder transitions and foot remain too smooth and regular, and the lower body reads rounded like a sample rather than a worn handmade object.

**Next visual change:** add modest sparse, irregular, localized clay surface marks and patchy wear to the current best geometry only, with an inexpensive same-camera close view and full-object preview. Compare against this reference before deciding whether to retain the change. Keep the current geometry as a safe baseline; no geometry or texture from the museum photo is copied.

## Preserved existing actual preview sources

- Research shoulder GLB SHA-256: `1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed` (private local research asset, not a main-integrated model).
- [Soft light view 1, 320 px](soft-front.png), [view 2, 320 px](soft-reverse.png): existing B research lighting, seed 20261225, 32 samples; earlier artifact generation was actual CPU Blender; the eight-image paired research capture recorded 62.36 s. It remained HOLD; the improved lighting alone was not artistic acceptance.
- Old 640 px source previews (included at reduced apparent size in comparison, not copied as separate files): front SHA-256 `8fafc9037bd5f5e73d8af81d479c47e84e05acfe89ef62fbe012165203bf1b17`, reverse SHA-256 `fcb52acf28137e063eac5e96673b98f977c011b1bc93977f7d6ebdd1eb345ad6`.
- [Official reference view 1 stored JPEG](met-reference-1.jpg), [view 2 stored JPEG](met-reference-2.jpg): Public Domain / CC0 as above.

This review composed the existing pictures in memory in 0.8 s reported tool wall time; no new render because the selected filesystem is read-only. Prior technical results, artist HOLD, and unknown real-world camera/light remain explicit. We do not assert museum reconstruction, exact historical match, commercial visual quality, or a 7/10 pass.
