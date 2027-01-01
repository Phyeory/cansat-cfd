# CanSat CFD — external aerodynamics of the stowed / deployed / single-fin can

**Deliverable:** Gmsh-meshed, OpenFOAM-solved (v2512) CFD of the CanSat in three
configurations at a 20 m/s descent wind: fins deployed at 90° (built here from the
stowed STEP), fins stowed (as supplied), and one CurvedFin alone.

All paths are relative to the repository root (~/cansat-cfd). Run date: 2026-12-31.

---

## 1. Geometry

| Item | Value |
|---|---|
| Can body | Ø66 mm × 103.2 mm, can axis in the STEP at (x, y) = (−36.839, 27.485) mm |
| Fins (4×) | curved skin, arc radius 31.4–33 mm, 43 mm wide, 70 mm tall, outside R≈33 mm |
| Hinge line | at r = 29.619 mm from the axis, z = 56.841 mm (assembly) = **22.2 mm above the can bottom**, parallel to the tangent; Ø2.2 mm bore (r = 1.1) |
| Reference area A_ref | 34.22 cm² = π·(33 mm)² (can frontal disc) — used for every C_D/C_L in this report |
| Volume-weighted centroid (CG proxy) | z = **35.2 mm** above the can bottom (34 % of length), essentially on the axis |

**`deployed.step`** (in this folder) was built by rotating the four OCC fin solids
90° about their own hinge lines (each fin sweeps outward and downward until the
blade is horizontal, pointing radially out, "fins fully down"), giving a
four-bladed cross like the reference figure: fin centre-of-mass then sits at
r = 59.6 mm, z = 57.0 mm (assembly coords); outer tip r ≈ 95.6 mm; blade band at
z ≈ 53.5–55 mm in the assembly frame. Everything else is untouched.

### CFD geometry simplification (all three cases)
* The solid obstacle for CFD is the **outer envelope**: the main body (`prot`)
  fused with a Ø62 fill cylinder z = 0…103 mm (closes the hollow shell), the fins,
  and the servo (which is inside the envelope). The two solids that made the OCC
  boolean crash (internal launcher `plat`, upper `ParaContainer`, hub disk) are
  enclosed by that envelope and do not face the exterior flow; they are omitted.
  The envelope is therefore a closed Ø62–66 can with the real outer skin
  features (pillars, caps) plus four fins.
* **Single fin** = `CurvedFin1.step` in its own CAD frame (43 mm curved chord ×
  70 mm span), spanwise aligned with the flow, no body, placed near the axis at
  the hinge-anchor radius (≈ r 29.6 mm).
* **Stowed** = assembled closed can (fins wrapped at r 31.4–33, flush with the
  body envelope). The fin-band outer-wall faces are tagged as the `fin` patch.
* Flow is along **+z** (wind from below: the can descends bottom-first; the
  freestream hits the bottom face first and the wake leaves upward — same
  orientation as the reference screenshot).

---

## 2. Mesh (Gmsh 4.15.2, OpenCASCADE kernel)

Recipe (script `build_mesh.py`):
import STEP → translate can axis to origin, bottom to z = 0 → fuse body + fill
cylinder, then fuse **all cutters into one solid** (body, 4 fins, servo for the
cans; fin only for the single-fin case) → one box cut (fluid box
700 × 700 × 1100 mm: x,y ±350 mm, z −685…+415 mm) → **MeshAdapt (2D) +
Delaunay (3D)**, `MeshSizeMin 1.5 mm`, `MeshSizeMax 16 mm`,
`MeshSizeFromCurvature 40` (≈5 mm on the Ø66 can) → MSH 2.2 →
`gmshToFoam` → `transformPoints -scale 0.001` → patch types → **cleanup**.

Cleanup (`clean_mesh.sh`): removes cells below V = 1e-10 m³ (sub-mm CAD features
still force sliver tets — 290–1383 per case), cells flagged by
`checkMesh -allGeometry` (non-orthogonality >70°, skew, small determinant,
one-internal-face), one grow layer, then any cell with **zero internal faces**
(zero pressure diagonal → every linear solver dies). Exposed faces fold into
the wall patch. Result: `checkMesh` **Mesh OK** for all three.

| Case | Cells | Max non-orth. (avg) | Min cell volume |
|---|---|---|---|
| deployed | **789 516** | 69.90° (20.75°) | 1.01e-10 m³ |
| stowed | **771 911** | 69.80° (20.65°) | 1.10e-10 m³ |
| single fin | **777 949** | 69.62° (20.61°) | 1.01e-10 m³ |

Patch sets: `inlet` (z −685), `outlet` (z +415), `sides` (4 lateral box planes,
slip), walls: `vessel` + `fin` (+ empty `servo`) for the cans; `fin` only for
the single fin.

---

## 3. OpenFOAM setup (simpleFoam, v2512)

* Steady incompressible RANS, **Spalart–Allmaras**, ρ = 1.225 kg/m³,
  ν = 1.5e-5 m²/s², **V∞ = 20 m/s**, Re_D = 8.8·10⁴.
* `inlet`: fixed U = (0,0,20) (nuTilda 4.5e-5); `outlet`: p = 0 (inletOutlet for U,
  nuTilda); `sides`: slip (zeroGradient fields); walls: noSlip, `nut` =
  `nutUSpaldingWallFunction`, nuTilda = 0.
* SIMPLE (not SIMPLEC; `consistent no`), 2 non-orthogonal correctors,
  relaxation U 0.3 / p 0.2 / nuTilda 0.2, first-order upwind convection,
  p = PCG with `diagonal` (Jacobi) preconditioner — DIC/GAMG preconditioners
  crash on degenerate-cell chains in this mesh.
* 300–303 iterations were run per case; forces = volume integral over the wall
  patches, integrated every 10 iterations (v2512 files `postProcessing/forceCoeffs/
  0/coefficient.dat`, `forces/0/{force,moment}.dat`).
* Averaging window: last 20 % of the run (iterations 250–300, 6 samples). Deployed
  and stowed were still drifting down slowly at the cap (Cd 5.03 / 1.102 at
  iter 300); the averaged values include ±σ below.

---

## 4. Results — forces (full table in `results/summary.md`)

| Quantity | **Fins deployed** (4 × 90°) | **Fins stowed** | **Single fin** |
|---|---|---|---|
| Drag coefficient C_D | **5.132 ± 0.066** | **1.109 ± 0.005** | **0.0878 ± 0.0003** |
| Drag force F_z [N] | **4.301** | **0.930** | **0.074** |
| — pressure part [N] | 4.290 | 0.909 | 0.061 |
| — viscous part [N] | 0.011 | 0.020 | 0.013 |
| Lift C_L (x) | −0.014 | −0.028 | −0.005 |
| Side C_S (y) | 0.054 | −0.038 | 0.020 |
| Pitching moment C_m (about z = 51.6 mm) | −0.0145 | +0.0066 | +0.0105 |
| Side force F_x / F_y [N] | −0.012 / −0.045 | −0.023 / +0.032 | −0.004 / −0.017 |
| Moments M_x / M_y / M_z [N·mm] | −5.25 / 1.25 / 0.21 | −1.84 / −0.57 / −0.18 | −2.38 / −0.91 / 0.14 |

**Deployed / stowed drag ratio = 4.63×** — opening the four fins multiplies the
drag by 4.6. Per-fin deployed pressure drag ≈ 3.235 N / 4 = **0.81 N per fin**
(77 % of the total pressure drag is on the fins; the body carries 0.97 N).
For reference, at the typical 5 m/s parachute descent the loads scale by
(5/20)² → deployed drag ≈ 0.27 N, stowed ≈ 0.058 N (forces ∝ V² at this Re, Cd
roughly constant).

*Fin correction (single-fin case only):* the cleaning step folded 20 stray
far-field wall faces (3 679 mm² at the domain corners, exposed by cell removal)
into the `fin` patch. Their pressure force (0.322 N) and moment (0.0517 N·m)
were subtracted using a surface integral of the VTK patch; the fin's own
pressure drag is 0.061 N (+0.013 N viscous). The flow around the fin is
unaffected (the stray faces are far away). For deployed/stowed the stray
contribution is ≤ 0.004 N (0.1 %), i.e. negligible.

Sign conventions: +z is the flow direction; the drag force on the body is +z
(force the air exerts on the can). C_D = F_z / (½ρV²A_ref), C_m = M_y / (½ρV² A_ref l_ref),
l_ref = 103.2 mm, moment reference point (0, 0, 51.6 mm) on the can axis.

### Figures
| | deployed | stowed | single fin |
|---|---|---|---|
| velocity slice | `figs/deployed_slice_U.png` | `figs/stowed_slice_U.png` | `figs/fin_slice_U.png` |
| pressure slice | `figs/deployed_slice_p.png` | `figs/stowed_slice_p.png` | `figs/fin_slice_p.png` |
| surface pressure | `figs/deployed_surf_p.png` | `figs/stowed_surf_p.png` | `figs/fin_surf_p.png` |
| mesh slice | `figs/deployed_mesh.png` | `figs/stowed_mesh.png` | `figs/fin_mesh.png` |
| streamlines | `figs/deployed_stream.png` | `figs/stowed_stream.png` | `figs/fin_stream.png` |

Reference-style collage (contour + 3-D pressure + Force Report + 100 mm scale bar):
**`results/FIGURE_reference_style.png`**; three slices side by side:
`results/compare_slices.png`; convergence and bar charts:
`results/convergence.png`, `results/compare.png`.

**Render surface note:** the wall patches in the CFD mesh carry small spike
triangles left by the mesh-cleaning step (exposed faces of removed cells, folded
into the wall patch — the same faces quantified in §4). For the figures only, the
body is drawn from a clean smooth Ø66 mm cylinder (+ the cleaned fin blades), with
the surface-pressure colours sampled from the original wall-point data
(`clean_render_surface.py` → `VTK/*_300/boundary_clean/` → `render_vtk.py`).
The CFD solution, meshes and all numbers are unchanged.

---

## 5. Pressure points (Cp = p / ½V², sampled on the wall faces)

| Case | Max Cp (stagnation) | Min Cp (suction) |
|---|---|---|
| deployed | **+1.158** at (49.5, −3.8, 19.1) mm — outer part of a fin root | **−3.176** at (−95.6, +2.3, 19.5) mm — outer tip of a fin (r ≈ 95.6 mm) |
| stowed | **+1.069** at (−2.7, +29.4, −0.3) mm — bottom rim of the can (windward face) | **−2.001** at (−12.6, +30.4, +2.5) mm — just above the bottom rim (separation) |
| single fin | +1.124 at (−5.7, +27.1, 20.9) mm | −2.055 at (+4.1, +31.5, 29.7) mm |

Deployed: the windward stagnation is on the fin roots (the horizontal fins
present a large area normal to the flow: Cp ≈ 1 over most of the blade upper
face, and a strong −3.2 suction peak at the outer tips where the flow
separates around the curved blade). Stowed: a classic flat-base cylinder —
stagnation on the bottom face, suction ring at the bottom edge, wake above.

---

## 6. Mechanical loads

* Total aerodynamic force on the deployed can at 20 m/s: **4.30 N** (+z drag),
  lateral residual ≤ 0.05 N (should be zero by symmetry). Resultant moment about
  the mid-can point: M = (−5.3, +1.3, 0.2) N·mm — i.e. essentially a pure drag
  force, its line of action offset from the axis by ≈ 1 mm.
* Load split: fins 3.235 N (77 %), body 0.969 N (23 %) — the hinge/fin-root and
  the deployment strings must carry ≈ 0.8 N per fin at 20 m/s (0.05 N per fin
  at 5 m/s).
* Compare: the thin pillar ribs analysed earlier buckle at Pcr ≈ 19–29 N
  (Euler). The whole aerodynamic load at 20 m/s (4.3 N) is ~5× below that, and
  at 5 m/s (~0.27 N) ~100× below. Aerodynamic load reaches Pcr only at
  V ≈ 20·√(29/4.3) ≈ 52 m/s idealised — far outside the CanSat flight envelope.
  (The stress check in `cad-review/strength_analysis.md` remains the limiting
  structural item for launch/landing shock, not aerodynamic load.)

---

## 7. Stability

*Body-fixed frame, flow +z.* The **centre of pressure of the axial (drag)
force** was computed by surface integration of p·n·A over the wall patches:

| Case | CP of axial force | CG proxy (volume centroid) | CP − CG (along z) |
|---|---|---|---|
| deployed | z = **20.3 mm** (x −0.41, y −0.55 mm) | 35.2 mm | **−14.9 mm** (CP upstream of CG) |
| stowed | z = **35.1 mm** (x 1.9, y −3.7 mm) | 35.2 mm | −0.1 mm (CP ≈ CG) |
| single fin | — (CP of a lone fin is meaningless relative to a body CG) | — | — |

Interpretation:
* **Stowed**: drag centre = CG → neutral in the axial sense; the symmetric
  body has no lateral force or moment at α = 0 (C_m = +0.0066 ≈ 0).
* **Deployed**: the four horizontal fins produce 77 % of the drag and that
  force acts at z ≈ 20 mm, i.e. 15 mm *ahead* (upstream, windward) of the CG.
  In pure axial flight the deployed configuration is therefore not restoring in
  pitch: the fins at the bottom act like canards/air-brake ahead of the CG.
  It is a drag brake, not a stabiliser (the ~4.6× drag increase is the point).
* The full static-stability derivative (slope of pitching moment vs angle of
  attack, neutral point, static margin) needs small AoA runs at α = ±5–10°,
  which were not completed in this campaign — the α = 0 moments above are
  symmetric-zero and only the axial CP is available. **Recommended next step:
  AoA sweep** (the case generator already supports deflecting the inlet).

---

## 8. Caveats

1. **Steady RANS, Spalart–Allmaras** at Re_D = 8.8×10⁴ — a coarse-wall-function
   assessment (~0.79 M tet cells, y⁺ high, 5 mm surface mesh). Drag dominated by
   pressure (viscous ≤ 2 %), so the integral loads are meaningful; separation
   details are smeared.
2. Deployed and stowed were run to a 300-iteration cap while Cd was still
   drifting ~1 %/10 iterations; reported means are the last 6 samples with ±σ.
   Expect a few % systematic uncertainty in Cd.
3. Geometry simplified to the outer envelope; the enclosed internal parts
   (launcher, upper liner, hub disk) and the folded servo are not in the flow.
4. The single-fin case is the fin in its own CAD pose (spanwise aligned with the
   flow) — as supplied. Its result is corrected for 20 stray far-field wall
   faces from the mesh-cleaning step (§4).
5. All coefficients are normalised to A_ref = 34.22 cm² (can disc) so they can
   be compared directly; a fin-area-based Cd for the single fin would be
   0.0878 · 34.22/24.2 ≈ 0.12 (fin planform ≈ 43×~64 mm).

---

## 9. Files

| File | What |
|---|---|
| `cad/deployed.step` | **the requested deployed-fin STEP** (fins rotated 90° about the hinge lines) |
| `cad/` | STEP/STL CAD exports (deployed.step, v10_heal.step, v10_raw.step, STL envelopes) + CAD preview PNGs |
| `meshes/` | Gmsh volume meshes (MSH 2.2, mm): `deployed.msh`, `stowed.msh`, `fin.msh`, plus `dt4_deployed.msh`, `assy0.msh` — not tracked in git (gitignored); rebuild via `scripts/build/build_mesh.py` |
| `meshes/v1/` | first-generation meshes (superseded) |
| `artifacts/` | Compressed archives of `cad/` and `meshes/` (`.tar.xz`) so a fresh clone gets the untracked inputs/meshes; `tar -xf artifacts/<name>.tar.xz` at the repo root restores them |
| `cases/deployed/`, `cases/stowed/`, `cases/fin/` | OpenFOAM cases (0/, system/, logs, postProcessing). Time directories, VTK dumps and polyMesh are gitignored by design |
| `results/summary.md`, `summary.json` | force tables (this report's §4) |
| `results/surface_{deployed,stowed,fin}.json` | peak-pressure locations, CP, area |
| `results/FIGURE_reference_style.png` | reference-style collage |
| `results/compare_slices.png`, `compare.png`, `convergence.png` | comparisons |
| `figs/*.png` | 15 ParaView renders (slice U/p, surface p, mesh, streamlines) |
| `scripts/build/` | mesh & case construction: `build_mesh.py`, `make_deployed.py`, `fix_v10.py`, `stlutil.py`, `render_stl.py`, `cut_*.py` (CAD repair experiments), `chk_patches.py`, `micro_cells.py`, `patch_sa.py`, `zero_internal.py`, `system_changePatchDict.py`, `make_case.py`, `prep_case.sh`, `clean_mesh.sh` |
| `scripts/solve/` | solver drivers: `run_case.sh` / `run_chain.sh` / `run_sequence.sh` / `stop_cap.sh` / `progress.sh`; `make_aoa_case.py` |
| `scripts/postprocess/` | after the solve: `render_vtk.py` (pvbatch), `render_cfd.py`, `clean_render_surface.py`, `surface_stats.py`, `postprocess.py`, `collage.py`, `make_report_figures.py` |
| `scripts/diagnostics/` | one-off mesh development probes: `dt3.py`, `dt4.py`, `dtest.py`, `heal_test.py`, `mesh_probe.py`, `gmsh_probe*.py`, `test_domain.py`, `test_fill.py`, `test_frag.py`, `diag_fields.py`, `probe_step.py` |
| `scripts/gpy`, `scripts/pyenv.sh` | Python wrapper (3.14.11 + numpy/matplotlib/gmsh bindings) |
| `logs/` | diagnostic/run logs and completion markers from the campaign |
| `refs/` | user-supplied reference screenshots (CAD images used as visual targets) |

> Note (2027-01-01): the deployed case's intermediate time directories
> (225–300) and foamToVTK output are not on disk and are not tracked; the
> deployed numbers in `results/summary.md` and `results/surface_deployed.json`
> are intact. Stowed and fin time directories and VTK dumps are on disk but
> untracked by design (regenerable via `scripts/build/build_mesh.py` →
> `scripts/build/clean_mesh.sh` → `scripts/build/prep_case.sh`).

Reproduce: `./scripts/gpy scripts/build/build_mesh.py deployed && bash scripts/build/prep_case.sh deployed vessel &&
cd cases/deployed && simpleFoam` (stowed: same with `stowed`/`vessel`; fin:
`fin`/`fin`), then `cd ../.. && foamToVTK -time 300 -fields '(U p)' -ascii` →
`scripts/postprocess/render_vtk.py` → `scripts/postprocess/surface_stats.py` → `scripts/postprocess/postprocess.py` →
`scripts/postprocess/collage.py`. `gpy` = python 3.14.11 wrapper (numpy/matplotlib/gmsh bindings).