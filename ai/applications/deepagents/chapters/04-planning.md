# 让任务清单真正有用

先写出三条有验收标准的待办，然后在代码里启用 write_todos。用一次拒绝实验区分“动作已处理”和“目标已达成”。

## 把目标拆成有证据的步骤

一份差的清单可能是“思考、认真处理、最终检查”。即使全部打勾，旁观者也不知道产物在哪里。把每一项写成可以复查的动作。

| 任务 | 能拿来核对的证据 |
|---|---|
| 核算场地与费用 | 报价工具返回分享厅、18 个座位、137 元 |
| 撰写并复核 | 草稿文件与校对回执 |
| 提交确认 | 审核决定与对应的写入回执 |

一项任务有三个常见进度值。pending 表示待处理，in_progress 表示正在处理，completed 表示这一步已完成。它们不负责表达所有业务结果，例如“拒绝”仍可能是一次已经处理完的确认。

## 显式启用清单中间件

```python
from deepagents import create_deep_agent
from langchain.agents.middleware import TodoListMiddleware
from club import Replay, AIMessage, todo

model = Replay(responses=[todo(0), AIMessage("先核算费用。")])
agent = create_deep_agent(model=model, middleware=[TodoListMiddleware()])
state = agent.invoke({"messages": [("user", "筹备一场读书会。")]})
print("write_todos" in model.names)
for item in state["todos"]:
    print(item["status"], item["content"])
```

会得到 True，第一项进行中，后两项待处理。`todo(0)` 是示例辅助函数，构造一条要求调用 write_todos 的 AIMessage。传入中间件使这个动作可用，模型是否主动选择它还要另行观察。

去掉中间件时，不应继续强迫模型发送一个不存在的工具名。可以回到第 2 章只打印工具清单，比较两次的差异。

## 更新进度时交出完整列表

```python
for i in range(4):
    action = todo(i).tool_calls[0]
    print(i, [t["status"] for t in action["args"]["todos"]])
```

观察第 0、1、2、3 次更新。旧步骤保持 completed，当前一步变成 in_progress，最后全部完成。这里每次给出完整列表。只传“第二步完成”这一行可能丢掉其余任务，不能假设工具会替你还原历史。

如果遇到费用超标，示例会在第一次查价后提前停止，不会继续制造一份假装已审核的正式稿。初始清单可能仍有未结束的事项，因此界面还要单独显示阻塞原因。

## 用拒绝路径检查完成度

```python
from club import session, decide, FINAL

app, cfg, inputs = session()
before = app.invoke(inputs, cfg)
after = decide(app, cfg, "reject")
print([t["status"] for t in after["todos"]])
print(FINAL in after["files"])
```

三个进度都是 completed，但最后一行是 False。“提交确认”已经发生，组织者选择拒绝。此时适合展示“审核已结束，草稿已保留”，不能展示“正式稿已生成”。

**练习。** 若用户的最终目标是“拿到正式稿”，把最后一条待办改为“确认正式稿可读取”。拒绝时应该保留什么状态？可以让该项保持待处理，同时用独立状态说明本次审核已拒绝。

**官方延伸阅读**　[内置中间件](https://docs.langchain.com/oss/python/langchain/middleware/built-in) · [清单界面](https://docs.langchain.com/oss/python/deepagents/frontend/todo-list) · [深度研究示例](https://docs.langchain.com/oss/python/deepagents/deep-research)
