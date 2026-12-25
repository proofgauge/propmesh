# A15 actual source-phase study — HOLD, zero renders
2026-12-25 JST. Frozen plan and source run once, camera preflight exit0 then build exit1 by intended fixed actual phase gate. Original exact shape and prior material HOLDs remain unchanged. Candidate saved privately solely as failure evidence. No retry, no seed/amplitude/phase/gate adjustment, no projection/exact finite proof run after failure, no native320/640 image, no production/branch/main change or art claim.

SHA256:
- PLAN edfc0e9293091421813826722fcca620c6e48757688838bc951ef4491a3e228c
- SOURCE_SHA256.txt 02ac258e9a6cc9567426f7eefdc18147284ec206631145e439b594fa39fc69e0
- build.py 19d7750018f505461ace56e522fe79c45072b41fff1b6d76e7046fd471144b96
- camera-evidence.json f059b999ce67ad4b8656b170dc8391560ad3228d5fec3346b5dd195cd0c28866
- camera.log e238af975a0e7e351e9cb5637ccded0b81b61e5d40e11f3e2b048b858bf96e22
- phase.glb f7ab3202ced0a23b5a50aef6d20d26c8426ba4b02ae868abe921340d7f6c7d9b (HOLD)
- build-evidence.json 005ea2a20fab729dae9aa2ba12c1668998efeae82222bab99a20d582348ba6ea
- build.log 1e70a1d0ec429d7fb13c57fc28c05dabd7663a5d4f9b3744b007fe18c6ce769d

Actual Blender4.3.2 camera replay, signed-axis/scale negatives, PNG wallclock-only vs changed IDAT/non-time metadata controls passed without rendering. Analytic source phase/amplitude/marginal preservation and eight synthetic negatives passed; coherent ratios source-only .60208/.55015/.04621 (all/front/reverse), median amplitudes .99897/.95565/.95104, RMS .99944/.99963 active/full. Actual original ring generator raw positions matched exact old source byte-for-byte. Original axial and lower transforms replayed f32 intermediates exact, final current best POSITION and geometry NORMAL exact. Candidate binary and JSON scope only P/N/T, exact inactive positions, y, foot, bbox; normal/tangent derived only affected source neighborhood. 15,816 changed source positions, 17,844 affected; max actual displacement .102522mm. Preliminary strict geometry 9/9 passed: positive face orientation min cosine .994286934, paired radial difference max16.2838nm <30nm, basis min tangent cosine .99647, angle/unit/orthog errors≤5.96e−8, positive signed volume relative change5.89899e−7 from old .000698781824823798m³, centroid in footprint. These are preliminary checks only, no full finite proof performed after phase failed.

Actual physical radial 6mm fit (same weighted broad cubic spline and fixed source y25–170mm):
- all angle coherent ratio .64634662697 PASS, median per-angle amplitude 60.44212→56.21729µm ratio .93010121 PASS.
- front coherent ratio .46751002854 PASS, median per-angle amplitude 60.52897→50.15917µm ratio .82868036 **FAIL** vs unchanged lower bound .85.
- reverse coherent ratio .27911704104 PASS, median per-angle amplitude 60.38188→54.14580µm ratio .89672272 PASS.
All neighboring-mode no-transfer gates passed. The apparently successful source-only analytic median was not a substitute for the complete actual geometry. Build failed closed as required, no render. Build 1.15009s wall before stop, camera separately completed.

Independent read-only approximate decomposition of actual radial fits minus authored sinus term: front source term median amplitude 55.0000→52.5608µm; actual total60.5290→50.1592µm; residual component median5.8255→2.4785µm and source/residual phase cosine .9190→−.8902. Prior shape, outer ring centroid, deterministic transforms and finite sampling affect the combined component; this decomposition is diagnostic, not unique source-level attribution. It supports why keeping analytic 55µm sinus amplitude does not guarantee preserving the actual total 6mm modal amplitude. No new trial or changed gate.

Old analysis that the broad dark lower belt is largely geometry/light rather than authored dark pigment stays valid; do not paint light into albedo. A15 is an independent failed attempt to remove subtle periodic shape coherence, not a verified art improvement. Current research-best shoulder GLB remains SHA1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed; no current library/repo update.
