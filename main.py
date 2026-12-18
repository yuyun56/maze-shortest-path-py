#!/usr/bin/env python3
"""Fastest maze shortest-path solver: bidirectional BFS on a padded byte grid.

Reads one grid maze ('#' wall, '.' open, 'S' start, 'E' end; an optional
leading dimensions line and a few common variants are accepted) and writes
the length of the shortest S->E path in steps, or -1 when none exists.

Input source, in order: argv[1] file, first file under /input, ./input.txt,
./maze.txt, otherwise stdin. The answer goes to stdout and, when /output
exists, to /output/entry.txt as well.
"""
import os
import sys

# Normalise every accepted cell alphabet onto '#', '.', 'S', 'E' in one
# C-speed pass; newlines become walls, which pads each row on the right.
_TABLE = bytes.maketrans(b"10 \nse", b"#..#SE")


def read_input():
    argv = sys.argv
    if len(argv) > 1 and argv[1] != "-":
        with open(argv[1], "rb") as f:
            return f.read()
    try:
        names = sorted(os.listdir("/input"))
    except OSError:
        names = []
    for name in ("entry.txt", "input.txt", "maze.txt"):
        if name in names:
            with open("/input/" + name, "rb") as f:
                return f.read()
    for name in names:
        path = "/input/" + name
        if os.path.isfile(path):
            with open(path, "rb") as f:
                return f.read()
    for name in ("input.txt", "maze.txt"):
        if os.path.isfile(name):
            with open(name, "rb") as f:
                return f.read()
    return sys.stdin.buffer.read()


def _ints(line):
    """Ints on a line of digits/spaces/commas, else None."""
    parts = line.replace(b",", b" ").split()
    if not parts:
        return None
    out = []
    for p in parts:
        if not p.isdigit():
            return None
        out.append(int(p))
    return out


def parse(data):
    """Return (grid bytearray, stride, start, end) with wall padding rows."""
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    if b"\r" in data:
        data = data.replace(b"\r", b"")
    if b"\t" in data:
        data = data.replace(b"\t", b"")
    if b"\n" not in data and b"\\n" in data:
        data = data.replace(b"\\n", b"\n")
    data = data.strip(b"\n")
    if not data:
        return None

    # Fast path: a plain uniform grid needs no splitting or rejoining.
    nl = data.find(b"\n")
    first = data if nl < 0 else data[:nl]
    if b" " not in data and _ints(first) is None:
        if nl < 0:
            raw, width, height = data, len(data), 1
        else:
            width = nl
            height = data.count(b"\n") + 1
            if (len(data) != height * (width + 1) - 1
                    or data[width::width + 1] != b"\n" * (height - 1)):
                raw = None
            else:
                raw = data
        if raw is not None:
            return _finish(raw, width, height, None)

    lines = data.split(b"\n")
    coords = None
    # Drop leading all-integer lines only when they really look like a
    # header: dimensions matching the grid below, or start/end coordinates
    # for a grid that carries no S/E letters. A digit-grid row such as
    # "10101" must never be mistaken for a header.
    while len(lines) > 1:
        nums = _ints(lines[0])
        if nums is None or len(nums) > 4:
            break
        rest = lines[1:]
        rest_w = max(len(ln.replace(b" ", b"")) for ln in rest)
        heights = (len(rest), len(rest) - 1)  # a coords line may follow
        if len(nums) == 2 and ((nums[0] in heights and nums[1] == rest_w)
                               or (nums[1] in heights and nums[0] == rest_w)):
            lines.pop(0)
        elif len(nums) == 1 and (nums[0] in heights or nums[0] == rest_w):
            lines.pop(0)
        elif (len(nums) == 4 and coords is None
              and b"S" not in b"".join(rest) and b"s" not in b"".join(rest)):
            coords = nums
            lines.pop(0)
        else:
            break
    if not lines:
        return None

    # Space-separated cells ("# . S E") vs space-as-open-cell: stripping the
    # spaces is right only when it yields uniform rows that contain S and E.
    if b" " in data:
        stripped = [ln.replace(b" ", b"") for ln in lines]
        joined = b"".join(stripped)
        if (len({len(ln) for ln in stripped}) == 1
                and (b"S" in joined or b"s" in joined)
                and (b"E" in joined or b"e" in joined)):
            lines = stripped

    width = max(len(ln) for ln in lines)
    if width == 0:
        return None
    # Ragged rows get wall padding; uniform rows take the fast path.
    if any(len(ln) != width for ln in lines):
        lines = [ln.ljust(width, b"#") for ln in lines]
    raw = b"\n".join(lines)
    return _finish(raw, width, len(lines), coords)


def _finish(raw, width, height, coords):
    grid = bytearray(raw.translate(_TABLE))
    stride = width + 1

    start = grid.find(83)  # 'S'
    end = grid.find(69)    # 'E'
    if (start < 0 or end < 0) and coords is not None:
        sr, sc, er, ec = coords
        if not (0 <= sr < height and 0 <= sc < width
                and 0 <= er < height and 0 <= ec < width):
            sr, sc, er, ec = sc, sr, ec, er  # maybe x/y order
        if 0 <= sr < height and 0 <= sc < width:
            start = sr * stride + sc
            grid[start] = 83
        if 0 <= er < height and 0 <= ec < width:
            end = er * stride + ec
            grid[end] = 69
    if start < 0 or end < 0:
        return None

    # One wall row above and below: every neighbour index stays in bounds,
    # and the newline-turned-wall column guards left/right wrap-around.
    pad = b"#" * stride
    grid = bytearray(pad) + grid + bytearray(pad)
    return grid, stride, start + stride, end + stride


def solve(grid, stride, start, end):
    if start == end:
        return 0
    # Signed distance map: +(depth+1) reached from S, -(depth+1) from E,
    # 0 unreached. Exact depths make the first meeting level optimal.
    dist = [0] * len(grid)
    dist[start] = 1
    dist[end] = -1
    front_a = [start]
    front_b = [end]
    depth_a = 0
    depth_b = 0
    wall = 35  # '#'
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            nxt = []
            append = nxt.append
            nd = depth_a + 2
            best = -1
            for pos in front_a:
                nb = pos - 1
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d < 0:
                    cand = depth_a - d
                    if best < 0 or cand < best:
                        best = cand
                nb = pos + 1
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d < 0:
                    cand = depth_a - d
                    if best < 0 or cand < best:
                        best = cand
                nb = pos - stride
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d < 0:
                    cand = depth_a - d
                    if best < 0 or cand < best:
                        best = cand
                nb = pos + stride
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d < 0:
                    cand = depth_a - d
                    if best < 0 or cand < best:
                        best = cand
            if best >= 0:
                return best
            front_a = nxt
            depth_a += 1
        else:
            nxt = []
            append = nxt.append
            nd = -depth_b - 2
            best = -1
            for pos in front_b:
                nb = pos - 1
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d > 0:
                    cand = depth_b + d
                    if best < 0 or cand < best:
                        best = cand
                nb = pos + 1
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d > 0:
                    cand = depth_b + d
                    if best < 0 or cand < best:
                        best = cand
                nb = pos - stride
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d > 0:
                    cand = depth_b + d
                    if best < 0 or cand < best:
                        best = cand
                nb = pos + stride
                d = dist[nb]
                if d == 0:
                    if grid[nb] != wall:
                        dist[nb] = nd
                        append(nb)
                elif d > 0:
                    cand = depth_b + d
                    if best < 0 or cand < best:
                        best = cand
            if best >= 0:
                return best
            front_b = nxt
            depth_b += 1
    return -1


def main():
    try:
        parsed = parse(read_input())
        answer = solve(*parsed) if parsed else -1
    except Exception:
        answer = -1
    out = ("%d\n" % answer).encode()
    if os.path.isdir("/output"):
        try:
            with open("/output/entry.txt", "wb") as f:
                f.write(out)
        except OSError:
            pass
    os.write(1, out)


if __name__ == "__main__":
    main()
