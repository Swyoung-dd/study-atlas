# 人工审核、暂停与恢复

读者同意保存申请草稿之前，程序必须停下来。沿着一次拒绝和一次批准，观察检查点里保存了什么，哪些动作尚未发生。

## 把审核放在执行前

想象模型已经提出 `draft(book_id="B101")`。如果先执行再弹窗，用户点击取消也晚了。正确的等待位置是参数已确定、实际写入还没开始的那一刻。

```text
提出 draft(B101) → 暂停并展示编号、动作与影响
                      ├─ 拒绝 → 不运行写入工具
                      └─ 批准 → 重查资格 → 保存草稿 → 回执
```

本例没有“正式续借”工具。即使批准，改变的也只是当前进程里的草稿集合。把动作设计得足够具体有助于用户理解审批的后果。

## 指定哪些工具需要确认

实验文件中的 `make_agent` 注册了三种工具。lookup 和 find_rule 是查询，draft 是写入。下面是对应的中间件配置，已经集成到实验中。

```python
from langchain.agents.middleware import HumanInTheLoopMiddleware

review = HumanInTheLoopMiddleware(interrupt_on={
    "lookup": False,
    "find_rule": False,
    "draft": {"allowed_decisions": ["approve", "reject"]},
})
```

将它放在 `create_agent` 的 `middleware` 列表中，同时提供 checkpointer。暂停后，程序从检查点恢复同一条线程。离线示例选择内存实现，进程关闭后不能跨进程恢复。

## 检查中断对象，确认没有写入

下面手工运行一次。每次实验用新的线程 ID，让两个决定互不影响。`approve=False` 只用来设置回放模型最后一句话，真正是否执行工具由下一节的决策控制。

```python
from uuid import uuid4
from library_lab import make_agent, Reader, QUESTION

drafts = set()
agent = make_agent(drafts, approve=False)
config = {"configurable": {"thread_id": uuid4().hex}}
reader = Reader("r1")
state = agent.invoke({"messages": [("user", QUESTION)]}, config, context=reader)
pause = state["__interrupt__"][0].value
print(pause["action_requests"])
print(pause["review_configs"])
assert len(drafts) == 0
```

检查动作名称和图书编号。如果动作列表里有多条请求，界面应逐项展示，恢复时保持决策与请求的顺序一一对应。本节只有一个动作。

## 发送拒绝决定，再走一遍批准路径

```python
from langgraph.types import Command

decision = Command(resume={"decisions": [{"type": "reject"}]})
result = agent.invoke(decision, config, context=reader)
print(result["messages"][-1].text)
assert not drafts
```

这里发送 `Command(resume=...)`，沿用相同的配置与读者上下文。若把“同意”当成一条新提问发给另一个线程，就找不到此前等待的动作。

用完整脚本分别验证两条路径。脚本里的决定来自命令行模式，模拟两种用户选择。

```bash
python library_lab.py reject
python library_lab.py approve
```

两个进程在“等待审核”时草稿数都为 0。拒绝后仍为 0，批准后变为 1。第二次运行独立起了一次新的模拟请求，并没有把之前拒绝的申请重新打开。

## 如果等待期间又有人预约

假设模型查询时 B101 可以续借，用户十分钟后才批准，其间另一位读者提交了预约。批准表达了人的意愿，却无法保证业务条件仍然成立。`save_once` 因此会再次查询并验证条件。

**练习。** 重新执行第三节，在恢复前把内存表的 r1、B101 条目改为预约状态，再发送批准。可以在独立脚本里这样做。

```python
from unittest.mock import patch
from langgraph.types import Command
from library_lab import LOANS

resume = Command(resume={"decisions": [{"type": "approve"}]})
with patch.dict(LOANS, {("r1", "B101"): ("星空入门", 0, True)}):
    result = agent.invoke(resume, config, context=reader)
print(result["messages"][-2].content)
assert not drafts
```

退出 with 代码块会恢复原借阅表。请检查倒数第二条工具回执。回放模型的末句是预先写好的，可能与本次变化不一致。真实应用也应以持久化回执为准，使用事务保证资格检查与写入之间没有新的竞争。

**官方延伸阅读**　[人工介入](https://docs.langchain.com/oss/python/langchain/human-in-the-loop) · [中断与恢复](https://docs.langchain.com/oss/python/langgraph/interrupts) · [护栏](https://docs.langchain.com/oss/python/langchain/guardrails)
