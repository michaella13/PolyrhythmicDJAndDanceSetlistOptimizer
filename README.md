# Key points
- The Polyrhythmic DJ & Dance Setlist Optimizer is an interactive command-line app built on a dataset of 150 Afrobeats tracks (`afrobeats_tracks.csv`)
    - Each track has a BPM, a polyrhythm/syncopation score (1.0–10.0), an energy rating (1.0–10.0), and a sub-genre tag
    - The user picks a starting track and a transition profile, and the app builds a setlist from there
- The setlist is built greedily with `heapq`: for each slot, every unused track is pushed onto a min-heap by transition cost, and the cheapest one is popped
    - Each push and pop is $O(\log N)$, so each round of $N$ pushes is $O(N \log N)$
    - Tracks are pushed as `(cost, track_id, track)`. If two costs are equal, Python compares the unique `track_id` instead of two `Track` objects, which would crash with a `TypeError`
    - A `visited` set tracks used songs, so checking for repeats is $O(1)$ on average
- Transition scoring depends on the profile
    - Seamless Groove uses plain `abs()` differences for BPM, polyrhythm, and energy, so smaller changes are better
    - Energy Build and Polyrhythmic Challenge use `step_up_cost(diff, target)`, which rewards stepping up by a target amount (`TARGET_ENERGY_STEP = 1.5`, `TARGET_POLY_STEP = 1.0`) and counts every point of drop double (`DROP_PENALTY = 2.0`)
- `load_tracks()` looks for the CSV in the current working directory first, then in the script's own folder, so it runs from any terminal location, including VS Code's Run button
- The app runs as a continuous session (`while` loop) and opens YouTube previews of songs with Python's built-in `webbrowser` module
- `test_main.py` has 13 `unittest` tests covering the `Track` class, `step_up_cost` direction logic, `calculate_cost` profile weights, `optimize_setlist` track uniqueness and energy ordering, and YouTube link generation
- The bootstrap subproject extends HW07 (doubly-linked list priority queue) and benchmarks it against `heapq`
    - HW07 keeps the list sorted, so every push scans for the insertion point: $O(N)$ per push and $O(N^2)$ for $N$ pushes. In the worst case that's $\sum_{k=0}^{N-1} k = \frac{N(N-1)}{2}$ comparisons. With random input the scan stops about halfway on average, so the measured counts are close to $\frac{N^2}{4}$
    - `heapq` is an array-backed binary heap that finds parents and children with index math (`2i + 1`, `2i + 2`, `(i - 1) // 2`), so every push percolates up at most $O(\log N)$ levels: $O(N \log N)$ for $N$ pushes
    - The benchmark generates its data in memory instead of reading the CSV, so disk I/O doesn't affect the timings
- Results for inserting all $N$ items (`benchmark_hw07_vs_heapq.png`):

| $N$ | HW07 linked list | `heapq` | HW07 comparisons | Speedup |
|---:|---:|---:|---:|---:|
| 100    | 0.11 ms   | 0.01 ms | 2,766      | ~11×    |
| 1,000  | 8.58 ms   | 0.08 ms | 252,240    | ~107×   |
| 5,000  | 205.94 ms | 0.34 ms | 6,221,135  | ~606×   |
| 10,000 | 846.52 ms | 0.65 ms | 25,075,216 | ~1,302× |

# Lessons learned
- The HW07 linked list went from 0.11 ms at $N = 100$ to 846.52 ms at $N = 10{,}000$, about 7,700× slower for 100× more items, while `heapq` took 0.65 ms. That's a concrete demonstration of how $O(N^2)$ breaks down at scale
- Part of the speedup comes from `heapq` being written in C, but a constant factor would stay the same. The speedup grows from about 11× to about 1,302× as $N$ grows, which shows a real Big-O difference: $O(N \log N)$ vs. $O(N^2)$
- A plain `abs()` difference can't express a build, because a 1.5-point energy drop scores the same as a 1.5-point rise. A direction-aware cost is needed for the build profiles to favor going up
- `unittest.mock.patch('webbrowser.open')` lets the tests check the browser logic without actually opening browser tabs

# Use of AI
- Used Gemini Notebook to plan the 10–15 hour timeline against the CSE 20312 guidelines and to choose HW07 (priority queue) as the bootstrap extension
- Used AI to write the dataset generator that created `afrobeats_tracks.csv`
- Used AI to build `priority_queue_benchmark.py` and plot `benchmark_hw07_vs_heapq.png` with `matplotlib` and `time.perf_counter()`
- Worked with AI to understand and refine `main.py`: the direction-aware cost (`step_up_cost`), the interactive session loop, and `test_main.py`

# Other notes
- Code to review for the oral exam (`main.py`)
    - `load_tracks()` (lines 58–92): CSV parsing with `DictReader` and the two-path file lookup
    - `step_up_cost()` (lines 95–107): direction-aware cost for the build profiles
    - `calculate_cost()` (lines 110–131): combines the profile weights with the attribute differences
    - `optimize_setlist()` (lines 134–165): the greedy loop with `heappush`/`heappop`, the `(cost, track_id, track)` tie-breaker, and the `visited` set
- `test_main.py`: 11 tests for the core algorithm functions and 2 for the UI/`webbrowser` code
- Files: `afrobeats_tracks.csv` (dataset), `main.py` (CLI app), `test_main.py` (unit tests), `priority_queue_benchmark.py` and `benchmark_hw07_vs_heapq.png` (benchmark script and plot)