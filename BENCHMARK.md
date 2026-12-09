# BENCHMARK.md — Maze Blitz solver v4 (calibration)

Machine: this VM, Python 3.12.3 (grader uses Python 3.13.17; ratios, not
absolute times, are what transfer). Metric: `time.process_time()`,
best of 3 runs, in-process (interpreter start excluded).
Null-entry control (child CPU of `python3 -c pass`, median of 5): 26.1 ms.
Reference: flat single-sided BFS, layer by layer, padded bytearray
(the shape of the kit's reference program).

## Practice test (kit p1-practice.in: 40 mazes, 212,393 cells)

| config | process_time | answers |
|---|---|---|
| reference flat BFS | 36.1 ms | matches kit |
| BIT_LIMIT=2000 | 32.3 ms | ok |
| BIT_LIMIT=3000 | 29.3 ms | ok |
| BIT_LIMIT=3600 | 26.6 ms | ok |
| BIT_LIMIT=4200 | 25.1 ms | ok |
| BIT_LIMIT=5000 | 23.2 ms | ok |
| BIT_LIMIT=6400 | 23.2 ms | ok |
| BIT_LIMIT=inf (always bit-BFS) | **7.8 ms** | ok |

A_POP_BUDGET sweep at BIT_LIMIT=3600 (practice): 400 → 29.9 ms,
800 → 27.3 ms, 1600 → 25.6 ms (all answers ok). The budget barely
matters once bit-BFS takes the large mazes.

## Synthetic 12-test pack (seed 99, shapes mirroring RULES.txt f01..f12)

| test | BIT_LIMIT=3600 | BIT_LIMIT=6400 | always-bit |
|---|---|---|---|
| f01 64 small | 0.9 ms | 0.9 ms | 0.9 ms |
| f02 64 random | 2.6 ms | 2.5 ms | 2.6 ms |
| f03 64 mixed | 2.6 ms | 2.2 ms | 2.2 ms |
| f04 37 dense | 12.2 ms | 7.2 ms | 4.0 ms |
| f05 31 mixed | 2.1 ms | 1.7 ms | 1.8 ms |
| f06 29 rooms | 0.2 ms | 0.3 ms | 0.4 ms |
| f07 19 open | 1.8 ms | 1.8 ms | 3.8 ms |
| f08 26 pocket | 98.3 ms | 88.0 ms | **0.9 ms** |
| f09 19 cave | 1.6 ms | 1.7 ms | 2.4 ms |
| f10 39 serpentine | 40.3 ms | 40.3 ms | 61.7 ms |
| f11 31 perfect | 35.1 ms | 30.9 ms | 27.9 ms |
| f12 1x 120x120 | 2.3 ms | 2.4 ms | 1.6 ms |
| **pack total** | **202.7 ms** | **179.9 ms** | **110.1 ms** |

## 62x62 crossover check (64 mazes, U-trap + DFS)

BIT_LIMIT=3600: 47.8 ms. BIT_LIMIT=4100: 12.6 ms. BIT_LIMIT=4500: 12.5 ms.
62x62 (N=3906) sits just above the original 3600 cut and pays the
Tier 2A sunk cost + flat-BFS fallback; bit-BFS is ~4x faster there.

## Decision (final lock)

**BIT_LIMIT = 20000** (above the legal maximum N = 120*121 = 14520), so
the bit-parallel Tier 1 handles every legal maze. The FASE 2 design
assumed a pymalloc 512-byte cliff would cap bit-BFS at ~3600 bits, but
measured big-int shifts stay fast to 14520 bits (4 shifts on a
14520-bit int: ~3.6 us), and the Tier 2A sunk cost + flat fallback is
slower almost everywhere. Always-bit wins the practice test 4.6x over
the reference flat BFS (7.8 ms vs 36.1 ms) and the pack 1.8x over the
3600 policy (110 ms vs 203 ms).

Known trade-off, stated honestly: long-path serpentine (f10) is slower
under always-bit (61.7 ms vs 40.3 ms) because bit-BFS pays one
full-width big-int step per half-step of a ~4000-step path while the
flat BiBFS pays per frontier cell (1-2 cells per layer). That 22 ms
regression is outweighed by the pocket test (f08: 0.9 vs 88 ms — the
pocket side exhausts in ~3 bit steps) and the practice test. Tier 2A/2B
remain in main.py as a tested fallback for inputs above the limit.

## Targets vs leader

Board leader @toan-nguyen-3: 9.7 ms (dev-phase cpu_us, net of null).
This solver on the kit practice test: 7.8 ms process_time in-process
(excluding interpreter start; the dev total adds ex1 + ex2, both tiny).
Local numbers cannot be compared directly with board cpu_us (different
machine, ~4x grader slowdown vs a fast laptop); the comparison that
matters locally is vs the reference: **4.6x faster on practice**.

## Per-case wall times (whole run incl. Python start, this VM)

ex1-brief: ~38 ms, ex2-edges: ~35 ms, p1-practice: ~77 ms wall
(all under the 0.75 s per-case cap by a wide margin; the grader's
Python start is 0.04-0.14 s, still leaving >0.5 s of headroom).
