"""Exact shortcuts for mazes built from long parallel or winding passages."""

# Endpoints and row breaks read as walls when tracing corridors.
BLOCKED = bytes.maketrans(b'SE\n', b'###')


def striped(rows, y, x, r, c):
    """Alternating open rows and barrier rows: dynamic-program the crossings.

    Returns None when the layout is not striped, -1 when a barrier row has
    no opening at all.
    """
    for parity in (0, 1):
        if all(35 not in line for line in rows[parity::2]):
            break
    else:
        return None
    if y == r:
        # Same row: straight across, or dip into the open row below/above
        # and back when a wall blocks the direct line.
        return c - x + 2 * (35 in rows[y][x:c])

    # Every barrier row between y and r must be crossed exactly through one
    # of its openings; horizontal travel happens freely in the open rows.
    # Track the cheapest cost of reaching each opening of the last barrier.
    first_barrier = y + 1 + (y % 2 != parity)
    costs = [(x, 0)]
    for line in rows[first_barrier:r:2]:
        if line.count(46) > 8:
            return None
        opening = line.find(46)
        if opening < 0:
            return -1
        nxt = []
        while opening >= 0:
            cheapest = min(cost + abs(opening - pos) for pos, cost in costs)
            nxt.append((opening, cheapest))
            opening = line.find(46, opening + 1)
        costs = nxt
    return r - y + min(cost + abs(pos - c) for pos, cost in costs)


def trace_corridor(grid, width, start, goal):
    """Walk both directions of a path/cycle, jumping from turn to turn.

    Only called once every open cell is known to have at most two open
    neighbours, so the component is a simple path, a cycle, or isolated.
    """
    pad = b'#' * width
    # Padding rows plus endpoints-as-walls make every scan terminate,
    # including a cycle that comes back around to the start.
    cells = pad + grid.translate(BLOCKED) + pad
    start += width
    goal += width
    best = 1 << 20
    for step in (1, -1, width, -width):
        cell = start + step
        dist = 1
        while dist < best and cells[cell] != 35:
            if step == 1:
                stop = cells.index(35, cell)
            elif step == -1:
                stop = cells.rindex(35, 0, cell)
            else:
                stop = cell + cells[cell::step].index(35) * step
            dist += (stop - cell) // step
            if stop == goal:
                cell = goal
                break
            # The step that would enter the wall becomes one sideways step
            # at the last open cell; degree <= 2 leaves only one choice.
            corner = stop - step
            side = width if abs(step) == 1 else 1
            if cells[corner + side] != 35 or corner + side == goal:
                step = side
            else:
                step = -side
            cell = corner + step
        if cell == goal and dist < best:
            best = dist
    return best if best < 1 << 20 else -1


def shortcut(grid, width, start, goal, y, x, r, c, open_bits):
    """Try the structural shortcuts; None means fall back to bitboard BFS."""
    cost = striped(grid.splitlines(), y, x, r, c)
    if cost is not None:
        return cost

    # The transposed layout stripes by columns instead of rows.
    if 35 not in grid[::width] + grid[2::width] or \
            35 not in grid[1::width] + grid[3::width]:
        columns = [grid[k::width] for k in range(width - 1)]
        if x <= c:
            cost = striped(columns, x, y, c, r)
        else:
            cost = striped(columns, c, r, x, y)
        if cost is not None:
            return cost

    # Prove degree <= 2 for every open cell before jumping over the
    # interior of any straight run: no cell may have neighbours on both
    # horizontal sides plus a vertical one, or both vertical plus one
    # horizontal.
    board = int(grid.translate(open_bits), 2)
    left, right = board << 1, board >> 1
    up, down = board << width, board >> width
    branching = board & ((left & right & (up | down))
                         | (up & down & (left | right)))
    if not branching:
        return trace_corridor(grid, width, start, goal)
    return None
