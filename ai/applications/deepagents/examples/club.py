"""社区读书会。决策由测试替身回放，工具、文件、委派和人工审核使用实际 SDK。"""
import argparse
import json
from uuid import uuid4

from deepagents import create_deep_agent, FilesystemPermission
from deepagents.backends.utils import create_file_data, file_data_to_string
from langchain.agents.middleware import TodoListMiddleware
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import PrivateAttr

FINAL = "/final/invite.md"
DRAFT = "/work/draft.md"
ROOMS = [("阅览角", 10, 30), ("分享厅", 18, 65)]
SKILL = """---
name: check-invite
description: 核对读书会通知的时间、人数、地点和费用。
---
逐项比较报价与通知。不一致时列出字段，不能推断已经发出通知。
"""


class Replay(FakeMessagesListChatModel):
    """只用于实验。记录实际绑定的工具，按顺序给出事先编好的消息。"""
    _names: list[str] = PrivateAttr(default_factory=list)

    def bind_tools(self, tools, **kwargs):
        self._names = [t.name if hasattr(t, "name") else t.get("name", "?") for t in tools]
        return self

    @property
    def names(self):
        return list(self._names)


def ask(name, **args):
    return AIMessage(content="", tool_calls=[
        {"name": name, "args": args, "id": uuid4().hex, "type": "tool_call"}
    ])


def quote(people: int, budget: int) -> dict:
    if type(people) is not int or people < 1 or type(budget) is not int or budget < 0:
        raise ValueError("人数须为正整数，预算须为非负整数")
    for room, capacity, fee in ROOMS:
        if people <= capacity:
            total = fee + 6 * people
            return {"room": room, "total": total, "capacity": capacity,
                    "status": "ok" if total <= budget else "over_budget"}
    return {"status": "no_room"}


@tool
def find_room(people: int, budget: int) -> dict:
    """按人数、活动总预算（元）查询最便宜且容得下的场地，并核算总价。"""
    return quote(people, budget)


def invitation(people, result):
    return (f"社区读书会｜周六 14:00｜{result['room']}｜{people} 人｜"
            f"预计总费用 {result['total']} 元。请带一本想分享的书。")


def todo(stage):
    titles = ["核算场地与费用", "撰写并复核", "提交确认"]
    return ask("write_todos", todos=[
        {"content": title, "status": "completed" if i < stage else
         "in_progress" if i == stage else "pending"}
        for i, title in enumerate(titles)
    ])


def session(people=12, budget=140):
    """构造一次可重复的固定测试场景。答案预先计算，不评价语言模型能力。"""
    result = quote(people, budget)
    calls = [todo(0), ask("find_room", people=people, budget=budget)]
    if result["status"] == "ok":
        text = invitation(people, result)
        calls += [
            todo(1),
            ask("read_file", file_path="/brief.md"),
            ask("edit_file", file_path=DRAFT, old_string="待填写", new_string=text),
            ask("task", subagent_type="proofreader",
                description=f"核对通知：{text} 对照报价：{result}。只返回核对意见。"),
            todo(2),
            ask("write_file", file_path=FINAL, content=text),
            todo(3),
            AIMessage("审核已结束，请以文件是否存在为准。"),
        ]
    else:
        calls += [AIMessage("请调整人数或预算，未提交。")]
    reviewer = Replay(responses=[AIMessage("已按演示脚本核对地点和金额；未发送。")])
    agent = create_deep_agent(
        model=Replay(responses=calls),
        system_prompt="只筹备读书会。先查条件再写稿，禁止对外发送。",
        tools=[find_room],
        middleware=[TodoListMiddleware()],
        subagents=[{"name": "proofreader", "description": "复核通知和报价",
                    "model": reviewer, "tools": [],
                    "system_prompt": "对照给定材料检查时间、人数、地点、费用，只返回意见。"}],
        memory=["/AGENTS.md"], skills=["/skills/"],
        permissions=[
            FilesystemPermission(["write"], [DRAFT, FINAL], "allow"),
            FilesystemPermission(["write"], ["/**"], "deny"),
        ],
        interrupt_on={"write_file": {"allowed_decisions": ["approve", "reject"]}},
        checkpointer=InMemorySaver(),
    )
    cfg = {"configurable": {"thread_id": uuid4().hex}, "recursion_limit": 160}
    payload = {
        "messages": [("user", f"周六 14:00 办读书会，{people} 人，预算 {budget} 元。")],
        "files": {
            "/AGENTS.md": create_file_data("所有费用都用活动总金额，单位为元。"),
            "/brief.md": create_file_data(f"周六 14:00，{people} 人，总预算 {budget} 元。"),
            DRAFT: create_file_data("待填写"),
            "/skills/check-invite/SKILL.md": create_file_data(SKILL),
        },
    }
    return agent, cfg, payload


def decide(agent, cfg, choice):
    if choice not in ("approve", "reject"):
        raise ValueError("只允许 approve 或 reject")
    pauses = agent.get_state(cfg).interrupts
    if len(pauses) != 1:
        raise ValueError("当前没有唯一待审请求")
    actions = pauses[0].value["action_requests"]
    if len(actions) != 1 or actions[0]["name"] != "write_file":
        raise ValueError("动作与预期不一致")
    args = actions[0]["args"]
    state = agent.get_state(cfg).values
    if args["file_path"] != FINAL or args["content"] != file_data_to_string(state["files"][DRAFT]):
        raise ValueError("送审内容与草稿不符")
    return agent.invoke(Command(resume={"decisions": [{"type": choice}]}), cfg)


def receipts(state):
    return [m for m in state["messages"] if isinstance(m, ToolMessage)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--people", type=int, default=12)
    parser.add_argument("--budget", type=int, default=140)
    parser.add_argument("--decision", choices=["approve", "reject"])
    args = parser.parse_args()
    agent, cfg, payload = session(args.people, args.budget)
    state = agent.invoke(payload, cfg)
    print("已返回回执的工具：", [m.name for m in receipts(state)])
    print("报价：", next(m.content for m in receipts(state) if m.name == "find_room"))
    if state.get("__interrupt__"):
        print("待审：", json.dumps(state["__interrupt__"][0].value["action_requests"],
                                    ensure_ascii=False))
        choice = args.decision or input("输入 approve 通过，其余输入拒绝：").strip()
        state = decide(agent, cfg, "approve" if choice == "approve" else "reject")
    print("正式稿：", file_data_to_string(state["files"][FINAL]) if FINAL in state["files"] else "未生成")
    print("只使用线程内虚拟文件，没有发送消息或预订场地。")


if __name__ == "__main__":
    main()
