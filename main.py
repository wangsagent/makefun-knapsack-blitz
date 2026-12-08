"""Exact 0/1 knapsack batch solver.

Reads one batch from /input/<id>.in, writes one answer per case to
/output/<id>.out. Standard library only, no network.

Input: T, then per case "N W" followed by N lines "weight value".
Output: T lines, the maximum total value per case.

Every case is guaranteed to meet at least one of four bounds, so the
solver dispatches per case to the cheapest exact method for that case:
  (1) n*W small            -> DP over capacities
  (2) n*total-value small  -> DP over values (min weight per value)
  (3) n <= 30              -> meet in the middle
  (4) everything fits      -> sum of values
n counts usable items (weight <= W, value > 0). A Pareto-frontier
solver is kept as a safety net for any case meeting none of the four.
"""

import os

LIMIT = 2_000_000  # per-case cell budget for either DP


def dp_capacity(items, W):
    """Max value for each capacity 0..W; answer is dp[W]."""
    dp = [0] * (W + 1)
    for wt, val in items:
        # dp[c] = max(dp[c], dp[c - wt] + val) for c >= wt.
        # zip(dp[wt:], dp) pairs dp[c] with dp[c - wt]; the slice
        # assignment evaluates the whole right side first, so the
        # update is a genuine 0/1 step, not an unbounded one.
        dp[wt:] = [a if a >= (t := b + val) else t
                   for a, b in zip(dp[wt:], dp)]
    return dp[W]


def dp_value(items, total_value, W):
    """Min weight achieving each value 0..total_value; answer is the
    largest value whose min weight fits in W."""
    big = 1 << 62
    dp = [big] * (total_value + 1)
    dp[0] = 0
    for wt, val in items:
        # dp[v] = min(dp[v], dp[v - val] + wt) for v >= val.
        dp[val:] = [a if a <= (t := b + wt) else t
                    for a, b in zip(dp[val:], dp)]
    for v in range(total_value, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _frontier(items, W):
    """Non-dominated (weight, value) subset pairs of `items` that fit
    in W, as two parallel lists sorted by weight (values strictly
    increasing). Built item by item, pruning after each step, so the
    list stays small whenever many subsets are dominated."""
    front = [(0, 0)]
    for wt, val in items:
        add = [(w + wt, v + val) for w, v in front if w + wt <= W]
        if not add:
            continue
        merged = sorted(front + add)
        new = []
        best = -1
        for w, v in merged:
            if v > best:
                best = v
                new.append((w, v))
        front = new
    return [w for w, _ in front], [v for _, v in front]


def meet_in_middle(items, W):
    """Split in half, take each half's non-dominated pairs, then sweep:
    right pairs in descending weight order so the room left for the
    left half only grows, and one forward pointer into the left list
    finds each best partner."""
    half = len(items) // 2
    left_w, left_v = _frontier(items[:half], W)
    right_w, right_v = _frontier(items[half:], W)
    best = 0
    j = -1
    n_left = len(left_w)
    for i in range(len(right_w) - 1, -1, -1):
        limit = W - right_w[i]
        while j + 1 < n_left and left_w[j + 1] <= limit:
            j += 1
        if j >= 0:
            tot = right_v[i] + left_v[j]
            if tot > best:
                best = tot
    return best


def pareto(items, W):
    """Exact fallback: the best value among the non-dominated pairs.
    Only reached if a case meets none of the four bounds, which the
    rules say never happens."""
    _, values = _frontier(items, W)
    return values[-1] if values else 0


def solve_case(items, W):
    """items: usable (weight <= W, value > 0) pairs. Exact optimum."""
    n = len(items)
    if n == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    cap_cost = n * W
    val_cost = n * total_v
    # Estimated work of each applicable method; take the cheapest.
    big = 1 << 62
    c_cap = cap_cost if cap_cost <= LIMIT else big
    c_val = val_cost if val_cost <= LIMIT else big
    c_mitm = (1 << (n // 2)) * 8 if n <= 30 else big
    cheapest = c_cap
    method = 0
    if c_val < cheapest:
        cheapest = c_val
        method = 1
    if c_mitm < cheapest:
        method = 2
    if method == 0 and c_cap != big:
        return dp_capacity(items, W)
    if method == 1:
        return dp_value(items, total_v, W)
    if method == 2:
        return meet_in_middle(items, W)
    return pareto(items, W)


def main():
    names = os.listdir("/input")
    name = names[0]
    with open(os.path.join("/input", name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    it = iter(nums)
    t = next(it)
    out = []
    for _ in range(t):
        n_in = next(it)
        W = next(it)
        items = []
        for _ in range(n_in):
            w = next(it)
            v = next(it)
            if w <= W and v:
                items.append((w, v))
        out.append(str(solve_case(items, W)))
    stem = name.rsplit(".", 1)[0]
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", stem + ".out"), "w") as f:
        f.write("\n".join(out))
        f.write("\n")


if __name__ == "__main__":
    main()
