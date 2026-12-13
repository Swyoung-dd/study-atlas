# 工作流、MCP 与多智能体

当规则更复杂时，先判断你想控制的是执行顺序、工具连接方式，还是多个任务之间的分工。这三类问题各有不同的解决方法。

## 从 Agent 转向显式工作流

现在新增一条要求。查不到本人的借阅记录时直接结束，不再进入续借资格判断。你当然可以在提示词里写一遍，但这种固定的先后关系也可以由程序明确控制。

如果只有两个步骤，一条 Python 的 if 就能表达。需要保存执行位置、观察节点、组合多条分支时，LangGraph 的 StateGraph 可以把每个步骤的输入与输出显式列出来。

```text
START → 查记录 ─┬─ 无记录 → END
                └─ 有记录 → 判资格 → END
```

节点读取共享状态并返回需要更新的字段。边决定下一站。条件边读取状态做路由。图编译完成后，同样可以用 `invoke` 运行。

## 写一个可以独立运行的图

本例用普通 Python 规则判断资格。对于已知且精确的条件，不需要额外支付一次模型调用的成本。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from library_lab import inspect_loan

class State(TypedDict, total=False):
    reader: str
    book: str
    loan: dict
    eligible: bool

def read_loan(s):
    return {"loan": inspect_loan(s["reader"], s["book"])}

def decide(s):
    row = s["loan"]
    return {"eligible": row["times"] < 1 and not row["reserved"]}

def route(s):
    return "decide" if s["loan"]["status"] == "found" else END

builder = StateGraph(State)
builder.add_node("read", read_loan)
builder.add_node("decide", decide)
builder.add_edge(START, "read")
builder.add_conditional_edges("read", route, ["decide", END])
builder.add_edge("decide", END)
graph = builder.compile()

for book in ["B101", "B202", "B303"]:
    s = graph.invoke({"reader": "r1", "book": book})
    print(book, s.get("eligible", "无本人记录"))
```

结果依次是 True、False、无本人记录。第三种情况没有执行 decide，因而没有 eligible 字段。使用 `get` 的默认值保留了“没有判断”的含义。读者字段在这里由测试代码提供，接入真实界面时要由服务端确定。

## MCP 解决工具接入问题

前面所有工具都和程序在同一进程。如果馆藏检索由另一套服务提供，双方可以约定普通 HTTP 接口，也可以使用模型上下文协议（MCP）描述和发现工具。

MCP 客户端连接服务端，读取它公布的工具名称和输入结构。适配器将这些工具转换为 LangChain 可使用的对象。下面仅演示接口形状，需要另行安装 `langchain-mcp-adapters`，并准备自己有权访问的 MCP 服务。离线实验不依赖它。

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

async def catalog_tools(url: str):
    client = MultiServerMCPClient({
        "catalog": {"transport": "http", "url": url}
    })
    tools = await client.get_tools()
    return [t for t in tools if t.name == "search_catalog"]
```

从服务发现工具后仍应检查描述、参数、权限和返回值，限制可用工具列表。不要把读者聊天内容直接作为服务地址，也不要因为连接成功就开放全部写入能力。

## 哪些任务值得拆成多个 Agent

假设读者想找三本天文入门书，并了解借阅资格。推荐任务需要比较书目和阅读难度，资格任务需要访问私人借阅信息。两者的上下文与权限差别较大，可以考虑分别处理。

| 情形 | 优先尝试 |
|---|---|
| 输入编号，得到可续借或不可续借 | 普通函数或固定图 |
| 问法多样，需要在少量工具中选择 | 单个 Agent |
| 想复用外部馆藏查询 | 工具适配器或 MCP |
| 不同任务需隔离上下文和工具权限 | 先独立模块，再评估多个 Agent |

多智能体系统常见做法包括由主代理调用子代理，或在满足条件后转交当前任务。拆分会增加调用费用、信息传递和出错点。先明确每个模块可以读什么、返回什么、由谁对结果负责。

**练习。** 如果只有“阅览室几点开”一个问题，应该把它交给几个 Agent？一张可靠的开放时间表和一个查询函数就能解决。增加复杂度前，先找出现在的实现具体错在哪里。

**官方延伸阅读**　[图 API](https://docs.langchain.com/oss/python/langgraph/graph-api) · [MCP](https://docs.langchain.com/oss/python/langchain/mcp) · [多智能体](https://docs.langchain.com/oss/python/langchain/multi-agent/index)
