# CanSat CFD — external aerodynamics of the CanSat

Steady RANS (Spalart–Allmaras, OpenFOAM v2512) CFD of the CanSat in three
configurations at a 20 m/s descent wind: fins deployed at 90°, fins stowed
(as supplied), and one CurvedFin alone.

The report is [REPORT.md](REPORT.md); the LaTeX source and built PDF are
[report.tex](report.tex) and [report.pdf](report.pdf).

## Layout

| Directory / file | Contents |
|---|---|
| `REPORT.md`, `report.tex`, `report.pdf`, `report_figs/` | the report (markdown mirror, LaTeX source, built PDF, figures embedded in the LaTeX) |
| `cad/` | STEP/STL CAD exports (deployed-fin STEP, stowed-can envelope bodies) and CAD preview images |
| `meshes/` | Gmsh volume meshes (MSH 2.2, mm), incl. `meshes/v1/` first-generation (superseded). Meshes are not tracked in git; archives of `cad/` and `meshes/` are in `artifacts/` |
| `artifacts/` | Compressed archives of `cad/` and `meshes/` (`.tar.xz`) so a fresh clone gets the untracked inputs/meshes. Extract at the repo root: `tar -xf artifacts/cad.tar.xz && tar -xf artifacts/meshes.tar.xz && tar -xf artifacts/meshes-v1.tar.xz` |
| `cases/` | the three OpenFOAM cases (`0/`, `system/`, mesh-independent files tracked). Time directories, VTK dumps and polyMesh are gitignored by design |
| `figs/` | CFD renders (ParaView) referenced by the report |
| `results/` | force/moment summaries (MD/JSON), surface statistics, comparison plots |
| `scripts/` | the pipeline, grouped by stage: `build/` (CAD → mesh → case files), `solve/` (launch/monitor/stop `simpleFoam`), `postprocess/` (figures, tables, report figures), `diagnostics/` (one-off mesh development probes); `scripts/gpy` is the python wrapper |
| `refs/` | reference screenshots used as visual targets |
| `logs/` | diagnostic/run logs and completion markers from the campaign |

## Reproduce a case

Run everything from the repository root:

```bash
./scripts/gpy scripts/build/build_mesh.py deployed        # meshes/deployed.msh
bash scripts/build/prep_case.sh deployed vessel           # cases/deployed: mesh + case files + cleanup
cd cases/deployed && simpleFoam                      # solve
```

Then, from the repository root: `./scripts/gpy scripts/postprocess/surface_stats.py` (etc.);
see [REPORT.md](REPORT.md) §9 for the full reproduce sequence. Notes:

* Rendering figures needs ParaView's `pvbatch`
  (`scripts/postprocess/render_vtk.py`); the summary tables and comparison plots only need
  `scripts/gpy` (python 3.14.11 + numpy/matplotlib/gmsh).
* The stowed case was meshed from the as-supplied assembly STEP
  (`curvedFinAssy.step`), which lives outside this repo (`~/Downloads/`); it is
  not included here.
* Heavy generated artifacts (time directories, VTK dumps, polyMesh) are not
  tracked in git (see `.gitignore`); they are reproducible from the scripts.
* The deployed case's intermediate time directories (225–300) are not on
  disk; the deployed results in `results/summary.md` are intact.
