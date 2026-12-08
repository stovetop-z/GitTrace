#!/usr/bin/env python3
"""Compare original and Gemma-rewritten questions on frozen working trees."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from run_benchmark import aggregate, load_questions, score_question

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {"gittrace": "55aa19664c71ab3f481ad680e4e4a0d255b9c7a6",
            "llama_cpp": "36724776ba535fea35412a51b8441287c8c31725"}
MODEL = "hf.co/axteam/gemma-4-E2B-it-GGUF:Q4_K_M"
RESULT = re.compile(r"^\s*(\d+)\.\s+(.+):(\d+)-(\d+)\s+.*?\bcommit=(WORKTREE)\b", re.MULTILINE)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(repo_name, repo, output, binary, embedding_model):
    questions = [q for q in load_questions() if q["repo"] == repo_name]
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if head != EXPECTED[repo_name]:
        raise SystemExit(f"Unexpected {repo_name} snapshot: {head}")
    status = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all"], text=True)
    if status.strip():
        raise SystemExit(f"Snapshot has uncommitted or untracked files:\n{status}")
    output.mkdir(parents=True, exist_ok=False)
    print(f"Testing {len(questions)} {repo_name} questions on {head}", flush=True)
    metadata = {"repo": repo_name, "snapshot": head, "scope": "current", "retrieval_mode": "hybrid",
                "top_k": 5, "query_format": "raw", "query_expansion": False, "reranker": False,
                "gemma_model": MODEL, "gemma_endpoint": "http://127.0.0.1:11434/api/chat",
                "embedding_model": str(embedding_model), "embedding_sha256": sha256(embedding_model),
                "binary": str(binary), "binary_sha256": sha256(binary),
                "questions_sha256": sha256(ROOT / "evaluation/benchmark/frozen-v1/questions.jsonl"),
                "source_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()}
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    runs = {}
    for treatment in ("original", "gemma"):
        cmd = [str(binary), "--repo", str(repo), "--scope", "current", "--retrieval-mode", "hybrid",
               "--query-format", "raw", "--top-k", "5", "--no-laya", "--no-interactive",
               "--embedding-model", str(embedding_model), "--profile", str(output / (treatment + "-profile.json"))]
        if treatment == "gemma":
            cmd += ["--gemma-query", "--gemma-model", MODEL]
        for q in questions:
            cmd += ["--query", q["question"]]
        (output / (treatment + "-command.json")).write_text(json.dumps(cmd, indent=2) + "\n")
        print(f"Running {repo_name}/{treatment}", flush=True)
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
        parts = []
        with (output / (treatment + ".log")).open("w") as log:
            for line in proc.stdout:
                log.write(line)
                log.flush()
                parts.append(line)
                if line.startswith("Query: "):
                    print("  " + line.strip(), flush=True)
        code = proc.wait()
        if code:
            raise SystemExit(f"{treatment} failed ({code}); see log")
        stdout = "".join(parts)
        headings = list(re.finditer(r"^Query: (.*)$", stdout, re.MULTILINE))
        if len(headings) != len(questions):
            raise SystemExit(f"Expected {len(questions)} queries in {treatment}, found {len(headings)}")
        rows = []
        for idx, (q, heading) in enumerate(zip(questions, headings)):
            if heading.group(1) != q["question"]:
                raise SystemExit(f"Unexpected question order in {treatment}")
            section = stdout[heading.end():headings[idx + 1].start() if idx + 1 < len(headings) else len(stdout)]
            matches = [{"rank": int(m[1]), "path": m[2], "start_line": int(m[3]),
                        "end_line": int(m[4]), "commit": m[5]} for m in RESULT.finditer(section)]
            if [m["rank"] for m in matches] != list(range(1, len(matches) + 1)) or len(matches) > 5:
                raise SystemExit(f"Invalid results for {q['id']}/{treatment}")
            sketch = None
            if treatment == "gemma":
                found = re.search(r"^Generated search query:\n(.*?)(?=\n\s*1\. |\nNo matching chunks found\.|\nEmbedding backend:|\Z)", section, re.MULTILINE | re.DOTALL)
                if not found or "Warning: Gemma query transformation failed" in section:
                    raise SystemExit(f"Gemma failed for {q['id']}; fallback cannot be counted as a Gemma run")
                sketch = found.group(1).strip()
            row = score_question(q, matches, "WORKTREE")
            row["question"] = q["question"]
            row["generated_query"] = sketch
            rows.append(row)
        runs[treatment] = {"aggregate": aggregate(rows), "questions": rows}
    data = {"metadata": metadata, "runs": runs}
    (output / "metrics.json").write_text(json.dumps(data, indent=2) + "\n")
    with (output / "per-question.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "condition", "precision_at_5", "recall_at_5", "rr_at_5", "first_relevant_rank", "generated_query"])
        for condition, result in runs.items():
            for row in result["questions"]:
                writer.writerow([row["question_id"], condition, row["precision_at_5"], row["recall_at_5"], row["reciprocal_rank"], row["first_relevant_rank"], row["generated_query"]])
    print(json.dumps({key: value["aggregate"] for key, value in runs.items()}, indent=2), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo-name", choices=EXPECTED, required=True)
    p.add_argument("--snapshot", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--binary", type=Path, default=ROOT / "build-release/GitTrace")
    p.add_argument("--embedding-model", type=Path, default=ROOT / "GitTrace/chunkdb/embedder/jina-embeddings-v2-base-code-Q4_K_M.gguf")
    args = p.parse_args()
    run(args.repo_name, args.snapshot.resolve(), args.output.resolve(), args.binary.resolve(), args.embedding_model.resolve())


if __name__ == "__main__":
    main()
