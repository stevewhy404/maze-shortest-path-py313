"""Fastest maze shortest-path solver for the make.fun bounty.

Each test file holds several mazes separated by one empty line.  For every
maze we write the number of moves in a shortest S-to-E path, or -1 when E
cannot be reached.

Three breadth-first searches share the work, picked by the maze's shape:

* a bitset BFS, where the whole frontier is one Python integer and a level
  is a handful of shifts and masks done in C -- fastest when the frontier
  is wide (open grids, random walls, lattices);
* a bidirectional BFS over a flat list grid, expanding the smaller
  frontier -- fastest when walls are dense (perfect and looped mazes);
* a plain level-by-level BFS, which the bitset search hands over to when
  its frontier stays narrow for a long stretch (serpentine corridors),
  where paying for the whole grid on every level would be wasteful.

The handover is exact: the bitset frontier is precisely the set of cells
at the current distance from S, so a plain BFS restarted from that set
reaches E after exactly the remaining distance.
"""

import os

# Byte translation tables, built once.
# _BITS: '#' and the row separator become '0', every open cell becomes '1',
# so int(translated, 2) is the open-cell mask of the maze.
_BITS = bytearray(range(256))
for _ch in b"#\n":
    _BITS[_ch] = 48
for _ch in b".SE":
    _BITS[_ch] = 49
_BITS = bytes(_BITS)

# _GRID: open cells become 0 and everything else (walls, padding) becomes
# 1, so `if not grid[i]` is the fast "unvisited open cell" test.
_GRID = bytearray([1]) * 256
for _ch in b".SE":
    _GRID[_ch] = 0
_GRID = bytes(_GRID)


def _grid(chunk, cols, rows, start_pos, exit_pos):
    """Flat list grid, one wall column on the right and a wall row above
    and below, so neighbour indices never wrap around an edge.

    Returns (grid, width, start, target) with width == cols + 1.
    """
    width = cols + 1
    raw = bytearray(b"#" * (width * (rows + 2)))
    src = 0
    for i in range(rows):
        off = (i + 1) * width
        raw[off:off + cols] = chunk[src:src + cols]
        src += cols + 1
    grid = list(bytes(raw).translate(_GRID))
    sr, sc = divmod(start_pos, width)
    er, ec = divmod(exit_pos, width)
    return grid, width, (sr + 1) * width + sc, (er + 1) * width + ec


def _plain(chunk, cols, rows, start_pos, exit_pos, frontier, dist):
    """Level-by-level BFS from `frontier` (cells all at distance `dist`
    from S) until E is reached.  Visited cells are marked in place."""
    grid, width, _start, target = _grid(chunk, cols, rows,
                                         start_pos, exit_pos)
    for cell in frontier:
        grid[cell] = 1
    while frontier:
        dist += 1
        nxt = []
        append = nxt.append
        for cur in frontier:
            nb = cur - 1
            if not grid[nb]:
                if nb == target:
                    return dist
                grid[nb] = 1
                append(nb)
            nb = cur + 1
            if not grid[nb]:
                if nb == target:
                    return dist
                grid[nb] = 1
                append(nb)
            nb = cur - width
            if not grid[nb]:
                if nb == target:
                    return dist
                grid[nb] = 1
                append(nb)
            nb = cur + width
            if not grid[nb]:
                if nb == target:
                    return dist
                grid[nb] = 1
                append(nb)
        frontier = nxt
    return -1


def _bidirectional(chunk, cols, rows, start_pos, exit_pos):
    """Bidirectional BFS expanding the smaller frontier one level at a
    time.  Cells reached from S store -(dist + 2), cells reached from E
    store dist + 2, walls store 1 and unvisited open cells store 0, so
    one list carries the grid, both visited sets and both distances."""
    grid, width, start, target = _grid(chunk, cols, rows,
                                       start_pos, exit_pos)
    grid[start] = -2
    grid[target] = 2
    front_a = [start]
    front_b = [target]
    level_a = 0
    level_b = 0
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            level_a += 1
            mark = -level_a - 2
            nxt = []
            append = nxt.append
            for cur in front_a:
                nb = cur - 1
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val > 1:
                    return level_a + val - 2
                nb = cur + 1
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val > 1:
                    return level_a + val - 2
                nb = cur - width
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val > 1:
                    return level_a + val - 2
                nb = cur + width
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val > 1:
                    return level_a + val - 2
            front_a = nxt
        else:
            level_b += 1
            mark = level_b + 2
            nxt = []
            append = nxt.append
            for cur in front_b:
                nb = cur - 1
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val < -1:
                    return level_b - val - 2
                nb = cur + 1
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val < -1:
                    return level_b - val - 2
                nb = cur - width
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val < -1:
                    return level_b - val - 2
                nb = cur + width
                val = grid[nb]
                if not val:
                    grid[nb] = mark
                    append(nb)
                elif val < -1:
                    return level_b - val - 2
            front_b = nxt
    return -1


def _bitset(chunk, cols, rows, start_pos, exit_pos, cells, walls):
    """Bitset BFS: one integer per frontier.  The maze bytes, translated
    to '0'/'1' with the newline as the extra wall column, parse straight
    into the open-cell mask.  If the frontier stays narrow while the
    distance grows (a corridor), hand over to the plain BFS."""
    width = cols + 1
    bits = chunk.translate(_BITS) + b"0"
    avail = int(bits, 2)
    total = len(bits)
    frontier = 1 << (total - 1 - start_pos)
    target_bit = 1 << (total - 1 - exit_pos)
    avail &= ~frontier
    open_total = cells - walls
    prev_visited = 1
    prev_dist = 0
    dist = 0
    while frontier:
        dist += 1
        frontier = ((frontier >> 1) | (frontier << 1)
                    | (frontier >> width) | (frontier << width)) & avail
        if frontier & target_bit:
            return dist
        avail &= ~frontier
        if dist >= 64 and dist % 32 == 0 and frontier \
                and frontier.bit_count() <= 64:
            visited = open_total - avail.bit_count()
            if (visited - prev_visited) * 700 < cells * (dist - prev_dist):
                # Narrow frontier over a long stretch: restart plain.
                cells_list = []
                rest = frontier
                while rest:
                    low = rest & -rest
                    pos = total - low.bit_length()
                    row, col = divmod(pos, width)
                    cells_list.append((row + 1) * width + col)
                    rest ^= low
                return _plain(chunk, cols, rows, start_pos, exit_pos,
                              cells_list, dist)
            prev_visited = visited
            prev_dist = dist
    return -1


def solve(chunk):
    """Shortest S-to-E distance for one maze, or -1."""
    nl = chunk.find(b"\n")
    if nl < 0:
        cols = len(chunk)
        rows = 1
    else:
        cols = nl
        rows = (len(chunk) + 1) // (cols + 1)
    start_pos = chunk.find(b"S")
    exit_pos = chunk.find(b"E")
    cells = rows * cols
    walls = chunk.count(b"#")
    # A wall-free maze, or S and E on one clear row or column, is answered
    # by the Manhattan distance, which no path can beat.
    width = cols + 1
    sr, sc = divmod(start_pos, width)
    er, ec = divmod(exit_pos, width)
    if walls == 0:
        return abs(sr - er) + abs(sc - ec)
    if sr == er:
        lo, hi = (start_pos, exit_pos) if start_pos < exit_pos \
            else (exit_pos, start_pos)
        if b"#" not in chunk[lo:hi]:
            return hi - lo
    elif sc == ec:
        lo, hi = (start_pos, exit_pos) if start_pos < exit_pos \
            else (exit_pos, start_pos)
        if b"#" not in chunk[lo:hi:width]:
            return (hi - lo) // width
    if cells >= 4096 and walls * 5 >= cells * 2:
        return _bidirectional(chunk, cols, rows, start_pos, exit_pos)
    return _bitset(chunk, cols, rows, start_pos, exit_pos, cells, walls)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    if not names:
        return
    name = sorted(names)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    answers = []
    for chunk in data.rstrip(b"\n").split(b"\n\n"):
        if chunk:
            answers.append(str(solve(chunk)))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as fh:
        fh.write(("\n".join(answers) + "\n").encode("ascii"))


if __name__ == "__main__":
    main()
