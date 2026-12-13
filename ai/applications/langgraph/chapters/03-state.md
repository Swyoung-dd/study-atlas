# 状态更新和 Reducer

朋友临时改了预算，旧值需要替换。已经比较过的地点却要保留。学会让不同字段按自己的规则更新。

## 状态不是到处修改的全局变量

假设原始状态中已有 `budget=80`、`checked=["科学馆"]`。新节点要记录图书馆也检查过了。若直接对原列表做 append，再返回整个状态，单步调试时可能看似正常，一旦出现并行和重放，很难区分哪些是老数据、哪些是本次新增的数据。

一个更容易验证的习惯是只读取节点输入，用新的字典返回**本节点产生的增量**。要把增量变成最终状态，图还需要知道每个字段如何合并。

## 默认替换与显式追加

```python
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END

class Notes(TypedDict, total=False):
    budget: int
    checked: Annotated[list[str], operator.add]

def revise(s):
    return {"budget": 90, "checked": ["图书馆"]}

builder = StateGraph(Notes)
builder.add_node("revise", revise)
builder.add_edge(START, "revise")
builder.add_edge("revise", END)
graph = builder.compile()
out = graph.invoke({"budget": 80, "checked": ["科学馆"]})
print(out)
assert out == {"budget": 90, "checked": ["科学馆", "图书馆"]}
```

普通 budget 字段用最新一次合法写入替换旧值。`Annotated` 为 checked 提供了一个合并函数，也叫 Reducer。对列表执行 `operator.add` 等价于旧列表加新列表。

如果节点返回 `s["checked"] + ["图书馆"]`，框架会再加一次旧列表。原来的一次科学馆记录就会变成两次。这也是调试中出现重复对话和重复日志的常见原因。

## 何时要合并，何时要清空

给追加字段返回空列表不会清空历史，因为 `["科学馆"] + []` 仍是原来的列表。需要有意覆盖时，可以返回 `Overwrite`。

```python
from langgraph.types import Overwrite

def reset(s):
    return {"checked": Overwrite(value=[])}

g = StateGraph(Notes)
g.add_node("reset", reset)
g.add_edge(START, "reset")
g.add_edge("reset", END)
print(g.compile().invoke({"checked": ["科学馆"]}))
```

清空动作应有唯一负责人。同一个超步内多个节点同时强制覆盖同一字段会产生冲突。若想保留每个节点的结果，让它们按地点编号分别写入，再由一个汇总节点选择。

## 把配置、外部依赖和状态分开

票价、预算和计算结果是需要跟着行程走的数据。数据库连接、HTTP 客户端等运行资源不用跟着检查点持久化。可以通过运行上下文传入本次需要的额外依赖。举例说，两个城市采用不同的固定交通费。

```python
from dataclasses import dataclass
from langgraph.runtime import Runtime

@dataclass(frozen=True)
class City:
    fare: int

def estimate(s: Notes, runtime: Runtime[City]):
    return {"budget": s["budget"] - runtime.context.fare}

g = StateGraph(Notes, context_schema=City)
g.add_node("estimate", estimate)
g.add_edge(START, "estimate")
g.add_edge("estimate", END)
print(g.compile().invoke({"budget": 80}, context=City(20))["budget"])
```

这里输出 60，表示扣除交通后的余额。真实项目最好分别使用原始预算和剩余预算两个字段，避免下游误扣。若必须重现某次历史报价，还应把当时采用的费用或规则版本写进状态，不能只依赖下一次调用提供的配置。

**练习。** 预算、当前候选地点、已经访问过的地点、查询到的最新天气，哪些适合追加？只有“已经访问过的地点”天然是历史。其他字段通常由指定节点更新为最新值。

**官方延伸阅读**　[状态与合并](https://docs.langchain.com/oss/python/langgraph/graph-api) · [图构建清单](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
