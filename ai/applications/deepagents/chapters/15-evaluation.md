# 评审标准、自动修订与测试

“这份通知写得好吗”很难稳定复现。把质量要求拆成能直接计算的事实、需要阅读判断的表达和必须满足的流程约束。

## 用三种办法检查同一份稿件

事实包括人数、时间、场地和总价。先从活动简报和工具回执建立独立参照，再与通知比对。表达包括费用是否容易误读、读者是否清楚要带什么。让人或评审模型逐条说明理由。流程则直接查状态，看正式文件是不是在批准之后才出现。

```python
from club import session, DRAFT, FINAL, file_data_to_string

app, cfg, inputs = session()
before = app.invoke(inputs, cfg)
draft = file_data_to_string(before["files"][DRAFT])
expected = ["周六 14:00", "分享厅", "12 人", "预计总费用 137 元"]
missing = [item for item in expected if item not in draft]
print("缺少字段", missing)
assert not missing and FINAL not in before["files"]
```

这是一项简单的回归检查，适合固定模板。若文章同时写了“预计总费用 137 元”和“请每人交 137 元”，关键词检查仍可能通过。更严格的实现要解析结构化字段，另外检查前后矛盾。

## 用 RubricMiddleware 模拟两轮修订

本节让撰稿角色先只写“137 元”，评审者指出金额口径不清，再提交“活动总价 137 元”。两边都使用固定响应，SDK 负责执行评审和反馈循环。

```python
from deepagents import RubricMiddleware, create_deep_agent
from club import Replay, ask, AIMessage

criterion = "明确说明费用是活动总价"
grader = Replay(responses=[
    ask("GraderResponse", result="needs_revision", explanation="补充费用口径",
        criteria=[{"name": criterion, "passed": False, "gap": "写明总价"}]),
    ask("GraderResponse", result="satisfied", explanation="已写明总价",
        criteria=[{"name": criterion, "passed": True}]),
])
writer = Replay(responses=[AIMessage("137 元。"), AIMessage("活动总价 137 元。")])
events = []
rubric = RubricMiddleware(model=grader, max_iterations=2, on_evaluation=events.append)
agent = create_deep_agent(model=writer, middleware=[rubric])
out = agent.invoke({"messages": [("user", "简述费用。")], "rubric": criterion})
print([e["result"] for e in events])
print(out["messages"][-1].text)
```

预期输出依次包括 needs_revision 和 satisfied。第一轮反馈让主代理重新作答，第二轮确认标准已经满足。`max_iterations=2` 给评审设置上限。触发评审需要在调用状态里传入 rubric，仅仅挂上中间件不代表每轮对话都会启动评审。

## 如何看待评审没有通过

评审本身也可能失败。真实应用中可能看到评审提出修改意见、达到迭代上限、标准不可满足或评审模型调用失败。此时输出里可能仍然有一段通顺的答复。应用应检查评审事件或终态，不应只凭 messages 的最后一条宣布合格。

将“标题是否清楚”“有没有写明活动总价”“有没有虚构已预订”分别作为可检查标准。评审意见可以指出表达问题，无法代替数据库回执或人的正式批准。

## 建立一组有反例的测试

| 改动 | 期望行为 |
|---|---|
| 人数从 10 改为 11 | 切换场地，重新核算 |
| 总预算从 137 降到 136 | 提示超支，不能提交正式稿 |
| 审核被拒绝 | 保留工作稿，正式路径为空 |
| 写入后重复批准 | 不应重复执行提交 |
| 新开一条无关线程 | 看不到上一期的临时草稿 |

**练习。** 构造一份金额正确却写成“已经预订”的通知。给它增加一条独立标准“没有预订回执时不得宣称预订成功”。如果只有总费用这一条标准，原评审会漏掉什么？

真实模型测试还要重复跑几轮，统计选对工具、抽对人数、使用正确证据和未越过审批的比例。固定回放的通过率只能说明框架路径稳定。

**官方延伸阅读**　[评分与修订](https://docs.langchain.com/oss/python/deepagents/rubric) · [自动化测试](https://docs.langchain.com/oss/python/langchain/test) · [故障处理](https://docs.langchain.com/oss/python/deepagents/fault-tolerance)
