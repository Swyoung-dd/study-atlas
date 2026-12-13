# 跟着事件看图怎样运行

朋友问“怎么还没结果”。先确定图正在算价格、重新挑选，还是等人确认，再决定界面应该显示什么。

## 一次调用与逐步观察

`invoke` 方便取得一次运行的最终输出或中断信息。`stream` 则在执行期间提供事件。选好观察角度，调试时就不必把大量 print 塞进每个节点。

| 模式 | 一次事件主要告诉你什么 |
|---|---|
| updates | 哪个节点刚返回了哪些更新 |
| values | 这个阶段合并后的状态是什么 |
| messages | 模型生成的消息块和相关元数据 |
| custom | 程序主动发出的进度 |
| tasks、checkpoints | 任务或检查点级的运行信息，需配合检查点 |

本章显式使用 `version="v2"`。每个流事件是有 type、ns 和 data 的字典。ns 是命名空间，用于区分外层图和子图。它和 `invoke(..., version="v2")` 返回的结果对象是两套读取方式。

## 同时订阅 updates 和 values

```python
from trip import build, config, InMemorySaver

graph = build(InMemorySaver())
cfg = config("watch")
for part in graph.stream({"sky": "rain", "budget": 80}, cfg,
                         stream_mode=["updates", "values"], version="v2"):
    data = part["data"]
    if part["type"] == "updates":
        print("节点更新", data)
    elif part["type"] == "values":
        print("当前记录", data.get("checked", []))
```

重点观察两个 check 更新。第一次提交一个只含科学馆的列表，第二次只提交图书馆。values 中最后会看到两个地点。若前端直接用第二次的增量覆盖整个列表，就会丢掉科学馆。

暂停处还会遇到中断相关载荷。不要对每个 updates 事件一律假定“值是含 cost 的字典”。在本例里可用 `graph.get_state(cfg).interrupts` 检查是否有等待中的决定。

## 节点没有完成，也能显示进度

如果一个节点要检查几十条线路，等到它返回才更新页面就太迟了。下面将查到一份报价作为一个自定义事件，本地用三个不同的门票金额模拟。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.config import get_stream_writer

class Totals(TypedDict, total=False):
    fees: list[int]
    costs: list[int]

def batch_quote(s):
    writer = get_stream_writer()
    prices = []
    for i, fee in enumerate(s["fees"], 1):
        prices.append(fee + 50)
        writer({"done": i, "total": len(s["fees"])})
    return {"costs": prices}

b = StateGraph(Totals)
b.add_node("batch", batch_quote)
b.add_edge(START, "batch")
b.add_edge("batch", END)
for event in b.compile().stream({"fees": [20, 40, 0]},
                                stream_mode=["custom", "updates"], version="v2"):
    print(event["type"], event["data"])
```

预期先看到 1/3、2/3、3/3 三次进度，随后才是完整的报价更新。writer 发送的信息供当前消费者查看。想让断线后重新打开的页面仍能读到某个结果，需要把结果写入状态或业务存储。

## 把运行事件翻译成用户语言

收到 expenses 的更新，可以显示“交通与午餐共 50 元”。收到 propose 只表示算出了报价，尚未通过预算检查。在中断分支可以显示“等待确认”，结束后再根据 confirmed、cancelled 或 over_budget 呈现结论。

**练习。** 从本章第二节的事件中找出天气和基础费用的返回顺序，再运行几次。即使每次都碰巧相同，也不能用它推断两个节点有依赖关系。判断依赖应回到第 5 章看边。异步服务可使用 `async for part in graph.astream(...)` 消费事件。

**官方延伸阅读**　[流式输出](https://docs.langchain.com/oss/python/langgraph/streaming) · [子图命名空间](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
