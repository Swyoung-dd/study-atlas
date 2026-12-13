"""周末出游实验。仅使用虚构数据，不查询真实天气，不订票。"""
import argparse
import operator
from typing import Annotated, Literal, TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, interrupt


class Trip(TypedDict, total=False):
    sky: Literal["sun", "rain"]
    budget: int
    places: list[str]
    base: int
    sources: Annotated[list[str], operator.add]
    index: int
    place: str
    cost: int
    checked: Annotated[list[str], operator.add]
    status: str


TICKETS = {"湖畔公园": 20, "科学馆": 40, "图书馆": 0}


def prepare(state: Trip):
    if state.get("sky") not in ("sun", "rain"):
        raise ValueError("sky 只能为 sun 或 rain")
    if type(state.get("budget")) is not int or state["budget"] < 0:
        raise ValueError("预算必须是非负整数")
    return {"index": 0, "status": "planning"}


def weather(state: Trip):
    first = "湖畔公园" if state["sky"] == "sun" else "科学馆"
    return {"places": [first, "图书馆"], "sources": ["天气"]}


def expenses(state: Trip):
    return {"base": 20 + 30, "sources": ["交通与午餐"]}


def propose(state: Trip):
    name = state["places"][state["index"]]
    return {"place": name, "cost": state["base"] + TICKETS[name]}


def check(state: Trip) -> Command[Literal["propose", "review", "no_plan"]]:
    update = {"checked": [state["place"]]}
    if state["cost"] <= state["budget"]:
        return Command(update=update, goto="review")
    next_index = state["index"] + 1
    if next_index >= len(state["places"]):
        return Command(update=update, goto="no_plan")
    return Command(update={**update, "index": next_index}, goto="propose")


def review(state: Trip):
    choice = interrupt({"place": state["place"], "cost": state["cost"],
                        "budget": state["budget"]})
    if choice not in ("yes", "no"):
        raise ValueError("只接受 yes 或 no")
    return {"status": "confirmed" if choice == "yes" else "cancelled"}


def no_plan(state: Trip):
    return {"status": "over_budget"}


def build(saver):
    g = StateGraph(Trip)
    for fn in (prepare, weather, expenses, propose, check, review, no_plan):
        g.add_node(fn)
    g.add_edge(START, "prepare")
    g.add_edge("prepare", "weather")
    g.add_edge("prepare", "expenses")
    # 用一条汇合边，要求两个上游节点都完成。
    g.add_edge(["weather", "expenses"], "propose")
    g.add_edge("propose", "check")
    # check 自己用 Command 决定下一站，不再给它加静态边。
    g.add_edge("review", END)
    g.add_edge("no_plan", END)
    return g.compile(checkpointer=saver)


def config(thread_id):
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 20}


def execute(graph, data, cfg):
    output = graph.invoke(data, cfg, version="v2")
    if output.interrupts:
        print("等待确认", output.interrupts[0].value)
    else:
        print(output.value["status"], "依次检查", output.value["checked"])
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sky", choices=["sun", "rain"], default="rain")
    parser.add_argument("--budget", type=int, default=80)
    parser.add_argument("--answer", choices=["yes", "no"])
    parser.add_argument("--db", help="可选 SQLite 文件，用来跨进程恢复")
    parser.add_argument("--resume", help="恢复已暂停的线程 ID")
    args = parser.parse_args()
    if args.resume and not (args.db and args.answer):
        parser.error("--resume 必须同时传入 --db 和 --answer")
    thread = args.resume or uuid4().hex
    cfg = config(thread)

    def run(saver):
        graph = build(saver)
        print("thread_id =", thread)
        if args.resume:
            if not graph.get_state(cfg).interrupts:
                parser.error("该线程没有待确认的计划，请检查文件和线程 ID")
            execute(graph, Command(resume=args.answer), cfg)
        else:
            first = execute(graph, {"sky": args.sky, "budget": args.budget}, cfg)
            if first.interrupts and args.answer:
                execute(graph, Command(resume=args.answer), cfg)
            elif first.interrupts and not args.db:
                print("内存模式即将退出。可用 --answer yes 或 --answer no 重跑，或用 --db 持久化。")

    if args.db:
        with SqliteSaver.from_conn_string(args.db) as saver:
            run(saver)
    else:
        run(InMemorySaver())


if __name__ == "__main__":
    main()
