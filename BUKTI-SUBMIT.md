# BUKTI-SUBMIT — Maze Blitz v-next (solver v4)

Bounty: https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142
Pot $2 top 3. Deadline 15 Des 08:00 WIB. Leader @toan-nguyen-3 9,7 ms.
Repo tujuan (parent upload, BUKAN build agent): Junior-Coding-ID/maze-blitz-python-solver (BARU).
Entrypoint: `main.py` di root repo (Python 3.13 stdlib, hanya `import os`).
Kontrak I/O: baca /input/<id>.in, tulis /output/<id>.out; stdin ditutup, stdout tidak dibaca.
Kit resmi: diunduh FRESH dari https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/kit
(HTTP 200, 8.918.286 byte, bundle sha256 5b8899ffb007b5ed035505b68046f9a2c8689df24d3e44f21e40a9b3178aa419)
ke direktori build ini (kit/ — HANYA referensi lokal, TIDAK termasuk repo yang di-upload).
Aturan kunci dari kit (RULES.txt): tiap maze tepat satu S dan satu E di sel berbeda
(jawaban -1 atau >= 1); satu hidden test maks 250.000 sel; cap 0,75 dtk/test
wall time termasuk start Python; repo maks 1 MiB; tiap entry dijalankan 2x
dan kedua run harus menulis jawaban sama. Koreksi terhadap FASE 1/2: cap
"0,75 dtk" TIDAK ditemukan di halaman bounty tetapi ADA di RULES.txt (per
hidden test); T bervariasi 1-64; tidak ada aturan stdlib-only eksplisit di
halaman, tetapi kit menetapkan Python 3.13 stdlib only.

## Desain v4 (CONFIRM FASE 2 Gemini)
Share FASE 2: https://share.gemini.google/qT9NBOh9Tv5S
- Tier 0: fast path eksak tanpa alokasi (M==1, S/E terkepung, straight-line/L-path = Manhattan).
- Tier 1: bidirectional bit-parallel BFS (byte i -> bit N-1-i; '\n' = 0 cegah wrap).
- Tier 2A: budgeted 2-bucket Dial's A* (pop budget 800, detour cap 20) -> -2 fallback.
  Perbaikan atas spek FASE 2 (ditemukan saat implementasi): node yang
  di-generate ulang dengan f lebih kecil HARUS pindah dari bucket nxt ke
  cur (tanpa ini, g suboptimal bisa lolos dan jawaban bisa overestimate);
  pop yang selnya sudah closed di-skip sebagai stale (node yang sama bisa
  ada di list cur dan nxt sekaligus setelah pindah).
- Tier 2B: flat bidirectional BFS + array dist per sel + best-meeting
  tracking (smaller-frontier-first). Bukti kebenaran: meeting dicek
  terhadap seluruh visited set sisi lain (bukan hanya frontier) dengan
  dist tersimpan, jadi kandidat = jarak eksak; berhenti saat d+1 >= best
  di kedua sisi.
- Kalibrasi final: BIT_LIMIT = 20000 (Tier 1 menangani semua maze legal,
  maks N = 120*121 = 14520). Tier 2A/2B tetap di file sebagai fallback teruji.

## Koreksi bug saat build (dicatat jujur)
1. Bit-layout: `int.from_bytes(..., 'big')` memetakan byte i ke bit
   8*(N-1-i), BUKAN bit (N-1-i) — solver awal mengembalikan -1 massal di
   semua contoh publik. Diperbaiki ke `int(block.translate(_BMAP), 2)`
   dengan tabel ASCII '0'/'1' (teruji: int(b'1'*14520, 2) OK, 27,6 us).
2. Edit `if __name__ == "__main__"` sempat merusak `def main():`
   (match substring) — diperbaiki, sintaks OK, contoh lolos lagi.
3. Artefak tes: satu run contoh sempat gagal diff karena /input berisi
   file sisa dari tes g7 (a.in/b.in) sehingga solver memilih file
   pertama (a.in) — BUKAN bug solver; dibersihkan, ketiga contoh MATCH.

## Hasil tes (semua di VM ini, Python 3.12.3)
- Contoh publik kit (3/3 MATCH): ex1-brief, ex2-edges, p1-practice.
  Wall incl. start Python: ex1 ~38 ms, ex2 ~35 ms, practice ~77 ms
  (cap 0,75 dtk/test — headroom besar).
- Fuzz solver-vs-oracle (naive BFS): seed 1: 234 kasus OK; seed 2: 468
  kasus OK; seed 3: 351 kasus OK — TOTAL 1053 kasus, 0 mismatch.
  Korpus: 9 kelas (open 5%, random 15%/30%, rooms, snake 1-/2-wide,
  DFS perfect, U-trap, pocket) x ukuran 2x2, 2x120, 120x2, 15x15, 25x25,
  40x40, 45x45, 59x60, 60x60, 62x62, 75x75, 120x120.
- Edge-case 7 kelompok: 0 failures (2x2 semua kombinasi 48 kasus,
  strip, batas BIT_LIMIT 59x60 vs 60x60, jebakan Tier 0, A* langsung +
  budget monkeypatch 1/5/50/200 + detour cap 0, pocket asimetris kedua
  cabang, stress 22 maze 120x120 dalam 165,4 ms + 64x62x62 dalam
  130,7 ms, I/O: CRLF / tanpa trailing newline / spasi trailing /
  baris kosong / T=1 vs T=64 / banyak file .in / stdout kosong).
- Benchmark (BENCHMARK.md): practice 7,8 ms process_time (referensi
  flat BFS 36,1 ms = 4,6x lebih cepat); paket sintetis 12-test 110,1 ms
  (vs 202,7 ms pada BIT_LIMIT=3600). Trade-off jujur: serpentine f10
  61,7 ms vs 40,3 ms (Tier 2) — ditimbang oleh f08 0,9 vs 88 ms.

## Repo (yang di-upload parent — kit/ TIDAK termasuk)
main.py, README.md (3 badge live), LICENSE (MIT), BENCHMARK.md,
BUKTI-SUBMIT.md, tests/ (oracle.py, fuzz.py, edge.py, bench.py).
Ukuran repo dan sha256 dicatat di laporan akhir build agent (parent
verifikasi ulang sebelum upload).
