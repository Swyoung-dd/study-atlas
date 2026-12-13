# 子图与模块边界

报价逐渐包含交通、午餐、门票和优惠。把它拆成可以独立测试的子图，观察哪些字段会回到上层计划中。

## 先把报价做成独立组件

子图可以理解为一张已经编译、又被另一张图当作节点调用的图。先约定报价模块只收门票，内部算固定支出，输出总价。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class Quote(TypedDict, total=False):
    ticket: int
    base: int
    cost: int

child = StateGraph(Quote)
child.add_node("base_fee", lambda s: {"base": 50})
child.add_node("total", lambda s: {"cost": s["base"] + s["ticket"]})
child.add_edge(START, "base_fee")
child.add_edge("base_fee", "total")
child.add_edge("total", END)
quote_graph = child.compile()
assert quote_graph.invoke({"ticket": 40})["cost"] == 90
```

这一步不用建立父图。先单独验证子图，未来如果把午餐从 30 元改为 35 元，最先失败的测试就会直接指向报价模块。

## 共享字段时直接挂载

```python
class Outing(TypedDict, total=False):
    ticket: int
    budget: int
    cost: int
    ok: bool

parent = StateGraph(Outing)
parent.add_node("quote", quote_graph)
parent.add_node("decide", lambda s: {"ok": s["cost"] <= s["budget"]})
parent.add_edge(START, "quote")
parent.add_edge("quote", "decide")
parent.add_edge("decide", END)
outing = parent.compile()
row = outing.invoke({"ticket": 40, "budget": 80})
print(row)
assert "base" not in row and row["ok"] is False
```

父子图共享 ticket 和 cost。父图没有声明 base，因此这个中间字段不会作为父图的输出暴露。父图的 budget 和 ok 也不用传给报价逻辑去处理。

两个图若都在共享字段上追加历史，尤其要检查子图返回的是完整历史还是增量。错误地重复合并会出现与第 3 章类似的重复记录。

## 不同字段时用适配函数

如果另一个模块只认 `admission_fee` 和 `total_price`，可以明确翻译输入输出。这样外层字段改变时不必修改已经测试过的报价模块。

```python
def adapt(data):
    answer = quote_graph.invoke({"ticket": data["admission_fee"]})
    return {"total_price": answer["cost"]}

print(adapt({"admission_fee": 20}))
```

将 adapt 注册成父图节点即可。它还能屏蔽不应共享的私人字段。模块边界清楚后，给外部报价系统加一个测试替身也更容易。

## 观察哪一层图产生了事件

```python
for event in outing.stream({"ticket": 20, "budget": 80},
                           stream_mode="updates", subgraphs=True, version="v2"):
    print(event["ns"], list(event["data"]))
```

命名空间为空元组时一般来自根图，带有 quote 和任务标识的事件来自报价子图。同一个子图多次调用时，不要硬编码运行时生成的标识。

默认情况下，子图可以继承父图的检查点能力来支持单次调用中的中断和恢复。只有确实要让同一个子图在多次调用之间积累自己的历史时，才考虑独立的跨调用状态，并评估并行调用的冲突。

**练习。** 将子图的固定费用改为 55 元。公园门票 20 元，预算 70 元时，父图应输出 cost 为 75、ok 为 False。你只需要修改报价模块，父图无需知道为什么费用变了。

**官方延伸阅读**　[子图](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) · [流事件](https://docs.langchain.com/oss/python/langgraph/streaming)
