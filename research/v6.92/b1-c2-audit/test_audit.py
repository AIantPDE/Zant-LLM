import unittest
from audit import audit, AuditError

class AuditTests(unittest.TestCase):
    def test_shared_upstream_and_alias_are_not_independent(self):
        p={"budget_total":5,"question_cap":2,"records":[
            {"record_id":"1","event_type":"report","source_id":"A","upstream_ids":["ROOT"]},
            {"record_id":"2","event_type":"report","source_id":"B","upstream_ids":["ROOT"]},
            {"record_id":"3","event_type":"withdrawal","source_id":"C","alias_of":"A"}
        ]}
        r=audit(p)
        self.assertEqual(len(r["dependency_groups"]),1)
        self.assertEqual(r["dependency_groups"][0]["independence_status"],"DEPENDENT_OR_SHARED_UPSTREAM")

    def test_withdrawal_refusal_false_positive_do_not_become_facts(self):
        p={"budget_total":10,"question_cap":3,"records":[
            {"record_id":"w","event_type":"withdrawal"},
            {"record_id":"r","event_type":"refusal"},
            {"record_id":"f","event_type":"false_positive"},
            {"record_id":"p","event_type":"report"}
        ]}
        states={x["record_id"]:x["epistemic_review"] for x in audit(p)["records"]}
        self.assertEqual(states,{"w":"WITHDRAWN","r":"REFUSED","f":"DISPUTED","p":"REVIEW_REQUIRED"})
        self.assertFalse(any(v=="FACT_ESTABLISHED" for v in states.values()))

    def test_budget_and_question_caps_are_separate(self):
        p={"budget_total":3,"question_cap":1,"records":[
            {"record_id":"q1","event_type":"query","cost":2,"question_count":1},
            {"record_id":"q2","event_type":"query","cost":2,"question_count":1}
        ]}
        r=audit(p)
        self.assertEqual(r["budget_review"]["status"],"OVER_BUDGET")
        self.assertEqual(r["question_review"]["status"],"QUESTION_CAP_EXCEEDED")
        self.assertEqual(r["overall_disposition"],"STRUCTURAL_LEDGER_REQUIRES_REVIEW")

    def test_duplicate_ids_rejected(self):
        p={"budget_total":0,"question_cap":0,"records":[
            {"record_id":"x","event_type":"stop"},
            {"record_id":"x","event_type":"stop"}
        ]}
        with self.assertRaises(AuditError):
            audit(p)

if __name__ == "__main__":
    unittest.main()
