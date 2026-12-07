# Key points
- The project is a command-line DJ and dance setlist optimizer built on a dataset of 150 Afrobeats tracks (`afrobeats_tracks.csv`)
    - Each track has a BPM, a polyrhythm/syncopation score (1.0–10.0), an energy rating (1.0–10.0), and sub-genre tags
    - A weighted formula scores how well one track transitions into another, and the app recommends setlists for a chosen profile (e.g., Seamless Groove vs. Energy Build)
- The bootstrap subproject extends HW07 (doubly-linked list priority queue) and benchmarks it against Python's `heapq`
    - HW07 keeps the list sorted, so every push scans for the insertion point, which is $O(N)$ per push and $O(N^2)$ to insert all $N$ items
    - `heapq` is an array-backed binary heap that finds parents and children with index math (`2i + 1`, `2i + 2`, `(i - 1) // 2`), so every push percolates up at most $O(\log N)$ levels, which is $O(N \log N)$ to insert all $N$ items
- Results for inserting all $N$ items (`benchmark_hw07_vs_heapq.png`):

| $N$ | HW07 linked list | `heapq` | HW07 comparisons | Speedup |
|---:|---:|---:|---:|---:|
| 100    | 0.82 ms   | 0.08 ms | 2,766      | 10.5×   |
| 1,000  | 48.20 ms  | 0.25 ms | 249,317    | 192.8×  |
| 5,000  | 1.50 s    | 1.74 ms | 6,305,877  | 860.6×  |
| 10,000 | 9.57 s    | 2.50 ms | 25,038,174 | ~3,828× |

- The benchmark generates its data in memory instead of reading the CSV, so disk I/O doesn't affect the timings. It uses `time.perf_counter()` for timing and `matplotlib` for the plot

# Lessons learned
- The linked-list curve bends upward because the scan lengths add up to an arithmetic series: $\sum_{k=0}^{N-1} k = \frac{N(N-1)}{2}$
    - The measured comparisons are close to $\frac{N^2}{4}$ because with random input the scan stops about halfway on average. That's still $O(N^2)$, just with a smaller constant
- The heap curve isn't actually flat. It only looks flat next to $N^2$: at $N = 10{,}000$, $N^2 = 10^8$ but $N \log_2 N \approx 1.3 \times 10^5$
- Some of the speedup comes from `heapq` being written in C, but the speedup keeps growing as $N$ grows, which a constant factor can't explain. That growth is the evidence that the Big-O is actually different
- The linked list is fine for small setlists ($N < 100$), but a heap is necessary for re-ranking a large song database in real time. It's the difference between a 2.5 ms delay and a 10-second pause

# Use of AI
- Planning and scoping the project timeline against the CSE 20312 guidelines (Gemini Notebook)
- Generating the dataset script (`generate_afrobeats_csv.py`)
- Building the benchmark and plotting script (`priority_queue_benchmark.py`)

# Other notes
- Files: `afrobeats_tracks.csv`, `generate_afrobeats_csv.py`, `priority_queue_benchmark.py`, `benchmark_hw07_vs_heapq.png`, `main.py` (CLI, Step 3)