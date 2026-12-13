# 拆开模型与工具的循环

朋友问“科学馆门票加车费和午餐要多少钱”。我们手写一个只有两个节点的 Agent，观察模型请求、工具回执和最终回答如何串起来。

## 什么时候让模型做决定

之前的天气和预算路径有明确的规则。若用户改问“那家能看航天展的地方，算上午饭多少钱”，理解“那家”指哪个地点就成了语言问题。可以让模型从上下文和可用工具中选择，具体价格仍交给可信数据源和普通函数计算。

本章用一个很小的 Python 函数模拟模型的两种输出，工具节点、消息合并、条件路由和循环都实际执行。它只能识别预设的演示场景。希望观察真实自然语言理解时，再替换模型节点。

## 准备工具和消息状态

```python
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition
from trip import TICKETS

@tool
def price(place: str) -> str:
    """按示例中的地点全名查询单人出游总价，包含往返交通和午餐。"""
    if place not in TICKETS:
        return "没有该地点的价格，请核对名称"
    return f"{place}每人 {TICKETS[place] + 50} 元"
```

`MessagesState` 预设了 messages 字段和对应的消息合并逻辑。它会按消息 ID 合并更新，新 ID 通常作为新消息加入，同 ID 的更新可以替换原消息。比起直接列表相加，它更适合需要编辑、移除或重新处理消息的对话。

工具的参数只有地点。票价从本地表读取，不让模型自己填写价格。若用户说了两个有歧义的地点，实际应用应先请他确认。

## 先固定模型行为，验证工具真的执行

```python
def assistant(s: MessagesState):
    last = s["messages"][-1]
    if isinstance(last, ToolMessage):
        return {"messages": [AIMessage(content="查询结果：" + last.text)]}
    request = AIMessage(content="", tool_calls=[{
        "name": "price", "args": {"place": "科学馆"},
        "id": "call-demo-1", "type": "tool_call",
    }])
    return {"messages": [request]}

def make_agent(model_node):
    b = StateGraph(MessagesState)
    b.add_node("assistant", model_node)
    b.add_node("tools", ToolNode([price]))
    b.add_edge(START, "assistant")
    b.add_conditional_edges("assistant", tools_condition)
    b.add_edge("tools", "assistant")
    return b.compile()

agent = make_agent(assistant)
question = {"messages": [HumanMessage("科学馆出游一共多少钱？")]}
result = agent.invoke(question, {"recursion_limit": 8})
for message in result["messages"]:
    print(message.type, getattr(message, "tool_calls", None) or message.text)
```

`tools_condition` 检查最后一条 AI 消息是否包含工具调用。如果有，就走到名为 tools 的节点。ToolNode 执行 price，并将结果以 ToolMessage 返回。回到 assistant 后，第二次输出已经没有 tool_calls，条件边让图结束。

这里固定使用 call-demo-1 是为了手工核对**一次**请求。多轮系统要保证调用 ID 能唯一标识请求。模型可能在一次回复中同时提出多次调用，检查时要按 ID 将每条回执配回原请求。

## 用四条消息做一次断言

```python
human, request, receipt, final = result["messages"]
assert request.tool_calls[0]["id"] == receipt.tool_call_id
assert "90 元" in receipt.text
assert not final.tool_calls
print(final.text)
```

把问题改成“湖畔公园多少钱”，结果仍是科学馆，因为模型替身固定了工具参数。再把 assistant 里的地点改成湖畔公园，总价才变为 70 元。由此可以分别测试“参数正确吗”和“给定参数后工具算对了吗”。

## 可选实验：接入支持工具调用的聊天模型

先安装兼容的 `langchain-openai`，例如 `python -m pip install langchain-openai==1.8.9`。设置环境变量 `TRIP_MODEL` 为自己有权限调用且支持工具的模型 ID。在同一脚本末尾追加下方代码。输入密钥时不会回显。此操作会向模型服务发送问题和工具结果，可能产生费用。

```python
# 可选在线示例
import os
from getpass import getpass
from langchain_openai import ChatOpenAI

client = ChatOpenAI(model=os.environ["TRIP_MODEL"], api_key=getpass("Key: "))
with_tools = client.bind_tools([price])

def online(s):
    return {"messages": [with_tools.invoke(s["messages"])]}

real = make_agent(online)
answer = real.invoke(question, {"recursion_limit": 8})
print(answer["messages"][-1].text)
```

真实模型可能直接回答，也可能提出工具请求。对照上一节检查实际轨迹。如果业务规定所有价格都必须查询，应在程序里校验工具证据，或把查询接入固定流程。只写提示词无法证明模型真的查过。

**练习。** 分别使用科学馆、湖畔公园和不存在的“月球馆”。期望工具能返回 90 元、70 元和明确的缺失说明。测试时把模型提取正确地点、工具算对金额、最终回答忠于回执分开评分。

**官方延伸阅读**　[快速开始](https://docs.langchain.com/oss/python/langgraph/quickstart) · [模型工作流](https://docs.langchain.com/oss/python/langgraph/workflows-agents) · [工具接口](https://docs.langchain.com/oss/python/langchain/tools)
