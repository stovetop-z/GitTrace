"""Check tournament ranking and failure handling without model inference."""
import unittest
from rerank_gemma_pairwise import rank_candidates


class PairwiseRankingTests(unittest.TestCase):
    def setUp(self):
        self.candidates = [{"rank": rank} for rank in (1, 2, 3)]

    def pair(self, left, right, outcome):
        return {"left": {"rank": left}, "right": {"rank": right}, "outcome": outcome}

    def test_orders_by_wins_then_original_rank(self):
        pairs = [self.pair(1, 2, "right"), self.pair(1, 3, "left"), self.pair(2, 3, "left")]
        ranked = rank_candidates(self.candidates, pairs)
        self.assertEqual([c["original_rank"] for c in ranked], [2, 1, 3])
        self.assertEqual([c["rank"] for c in ranked], [1, 2, 3])

    def test_inconsistent_and_tie_share_points(self):
        pairs = [self.pair(1, 2, "inconsistent"), self.pair(1, 3, "tie"), self.pair(2, 3, "tie")]
        ranked = rank_candidates(self.candidates, pairs)
        self.assertEqual([c["original_rank"] for c in ranked], [1, 2, 3])
        self.assertEqual([c["pairwise_score"] for c in ranked], [1, 1, 1])

    def test_rejects_missing_duplicate_and_failed_comparisons(self):
        with self.assertRaises(ValueError): rank_candidates(self.candidates, [])
        with self.assertRaises(ValueError): rank_candidates(self.candidates, [self.pair(1, 2, "error")])
        with self.assertRaises(ValueError):
            rank_candidates(self.candidates, [self.pair(1, 2, "left"), self.pair(1, 2, "right")])


if __name__ == "__main__":
    unittest.main()
