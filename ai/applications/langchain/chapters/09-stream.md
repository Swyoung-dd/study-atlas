# 流式响应与中间件

“正在查询”和“已经查到”之间隔着一次真实的工具执行。让界面显示正确的进度，也让程序能够在关键步骤前后检查结果。

## 分清模型文本、步骤更新和自定义事件

一本书要先查借阅，再查规则。用户如果几秒钟看不到反馈，可能会重复提交。可以给他显示进度，但不能把模型正在生成的参数当成执行结果。

| stream_mode | 典型内容 | 合适的用途 |
|---|---|---|
| updates | 某个节点产生的状态更新 | 展示已完成的模型步骤或工具回执 |
| messages | 消息块和元数据 | 逐步展示可公开的答案文本 |
| custom | 程序主动写出的事件 | 告知已检索多少份材料等自定义进度 |

以下代码统一使用 `version="v2"`。外层事件的 `type` 指明类别，`data` 才是对应的载荷。不同模式下内部结构不同，不能都按字符串拼接。

## 打印完整的步骤顺序

把以下代码存为 examples 里的 `watch.py`。使用只读查询，避免中断审批影响观察。

```python
from langchain.agents import create_agent
from langchain.messages import AIMessage
from library_lab import Reader, Replay, call, lookup

model = Replay(responses=[
    call("lookup", {"book_id": "B101"}),
    AIMessage("记录已返回。"),
])
agent = create_agent(model, tools=[lookup], context_schema=Reader)
payload = {"messages": [("user", "查一下 B101")]}
for event in agent.stream(payload, context=Reader("r1"),
                          stream_mode="updates", version="v2"):
    for node, change in event["data"].items():
        print(node, change)
```

正常路径中先看到 model，再看到 tools，最后又是 model。第一条 model 更新只表示模型提出请求。tools 更新中要进一步检查回执，确认是找到、未找到还是报错。最后一条 model 更新提供面向读者的总结。

## 展示文本时过滤内部消息

需要同时处理步骤和回答时，可以订阅多个模式。以下代码接在上例之后。模型替身可能一次交出整条消息，真实流式模型才会表现出连续生成的效果。

```python
for event in agent.stream(payload, context=Reader("r1"),
                          stream_mode=["messages", "updates"], version="v2"):
    if event["type"] == "messages":
        chunk, metadata = event["data"]
        if (metadata.get("langgraph_node") == "model"
                and chunk.type in {"ai", "AIMessageChunk"}
                and not getattr(chunk, "tool_calls", None)):
            print(chunk.text, end="", flush=True)
    elif event["type"] == "updates":
        print("步骤", list(event["data"]))
```

上例用于观察事件。复杂 Agent 的中间模型也可能先说一段话，再发起工具调用。如果需要保证只展示最终答复，应当划分专门的输出节点或先缓冲到确认结束。不要把原始工具参数、借阅记录和调试事件直接发送给公开页面。

## 用中间件集中处理共同行为

如果每个工具都手写日志和重试，会有很多重复逻辑。中间件可以在模型调用前后或工具执行周围加入统一动作。下面只记录工具名和耗时，原始返回值仍然交还给运行时。

```python
from time import perf_counter
from langchain.agents.middleware import wrap_tool_call

@wrap_tool_call
def timing(request, handler):
    start = perf_counter()
    try:
        return handler(request)
    finally:
        elapsed = (perf_counter() - start) * 1000
        print(request.tool_call["name"], round(elapsed, 1), "ms")

observed = create_agent(model, tools=[lookup], context_schema=Reader,
                        middleware=[timing])
observed.invoke(payload, context=Reader("r1"))
```

`handler(request)` 会继续执行下一个环节。调用两次可能执行两次工具。对暂时性读取错误可以有上限地重试，对写入超时要先查明上次操作是否已提交。

**练习。** 把查询者换成 r2。步骤仍然可能是 model、tools、model，但相同的步骤顺序意味着相同的业务结果吗？检查 tools 的 `not_found`，再给界面写一条不会误导读者的状态说明。

**官方延伸阅读**　[流式输出](https://docs.langchain.com/oss/python/langchain/streaming) · [中间件](https://docs.langchain.com/oss/python/langchain/middleware/overview) · [自定义中间件](https://docs.langchain.com/oss/python/langchain/middleware/custom)
