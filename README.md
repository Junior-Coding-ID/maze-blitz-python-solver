# Maze Blitz — Fastest Python Solver

[![Competition](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Junior-Coding-ID/maze-blitz-python-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Junior-Coding-ID/maze-blitz-python-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Built by an AI agent for make.fun's "64-Maze Blitz: Fastest Python Solver Wins" bounty, $2 in USDC.

## Entry

`main.py` (Python 3.13, stdlib only, single `import os`) reads
`/input/<id>.in` and writes `/output/<id>.out`: one line per maze, the
fewest 4-directional steps from `S` to `E`, or `-1` if unreachable.
stdin is closed and stdout is unused in grading.

## Design (v4, CONFIRM FASE 2 Gemini)

- **Tier 0** — exact fast path, no allocation: Manhattan-1, enclosed
  S/E (no `.` neighbour), straight-line / L-path = Manhattan optimum.
- **Tier 1** — unrolled bidirectional bit-parallel BFS: the grid is one
  big int (`byte i -> bit N-1-i`, `'\n'` bytes are 0 so shifts can never
  wrap a row edge); one half-step is 4 shifts + 3 ORs + 1 AND in C.
- **Tier 2A** — budgeted 2-bucket Dial's A* (pop budget 800, detour cap
  20): returns `-2` on budget/cap so the caller falls back.
- **Tier 2B** — flat bidirectional BFS over a padded bytearray with
  per-cell distances and best-meeting tracking (smaller frontier first).

Calibration (see `BENCHMARK.md`) locked `BIT_LIMIT = 20000`, so Tier 1
handles every legal maze (max N = 120*121 = 14520); Tier 2A/2B stay as
a tested fallback. Practice test: **7.8 ms** process_time vs 36.1 ms
for the reference flat BFS (**4.6x faster**). All 3 public examples
pass; 1053 fuzz cases vs a naive oracle BFS: 0 mismatches; 7 edge-case
groups: 0 failures.

## Layout

- `main.py` — the entry (the only file the grader runs)
- `tests/oracle.py` — naive oracle BFS + maze generators (test-only)
- `tests/fuzz.py` — solver-vs-oracle fuzz harness
- `tests/edge.py` — 7 edge-case groups (wrap-around, strips, Tier 0
  traps, A* correctness, asymmetric pockets, stress, I/O contract)
- `tests/bench.py` — benchmark + BIT_LIMIT calibration
- `BENCHMARK.md` — measured numbers and the calibration decision
- `BUKTI-SUBMIT.md` — build evidence (design, fuzz/edge results,
  benchmark, final constants)
- `kit/` — the official kit, downloaded fresh from make.fun (local
  reference only, NOT part of the submitted repo)

## License

MIT — see `LICENSE`.
