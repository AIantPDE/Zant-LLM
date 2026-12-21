# ZANT v6.92 · CPU policy workbench

[中文使用说明](README_CN.md)

Explore how evidence, conflicting reports and limited investigation budgets change a decision. This research snapshot runs on localhost with Python 3.10+ and the standard library. The interface and examples are in Chinese. All examples are synthetic. The package has no model runtime, remote provider, training code or production authorization.

## Run

From this directory on Windows, run `RUN.cmd` for verification and `START.cmd` for the browser interface. The scripts prefer a per-user Python 3.10 install and fall back to the Windows Python launcher. On other platforms use the following commands.

```sh
python3 -I -B -S -X utf8 check.py
python3 -I -B -S -X utf8 main.py
```

Open the printed loopback URL if needed. Keep it private. Use synthetic inputs only. Save the JSON replay before closing the page. Stop the local server with Ctrl+C. Run `python3 -I -B -S policy_test.py POLICY_SAMPLE.json` to verify the bundled policy history. Replace the filename with a downloaded policy replay to verify your own run.

## Reproduce the decision example

Select the first case and click **一键连续演示**. Two reports disagree, one lookup fails and an independent check supports later-period review. Withdrawal removes that common optimum. The budget stays exhausted. With one permitted failed lookup and one erroneous source, the initial guaranteed cost for a common optimum is 12. The same budget does not guarantee a unique explanation.

The continuous solver eliminates write-offs using each period's balance equation, enumerates rational vertices and keeps a union of feasible regions. Each threshold splits the region into two closed halves. Equality permits both responses. A copied report consumes the same source root. A failed lookup consumes its root and fee. The planner evaluates the worst feasible branch, including failure, under three separate objectives.

* Minimize future fees plus terminal maximum regret within budget. Stopping wins ties.
* Minimize worst-case fees to guarantee a common optimal action.
* Minimize worst-case fees to guarantee one explanation covering the entire feasible set with all alternatives excluded.

The last two objectives check affordability after optimization. Costs and regret share an illustrative scale. No probability or real-world source independence is inferred. The policy engine accepts 2–4 periods, up to four new source roots, and up to two errors and failures each. Root labels and initial constraints are user declarations. Results depend on the listed hypotheses, costs and admissible reports.

## Modules and checks

| Module | Purpose | Verification |
|---|---|---|
| policy.py | Adaptive multi-period planning | policy_test.py |
| cross.py | Exact balance regions and single-step probes | cross_test.py |
| economy.py | Two-variable bounds, conflicts and counterexamples | econ_test.py |
| frontier.py | Finite multi-valued hypotheses and reversals | validate_multi.py |
| lab.py | Binary reports and withdrawal | audit.py, dynamic_test.py |

Each view uses its own replay format. Replay verifies calculation and ancestry where applicable, without authenticating the author. The manifest hashes distributed text files with CRLF normalized to LF, excluding the manifest itself. It is a consistency check for this snapshot. The regression suite includes independent enumeration on bounded examples and local HTTP checks. It does not certify model capability, real economic mechanisms or browser rendering.
