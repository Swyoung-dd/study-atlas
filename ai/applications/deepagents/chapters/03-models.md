# 模型、系统提示与工具绑定

把一句笼统的“帮我安排一下”改成可以检查的输入输出约定。看清哪些行为依赖模型，哪些由程序负责。

## 提示词里应该写什么

“你是优秀的活动策划”给了角色，却没有说明需要交付什么。对读书会任务，可以把目标、依据、交付位置和停止条件写清楚。

```text
目标：准备一份能交给组织者核对的读书会通知。
依据：人数和时间来自活动简报，场地及总价必须查报价工具。
输出：写明时间、地点、人数和活动总金额，保留草稿。
停止：容量不足、预算超标或时间缺失时说明原因。
边界：不预订、不发送；正式稿需要组织者批准。
```

真实运行中，这些要求会与框架加入的工具使用说明一同影响模型。只有“禁止发送”这句话仍然不够。本例从一开始就没有注册任何发送工具。

## 观察工具请求的形状

模型调用工具时要说清工具名、参数和本次请求编号。下面构造一条消息并查看其结构。

```python
from club import ask, find_room

request = ask("find_room", people=12, budget=140)
call = request.tool_calls[0]
print(call["name"], call["args"], call["id"])
print(find_room.invoke(call["args"]))
```

ask 只构造消息，下一行对工具调用 invoke 才算出价格。在完整的 Agent 循环中，运行时负责执行并把结果带回去。遇到两个并发请求时，应使用调用编号配对，避免把不同人数的结果混在一起。

## 模型能力会改变运行方式

本地替身的 bind_tools 记录了工具列表，回答来自给定序列。真实聊天模型需要理解工具结构、选择工具并输出正确参数。选择时可以用三条探针问题测试能力。

| 问题 | 想观察的行为 |
|---|---|
| 12 人，140 元够吗 | 选择报价工具，参数里没有多余字段 |
| 人数还不确定，能帮我算吗 | 先询问人数，不随意补全 |
| 20 人，预算不限 | 工具明确无场地后，不编造可用房间 |

不同服务商对工具调用、长上下文、多模态输入的支持不同。Deep Agents 的 Harness Profile 可以按模型或提供商调整工具暴露和提示指令。开始时使用默认配置，遇到差异先检查实际绑定的工具和服务商能力，再决定是否需要定制 Profile。

## 可选实验：换成真实聊天模型

此段会调用外部模型并可能计费。只提交虚构数据。先运行 `python -m pip install langchain-openai==1.8.9`，再执行下面的独立文件。使用你有权调用且支持工具的模型 ID。不要把密钥写进仓库。

```python
# 可选在线示例
from getpass import getpass
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from club import find_room, receipts

model = ChatOpenAI(model=input("模型 ID：").strip(), api_key=getpass("Key："))
agent = create_deep_agent(
    model=model, tools=[find_room],
    system_prompt="必须调用 find_room 得到报价。信息缺失时先询问。只读，不发送。",
)
result = agent.invoke({"messages": [("user", "12 人读书会，140 元够吗？")]},
                      {"recursion_limit": 60})
print([(m.name, m.text) for m in receipts(result)])
print(result["messages"][-1].text)
```

**练习。** 把三条探针分别交给模型，记录工具请求、回执和最终答复。如果报价没调用却猜中 137 元，金额这一项碰巧正确，来源这一项仍不通过。

**官方延伸阅读**　[模型选择](https://docs.langchain.com/oss/python/deepagents/models) · [定制代理](https://docs.langchain.com/oss/python/deepagents/customization) · [模型配置档案](https://docs.langchain.com/oss/python/deepagents/profiles)
