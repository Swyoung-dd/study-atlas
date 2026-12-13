# 跟踪 Agent 的一次循环

先看模型提议，再看工具回执。读懂一条调用轨迹，就能定位问题出在模型选择、工具执行还是最终回答。

## 一次模型调用和一个循环

直接问聊天模型“我能续借 B101 吗”，它一次只能根据目前的输入作答。即使你用 `model.bind_tools([lookup])` 告诉它有一个查询函数，模型通常也只是返回一次调用请求。程序还要执行工具并把结果交给下一次模型调用。

`create_agent` 将这些步骤组织成循环。简化到只有一个只读工具时，过程可以这样理解。

```text
用户消息 → 模型 → 是否请求工具？
            ↑        ├─ 否 → 返回最终消息
            │        └─ 是 → 检查参数并执行
            └──── 工具消息 ←─────┘
```

真实运行还可能遇到多个并行调用、审核中断、结构化输出、达到上限和异常。调试时，先把流程缩到一个工具。

## 运行一个只读 Agent

下面的程序可以直接放进 examples 目录执行。`Replay` 预设模型的第一次输出是查 B101，第二次输出是结束语。`lookup` 则真正访问本地借阅表。

```python
from langchain.agents import create_agent
from langchain.messages import AIMessage
from library_lab import Reader, Replay, call, lookup

model = Replay(responses=[
    call("lookup", {"book_id": "B101"}),
    AIMessage("查询结束。"),
])
agent = create_agent(model, tools=[lookup], context_schema=Reader)
state = agent.invoke(
    {"messages": [("user", "查一下 B101")]},
    context=Reader("r1"),
)
for m in state["messages"]:
    print(m.type, getattr(m, "tool_calls", None) or m.content)
```

`agent.invoke` 返回一个状态对象。`messages` 是其中的消息序列。只取最后一条能展示结束语，但查不出模型到底有没有请求工具。

## 用调用编号把请求和回执配对

| 顺序 | 消息 | 关键内容 |
|---|---|---|
| 1 | HumanMessage | 查一下 B101 |
| 2 | AIMessage | 工具名 lookup、参数、调用 ID |
| 3 | ToolMessage | 记录、对应的 tool_call_id |
| 4 | AIMessage | 查询结束 |

```python
messages = state["messages"]
request = messages[1].tool_calls[0]
receipt = messages[2]
assert request["id"] == receipt.tool_call_id
print(request["args"], receipt.content)
```

为什么需要 ID？假设模型同时请求 B101 和 B202，两个查询都叫 lookup，返回顺序也可能不同。用调用 ID 才能确保 B202 的预约结果不会被配到 B101 上。真实多工具场景应按 ID 建立映射，表中按下标取值只适用于本节的固定序列。

## 给循环加上终点

如果工具一直返回“未找到”，模型可能换几种措辞重新询问。需要把退出条件写清楚，并在程序里设一个上限。

```python
from langchain.agents.middleware import ModelCallLimitMiddleware

limit = ModelCallLimitMiddleware(run_limit=4, exit_behavior="error")
bounded = create_agent(
    model, tools=[lookup], context_schema=Reader, middleware=[limit],
    system_prompt="没有记录时只请读者核对一次编号，不要反复查询。",
)
```

模型调用次数、工具执行次数和图运行步数是不同的计数。用 `run_limit` 约束本次模型调用，用 `recursion_limit` 防止图无限执行。超过限额要给用户一个明确的停止说明，并保留最后一步的状态。

**练习。** 仅将输入中的 B101 换成 B202，重跑脚本。为什么还查了 B101？模型替身的第一条调用写死了参数。再把 `call` 里的编号也改掉，确认工具回执中 `times` 变成 1。这个差异会直接影响你如何设计测试。

**官方延伸阅读**　[Agent 循环](https://docs.langchain.com/oss/python/langchain/agents) · [内置中间件](https://docs.langchain.com/oss/python/langchain/middleware/built-in)
