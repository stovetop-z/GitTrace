"""Checks for order handling and candidate selection in the pairwise experiment."""
import unittest
from unittest.mock import patch

import test_gemma_pairwise as pairwise


def response(choice):
    return {"choice": choice, "reason": "test", "request": {}, "response": {}, "error": None}


class PairwiseTests(unittest.TestCase):
    @patch("test_gemma_pairwise.ask_gemma")
    def test_consistent_choice_is_mapped_back_after_swapping(self, ask):
        ask.side_effect = [response("A"), response("B")]
        result = pairwise.compare("query", "left code", "right code", "model", "url", 10)
        self.assertEqual(result["outcome"], "left")
        self.assertEqual(ask.call_args_list[1].args[1:3], ("right code", "left code"))

    @patch("test_gemma_pairwise.ask_gemma")
    def test_position_bias_is_inconsistent(self, ask):
        ask.side_effect = [response("A"), response("A")]
        self.assertEqual(pairwise.compare("q", "l", "r", "m", "u", 1)["outcome"], "inconsistent")

    @patch("test_gemma_pairwise.ask_gemma")
    def test_error_and_tie_are_distinct(self, ask):
        ask.side_effect = [response("tie"), response("tie"), response(None), response("B")]
        self.assertEqual(pairwise.compare("q", "l", "r", "m", "u", 1)["outcome"], "tie")
        self.assertEqual(pairwise.compare("q", "l", "r", "m", "u", 1)["outcome"], "error")

    def test_only_positive_against_unjudged_pairs_are_selected(self):
        questions = [{"id": "q", "candidates": [
            {"rank": 1, "relevant": False}, {"rank": 2, "relevant": True},
            {"rank": 3, "relevant": False}, {"rank": 4, "relevant": True}]}]
        pairs = list(pairwise.eligible_pairs(questions))
        self.assertEqual(len(pairs), 4)
        self.assertTrue(all(left["relevant"] != right["relevant"] for _, left, right in pairs))

    def test_summary_uses_the_same_consistent_pairs_for_comparison(self):
        records = [
            {"question_id": "q", "left": {"relevant": True}, "right": {"relevant": False}, "outcome": "left"},
            {"question_id": "q", "left": {"relevant": False}, "right": {"relevant": True}, "outcome": "right"},
            {"question_id": "q", "left": {"relevant": False}, "right": {"relevant": True}, "outcome": "inconsistent"},
        ]
        summary = pairwise.summarize_records(records)
        self.assertEqual(summary["gemma_labeled_rate_among_consistent_decisions"], 1.0)
        self.assertEqual(summary["retrieval_labeled_rate_on_same_consistent_pairs"], 0.5)
        self.assertEqual(summary["counts"]["inconsistent"], 1)


if __name__ == "__main__":
    unittest.main()
