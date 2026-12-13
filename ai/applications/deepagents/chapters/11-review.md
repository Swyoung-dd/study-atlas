# 人工审核、中断与恢复

当审核按钮出现时，草稿和正式稿分别在哪里？沿着一次完整调用，找到暂停前、等待中和恢复后的三组证据。

## 创建代理时约定审核动作

主程序创建代理时传入 `checkpointer=InMemorySaver()`，同时把下面的配置作为 interrupt_on 参数。先单独读懂它。

```python
policy = {
    "write_file": {"allowed_decisions": ["approve", "reject"]}
}
```

允许的选择只有批准与拒绝。本项目先对已有模板使用 edit_file 得到草稿，创建正式稿时才调用 write_file。生产环境如果还允许直接编辑正式文件，需要一并覆盖那些入口。

一个重要约定是“人确认的内容必须和最终执行的内容相同”。因此展示给组织者的审核请求应该包含动作名、实际路径和完整正文，不能只展示“助手想继续”。

## 在恢复前检查请求

```python
from club import session, FINAL, DRAFT, file_data_to_string

agent, cfg, inputs = session()
before = agent.invoke(inputs, cfg)
pause = before["__interrupt__"][0].value
request = pause["action_requests"][0]
print(request["name"], request["args"]["file_path"])
print(request["args"]["content"])
print(pause["review_configs"])
assert FINAL not in before["files"]
assert request["args"]["content"] == file_data_to_string(before["files"][DRAFT])
```

这里使用默认 invoke 返回格式，等待中的信息位于 `__interrupt__`。检查点把线程当前状态保留下来。提议写入正式稿这条 AI 消息已经存在，工具还没有真正执行。此时结束进程会丢失内存检查点。

## 恢复同一个线程

```python
from langgraph.types import Command
from club import receipts

resume = Command(resume={"decisions": [{"type": "approve"}]})
after = agent.invoke(resume, cfg)
saved = file_data_to_string(after["files"][FINAL])
print(saved)
print([(r.name, r.status) for r in receipts(after) if r.name == "write_file"])
assert saved == request["args"]["content"]
```

恢复时继续使用原来的 cfg。若丢失原线程 ID，程序就无法定位上次等待的动作。直接发送一句“我同意”属于普通对话输入，不能替代结构化的恢复指令。

这段代码是最小原理演示。主项目的 `decide` 还检查是否只有一个待审动作、工具名与路径是否符合预期，以及待写内容和草稿是否一致。多动作应用还要核对每条请求与对应决定的顺序。

## 重新走一条拒绝路径

```python
from club import decide

other, cfg2, inputs2 = session()
other.invoke(inputs2, cfg2)
rejected = decide(other, cfg2, "reject")
print([m.status for m in receipts(rejected) if m.name == "write_file"])
print("草稿", DRAFT in rejected["files"], "正式稿", FINAL in rejected["files"])
```

审批拒绝对应的工具回执状态是 error。此处代表组织者主动拒绝，应正常结束，不做自动重试。草稿仍然存在，可以继续安排修订。审核通过也只在虚拟文件系统写入通知，没有发送给参与者。

**练习。** 假设等待期间报名人数从 12 人增至 13 人，旧稿还能直接通过吗？新费用是 65 + 13 × 6 = 143 元，已超过原来的 140 元。需要作废旧审批，重新核价并更新版本。本例未接入实时报名表，实际系统要在提交环节补足这个检查。

**官方延伸阅读**　[人工审核](https://docs.langchain.com/oss/python/deepagents/human-in-the-loop) · [中断与恢复](https://docs.langchain.com/oss/python/langgraph/interrupts) · [线程与检查点](https://docs.langchain.com/oss/python/langgraph/persistence)
