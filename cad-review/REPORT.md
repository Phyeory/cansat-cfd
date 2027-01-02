# CanSat CAD review & rework — curvedFinAssy

## Deliverables

**Clone:** `CanSat — improved (ZCode rework)` — document `fb5b3534e97719eed10734f8`, workspace `2f9973c8c91d7f5deb85115b`
- curvedFinAssy: `c79badf628d38cf4c04b2635`
- CurvedFin: `929498dc8594ad2c82f17285`
- prot: `29b7199477b985de026b2e58`
- can: `0a71300761d3024c924b9006`
- **NEW** FinPin: `637fc10d98ea00cb665d6c41`

Original document `c37c073e102233515a34b28d` (workspace `1c6354bc38cb90eb514373e3`, curvedFinAssy `e90d1ec61d59599fe46a61ce`) was not modified.

## Changes actually made in the clone

1. **NEW `FinPin` part studio** — separate hinge pin part: Ø1.8 mm × 25 mm cylinder
   (Sketch "Pin Profile" Ø1.8 mm on Right plane → Extrude "Pin Body", symmetric 25 mm, featureId `FclMAav8S47eIbM_0`).
   This is the replacement for the pin that was previously only implied by the knuckle holes.
2. **curvedFinAssy cleanup** — deleted the orphaned `prot` instance "Part 1 <1>" (partId `""`,
   placed at z≈204.7 mm; 12 → 11 instances). The other anomalies (hidden 4th fin, suppressed
   parachute, dangling mates) remain and are listed below.
3. Nothing else destructive was kept. Two test edits (fin arc radius 33→35 mm and Extrude 1
   depth 70→60 mm) were applied, evaluated, and **reverted** — the clone's geometry is at the
   original baseline plus FinPin.

## Diagnosis (measured, from the clone)

### 1. Assembly `curvedFinAssy` is broken / floating

8 assembly features: `Fastened 1..4`, `Revolute 1..3`, `Circular pattern 1`.

| feature | connects | status |
|---|---|---|
| Fastened 2 | plat ↔ prot(RUBD) | OK |
| **Fastened 1** | CurvedFin(seed) ↔ prot(RUBD) | **ERROR** (also suppressed) |
| **Revolute 1** | CurvedFin(seed) ↔ prot(RUBD) | **ERROR** |
| Fastened 3 | prot(RUBH) ↔ prot(RUBD) | OK |
| Fastened 4 | ParaContainer ↔ CurvedFin(seed) | OK |
| Revolute 2 | parachuteBearingMntv2 ↔ plat | OK (0°) |
| Revolute 3 | servo ↔ ParaContainer | OK (0°) |
| Circular pattern 1 | 4× CurvedFin from seed | OK |

- `Revolute 1` is the *only* mate that would tie the fin (and the whole
  ParaContainer + servo cluster) to the fixed `prot` body. It is in ERROR:
  connector #1 has `deterministicId = ""` (dead reference), connector #2's `"KaBB"` no
  longer exists in `prot` (its current hinge-hole faces are `JcO` / `JcS`).
  Both sides are dangling → the fin cluster floats.
- Other defects: orphaned `prot` instance with partId `""` ("Part 1 <1>") sits at z≈204.7 mm;
  one of the 4 fins ("Part 2 <4>", instance `INdRZHjJTHyw/Uj4s`) is **hidden**;
  `parachute` instance is suppressed; `prot` appears twice (RUBD + RUBH) plus the orphan.

### 2. Fin ↔ can interference (triangle-mesh verified)

- `can`: tube OD 66 (r 33 outer / r 32 inner, **1.0 mm wall**), H 115 mm, z 0..115.
- CurvedFin (RZCD): arc shell **R33 outer / R31.4 inner** (1.6 mm wall), ~81° arc, z 23.2..93.2.
  - It occupies r 31.4..33 → **exactly the same radial band as the can wall (32..33)**:
    1.0 mm radial overlap, all along z 38..77.
- Sweep rotating the fin about its hinge (axis = X, through y=29.62, z=27.2):

| pose | triangle hits (fin vs `can` tube) |
|---|---|
| 0° stowed | 66 can triangles |
| −45° | 39 |
| −90° (as drawn in assembly) | 34 |
| −90° vs `prot` | 0 |
| −100° vs `prot` | 3 |
| −110° vs `prot` | 16 |
| −150° vs `prot` | 141 |

- At −90° (fully opened) the fin's proximal end sits at **r = 25.6 mm** — 7.4 mm inside the
  can radius (33). With the `can` tube the fin cannot swing open at any angle.
- `prot` only "works" at −90° because its wall is cut away in the fin sweep zone
  (no wall at r 31–34, z 40–77). The real `can` tube has no such relief.
- Root cause: hinge axis at r 29.62 mm is **inside** the 33 mm can radius; a 66 mm-long
  panel pivoting from there cannot clear the can. Fix requires clearance/relief:
  add ~0.4 mm radius clearance (fin arc R33→35 / inner R33.4), re-seat the hinge
  outboard (≥ r 33 + knuckle 6 ≈ 39), trim the proximal fin edge ~7.8 mm, and/or cut
  matching windows into `can` as `prot` has.

### 3. Hinge / pins

- Fin knuckles: 3 barrel bosses r=6 around the hinge line — centre one axis ∥ X at
  (0,29,29.2); two side ones tilted ±11° (axes ∓0.982, 0.19, 0).
- Hole: r=1.00 along X at (y=29.62, z=27.2), in 3 segments x −15.8..−5.2, −2.8..2.8, 5.2..8.0.
- prot: two lugs at x ±(3..5) with r=1.00 holes on the same hinge line (faces `JcO`/`JcS`).
- **No separate pin part existed** — the "pin" was only a subtracted Ø2.00 hole in the
  printed knuckles/lugs → zero clearance for a 2 mm rod, and nothing to print/insert.
- New `FinPin` (Ø1.8 × 25 mm) addresses this. Recommended: holes Ø2.2–2.3 (FDM) or M2,
  pin Ø1.8–2.0, add 0.2–0.4 mm clearance.

### 4. Tolerance / strength / modelling-quality notes

- Zero-clearance fin↔can (above); hinge hole 2.00 nominal (no fit allowance).
- 4× Ø2.5 holes at R27.5 on the leftover disk; can wall only 1.0 mm (recommend ≥1.6–2.0 mm
  for printing); fin wall 1.6 mm.
- CurvedFin part studio contains, besides the two solids, **12 leftover surface bodies,
  386 wire bodies, 4 points** (from Wrap/Derived operations) — junk.
- Both CurvedFin (`ROCH`) and prot (`RUBH`) carry an identical unused 66×66×1.6 mm disk
  (leftover from the split) — dead geometry.
- No fillets at hinge/knuckle roots (stress risers); duplicated/orphan/hidden instances
  listed in §1.

## Prioritised next steps for the rework

1. **Rebuild the assembly mates** with fresh connectors: Revolute between fin centre-knuckle
   hole (CurvedFin face `R2CW`, centre (0, 29.62, 27.2)) and prot hole (`JcO` at (4, 29.6, 27.2)
   or `JcS` at −4 — mind the 4 mm axial offset), or create explicit mate connectors on the
   hinge axis. Delete the two dangling mates and the orphan instance; un-hide the 4th fin.
2. **Add FinPin ×4** to the assembly, clearance-fit holes.
3. **Fix the clearance** (fin arc +2 mm, hinge outboard, trim proximal edge, window the
   `can`), then re-verify: 0 triangle intersections through the whole 0°→−90° sweep.
4. Thicken `can` wall; add fillets; delete leftover `ROCH`/`RUBH` disks and the surface/wire
   junk; rename features for clarity.

---

## Assembly pass (after the rollback snapshot)

Rollback versions created first (same microversion `80844e038eec4a3144acb64b`):
`4443c620be1900b04b932919`, `89ab405d0db1d783987e1c62`, `8033d1f269fd15cba045491f`
(plus the pre-existing `Start`, `ac803af2be4a70e7ddea4280`).

Changes to `curvedFinAssy` (`c79badf628d38cf4c04b2635`):
- Deleted the two dangling mates `Revolute 1` and `Fastened 1`.
  Remaining features are all OK: Fastened 2, Fastened 3, Fastened 4, Revolute 2, Revolute 3,
  Circular pattern 1.
- Inserted **4 × FinPin** instances on the four hinge axes (Ø1.8 × 25 mm, straight through the
  knuckle stack):
  - +Y fin: global (-40.739, 57.104, 56.840) mm, axis ∥ X
  - +X fin: global (-7.220, 31.385, 56.840) mm, axis ∥ Y
  - −X fin: global (-66.458, 23.585, 56.840) mm, axis ∥ Y
  - −Y fin: global (-32.939, -2.134, 56.840) mm, axis ∥ X
- Still open: the 4th fin (`INdRZHjJTHyw/Uj4s`) remains hidden (no API for visibility);
  the fin pivot is position-assembled only — the original revolute connector geometry no
  longer exists, so a new revolute mate has to be re-picked in the UI.

Strength/impact screening → see `strength_analysis.md`. **Corrected:** the 4 pillars are thin
curved wall-ribs (A = 12.5 mm², Imin = 7 mm⁴) → Euler Pcr ≈ **19 N/pillar** (77 N total, K=1);
launch 15 g SF ≈ 4, landing impact SF ≈ 0.05–0.3 → they buckle.

---

## Round 2 — pins removed, full CanSat assembly built

- **Removed all 4 FinPin instances** from `curvedFinAssy` (11 instances remain; no FinPin
  instance left; the `FinPin` part studio still exists as a tab).
- **New assembly `CanSat_Full`** (`e8e06e3742a3e8f0f5bb3cb1`) — complete assembly:
  - `curvedFinAssy <1>` — subassembly, identity transform (all fins, plat, servo,
    ParaContainer, parachuteBearingMntv2, prot RUBD/RUBH).
  - `can` (Ø66×115 shell) — axis = prot axis, origin at prot origin
    T = (-0.036839, 0.027485, 0.029641).
  - `electronicsRack` ("E-rack") — same axis, bottom at can bottom (z 0..114.5 inside the can).
  - `PCB` — on the rack top disc, z = 0.057841.
  - `Battery` ("Single Cell LiPo 602535") — above PCB, centred, z = 0.059441.
  - `ServoMount` — above PCB, centred, z = 0.059441.
  - Top-level instances: 6; total occurrences 17.

Evidence/screenshots: `full_assy_iso.png`, `can_top.png`, `can_bottom.png`, `plat_top.png`,
`pbm2_iso.png`, `assy_after_pins_iso.png`.

---

## Round 3 — corrected reassembly: curvedFinAssy in the stowed "can" configuration

- **Deleted `CanSat_Full`** (`e8e06e3742a3e8f0f5bb3cb1`) — the `can` part studio is NOT part of
  the assembly (per user).
- **Reassembled `curvedFinAssy`** (parts were scattered: container at r 109.5, servo at r 42.9):
  - **Fins → stowed**: seed `M8XJ…` set to the stowed pose (identity in prot frame) →
    Circular pattern 1 places the 4 fins at 0/90/180/270° around the can axis, wrapped as the
    skin (r 31.4–33). `assy_stowed_iso.png`, `assy_stowed_top.png`, `assy_stowed_front.png`.
  - **ParaContainer → top cap**: re-solved by its mate → prot-local z 53.2…107.8, coaxial
    (covers plat+hub, top ≈ flush with prot top 108.2; was at r 109.5 before).
  - **servo**: follows Revolute 3 (servo↔ParaContainer) → prot-local (−17.0, −19.1, 36.2),
    R=identity (was r 42.9 outboard).
  - plat 53.2 (spring tube seat), hub 54.8, RUBH disk 5.0–6.6, prot 0, parachute still suppressed.
- **Current mates (all OK)**: Fastened 2 (plat↔prot), Fastened 3 (RUBH↔RUBD),
  Fastened 4 (ParaContainer↔CurvedFin seed), Revolute 2 (hub↔plat), Revolute 3
  (servo↔ParaContainer), Circular pattern 1.

### Motion map (what the mechanism needs — to be entered in the UI)

| motion | joint | between | geometry |
|---|---|---|---|
| Fin deployment (×4) | Revolute | CurvedFin (seed, pattern) ↔ prot | hinge line ∥ X at y 29.62, z 27.2 (per fin rotated 90°), travel 0→−90° |
| Parachute launcher | Prismatic (slider) | plat ↔ prot | axis Z, stroke ≈ 32 mm on the two spring tubes (z 23.2–55.3) |
| Chute hub | Revolute | parachuteBearingMntv2 ↔ plat | (exists: Revolute 2) |
| String winding | Revolute | servo ↔ its mount | servo shaft axis |
| Container | Fastened | ParaContainer ↔ prot (not to the fin) | top cap |

**Mate-creation attempt (API):** added a `Revolute Fin 1` mate via `addFeature` from the
Revolute 2 template, retargeting connectors with part-studio transient IDs (`R2CW` on
CurvedFin, `JcO` on prot). Server normalized them to `deterministicIds:[""]` → mate ERROR;
variant with empty entityQuery kept `R2CW` but still ERROR. Assembly-context deterministic IDs
are not exposed by the API (they differ from part-studio transient IDs). The failed mate was
deleted; all 6 remaining features are OK. → the fin hinge revolute, plat slider etc. must be
re-picked in the Onshape UI (geometry listed above).

---

## Round 4 — structural reinforcement of `prot` (pillars + rings)

Rollback version created first: **"Before reinforcement"** `862012cf130f484bd4de4e4b`.

Added to `prot` (29b7199477b985de026b2e58), all features OK:
| feature | what |
|---|---|
| `cPlane` "Ring plane 50" → Sketch "Ring brace 50 profile" → Extrude "Pillar ring brace 50" | full annulus ring r 29–33 mm, z 50–56 mm, ADD |
| `cPlane` "Ring plane 78" → Sketch "Ring brace 78 profile" → Extrude "Pillar ring brace 78" | full annulus ring r 29–33 mm, z 78–84 mm, ADD |
| `cPlane` "Rib plane 23.2" → Sketch "Pillar thicken profile" → Extrude "Pillar thicken" | 4 corner blocks: r 27–31 mm, ±4 mm tangential at 45°/135°/225°/315°, z 23.2–108.2 (85 mm), ADD |

(Region selects used `filterInnerLoops:true` to take only the annulus, and units in metres.)

**Volume:** prot body 19.15 → 27.90 (rings) → **37.14 cm³** (+18.0 cm³ = **+22 g PLA**).
Assembly total printed volume ≈ 88.8 cm³.

**Effect on the pillars** (measured section, Euler K=1):

| | area | Imin | Pcr / pillar |
|---|---|---|---|
| original rib | 12.5 mm² | 7 mm⁴ | 28.7 N |
| rib + blocks (no rings) | 44.6 mm² | 122 mm⁴ | 502 N |
| rib + blocks + 2 rings | 44.6 mm² | 122 mm⁴ | ~5,000 N (L=26.8 mm segment) |

→ **×17.5 without rings, ~×175 with the two ring braces**. Screenshot: `prot_reinforced_iso.png`.

Note: the rings (r 29–33) lie in the same radial band as the original ribs; in the stowed
assembly the ParaContainer/plat (installed at z 53.2–107.8, r ~29.7–30.5) overlap that band —
same pre-existing interference family as the ribs/can issue, still open.

### Fallout & repair after reinforcement

- CurvedFin's `Derived 1` references **prot** (`namespace e29b7199477b985de026b2e58::…`) — so the
  reinforcement propagated into CurvedFin: the fin is now cut by the rings into **3 fragments**
  (`RvCD` 0.64 cm³, `RvCH` 1.54, `RvCL` 2.07 — z 84–93 / 56–78 / 23–50) and body IDs renumbered
  (RZCD→RvCL…). Consequence: the assembly's fin references broke (partId RZCD gone, Fastened 4
  connector detId → "", Circular pattern ERROR) → the 3 pattern fins disappeared.
- **Repaired `curvedFinAssy`:** deleted the dead `Fastened 4` mate and the old seed instance;
  re-inserted the fin as 3 fragments × 4 stowed rotations = **12 instances** (RvCD/RvCH/RvCL at
  0/90/180/270° about the can axis). Instances now 19 (7 base + 12 fin fragments).
  Remaining states: Fastened 2, Fastened 3, Revolute 2, Revolute 3 → **OK**;
  `Circular pattern 1` → **ERROR** — deleteFeature returns 200 but it persists, updateFeature =
  "Not yet supported" → needs manual delete in UI.
- Screenshot: `assy_repaired_iso.png`, `assy_repaired_top.png`; `curvedfin_after_prot_edit.png`
  shows the 3 fin fragments.

### Rolled back — reinforcement removed (user: overlaps the fins)

Restored version **"Before reinforcement"** (`862012cf130f484bd4de4e4b`) into the workspace
(new microversion `027346d3942cac01daffcff6`). Result: the rings + rib blocks are gone
(prot 19.15 cm³ again), CurvedFin is back to its single fin body (`RZCD` 31f + `ROCH` 7f),
curvedFinAssy is back to 11 instances with all 6 features OK (Fastened 2,3,4; Revolute 2,3;
Circular pattern 1) — the stowed closed-can assembly. Screenshot: `assy_final_restored_iso.png`.

---

## Round 6 — missing 4th fin fix + motion simulation (activated pose)

- **Missing fin:** occurrence `INdRZHjJTHyw/Uj4s` (Part 2 <4>) was `hidden:true`; the pattern
  regenerates it even if deleted. Fix: inserted a fresh visible CurvedFin (`RZCD`) instance
  `MgZNmAnJdOUVgVMKj` at the same transform (Rz 270°, T=(-36.839, 27.485, 29.641)).
  Now 4 visible fins (+1 hidden pattern ghost).
- Snapshot version **"Sim start (stowed, 4 fins)"** `2bb3add504377c7b7f8e3b04`.
- **Activated pose** (applied via transformOccurrences / updateMateValues):
  1. deleted `Fastened 2` (plat↔prot) and `Fastened 4` (container↔fin seed) to allow motion;
  2. **fins deployed**: rotated 90° about each hinge line (hinge ∥ X at y 29.62, z 27.2, −90°
     about +X for the +Y fin; transform = Rz(k)·R_h + T_prot). Moving the seed → Circular
     pattern auto-deployed the 3 pattern fins;
  3. **launcher**: plat lifted +45 mm (spring stroke) → hub follows via Revolute 2;
  4. Revolute 2 (hub) rotated 45°, Revolute 3 (servo) rotated 60° via updateMateValues.
- Screenshots: `sim_activated_iso2.png`, `sim_activated_top2.png` (earlier stage: sim_activated_iso).
- Remaining features all OK: Fastened 3, Revolute 2, Revolute 3, Circular pattern 1.
- Return to stowed: restore version `2bb3add504377c7b7f8e3b04` (brings back Fastened 2/4).
- Parachute instance stays suppressed (not part of simulated motions).

---

## Round 7 — applied to the ORIGINAL document (c37c073e…)

Original doc `c37c073e102233515a34b28d` / workspace `1c6354bc38cb90eb514373e3` now holds the
reworked model (clone content). Done with `moveElementsToDocument` (moves, not copies):
- snapshot first: original version **"Before applying ZCode improvements"** `d8bd043077da88880b53ac45`
  (rollback point).
- deleted the old original elements (last tab can't be deleted → FinPin kept) and moved the 21
  other clone elements into the original → 22 elements, clean names, references remapped, all OK.
- **New element ids in original**: curvedFinAssy `01f6651bca4142940a1e4598`, prot `49719763cc8f71817c335c23`,
  CurvedFin `2c98be87f4183c304f59afc2`, plat `ce747288a45d54125549d3d6`, servo `04b8fe056fd27b5e70a8dc19`,
  ParaContainer `8953c5b6fa0e299f6ccaa3fd`, parachuteBearingMntv2 `fc84460d91db18caf463d3f5`,
  FinPin `cf92a332df2438719daaf878`.
- state = "Sim start (stowed, 4 fins)": stowed closed can, 12 instances, 4 visible fins (+1 hidden
  ghost), 6 features OK (Fastened 2,3,4; Revolute 2,3; Circular pattern 1).
- new original version **"ZCode improvements applied"** `c3a8aff3c98de81a4a1a9d2d`.
- The activated simulation pose was NOT carried over (clone was restored to Sim start to recover
  from the move; can re-apply with the sim transforms documented in Round 6).
- Clone doc now contains only FinPin (637fc10d…) — its versions still hold everything.

---

## Round 8 — tolerance pass (original document)

Version snapshot before edits: **"Before tolerance pass"** `8d5609ed81f20d66bae6bb6d`.

Applied via feature updates in the original doc (measured after):
| fit | change | verified |
|---|---|---|
| Fin-knuckle + prot-lug hinge holes | prot `Sketch 4` DIAMETER **2.0 → 2.2 mm** (CurvedFin's Sketch 9 hole is a PROJECTED edge → follows automatically) | r = 1.1 mm on prot & CurvedFin |
| Spring-tube sliding fit | plat `Sketch 6` DIAMETER **10.5 → 10.1 mm** (×2) → plat tube OD 10.1 in prot tube ID 10.5 | r 5.25 → 5.05; 0.2 mm/side clearance |
| Disk 4× holes | prot `Sketch 11` DIAMETER **2.5 → 2.7 mm** (×4) | r = 1.35 mm on both disks |

Deliberately NOT changed: knuckle axial gaps already 0.2 mm; FinPin Ø1.8 now runs in Ø2.2 holes
(0.2 mm/side); hub bore Ø8 vs plat peg Ø4 already loose; fin arc vs `can` part studio (can not in
assembly; fin does not intersect prot in the stowed pose).
Assembly still OK: 6 features OK, 12 instances. Pre-existing INFO/WARNING states unchanged
(prot 2, plat Sketch 6 MISSING_EXT_REF).
