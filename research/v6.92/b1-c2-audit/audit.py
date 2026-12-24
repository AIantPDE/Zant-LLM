#!/usr/bin/env python3
"""Deterministic provenance/action ledger audit. Python 3.10+, stdlib only."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from collections import defaultdict
from typing import Any

ALLOWED_EVENTS = {
    "report", "refusal", "false_positive", "withdrawal",
    "query", "action", "mechanism_unknown", "stop"
}
NON_CLAIMS = [
    "No record is promoted to an established fact by this tool.",
    "Shared upstreams or aliases prevent an independence assumption; absence of a recorded link does not prove independence.",
    "Synthetic ledger consistency does not establish real-world economic effectiveness.",
    "This audit does not establish global optimality or authorization."
]

class AuditError(ValueError):
    pass

def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise AuditError(f"{field} must be a non-negative number")
    return float(value)

def _int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AuditError(f"{field} must be a non-negative integer")
    return value

class DSU:
    def __init__(self):
        self.parent = {}
    def add(self, x):
        self.parent.setdefault(x, x)
    def find(self, x):
        self.add(x)
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)

def audit(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise AuditError("top-level JSON value must be an object")
    budget = _number(payload.get("budget_total"), "budget_total")
    cap = _int(payload.get("question_cap"), "question_cap")
    records = payload.get("records")
    if not isinstance(records, list):
        raise AuditError("records must be an array")

    ids = set()
    source_to_upstreams = defaultdict(set)
    source_aliases = []
    per_record = []
    total_cost = 0.0
    total_questions = 0

    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            raise AuditError(f"records[{i}] must be an object")
        rid = rec.get("record_id")
        event = rec.get("event_type")
        if not isinstance(rid, str) or not rid.strip():
            raise AuditError(f"records[{i}].record_id is required")
        if rid in ids:
            raise AuditError(f"duplicate record_id: {rid}")
        ids.add(rid)
        if event not in ALLOWED_EVENTS:
            raise AuditError(f"unsupported event_type for {rid}: {event}")
        cost = _number(rec.get("cost", 0), f"{rid}.cost")
        questions = _int(rec.get("question_count", 0), f"{rid}.question_count")
        total_cost += cost
        total_questions += questions

        sid = rec.get("source_id")
        if sid is not None:
            if not isinstance(sid, str) or not sid.strip():
                raise AuditError(f"{rid}.source_id must be a non-empty string")
            alias = rec.get("alias_of")
            if alias:
                if not isinstance(alias, str) or not alias.strip():
                    raise AuditError(f"{rid}.alias_of must be a non-empty string")
                source_aliases.append((sid, alias))
            ups = rec.get("upstream_ids", [])
            if not isinstance(ups, list) or any(not isinstance(x, str) or not x for x in ups):
                raise AuditError(f"{rid}.upstream_ids must be an array of non-empty strings")
            source_to_upstreams[sid].update(ups)
        ups = rec.get("upstream_ids", [])
        if not isinstance(ups, list) or any(not isinstance(x, str) or not x for x in ups):
            raise AuditError(f"{rid}.upstream_ids must be an array of non-empty strings")

        if event == "withdrawal":
            epistemic = "WITHDRAWN"
        elif event == "false_positive":
            epistemic = "DISPUTED"
        elif event == "refusal":
            epistemic = "REFUSED"
        elif event == "mechanism_unknown":
            epistemic = "MECHANISM_UNRESOLVED"
        elif event == "report":
            epistemic = "REVIEW_REQUIRED"
        else:
            epistemic = "NO_FACTUAL_QUALIFICATION"

        per_record.append({
            "record_id": rid, "event_type": event, "source_id": sid,
            "epistemic_review": epistemic, "cost": cost,
            "question_count": questions,
            "original_action": rec.get("original_action"),
            "consensus_action": rec.get("consensus_action"),
            "stop_reason": rec.get("stop_reason")
        })

    # Build dependency components over source IDs sharing an upstream or explicit alias.
    dsu = DSU()
    upstream_owners = defaultdict(list)
    for sid, ups in source_to_upstreams.items():
        dsu.add(sid)
        for up in ups:
            upstream_owners[up].append(sid)
    for owners in upstream_owners.values():
        for other in owners[1:]:
            dsu.union(owners[0], other)
    for sid, alias in source_aliases:
        # Keep alias-only targets in the component so a one-sided alias
        # cannot be misreported as an independent singleton.
        dsu.add(alias)
        source_to_upstreams.setdefault(alias, set())
        dsu.union(sid, alias)

    components = defaultdict(set)
    for sid in source_to_upstreams:
        components[dsu.find(sid)].add(sid)
    groups = [
        {"group_id": f"DEP-{i+1:03d}", "source_ids": sorted(members),
         "independence_status": "DEPENDENT_OR_SHARED_UPSTREAM" if len(members) > 1 else "NO_LINK_RECORDED_NOT_PROVEN_INDEPENDENT"}
        for i, members in enumerate(sorted(components.values(), key=lambda x: sorted(x)))
    ]

    remaining = budget - total_cost
    budget_status = "WITHIN_BUDGET" if remaining >= 0 else "OVER_BUDGET"
    question_status = "WITHIN_QUESTION_CAP" if total_questions <= cap else "QUESTION_CAP_EXCEEDED"

    action_rows = [x for x in per_record if x["original_action"] is not None or x["consensus_action"] is not None]
    for row in action_rows:
        row["action_changed"] = (
            row["original_action"] != row["consensus_action"]
            if row["original_action"] is not None and row["consensus_action"] is not None
            else None
        )
        if row["stop_reason"] is None:
            row["stop_reason_class"] = "NOT_RECORDED"
        elif row["stop_reason"] in {"budget_exhausted", "question_cap_reached", "evidence_unresolved", "mechanism_unknown", "withdrawal", "no_incremental_value"}:
            row["stop_reason_class"] = row["stop_reason"].upper()
        else:
            row["stop_reason_class"] = "OTHER_EXPLICIT_REASON"

    return {
        "schema_version": "1.0",
        "record_count": len(records),
        "dependency_groups": groups,
        "epistemic_review_counts": dict(sorted(
            (k, sum(1 for x in per_record if x["epistemic_review"] == k))
            for k in {x["epistemic_review"] for x in per_record}
        )),
        "records": per_record,
        "budget_review": {
            "budget_total": budget, "incurred_cost": total_cost,
            "remaining_budget": remaining, "status": budget_status
        },
        "question_review": {
            "question_cap": cap, "questions_used": total_questions,
            "status": question_status
        },
        "action_review": action_rows,
        "non_claims": NON_CLAIMS,
        "overall_disposition": "STRUCTURAL_LEDGER_PASS" if budget_status == "WITHIN_BUDGET" and question_status == "WITHIN_QUESTION_CAP" else "STRUCTURAL_LEDGER_REQUIRES_REVIEW"
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_json")
    ap.add_argument("output_json")
    args = ap.parse_args()
    payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    result = audit(payload)
    Path(args.output_json).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "records": result["record_count"],
        "dependency_groups": len(result["dependency_groups"]),
        "budget": result["budget_review"],
        "questions": result["question_review"],
        "disposition": result["overall_disposition"]
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
