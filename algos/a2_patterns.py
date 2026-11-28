"""Techniques 6-12: difference array, Kadane, monotonic stack/deque, binary search,
sorting + greedy, fast/slow pointers, cyclic sort."""
from collections import deque
from itertools import combinations

from core import views as V
from core.spec import P, Spec


# ------------------------------------------------------------------ 6. difference array

def range_addition(n, updates):
    diff = [0] * (n + 1)
    for u, (lo, hi, val) in enumerate(updates):
        diff[lo] += val
        diff[hi + 1] -= val
    result = []
    running = 0
    for i in range(n):
        running += diff[i]
        result.append(running)
    return result


def ref_range_addition(n, updates):
    res = [0] * n
    for lo, hi, val in updates:
        for i in range(lo, hi + 1):
            res[i] += val
    return res


def _check_updates(inp):
    for lo, hi, val in inp["updates"]:
        if not 0 <= lo <= hi < inp["n"]:
            return f"Each update needs 0 ≤ start ≤ end < n (n = {inp['n']}). Got start {lo}, end {hi}."
    return None


def _rand_updates(rng):
    n = rng.randint(4, 8)
    ups = []
    for _ in range(rng.randint(2, 4)):
        lo = rng.randint(0, n - 1)
        ups.append([lo, rng.randint(lo, n - 1), rng.randint(-5, 9)])
    return dict(n=n, updates=ups)


# ------------------------------------------------------------------ 7. Kadane

def kadane(nums):
    max_so_far = current_sum = nums[0]
    start = end = max_start = max_end = 0
    for i in range(1, len(nums)):
        if nums[i] > current_sum + nums[i]:
            current_sum = nums[i]
            start = i
        else:
            current_sum += nums[i]
        end = i
        if current_sum > max_so_far:
            max_so_far = current_sum
            max_start = start
            max_end = end
    return max_so_far, max_start, max_end


def ref_kadane(nums):
    return max(sum(nums[i:j + 1]) for i in range(len(nums)) for j in range(i, len(nums)))


# ------------------------------------------------------------------ 8. monotonic stack / deque

def next_greater(nums):
    result = [-1] * len(nums)
    stack = []
    for i in range(len(nums)):
        while stack and nums[stack[-1]] < nums[i]:
            j = stack.pop()
            result[j] = nums[i]
        stack.append(i)
    return result


def ref_next_greater(nums):
    return [next((v for v in nums[i + 1:] if v > nums[i]), -1) for i in range(len(nums))]


def sliding_max(nums, k):
    dq = deque()
    out = []
    for i in range(len(nums)):
        while dq and nums[dq[-1]] <= nums[i]:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(nums[dq[0]])
    return out


def ref_sliding_max(nums, k):
    return [max(nums[i:i + k]) for i in range(len(nums) - k + 1)]


# ------------------------------------------------------------------ 9. binary search

def binary_search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def min_eating_speed(piles, h):
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        hours = sum((p + mid - 1) // mid for p in piles)
        if hours <= h:
            hi = mid
        else:
            lo = mid + 1
    return lo


def ref_eating(piles, h):
    s = 1
    while sum(-(-p // s) for p in piles) > h:
        s += 1
    return s


# ------------------------------------------------------------------ 10. sorting + greedy

def max_activities(intervals):
    order = sorted(intervals, key=lambda x: x[1])
    count = 0
    last_end = -1
    picked = []
    for idx, (start, end) in enumerate(order):
        if start >= last_end:
            count += 1
            last_end = end
            picked.append(idx)
    return count


def ref_activities(intervals):
    best = 0
    for r in range(len(intervals) + 1):
        for combo in combinations(sorted(intervals), r):
            if all(combo[i][1] <= combo[i + 1][0] for i in range(len(combo) - 1)):
                best = max(best, r)
    return best


def _check_intervals(inp):
    for s, e in inp["intervals"]:
        if s >= e:
            return f"Each activity needs start < end. Got {s}–{e}."
    return None


def _rand_intervals(rng):
    rows = []
    for _ in range(rng.randint(4, 7)):
        s = rng.randint(0, 14)
        rows.append([s, s + rng.randint(1, 6)])
    return dict(intervals=rows)


# ------------------------------------------------------------------ 11. fast / slow pointers

def find_duplicate(nums):
    slow, fast = nums[0], nums[nums[0]]
    while slow != fast:
        slow = nums[slow]
        fast = nums[nums[fast]]
    slow = 0
    while slow != fast:
        slow = nums[slow]
        fast = nums[fast]
    return slow


def _check_dup(inp):
    n = len(inp["nums"]) - 1
    if n < 2 or any(not 1 <= v <= n for v in inp["nums"]):
        return "Use n + 1 numbers, every one between 1 and n (so at least one value repeats)."
    return None


def _rand_dup(rng):
    n = rng.randint(3, 9)
    return dict(nums=[rng.randint(1, n) for _ in range(n + 1)])


# ------------------------------------------------------------------ 12. cyclic sort

def find_missing(nums):
    i = 0
    while i < len(nums):
        j = nums[i]
        if j < len(nums) and nums[i] != nums[j]:
            nums[i], nums[j] = nums[j], nums[i]
        else:
            i += 1
    for i in range(len(nums)):
        if nums[i] != i:
            return i
    return len(nums)


def _check_missing(inp):
    nums = inp["nums"]
    if len(set(nums)) != len(nums) or any(not 0 <= v <= len(nums) for v in nums):
        return "Use n different numbers from 0..n (exactly one number in 0..n is missing)."
    return None


def _rand_missing(rng):
    import random as _r
    n = rng.randint(3, 8)
    return dict(nums=rng.sample(range(n + 1), n))


SPECS = [
    Spec(
        id="range_addition", technique=6, title="Range Addition (difference array)",
        subtitle="Apply many range updates in O(1) each, then rebuild the array in O(n)",
        time="O(n + q)", space="O(n)",
        params=[P.int("n", 6, lo=1, hi=10),
                P.rows("updates", [[0, 2, 5], [1, 4, 3], [3, 5, -2]], width=3, lo=-9, hi=9, max_len=5,
                       label="updates (start, end, value)")],
        presets={"Typical": dict(n=6, updates=[[0, 2, 5], [1, 4, 3], [3, 5, -2]]),
                 "One update": dict(n=4, updates=[[0, 3, 7]]),
                 "Single positions": dict(n=5, updates=[[2, 2, 4], [4, 4, -1]])},
        func=range_addition, reference=ref_range_addition, check=_check_updates, rand=_rand_updates,
        views=[
            V.chips("updates", title="updates (start, end, value)", mark=[("u", "current")]),
            V.array("diff", title="diff (+value at start, -value after end)",
                    pointers={"start": "lo if running is None else -1", "end + 1": "hi + 1 if running is None else -1"}),
            V.array("result", title="result (running sum of diff)", pointers={"i": "i"}),
            V.cards([("running sum", "running", "blue")]),
        ],
        narrate={
            "diff = [0] * (n + 1)": "diff has n + 1 = {n + 1} slots, all 0. The extra slot absorbs the closing -value of an update ending at the last position.",
            "for u, (lo, hi, val) in enumerate(updates):": {"if": "looping",
                "then": "Update {u + 1}: add {val} to positions {lo} through {hi}.",
                "else": "All updates are recorded. Now rebuild the real array."},
            "diff[lo] += val": "diff[{lo}] changes by {val}: the range starts here.",
            "diff[hi + 1] -= val": "diff[{hi + 1}] changes by {-val}: the range ends just before here.",
            "result = []": "Rebuild the real array with a running sum over diff.",
            "running = 0": "The running sum starts at 0.",
            "for i in range(n):": {"if": "looping",
                "then": "Position {i}.",
                "else": "The array is rebuilt."},
            "running += diff[i]": "running = {running}: the value at position {i}.",
            "result.append(running)": "result[{i}] = {running}.",
            "return result": "Return the final array.",
        },
        result=lambda r, inp: f"Final array: {r}",
    ),
    Spec(
        id="kadane", technique=7, title="Kadane's Algorithm",
        subtitle="Find contiguous subarray with maximum sum in O(n) time",
        time="O(n)", space="O(1)",
        params=[P.array("nums", [-2, 1, -3, 4, -1, 2, 1, -5, 4], lo=-20, hi=20, max_len=12)],
        presets={"Typical": dict(nums=[-2, 1, -3, 4, -1, 2, 1, -5, 4]),
                 "All negative": dict(nums=[-8, -3, -6, -2, -5, -4]),
                 "Single element": dict(nums=[5]),
                 "All positive": dict(nums=[1, 2, 3, 4])},
        func=kadane, reference=ref_kadane,
        compare=lambda ret, ref, inp: ret[0] == ref and sum(inp["nums"][ret[1]:ret[2] + 1]) == ret[0],
        views=[
            V.array("nums", pointers={"i": "i"},
                    windows=[V.window("current window", "start", "end", "current", ("sum", "current_sum")),
                             V.window("best window", "max_start", "max_end", "best", ("sum", "max_so_far"))]),
            V.cards([("current_sum", "current_sum", "blue"), ("max_so_far", "max_so_far", "gold"),
                     ("current window", "t:[{start}..{end}]", "grey"),
                     ("best window", "t:[{max_start}..{max_end}]", "grey")]),
        ],
        narrate={
            "max_so_far = current_sum = nums[0]": "Initialize max_so_far and current_sum to nums[0] ({nums[0]}).",
            "start = end = max_start = max_end = 0": "Both the current window and the best window start as [0..0].",
            "for i in range(1, len(nums)):": {"if": "looping",
                "then": "Look at nums[{i}] = {nums[i]}.",
                "else": "End of the array. The best sum is {max_so_far}."},
            "if nums[i] > current_sum + nums[i]:": {"if": "nums[i] > current_sum + nums[i]",
                "then": "{nums[i]} alone beats extending the run ({current_sum + nums[i]}): the running sum is negative, so start fresh here.",
                "else": "Extending the run ({current_sum + nums[i]}) is at least as good as starting fresh ({nums[i]})."},
            "current_sum = nums[i]": "Start a new window at index {i}: current_sum = {current_sum}.",
            "start = i": "The current window now starts at index {start}.",
            "current_sum += nums[i]": "Extend the window: current_sum = {current_sum}.",
            "end = i": "The current window now ends at index {end}: [{start}..{end}].",
            "if current_sum > max_so_far:": {"if": "current_sum > max_so_far",
                "then": "{current_sum} beats the best so far ({max_so_far}): record it.",
                "else": "{current_sum} does not beat the best so far ({max_so_far})."},
            "max_so_far = current_sum": "New best sum: {max_so_far}.",
            "max_start = start": "The best window starts at index {max_start}.",
            "max_end = end": "The best window is now [{max_start}..{max_end}].",
            "return max_so_far, max_start, max_end": "Return the best sum {max_so_far} for the window [{max_start}..{max_end}].",
        },
        result=lambda r, inp: f"Maximum subarray sum is {r[0]} (indices {r[1]}..{r[2]})",
    ),
    Spec(
        id="next_greater", technique=8, title="Next Greater Element (monotonic stack)",
        subtitle="For each element, the first larger value to its right, in O(n) time",
        time="O(n)", space="O(n)",
        params=[P.array("nums", [4, 5, 2, 10, 8, 3], lo=0, hi=20, max_len=10)],
        presets={"Typical": dict(nums=[4, 5, 2, 10, 8, 3]),
                 "Decreasing": dict(nums=[9, 7, 5, 3]),
                 "Increasing": dict(nums=[1, 2, 3, 4])},
        func=next_greater, reference=ref_next_greater, rand=lambda rng: dict(nums=[rng.randint(0, 12) for _ in range(rng.randint(4, 9))]),
        views=[
            V.array("nums", pointers={"i": "i", "j": "j"}, mark=[("i", "current"), ("j", "match")]),
            V.seq("stack", kind="stack", fmt="idx {x} (value {nums[x]})", title="stack (indexes, top first)"),
            V.array("result", title="result (next greater value, -1 = none)", pointers={"j": "j"}),
        ],
        narrate={
            "result = [-1] * len(nums)": "result[j] will hold the next greater value to the right of j. -1 means none.",
            "stack = []": "The stack holds indexes whose answer is still unknown. Their values decrease from bottom to top.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Look at nums[{i}] = {nums[i]}.",
                "else": "Done. Indexes left on the stack have no greater value to their right."},
            "while stack and nums[stack[-1]] < nums[i]:": {"if": "stack and nums[stack[-1]] < nums[i]",
                "then": "{nums[stack[-1]]} < {nums[i]}: {nums[i]} is the next greater value for index {stack[-1]}.",
                "else": "No stack top is smaller than {nums[i]}."},
            "j = stack.pop()": "Pop index {j}. Its answer is nums[{i}].",
            "result[j] = nums[i]": "result[{j}] = {nums[i]}.",
            "stack.append(i)": "Push index {i} so it can wait for its own answer.",
            "return result": "Return the result.",
        },
        result=lambda r, inp: f"Next greater values: {r}",
    ),
    Spec(
        id="sliding_max", technique=8, title="Sliding Window Maximum (monotonic deque)",
        subtitle="Maximum of every window of size k in O(n) time",
        time="O(n)", space="O(k)",
        params=[P.array("nums", [1, 3, -1, -3, 5, 3, 6, 7], lo=-20, hi=20, min_len=2, max_len=12), P.int("k", 3, lo=1, hi=12)],
        presets={"Typical": dict(nums=[1, 3, -1, -3, 5, 3, 6, 7], k=3),
                 "k = 1": dict(nums=[4, 2, 9], k=1),
                 "Decreasing": dict(nums=[9, 8, 7, 6, 5], k=2)},
        func=sliding_max, reference=ref_sliding_max,
        check=lambda i: None if i["k"] <= len(i["nums"]) else "k cannot be larger than the number of values.",
        views=[
            V.array("nums", pointers={"i": "i"},
                    windows=[V.window("window", "max(0, i - k + 1)", "i")]),
            V.seq("dq", kind="deque", fmt="{x}→{nums[x]}", title="deque (index → value, front = maximum)"),
            V.array("out", title="out (window maximums)"),
            V.cards([("k", "k", "grey")]),
        ],
        narrate={
            "dq = deque()": "The deque holds indexes. Their values decrease from front to back, so the front is always the window maximum.",
            "out = []": "Window maximums will be collected here.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "The window now ends at index {i}: new element {nums[i]}.",
                "else": "Done."},
            "while dq and nums[dq[-1]] <= nums[i]:": {"if": "dq and nums[dq[-1]] <= nums[i]",
                "then": "The back value {nums[dq[-1]]} ≤ {nums[i]}: it can never be a window maximum again.",
                "else": "The back value is larger, or the deque is empty: keep what is there."},
            "dq.pop()": "Removed the weaker value from the back.",
            "dq.append(i)": "Add index {i} at the back.",
            "if dq[0] <= i - k:": {"if": "dq[0] <= i - k",
                "then": "Front index {dq[0]} fell out of the window: remove it.",
                "else": "Front index {dq[0]} is still inside the window."},
            "dq.popleft()": "Removed the old front.",
            "if i >= k - 1:": {"if": "i >= k - 1",
                "then": "The window is full: its maximum is at the front.",
                "else": "The window is not full yet."},
            "out.append(nums[dq[0]])": "Window maximum: nums[{dq[0]}] = {nums[dq[0]]}.",
            "return out": "Return all window maximums.",
        },
        result=lambda r, inp: f"Window maximums: {r}",
    ),
    Spec(
        id="binary_search", technique=9, title="Binary Search",
        subtitle="Find a target in a sorted array in O(log n) time",
        time="O(log n)", space="O(1)", note="Input is sorted automatically.",
        params=[P.array("nums", [1, 3, 5, 7, 9, 11, 13, 15], max_len=14, sort=True), P.int("target", 11, lo=-99, hi=99)],
        presets={"Typical": dict(nums=[1, 3, 5, 7, 9, 11, 13, 15], target=11),
                 "Not found": dict(nums=[2, 4, 6, 8, 10], target=7),
                 "First element": dict(nums=[3, 6, 9, 12], target=3)},
        func=binary_search, reference=lambda nums, target: target in nums,
        compare=lambda ret, ref, inp: (ret != -1) == ref and (ret == -1 or inp["nums"][ret] == inp["target"]),
        views=[
            V.array("nums", pointers={"lo": "lo", "mid": "mid", "hi": "hi"},
                    mark=[("range(0, lo)", "discard"), ("range(hi + 1, len(nums))", "discard"), ("[mid]", "current")],
                    windows=[V.window("search range", "lo", "hi", metric=("size", "hi - lo + 1"))]),
            V.cards([("target", "target", "blue"), ("lo", "lo", "grey"), ("mid", "mid", "amber"), ("hi", "hi", "grey")]),
        ],
        narrate={
            "lo, hi = 0, len(nums) - 1": "Search the whole array: indexes {lo} to {hi}.",
            "while lo <= hi:": {"if": "lo <= hi",
                "then": "lo ≤ hi: the search range is not empty.",
                "else": "The range is empty: {target} is not in the array."},
            "mid = (lo + hi) // 2": "Middle index: ({lo} + {hi}) // 2 = {mid}.",
            "if nums[mid] == target:": {"if": "nums[mid] == target",
                "then": "nums[{mid}] = {nums[mid]} equals {target}: found it.",
                "else": "nums[{mid}] = {nums[mid]} is not {target}."},
            "return mid": "Return index {mid}.",
            "if nums[mid] < target:": {"if": "nums[mid] < target",
                "then": "{nums[mid]} < {target}: the target can only be to the right.",
                "else": "{nums[mid]} > {target}: the target can only be to the left."},
            "lo = mid + 1": "Discard the left half: lo = {lo}.",
            "hi = mid - 1": "Discard the right half: hi = {hi}.",
            "return -1": "Return -1: not found.",
        },
        result=lambda r, inp: f"Found {inp['target']} at index {r}" if r != -1 else f"{inp['target']} is not in the array",
    ),
    Spec(
        id="min_eating_speed", technique=9, title="Koko Eating Bananas (binary search on the answer)",
        subtitle="Smallest eating speed that finishes all piles within h hours",
        time="O(n log max)", space="O(1)",
        params=[P.array("piles", [3, 6, 7, 11], lo=1, hi=30, max_len=8), P.int("h", 8, lo=1, hi=60)],
        presets={"Typical": dict(piles=[3, 6, 7, 11], h=8),
                 "Tight": dict(piles=[30, 11, 23, 4, 20], h=5),
                 "Relaxed": dict(piles=[5, 5, 5], h=30)},
        func=min_eating_speed, reference=ref_eating,
        check=lambda i: None if i["h"] >= len(i["piles"]) else "h must be at least the number of piles.",
        rand=lambda rng: (lambda p: dict(piles=p, h=rng.randint(len(p), len(p) + 12)))([rng.randint(1, 20) for _ in range(rng.randint(3, 6))]),
        views=[
            V.array("piles", title="piles (bananas per pile)"),
            V.cards([("lo", "lo", "grey"), ("mid (speed to test)", "mid", "amber"), ("hi", "hi", "grey"),
                     ("hours needed", "hours", "blue"), ("limit h", "h", "gold")]),
        ],
        narrate={
            "lo, hi = 1, max(piles)": "The answer is between {lo} and {hi} bananas per hour.",
            "while lo < hi:": {"if": "lo < hi",
                "then": "lo < hi: the answer is still somewhere in {lo}..{hi}.",
                "else": "lo equals hi: the answer is {lo}."},
            "mid = (lo + hi) // 2": "Test the middle speed: {mid} per hour.",
            "hours = sum((p + mid - 1) // mid for p in piles)": "At speed {mid}, eating all piles takes {hours} hours.",
            "if hours <= h:": {"if": "hours <= h",
                "then": "{hours} ≤ {h}: fast enough. A slower speed might also work.",
                "else": "{hours} > {h}: too slow. The answer must be faster."},
            "hi = mid": "Keep {mid} as a possible answer: hi = {hi}.",
            "lo = mid + 1": "{mid} is too slow: lo = {lo}.",
            "return lo": "Return {lo}.",
        },
        result=lambda r, inp: f"Minimum speed: {r} bananas per hour",
    ),
    Spec(
        id="max_activities", technique=10, title="Activity Selection (sort by end time + greedy)",
        subtitle="Choose the maximum number of non-overlapping activities",
        time="O(n log n)", space="O(n)",
        params=[P.rows("intervals", [[1, 4], [3, 5], [0, 6], [5, 7], [8, 9], [5, 9]], width=2, lo=0, hi=30, max_len=7,
                       label="activities (start, end)")],
        presets={"Typical": dict(intervals=[[1, 4], [3, 5], [0, 6], [5, 7], [8, 9], [5, 9]]),
                 "All overlap": dict(intervals=[[1, 10], [2, 9], [3, 8]]),
                 "None overlap": dict(intervals=[[1, 2], [3, 4], [5, 6]])},
        func=max_activities, reference=ref_activities, check=_check_intervals, rand=_rand_intervals,
        hidden=("intervals", "picked"),   # shown sorted as `order`; chosen ones are marked green there
        views=[
            V.intervals("order", title="activities sorted by end time", mark=[("idx", "current"), ("picked", "match")]),
            V.cards([("chosen", "count", "gold"), ("last_end", "last_end", "blue")]),
        ],
        narrate={
            "order = sorted(intervals, key=lambda x: x[1])": "Sort by end time: the activity that finishes first leaves the most room for others.",
            "count = 0": "No activity chosen yet.",
            "last_end = -1": "Nothing has ended yet, so last_end = -1.",
            "picked = []": "Indexes of the chosen activities will be listed here.",
            "for idx, (start, end) in enumerate(order):": {"if": "looping",
                "then": "Consider the activity {start}–{end}.",
                "else": "All activities have been considered."},
            "if start >= last_end:": {"if": "start >= last_end",
                "then": "{start} ≥ {last_end}: it starts after the last chosen activity ends. Take it.",
                "else": "{start} < {last_end}: it overlaps the last chosen activity. Skip it."},
            "count += 1": "Chosen so far: {count}.",
            "last_end = end": "The last chosen activity ends at {last_end}.",
            "picked.append(idx)": "Mark activity {idx} as chosen.",
            "return count": "Return {count}.",
        },
        result=lambda r, inp: f"Maximum non-overlapping activities: {r}",
    ),
    Spec(
        id="find_duplicate", technique=11, title="Find the Duplicate Number (fast / slow pointers)",
        subtitle="Floyd's cycle detection on an array, O(n) time and O(1) space",
        time="O(n)", space="O(1)", note="n + 1 numbers, each between 1 and n.",
        params=[P.array("nums", [1, 3, 4, 2, 2], lo=1, hi=12, min_len=3, max_len=10)],
        presets={"Typical": dict(nums=[1, 3, 4, 2, 2]),
                 "Repeated many times": dict(nums=[3, 1, 3, 4, 2]),
                 "All the same": dict(nums=[2, 2, 2, 2, 2])},
        func=find_duplicate, reference=lambda nums: True, check=_check_dup, rand=_rand_dup,
        compare=lambda ret, ref, inp: inp["nums"].count(ret) > 1,
        views=[
            V.array("nums", title="nums (read nums[i] as 'jump to index nums[i]')",
                    pointers={"slow": "slow", "fast": "fast"}),
            V.cards([("slow", "slow", "blue"), ("fast", "fast", "amber")]),
        ],
        narrate={
            "slow, fast = nums[0], nums[nums[0]]": "slow starts one jump from index 0 (at {slow}); fast starts two jumps ahead (at {fast}).",
            "while slow != fast:": {"if": "slow != fast",
                "then": "slow ({slow}) and fast ({fast}) are different: keep jumping.",
                "else": "slow and fast are both at {slow}."},
            "slow = nums[slow]": "slow jumps one step: it is now at {slow}.",
            "fast = nums[nums[fast]]": "fast jumps two steps: it is now at {fast}.",
            "slow = 0": "They met inside the cycle. Restart slow at index 0; fast stays put.",
            "fast = nums[fast]": "fast now jumps one step too: it is at {fast}.",
            "return slow": "They meet at {slow}, the start of the cycle: that is the duplicate.",
        },
        result=lambda r, inp: f"The duplicate number is {r}",
    ),
    Spec(
        id="find_missing", technique=12, title="Missing Number (cyclic sort)",
        subtitle="Put each value at its own index, then find the index that does not match",
        time="O(n)", space="O(1)", note="n different numbers from 0..n; one is missing.",
        params=[P.array("nums", [3, 0, 1, 4], lo=0, hi=10, max_len=9)],
        presets={"Typical": dict(nums=[3, 0, 1, 4]),
                 "Missing last": dict(nums=[0, 1, 2]),
                 "Missing zero": dict(nums=[3, 1, 2])},
        func=find_missing, reference=lambda nums: len(nums) * (len(nums) + 1) // 2 - sum(nums),
        check=_check_missing, rand=_rand_missing,
        views=[
            V.array("nums", pointers={"i": "i", "j": "j"}, mark=[("i", "current")]),
            V.cards([("i", "i", "blue"), ("j (home of nums[i])", "j", "amber")]),
        ],
        narrate={
            "i = 0": "Start at index 0.",
            "while i < len(nums):": {"if": "i < len(nums)",
                "then": "Look at index {i}: nums[{i}] = {nums[i]}.",
                "else": "Every value that can be placed is in place. Now find the index that does not match."},
            "j = nums[i]": "The value {nums[i]} belongs at index {j}.",
            "if j < len(nums) and nums[i] != nums[j]:": {"if": "j < len(nums) and nums[i] != nums[j]",
                "then": "Index {j} holds {nums[j]}, not {nums[i]}: swap them.",
                "else": "{nums[i]} is already home or has no slot. Move on."},
            "nums[i], nums[j] = nums[j], nums[i]": "Swapped. nums[{i}] = {nums[i]}, nums[{j}] = {nums[j]}. Re-check index {i}.",
            "i += 1": "Move to index {i}.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Check index {i}.",
                "else": "Every index matches its value."},
            "if nums[i] != i:": {"if": "nums[i] != i",
                "then": "nums[{i}] = {nums[i]} ≠ {i}: the number {i} is missing.",
                "else": "nums[{i}] = {i}: in place."},
            "return i": "Return {i}.",
            "return len(nums)": "All indexes match, so the missing number is {len(nums)}.",
        },
        result=lambda r, inp: f"The missing number is {r}",
    ),
]
