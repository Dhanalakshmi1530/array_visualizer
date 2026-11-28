"""Techniques 13-25: Dutch flag, Boyer-Moore, XOR, sweep line, counting sort, divide and
conquer, backtracking, DP, Fenwick tree, segment tree, sparse table, reservoir sampling,
rotate by reversal."""
import random
from collections import Counter
from itertools import combinations

from core import views as V
from core.spec import P, Spec


# ------------------------------------------------------------------ 13. Dutch flag

def sort_colors(nums):
    low, mid, high = 0, 0, len(nums) - 1
    while mid <= high:
        if nums[mid] == 0:
            nums[low], nums[mid] = nums[mid], nums[low]
            low += 1
            mid += 1
        elif nums[mid] == 1:
            mid += 1
        else:
            nums[mid], nums[high] = nums[high], nums[mid]
            high -= 1
    return nums


# ------------------------------------------------------------------ 14. Boyer-Moore

def majority_element(nums):
    candidate = None
    count = 0
    for i in range(len(nums)):
        if count == 0:
            candidate = nums[i]
        if nums[i] == candidate:
            count += 1
        else:
            count -= 1
    return candidate


def _check_majority(inp):
    nums = inp["nums"]
    if Counter(nums).most_common(1)[0][1] * 2 <= len(nums):
        return "Use numbers where one value appears more than half the time."
    return None


def _rand_majority(rng):
    n = rng.randint(5, 9)
    m = rng.randint(0, 5)
    nums = [m] * (n // 2 + 1) + [rng.randint(0, 5) for _ in range(n - n // 2 - 1)]
    rng.shuffle(nums)
    return dict(nums=nums)


# ------------------------------------------------------------------ 15. XOR

def single_number(nums):
    result = 0
    for i in range(len(nums)):
        result ^= nums[i]
    return result


def _check_single(inp):
    c = Counter(inp["nums"])
    if sorted(c.values()).count(1) != 1 or any(v not in (1, 2) for v in c.values()):
        return "Use pairs of equal numbers plus exactly one number that appears once."
    return None


def _rand_single(rng):
    vals = rng.sample(range(0, 40), rng.randint(2, 4))
    nums = [vals[0]] + [v for v in vals[1:] for _ in range(2)]
    rng.shuffle(nums)
    return dict(nums=nums)


# ------------------------------------------------------------------ 16. sweep line / merge

def max_overlap(intervals):
    events = []
    for k, (start, end) in enumerate(intervals):
        events.append((start, 1))
        events.append((end, -1))
    events.sort()
    rooms = best = 0
    for idx in range(len(events)):
        time, delta = events[idx]
        rooms += delta
        best = max(best, rooms)
    return best


def ref_overlap(intervals):
    return max(sum(1 for s, e in intervals if s <= t < e) for t in range(0, 41))


def merge_intervals(intervals):
    ordered = sorted(intervals)
    merged = [list(ordered[0])]
    for idx in range(1, len(ordered)):
        start, end = ordered[idx]
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def ref_merge(intervals):
    points = sorted(set(x for s, e in intervals for x in (s, e)))
    out, cur = [], None
    for s, e in sorted(intervals):
        if cur and s <= cur[1]:
            cur[1] = max(cur[1], e)
        else:
            cur = [s, e]
            out.append(cur)
    return out


def _check_pairs(inp):
    for s, e in inp["intervals"]:
        if s >= e:
            return f"Each interval needs start < end. Got {s}–{e}."
    return None


def _rand_pairs(rng):
    rows = []
    for _ in range(rng.randint(3, 6)):
        s = rng.randint(0, 14)
        rows.append([s, s + rng.randint(1, 7)])
    return dict(intervals=rows)


# ------------------------------------------------------------------ 17. counting sort

def counting_sort(nums):
    count = [0] * (max(nums) + 1)
    for i in range(len(nums)):
        count[nums[i]] += 1
    output = []
    for value in range(len(count)):
        output.extend([value] * count[value])
    return output


# ------------------------------------------------------------------ 18. divide and conquer

def merge_sort(nums, lo=0, hi=None):
    if hi is None:
        hi = len(nums) - 1
    if lo >= hi:
        return nums
    mid = (lo + hi) // 2
    merge_sort(nums, lo, mid)
    merge_sort(nums, mid + 1, hi)
    merged = []
    i, j = lo, mid + 1
    while i <= mid and j <= hi:
        if nums[i] <= nums[j]:
            merged.append(nums[i])
            i += 1
        else:
            merged.append(nums[j])
            j += 1
    while i <= mid:
        merged.append(nums[i])
        i += 1
    while j <= hi:
        merged.append(nums[j])
        j += 1
    nums[lo:hi + 1] = merged
    return nums


# ------------------------------------------------------------------ 19. backtracking

def subsets(nums, start=0, path=None, result=None):
    if path is None:
        path, result = [], []
    result.append(list(path))
    for i in range(start, len(nums)):
        path.append(nums[i])
        subsets(nums, i + 1, path, result)
        path.pop()
    return result


def ref_subsets(nums):
    return [[nums[i] for i in c] for r in range(len(nums) + 1) for c in combinations(range(len(nums)), r)]


# ------------------------------------------------------------------ 20. DP on arrays

def house_robber(nums):
    n = len(nums)
    dp = [0] * (n + 1)
    dp[1] = nums[0]
    for i in range(2, n + 1):
        dp[i] = max(dp[i - 1], dp[i - 2] + nums[i - 1])
    return dp[n]


def ref_robber(nums):
    best = 0
    for r in range(len(nums) + 1):
        for c in combinations(range(len(nums)), r):
            if all(c[k + 1] - c[k] > 1 for k in range(len(c) - 1)):
                best = max(best, sum(nums[i] for i in c))
    return best


def lis(nums):
    dp = [1] * len(nums)
    for i in range(1, len(nums)):
        for j in range(i):
            if nums[j] < nums[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return max(dp)


def ref_lis(nums):
    best = 1
    for r in range(1, len(nums) + 1):
        for c in combinations(nums, r):
            if all(c[k] < c[k + 1] for k in range(r - 1)):
                best = max(best, r)
    return best


# ------------------------------------------------------------------ 21. Fenwick tree

def fenwick_prefix(nums, query):
    n = len(nums)
    tree = [0] * (n + 1)
    for i in range(n):
        j = i + 1
        while j <= n:
            tree[j] += nums[i]
            j += j & -j
    total = 0
    j = query
    while j > 0:
        total += tree[j]
        j -= j & -j
    return total


# ------------------------------------------------------------------ 22. segment tree

def segment_tree_sum(nums, ql, qr):
    n = len(nums)
    tree = [0] * (2 * n)
    for i in range(n):
        tree[n + i] = nums[i]
    for i in range(n - 1, 0, -1):
        tree[i] = tree[2 * i] + tree[2 * i + 1]
    total = 0
    lo, hi = ql + n, qr + n + 1
    while lo < hi:
        if lo % 2 == 1:
            total += tree[lo]
            lo += 1
        if hi % 2 == 1:
            hi -= 1
            total += tree[hi]
        lo //= 2
        hi //= 2
    return total


def _check_seg(inp):
    n = len(inp["nums"])
    if n not in (4, 8):
        return "Use exactly 4 or 8 numbers (a full binary tree is drawn)."
    if not 0 <= inp["ql"] <= inp["qr"] < n:
        return "Use 0 ≤ ql ≤ qr < number of values."
    return None


def _rand_seg(rng):
    n = rng.choice([4, 8])
    a = rng.randint(0, n - 1)
    return dict(nums=[rng.randint(-9, 9) for _ in range(n)], ql=a, qr=rng.randint(a, n - 1))


# ------------------------------------------------------------------ 23. sparse table

def sparse_table_min(nums, ql, qr):
    n = len(nums)
    levels = n.bit_length()
    table = [nums[:]]
    for k in range(1, levels):
        prev = table[k - 1]
        row = []
        for i in range(n - (1 << k) + 1):
            row.append(min(prev[i], prev[i + (1 << (k - 1))]))
        table.append(row)
    length = qr - ql + 1
    k = length.bit_length() - 1
    return min(table[k][ql], table[k][qr - (1 << k) + 1])


def _check_sparse(inp):
    n = len(inp["nums"])
    if not 0 <= inp["ql"] <= inp["qr"] < n:
        return "Use 0 ≤ ql ≤ qr < number of values."
    return None


def _rand_sparse(rng):
    n = rng.randint(4, 8)
    a = rng.randint(0, n - 1)
    return dict(nums=[rng.randint(-9, 9) for _ in range(n)], ql=a, qr=rng.randint(a, n - 1))


# ------------------------------------------------------------------ 24. reservoir sampling

def reservoir_sample(stream, k, seed):
    rnd = random.Random(seed)
    sample = stream[:k]
    for i in range(k, len(stream)):
        j = rnd.randint(0, i)
        if j < k:
            sample[j] = stream[i]
    return sample


def ref_reservoir(stream, k, seed):
    r = random.Random(seed)
    s = list(stream[:k])
    for i in range(k, len(stream)):
        j = r.randint(0, i)
        if j < k:
            s[j] = stream[i]
    return s


# ------------------------------------------------------------------ 25. rotate by reversal

def rotate_right(nums, k):
    n = len(nums)
    k = k % n
    for a, b in [(0, n - 1), (0, k - 1), (k, n - 1)]:
        lo, hi = a, b
        while lo < hi:
            nums[lo], nums[hi] = nums[hi], nums[lo]
            lo += 1
            hi -= 1
    return nums


def ref_rotate(nums, k):
    k %= len(nums)
    return nums[len(nums) - k:] + nums[:len(nums) - k]


SPECS = [
    Spec(
        id="sort_colors", technique=13, title="Sort Colors (Dutch national flag)",
        subtitle="Sort an array of 0s, 1s and 2s in one pass, O(n) time and O(1) space",
        time="O(n)", space="O(1)", note="Values must be 0, 1 or 2.",
        params=[P.array("nums", [2, 0, 2, 1, 1, 0], lo=0, hi=2, max_len=12)],
        presets={"Typical": dict(nums=[2, 0, 2, 1, 1, 0]),
                 "Already sorted": dict(nums=[0, 0, 1, 2, 2]),
                 "Reverse": dict(nums=[2, 2, 1, 1, 0, 0])},
        func=sort_colors, reference=lambda nums: sorted(nums),
        views=[
            V.array("nums", pointers={"low": "low", "mid": "mid", "high": "high"},
                    mark=[("range(0, low)", "match"), ("range(low, mid)", "visited"),
                          ("range(high + 1, len(nums))", "match"), ("[mid]", "current")]),
            V.cards([("low", "low", "green"), ("mid", "mid", "blue"), ("high", "high", "green")]),
        ],
        narrate={
            "low, mid, high = 0, 0, len(nums) - 1": "Three regions: 0s before low, 1s before mid, 2s after high. Everything from mid to high is still unknown.",
            "while mid <= high:": {"if": "mid <= high",
                "then": "mid ≤ high: there are unchecked values.",
                "else": "No unchecked values left: the array is sorted."},
            "if nums[mid] == 0:": {"if": "nums[mid] == 0",
                "then": "nums[{mid}] is 0: it belongs in the front region.",
                "else": "nums[{mid}] is not 0."},
            "nums[low], nums[mid] = nums[mid], nums[low]": "Swap the 0 into position {low}.",
            "low += 1": "The 0-region grows: low = {low}.",
            "mid += 1": "mid moves to {mid}.",
            "elif nums[mid] == 1:": {"if": "nums[mid] == 1",
                "then": "nums[{mid}] is 1: it is already in the middle region.",
                "else": "nums[{mid}] is 2: it belongs at the back."},
            "nums[mid], nums[high] = nums[high], nums[mid]": "Swap the 2 into position {high}. The value swapped in is not checked yet, so mid stays.",
            "high -= 1": "The 2-region grows: high = {high}.",
            "return nums": "Return the sorted array.",
        },
        result=lambda r, inp: f"Sorted: {r}",
    ),
    Spec(
        id="majority_element", technique=14, title="Majority Element (Boyer-Moore voting)",
        subtitle="Find the value that appears more than n/2 times in O(n) time and O(1) space",
        time="O(n)", space="O(1)", note="A majority element must exist.",
        params=[P.array("nums", [2, 2, 1, 1, 1, 2, 2], lo=0, hi=9, max_len=12)],
        presets={"Typical": dict(nums=[2, 2, 1, 1, 1, 2, 2]),
                 "Late takeover": dict(nums=[1, 2, 3, 3, 3, 3, 3]),
                 "Single value": dict(nums=[5])},
        func=majority_element, reference=lambda nums: Counter(nums).most_common(1)[0][0],
        check=_check_majority, rand=_rand_majority,
        views=[
            V.array("nums", pointers={"i": "i"}, mark=[("i", "current")]),
            V.cards([("candidate", "candidate", "blue"), ("count", "count", "gold")]),
        ],
        narrate={
            "candidate = None": "No candidate yet.",
            "count = 0": "The vote counter is 0.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Next vote: nums[{i}] = {nums[i]}.",
                "else": "All votes counted."},
            "if count == 0:": {"if": "count == 0",
                "then": "The counter is 0: pick a new candidate.",
                "else": "The counter is {count}: keep the candidate {candidate}."},
            "candidate = nums[i]": "New candidate: {candidate}.",
            "if nums[i] == candidate:": {"if": "nums[i] == candidate",
                "then": "{nums[i]} equals the candidate {candidate}: one more vote for it.",
                "else": "{nums[i]} differs from the candidate {candidate}: the two cancel out."},
            "count += 1": "count = {count}.",
            "count -= 1": "count = {count}.",
            "return candidate": "Return {candidate}: the majority element always survives the cancelling.",
        },
        result=lambda r, inp: f"Majority element: {r}",
    ),
    Spec(
        id="single_number", technique=15, title="Single Number (XOR)",
        subtitle="Find the value that appears once while all others appear twice, in O(n) time and O(1) space",
        time="O(n)", space="O(1)", note="Values 0 to 127.",
        params=[P.array("nums", [4, 1, 2, 1, 2], lo=0, hi=127, max_len=11)],
        presets={"Typical": dict(nums=[4, 1, 2, 1, 2]),
                 "Single value": dict(nums=[7]),
                 "Larger numbers": dict(nums=[45, 12, 45, 99, 12])},
        func=single_number, reference=lambda nums: [v for v, c in Counter(nums).items() if c == 1][0],
        check=_check_single, rand=_rand_single,
        views=[
            V.array("nums", pointers={"i": "i"}, mark=[("i", "current")]),
            V.bits([("result", "result"), ("nums[i]", "nums[i]")], width=8, title="binary (8 bits)"),
            V.cards([("result", "result", "blue")]),
        ],
        narrate={
            "result = 0": "Start with 0, because x ^ 0 = x.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "XOR in nums[{i}] = {nums[i]}.",
                "else": "Every pair has cancelled out."},
            "result ^= nums[i]": "result = {result}. Equal values cancel (x ^ x = 0); the unpaired value stays.",
            "return result": "Return {result}.",
        },
        result=lambda r, inp: f"The single number is {r}",
    ),
    Spec(
        id="max_overlap", technique=16, title="Maximum Overlap (sweep line)",
        subtitle="How many intervals are active at the busiest moment? O(n log n)",
        time="O(n log n)", space="O(n)",
        params=[P.rows("intervals", [[1, 4], [2, 5], [4, 6], [5, 8], [7, 9]], width=2, lo=0, hi=30, max_len=6,
                       label="intervals (start, end)")],
        presets={"Typical": dict(intervals=[[1, 4], [2, 5], [4, 6], [5, 8], [7, 9]]),
                 "Touching ends": dict(intervals=[[1, 3], [3, 5], [5, 7]]),
                 "All overlap": dict(intervals=[[1, 9], [2, 8], [3, 7]])},
        func=max_overlap, reference=ref_overlap, check=_check_pairs, rand=_rand_pairs,
        views=[
            V.intervals("intervals", pointer="time"),
            V.array("events", title="events (time, +1 start / -1 end), sorted", pointers={"idx": "idx"}),
            V.cards([("sweep time", "time", "blue"), ("running now", "rooms", "amber"), ("busiest", "best", "gold")]),
        ],
        narrate={
            "events = []": "Each interval becomes two events: a start (+1) and an end (-1).",
            "for k, (start, end) in enumerate(intervals):": {"if": "looping",
                "then": "Interval {start}–{end}.",
                "else": "All events created."},
            "events.append((start, 1))": "Event at time {start}: a meeting starts (+1).",
            "events.append((end, -1))": "Event at time {end}: a meeting ends (-1).",
            "events.sort()": "Sort by time. At equal times an end (-1) comes before a start (+1), so touching intervals do not overlap.",
            "rooms = best = 0": "Nothing is running yet and the busiest count is 0.",
            "for idx in range(len(events)):": {"if": "looping",
                "then": "The sweep line moves to event {idx}.",
                "else": "The sweep is finished."},
            "time, delta = events[idx]": "At time {time} a meeting {'starts' if delta == 1 else 'ends'}.",
            "rooms += delta": "Running now: {rooms}.",
            "best = max(best, rooms)": "Busiest moment so far: {best}.",
            "return best": "Return {best}.",
        },
        result=lambda r, inp: f"At most {r} interval(s) overlap at once",
    ),
    Spec(
        id="merge_intervals", technique=16, title="Merge Intervals",
        subtitle="Combine all overlapping intervals after sorting, O(n log n)",
        time="O(n log n)", space="O(n)",
        params=[P.rows("intervals", [[1, 3], [8, 10], [2, 6], [15, 18], [17, 20]], width=2, lo=0, hi=30, max_len=6,
                       label="intervals (start, end)")],
        presets={"Typical": dict(intervals=[[1, 3], [8, 10], [2, 6], [15, 18], [17, 20]]),
                 "Touching": dict(intervals=[[1, 4], [4, 5]]),
                 "One big": dict(intervals=[[1, 10], [2, 3], [4, 5]])},
        func=merge_intervals, reference=ref_merge, check=_check_pairs, rand=_rand_pairs,
        hidden=("intervals",),   # shown sorted as `ordered`
        views=[
            V.intervals("ordered", title="intervals sorted by start", mark=[("idx", "current")]),
            V.intervals("merged", title="merged result"),
        ],
        narrate={
            "ordered = sorted(intervals)": "Sort by start time so overlapping intervals become neighbours.",
            "merged = [list(ordered[0])]": "The first interval starts the result.",
            "for idx in range(1, len(ordered)):": {"if": "looping",
                "then": "Next interval.",
                "else": "Every interval has been merged or added."},
            "start, end = ordered[idx]": "Look at {start}–{end}.",
            "if start <= merged[-1][1]:": {"if": "start <= merged[-1][1]",
                "then": "{start} ≤ {merged[-1][1]}: it overlaps the last merged interval.",
                "else": "{start} > {merged[-1][1]}: there is a gap, so it starts a new interval."},
            "merged[-1][1] = max(merged[-1][1], end)": "Extend the last interval: it now ends at {merged[-1][1]}.",
            "merged.append([start, end])": "Add {start}–{end} as a new interval.",
            "return merged": "Return the merged intervals.",
        },
        result=lambda r, inp: f"Merged intervals: {r}",
    ),
    Spec(
        id="counting_sort", technique=17, title="Counting Sort",
        subtitle="Sort small non-negative integers in O(n + k) time",
        time="O(n + k)", space="O(k)", note="Values 0 to 12.",
        params=[P.array("nums", [4, 2, 2, 8, 3, 3, 1], lo=0, hi=12, max_len=12)],
        presets={"Typical": dict(nums=[4, 2, 2, 8, 3, 3, 1]),
                 "Many duplicates": dict(nums=[3, 3, 3, 1, 1, 3]),
                 "Single value": dict(nums=[6])},
        func=counting_sort, reference=lambda nums: sorted(nums),
        views=[
            V.array("nums", pointers={"i": "i"}, mark=[("i", "current")]),
            V.array("count", title="count (index = value, cell = how many)",
                    pointers={"value": "value", "nums[i]": "nums[i] if value is None else -1"}),
            V.array("output", title="output"),
        ],
        narrate={
            "count = [0] * (max(nums) + 1)": "One counter for every possible value from 0 to {max(nums)}.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Count nums[{i}] = {nums[i]}.",
                "else": "Counting is done."},
            "count[nums[i]] += 1": "count[{nums[i]}] = {count[nums[i]]}.",
            "output = []": "Now write each value as many times as it was counted, in increasing order.",
            "for value in range(len(count)):": {"if": "looping",
                "then": "Value {value} was counted {count[value]} time(s).",
                "else": "The output is complete."},
            "output.extend([value] * count[value])": "Append {count[value]} copy(ies) of {value}.",
            "return output": "Return the sorted array.",
        },
        result=lambda r, inp: f"Sorted: {r}",
    ),
    Spec(
        id="merge_sort", technique=18, title="Merge Sort (divide and conquer)",
        subtitle="Split, sort each half recursively, merge, in O(n log n) time",
        time="O(n log n)", space="O(n)", note="Up to 8 values so the recursion stays readable.",
        params=[P.array("nums", [5, 2, 9, 1, 7, 3], lo=-20, hi=20, max_len=8)],
        presets={"Typical": dict(nums=[5, 2, 9, 1, 7, 3]),
                 "Already sorted": dict(nums=[1, 2, 3, 4]),
                 "Reverse": dict(nums=[8, 6, 4, 2])},
        func=merge_sort, reference=lambda nums: sorted(nums),
        views=[
            V.array("nums", pointers={"i": "i", "j": "j"},
                    windows=[V.window("current range", "lo", "hi", metric=("size", "hi - lo + 1"))]),
            V.array("merged", title="merged (being built)"),
            V.cards([("recursion depth", "depth", "purple"), ("lo", "lo", "grey"), ("mid", "mid", "amber"), ("hi", "hi", "grey")]),
        ],
        narrate={
            "if hi is None:": {"if": "hi is None",
                "then": "First call: sort the whole array.",
                "else": "Recursive call on the range [{lo}..{hi}]."},
            "hi = len(nums) - 1": "Sort indexes {lo} to {hi}.",
            "if lo >= hi:": {"if": "lo >= hi",
                "then": "[{lo}..{hi}] has at most one element: already sorted (base case).",
                "else": "[{lo}..{hi}] has {hi - lo + 1} elements: split it."},
            "return nums": "Return: this part of the array is sorted.",
            "mid = (lo + hi) // 2": "Split at {mid}: left [{lo}..{mid}], right [{mid + 1}..{hi}].",
            "merge_sort(nums, lo, mid)": "Sort the left half [{lo}..{mid}] (recursive call).",
            "merge_sort(nums, mid + 1, hi)": "Sort the right half [{mid + 1}..{hi}] (recursive call).",
            "merged = []": "Merge the two sorted halves into a new list.",
            "i, j = lo, mid + 1": "i starts at the left half (index {i}), j at the right half (index {j}).",
            "while i <= mid and j <= hi:": {"if": "i <= mid and j <= hi",
                "then": "Both halves have values left: compare {nums[i]} and {nums[j]}.",
                "else": "At least one half is used up."},
            "if nums[i] <= nums[j]:": {"if": "nums[i] <= nums[j]",
                "then": "{nums[i]} ≤ {nums[j]}: take from the left half.",
                "else": "{nums[i]} > {nums[j]}: take from the right half."},
            "merged.append(nums[i])": "Append {merged[-1]} to merged.",
            "i += 1": "i moves to {i}.",
            "merged.append(nums[j])": "Append {merged[-1]} to merged.",
            "j += 1": "j moves to {j}.",
            "while i <= mid:": {"if": "i <= mid",
                "then": "The left half still has values: copy them.",
                "else": "The left half is used up."},
            "while j <= hi:": {"if": "j <= hi",
                "then": "The right half still has values: copy them.",
                "else": "The right half is used up."},
            "nums[lo:hi + 1] = merged": "Write the merged result back: nums[{lo}..{hi}] = {merged}.",
        },
        result=lambda r, inp: f"Sorted: {r}",
    ),
    Spec(
        id="subsets", technique=19, title="Subsets (backtracking)",
        subtitle="Generate every subset: choose, explore, un-choose",
        time="O(n · 2ⁿ)", space="O(n)", note="Up to 4 values (16 subsets).",
        params=[P.array("nums", [1, 2, 3], lo=-9, hi=9, max_len=4)],
        presets={"Typical": dict(nums=[1, 2, 3]),
                 "Single": dict(nums=[7]),
                 "Four values": dict(nums=[1, 2, 3, 4])},
        func=subsets, reference=ref_subsets,
        compare=lambda ret, ref, inp: sorted(ret) == sorted(ref),
        views=[
            V.array("nums", pointers={"start": "start", "i": "i"}, mark=[("i", "current")]),
            V.array("path", title="path (current choices)"),
            V.chips("result", title="subsets found"),
            V.cards([("recursion depth", "depth", "purple")]),
        ],
        narrate={
            "if path is None:": {"if": "path is None",
                "then": "First call: create the shared path and result lists.",
                "else": "Recursive call. The path so far is {path}."},
            "path, result = [], []": "Start with an empty path and no results.",
            "result.append(list(path))": "Save a copy of the current path {path} as one subset.",
            "for i in range(start, len(nums)):": {"if": "looping",
                "then": "Try adding nums[{i}] = {nums[i]}.",
                "else": "No more choices at this level. Go back up."},
            "path.append(nums[i])": "Choose {nums[i]}: path = {path}.",
            "subsets(nums, i + 1, path, result)": "Explore: recurse with the numbers after index {i}.",
            "path.pop()": "Un-choose: remove {nums[i]}. Path = {path}.",
            "return result": "Return the subsets found.",
        },
        result=lambda r, inp: f"{len(r)} subsets",
    ),
    Spec(
        id="house_robber", technique=20, title="House Robber (DP on an array)",
        subtitle="Maximum money without robbing two adjacent houses, O(n)",
        time="O(n)", space="O(n)",
        params=[P.array("nums", [2, 7, 9, 3, 1], lo=0, hi=30, max_len=10)],
        presets={"Typical": dict(nums=[2, 7, 9, 3, 1]),
                 "One house": dict(nums=[5]),
                 "Alternate best": dict(nums=[10, 1, 1, 10, 1, 10])},
        func=house_robber, reference=ref_robber,
        views=[
            V.array("nums", title="nums (house values)", pointers={"house": "i - 1"}, mark=[("[i - 1]", "current")]),
            V.array("dp", title="dp[i] = best money from the first i houses",
                    pointers={"i": "i"}, mark=[("[i - 1, i - 2]", "compare"), ("[i]", "current")]),
        ],
        narrate={
            "n = len(nums)": "There are {n} houses.",
            "dp = [0] * (n + 1)": "dp[i] is the most money from the first i houses. dp[0] = 0.",
            "dp[1] = nums[0]": "With one house, take it: dp[1] = {dp[1]}.",
            "for i in range(2, n + 1):": {"if": "looping",
                "then": "Houses 1 to {i}: rob house {i} or skip it?",
                "else": "All houses processed."},
            "dp[i] = max(dp[i - 1], dp[i - 2] + nums[i - 1])": "Skip: dp[{i - 1}] = {dp[i - 1]}. Rob: dp[{i - 2}] + {nums[i - 1]} = {dp[i - 2] + nums[i - 1]}. So dp[{i}] = {dp[i]}.",
            "return dp[n]": "Return {dp[n]}.",
        },
        result=lambda r, inp: f"Maximum money: {r}",
    ),
    Spec(
        id="lis", technique=20, title="Longest Increasing Subsequence (DP)",
        subtitle="Length of the longest strictly increasing subsequence, O(n²)",
        time="O(n²)", space="O(n)",
        params=[P.array("nums", [10, 9, 2, 5, 3, 7, 101, 18], lo=-20, hi=120, max_len=9)],
        presets={"Typical": dict(nums=[10, 9, 2, 5, 3, 7, 101, 18]),
                 "Decreasing": dict(nums=[9, 7, 5, 3]),
                 "Increasing": dict(nums=[1, 2, 3, 4, 5])},
        func=lis, reference=ref_lis,
        rand=lambda rng: dict(nums=[rng.randint(0, 20) for _ in range(rng.randint(4, 8))]),
        views=[
            V.array("nums", pointers={"i": "i", "j": "j"}, mark=[("i", "current"), ("j", "compare")]),
            V.array("dp", title="dp[i] = longest increasing subsequence ending at i", pointers={"i": "i", "j": "j"}),
        ],
        narrate={
            "dp = [1] * len(nums)": "dp[i] is the longest increasing subsequence ending at i. Each element alone has length 1.",
            "for i in range(1, len(nums)):": {"if": "looping",
                "then": "Compute dp[{i}] for nums[{i}] = {nums[i]}.",
                "else": "Done. The answer is the largest dp value."},
            "for j in range(i):": {"if": "looping",
                "then": "Compare with nums[{j}] = {nums[j]}.",
                "else": "All earlier elements are checked for index {i}."},
            "if nums[j] < nums[i]:": {"if": "nums[j] < nums[i]",
                "then": "{nums[j]} < {nums[i]}: nums[{i}] can extend the subsequence that ends at {j}.",
                "else": "{nums[j]} ≥ {nums[i]}: it cannot extend that subsequence."},
            "dp[i] = max(dp[i], dp[j] + 1)": "dp[{i}] = {dp[i]}.",
            "return max(dp)": "Return {max(dp)}.",
        },
        result=lambda r, inp: f"Longest increasing subsequence has length {r}",
    ),
    Spec(
        id="fenwick_prefix", technique=21, title="Fenwick Tree (binary indexed tree)",
        subtitle="Prefix sums with O(log n) updates and queries",
        time="O(log n) per operation", space="O(n)",
        params=[P.array("nums", [3, 2, -1, 6, 5, 4, -3, 3], lo=-9, hi=9, max_len=8), P.int("query", 6, lo=1, hi=8,
                label="query (sum of the first … numbers)")],
        presets={"Typical": dict(nums=[3, 2, -1, 6, 5, 4, -3, 3], query=6),
                 "Whole array": dict(nums=[1, 2, 3, 4], query=4),
                 "First element": dict(nums=[5, 5, 5], query=1)},
        func=fenwick_prefix, reference=lambda nums, query: sum(nums[:query]),
        check=lambda i: None if i["query"] <= len(i["nums"]) else "query cannot be larger than the number of values.",
        rand=lambda rng: (lambda n: dict(nums=[rng.randint(-9, 9) for _ in range(n)], query=rng.randint(1, n)))(rng.randint(3, 8)),
        views=[
            V.array("nums", pointers={"i": "i"}, mark=[("i", "current")]),
            V.array("tree", title="tree (slot j covers the 1-based positions shown below)",
                    pointers={"j": "j"}, mark=[("[j]", "current")],
                    cell_label="{idx - (idx & -idx) + 1}–{idx}", label_from=1),
            V.cards([("query", "query", "grey"), ("total", "total", "gold")]),
        ],
        narrate={
            "n = len(nums)": "There are {n} numbers.",
            "tree = [0] * (n + 1)": "The tree is 1-indexed: slot j stores the sum of a range ending at j. Slot 0 is unused.",
            "for i in range(n):": {"if": "looping",
                "then": "Insert nums[{i}] = {nums[i]}.",
                "else": "The tree is built. Now query a prefix sum."},
            "j = i + 1": "Start at slot {j}.",
            "while j <= n:": {"if": "j <= n",
                "then": "Slot {j} exists: add the value to it.",
                "else": "Past the end: this number is fully inserted."},
            "tree[j] += nums[i]": "tree[{j}] = {tree[j]}.",
            "j += j & -j": "Jump to the next slot that covers this position: add the lowest set bit. j = {j}.",
            "total = 0": "The sum of the first {query} numbers starts at 0.",
            "j = query": "Start the query at slot {j}.",
            "while j > 0:": {"if": "j > 0",
                "then": "Slot {j} covers some of the numbers: add it.",
                "else": "Reached 0: the sum is complete."},
            "total += tree[j]": "total = {total}.",
            "j -= j & -j": "Jump down by removing the lowest set bit. j = {j}.",
            "return total": "Return {total}.",
        },
        result=lambda r, inp: f"Sum of the first {inp['query']} numbers is {r}",
    ),
    Spec(
        id="segment_tree_sum", technique=22, title="Segment Tree (range sum)",
        subtitle="Build once in O(n), answer any range sum in O(log n)",
        time="O(log n) per query", space="O(n)", note="Exactly 4 or 8 numbers.",
        params=[P.array("nums", [2, 1, 5, 3, 4, 6, 1, 2], lo=-9, hi=20, min_len=4, max_len=8),
                P.int("ql", 1, lo=0, hi=7, label="ql (first index)"), P.int("qr", 5, lo=0, hi=7, label="qr (last index)")],
        presets={"Typical": dict(nums=[2, 1, 5, 3, 4, 6, 1, 2], ql=1, qr=5),
                 "Four values": dict(nums=[4, 7, 1, 8], ql=0, qr=2),
                 "Single index": dict(nums=[3, 3, 3, 3], ql=2, qr=2)},
        func=segment_tree_sum, reference=lambda nums, ql, qr: sum(nums[ql:qr + 1]),
        check=_check_seg, rand=_rand_seg,
        views=[
            V.array("nums", mark=[("range(ql, qr + 1)", "match")]),
            V.heaptree("tree", title="segment tree (node index, value, range)", ranges=True,
                       pointers={"lo": "lo", "hi": "hi"}, mark=[("[lo]", "current"), ("[hi]", "compare")]),
            V.cards([("total", "total", "gold"), ("lo", "lo", "blue"), ("hi (exclusive)", "hi", "amber")]),
        ],
        narrate={
            "n = len(nums)": "There are {n} numbers.",
            "tree = [0] * (2 * n)": "The tree has 2n slots. Leaves are at n..2n-1; node i has children 2i and 2i+1.",
            "for i in range(n):": {"if": "looping",
                "then": "Copy nums[{i}] = {nums[i]} into leaf {n + i}.",
                "else": "All leaves are filled."},
            "tree[n + i] = nums[i]": "Leaf {n + i} = {nums[i]}.",
            "for i in range(n - 1, 0, -1):": {"if": "looping",
                "then": "Build node {i} from its children {2 * i} and {2 * i + 1}.",
                "else": "The tree is built."},
            "tree[i] = tree[2 * i] + tree[2 * i + 1]": "tree[{i}] = {tree[2 * i]} + {tree[2 * i + 1]} = {tree[i]}.",
            "total = 0": "Query nums[{ql}..{qr}]: the sum starts at 0.",
            "lo, hi = ql + n, qr + n + 1": "Move the range to leaf positions: lo = {lo}, hi = {hi} (hi is exclusive).",
            "while lo < hi:": {"if": "lo < hi",
                "then": "lo < hi: the range is not empty.",
                "else": "The range is empty: done."},
            "if lo % 2 == 1:": {"if": "lo % 2 == 1",
                "then": "lo = {lo} is a right child: take node {lo} on its own.",
                "else": "lo = {lo} is a left child: its parent covers it."},
            "total += tree[lo]": "total = {total}.",
            "lo += 1": "lo = {lo}.",
            "if hi % 2 == 1:": {"if": "hi % 2 == 1",
                "then": "hi = {hi} is odd: node {hi - 1} is inside the range.",
                "else": "hi = {hi} is even: nothing to take on the right."},
            "hi -= 1": "hi = {hi}.",
            "total += tree[hi]": "total = {total}.",
            "lo //= 2": "Go up one level: lo = {lo}.",
            "hi //= 2": "hi = {hi}.",
            "return total": "Return {total}.",
        },
        result=lambda r, inp: f"Sum of nums[{inp['ql']}..{inp['qr']}] is {r}",
    ),
    Spec(
        id="sparse_table_min", technique=23, title="Sparse Table (range minimum)",
        subtitle="Precompute in O(n log n), answer any range minimum in O(1)",
        time="O(1) per query", space="O(n log n)",
        params=[P.array("nums", [5, 2, 7, 1, 8, 3, 6, 4], lo=-9, hi=20, max_len=8),
                P.int("ql", 1, lo=0, hi=7, label="ql (first index)"), P.int("qr", 5, lo=0, hi=7, label="qr (last index)")],
        presets={"Typical": dict(nums=[5, 2, 7, 1, 8, 3, 6, 4], ql=1, qr=5),
                 "Single index": dict(nums=[4, 9, 2], ql=1, qr=1),
                 "Whole array": dict(nums=[6, 3, 8, 5], ql=0, qr=3)},
        func=sparse_table_min, reference=lambda nums, ql, qr: min(nums[ql:qr + 1]),
        check=_check_sparse, rand=_rand_sparse,
        hidden=("prev",),   # prev is table[k - 1], already drawn in the table
        views=[
            V.array("nums", pointers={"i": "i"}, mark=[("range(ql, qr + 1)", "match")]),
            V.array("row", title="row (level being built)", pointers={"i": "i"}),
            V.table("table", title="table[k][i] = minimum of nums[i .. i + 2^k - 1]",
                    mark=[("(k, ql) if length is not None else (-1, -1)", "current"),
                          ("(k, qr - 2 ** k + 1) if length is not None else (-1, -1)", "compare")]),
            V.cards([("level k", "k", "purple")]),
        ],
        narrate={
            "n = len(nums)": "There are {n} numbers.",
            "levels = n.bit_length()": "{levels} levels. Level k stores the minimum of every range of length 2^k.",
            "table = [nums[:]]": "Level 0 is the array itself (ranges of length 1).",
            "for k in range(1, levels):": {"if": "looping",
                "then": "Build level {k}: ranges of length {2 ** k}.",
                "else": "The table is built."},
            "prev = table[k - 1]": "Level {k} is built from level {k - 1}.",
            "row = []": "Level {k} starts empty.",
            "for i in range(n - (1 << k) + 1):": {"if": "looping",
                "then": "Range starting at {i}, length {2 ** k}.",
                "else": "Level {k} is complete."},
            "row.append(min(prev[i], prev[i + (1 << (k - 1))]))": "min(prev[{i}], prev[{i + 2 ** (k - 1)}]) = {row[-1]}.",
            "table.append(row)": "Level {k} added: {row}.",
            "length = qr - ql + 1": "The query [{ql}..{qr}] has length {length}.",
            "k = length.bit_length() - 1": "The largest power of two ≤ {length} is 2^{k} = {2 ** k}.",
            "return min(table[k][ql], table[k][qr - (1 << k) + 1])": "Two overlapping ranges of length {2 ** k} cover the query: min({table[k][ql]}, {table[k][qr - 2 ** k + 1]}) = {min(table[k][ql], table[k][qr - 2 ** k + 1])}.",
        },
        result=lambda r, inp: f"Minimum of nums[{inp['ql']}..{inp['qr']}] is {r}",
    ),
    Spec(
        id="reservoir_sample", technique=24, title="Reservoir Sampling",
        subtitle="Pick k items uniformly from a stream using O(k) memory",
        time="O(n)", space="O(k)", note="Seeded, so every run is identical.",
        params=[P.array("stream", [10, 20, 30, 40, 50, 60, 70, 80], lo=0, hi=99, max_len=12),
                P.int("k", 3, lo=1, hi=6), P.int("seed", 7, lo=0, hi=99)],
        presets={"Typical": dict(stream=[10, 20, 30, 40, 50, 60, 70, 80], k=3, seed=7),
                 "k = 1": dict(stream=[1, 2, 3, 4, 5, 6], k=1, seed=3),
                 "Another seed": dict(stream=[10, 20, 30, 40, 50, 60, 70, 80], k=3, seed=21)},
        func=reservoir_sample, reference=ref_reservoir,
        check=lambda i: None if i["k"] <= len(i["stream"]) else "k cannot be larger than the stream length.",
        views=[
            V.array("stream", pointers={"i": "i"}, mark=[("i", "current")]),
            V.array("sample", title="sample (the reservoir)", pointers={"j": "j"}),
            V.cards([("k", "k", "grey"), ("random slot j", "j", "amber"), ("chance to keep", "t:{k}/{i + 1}", "blue")]),
        ],
        narrate={
            "rnd = random.Random(seed)": "Seeded random numbers (seed {seed}) so every run is identical.",
            "sample = stream[:k]": "Fill the reservoir with the first {k} items: {sample}.",
            "for i in range(k, len(stream)):": {"if": "looping",
                "then": "Item {i} arrives: {stream[i]}. It is kept with probability {k}/{i + 1}.",
                "else": "The stream ended. Every item had the same chance of being in the sample."},
            "j = rnd.randint(0, i)": "Random slot j = {j} chosen from 0..{i}.",
            "if j < k:": {"if": "j < k",
                "then": "{j} < {k}: the new item replaces slot {j}.",
                "else": "{j} ≥ {k}: the new item is discarded."},
            "sample[j] = stream[i]": "Slot {j} is now {stream[i]}. Sample: {sample}.",
            "return sample": "Return the sample.",
        },
        result=lambda r, inp: f"Sample: {r}",
    ),
    Spec(
        id="rotate_right", technique=25, title="Rotate Array by Reversal",
        subtitle="Rotate right by k in O(n) time and O(1) space: reverse all, then each part",
        time="O(n)", space="O(1)",
        params=[P.array("nums", [1, 2, 3, 4, 5, 6, 7], max_len=10, min_len=1), P.int("k", 3, lo=0, hi=30)],
        presets={"Typical": dict(nums=[1, 2, 3, 4, 5, 6, 7], k=3),
                 "k larger than n": dict(nums=[1, 2, 3, 4], k=6),
                 "k = 0": dict(nums=[9, 8, 7], k=0)},
        func=rotate_right, reference=ref_rotate,
        views=[
            V.array("nums", pointers={"lo": "lo", "hi": "hi"},
                    windows=[V.window("segment being reversed", "a", "b")]),
            V.cards([("k", "k", "grey")]),
        ],
        narrate={
            "n = len(nums)": "There are {n} elements.",
            "k = k % n": "Rotating by k = {k} (k % n).",
            "for a, b in [(0, n - 1), (0, k - 1), (k, n - 1)]:": {"if": "looping",
                "then": "Reverse positions {a} to {b}.",
                "else": "All three reversals are done."},
            "lo, hi = a, b": "Two pointers at the ends of [{a}..{b}].",
            "while lo < hi:": {"if": "lo < hi",
                "then": "lo < hi: swap and move inward.",
                "else": "The pointers met: this part is reversed."},
            "nums[lo], nums[hi] = nums[hi], nums[lo]": "Swapped positions {lo} and {hi}.",
            "lo += 1": "lo = {lo}.",
            "hi -= 1": "hi = {hi}.",
            "return nums": "Return the rotated array.",
        },
        result=lambda r, inp: f"Rotated right by {inp['k'] % len(inp['nums'])}: {r}",
    ),
]
