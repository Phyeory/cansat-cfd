# CanSat CFD — force summary (V = 20 m/s, Spalart–Allmaras, Re_D = 8.8×10⁴)

Averaged over the last 20% of each run. Reference area A = 34.22 cm² (Ø66 mm disc), l = 103.2 mm, CoR at z = 51.6 mm on the can axis.

| Quantity | Fins deployed (4 × 90°) | Fins stowed | Single fin |
|---|---|---|---|
| Iterations (samples averaged) | 300 (6) | 300 (6) | 300 (6) |
| Drag coefficient C_D | 5.1318 | 1.1091 | 0.0878 |
| C_D ± σ | 0.06593 | 0.00460 | 0.00033 |
| Lift coefficient C_L (x) | -0.0139 | -0.0277 | -0.0047 |
| Lift σ | 0.02613 | 0.00040 | 0.00015 |
| Side-force coefficient C_S (y) | 0.0535 | -0.0381 | 0.0202 |
| Pitching moment C_m (about CoR) | -0.01446 | 0.00661 | 0.01048 |
| Yaw moment C_n | -0.06072 | -0.02123 | 0.02746 |
| Roll moment C_l | 0.00245 | -0.00210 | 0.00167 |
| **Drag force F_z** [N] | 4.301 | 0.930 | 0.074 |
|   — pressure part [N] | 4.290 | 0.909 | 0.061 |
|   — viscous part [N] | 0.011 | 0.020 | 0.013 |
| Side force F_x [N] | -0.0117 | -0.0232 | -0.0040 |
| Side force F_y [N] | -0.0449 | 0.0319 | -0.0169 |
| Moment M_x [N·mm] | -5.252 | -1.836 | -2.376 |
| Moment M_y [N·mm] | 1.250 | -0.572 | -0.907 |
| Moment M_z [N·mm] | 0.212 | -0.181 | 0.144 |
| Axial-force centre of pressure x [mm] | -0.291 | 0.615 | 12.318 |
| Axial-force centre of pressure y [mm] | -1.221 | -1.976 | -32.268 |

**Deployed/stowed drag ratio: 4.63×** — deploying the four fins multiplies the drag by 4.63.
Single-fin C_D = 0.0878: the CurvedFin in its own CAD frame (spanwise aligned with the flow, 43 mm curved chord x 70 mm span), no body. Corrected: the mesh-cleaning step folded 20 stray far-field wall faces (3679 mm^2, domain corners) into the fin patch; their 0.322 N pressure force and 0.0517 N*m moment are subtracted (surface integration of the VTK patch). The flow around the fin itself is unaffected.
