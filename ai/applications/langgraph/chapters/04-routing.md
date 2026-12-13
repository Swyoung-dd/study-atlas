# 条件边与 Command

晴天去公园，雨天选室内。把“由谁决定下一步”和“由谁写入状态”分开理解，再选择最清楚的实现。

## 只选路线，用条件边

```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

class Plan(TypedDict, total=False):
    sky: str
    place: str
    reason: str

def route(s: Plan) -> Literal["outdoor", "indoor"]:
    if s["sky"] not in ("sun", "rain"):
        raise ValueError("天气未知，请重新查询")
    return "outdoor" if s["sky"] == "sun" else "indoor"

g = StateGraph(Plan)
g.add_node("park", lambda s: {"place": "湖畔公园"})
g.add_node("museum", lambda s: {"place": "科学馆"})
g.add_conditional_edges(START, route, {"outdoor": "park", "indoor": "museum"})
g.add_edge("park", END)
g.add_edge("museum", END)
graph = g.compile()
print(graph.invoke({"sky": "rain"}))
```

第三个参数把业务上的路线名映射到图里的节点名。route 返回 indoor，随后 museum 写入科学馆。若路由函数直接返回节点名，映射表可以省略。给返回类型加上 Literal 也有助于画图工具识别可能路径。

## 既要记录原因，又要选择下一站

读者看到“科学馆”后可能追问为什么换地方。可以在普通节点里同时返回状态更新与调度指令。沿用上节的 Plan，再建一张小图。

```python
from langgraph.types import Command

def choose(s: Plan) -> Command[Literal["park", "museum"]]:
    if route(s) == "indoor":
        return Command(update={"reason": "雨天选室内"}, goto="museum")
    return Command(update={"reason": "晴天可户外活动"}, goto="park")

g = StateGraph(Plan)
g.add_node("choose", choose)
g.add_node("park", lambda s: {"place": "湖畔公园"})
g.add_node("museum", lambda s: {"place": "科学馆"})
g.add_edge(START, "choose")
g.add_edge("park", END)
g.add_edge("museum", END)
print(g.compile().invoke({"sky": "rain"}))
```

`update` 会按字段的合并规则写入 reason，`goto` 决定后续节点。`Command[Literal[...]]` 用于声明目标范围。实际执行去哪里仍由返回的 goto 决定。

## 为什么两个分支都执行了

一个常见误解是给 choose 再加一条固定边 `g.add_edge("choose", "park")`，以为它是默认选项。当 choose 返回 `goto="museum"` 时，固定边依然生效。两个节点都会被安排执行，还可能争写 place。

有意让两个节点同时执行时可以使用多条固定边。只能二选一时，保持一个明确的路由来源。检查结构可以打印 Mermaid 文本，复制到支持 Mermaid 的阅读器中查看。

```python
print(graph.get_graph().draw_mermaid())
```

这里的 graph 指本章第一节编译的条件边版本。图展示的是允许出现的路径，某一次调用实际走了哪一条，要看运行事件。

## 把未知状态单独处理

**练习。** 如果天气接口返回 fog，原来的程序会明确报错。现在希望信息不全时先问用户。可以给 route 新增 clarify 返回值，将映射表中的 clarify 指向一个提示节点，该节点写入“天气不确定，请选择室内或户外”并结束。

验收时输入 sun、rain、fog 三种情况。最后一种不应静默落入晴天路线。若需要用户回答后在原地继续，请把这个提示节点改成第 9 章的可恢复中断。

**官方延伸阅读**　[条件边与 Command](https://docs.langchain.com/oss/python/langgraph/graph-api) · [工作流模式](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
