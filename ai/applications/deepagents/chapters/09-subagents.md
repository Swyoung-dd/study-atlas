# 分工协作与子代理

把校对工作交给一位只看稿件和报价的助手。用工具轨迹观察它收到什么、交回什么，以及为什么多叫一个代理并不会自动让答案更可靠。

## 先写委派说明，再注册角色

“帮我看一下”没有明确的验收范围。一个可核对的委派可以写成“核对通知里的时间、人数、场地与总价。返回不一致的字段和依据。不要直接改稿，不要对外发送。”

声明式子代理通常用 name 标识角色，description 告诉主代理何时调用，system_prompt 告诉子代理如何完成工作。tools 决定额外提供哪些业务工具，model 可以按角色单独选择。

```python
from club import Replay, AIMessage, ask, create_deep_agent, receipts

editor = {
    "name": "proofreader",
    "description": "核对通知与报价是否一致",
    "system_prompt": "只报告不一致字段和依据。不要改文件。",
    "tools": [],
    "model": Replay(responses=[AIMessage("总价应为 137 元，草稿写了 127 元。")]),
}
supervisor = Replay(responses=[
    ask("task", subagent_type="proofreader",
        description="草稿写总价127元，报价为137元。请核对。"),
    AIMessage("收到校对意见。"),
])
app = create_deep_agent(model=supervisor, subagents=[editor])
state = app.invoke({"messages": [("user", "校对读书会通知")]})
print([(m.name, m.text) for m in receipts(state)])
```

这里真正执行的是 SDK 的 task 委派，校对结论是预先写好的。把两个价格都改成 137，替身仍会指出那条旧错误。此实验只说明委派能抵达正确角色、结果能回到主代理。要检查计算正确性，可以直接交给第 5 章的确定性函数。

## 独立上下文和共享文件是两回事

默认隔离模式下，不要假设子代理读过主代理的整段历史。给它必要的事实、可访问的文件位置和明确的交付格式。例如“核对 /work/draft.md 与报价中的 137 元，返回差异，不修改原文”。

如果两个角色能访问相同的文件后端，它们仍可能读写同一份材料。对话上下文隔离不等于数据访问隔离。两个子任务需要同时写文件时，可以分别写入 /checks/price.md 和 /checks/time.md，再由主代理合并。

当任务强依赖现有对话时，可研究声明式子代理的 fork 模式。它继承更多父级上下文，也意味着更多信息进入子任务。能用几行要求讲清楚时，先尝试隔离模式。

## 怎么验证任务走到了子代理

```python
from club import session

agent, cfg, inputs = session()
result = agent.invoke(inputs, cfg)
delegation = next(c for m in result["messages"]
                  for c in getattr(m, "tool_calls", []) if c["name"] == "task")
answer = next(m for m in receipts(result) if m.tool_call_id == delegation["id"])
print(delegation["args"]["subagent_type"])
print(delegation["args"]["description"])
print(answer.text)
```

从三项证据检查委派。角色名应当对应 proofreader，任务描述里应当有校对所需的价格和草稿，返回意见应当能对应这次具体请求。如果委派消息只有“见前文”，先检查输入缺口。

## 同步、动态、异步如何选择

这期只有一份通知，主代理必须拿到校对结果才能继续，用一次同步 task 即可。下个月若要核对几十份材料，可以考虑按材料拆分，限制一次并行数量，让程序按编号合并结果。

官方的动态子代理机制允许从解释器代码中使用循环、条件和批量分发，需要相应的解释器支持。异步子代理则可在独立的服务线程上执行，适合不必阻塞主任务的长期工作，使用时还要处理查询状态、取消和结果过期。这里没有部署这两种额外环境。

**练习。** 活动时间和总价两处都要核对，一段普通函数能完成时是否还要新增两个代理？先测单次核对效果。独立阅读不同资料、上下文过长或验收标准差异明显时，分工才更有价值。

**官方延伸阅读**　[子代理](https://docs.langchain.com/oss/python/deepagents/subagents) · [动态分发](https://docs.langchain.com/oss/python/deepagents/dynamic-subagents) · [异步任务](https://docs.langchain.com/oss/python/deepagents/async-subagents)
