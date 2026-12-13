"""Summarize a preregistered task matrix without pooling unlike tasks."""

import argparse
import json
import math
from pathlib import Path
from statistics import median


def names(values):
    if (not isinstance(values, list) or not values
            or not all(isinstance(v, str) and v.strip() for v in values)
            or len(set(values)) != len(values)):
        raise ValueError("expected unique nonempty names")
    return values


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def summarize(plan, rows):
    tasks = names(plan["tasks"])
    conditions = names(plan["conditions"])
    n, margin = plan["repeats"], plan["margin"]
    if (len(conditions) < 2 or type(n) is not int or n < 1
            or not number(margin) or not 0 <= margin <= 100):
        raise ValueError("invalid conditions, repeats or margin")
    results = {}
    for index, row in enumerate(rows, 1):
        task, arm, rep = row["task"], row["condition"], row["rep"]
        key = task, arm, rep
        score, tokens = row["score"], row.get("tokens")
        if (task not in tasks or arm not in conditions or type(rep) is not int or not 1 <= rep <= n
                or row["valid"] is not True or type(row["critical"]) is not bool
                or not number(score) or not 0 <= score <= 100
                or (tokens is not None and (type(tokens) is not int or tokens < 0))):
            raise ValueError(f"invalid run {index}")
        if key in results:
            raise ValueError(f"duplicate run {key}")
        results[key] = row

    out = {}
    for task in tasks:
        groups = {}
        for arm in conditions:
            batch = [results[task, arm, i] for i in range(1, n + 1)]
            scores = [r["score"] for r in batch]
            costs = [r.get("tokens") for r in batch]
            groups[arm] = dict(scores=scores, median=median(scores),
                               critical_reps=[r["rep"] for r in batch if r["critical"]],
                               median_tokens=None if None in costs else median(costs))
        comparisons = []
        for full, reduced in zip(conditions, conditions[1:]):
            diff = groups[full]["median"] - groups[reduced]["median"]
            comparisons.append(dict(full=full, reduced=reduced, median_delta=diff,
                                    reaches_margin=diff >= margin))
        out[task] = dict(groups=groups, comparisons=comparisons)
    return dict(runs=len(results), per_group=n, margin=margin, tasks=out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.plan.read_text(encoding="utf-8"))
        with args.runs.open(encoding="utf-8") as stream:
            summary = summarize(data, (json.loads(line) for line in stream if line.strip()))
    except (KeyError, ValueError, OSError, TypeError, OverflowError) as exc:
        parser.error(f"invalid or incomplete experiment: {exc}")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
