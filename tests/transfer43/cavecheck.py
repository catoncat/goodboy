"""Independent grid judge for Descending in the Dark. No encoded worlds as input."""
from collections import deque
from functools import lru_cache

_MOVES = {'a': (0, -1), 'b': (0, 1), 'c': (1, 0)}


@lru_cache(maxsize=512)
def _starts(grid, cave):
    width = len(grid[0])
    assert 3 <= len(grid) <= 60 and 3 <= width <= 60
    assert all(len(row) == width and row[0] == row[-1] == '#' for row in grid)
    assert grid[0] == grid[-1] == '#' * width
    assert len(cave) == 1 and cave in '0123456789'
    target, = [(r, c) for r, row in enumerate(grid)
               for c, tile in enumerate(row) if tile == cave]
    # Reverse the legal nontrivial steps. A blocked step adds no predecessor.
    reached = {target}
    stack = [target]
    while stack:
        r, c = stack.pop()
        for pos in ((r, c - 1), (r, c + 1), (r - 1, c)):
            if grid[pos[0]][pos[1]] != '#' and pos not in reached:
                reached.add(pos)
                stack.append(pos)
    return target, frozenset(reached)


@lru_cache(maxsize=512)
def _first(grid, cave, depth):
    """BFS on possible current locations, independent of the solver's vectors."""
    target, starts = _starts(grid, cave)
    if len(starts) == 1:
        return ''
    width = len(grid[0])
    goal = 1 << (target[0] * width + target[1])
    origin = sum(1 << (r * width + c) for r, c in starts)
    free = sum(1 << k for k, tile in enumerate(''.join(grid)) if tile != '#')
    # The border is solid. Shifting an occupied bit left/right cannot wrap.
    steps = (('a', free << 1, -1), ('b', free >> 1, 1),
             ('c', free >> width, width))
    seen = {origin}
    todo = deque([(origin, '')])
    while todo:
        positions, text = todo.popleft()
        for action, movable, offset in steps:
            moving = positions & movable
            moved = (moving >> -offset) if offset < 0 else (moving << offset)
            after = (positions ^ moving) | moved
            if after == goal:
                return text + action
            # A position outside the reverse-reachable set can never return.
            if len(text) + 1 >= depth or after & ~origin or after in seen:
                continue
            if len(seen) >= min(150_000, 32_000_000 // (160 + len(grid) * width // 7)):
                raise RuntimeError("independent grid BFS reached its memory guard")
            seen.add(after)
            todo.append((after, text + action))
    raise AssertionError("no word within the submitted length")


def check(grid: list[str], cave: str, count: int, lucky: bool, word: str) -> None:
    """Check official reachability and feasibility, then replay and prove shortlex."""
    if not __debug__:
        raise RuntimeError("the grid judge requires Python assertions")
    grid = tuple(grid)
    target, starts = _starts(grid, cave)
    assert len(starts) == count, (cave, count, len(starts))
    if word == '?':
        return
    assert (word != '-') == lucky, (cave, lucky, word)
    if word == '-':
        return
    assert word and (word == '_' or all(ch in _MOVES for ch in word))
    text = '' if word == '_' else word
    assert len(text) <= 16
    for start in starts:
        r, c = start
        for ch in text:
            dr, dc = _MOVES[ch]
            if grid[r + dr][c + dc] != '#':
                r, c = r + dr, c + dc
        assert (r, c) == target, (cave, word, start, (r, c), target)
    best = _first(grid, cave, len(text))
    assert text == best, (cave, text, best)
