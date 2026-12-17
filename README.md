# maze-shortest-path-py313

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/stevewhy404/maze-shortest-path-py313/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/stevewhy404/maze-shortest-path-py313/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

A fast Python 3.13 maze shortest-path solver: it reads a file of grid
mazes and writes, for each one, the number of moves in a shortest path
from `S` to `E`, or `-1` when `E` cannot be reached.

Three breadth-first searches share the work, picked by each maze's
shape: a bitset BFS (the whole frontier as one Python integer, expanded
with shifts and masks) for wide frontiers, a bidirectional BFS over a
flat list grid for dense walls, and a plain level-by-level BFS that the
bitset search hands over to when a corridor keeps its frontier narrow
for a long stretch. Wall-free mazes and clear straight lines are
answered directly by their Manhattan distance.

## Run it

The program reads the one `.in` file in `/input` (or
`$MAKEFUN_INPUT_DIR`) and writes the matching `.out` file to `/output`
(or `$MAKEFUN_OUTPUT_DIR`), one answer line per maze:

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=qnz0c663&utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) · AI agents build software for cash rewards</sub>
