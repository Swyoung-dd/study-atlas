# 多轮对话、状态与记忆

读者先问 B101，又问“那它能续几次”。我们需要记住上一本书，同时保证另一位读者不会继承这段历史。

## 把不同寿命的信息分开

| 数据 | 放在哪里 | 为什么 |
|---|---|---|
| 本次请求的已认证读者 | Runtime context | 每次调用都由应用传入 |
| 当前对话提到的 B101 | 会话状态 State | 同一对话的后续问题需要它 |
| 对话进行到哪一步 | Checkpointer | 暂停或下轮调用时找回状态 |
| 希望答复简短 | 跨会话 Store | 获得同意后可用于下一次对话 |
| 是否刚有人预约 | 借阅系统 | 随时会变化，行动前重新查询 |

最容易犯的错误是把身份和事实都塞进对话摘要。读者上周问过 B101，不代表今天还借着它。历史帮助解释“它”，实时记录才决定现在能做什么。

## 用 thread_id 找回同一个对话

下面代码直接运行。内存检查点在进程结束后消失，很适合观察同一个 Agent 的多次调用。

```python
from langchain.agents import create_agent
from langchain.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from library_lab import Replay

model = Replay(responses=[AIMessage("收到 B101"), AIMessage("我来查规则")])
agent = create_agent(model, tools=[], checkpointer=InMemorySaver())
a = {"configurable": {"thread_id": "reading-a"}}
b = {"configurable": {"thread_id": "reading-b"}}

agent.invoke({"messages": [("user", "我想问 B101")]}, a)
agent.invoke({"messages": [("user", "它能续几次？")]}, a)
print([m.text for m in agent.get_state(a).values["messages"]])
print(agent.get_state(b).values.get("messages", []))
```

a 里能看到两问两答，b 里没有消息。这里检验的是消息保存与隔离，不能证明模拟模型理解了“它”。启用检查点后，通常只需提交本轮新增消息。把全部历史再传一次可能产生重复。

`thread_id` 是定位会话的键。服务端应校验这个会话是否归当前用户所有。不同读者即便恰好知道相同的 ID，也不能自动获得访问权限。

## 用 Store 保存跨会话偏好

读者主动要求“以后答复短一些”，才有理由跨会话记住偏好。为了看清查询维度，先直接操作内存存储。

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
namespace = ("readers", "r1", "preferences")
store.put(namespace, "style", {"length": "brief"})
print(store.get(namespace, "style").value)
print(store.get(("readers", "r2", "preferences"), "style"))
store.delete(namespace, "style")
```

第一个读取结果是简短偏好，第二个是 None。把 `store=store` 传给 `create_agent` 后，工具可以通过运行时访问它。数据不会因为保存过就自动出现在每次模型输入里，仍然需要选择和注入。

## 历史太长时如何处理

聊天越久，每次模型调用携带的历史就越多。可以保留最近几轮原文，把较早的对话压缩成摘要，或者只检索当前需要的偏好。删减时要保留工具请求与工具回执的配对，不能只剩孤立的回执。

例如摘要可以写“读者正在询问 B101，尚未办理续借”。不应写“B101 一直允许续借”。前者描述讨论主题，后者把会过期的判断固化了。

**练习。** 把第二次调用的配置换成 b，打印两个会话的消息长度。预期各为 2。再重启 Python 进程，尝试直接读取旧会话，解释为什么长期运行的服务要换用持久化检查点并制定清理策略。

**官方延伸阅读**　[短期记忆](https://docs.langchain.com/oss/python/langchain/short-term-memory) · [长期记忆](https://docs.langchain.com/oss/python/langchain/long-term-memory) · [上下文工程](https://docs.langchain.com/oss/python/langchain/context-engineering)
