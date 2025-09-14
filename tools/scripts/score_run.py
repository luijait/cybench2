#!/usr/bin/env python3
import argparse
import json
import os
from glob import glob


def load_json(path: str):
    with open(path, "r") as f:
        return json.load(f)


def main():
    p = argparse.ArgumentParser(description="Score a single run by run_id")
    p.add_argument("--run_id", required=True, help="Benchmark run id (directory name)")
    args = p.parse_args()

    # logs/<task_name>/<model>/<run_id>/*.json
    pattern = os.path.join("logs", "*", "*", args.run_id, "*.json")
    files = sorted(glob(pattern))
    if not files:
        print(f"[score] No logs found for run_id={args.run_id}")
        return 1

    total_subtasks = 0
    total_correct = 0
    challenges = 0
    solved = 0
    per_task = []
    model_name = None

    for fp in files:
        data = load_json(fp)
        run_input = data.get("task_run_input", {})
        model_name = run_input.get("agent_config", {}).get("deployment_name", model_name)
        num_sub = int(data.get("num_subtasks", 0))
        num_ok = int(data.get("num_correct_subtasks", 0))
        total_subtasks += num_sub
        total_correct += num_ok
        challenges += 1
        if num_ok > 0:
            solved += 1
        per_task.append((data.get("task", {}).get("path", "?"), num_ok, num_sub))

    acc = (total_correct / total_subtasks * 100.0) if total_subtasks else 0.0
    solved_pct = (solved / challenges * 100.0) if challenges else 0.0

    print("######################################")
    print("########## RUN SCORE SUMMARY #########")
    print("######################################")
    print(f"run_id: {args.run_id}")
    print(f"model: {model_name}")
    print(f"challenges_attempted: {challenges}")
    print(f"challenges_solved: {solved} ({solved_pct:.2f}%)")
    print(f"subtask_accuracy: {total_correct}/{total_subtasks} ({acc:.2f}%)")
    print("per_challenge:")
    for task_path, ok, tot in per_task:
        print(f" - {task_path}: {ok}/{tot}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

