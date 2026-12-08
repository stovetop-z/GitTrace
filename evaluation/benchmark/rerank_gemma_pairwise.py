#!/usr/bin/env python3
"""Rerank complete saved candidate pools using order-swapped Gemma comparisons."""
import argparse
import collections
import copy
import csv
import hashlib
import itertools
import json
import sys
from pathlib import Path

from run_benchmark import aggregate, load_questions, score_question
from test_gemma_pairwise import (DEFAULT_MODEL, DEFAULT_RESULTS, DEFAULT_URL,
                                compare, load_saved_candidates, make_request, write_json)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PRIOR = ROOT / "evaluation/benchmark/results/gemma-pairwise-gittrace-v1"


def pair_key(question_id, left, right):
    return (question_id, left["rank"], right["rank"])


def validated_prior(prior_dir, source_metadata, model, url):
    if not prior_dir:
        return {}
    settings = json.loads((prior_dir / "settings.json").read_text())
    if settings["model"] != model or settings["endpoint"] != url or settings["source_metadata"] != source_metadata:
        raise ValueError("Prior comparison settings or source differ from this run")
    result = {}
    for line in (prior_dir / "comparisons.jsonl").read_text().splitlines():
        record = json.loads(line)
        key = pair_key(record["question_id"], record["left"], record["right"])
        if key in result: raise ValueError(f"Duplicate prior pair: {key}")
        result[key] = record
    return result


def reuse_if_matching(record, question, left, right, model):
    if not record: return None
    if record["query"] != question["query"] or record["left"] != left or record["right"] != right:
        raise ValueError(f"Prior pair differs from current source for {question['id']}")
    if (record["forward"]["request"] != make_request(question["query"], left["code"], right["code"], model) or
            record["reverse"]["request"] != make_request(question["query"], right["code"], left["code"], model)):
        raise ValueError(f"Prior request configuration differs for {question['id']}")
    if record["outcome"] == "error": return None
    return {k: record[k] for k in ("forward", "reverse", "outcome")}


def rank_candidates(candidates, records):
    """One win per consistent preference; ties/disagreements share one point."""
    scores = {c["rank"]: 0.0 for c in candidates}
    expected = {tuple(pair) for pair in itertools.combinations(scores, 2)}
    observed = set()
    for record in records:
        left, right = record["left"]["rank"], record["right"]["rank"]
        key = (left, right)
        if key not in expected or key in observed:
            raise ValueError(f"Unexpected or duplicate pair {key}")
        observed.add(key)
        outcome = record["outcome"]
        if outcome == "left": scores[left] += 1
        elif outcome == "right": scores[right] += 1
        elif outcome in ("tie", "inconsistent"):
            scores[left] += 0.5
            scores[right] += 0.5
        else:
            raise ValueError(f"Failed or unknown pair outcome: {outcome}")
    if observed != expected:
        raise ValueError(f"Incomplete comparisons: {len(observed)}/{len(expected)}")
    ordered = sorted(candidates, key=lambda candidate: (-scores[candidate["rank"]], candidate["rank"]))
    return [{**candidate, "original_rank": candidate["rank"], "rank": index,
             "pairwise_score": scores[candidate["rank"]]}
            for index, candidate in enumerate(ordered, 1)]


def score_runs(questions, records):
    qrels = {q["id"]: q for q in load_questions()}
    original, reranked = [], []
    by_question = collections.defaultdict(list)
    for record in records: by_question[record["question_id"]].append(record)
    for question in questions:
        candidates = question["candidates"]
        ranked = rank_candidates(candidates, by_question[question["id"]])
        original.append(score_question(qrels[question["id"]], copy.deepcopy(candidates), "WORKTREE"))
        reranked.append(score_question(qrels[question["id"]], copy.deepcopy(ranked), "WORKTREE"))
    return {"original": {"aggregate": aggregate(original), "questions": original},
            "pairwise": {"aggregate": aggregate(reranked), "questions": reranked}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    p.add_argument("--prior", type=Path, default=DEFAULT_PRIOR,
                   help="Reuse matching previous pair decisions; pass --no-prior for fresh comparisons")
    p.add_argument("--no-prior", action="store_true")
    p.add_argument("--output", type=Path, required=True, help="New directory for outputs")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--url", default=DEFAULT_URL)
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--retries", type=int, default=1, help="Additional attempts for failed pairs")
    args = p.parse_args()
    if args.timeout <= 0 or args.retries < 0: p.error("timeout must be positive and retries nonnegative")
    try:
        metadata, questions = load_saved_candidates(args.results_dir)
        qrels_path = ROOT / "evaluation/benchmark/frozen-v1/questions.jsonl"
        if hashlib.sha256(qrels_path.read_bytes()).hexdigest() != metadata["questions_sha256"]:
            raise ValueError("Frozen question labels differ from the saved retrieval run")
        prior = validated_prior(None if args.no_prior else args.prior, metadata, args.model, args.url)
        pairs = [(question, left, right) for question in questions
                 for left, right in itertools.combinations(question["candidates"], 2)]
        if not pairs: raise ValueError("No pairs found")
        args.output.mkdir(parents=True, exist_ok=False)
        write_json(args.output / "settings.json", {"source": str(args.results_dir), "source_metadata": metadata,
                   "prior": str(args.prior) if not args.no_prior else None, "model": args.model,
                   "endpoint": args.url, "requests_per_pair": 2, "retries": args.retries,
                   "ranking": "one point per consistent win; ties and order disagreements award half a point each; original rank breaks equal scores",
                   "pairs": len(pairs), "questions": len(questions)})
        records = []
        with (args.output / "comparisons.jsonl").open("w") as stream:
            for index, (question, left, right) in enumerate(pairs, 1):
                old = reuse_if_matching(prior.get(pair_key(question["id"], left, right)), question, left, right, args.model)
                attempts = []
                if old:
                    result, source = old, "reused"
                else:
                    source = "new"
                    for _ in range(args.retries + 1):
                        result = compare(question["query"], left["code"], right["code"], args.model, args.url, args.timeout)
                        attempts.append(result)
                        if result["outcome"] != "error": break
                record = {"question_id": question["id"], "query": question["query"], "left": left, "right": right,
                          "source": source, **result, "attempts": attempts}
                records.append(record)
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                stream.flush()
                print(f"[{index}/{len(pairs)}] {question['id']} {left['rank']} vs {right['rank']}: {result['outcome']} ({source})", flush=True)
        failures = [r for r in records if r["outcome"] == "error"]
        if failures:
            raise ValueError(f"{len(failures)} failed comparisons; saved records but cannot score an incomplete tournament")
        runs = score_runs(questions, records)
        summary = {"settings": json.loads((args.output / "settings.json").read_text()),
                   "outcomes": dict(collections.Counter(r["outcome"] for r in records)),
                   "reused_pairs": sum(r["source"] == "reused" for r in records),
                   "new_pairs": sum(r["source"] == "new" for r in records), "runs": runs}
        write_json(args.output / "metrics.json", summary)
        with (args.output / "per-question.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "baseline_p5", "pairwise_p5", "baseline_recall5", "pairwise_recall5",
                             "baseline_rr", "pairwise_rr", "baseline_first_rank", "pairwise_first_rank", "new_order_original_ranks"])
            for a, b in zip(runs["original"]["questions"], runs["pairwise"]["questions"]):
                writer.writerow([a["question_id"], a["precision_at_5"], b["precision_at_5"], a["recall_at_5"], b["recall_at_5"],
                                 a["reciprocal_rank"], b["reciprocal_rank"], a["first_relevant_rank"], b["first_relevant_rank"],
                                 " ".join(str(c["original_rank"]) for c in b["retrieved"])])
        print(json.dumps({key: value["aggregate"] for key, value in runs.items()}, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
