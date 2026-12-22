# Where did the GPU speedup go?

On Ariane133, isolated global placement took 41.58 seconds using 16 CPU threads and 5.62 seconds with GPU acceleration. Across the job from a common floorplan through GDS, the observed wall times were 2,049.09 and 2,030.42 seconds. **A 7.40× placement speedup translated into a 1.009× ratio for the longer job.** The accelerated placement stage also behaved differently when timing and routing feedback were enabled.

Run `python3 analyze.py` to reproduce all ratios from the archived numeric samples. The hardware was a Xeon Platinum 8470 and an H100 80 GB HBM3. A ratio above one favours the accelerator. Each row divides median CPU time by median GPU time. Times are seconds.

| Operation | CPU | GPU path | Ratio |
|---|---:|---:|---:|
| Synthesis, 48,705 AND ROM | 0.634 | 1.034 | 0.61× |
| Synthesis, deep 214,335 AND graph | 26.237 | 51.233 | 0.51× |
| Synthesis, wide 5,006,470 AND graph | 299.273 | 12.644 | 23.67× |
| Isolated placement, 16 CPU threads | 41.583 | 5.621 | 7.40× |
| Isolated placement including process overhead | 46.037 | 10.829 | 4.25× |
| In-flow timing and routability driven placement | 272.490 | 237.210 | 1.15× |
| Global routing inside the same jobs | 406.470 | 480.330 | 0.85× |

## What each clock measured

- [Synthesis](synthesis.csv) compares ABC and CULS running resyn2 on identical per-design input graphs over three alternating pairs. Output AND counts differ. Timing alone cannot establish functional equivalence or timing closure.
- [Placement](placement.csv) covers OpenROAD global placement on 159,034 movable cells and 132 macros. Each setting ran twice. The GPU path used four host threads. Both the placement timer and process wall time are retained, along with half-perimeter wirelength in micrometres.
- [Flow](flow.csv) records two OpenROAD Flow Scripts jobs on Nangate45 with 16 host threads each. Both started from the same floorplan. Selected placement and routing timers are included within the wall time. Other phases also ran. Routing stayed on the CPU in both jobs.

One job per mode cannot separate a roughly 19-second difference from run-to-run variation. These are observations for these tool builds and designs. The scripts replay the arithmetic only and require no design files, tools or accelerator.
