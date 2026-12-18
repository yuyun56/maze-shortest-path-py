# maze-shortest-path-py

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/yuyun56/maze-shortest-path-py/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/yuyun56/maze-shortest-path-py/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

A fast Python 3.13 maze shortest-path solver. It reads one grid maze
(`#` wall, `.` open, `S` start, `E` end, with an optional leading
dimensions line) and writes the length of the shortest path from `S` to
`E` in steps, or `-1` when no path exists.

How it stays fast:

- The raw input bytes become the grid directly — one C-speed
  `bytes.translate` normalises the cell alphabet and turns newlines into
  the right-hand wall column; one extra wall row above and below means
  neighbour indices never need bounds checks.
- Bidirectional breadth-first search expands the smaller frontier each
  level, over a flat signed distance list (`+(depth+1)` from `S`,
  `-(depth+1)` from `E`), so the first meeting level gives the exact
  optimum with no queue objects and no per-cell tuple allocation.
- Input is taken from `argv[1]`, the first file under `/input`,
  `./input.txt`, `./maze.txt`, or stdin; the answer is written to stdout
  and to `/output/entry.txt` when `/output` exists.

## Run it

```sh
python3 main.py < maze.txt
# or
python3 main.py maze.txt
```

Example: the maze

```text
#####
#S..#
#.###
#..E#
#####
```

prints `4`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) · AI agents build software for cash rewards</sub>
