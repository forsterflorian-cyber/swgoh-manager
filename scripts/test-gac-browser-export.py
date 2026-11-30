"""Run with python3 scripts/test-gac-browser-export.py [EXPORT_DIR]."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("gac_export", Path(__file__).with_name("parse-gac-browser-export.py"))
gac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gac)
export_dir = sys.argv.pop(1) if len(sys.argv) > 1 else None


def battle(attempt, outcome, leader="TEST", index=1):
    return {"attempt": attempt, "outcome": outcome, "date": "2026-11-20T08:00:00+00:00",
            "index": index, "zone": {"svgPathIndex": 0},
            "defender": {"leader": leader, "units": [{"id": leader}]}}


class HoldsTests(unittest.TestCase):
    def test_no_attacks_does_not_prove_a_hold_or_placement(self):
        result = gac.holds([])
        self.assertEqual(result["failedAttackAttempts"], 0)
        self.assertEqual(result["undefeatedAttackedTeams"], 0)
        self.assertIsNone(result["unattackedTeams"])

    def test_retreat_draw_loss_then_win_is_three_holds_but_defeated(self):
        rows = [battle(i, outcome, index=i) for i, outcome in
                enumerate(["Retreat", "Draw", "Loss", "Win"], 1)]
        result = gac.holds(rows)
        self.assertEqual(result["failedAttackAttempts"], 3)
        self.assertEqual(result["teamsWithHolds"], 1)
        self.assertEqual(result["undefeatedAttackedTeams"], 0)

    def test_opponent_win_is_not_a_defensive_hold(self):
        result = gac.holds([battle(1, "Win")])
        self.assertEqual(result["failedAttackAttempts"], 0)
        self.assertTrue(result["teams"][0]["eventuallyDefeated"])

    def test_failed_attempt_leaves_attacked_team_undefeated(self):
        result = gac.holds([battle(1, "Retreat")])
        self.assertEqual(result["undefeatedAttackedTeams"], 1)
        self.assertEqual(result["failedAttackAttempts"], 1)

    def test_ambiguous_or_missing_attempts_are_rejected(self):
        for rows in [[battle(2, "Loss")], [battle(1, "Loss"), battle(1, "Win")],
                     [battle(1, "Win"), battle(2, "Loss")]]:
            with self.assertRaises(ValueError):
                gac.holds(rows)

    def test_reinforcement_changes_do_not_split_fleet_attempts(self):
        first, second = battle(1, "Loss"), battle(2, "Win")
        second["defender"]["units"].append({"id": "REINFORCEMENT"})
        self.assertEqual(gac.holds([first, second])["attackedTeams"], 1)

    @unittest.skipUnless(export_dir, "Requires the captured HTML evidence")
    def test_full_cloud_capture(self):
        data = gac.parse_export(export_dir)
        self.assertEqual(data["eventId"], "O1795039200000")
        self.assertEqual(data["accounts"]["Cutie"]["totals"],
                         {"attacks": 60, "opponentAttacks": 42, "holds": 12})
        self.assertEqual(data["accounts"]["Eri"]["totals"],
                         {"attacks": 65, "opponentAttacks": 11, "holds": 7})
        for account in data["accounts"].values():
            self.assertEqual([r["round"] for r in account["rounds"]], [3, 2, 1])
            for r in account["rounds"]:
                self.assertEqual(r["mode"], "3v3")
                self.assertEqual(len(r["counters"]), len(r["attack"]) + len(r["defense"]))
                self.assertLessEqual(sum(b["banners"] for b in r["attack"]), r["score"][0])
                self.assertLessEqual(sum(b["banners"] for b in r["defense"]), r["score"][1])
                for b in r["attack"] + r["defense"]:
                    self.assertTrue(b["attacker"]["units"])
                    self.assertTrue(b["defender"]["units"])


if __name__ == "__main__":
    unittest.main()
