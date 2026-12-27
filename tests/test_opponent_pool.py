import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import opponent_pool as op


class TestPool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist = op.load()

    def test_seed_reproducible(self):
        a = op.generate(self.dist, 5, seed=42)
        b = op.generate(self.dist, 5, seed=42)
        self.assertEqual(a, b)

    def test_team_shape_and_stats(self):
        pool = op.generate(self.dist, 20, seed=1)
        for team in pool["teams"]:
            self.assertEqual(len(team), 3)
            for h in team:
                self.assertEqual(len(h["stats"]), 5)
                self.assertTrue(all(v > 1000 for v in h["stats"].values()))
                self.assertGreater(len(h["skills"]), 30)

    def test_no_private_fields(self):
        text = Path(op.DATA).read_text(encoding="utf-8")
        for bad in ("viewerId", "team_name", "rank"):
            self.assertNotIn(bad, text)

    def test_unknown_marked(self):
        self.assertEqual(len(self.dist["unknown_skill_ids"]), 21)


if __name__ == "__main__":
    unittest.main()
