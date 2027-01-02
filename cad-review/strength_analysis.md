# CanSat — strength & impact screening (v2 — corrected pillar section)

**Assumptions** (screening-level, not FEA): 3D-printed PLA, E = 3.0 GPa (2.5–3.5 GPa typical FDM),
σy = 40–50 MPa in-plane, interlayer weaker. Mass budget: printed assembly 88 g (70.79 cm³ × 1.24)
+ electronics ≈ 130 g total.

## 1. The 4 pillars — geometry (measured from `prot` mesh, section at z=50)

**Correction to the earlier estimate:** the pillars are not 5.2 mm square posts. They are thin
*curved wall-ribs* (pentagon-shaped section) sitting in the can wall at 45°/135°/225°/315°:

| property | value |
|---|---|
| shape | 5-vertex curved rib: r 30.5 … 33.0 mm, ~9° arc span |
| area A | **12.5 mm²** |
| Imin / Imax | **7 mm⁴** / 25 mm⁴ (Iweak = width·t³/12, t≈2.5 mm radial, width≈5 mm) |
| centroid | (22.4, 22.4) → radius 31.7 mm (at the wall) |
| span | z 6.6 … 108.2 → **L = 101.6 mm** |
| slenderness | r = √(I/A) = 0.75 mm → KL/r = 135 (K=1) — extremely slender |

**Euler buckling (governs — stress at Pcr is only 1.5 MPa):**

| boundary | per pillar | ×4 pillars |
|---|---|---|
| K = 1 (pinned) | **19.3 N** | 77 N |
| K = 0.7 | 39.5 N | 158 N |
| K = 0.5 (fixed-fixed) | 77.4 N | 310 N |
| axial yield (σy 40) | 500 N | — |

## 2. Service loads vs pillars

| case | per pillar | SF (K=1, Pcr 19.3 N) |
|---|---|---|
| gravity (130 g) | 0.32 N | 60 |
| launch 5 g | 1.6 N | 12 |
| launch 10 g | 3.2 N | 6 |
| launch 15 g | 4.8 N | 4 |
| launch 20 g | 6.4 N | 3 |

**Impact:**

| case | v | stroke 1 mm | 2 mm | 5 mm |
|---|---|---|---|---|
| drop 1 m | 4.43 m/s | SF 0.06 | 0.12 | 0.30 |
| chute 5 m/s | 5.0 m/s | 0.05 | 0.10 | 0.24 |
| chute 7 m/s | 7.0 m/s | 0.02 | 0.05 | 0.12 |

(F = ½·m·v²/(2·s)/4 with m = 130 g; for whole-mass-on-4-pillars.)

**Verdict: the pillars are far too weak — the user's instinct is right, even more than expected.**
They survive gravity and gentle launch (SF 3–12 at 5–20 g) but buckle at 19–39 N each; any
landing/drop impact buckles them (SF ≤ 0.3), and sideways stiffness is negligible.

### Options (per pillar Pcr, K=1)

| change | Pcr |
|---|---|
| as-is (rib 2.5×5) | 19 N |
| 2× radial thickness (2.5→5 mm) | 154 N |
| 2× arc width (9°→18°) | 39 N |
| thickness + width doubled | 309 N |
| mid-height ring brace (L→L/2) | 77 N |
| solid 8×8 mm square post | 978 N |

Recommended: double the radial rib thickness (or go to a real 6–8 mm post) **and** add a
mid-height ring tying the 4 ribs together; 1.5–2 mm fillets at the roots.

## 3. Other elements

- **Spring tubes ×2** (r 5.25/6.25, 1 mm wall, z 23.2–55.3 → 32.1 mm, at y = ±14.8):
  spring OD ≤ 10.5, length ≤ ~30. Push load (≈2×15 N) goes straight to the base plate — fine.
- **Parachute hub `parachuteBearingMntv2`**: 6 lobes, Ø2.5 radial holes, 4 mm thick, Ø8 bore —
  chute drag 1.3 N, opening shock 4–6.5 N → ~1 N/lobe: fine.
- **FinPin Ø1.8** (shear ≈50 N) — fine, BUT the user asked to remove the fin pins: they have
  been removed from the assembly (the pins still exist as a separate FinPin part studio).
- **Fin hinge knuckles**: 0.2 mm axial gaps; 2.00 mm holes need 2.2–2.3 for a printed fit.
- **`can` shell** 1 mm wall Ø66: ideal axial buckling 11.6 kN, with knockdown ~2.3 kN — the
  wall itself is not the weak link, but 1 mm PLA will dent in handling → 1.6–2 mm.

## 4. Notes on the described mechanism vs. the model

- **String actuation / "central servo"**: the only `servo` instance sits at prot-local
  (39.4, 17.0, 75.8) → **r ≈ 43–51 mm, out at the ParaContainer** — not central. No string
  guides/eyelets/spool are modelled anywhere.
- **Fins at full extension**: fin arc (R33/31.4) overlaps the `can` wall (r 32–33) at all
  angles; at −90° its proximal edge reaches r 25.6 (7.4 mm inside r 33).
- **Springs/launcher**: 2 tubes + `plat` present; no positive latch modelled.
- **Hub** hangs on a revolute to plat with no lock.
