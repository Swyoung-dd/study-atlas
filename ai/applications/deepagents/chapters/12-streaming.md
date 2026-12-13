# 流式展示与进度追踪

把一次长任务拆成界面能读懂的事件。读者需要知道当前在做什么、哪一步等他处理，以及提交后能否拿到文件。

## 从流事件中挑出关键步骤

使用 invoke 可以等待一次结果，使用 stream 则可以在运行中观察状态更新。下面先过滤掉部分内部中间件事件，只看模型决定、工具执行与中断。

```python
from club import session

agent, cfg, inputs = session()
for part in agent.stream(inputs, cfg, stream_mode="updates", version="v2"):
    for node, delta in part["data"].items():
        if node == "__interrupt__":
            print("等待审核", delta[0].value["action_requests"][0]["name"])
        elif node == "model" and delta:
            for m in delta.get("messages", []):
                print("提出请求", [c["name"] for c in getattr(m, "tool_calls", [])])
        elif node == "tools" and delta:
            for m in delta.get("messages", []):
                print("工具回执", m.name, m.status)
```

留意最后一次 write_file。你能看到模型提出请求和等待审核，却不会在恢复前看到写入成功。若界面一收到请求就显示“已保存”，它会比真实进度早一步。

## 观察子代理的执行范围

```python
agent, cfg, inputs = session()
for part in agent.stream(inputs, cfg, stream_mode="updates",
                         subgraphs=True, version="v2"):
    if part["ns"]:
        print(part["ns"], list(part["data"]))
print("当前待审数", len(agent.get_state(cfg).interrupts))
```

ns 代表命名空间。来自子图的事件通常带有任务标识，根图事件的命名空间为空。不要把本次随机生成的路径硬编码成角色名。若要在界面标注“校对员”，把原任务请求的 subagent_type、调用 ID 和实际子任务轨迹关联起来。

主代理的工具消息里已经能看到子任务结论。展示完整子代理消息时容易把同一结果重复显示，设计界面时可以默认折叠子任务，只提供必要的来源与结果。

## 为什么选用 stream 的 v2 格式

这里使用 `stream(..., version="v2")`，通过 type、ns、data 读取事件。updates 适合看单节点增量，values 适合核对合并后的状态。messages 可以消费模型消息块，是否真正逐字输出还取决于所选模型。

你也可能在示例中看到 `stream_events(..., version="v3")` 和 `stream.subagents`。本书锁定的 LangGraph 1.3.3 在调用该旧接口时会发出弃用警告，因此可运行示例采用前面的 stream 接口。两种 API 的版本号不能直接比较大小来决定使用哪一个。

## 如何设计组织者看到的界面

| 看到的信号 | 可以显示的文案 |
|---|---|
| find_room 请求 | 正在核算人数和费用 |
| 报价状态 over_budget | 分享厅超出预算，请修改条件 |
| edit_file 成功且能读回草稿 | 草稿已生成 |
| 正式稿写入中断 | 请核对通知内容 |
| 写入成功且内容相符 | 正式稿已保存，尚未发送 |

真实应用中浏览器可能断线。重连时先用线程和检查点恢复当前状态，再接着订阅。不要仅依赖动画和浏览器里保存的最后一个事件。使用事件 ID 或工具调用 ID 去重，避免重连后重复显示一份报价。

**练习。** 将第一节的 session 改成 `session(20, 140)`。预期只有计划和场地查询等早期步骤，没有 task 和写文件请求。页面需要显示容量不足，不能停留在“正在审核”。

**官方延伸阅读**　[流式输出](https://docs.langchain.com/oss/python/deepagents/streaming) · [前端接入](https://docs.langchain.com/oss/python/deepagents/frontend/overview) · [子任务界面](https://docs.langchain.com/oss/python/deepagents/frontend/subagent-streaming) · [事件迁移](https://docs.langchain.com/oss/python/migrate/event-streaming)
