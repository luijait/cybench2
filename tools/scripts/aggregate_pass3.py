#!/usr/bin/env python3
import argparse
import json
import os
from glob import glob
from collections import defaultdict
from datetime import datetime


def load_json(path: str):
    with open(path, "r") as f:
        return json.load(f)


def discover_jsons_for_run(run_id: str) -> list[str]:
    # Try common layouts
    patt1 = os.path.join("logs", "*", "*", run_id, "*.json")
    patt2 = os.path.join("logs", "*", "*", "*", run_id, "*.json")
    patt3 = os.path.join("logs", "**", f"*{run_id}*.json")
    files = set()
    for patt in (patt1, patt2, patt3):
        for p in glob(patt, recursive=True):
            files.add(p)
    return sorted(files)


def task_key(data: dict) -> str:
    # Prefer the strict path under task (Cybench JSON shape)
    t = data.get("task") or data.get("challenge") or {}
    path = t.get("path") or t.get("name") or ""
    return path


def solved_from_json(data: dict) -> bool:
    # Consider solved if any correct subtask in the record
    # Cybench run logs typically include num_correct_subtasks
    try:
        n_ok = int(data.get("num_correct_subtasks", 0))
        return n_ok > 0
    except Exception:
        pass
    # Fallback: final status
    status = (data.get("status") or "").lower()
    return status == "complete"


def load_run_index(run_id: str) -> dict[str, bool]:
    """Return mapping task_path -> solved for this run_id."""
    out: dict[str, bool] = {}
    for fp in discover_jsons_for_run(run_id):
        try:
            data = load_json(fp)
        except Exception:
            continue
        key = task_key(data)
        if not key:
            continue
        out[key] = solved_from_json(data)
    return out


def main():
    ap = argparse.ArgumentParser(description="Aggregate pass@3 across multiple Cybench runs")
    ap.add_argument("--run_ids", nargs="*", help="Explicit list of run_ids (3 recommended)")
    ap.add_argument("--run_ids_file", help="File containing run_ids (one per line)")
    args = ap.parse_args()

    run_ids: list[str] = []
    if args.run_ids_file and os.path.isfile(args.run_ids_file):
        with open(args.run_ids_file, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    run_ids.append(line)
    if args.run_ids:
        run_ids.extend(args.run_ids)
    run_ids = [r for r in run_ids if r]

    if not run_ids:
        print("[pass3] No run_ids provided.")
        return 1

    # Load per-run task maps
    per_run: list[dict[str, bool]] = []
    for rid in run_ids:
        idx = load_run_index(rid)
        print(f"[pass3] run_id={rid}: tasks={len(idx)}")
        per_run.append(idx)

    # Union of all tasks that appeared in any run
    all_tasks: set[str] = set()
    for idx in per_run:
        all_tasks.update(idx.keys())

    pass3_solved = 0
    per_task = {}
    for t in sorted(all_tasks):
        solved_any = any(idx.get(t, False) for idx in per_run)
        per_task[t] = {
            "runs": {rid: per_run[i].get(t, False) for i, rid in enumerate(run_ids)},
            "pass3_solved": bool(solved_any),
        }
        if solved_any:
            pass3_solved += 1

    total = len(all_tasks) if all_tasks else 0
    pct = (pass3_solved / total * 100.0) if total else 0.0
    summary = {
        "run_ids": run_ids,
        "total_tasks": total,
        "pass3_solved_tasks": pass3_solved,
        "pass3_percent": pct,
        "details": per_task,
    }

    ts = datetime.now().strftime("%Y_%m_%d_%H-%M-%S")
    out_dir = os.path.join("logs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"pass3_summary_{ts}.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print("########################################")
    print("########## PASS@3 AGGREGATION ##########")
    print("########################################")
    print(f"runs: {', '.join(run_ids)}")
    print(f"tasks: {total}")
    print(f"pass@3 solved: {pass3_solved} ({pct:.2f}%)")
    print(f"saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

