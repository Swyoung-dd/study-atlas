"""在 examples 目录运行，导出给第 1 章使用的真实节点更新。"""
import json
from pathlib import Path
from trip import build, config, InMemorySaver, Command


def collect(sky, budget):
    graph = build(InMemorySaver())
    cfg = config("demo")
    rows = []
    parallel = {}
    for part in graph.stream({"sky": sky, "budget": budget}, cfg,
                             stream_mode="updates", version="v2"):
        for node, data in part["data"].items():
            if node in ("weather", "expenses"):
                parallel[node] = data
                if len(parallel) == 2:
                    rows.append(["parallel", {"places": parallel["weather"]["places"],
                                             "base": parallel["expenses"]["base"]}])
            elif node == "__interrupt__":
                rows.append(["pause", data[0].value])
            else:
                rows.append([node, data])
    decisions = {}
    if graph.get_state(cfg).interrupts:
        for choice in ("yes", "no"):
            # 分别从头执行，避免将两次选择发到同一条线程。
            new_cfg = config(choice)
            graph.invoke({"sky": sky, "budget": budget}, new_cfg)
            result = graph.invoke(Command(resume=choice), new_cfg)
            decisions[choice] = result["status"]
    return {"steps": rows, "decisions": decisions}


def export():
    return {f"{sky}-{budget}": collect(sky, budget)
            for sky in ("sun", "rain") for budget in (40, 50, 70, 80, 90)}


if __name__ == "__main__":
    dest = Path(__file__).with_name("traces.json")
    dest.write_text(json.dumps(export(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
