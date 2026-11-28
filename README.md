# Array Visualizer

Step-by-step visualizer for **25 array techniques** (33 algorithms) **and for your own pasted code**.
Real Python code on the left, live state on the right, an explanation for every step, Back / Play / Next / Reset.

## Run (Windows)

1. Install Python 3.10 or newer.
2. Double-click `run.bat`. It creates a virtual environment, installs Streamlit, and opens the app.

Or by hand: `pip install -r requirements.txt` then `streamlit run app.py`.

## Two modes (sidebar)

**25 techniques.** Pick a technique and algorithm, then use a preset, your own numbers (Custom), or Random.

**Paste your code.** Paste a Python function, a LeetCode-style `class Solution`, or a **loose script** (plain
lines with no function), optionally paste the question text, and press Visualize.
* For a function, type its inputs as Python values (`[2, 7, 11, 15]`, `9`, `'abc'`).
* For a script, choose "Whole script": it runs from the first line, so put the values in the code itself.
  `print()` output appears in an output box, and the line that printed it is explained.
* In a script, functions you define are stepped into when called: you see "Call `square(2)`", the function's own
  lines, then "Back from `square`, it returned 4".
* Arrays, strings (shown as characters), hash maps, sets, stacks, queues, matrices and lists of lists are
  detected and drawn together. Variables used as indexes (`i`, `mid`, `left`, `right`) become pointers, and a
  `left`/`right` (or `lo`/`hi`, `start`/`end`) pair becomes a sliding-window bracket.
* Every line is explained from its real values, for example
  `target - x in seen  ->  9 - 7 in seen  ->  True`, and what changed (`seen[2] = 0 (new key)`).
* `for x in arr` and `for i, x in enumerate(arr)` loops put a pointer on the array element being processed.
* Limits: up to 80 values per input, 1,200 steps or 4 seconds (then it stops and says so). In function mode,
  helper functions run normally but are not stepped into. Objects of your own classes (for example linked-list
  nodes) are not drawn yet. `input()` is not available. A script that uses `global` inside a function it defines
  may not behave exactly as it does when run normally.
* The code runs on your computer with a limited set of builtins and imports (collections, heapq, math, bisect,
  itertools, functools, string, random, operator, typing). This is a convenience limit, **not** a security
  sandbox. Only paste code you trust.
* Pasting only the question text cannot work without an AI model: the page needs code to run.

## What every step shows

* **The sentence**: what is happening and why (written by hand for the 25 techniques, generated for pasted code).
* **The numbers**: the line with real values substituted and its result, plus what changed.
* **How it works** panel: the problem, the idea, the steps in plain English, and why it is correct.
* **Dry-run table**: one row per step with the key variables, like working it out on paper. Click a row to jump.

Use **Download standalone HTML** to save any run as one offline file (`examples/` has two).

## How it works inside

* The algorithm is a plain Python function. The tracer runs it for real (`sys.settrace`), so the highlighted
  line, the values and the order of steps always match the code.
* **1 step = 1 executed statement line.** The state shown is the state after that line ran.
* The browser player only draws precomputed results. No CDN, no network, no external files.

## Add an algorithm in 5 minutes

1. Open a file in `algos/` (or add one) and write the function, for example `def my_algo(nums): ...`.
2. Add a `Spec(...)` to that file's `SPECS` list: `technique` number, `params`, `presets`, `reference`
   (a simple trusted version used by tests), `views`, and `narrate`.
3. `narrate` has one entry per statement line, keyed by the stripped line text. Use `{expr}` for values,
   `{"if": cond, "then": ..., "else": ...}` for branches, and `"if": "looping"` on `for`/`while` headers.
4. Add an entry with the same id in `core/explanations.py` (problem, idea, steps, why).
5. Run `python -m pytest`. Tests check the answer against `reference` on 60 random inputs, that every
   statement has narration, that every algorithm has an overview, and that no list / dict / set variable is
   left undrawn.

## Tests

`python -m pytest` covers all algorithms with presets and random inputs, narration and overview coverage,
view coverage, determinism, the safe expression evaluator, pasted-code handling (class style, strings,
recursion, errors, infinite loops), and the Streamlit pages.

## The 25 techniques

| # | Technique | Use it when | Algorithms |
|---|---|---|---|
| 1 | Array + hash map / set | You need fast lookup, 'have I seen this?', or frequency counts. | Longest Consecutive Sequence (set), Two Sum (hash map) |
| 2 | Sliding window (fixed size) | 'Subarray of size k' or 'every window of length k'. | Maximum Sum of Size k (fixed window) |
| 3 | Sliding window (variable size) | 'Longest or shortest subarray that satisfies a condition'. | Longest Subarray With ≤ k Distinct Values, Smallest Subarray With Sum ≥ Target (variable window) |
| 4 | Two pointers | Sorted array, pair/triplet sums, or in-place edits. | Container With Most Water (two pointers), Two Sum on a Sorted Array (two pointers) |
| 5 | Prefix sum | Many range-sum queries, or 'subarray with sum k'. | Range Sum Query (prefix sum), Subarray Sum Equals k (prefix sum + hash map) |
| 6 | Difference array | Many range updates, then one read of the final array. | Range Addition (difference array) |
| 7 | Kadane / running best | Best contiguous subarray (max sum). | Kadane's Algorithm |
| 8 | Monotonic stack / deque | Next greater or smaller element, or sliding-window maximum. | Next Greater Element (monotonic stack), Sliding Window Maximum (monotonic deque) |
| 9 | Binary search (incl. on the answer) | Sorted or rotated array, or 'smallest value that works'. | Binary Search, Koko Eating Bananas (binary search on the answer) |
| 10 | Sorting + greedy | Intervals and scheduling: 'maximum number of ...'. | Activity Selection (sort by end time + greedy) |
| 11 | Fast / slow pointers | Cycle in index jumps, or a duplicate among values 1..n. | Find the Duplicate Number (fast / slow pointers) |
| 12 | Cyclic sort / in-place swapping | Values are in range 1..n (or 0..n); find missing or duplicate numbers. | Missing Number (cyclic sort) |
| 13 | Dutch flag / partition | Sort 0/1/2, or split around a pivot in one pass. | Sort Colors (Dutch national flag) |
| 14 | Boyer-Moore voting | Majority element (more than n/2) in O(1) space. | Majority Element (Boyer-Moore voting) |
| 15 | XOR / bit tricks | Pairs cancel out; find the single or missing number. | Single Number (XOR) |
| 16 | Sweep line / merge intervals | Overlapping ranges, 'maximum overlap at a point', merging. | Maximum Overlap (sweep line), Merge Intervals |
| 17 | Counting / bucket sort | Small range of values, or ranking by frequency. | Counting Sort |
| 18 | Divide and conquer | Split, solve each half, combine (merge sort, inversions). | Merge Sort (divide and conquer) |
| 19 | Backtracking | All subsets, permutations, or combinations. | Subsets (backtracking) |
| 20 | DP on arrays | Overlapping choices: house robber, longest increasing subsequence. | House Robber (DP on an array), Longest Increasing Subsequence (DP) |
| 21 | Fenwick tree (BIT) | Prefix queries combined with point updates. | Fenwick Tree (binary indexed tree) |
| 22 | Segment tree | Range queries (sum/min) combined with updates. | Segment Tree (range sum) |
| 23 | Sparse table | Static array with many range min/max queries. | Sparse Table (range minimum) |
| 24 | Reservoir sampling | Pick k random items from a stream of unknown length. | Reservoir Sampling |
| 25 | Reverse / rotate by reversal | Rotate an array in place, or reverse a segment. | Rotate Array by Reversal |

## Limits

* Built-in algorithms use small inputs (about 12 values, merge sort 8, subsets 4); traces stop at 1,500 steps and say so.
* A recursion call tree is not drawn. Recursive code shows call depth and the current range instead.
* Hash-map hits are shown by highlighting and tags, not by connector lines between views.


## On your phone (works with the laptop off)

**Recommended: GitHub Pages with Stlite.** Python runs inside the phone's own browser, so there is no server, and
anything typed on the "run your own code" pages runs only on that phone.

1. In this folder run `python build_stlite.py`. It writes one file: `docs/index.html`.
2. Put the project on GitHub (replace `<you>` and the repo name):
   ```
   git init
   git add .
   git commit -m "Array Visualizer"
   git branch -M main
   git remote add origin https://github.com/<you>/array_visualizer.git
   git push -u origin main
   ```
3. On GitHub: **Settings > Pages > Build and deployment > Branch: `main`, folder `/docs` > Save**.
4. After a minute, open `https://<you>.github.io/array_visualizer/` on your phone. Use the browser menu "Add to Home screen".

Notes: the first load is slow because the phone downloads Python (it needs internet for that). The Stlite version is
pinned in `build_stlite.py` (`STLITE_VERSION`). Run `python build_stlite.py` again after you change any app file.

**Other hosts (Streamlit Community Cloud, Hugging Face, Render):** these run your code on THEIR server, so anyone who
opens the page could run typed code there. Set the environment variable or Streamlit secret
`ALLOW_RUN_CODE` to `0`. That removes every place where visitors can type code; only the built-in content runs.

**Same Wi-Fi only (laptop must stay on):** `streamlit run app.py --server.address 0.0.0.0`, then open
`http://<laptop IP>:8501` on the phone.
