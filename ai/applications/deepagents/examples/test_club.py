import json
from pathlib import Path
import unittest

from club import (AIMessage, DRAFT, FINAL, Replay, ask, create_deep_agent, decide,
                  file_data_to_string, FilesystemPermission, quote, receipts, session)
from export_cases import export


class ClubTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(quote(10, 90)["room"], "阅览角")
        self.assertEqual(quote(11, 131)["room"], "分享厅")
        self.assertEqual(quote(18, 173)["status"], "ok")
        self.assertEqual(quote(19, 999)["status"], "no_room")

    def test_invalid(self):
        for n, b in [(0, 100), (3, -1), (True, 20), (8, 9.9)]:
            with self.assertRaises(ValueError):
                quote(n, b)

    def test_unavailable(self):
        for n, b in [(20, 140), (12, 136)]:
            app, cfg, inputs = session(n, b)
            state = app.invoke(inputs, cfg)
            self.assertFalse(state.get("__interrupt__"))
            self.assertNotIn(FINAL, state["files"])
            self.assertEqual(file_data_to_string(state["files"][DRAFT]), "待填写")
            self.assertEqual([r.name for r in receipts(state)], ["write_todos", "find_room"])

    def paused(self):
        app, cfg, payload = session(12, 137)
        state = app.invoke(payload, cfg)
        self.assertEqual(len(state["__interrupt__"]), 1)
        self.assertNotIn(FINAL, state["files"])
        return app, cfg, state

    def test_workflow(self):
        app, cfg, state = self.paused()
        self.assertEqual([r.name for r in receipts(state)],
                         ["write_todos", "find_room", "write_todos", "read_file",
                          "edit_file", "task", "write_todos"])
        self.assertTrue(all(r.status == "success" for r in receipts(state)))
        self.assertIn("137 元", file_data_to_string(state["files"][DRAFT]))
        self.assertEqual(state["todos"][-1]["status"], "in_progress")

    def test_skills_and_memory(self):
        app, cfg, _ = self.paused()
        snapshot = app.get_state(cfg).values
        self.assertEqual(snapshot["skills_metadata"][0]["name"], "check-invite")
        self.assertIn("/AGENTS.md", snapshot["memory_contents"])

    def test_approve(self):
        app, cfg, state = self.paused()
        out = decide(app, cfg, "approve")
        self.assertEqual(file_data_to_string(out["files"][FINAL]),
                         file_data_to_string(state["files"][DRAFT]))
        self.assertFalse(out.get("__interrupt__"))
        with self.assertRaises(ValueError):
            decide(app, cfg, "approve")

    def test_reject(self):
        app, cfg, _ = self.paused()
        out = decide(app, cfg, "reject")
        self.assertNotIn(FINAL, out["files"])
        self.assertEqual([r.status for r in receipts(out) if r.name == "write_file"], ["error"])
        self.assertTrue(all(t["status"] == "completed" for t in out["todos"]))

    def test_invalid_decision(self):
        app, cfg, _ = self.paused()
        with self.assertRaises(ValueError):
            decide(app, cfg, "maybe")
        self.assertTrue(app.get_state(cfg).interrupts)

    def test_thread_isolation(self):
        app, cfg, state = self.paused()
        self.assertFalse(app.get_state({"configurable": {"thread_id": "elsewhere"}}).values)

    def test_permissions(self):
        path = "/brief.md"
        model = Replay(responses=[ask("write_file", file_path=path, content="改写"), AIMessage("完成")])
        agent = create_deep_agent(model=model, permissions=[
            FilesystemPermission(["write"], ["/**"], "deny")])
        result = agent.invoke({"messages": [("user", "试写")]})
        self.assertNotIn(path, result["files"])
        self.assertIn("permission denied", receipts(result)[0].text.lower())

    def test_tool_inventory(self):
        model = Replay(responses=[AIMessage("收到")])
        create_deep_agent(model=model).invoke({"messages": [("user", "你好")]})
        self.assertIn("task", model.names)
        self.assertNotIn("write_todos", model.names)

    def test_web_cases(self):
        path = Path(__file__).with_name("cases.json")
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), export())


if __name__ == "__main__":
    unittest.main()
