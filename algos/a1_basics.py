"""Techniques 1-5: hash map/set, sliding window (fixed, variable), two pointers, prefix sum."""
from core import views as V
from core.spec import P, Spec


# ------------------------------------------------------------------ 1. hash map

def two_sum(nums, target):
    seen = {}
    for i in range(len(nums)):
        complement = target - nums[i]
        if complement in seen:
            return [seen[complement], i]
        seen[nums[i]] = i
    return []


def ref_two_sum(nums, target):
    return any(nums[i] + nums[j] == target for j in range(len(nums)) for i in range(j))


def cmp_two_sum(ret, ref, inp):
    ok = len(ret) == 2 and ret[0] < ret[1] and inp["nums"][ret[0]] + inp["nums"][ret[1]] == inp["target"]
    return ok if ref else ret == []


def longest_consecutive(nums):
    num_set = set(nums)
    best = 0
    for x in sorted(num_set):
        if x - 1 not in num_set:
            length = 1
            while x + length in num_set:
                length += 1
            best = max(best, length)
    return best


def ref_longest_consecutive(nums):
    vals, best = sorted(set(nums)), 0
    for a in vals:
        n = 0
        while a + n in vals:
            n += 1
        best = max(best, n)
    return best


# ------------------------------------------------------------------ 2. window (fixed)

def max_sum_k(nums, k):
    window = sum(nums[:k])
    best = window
    left = 0
    for right in range(k, len(nums)):
        window += nums[right] - nums[left]
        left += 1
        best = max(best, window)
    return best


# ------------------------------------------------------------------ 3. window (variable)

def min_subarray_len(nums, target):
    left = 0
    total = 0
    best = len(nums) + 1
    for right in range(len(nums)):
        total += nums[right]
        while total >= target:
            best = min(best, right - left + 1)
            total -= nums[left]
            left += 1
    return best if best <= len(nums) else 0


def ref_min_subarray_len(nums, target):
    best = 0
    for i in range(len(nums)):
        for j in range(i, len(nums)):
            if sum(nums[i:j + 1]) >= target and (best == 0 or j - i + 1 < best):
                best = j - i + 1
    return best


def longest_k_distinct(nums, k):
    count = {}
    left = 0
    best = 0
    for right in range(len(nums)):
        count[nums[right]] = count.get(nums[right], 0) + 1
        while len(count) > k:
            count[nums[left]] -= 1
            if count[nums[left]] == 0:
                del count[nums[left]]
            left += 1
        best = max(best, right - left + 1)
    return best


def ref_longest_k_distinct(nums, k):
    best = 0
    for i in range(len(nums)):
        for j in range(i, len(nums)):
            if len(set(nums[i:j + 1])) <= k:
                best = max(best, j - i + 1)
    return best


# ------------------------------------------------------------------ 4. two pointers

def two_sum_sorted(nums, target):
    left, right = 0, len(nums) - 1
    while left < right:
        total = nums[left] + nums[right]
        if total == target:
            return [left, right]
        if total < target:
            left += 1
        else:
            right -= 1
    return []


def max_area(height):
    left, right = 0, len(height) - 1
    best = 0
    while left < right:
        best = max(best, min(height[left], height[right]) * (right - left))
        if height[left] < height[right]:
            left += 1
        else:
            right -= 1
    return best


def ref_max_area(height):
    return max(min(height[i], height[j]) * (j - i) for j in range(len(height)) for i in range(j))


# ------------------------------------------------------------------ 5. prefix sum

def range_sum(nums, left, right):
    prefix = [0]
    for i in range(len(nums)):
        prefix.append(prefix[-1] + nums[i])
    return prefix[right + 1] - prefix[left]


def subarray_sum_k(nums, k):
    seen = {0: 1}
    running = 0
    count = 0
    for i in range(len(nums)):
        running += nums[i]
        if running - k in seen:
            count += seen[running - k]
        seen[running] = seen.get(running, 0) + 1
    return count


def ref_subarray_sum_k(nums, k):
    return sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) == k)


# ------------------------------------------------------------------ specs

def _rand_range(rng):
    n = rng.randint(4, 9)
    a = rng.randint(0, n - 1)
    return dict(nums=[rng.randint(-9, 9) for _ in range(n)], left=a, right=rng.randint(a, n - 1))


SPECS = [
    Spec(
        id="two_sum_hash", technique=1, title="Two Sum (hash map)",
        subtitle="Find two numbers that add up to the target in O(n) time",
        time="O(n)", space="O(n)",
        params=[P.array("nums", [2, 11, 5, 7, 15], max_len=10), P.int("target", 9, lo=-50, hi=50)],
        presets={"Typical": dict(nums=[2, 11, 5, 7, 15], target=9),
                 "Duplicates": dict(nums=[3, 3], target=6),
                 "No pair": dict(nums=[1, 2, 3], target=10)},
        func=two_sum, reference=ref_two_sum, compare=cmp_two_sum,
        views=[
            V.array("nums", pointers={"i": "i"},
                    mark=[("i", "current"), ("seen[complement] if complement in seen else -1", "match")]),
            V.mapview("seen", title="seen (value → index)", lookup="complement"),
            V.cards([("target", "target", "blue"), ("complement", "complement", "amber")]),
        ],
        narrate={
            "seen = {}": "Create an empty hash map that will store value → index.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Look at index {i}: the value is {nums[i]}.",
                "else": "No elements left: no two numbers add up to {target}."},
            "complement = target - nums[i]": "To reach {target} with {nums[i]} we need {complement}.",
            "if complement in seen:": {"if": "complement in seen",
                "then": "{complement} is in the map at index {seen[complement]}: a pair is found.",
                "else": "{complement} is not in the map yet."},
            "return [seen[complement], i]": "Return indexes {seen[complement]} and {i}.",
            "seen[nums[i]] = i": "Remember {nums[i]} at index {i} for later elements.",
            "return []": "Return an empty list: there is no pair.",
        },
        result=lambda r, inp: f"Indexes {r[0]} and {r[1]}: {inp['nums'][r[0]]} + {inp['nums'][r[1]]} = {inp['target']}" if r else "No pair found",
    ),
    Spec(
        id="longest_consecutive", technique=1, title="Longest Consecutive Sequence (set)",
        subtitle="Length of the longest run of consecutive integers (O(n) with an unordered loop)",
        time="O(n log n) here", space="O(n)",
        params=[P.array("nums", [10, 4, 20, 1, 3, 2], lo=0, hi=60, max_len=12)],
        presets={"Typical": dict(nums=[10, 4, 20, 1, 3, 2]),
                 "Single value": dict(nums=[5]),
                 "One long run": dict(nums=[6, 1, 5, 2, 4, 3])},
        func=longest_consecutive, reference=ref_longest_consecutive,
        views=[
            V.array("nums"),
            V.setview("num_set", title="num_set", current="x"),
            V.cards([("x", "x", "blue"), ("length", "length", "amber"), ("best", "best", "gold")]),
        ],
        narrate={
            "num_set = set(nums)": "Put every number in a set so membership checks are O(1).",
            "best = 0": "No streak found yet.",
            "for x in sorted(num_set):": {"if": "looping",
                "then": "Try x = {x} as the start of a streak.",
                "else": "Every number has been tried."},
            "if x - 1 not in num_set:": {"if": "x - 1 not in num_set",
                "then": "{x - 1} is missing, so {x} starts a streak.",
                "else": "{x - 1} exists, so {x} is not a start. Skip it."},
            "length = 1": "The streak so far is just {x}: length 1.",
            "while x + length in num_set:": {"if": "x + length in num_set",
                "then": "{x + length} is in the set: the streak continues.",
                "else": "{x + length} is missing: the streak ends."},
            "length += 1": "The streak is now {length} long.",
            "best = max(best, length)": "Longest streak so far: {best}.",
            "return best": "Return {best}.",
        },
        result=lambda r, inp: f"Longest consecutive run has length {r}",
    ),
    Spec(
        id="max_sum_k", technique=2, title="Maximum Sum of Size k (fixed window)",
        subtitle="Best sum of any k consecutive numbers in O(n) time",
        time="O(n)", space="O(1)",
        params=[P.array("nums", [2, 1, 5, 1, 3, 2], max_len=12, min_len=2), P.int("k", 3, lo=1, hi=12)],
        presets={"Typical": dict(nums=[2, 1, 5, 1, 3, 2], k=3),
                 "Window = whole array": dict(nums=[4, -2, 7], k=3),
                 "All negative": dict(nums=[-5, -2, -8, -1, -9], k=2)},
        func=max_sum_k, reference=lambda nums, k: max(sum(nums[i:i + k]) for i in range(len(nums) - k + 1)),
        check=lambda i: None if i["k"] <= len(i["nums"]) else "k cannot be larger than the number of values.",
        views=[
            V.array("nums", pointers={"left": "left", "right": "right"},
                    windows=[V.window("window", "nz(right, k - 1) - k + 1", "nz(right, k - 1)",
                                      metric=("sum", "sum(nums[nz(right, k - 1) - k + 1:nz(right, k - 1) + 1])"))]),
            V.cards([("window sum", "window", "blue"), ("best", "best", "gold"), ("k", "k", "grey")]),
        ],
        narrate={
            "window = sum(nums[:k])": "Sum of the first {k} numbers: {window}.",
            "best = window": "Best sum so far: {best}.",
            "left = 0": "The window starts at index 0.",
            "for right in range(k, len(nums)):": {"if": "looping",
                "then": "Slide right: the new element is nums[{right}] = {nums[right]}.",
                "else": "End of the array."},
            "window += nums[right] - nums[left]": "Add {nums[right]}, remove {nums[left]}: the window sum is {window}.",
            "left += 1": "The left edge moves to {left}: the window is [{left}..{right}].",
            "best = max(best, window)": "Best sum so far: {best}.",
            "return best": "Return {best}.",
        },
        result=lambda r, inp: f"Maximum sum of {inp['k']} consecutive numbers is {r}",
    ),
    Spec(
        id="min_subarray_len", technique=3, title="Smallest Subarray With Sum ≥ Target (variable window)",
        subtitle="Shortest contiguous subarray whose sum reaches the target, in O(n) time",
        time="O(n)", space="O(1)", note="Positive numbers only.",
        params=[P.array("nums", [2, 3, 1, 2, 4, 3], lo=1, hi=30, max_len=12), P.int("target", 7, lo=1, hi=100)],
        presets={"Typical": dict(nums=[2, 3, 1, 2, 4, 3], target=7),
                 "Never reached": dict(nums=[1, 1, 1, 1], target=10),
                 "Single element": dict(nums=[1, 4, 4], target=4)},
        func=min_subarray_len, reference=ref_min_subarray_len,
        rand=lambda rng: dict(nums=[rng.randint(1, 9) for _ in range(rng.randint(4, 9))], target=rng.randint(3, 25)),
        views=[
            V.array("nums", pointers={"left": "left", "right": "right"},
                    windows=[V.window("window", "left", "right", metric=("sum", "sum(nums[left:right + 1])"))]),
            V.cards([("window sum", "total", "blue"), ("target", "target", "grey"), ("best length", "best", "gold")]),
        ],
        narrate={
            "left = 0": "The window starts at index 0.",
            "total = 0": "The window sum starts at 0.",
            "best = len(nums) + 1": "Best length starts impossibly large ({best}), meaning 'not found yet'.",
            "for right in range(len(nums)):": {"if": "looping",
                "then": "Expand: include nums[{right}] = {nums[right]}.",
                "else": "End of the array."},
            "total += nums[right]": "The window sum is now {total}.",
            "while total >= target:": {"if": "total >= target",
                "then": "{total} ≥ {target}: the window is big enough. Try to shrink it.",
                "else": "{total} < {target}: stop shrinking, expand again."},
            "best = min(best, right - left + 1)": "This window has length {right - left + 1}. Best length: {best}.",
            "total -= nums[left]": "Remove nums[{left}] = {nums[left]} from the window: sum {total}.",
            "left += 1": "The left edge moves to {left}.",
            "return best if best <= len(nums) else 0": "Return {best if best <= len(nums) else 0} (0 means no window reaches the target).",
        },
        result=lambda r, inp: f"Shortest subarray length: {r}" if r else "No subarray reaches the target",
    ),
    Spec(
        id="longest_k_distinct", technique=3, title="Longest Subarray With ≤ k Distinct Values",
        subtitle="Variable window + hash map of counts, O(n) time",
        time="O(n)", space="O(k)",
        params=[P.array("nums", [1, 2, 1, 2, 3], lo=0, hi=9, max_len=12), P.int("k", 2, lo=1, hi=6)],
        presets={"Typical": dict(nums=[1, 2, 1, 2, 3], k=2),
                 "k = 1": dict(nums=[4, 4, 5, 5, 5, 4], k=1),
                 "k covers everything": dict(nums=[1, 2, 3], k=5)},
        func=longest_k_distinct, reference=ref_longest_k_distinct,
        rand=lambda rng: dict(nums=[rng.randint(0, 4) for _ in range(rng.randint(5, 10))], k=rng.randint(1, 3)),
        views=[
            V.array("nums", pointers={"left": "left", "right": "right"},
                    windows=[V.window("window", "left", "right", metric=("length", "right - left + 1"))]),
            V.mapview("count", title="count (value → times in window)"),
            V.cards([("distinct", "len(count)", "blue"), ("k", "k", "grey"), ("best", "best", "gold")]),
        ],
        narrate={
            "count = {}": "Empty map: how many times each value appears inside the window.",
            "left = 0": "The window starts at index 0.",
            "best = 0": "No valid window yet.",
            "for right in range(len(nums)):": {"if": "looping",
                "then": "Expand: include nums[{right}] = {nums[right]}.",
                "else": "End of the array."},
            "count[nums[right]] = count.get(nums[right], 0) + 1": "{nums[right]} now appears {count[nums[right]]} time(s) in the window.",
            "while len(count) > k:": {"if": "len(count) > k",
                "then": "{len(count)} distinct values is more than k = {k}: shrink from the left.",
                "else": "At most {k} distinct values: the window is valid."},
            "count[nums[left]] -= 1": "Remove one {nums[left]} from the window.",
            "if count[nums[left]] == 0:": {"if": "count[nums[left]] == 0",
                "then": "No {nums[left]} is left in the window: delete it from the map.",
                "else": "{nums[left]} still appears in the window."},
            "del count[nums[left]]": "Deleted. Distinct values: {len(count)}.",
            "left += 1": "The left edge moves to {left}.",
            "best = max(best, right - left + 1)": "This window has length {right - left + 1}. Best: {best}.",
            "return best": "Return {best}.",
        },
        result=lambda r, inp: f"Longest valid window has length {r}",
    ),
    Spec(
        id="two_sum_sorted", technique=4, title="Two Sum on a Sorted Array (two pointers)",
        subtitle="Find a pair with the target sum in O(n) time and O(1) space",
        time="O(n)", space="O(1)", note="Input is sorted automatically.",
        params=[P.array("nums", [1, 3, 4, 6, 8, 11], max_len=12, sort=True, min_len=2), P.int("target", 10, lo=-50, hi=50)],
        presets={"Typical": dict(nums=[1, 3, 4, 6, 8, 11], target=10),
                 "No pair": dict(nums=[1, 2, 4, 9], target=40),
                 "Duplicate values": dict(nums=[2, 2, 5], target=4)},
        func=two_sum_sorted, reference=lambda nums, target: any(nums[i] + nums[j] == target for j in range(len(nums)) for i in range(j)),
        compare=lambda ret, ref, inp: (len(ret) == 2 and ret[0] < ret[1] and inp["nums"][ret[0]] + inp["nums"][ret[1]] == inp["target"]) if ref else ret == [],
        views=[
            V.array("nums", pointers={"left": "left", "right": "right"},
                    mark=[("range(0, left)", "discard"), ("range(right + 1, len(nums))", "discard"),
                          ("[left, right]", "current")]),
            V.cards([("total", "total", "blue"), ("target", "target", "grey")]),
        ],
        narrate={
            "left, right = 0, len(nums) - 1": "Start at both ends: the smallest ({nums[left]}) and the largest ({nums[right]}) values.",
            "while left < right:": {"if": "left < right",
                "then": "left < right: there are still candidates between the pointers.",
                "else": "The pointers met: no pair adds up to {target}."},
            "total = nums[left] + nums[right]": "{nums[left]} + {nums[right]} = {total}.",
            "if total == target:": {"if": "total == target",
                "then": "{total} equals {target}: found the pair.",
                "else": "{total} is not {target}."},
            "return [left, right]": "Return indexes {left} and {right}.",
            "if total < target:": {"if": "total < target",
                "then": "{total} is too small. A bigger left value is the only way to grow it: move left up.",
                "else": "{total} is too big. A smaller right value is the only way to shrink it: move right down."},
            "left += 1": "Left moves to index {left}. Everything before it is discarded.",
            "right -= 1": "Right moves to index {right}. Everything after it is discarded.",
            "return []": "Return an empty list: there is no pair.",
        },
        result=lambda r, inp: f"Indexes {r[0]} and {r[1]}: {inp['nums'][r[0]]} + {inp['nums'][r[1]]} = {inp['target']}" if r else "No pair found",
    ),
    Spec(
        id="max_area", technique=4, title="Container With Most Water (two pointers)",
        subtitle="Largest area between two walls in O(n) time",
        time="O(n)", space="O(1)",
        params=[P.array("height", [1, 8, 6, 2, 5, 4, 8, 3, 7], lo=0, hi=20, min_len=2, max_len=12)],
        presets={"Typical": dict(height=[1, 8, 6, 2, 5, 4, 8, 3, 7]),
                 "Two walls": dict(height=[4, 9]),
                 "Flat": dict(height=[5, 5, 5, 5])},
        func=max_area, reference=ref_max_area,
        views=[
            V.array("height", pointers={"left": "left", "right": "right"},
                    mark=[("[left, right]", "current")],
                    windows=[V.window("container", "left", "right", metric=("width", "right - left"))]),
            V.cards([("best area", "best", "gold")]),
        ],
        narrate={
            "left, right = 0, len(height) - 1": "Start with the widest container: walls at {left} and {right}.",
            "best = 0": "Best area so far: 0.",
            "while left < right:": {"if": "left < right",
                "then": "left < right: keep looking.",
                "else": "The pointers met: the best area is {best}."},
            "best = max(best, min(height[left], height[right]) * (right - left))": "Area = min({height[left]}, {height[right]}) × {right - left} = {min(height[left], height[right]) * (right - left)}. Best: {best}.",
            "if height[left] < height[right]:": {"if": "height[left] < height[right]",
                "then": "The left wall ({height[left]}) is shorter, so it limits the area: move it.",
                "else": "The right wall ({height[right]}) is not taller: move it."},
            "left += 1": "Left moves to {left}.",
            "right -= 1": "Right moves to {right}.",
            "return best": "Return {best}.",
        },
        result=lambda r, inp: f"Largest area: {r}",
    ),
    Spec(
        id="range_sum", technique=5, title="Range Sum Query (prefix sum)",
        subtitle="Build prefix sums once, answer any range sum in O(1)",
        time="O(n) build, O(1) query", space="O(n)",
        params=[P.array("nums", [3, 1, 4, 1, 5, 9, 2, 6], max_len=12), P.int("left", 2, lo=0, hi=11), P.int("right", 5, lo=0, hi=11)],
        presets={"Typical": dict(nums=[3, 1, 4, 1, 5, 9, 2, 6], left=2, right=5),
                 "Single element": dict(nums=[7, -3, 5], left=1, right=1),
                 "Whole array": dict(nums=[2, 2, 2, 2], left=0, right=3)},
        func=range_sum, reference=lambda nums, left, right: sum(nums[left:right + 1]),
        check=lambda i: None if i["left"] <= i["right"] < len(i["nums"]) else "Use left ≤ right < number of values.",
        rand=_rand_range,
        views=[
            V.array("nums", pointers={"i": "i"}, mark=[("range(left, right + 1)", "match")]),
            V.array("prefix", title="prefix (prefix[j] = sum of the first j numbers)",
                    pointers={"left": "left", "right + 1": "right + 1"}),
            V.cards([("left", "left", "grey"), ("right", "right", "grey")]),
        ],
        narrate={
            "prefix = [0]": "prefix[0] = 0: the sum of zero numbers.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Add nums[{i}] = {nums[i]} to the running total.",
                "else": "The prefix array is complete."},
            "prefix.append(prefix[-1] + nums[i])": "prefix[{i + 1}] = {prefix[i + 1]}.",
            "return prefix[right + 1] - prefix[left]": "Sum of nums[{left}..{right}] = prefix[{right + 1}] - prefix[{left}] = {prefix[right + 1]} - {prefix[left]} = {prefix[right + 1] - prefix[left]}.",
        },
        result=lambda r, inp: f"Sum of nums[{inp['left']}..{inp['right']}] is {r}",
    ),
    Spec(
        id="subarray_sum_k", technique=5, title="Subarray Sum Equals k (prefix sum + hash map)",
        subtitle="Count subarrays with sum k in O(n) time",
        time="O(n)", space="O(n)",
        params=[P.array("nums", [1, 2, 3, -1, 1, 2], lo=-9, hi=9, max_len=12), P.int("k", 3, lo=-20, hi=20)],
        presets={"Typical": dict(nums=[1, 2, 3, -1, 1, 2], k=3),
                 "Zeros": dict(nums=[1, -1, 0], k=0),
                 "None": dict(nums=[1, 1, 1], k=7)},
        func=subarray_sum_k, reference=ref_subarray_sum_k,
        views=[
            V.array("nums", pointers={"i": "i"}),
            V.mapview("seen", title="seen (prefix sum → times seen)", lookup="running - k"),
            V.cards([("running sum", "running", "blue"), ("k", "k", "grey"), ("count", "count", "gold")]),
        ],
        narrate={
            "seen = {0: 1}": "Map: prefix sum → how many times it occurred. The empty prefix (sum 0) occurred once.",
            "running = 0": "The running prefix sum is 0.",
            "count = 0": "No matching subarrays yet.",
            "for i in range(len(nums)):": {"if": "looping",
                "then": "Look at nums[{i}] = {nums[i]}.",
                "else": "End of the array."},
            "running += nums[i]": "The prefix sum is now {running}.",
            "if running - k in seen:": {"if": "running - k in seen",
                "then": "{running} - {k} = {running - k} was seen before: subarrays ending here with sum {k} exist.",
                "else": "{running - k} was never seen: no subarray ending here has sum {k}."},
            "count += seen[running - k]": "Add {seen[running - k]} subarray(s). Count: {count}.",
            "seen[running] = seen.get(running, 0) + 1": "Record prefix sum {running}: seen {seen[running]} time(s).",
            "return count": "Return {count}.",
        },
        result=lambda r, inp: f"{r} subarray(s) have sum {inp['k']}",
    ),
]
