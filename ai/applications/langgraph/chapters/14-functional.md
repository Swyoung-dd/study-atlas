# 用函数式 API 重写一次

同一条出游规则，换用普通 Python 的 if 和 for 表达。观察任务、入口函数和中断怎样配合，以及如何选择适合自己的编程方式。

## 哪些任务适合写成普通函数

如果已有一段成熟的 Python 流程，只想把查询结果保存下来并在中途等待确认，重新拆成一张大图可能很费力。LangGraph 的 Functional API 允许保留函数调用和循环，并用装饰器标出可追踪的工作单元。

`@entrypoint` 定义工作流入口。`@task` 标记可由运行时调度的步骤。调用一个 task 会返回一个类似 Future 的对象，同步代码通过 `.result()` 取回结果。任务应当在入口或其他受支持的任务上下文里调用。

## 写出报价任务和入口

```python
from langgraph.func import entrypoint, task
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver
from trip import TICKETS, config

@task
def quote(place: str) -> int:
    return 50 + TICKETS[place]

@entrypoint(checkpointer=InMemorySaver())
def outing(data: dict) -> dict:
    names = data["places"]
    for name in names:
        cost = quote(name).result()
        if cost <= data["budget"]:
            decision = interrupt({"place": name, "cost": cost})
            if decision not in ("yes", "no"):
                raise ValueError("需要明确答复")
            return {"place": name, "cost": cost, "go": decision == "yes"}
    return {"go": False, "reason": "全部超支"}
```

这里约定地点已由上游按偏好排序，所有名称都来自票价表。第一个符合预算的地点触发中断。用户取消时立即结束，不会再擅自推荐下一站。空列表也会返回最终分支，真实产品可以给它单独加一个“无候选”原因。

## 运行、暂停，再恢复

```python
cfg = config("functional")
payload = {"places": ["科学馆", "图书馆"], "budget": 80}
paused = outing.invoke(payload, cfg)
print(paused["__interrupt__"][0].value)
out = outing.invoke(Command(resume="yes"), cfg)
print(out)
assert out == {"place": "图书馆", "cost": 50, "go": True}
```

这里沿用默认返回格式，暂停信息在 `__interrupt__` 中。恢复时入口函数会重新从头运行，已经完成并被持久化的 task 结果可以重用。普通 Python 语句依然可能重复执行，所以不要把外部写入随手放在入口函数的某一行。

如果每次重放都用当前时间、随机数或未稳定排序的集合决定接下来调用哪些任务，恢复时可能与原路径不一致。把不确定的查询封装成任务，对输入和输出选择可序列化的数据，并保证跨暂停的调用顺序稳定。

## 想并发，先发出任务再等待

```python
@entrypoint()
def compare(names: list[str]) -> list[int]:
    pending = [quote(name) for name in names]
    return [future.result() for future in pending]

print(compare.invoke(["科学馆", "湖畔公园", "图书馆"]))
```

预期结果按输入顺序是 90、70、50。若在第一个循环内每创建一个任务就立即等待它，后面的任务只能陆续开始。先提交再收集，运行时才有并行调度的机会。小规模纯计算未必会变快，这里练习的是依赖关系。

**练习。** 给朋友展示出游路径、做历史分支调试、追踪多个节点更新时，Graph API 更便于逐个定位。要在已有顺序函数中加入可恢复任务时，可以先尝试 Functional API。选择时问自己，维护者更需要一张明确的路径图，还是更需要保留现有代码的控制流？

**官方延伸阅读**　[函数式 API](https://docs.langchain.com/oss/python/langgraph/functional-api) · [持久执行](https://docs.langchain.com/oss/python/langgraph/durable-execution)
