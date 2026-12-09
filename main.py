# Maze Blitz — main.py (chunk 1)
# Fast exact shortest-path solver for 64 grid mazes.
# Reads /input/<id>.in, writes /output/<id>.out. stdin closed, stdout unused.
# Design v4 (CONFIRM FASE 2 Gemini, share https://share.gemini.google/qT9NBOh9Tv5S).
# Chunk 1: I/O + Tier 0 + Tier 1 (bit-parallel BiBFS) + Tier 2B (flat BiBFS).
# Chunk 2 adds Tier 2A (budgeted 2-bucket Dial's A*) in front of Tier 2B.
import os

# Calibrated 2026-12-09 (see BENCHMARK.md): BIT_LIMIT=20000 means the
# bit-parallel Tier 1 handles every legal maze (max N = 120*121 = 14520).
# The sweep showed always-bit beats the Tier 2 path on the practice test
# (7.8 ms vs 26.6 ms) and on the synthetic 12-test pack (110 ms vs
# 203 ms); the only regression is long-path serpentine (f10: 62 vs 40 ms),
# outweighed by the pocket-test gain (f08: 0.9 vs 88 ms). Tier 2A/2B
# stay in the file as a tested fallback for inputs above the limit.
BIT_LIMIT = 20000
A_POP_BUDGET = 800
A_MAX_DETOUR = 20

_bm = bytearray(b"0" * 256)
_bm[46] = 49  # '.' -> '1'
_bm[83] = 49  # 'S' -> '1'
_bm[69] = 49  # 'E' -> '1'
_BMAP = bytes(_bm)


def _parse(data):
    # Fast path: input guaranteed clean (LF endings, no blank lines).
    # Returns list of (block, R, C) or None if the layout does not align.
    if b"\r" in data:
        data = data.replace(b"\r", b"")
    if not data.endswith(b"\n"):
        data += b"\n"
    pos = 0
    nl = data.find(b"\n", pos)
    if nl < 0:
        return None
    try:
        t = int(data[pos:nl])
    except ValueError:
        return None
    pos = nl + 1
    mazes = []
    for _ in range(t):
        nl = data.find(b"\n", pos)
        if nl < 0:
            return None
        parts = data[pos:nl].split(b" ")
        if len(parts) != 2:
            return None
        try:
            r = int(parts[0])
            c = int(parts[1])
        except ValueError:
            return None
        pos = nl + 1
        w = c + 1
        n = r * w
        if pos + n > len(data):
            return None
        mazes.append((data[pos:pos + n], r, c))
        pos += n
    if pos != len(data):
        return None
    return mazes


def _parse_lines(data):
    # Fallback: line-based parser, tolerant of CRLF, trailing spaces,
    # missing trailing newline and blank lines between mazes.
    rows = []
    for ln in data.split(b"\n"):
        ln = ln.rstrip(b"\r \t")
        if ln:
            rows.append(ln)
    if not rows:
        return None
    try:
        t = int(rows[0])
    except ValueError:
        return None
    i = 1
    mazes = []
    for _ in range(t):
        if i >= len(rows):
            return None
        try:
            r, c = map(int, rows[i].split())
        except ValueError:
            return None
        i += 1
        grid = []
        for _ in range(r):
            if i >= len(rows):
                return None
            ln = rows[i]
            i += 1
            if len(ln) < c:
                ln = ln + b"#" * (c - len(ln))
            grid.append(ln[:c])
        block = b"".join(g + b"\n" for g in grid)
        mazes.append((block, r, c))
    return mazes


def _bit_bibfs(block, r, c, s_idx, e_idx):
    # Tier 1: unrolled bidirectional bit-parallel BFS.
    # Bit mapping: byte i -> bit (N-1-i); '\n' bytes are 0 in passable,
    # so shifts can never wrap around a row edge.
    w = c + 1
    n = r * w
    passable = int(block.translate(_BMAP), 2)
    fa = 1 << (n - 1 - s_idx)
    fb = 1 << (n - 1 - e_idx)
    unv = passable & ~(fa | fb)
    da = 0
    db = 0
    while True:
        f = fa
        cand = ((f << 1) | (f >> 1) | (f << w) | (f >> w)) & passable
        if cand & fb:
            return da + db + 1
        nxt = cand & unv
        if not nxt:
            return -1
        fa = nxt
        unv ^= nxt
        da += 1
        f = fb
        cand = ((f << 1) | (f >> 1) | (f << w) | (f >> w)) & passable
        if cand & fa:
            return da + db + 1
        nxt = cand & unv
        if not nxt:
            return -1
        fb = nxt
        unv ^= nxt
        db += 1


def _budgeted_astar(block, r, c, s_idx, e_idx):
    # Tier 2A: budgeted 2-bucket Dial's A* over a padded bytearray.
    # Returns the distance, -1 if unreachable, or -2 if the pop budget
    # or the detour cap is hit (caller falls back to Tier 2B).
    # vis marks: 46 unvisited '.', 69 'E', 1 closed, 2/3 in cur/nxt
    # (the two marks swap meaning each time f advances by 2).
    # A node re-generated with a smaller f moves from the nxt bucket to
    # the cur bucket; it stays in the nxt list too, so a pop whose cell
    # is already closed is skipped as stale.
    w = c + 1
    n = r * w
    size = n + 2 * w
    vis = bytearray(size)
    vis[w:w + n] = block
    s = s_idx + w
    e = e_idx + w
    sr, sc = divmod(s_idx, w)
    er, ec = divmod(e_idx, w)
    m = (sr - er if sr > er else er - sr) + (sc - ec if sc > ec else ec - sc)
    cm = 2
    nm = 3
    vis[s] = cm
    cur = [s]
    nxt = []
    f_cur = m
    pops = 0
    max_f = m + 2 * A_MAX_DETOUR
    while True:
        if not cur:
            if not nxt:
                return -1
            f_cur += 2
            if f_cur > max_f:
                return -2
            cur, nxt = nxt, []
            cm, nm = nm, cm
        u = cur.pop()
        if vis[u] == 1:
            continue
        vis[u] = 1
        pops += 1
        if pops > A_POP_BUDGET:
            return -2
        ur, uc = divmod(u - w, w)
        hu = (ur - er if ur > er else er - ur) + (uc - ec if uc > ec else ec - uc)
        g = f_cur - hu
        v = u - w
        mv = vis[v]
        if mv == 69:
            return g + 1
        if mv == 46:
            if ur > er:
                vis[v] = cm
                cur.append(v)
            else:
                vis[v] = nm
                nxt.append(v)
        elif mv == nm and ur > er:
            vis[v] = cm
            cur.append(v)
        v = u + w
        mv = vis[v]
        if mv == 69:
            return g + 1
        if mv == 46:
            if ur < er:
                vis[v] = cm
                cur.append(v)
            else:
                vis[v] = nm
                nxt.append(v)
        elif mv == nm and ur < er:
            vis[v] = cm
            cur.append(v)
        v = u - 1
        mv = vis[v]
        if mv == 69:
            return g + 1
        if mv == 46:
            if uc > ec:
                vis[v] = cm
                cur.append(v)
            else:
                vis[v] = nm
                nxt.append(v)
        elif mv == nm and uc > ec:
            vis[v] = cm
            cur.append(v)
        v = u + 1
        mv = vis[v]
        if mv == 69:
            return g + 1
        if mv == 46:
            if uc < ec:
                vis[v] = cm
                cur.append(v)
            else:
                vis[v] = nm
                nxt.append(v)
        elif mv == nm and uc < ec:
            vis[v] = cm
            cur.append(v)


def _flat_bibfs(block, r, c, s_idx, e_idx):
    # Tier 2B: flat bidirectional BFS over a padded bytearray.
    # vis marks: 46 unvisited '.', 1 A-visited, 2 B-visited,
    # 3 A-frontier, 4 B-frontier; 35 '#', 10 '\n', 0 pad are walls.
    # dist[] holds each visited cell's distance from its own side, so a
    # meeting with the other side's visited set (not just its frontier)
    # yields the exact path length. Smaller frontier expands first.
    # Termination: a side stops expanding once d+1 >= best, because no
    # future meeting from that side can beat best.
    w = c + 1
    n = r * w
    size = n + 2 * w
    vis = bytearray(size)
    vis[w:w + n] = block
    s = s_idx + w
    e = e_idx + w
    vis[s] = 3
    vis[e] = 4
    dist = [0] * size
    fa = [s]
    fb = [e]
    da = 0
    db = 0
    best = None
    while True:
        can_a = bool(fa) and (best is None or da + 1 < best)
        can_b = bool(fb) and (best is None or db + 1 < best)
        if not can_a and not can_b:
            return -1 if best is None else best
        if can_a and (not can_b or len(fa) <= len(fb)):
            nxt = []
            ap = nxt.append
            for u in fa:
                v = u - 1
                m = vis[v]
                if m == 46:
                    vis[v] = 3
                    dist[v] = da + 1
                    ap(v)
                elif m == 2 or m == 4:
                    cand = da + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
                v = u + 1
                m = vis[v]
                if m == 46:
                    vis[v] = 3
                    dist[v] = da + 1
                    ap(v)
                elif m == 2 or m == 4:
                    cand = da + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
                v = u - w
                m = vis[v]
                if m == 46:
                    vis[v] = 3
                    dist[v] = da + 1
                    ap(v)
                elif m == 2 or m == 4:
                    cand = da + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
                v = u + w
                m = vis[v]
                if m == 46:
                    vis[v] = 3
                    dist[v] = da + 1
                    ap(v)
                elif m == 2 or m == 4:
                    cand = da + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
            for u in fa:
                vis[u] = 1
            fa = nxt
            da += 1
        else:
            nxt = []
            ap = nxt.append
            for u in fb:
                v = u - 1
                m = vis[v]
                if m == 46:
                    vis[v] = 4
                    dist[v] = db + 1
                    ap(v)
                elif m == 1 or m == 3:
                    cand = db + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
                v = u + 1
                m = vis[v]
                if m == 46:
                    vis[v] = 4
                    dist[v] = db + 1
                    ap(v)
                elif m == 1 or m == 3:
                    cand = db + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
                v = u - w
                m = vis[v]
                if m == 46:
                    vis[v] = 4
                    dist[v] = db + 1
                    ap(v)
                elif m == 1 or m == 3:
                    cand = db + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
                v = u + w
                m = vis[v]
                if m == 46:
                    vis[v] = 4
                    dist[v] = db + 1
                    ap(v)
                elif m == 1 or m == 3:
                    cand = db + 1 + dist[v]
                    if best is None or cand < best:
                        best = cand
            for u in fb:
                vis[u] = 2
            fb = nxt
            db += 1


def _solve_one(block, r, c):
    # Tier 0: exact fast path, no allocation.
    w = c + 1
    s_idx = block.find(b"S")
    e_idx = block.find(b"E")
    sr, sc = divmod(s_idx, w)
    er, ec = divmod(e_idx, w)
    m = (sr - er if sr > er else er - sr) + (sc - ec if sc > ec else ec - sc)
    if m == 1:
        return 1
    # Enclosed check: S or E with no '.' neighbour is unreachable.
    # (M > 1 here, so 'E' cannot neighbour 'S' and vice versa.)
    if not ((sc > 0 and block[s_idx - 1] == 46)
            or (sc < c - 1 and block[s_idx + 1] == 46)
            or (sr > 0 and block[s_idx - w] == 46)
            or (sr < r - 1 and block[s_idx + w] == 46)):
        return -1
    if not ((ec > 0 and block[e_idx - 1] == 46)
            or (ec < c - 1 and block[e_idx + 1] == 46)
            or (er > 0 and block[e_idx - w] == 46)
            or (er < r - 1 and block[e_idx + w] == 46)):
        return -1
    # L-paths (covers the straight-line case too): if either corner path
    # is free of '#', the Manhattan distance is optimal.
    lo_c = sc if sc < ec else ec
    hi_c = ec if sc < ec else sc
    lo_r = sr if sr < er else er
    hi_r = er if sr < er else sr
    if (35 not in block[sr * w + lo_c:sr * w + hi_c + 1]
            and 35 not in block[lo_r * w + ec:hi_r * w + ec + 1:w]):
        return m
    if (35 not in block[lo_r * w + sc:hi_r * w + sc + 1:w]
            and 35 not in block[er * w + lo_c:er * w + hi_c + 1]):
        return m
    n = r * w
    if n <= BIT_LIMIT:
        return _bit_bibfs(block, r, c, s_idx, e_idx)
    d = _budgeted_astar(block, r, c, s_idx, e_idx)
    if d != -2:
        return d
    return _flat_bibfs(block, r, c, s_idx, e_idx)


def main():
    names = sorted(os.listdir("/input"))
    name = None
    for nm in names:
        if nm.endswith(".in"):
            name = nm
            break
    if name is None:
        name = names[0]
    with open(os.path.join("/input", name), "rb") as f:
        data = f.read()
    mazes = _parse(data)
    if mazes is None:
        mazes = _parse_lines(data)
    out = []
    ap = out.append
    for block, r, c in mazes:
        ap(str(_solve_one(block, r, c)))
    cid = name[:-3] if name.endswith(".in") else name
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", cid + ".out"), "wb") as f:
        f.write(("\n".join(out) + "\n").encode())


if __name__ == "__main__":
    main()
