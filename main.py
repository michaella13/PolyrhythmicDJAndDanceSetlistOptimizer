#!/usr/bin/env python3
# Shebang: lets Mac/Linux run this file directly as ./main.py
"""
Polyrhythmic DJ & Dance Setlist Optimizer
CSE 20312 Final Project
"""

import csv          # read the track CSV
import heapq        # binary min-heap (priority queue)
import os           # file path checks
import webbrowser   # auto-open YouTube search to preview top transition track

# Transition profiles: menu key -> name, description, cost weights (each set sums to 1.0)
PROFILES = {
    "1": {
        "name": "Seamless Groove",
        "desc": "Smooth, continuous flow. Similar tempo and rhythm from song to song. Good for warm-ups or a steady dance floor.",
        "weights": {"bpm": 0.5, "poly": 0.4, "energy": 0.1}
    },
    "2": {
        "name": "Energy Build",
        "desc": "Each song a step more intense than the last. Good for building up to a peak moment.",
        "weights": {"bpm": 0.2, "poly": 0.2, "energy": 0.6}
    },
    "3": {
        "name": "Polyrhythmic Challenge",
        "desc": "Rhythms get more layered and complex as the set goes on. Good for dancers who want to be pushed.",
        "weights": {"bpm": 0.2, "poly": 0.7, "energy": 0.1}
    }
}

# Tuning constants for the "build" profiles (2 and 3)
TARGET_ENERGY_STEP = 1.5   # ideal energy increase per song (Energy Build)
TARGET_POLY_STEP = 1.0     # ideal polyrhythm increase per song (Polyrhythmic Challenge)
DROP_PENALTY = 2.0         # each point of drop costs 2x a point of overshoot


class Track:
    """One song and its metadata."""

    def __init__(self, track_id, title, artist, bpm, polyrhythm_score, energy_rating, genre_tag):
        # CSV values arrive as strings; convert numeric fields
        self.track_id = int(track_id)
        self.title = title
        self.artist = artist
        self.bpm = float(bpm)                           # float so decimal BPMs don't crash
        self.polyrhythm_score = float(polyrhythm_score) # 1.0-10.0
        self.energy_rating = float(energy_rating)       # 1.0-10.0
        self.genre_tag = genre_tag

    def __repr__(self):
        # Debug display, e.g. <Track 1: Last Last by Burna Boy>
        return f"<Track {self.track_id}: {self.title} by {self.artist}>"


def load_tracks():
    """Load the track catalog from afrobeats_tracks.csv."""

    # Script's folder; falls back to "." where __file__ is undefined (REPL, Jupyter)
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else "."

    # Paths tried in order; first match wins
    paths = [
        # 1. PRIMARY PATHS (For running locally in VS Code)
        "afrobeats_tracks.csv",                             # relative to current working directory
        os.path.join(script_dir, "afrobeats_tracks.csv"),   # relative to this script

        # 2. FALLBACK PATHS (For cloud environment / TA automated grading)
        "/workspace/artifacts/afrobeats_tracks.csv",       # Hydrated persistent storage
        "/workspace/scratch/afrobeats_tracks.csv",         # Sandbox active working directory
        "/workspace/out/afrobeats_tracks.csv"               # Published deliverables directory
    ]

    # First existing path, or None
    csv_path = next((p for p in paths if os.path.exists(p)), None)
    if not csv_path:
        raise FileNotFoundError("afrobeats_tracks.csv not found. Put it in the same folder as main.py.")

    tracks = []
    # utf-8-sig strips the hidden BOM marker Excel may add
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)  # each row -> dict keyed by column header
        for row in reader:
            tracks.append(Track(
                row["track_id"],
                row["title"],
                row["artist"],
                row["bpm"],
                row["polyrhythm_score"],
                row["energy_rating"],
                row["genre_tag"]
            ))
    return tracks


def step_up_cost(diff, target):
    """
    Cost for a value that should go UP by about `target`.
    diff = next song's value minus current song's value (+ = went up).
    """
    if diff >= 0:
        # Went up or stayed flat: cost is how far the step is from the ideal step
        # (flat costs the full target, so staying level is never "perfect")
        return abs(target - diff)
    else:
        # Dropped: missed the whole target, plus the drop counted double
        # Example (target 1.5): drop of 1 = 1.5 + 1 * 2 = 3.5
        return target + abs(diff) * DROP_PENALTY


def calculate_cost(track_a, track_b, weights, profile_id):
    """Calculate transition cost from track_a to track_b. Lower = better fit."""

    # Size of each change, ignoring direction
    delta_bpm = abs(track_b.bpm - track_a.bpm)
    delta_poly = abs(track_b.polyrhythm_score - track_a.polyrhythm_score)
    delta_energy = abs(track_b.energy_rating - track_a.energy_rating)

    if profile_id == "2":
        # Energy Build: energy should go up, so direction matters
        energy_diff = track_b.energy_rating - track_a.energy_rating
        delta_energy = step_up_cost(energy_diff, TARGET_ENERGY_STEP)

    elif profile_id == "3":
        # Polyrhythmic Challenge: rhythm complexity should go up, so direction matters
        poly_diff = track_b.polyrhythm_score - track_a.polyrhythm_score
        delta_poly = step_up_cost(poly_diff, TARGET_POLY_STEP)

    # Profile 1 (Seamless Groove) keeps the plain differences: smaller change = better

    # Weighted sum of differences
    cost = (weights["bpm"] * delta_bpm) + (weights["poly"] * delta_poly) + (weights["energy"] * delta_energy)
    return round(cost, 2)


def optimize_setlist(start_track, track_pool, profile_id, setlist_length=6):
    """
    Greedily build a setlist: each round, pick the cheapest next transition via heapq.
    Per round: N pushes at O(log N) each, then one O(log N) pop -> O(N log N).
    """
    weights = PROFILES[profile_id]["weights"]
    setlist = [(start_track, 0.0)]          # every entry is (track, cost)
    visited = {start_track.track_id}        # set: O(1) average membership checks
    current_track = start_track

    # Stop when setlist is full or every track is used
    while len(setlist) < setlist_length and len(visited) < len(track_pool):
        # Fresh min-heap of (cost, track_id, track); track_id breaks ties
        pq = []
        for candidate in track_pool:
            if candidate.track_id not in visited:
                cost = calculate_cost(current_track, candidate, weights, profile_id)
                heapq.heappush(pq, (cost, candidate.track_id, candidate))  # O(log N)

        if not pq:  # no candidates left
            break

        # Pop the lowest-cost transition: O(log N)
        best_cost, _, best_candidate = heapq.heappop(pq)
        setlist.append((best_candidate, best_cost))
        visited.add(best_candidate.track_id)
        current_track = best_candidate      # next round starts from this track

    return setlist


def print_setlist(setlist, profile_name):
    """Print the setlist as a formatted table."""
    print("\n" + "="*78)
    print(f" 🎵  OPTIMIZED SETLIST SEQUENCE ({profile_name.upper()})")
    print("="*78)
    # :<N = left-align, pad to N characters
    print(f"{'Seq':<5} | {'Track Title':<28} | {'Artist':<12} | {'BPM':<4} | {'Poly':<4} | {'Energy':<6} | {'Trans. Cost'}")
    print("-" * 78)

    # Number rows from 1; unpack each (track, cost)
    for idx, (track, cost) in enumerate(setlist, 1):
        cost_str = "[ START ]" if idx == 1 else f"+{cost:.2f}"
        # int(bpm) shows 98 instead of 98.0; .1f = one decimal place
        print(f"#{idx:<4} | {track.title:<28} | {track.artist:<12} | {int(track.bpm):<4} | {track.polyrhythm_score:<4.1f} | {track.energy_rating:<6.1f} | {cost_str}")

    print("="*78)
    print(" Transition Queue Analysis: lowest-cost transition popped from heapq each round.")
    print("="*78 + "\n")


def choose_start_track(tracks):
    """Show numbered track list; return the track the user picks."""
    for i, t in enumerate(tracks, 1):
        # Show all three scored attributes so the user can choose with the profiles in mind
        print(f"{i:>3}. {t.title} - {t.artist} "
              f"({int(t.bpm)} BPM, poly {t.polyrhythm_score}, energy {t.energy_rating})")

    # Repeat until input is a valid number in range
    while True:
        choice = input(f"\nPick a starting track (1-{len(tracks)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(tracks):
            return tracks[int(choice) - 1]   # menu starts at 1, list index at 0
        print(" Invalid choice. Enter a number from the list.")


def choose_profile():
    """Show profiles; return the key ("1"/"2"/"3") the user picks."""
    print()
    for key, p in PROFILES.items():
        print(f" [{key}] {p['name']}: {p['desc']}")

    # Repeat until input is a valid profile key
    while True:
        choice = input("\nPick a transition profile (1/2/3): ").strip()
        if choice in PROFILES:
            return choice
        print(" Invalid choice. Enter 1, 2, or 3.")


def prompt_play_youtube(setlist):
    """Optionally open the top recommended transition song on YouTube."""
    if len(setlist) > 1:
        top_next_track, cost = setlist[1]
        print(f"▶️  Top recommended transition: '{top_next_track.title}' by {top_next_track.artist} (Cost: +{cost:.2f})")
        play_choice = input("Would you like to search & preview this song on YouTube? (y/n): ").strip().lower()
        if play_choice in ("y", "yes"):
            query = f"{top_next_track.title} {top_next_track.artist}".replace(" ", "+")
            url = f"https://www.youtube.com/results?search_query={query}"
            print(f"Opening YouTube search for '{top_next_track.title}' by {top_next_track.artist}...")
            webbrowser.open(url)


def run_demo():
    """Interactive CLI loop: user picks start track and profile, app builds the setlist."""
    print("="*78)
    print(" 🎧  POLYRHYTHMIC DJ & DANCE SETLIST OPTIMIZER (COMMAND-LINE APP)")
    print("="*78)

    tracks = load_tracks()
    print(f" Loaded {len(tracks)} Afrobeats tracks from database.\n")

    while True:
        # Step 1: User selects starting track
        start_track = choose_start_track(tracks)

        # Step 2: User selects transition profile
        profile_id = choose_profile()
        profile = PROFILES[profile_id]

        print()
        print(f" Selected Starting Track: '{start_track.title}' by {start_track.artist}")
        print(f"   ↳ BPM: {int(start_track.bpm)} | Polyrhythm: {start_track.polyrhythm_score}/10 | Energy: {start_track.energy_rating}/10\n")
        print(f" Selected Transition Profile: [{profile_id}] {profile['name']}")
        print(f"   ↳ Objective: {profile['desc']}\n")

        print(" Generating Optimized 6-Track Transition Sequence using heapq Priority Queue...")

        # Step 3: Optimize and display setlist
        setlist = optimize_setlist(start_track, tracks, profile_id, setlist_length=6)
        print_setlist(setlist, profile["name"])

        # Step 4: Optional YouTube song preview
        prompt_play_youtube(setlist)

        # Step 5: Ask user if they want to build another setlist or quit
        print("-" * 78)
        again = input("\nWould you like to build another setlist? (y/n): ").strip().lower()
        if again not in ("y", "yes"):
            print("\nThanks for using the Polyrhythmic Setlist Optimizer! Keep dancing! 🕺🎧\n")
            break
        print("\n" + "="*78 + "\n")


# Run demo only when executed directly, not when imported
if __name__ == "__main__":
    run_demo()
