#!/usr/bin/env python3
"""CPU reference + optional PyTorch CUDA batch cost/regret kernel."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import platform
import sys
import time
from typing import Any

def validate(costs, chosen_actions, budgets):
    if not isinstance(costs, list) or not costs:
        raise ValueError("costs must be a non-empty 2D list")
    width = None
    for i, row in enumerate(costs):
        if not isinstance(row, list) or not row:
            raise ValueError(f"costs[{i}] must be a non-empty list")
        width = width or len(row)
        if len(row) != width:
            raise ValueError("costs must be rectangular")
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError("cost values must be finite non-negative numbers")
    n, m = len(costs), width
    if not isinstance(chosen_actions, list) or len(chosen_actions) != n:
        raise ValueError("chosen_actions length must equal scenario count")
    if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 or x >= m for x in chosen_actions):
        raise ValueError("chosen action index out of range")
    if not isinstance(budgets, list) or len(budgets) != n:
        raise ValueError("budgets length must equal scenario count")
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 for x in budgets):
        raise ValueError("budgets must be finite non-negative numbers")
    return n, m

def cpu_compute(costs, chosen_actions, budgets):
    validate(costs, chosen_actions, budgets)
    selected, minimum, regret, within = [], [], [], []
    for row, action, budget in zip(costs, chosen_actions, budgets):
        chosen = float(row[action])
        best = float(min(row))
        selected.append(chosen)
        minimum.append(best)
        regret.append(chosen - best)
        within.append(chosen <= float(budget))
    return {
        "selected_cost": selected,
        "minimum_cost": minimum,
        "regret": regret,
        "within_budget": within,
        "backend": "cpu"
    }

def cuda_compute(costs, chosen_actions, budgets):
    try:
        import torch
    except Exception as exc:
        raise RuntimeError(f"CUDA_BACKEND_IMPORT_FAILED: {exc}") from exc
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA_UNAVAILABLE")
    validate(costs, chosen_actions, budgets)
    device = torch.device("cuda")
    matrix = torch.tensor(costs, dtype=torch.float64, device=device)
    actions = torch.tensor(chosen_actions, dtype=torch.int64, device=device)
    budget_tensor = torch.tensor(budgets, dtype=torch.float64, device=device)
    rows = torch.arange(matrix.shape[0], device=device)
    selected = matrix[rows, actions]
    minimum = torch.min(matrix, dim=1).values
    regret = selected - minimum
    within = selected <= budget_tensor
    torch.cuda.synchronize()
    return {
        "selected_cost": selected.cpu().tolist(),
        "minimum_cost": minimum.cpu().tolist(),
        "regret": regret.cpu().tolist(),
        "within_budget": within.cpu().tolist(),
        "backend": "cuda",
        "device_name": torch.cuda.get_device_name(0),
        "torch_version": torch.__version__,
        "cuda_runtime": torch.version.cuda,
        "peak_memory_bytes": int(torch.cuda.max_memory_allocated(0))
    }

def compare(cpu, accelerated, atol=1e-9, rtol=1e-9):
    mismatches = []
    for key in ("selected_cost", "minimum_cost", "regret"):
        left, right = cpu[key], accelerated[key]
        if len(left) != len(right):
            mismatches.append(key + ":length")
            continue
        for i, (a, b) in enumerate(zip(left, right)):
            if not math.isclose(a, b, abs_tol=atol, rel_tol=rtol):
                mismatches.append(f"{key}[{i}]")
    if cpu["within_budget"] != accelerated["within_budget"]:
        mismatches.append("within_budget")
    return {"match": not mismatches, "mismatches": mismatches, "atol": atol, "rtol": rtol}

def synthetic_input(scenarios, actions):
    # Deterministic integer-valued matrix; no random seed or external dataset.
    costs = [[float(((i * 17 + j * 29 + (i % 11) * (j % 7)) % 997) + 1) for j in range(actions)] for i in range(scenarios)]
    chosen = [(i * 13 + 7) % actions for i in range(scenarios)]
    budgets = [float(250 + (i * 19) % 600) for i in range(scenarios)]
    return costs, chosen, budgets

def digest(result):
    payload = {k: result[k] for k in ("selected_cost", "minimum_cost", "regret", "within_budget")}
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=("cpu", "cuda", "auto"), default="auto")
    ap.add_argument("--scenarios", type=int, default=4096)
    ap.add_argument("--actions", type=int, default=32)
    ap.add_argument("--verify-parity", action="store_true")
    args = ap.parse_args()
    if args.scenarios <= 0 or args.actions <= 0:
        ap.error("scenarios and actions must be positive")
    costs, chosen, budgets = synthetic_input(args.scenarios, args.actions)
    start = time.perf_counter()
    cpu = cpu_compute(costs, chosen, budgets)
    cpu_seconds = time.perf_counter() - start
    result: dict[str, Any] = {
        "python": sys.version,
        "platform": platform.platform(),
        "scenario_count": args.scenarios,
        "action_count": args.actions,
        "cpu_seconds": cpu_seconds,
        "cpu_sha256": digest(cpu),
    }
    if args.backend == "cpu":
        result.update({"selected_backend": "cpu", "output_sha256": digest(cpu)})
        print(json.dumps(result, indent=2))
        return 0
    try:
        start = time.perf_counter()
        accelerated = cuda_compute(costs, chosen, budgets)
        gpu_seconds = time.perf_counter() - start
        parity = compare(cpu, accelerated)
        result.update({
            "selected_backend": "cuda",
            "gpu_seconds": gpu_seconds,
            "gpu_device": accelerated["device_name"],
            "torch_version": accelerated["torch_version"],
            "cuda_runtime": accelerated["cuda_runtime"],
            "gpu_peak_memory_bytes": accelerated["peak_memory_bytes"],
            "gpu_sha256": digest(accelerated),
            "parity": parity
        })
        if not parity["match"]:
            result["disposition"] = "CPU_GPU_PARITY_FAIL"
            print(json.dumps(result, indent=2))
            return 3
        result["disposition"] = "CPU_GPU_PARITY_PASS"
        print(json.dumps(result, indent=2))
        return 0
    except RuntimeError as exc:
        result["cuda_status"] = str(exc)
        if args.backend == "cuda":
            result["disposition"] = "CUDA_REQUIRED_BUT_UNAVAILABLE"
            print(json.dumps(result, indent=2))
            return 2
        result["selected_backend"] = "cpu_fallback"
        result["disposition"] = "CUDA_UNAVAILABLE_CPU_BASELINE_ONLY"
        result["output_sha256"] = digest(cpu)
        print(json.dumps(result, indent=2))
        return 0

if __name__ == "__main__":
    raise SystemExit(main())
