"""把真实 SDK 离线运行结果导出为网页练习数据。"""
import json
from pathlib import Path
from club import session, receipts, decide, file_data_to_string, DRAFT, FINAL


def case(people, budget):
    agent, cfg, payload = session(people, budget)
    state = agent.invoke(payload, cfg)
    calls = receipts(state)
    item = {
        "quote": json.loads(next(m.text for m in calls if m.name == "find_room")),
        "tools": [m.name for m in calls],
        "review": bool(state.get("__interrupt__")),
    }
    if item["review"]:
        item["draft"] = file_data_to_string(state["files"][DRAFT])
        for decision in ["approve", "reject"]:
            if decision == "reject":
                agent, cfg, payload = session(people, budget)
                agent.invoke(payload, cfg)
            after = decide(agent, cfg, decision)
            item[decision] = {
                "final": FINAL in after["files"],
                "receipt": next(m.status for m in receipts(after) if m.name == "write_file"),
                "done": sum(t["status"] == "completed" for t in after["todos"]),
            }
    return item


def export():
    return {f"{n}-{b}": case(n, b) for n in (8, 12, 20) for b in (80, 120, 140)}


if __name__ == "__main__":
    Path(__file__).with_name("cases.json").write_text(
        json.dumps(export(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
