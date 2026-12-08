#!/usr/bin/env python3
"""Checks for the benchmark's snapshot and span scoring rules."""
import unittest
from pathlib import Path
from unittest.mock import patch
from run_benchmark import score_question, reranker_failed

class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.question = {'id': 'q', 'repo': 'test', 'qrels': [
            {'path': 'a.cpp', 'start_line': 10, 'end_line': 12, 'relevance': 2},
            {'path': 'a.cpp', 'start_line': 30, 'end_line': 32, 'relevance': 2}]}

    def test_multiple_chunks_and_spans(self):
        candidates = [dict(rank=i, path='a.cpp', start_line=start, end_line=start, commit='head')
                      for i, start in enumerate([10, 11, 30], 1)]
        result = score_question(self.question, candidates, 'head')
        self.assertEqual(result['precision_at_5'], 0.6)
        self.assertEqual(result['recall_at_5'], 1.0)
        self.assertEqual(result['reciprocal_rank'], 1.0)

    @patch('run_benchmark.file_blob')
    def test_earlier_commit_requires_identical_file_content(self, blob):
        candidate = {'rank': 2, 'path': 'a.cpp', 'start_line': 10, 'end_line': 10, 'commit': 'old'}
        blob.side_effect = lambda repo, commit, path: {'head': 'same', 'old': 'same'}[commit]
        self.assertEqual(score_question(self.question, [candidate.copy()], 'head', Path('.'))['reciprocal_rank'], 0.5)
        blob.side_effect = lambda repo, commit, path: {'head': 'new', 'old': 'old'}[commit]
        self.assertEqual(score_question(self.question, [candidate.copy()], 'head', Path('.'))['reciprocal_rank'], 0.0)

    def test_only_first_five_are_scored(self):
        candidates = [dict(rank=i, path='other.cpp', start_line=1, end_line=1, commit='head') for i in range(1, 6)]
        candidates.append(dict(rank=6, path='a.cpp', start_line=10, end_line=10, commit='head'))
        self.assertEqual(score_question(self.question, candidates, 'head')['reciprocal_rank'], 0.0)

    def test_fallback_detection_ignores_source_snippets(self):
        self.assertTrue(reranker_failed('Reranker assessing 10 candidates...\n1. fallback\n'))
        self.assertFalse(reranker_failed('Reranker assessing 10 candidates...\nReranker accepted 0/10 candidates as relevant.\n'))
        self.assertFalse(reranker_failed('    "Warning: could not reach the reranker at example"\n'))

if __name__ == '__main__':
    unittest.main()
