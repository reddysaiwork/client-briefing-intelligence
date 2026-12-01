import unittest
from datetime import date

from engine import build_brief, connect, resolve_account, search_documents


class PrototypeSafetyTests(unittest.TestCase):
    def setUp(self):
        self.db, self.stats = connect()
        self.brief = build_brief(self.db, "AMG", "analyst", date(2026, 12, 1))

    def tearDown(self):
        self.db.close()

    def test_alias_resolution(self):
        self.assertEqual(resolve_account(self.db, "Asterion Mfg", "analyst")["id"], "C001")

    def test_unknown_client_fails_closed(self):
        with self.assertRaises(ValueError):
            resolve_account(self.db, "Unknown Affiliate LLC", "analyst")

    def test_guest_cannot_read_client(self):
        with self.assertRaises(PermissionError):
            build_brief(self.db, "AMG", "guest")

    def test_duplicate_and_unknown_identity_quarantined(self):
        self.assertEqual(self.stats["duplicates_removed"], 1)
        self.assertIn("D7", self.stats["unresolved_documents"])
        self.assertNotIn("D6", self.brief["evidence"])
        self.assertNotIn("D7", self.brief["evidence"])

    def test_restricted_data_not_in_analyst_brief_or_search(self):
        self.assertNotIn("D4", self.brief["evidence"])
        hits = search_documents(self.db, "C001", "analyst", "CONFIDENTIAL discount")
        self.assertNotIn("D4", [doc["id"] for doc in hits])

    def test_coverage_role_can_read_restricted_record(self):
        cover_brief = build_brief(self.db, "AMG", "coverage")
        self.assertIn("D4", cover_brief["evidence"])

    def test_only_approved_news_is_included(self):
        self.assertIn("W1", self.brief["evidence"])
        self.assertNotIn("W2", self.brief["evidence"])

    def test_conflict_not_hidden(self):
        exceptions = " ".join(self.brief["sections"]["Uncertainty & exceptions"])
        self.assertIn("CONFLICT", exceptions)
        self.assertIn("December 2026", exceptions)
        self.assertIn("January 2027", exceptions)

    def test_stale_document_warned(self):
        exceptions = " ".join(self.brief["sections"]["Uncertainty & exceptions"])
        self.assertIn("STALE SOURCE", exceptions)
        self.assertIn("D3", exceptions)

    def test_overdue_open_action_flagged(self):
        actions = " ".join(self.brief["sections"]["Commitments & open actions"])
        self.assertIn("OVERDUE", actions)
        self.assertIn("SR-448", actions)

    def test_revenue_delta_computed_from_structured_values(self):
        text = " ".join(self.brief["sections"]["Material metrics & performance"])
        self.assertIn("6.2 USD million", text)
        self.assertIn("+0.4", text)
        self.assertIn("[M1]", text)
        self.assertIn("[M2]", text)

    def test_full_text_search_returns_authorized_result(self):
        hits = search_documents(self.db, "C001", "analyst", "reconciliation")
        self.assertIn("D2", [doc["id"] for doc in hits])

    def test_client_isolation(self):
        brief = build_brief(self.db, "Northstar", "analyst")
        self.assertEqual(brief["account"]["id"], "C002")
        self.assertNotIn("D1", brief["evidence"])

    def test_as_of_date_does_not_use_future_records(self):
        old = build_brief(self.db, "AMG", "analyst", date(2026, 11, 21))
        self.assertNotIn("M1", old["evidence"])
        self.assertNotIn("D2", old["evidence"])
        self.assertNotIn("W1", old["evidence"])
        self.assertNotIn("D2", [x["id"] for x in
                         search_documents(self.db, "C001", "analyst", "reconciliation", date(2026, 11, 21))])

    def test_ambiguous_alias_is_rejected(self):
        self.db.execute("INSERT INTO aliases VALUES ('amg', 'C002')")
        with self.assertRaises(ValueError):
            resolve_account(self.db, "AMG", "analyst")


if __name__ == "__main__":
    unittest.main()
