import sqlite3
import unittest

if __package__:
    from . import ledger
else:
    import ledger


class LedgerCases(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE leads(id INTEGER PRIMARY KEY,name TEXT,course TEXT,status TEXT,followup TEXT)")
        db.execute("INSERT INTO leads VALUES(1,'Learner 01','Course A','enrolled',''),(2,'Student <Two>','Course B','new','2020-01-01')")
        ledger.init(db)
        db.commit()
        self.claim = dict(action="receipt", enrollment_id="1", amount="5,000.00",
                          reference="000-ABC", paid_at="2020-01-01T12:00", account="Main")
        self.bank = dict(action="verify", receipt_id="1", confirmed="yes", bank_reference="000 abc",
                         bank_amount="5000", bank_at="2020-01-01T12:01", bank_account="Main")
        self.expense = dict(action="expense", amount="1000", paid_on="2020-01-01", account="Main",
                            payee="Vendor A", category="Rent", reference="OUT-000")

    def submit(self, form, **changes):
        with self.db:
            return ledger.post(self.db, {**form, **changes})

    def check_amounts(self, paid, due, credit=0):
        r = ledger.balance(self.db, 1)
        self.assertEqual((r["paid_paise"], r["due_paise"], r["credit_paise"]), (paid, due, credit))

    def test_pilot_and_restarts(self):
        self.check_amounts(0, 1200000)
        self.submit(self.claim)
        self.check_amounts(0, 1200000)
        self.assertIn("Unverified", ledger.render(self.db))
        self.assertEqual(ledger.verified_receipts(self.db), [])
        self.submit(self.bank)
        self.check_amounts(500000, 700000)
        self.assertEqual(ledger.verified_receipts(self.db), [
            {"id": 1, "enrollment_id": 1, "amount_paise": 500000, "paid_on": "2020-01-01"}])
        self.submit(self.bank)
        self.submit(self.claim, reference="000 ABC")
        self.submit(self.expense)
        self.submit(self.expense, reference="out000")
        ledger.init(self.db)
        self.check_amounts(500000, 700000)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT SUM(amount_paise) FROM expenses").fetchone()[0], 100000)
        self.assertEqual(ledger.balance(self.db, 1), ledger.snapshot(self.db)[0])
        self.assertIsNone(ledger.balance(self.db, 2))
        self.assertIn("₹7,000", ledger.render(self.db))

    def test_verification_must_match(self):
        self.submit(self.claim)
        for invalid in (dict(confirmed="no"), dict(bank_reference="00ABC"), dict(bank_amount="4999.99"),
                        dict(bank_account="Secondary"), dict(bank_at="2019-12-31T23:59"),
                        dict(bank_at="2099-12-01T00:00"), dict(receipt_id="999")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.submit(self.bank, **invalid)
        self.check_amounts(0, 1200000)
        self.submit(dict(action="reject", receipt_id="1"))
        self.submit(self.bank)
        self.check_amounts(0, 1200000)
        self.submit(self.claim)
        self.submit(self.bank, receipt_id="2")
        self.check_amounts(500000, 700000)

    def test_multi_course_and_duplicate_reference(self):
        seat = dict(action="enroll", lead_id="2", course="Course B", fee="100.01")
        self.submit(seat)
        self.submit(seat)
        self.submit(seat, course="Different course")
        self.submit(seat, lead_id="", student_name="Student <Two>", request_id="attempt1")
        self.submit(seat, lead_id="", student_name="Student <Two>", request_id="attempt1")
        self.assertEqual(len(ledger.snapshot(self.db)), 4)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM students").fetchone()[0], 3)
        self.assertEqual(tuple(self.db.execute("SELECT status,followup FROM leads WHERE id=2").fetchone()), ("enrolled", ""))
        self.submit(self.claim)
        self.submit(self.claim, enrollment_id="2")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 1)
        self.submit(self.bank)
        self.assertEqual(ledger.balance(self.db, 2)["due_paise"], 10001)
        self.assertIn("Student &lt;Two&gt;", ledger.render(self.db))
        self.assertNotIn("Student <Two>", ledger.render(self.db))

    def test_new_refs_same_amount_and_overpayment(self):
        for rid in range(1, 4):
            ref = f"DEMO-{rid}"
            self.submit(self.claim, reference=ref, amount="5000.01")
            self.submit(self.bank, receipt_id=str(rid), bank_reference=ref, bank_amount="5000.01")
        self.check_amounts(1500003, 0, 300003)

    def test_bad_data_rejected(self):
        for bad in ("-10", "0", "NaN", "1e6", "1.001", "1,00", "000000000000000000000001"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.submit(self.claim, amount=bad)
        for invalid in (dict(account="Unknown"), dict(enrollment_id="99"), dict(paid_at="2020-02-30T09:00"),
                        dict(reference="---"), dict(reference="<script>"), dict(action="pay")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.submit(self.claim, **invalid)
        with self.assertRaises(ValueError):
            self.submit(dict(action="enroll", lead_id="99", course="Course A", fee="10"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 0)
        self.assertEqual(len(ledger.snapshot(self.db)), 1)


if __name__ == "__main__":
    unittest.main()
