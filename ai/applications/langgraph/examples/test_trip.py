"""运行 python -m unittest -v。所有示例在本地运行。"""
import json
import tempfile
import unittest
from pathlib import Path

from langgraph.errors import GraphRecursionError
from trip import build, config, Command, InMemorySaver, SqliteSaver
from export_traces import export


class TripTests(unittest.TestCase):
    def setUp(self):
        self.graph = build(InMemorySaver())
        self.cfg = config("alice")
        self.data = {"sky": "rain", "budget": 80}

    def start(self, **changes):
        return self.graph.invoke({**self.data, **changes}, self.cfg, version="v2")

    def test_exact_budget(self):
        out = self.start(sky="sun", budget=70)
        self.assertEqual(out.interrupts[0].value["place"], "湖畔公园")
        self.assertEqual(out.value["checked"], ["湖畔公园"])

    def test_join(self):
        out = self.start(budget=90)
        self.assertCountEqual(out.value["sources"], ["交通与午餐", "天气"])
        self.assertEqual(out.interrupts[0].value["cost"], 90)

    def test_fallback(self):
        out = self.start()
        self.assertEqual(out.value["checked"], ["科学馆", "图书馆"])
        self.assertEqual(out.interrupts[0].value["cost"], 50)

    def test_no_plan(self):
        out = self.start(budget=49)
        self.assertFalse(out.interrupts)
        self.assertEqual(out.value["status"], "over_budget")

    def test_invalid(self):
        for budget in (-1, True, "80"):
            with self.assertRaises(ValueError):
                self.start(budget=budget)

    def test_decisions_and_threads(self):
        self.start()
        other = config("bob")
        self.graph.invoke(self.data, other)
        ok = self.graph.invoke(Command(resume="yes"), self.cfg)
        self.assertEqual(ok["status"], "confirmed")
        self.assertTrue(self.graph.get_state(other).interrupts)
        cancelled = self.graph.invoke(Command(resume="no"), other)
        self.assertEqual(cancelled["status"], "cancelled")

    def test_bad_decision(self):
        self.start()
        with self.assertRaises(ValueError):
            self.graph.invoke(Command(resume="maybe"), self.cfg)

    def test_recursion_cap(self):
        with self.assertRaises(GraphRecursionError):
            self.graph.invoke(self.data, {**self.cfg, "recursion_limit": 2})

    def test_sqlite_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "demo.sqlite")
            with SqliteSaver.from_conn_string(path) as store:
                build(store).invoke(self.data, self.cfg)
            with SqliteSaver.from_conn_string(path) as store:
                out = build(store).invoke(Command(resume="yes"), self.cfg)
                self.assertEqual(out["status"], "confirmed")
                self.assertEqual(out["checked"], ["科学馆", "图书馆"])

    def test_fork(self):
        self.start()
        before = next(s for s in self.graph.get_state_history(self.cfg)
                      if s.next == ("propose",) and s.values["index"] == 0)
        self.assertEqual(before.values["budget"], 80)
        fork = self.graph.update_state(before.config, {"budget": 90}, as_node="expenses")
        result = self.graph.invoke(None, fork, version="v2")
        self.assertEqual(result.interrupts[0].value["place"], "科学馆")

    def test_traces(self):
        path = Path(__file__).with_name("traces.json")
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), export())


if __name__ == "__main__":
    unittest.main()
