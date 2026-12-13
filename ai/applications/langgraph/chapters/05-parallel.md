# 并行、汇合与动态分发

查天气不需要先算午餐费。让互不依赖的步骤一起运行，再把结果交给同一个节点。候选数不固定时，再用 Send 分发任务。

## 一个超步内发生什么

想象两位朋友同时接到任务。小周查天气，小林算交通和午餐。他们出发前看到同一份计划，谁也不能假设对方已经把结果填好。两人回来后，一起把答案写进计划表。

LangGraph 把这样一轮调度叫作超步（super-step）。同一步里的节点基于该步开始时可见的状态工作，节点更新在步骤边界合并，后续节点才能读取。逻辑上处于同一步不保证物理上同时开始，也不保证谁先返回。

如果两个节点都写同一个没有合并规则的字段，框架通常会报 `InvalidUpdateError`。一个节点先完成也不会自动取得优先权。第 3 章的 Reducer 就是解决这类问题的一种办法。

## 固定数量的分支如何等齐

下面直接复用 [trip.py](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langgraph/examples/trip.py) 中的函数。weather 产生候选地点，expenses 产生 50 元基础费用，它们同时向 sources 各追加一个信息来源。

```python
from langgraph.graph import StateGraph, START, END
from trip import Trip, weather, expenses, propose

g = StateGraph(Trip)
g.add_node("weather", weather)
g.add_node("expenses", expenses)
g.add_node("propose", propose)
g.add_edge(START, "weather")
g.add_edge(START, "expenses")
g.add_edge(["weather", "expenses"], "propose")
g.add_edge("propose", END)

out = g.compile().invoke({"sky": "rain", "index": 0})
print(out["places"], out["base"], out["cost"])
assert set(out["sources"]) == {"天气", "交通与午餐"}
```

结果为科学馆、图书馆两个候选，基础费用 50 元，首选总价 90 元。`add_edge(["weather", "expenses"], "propose")` 表达了一个明确的等待条件。以后某条分支增加额外节点时，也要重新确认等待的是各分支真正的末端。

这里检查 sources 用集合而非固定次序。依赖先后顺序的展示可以按来源名或预先定义的序号排序，别用网络请求谁先完成来决定业务优先级。

## 候选地点数不固定时用 Send

再换一个需求。朋友临时给出若干地点，希望一次比较所有价格。前一节只有两个固定任务，现在要按列表长度产生多个任务，每个任务只拿到自己负责的地点。

```python
import operator
from typing import TypedDict, Annotated
from langgraph.types import Send
from trip import TICKETS

class Options(TypedDict, total=False):
    names: list[str]
    prices: Annotated[list[tuple[str, int]], operator.add]
    cheapest: str

def fan_out(s):
    if not s["names"]:
        return "pick"
    return [Send("price", {"name": n}) for n in s["names"]]

def price(job):
    name = job["name"]
    return {"prices": [(name, 50 + TICKETS[name])]}

def pick(s):
    rows = s.get("prices", [])
    if not rows:
        return {"cheapest": "暂无候选"}
    return {"cheapest": min(rows, key=lambda r: (r[1], r[0]))[0]}

b = StateGraph(Options)
b.add_node("price", price)
b.add_node("pick", pick)
b.add_conditional_edges(START, fan_out, ["price", "pick"])
b.add_edge("price", "pick")
b.add_edge("pick", END)
compare_all = b.compile()
print(compare_all.invoke({"names": list(TICKETS)}))
print(compare_all.invoke({"names": []}))
```

第一次调用分发三个工作项，price 得到的是 `{"name": ...}`，不是整张 Options 表。各任务只提交一行报价，Reducer 负责汇总。pick 按价格选择图书馆，同价时用名称打破平局。第二次调用没有地点，直接走到 pick 给出暂无候选。

## 最低价和优先方案是两种目标

**练习。** 雨天预算 100 元时，为什么本章的全量比价选择图书馆，而主程序选择科学馆？

全量比价优化的是最低价。主程序采用按偏好排序、遇到第一个预算内方案就停止的策略。二者都满足预算，产品目标不同。并行化改变了收集候选结果的方式，不能顺手改变最终选择规则。

当每次报价都要调用收费服务时，首选已经达标仍请求全部报价还会增加成本。确定是否需要所有结果，再决定发多少任务。

**官方延伸阅读**　[并行与 Send](https://docs.langchain.com/oss/python/langgraph/graph-api) · [执行引擎 Pregel](https://docs.langchain.com/oss/python/langgraph/pregel)
