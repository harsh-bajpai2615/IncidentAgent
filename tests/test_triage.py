import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from agent import triage
from agent.sources import Sources


class Breakdown(unittest.TestCase):
    def facts(self, change):
        start = datetime(2026, 5, 1)
        with tempfile.TemporaryDirectory() as root:
            db = sqlite3.connect(Path(root) / "shop.db")
            db.execute("CREATE TABLE orders (id INTEGER, placed TEXT, city TEXT, amount REAL)")
            for n in range(26 * 60):
                row = {"placed": f"{start + timedelta(minutes=n):%Y-%m-%dT%H:%M:%SZ}", "city": ["Pune", "Agra", "Kochi"][n % 3],
                       "amount": 90 + n % 20}
                row = change(row) if n >= 24 * 60 else row
                if row:
                    db.execute("INSERT INTO orders VALUES (?, ?, ?, ?)", (n, row["placed"], row["city"], row["amount"]))
            db.commit()
            db.close()
            return triage.breakdown(Sources(Path(root)))

    def test_quiet_when_nothing_changed(self):
        self.assertIn("no column value stands out", self.facts(lambda r: r))

    def test_names_the_value_whose_numbers_jumped(self):
        text = self.facts(lambda r: r | {"amount": r["amount"] * 100} if r["city"] == "Agra" else r)
        self.assertIn("amount where city=Agra", text)
        self.assertNotIn("Pune", text)

    def test_names_the_value_that_vanished(self):
        text = self.facts(lambda r: None if r["city"] == "Agra" else r)
        self.assertIn("city=Agra has 0 rows", text)
        self.assertNotIn("Pune", text)

    def test_names_a_column_that_went_empty_even_if_it_is_the_time(self):
        self.assertIn("orders.amount: empty in 100%", self.facts(lambda r: r | {"amount": None}))
        self.assertIn("orders.placed: empty in", self.facts(lambda r: r | {"placed": None} if r["city"] == "Pune" else r))


if __name__ == "__main__":
    unittest.main()
