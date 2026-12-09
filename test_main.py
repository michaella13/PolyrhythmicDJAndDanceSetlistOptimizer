#!/usr/bin/env python3
"""
Unit tests for Polyrhythmic DJ & Dance Setlist Optimizer (main.py)
CSE 20312 Final Project
"""

import sys
import os
import unittest
from unittest.mock import patch

# Ensure local module import works smoothly across working directories
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import (
    Track,
    load_tracks,
    step_up_cost,
    calculate_cost,
    optimize_setlist,
    prompt_play_youtube,
    PROFILES,
    TARGET_ENERGY_STEP,
    TARGET_POLY_STEP,
    DROP_PENALTY
)


class TestTrack(unittest.TestCase):
    """Test Track class instantiation, string-to-numeric type conversions, and string representation."""

    def test_track_initialization(self):
        # WHAT THIS TEST DOES:
        # Verifies that when a raw row from the CSV (where all fields are strings) is passed into
        # the Track constructor, numeric attributes are correctly converted into integers or floats.
        raw_row = ("1", "Last Last", "Burna Boy", "114", "6.6", "4.0", "Afrobeats")
        track = Track(*raw_row)

        # 1. Verify integer ID conversion
        self.assertEqual(track.track_id, 1)
        # 2. Verify text fields remain clean strings
        self.assertEqual(track.title, "Last Last")
        self.assertEqual(track.artist, "Burna Boy")
        # 3. Verify floating-point numeric conversions (BPM, polyrhythm, energy)
        self.assertEqual(track.bpm, 114.0)
        self.assertEqual(track.polyrhythm_score, 6.6)
        self.assertEqual(track.energy_rating, 4.0)
        self.assertEqual(track.genre_tag, "Afrobeats")

    def test_track_repr(self):
        # WHAT THIS TEST DOES:
        # Ensures that printing or inspecting a Track object produces a readable string
        # containing the song title and artist name (useful for debugging and CLI menus).
        track = Track(1, "FEM", "Davido", 110.0, 9.1, 5.6, "Afrobeats")
        representation = repr(track)

        self.assertIn("FEM", representation)
        self.assertIn("Davido", representation)


class TestCostLogic(unittest.TestCase):
    """Test the directional cost heuristics (step_up_cost) and overall transition cost calculation."""

    def test_step_up_cost_ideal_step(self):
        # WHAT THIS TEST DOES:
        # Tests the scenario where a transition increases an attribute by EXACTLY the target step (+1.5).
        # When diff == target, the heuristic should return a cost penalty of 0.0 (a perfect step).
        cost = step_up_cost(TARGET_ENERGY_STEP, target=TARGET_ENERGY_STEP)
        self.assertAlmostEqual(cost, 0.0)

    def test_step_up_cost_overshoot(self):
        # WHAT THIS TEST DOES:
        # Tests when a transition steps UP, but overshoots the target step (e.g., +2.5 vs target +1.5).
        # Cost should equal the absolute distance from target: abs(1.5 - 2.5) = 1.0.
        cost = step_up_cost(TARGET_ENERGY_STEP + 1.0, target=TARGET_ENERGY_STEP)
        self.assertAlmostEqual(cost, 1.0)

    def test_step_up_cost_drop_penalty(self):
        # WHAT THIS TEST DOES:
        # Tests the direction-aware penalty when energy/polyrhythm DROPS instead of rising.
        # Drop of -1.0 with target +1.5 -> penalty is target + abs(diff) * DROP_PENALTY
        # = 1.5 + (1.0 * 2.0) = 3.5. This ensures drops are penalized heavier than overshoots.
        cost = step_up_cost(-1.0, target=TARGET_ENERGY_STEP)
        expected = TARGET_ENERGY_STEP + (1.0 * DROP_PENALTY)
        self.assertAlmostEqual(cost, expected)

    def test_step_up_cost_polyrhythm_target(self):
        # WHAT THIS TEST DOES:
        # Directly tests TARGET_POLY_STEP (+1.0) for polyrhythmic challenge step-up logic.
        cost = step_up_cost(TARGET_POLY_STEP, target=TARGET_POLY_STEP)
        self.assertAlmostEqual(cost, 0.0)

    def test_calculate_cost_seamless_groove(self):
        # WHAT THIS TEST DOES:
        # Verifies Profile 1 ("Seamless Groove") transition scoring.
        # Profile 1 uses pure weighted absolute differences:
        # cost = (w_bpm * |ΔBPM|) + (w_poly * |ΔPoly|) + (w_energy * |ΔEnergy|)
        t1 = Track(1, "Song A", "Artist 1", 110, 5.0, 5.0, "Pop")
        t2 = Track(2, "Song B", "Artist 2", 114, 5.5, 6.0, "Pop")
        weights = PROFILES["1"]["weights"]  # {"bpm": 0.5, "poly": 0.4, "energy": 0.1}

        # Expected calculation:
        # delta_bpm = |114 - 110| = 4.0  --> 0.5 * 4.0 = 2.0
        # delta_poly = |5.5 - 5.0| = 0.5 --> 0.4 * 0.5 = 0.2
        # delta_energy = |6.0 - 5.0| = 1.0 --> 0.1 * 1.0 = 0.1
        # Total cost = 2.0 + 0.2 + 0.1 = 2.3
        cost = calculate_cost(t1, t2, weights, profile_id="1")
        self.assertEqual(cost, 2.3)

    def test_calculate_cost_energy_build_penalty(self):
        # WHAT THIS TEST DOES:
        # Verifies Profile 2 ("Energy Build") transition scoring when transitioning to a lower-energy song.
        # High Energy (8.0) -> Low Energy (5.0) represents a drop of -3.0 energy rating points.
        t1 = Track(1, "High Energy", "Artist 1", 110, 5.0, 8.0, "Pop")
        t2 = Track(2, "Low Energy", "Artist 2", 110, 5.0, 5.0, "Pop")
        weights = PROFILES["2"]["weights"]  # {"bpm": 0.2, "poly": 0.2, "energy": 0.6}

        # Expected calculation:
        # delta_bpm = 0.0, delta_poly = 0.0
        # energy_diff = 5.0 - 8.0 = -3.0
        # step_up_cost(-3.0, 1.5) = 1.5 + (3.0 * 2.0) = 7.5
        # Weighted energy cost = 0.6 * 7.5 = 4.5
        cost = calculate_cost(t1, t2, weights, profile_id="2")
        self.assertEqual(cost, 4.5)


class TestOptimizationEngine(unittest.TestCase):
    """Test setlist sequence generation using heapq priority queue prioritization."""

    def setUp(self):
        # Create a sample pool of 6 tracks with progressively increasing energy levels
        self.tracks = [
            Track(1, "Track 1", "Artist A", 100, 5.0, 4.0, "Genre"),
            Track(2, "Track 2", "Artist B", 102, 5.2, 5.5, "Genre"),
            Track(3, "Track 3", "Artist C", 104, 5.4, 7.0, "Genre"),
            Track(4, "Track 4", "Artist D", 106, 5.6, 8.5, "Genre"),
            Track(5, "Track 5", "Artist E", 108, 5.8, 9.0, "Genre"),
            Track(6, "Track 6", "Artist F", 110, 6.0, 9.5, "Genre"),
        ]

    def test_optimize_setlist_length_and_uniqueness(self):
        # WHAT THIS TEST DOES:
        # 1. Verifies that optimize_setlist returns exactly the requested setlist length (4 tracks).
        # 2. Confirms that the starting track is placed at index #0 with cost = 0.0.
        # 3. Asserts that no track is selected twice (uniqueness across setlist).
        setlist = optimize_setlist(self.tracks[0], self.tracks, profile_id="1", setlist_length=4)

        # 1. Verify sequence length
        self.assertEqual(len(setlist), 4)

        # 2. Verify starting track position and initial zero cost
        start_track, start_cost = setlist[0]
        self.assertEqual(start_track.track_id, self.tracks[0].track_id)
        self.assertEqual(start_cost, 0.0)

        # 3. Verify track uniqueness (no duplicate track IDs)
        selected_ids = [t.track_id for t, _ in setlist]
        self.assertEqual(len(selected_ids), len(set(selected_ids)))

    def test_optimize_setlist_energy_build_ordering(self):
        # WHAT THIS TEST DOES:
        # Verifies that when "Energy Build" (Profile 2) is active, the heapq priority queue
        # greedy search selects next tracks in increasing energy order rather than picking lower-energy options.
        setlist = optimize_setlist(self.tracks[0], self.tracks, profile_id="2", setlist_length=4)
        energy_levels = [t.energy_rating for t, _ in setlist]

        # Verify each subsequent track in the sequence has equal or higher energy than the track before it
        for i in range(len(energy_levels) - 1):
            self.assertGreaterEqual(
                energy_levels[i + 1],
                energy_levels[i],
                msg=f"Track at index {i+1} dropped in energy compared to track at index {i}!"
            )


class TestUIFeatures(unittest.TestCase):
    """Test interactive UI features such as YouTube search link prompting."""

    @patch("webbrowser.open")
    @patch("builtins.input", return_value="y")
    def test_prompt_play_youtube_yes(self, mock_input, mock_browser):
        # WHAT THIS TEST DOES:
        # Simulates a user confirming 'y' to open the top transition song on YouTube.
        # Verifies that webbrowser.open is called with a properly formatted YouTube search URL.
        t1 = Track(1, "Last Last", "Burna Boy", 114, 6.6, 4.0, "Afrobeats")
        t2 = Track(2, "FEM", "Davido", 110, 9.1, 5.6, "Afrobeats")
        sample_setlist = [(t1, 0.0), (t2, 0.48)]

        prompt_play_youtube(sample_setlist)

        expected_url = "https://www.youtube.com/results?search_query=FEM+Davido"
        mock_browser.assert_called_once_with(expected_url)

    @patch("webbrowser.open")
    @patch("builtins.input", return_value="n")
    def test_prompt_play_youtube_no(self, mock_input, mock_browser):
        # WHAT THIS TEST DOES:
        # Simulates a user declining ('n') the YouTube song preview.
        # Verifies that webbrowser.open is NOT called.
        t1 = Track(1, "Last Last", "Burna Boy", 114, 6.6, 4.0, "Afrobeats")
        t2 = Track(2, "FEM", "Davido", 110, 9.1, 5.6, "Afrobeats")
        sample_setlist = [(t1, 0.0), (t2, 0.48)]

        prompt_play_youtube(sample_setlist)

        mock_browser.assert_not_called()


class TestDatasetLoader(unittest.TestCase):
    """Test loading and parsing tracks from afrobeats_tracks.csv."""

    def test_load_tracks_returns_populated_list(self):
        # WHAT THIS TEST DOES:
        # Verifies that load_tracks successfully finds afrobeats_tracks.csv in the path list,
        # parses the file without errors, and returns a non-empty list of Track instances.
        tracks = load_tracks()

        # Check list is not empty
        self.assertGreater(len(tracks), 0)
        # Check elements are instances of Track
        self.assertIsInstance(tracks[0], Track)


if __name__ == "__main__":
    unittest.main()
