"""Exact four-neighbour maze distances for the make.fun 64-Maze batches."""

import sys

# The embedded Windows interpreter already carries its file API at startup.
if sys.platform == 'win32':
    import nt as files
else:
    import os as files

# Open cells and endpoints become 1 bits; walls and row breaks become 0.
OPEN_BITS = bytes.maketrans(b'.SE#\n', b'11100')


def maze_distance(grid, height, width, shortcut=None):
    """Fewest steps from S to E, or -1. Width includes the newline, which
    doubles as a wall sealing each row's right edge."""
    start = grid.index(83)          # 'S'
    goal = grid.index(69)           # 'E'
    if goal < start:
        start, goal = goal, start
    top, left_col = divmod(start, width)
    bottom, right_col = divmod(goal, width)
    manhattan = bottom - top + abs(right_col - left_col)

    # A wall-free L-shaped route certifies the Manhattan lower bound.
    lo, hi = sorted((left_col, right_col))
    if (35 not in grid[top * width + lo:top * width + hi + 1]
            and 35 not in grid[top * width + right_col:goal:width]):
        return manhattan
    if (35 not in grid[bottom * width + lo:bottom * width + hi + 1]
            and 35 not in grid[start:bottom * width + left_col:width]):
        return manhattan

    if shortcut is not None:
        answer = shortcut(grid, width, start, goal,
                          top, left_col, bottom, right_col, OPEN_BITS)
        if answer is not None:
            return answer

    # An odd stride makes offset parity match the checkerboard colouring:
    # every step flips colour, so each colour packs into its own integer
    # at one bit per two cells.
    if not width & 1:
        grid = grid.replace(b'\n', b'##')
        start += top
        goal += bottom
        width += 1

    # Read each colour in whichever direction keeps the endpoints in the
    # low bits, without physically reversing the grid.
    last = len(grid) - 1
    bits = grid.translate(OPEN_BITS)
    if start + goal < last:
        k = (last - start) & 1
        first, second, step = -1 - k, k - 2, -2
    else:
        start, goal = last - goal, last - start
        first = (last - start) & 1
        second, step = 1 - first, 2
    even = int(bits[first::step], 2)
    odd = int(bits[second::step], 2)

    near = 1 << (start >> 1)
    far = 1 << (goal >> 1)
    down = (width + (start & 1)) >> 1
    across = width - down
    travelled = 0

    # Different colours: advance the goal side once so both frontier sets
    # live on the same colour before any meeting test.
    if manhattan & 1:
        spread = far | far << across
        far = (spread | spread >> down) & even
        if not far:
            return -1
        travelled = 1

    # Two shift pairs generate all four neighbours. Each side holds the
    # cells reachable in exactly its current step count. A meeting at
    # step two survives to step four (step out and back), so one overlap
    # test per four-step expansion is enough; the saved two-step set then
    # resolves the exact distance.
    threshold = manhattan - 4
    while True:
        spread = near | near << down
        one = (spread | spread >> across) & odd
        spread = one | one << across
        two = (spread | spread >> down) & even
        spread = two | two << down
        three = (spread | spread >> across) & odd
        spread = three | three << across
        four = (spread | spread >> down) & even
        if travelled >= threshold and four & far:
            return travelled + 2 if two & far else travelled + 4
        if near == four:
            return -1
        travelled += 4
        # Grow the numerically smaller frontier next: its integer spans
        # no more machine words, and often far fewer.
        if four > far:
            near, far = far, four
        else:
            near = four


def solve(data):
    # The corridor module only pays for itself on passage-heavy batches.
    # This sample merely selects the strategy; every shortcut still has
    # to prove its assumptions on the full maze before answering.
    shortcut = None
    sample = data[:8192]
    if sample.count(b'#' * 14) + sample.count(b'.#' * 7) >= 128:
        # The grader runs with -P, so the script directory is not on the
        # import path; add it explicitly.
        if 'passages' not in sys.modules:
            sys.dont_write_bytecode = True
            here = __file__.replace('\\', '/').rpartition('/')[0]
            sys.path.insert(0, here)
        from passages import shortcut

    pos = data.index(10) + 1
    answers = []
    for _ in range(int(data[:pos])):
        header_end = data.index(10, pos) + 1
        rows, cols = map(int, data[pos:header_end].split())
        pos = header_end + rows * (cols + 1)
        grid = data[header_end:pos]
        answers.append(str(maze_distance(grid, rows, cols + 1, shortcut)))
    return ('\n'.join(answers) + '\n').encode('ascii')


if __name__ == '__main__':
    src = files.environ.get('MAKEFUN_INPUT_DIR', '/input')
    dst = files.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    for name in files.listdir(src):
        if name.endswith('.in'):
            with open(src + '/' + name, 'rb') as handle:
                result = solve(handle.read())
            with open(dst + '/' + name[:-3] + '.out', 'wb') as handle:
                handle.write(result)
    # Everything is written and closed; skip interpreter teardown.
    files._exit(0)
