import io
import unittest
from contextlib import redirect_stdout

from langchain.agents import create_agent
from langchain.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import ValidationError

from library_lab import (Request, Replay, call, lookup, Reader, run, save_once,
                         find_rule, inspect_loan, chain_demo)


class LibraryTests(unittest.TestCase):
    def test_validation(self):
        self.assertIsNone(Request(intent="renew").book_id)
        with self.assertRaises(ValidationError):
            Request(intent="renew", book_id="B12")

    def test_retrieval(self):
        for query, source in [("续借几次", "R1"), ("阅览室几点开", "R2"), ("如何办证", "R3")]:
            self.assertEqual(find_rule.invoke({"question": query})["source"], source)
        for query in ["能多看几天吗", "办证与续借"]:
            self.assertEqual(find_rule.invoke({"question": query})["status"], "clarify")

    def test_chain(self):
        with redirect_stdout(io.StringIO()) as log:
            chain_demo()
        self.assertIn("R1", log.getvalue())

    def test_reader_boundary(self):
        self.assertEqual(inspect_loan("r2", "B101"), {"status": "not_found"})
        self.assertNotIn("runtime", lookup.tool_call_schema.model_json_schema()["properties"])

    def test_limits(self):
        drafts = set()
        for args in [("r1","B202"), ("r2","B303"), ("r2","B101")]:
            self.assertIn("未保存", save_once(*args, drafts))
        self.assertFalse(drafts)

    def test_duplicate(self):
        drafts = set()
        save_once("r1", "B101", drafts)
        self.assertIn("已存在", save_once("r1", "B101", drafts))
        self.assertEqual(len(drafts), 1)

    def test_approval(self):
        for approve in [False, True]:
            with redirect_stdout(io.StringIO()) as log:
                state, drafts = run(approve=approve)
            self.assertIn("当前草稿数 0", log.getvalue().split("human")[0])
            self.assertFalse(state.get("__interrupt__"))
            self.assertEqual(len(drafts), int(approve))
            self.assertEqual([m.type for m in state["messages"]],
                             ["human", "ai", "tool", "ai", "tool", "ai", "tool", "ai"])
            for i in [1, 3, 5]:
                self.assertEqual(state["messages"][i].tool_calls[0]["id"],
                                 state["messages"][i+1].tool_call_id)

    def test_threads_and_stream(self):
        model = Replay(responses=[call("lookup", {"book_id":"B101"}),
                                  AIMessage("收到"), AIMessage("另一线程")])
        agent = create_agent(model, tools=[lookup], context_schema=Reader,
                             checkpointer=InMemorySaver())
        a = {"configurable": {"thread_id":"a"}}
        b = {"configurable": {"thread_id":"b"}}
        chunks = list(agent.stream({"messages":[("user","查 B101")]}, a,
                                   context=Reader("r1"), stream_mode="updates", version="v2"))
        self.assertIn("tools",[key for c in chunks for key in c["data"]])
        agent.invoke({"messages":[("user","你好")]}, b, context=Reader("r2"))
        self.assertEqual(len(agent.get_state(a).values["messages"]), 4)
        self.assertEqual(len(agent.get_state(b).values["messages"]), 2)


if __name__ == "__main__":
    unittest.main()
