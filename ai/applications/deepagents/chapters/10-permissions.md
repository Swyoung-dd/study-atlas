# 文件权限与工具边界

让助手修改工作稿，同时保护活动简报。亲手测试允许、拒绝和需要人确认的动作，弄清规则到底在哪一层生效。

## 从文件清单反推权限

读书会的初始需求由组织者提供，代理可以阅读，不能自行修改。工作稿可以编辑。正式稿要经过确认。外部消息发送不在这次任务范围内，因此实验没有发送工具。

在这套版本里，文件权限按声明顺序匹配，首条匹配规则生效，没有匹配时默认允许。只写一条“允许修改草稿”的规则，其他路径可能仍能写入。若要只允许几个目标，应在明确例外之后增加兜底拒绝。

## 对两个路径发起同一种请求

```python
from deepagents import FilesystemPermission, create_deep_agent
from club import Replay, AIMessage, ask, receipts

rules = [
    FilesystemPermission(["write"], ["/work/**"], "allow"),
    FilesystemPermission(["write"], ["/**"], "deny"),
]
model = Replay(responses=[
    ask("write_file", file_path="/work/note.md", content="工作稿"),
    ask("write_file", file_path="/brief.md", content="新要求"),
    AIMessage("两次试写结束。"),
])
out = create_deep_agent(model=model, permissions=rules).invoke(
    {"messages": [("user", "分别尝试两个位置。")]})
for m in receipts(out):
    print(m.name, m.text)
print(list(out["files"]))
assert "/work/note.md" in out["files"] and "/brief.md" not in out["files"]
```

同一个 write_file，对第一个路径生效，对第二个路径返回拒绝信息。这里故意没有预先创建 brief.md，从而排除“文件已存在”带来的干扰。判断写入是否成功时检查实际路径和内容。

## 区分路径规则和工具审核

```python
approval_rules = [
    FilesystemPermission(["write"], ["/final/**"], "interrupt"),
    FilesystemPermission(["write"], ["/work/**"], "allow"),
    FilesystemPermission(["write"], ["/**"], "deny"),
]
```

这个替代配置表达“写正式目录要暂停”。真正使用时，把它作为 permissions 传入，并配置检查点和线程。主项目选了另一种教学方式，只允许两条指定路径，再用 `interrupt_on` 拦截 write_file。前者按路径区分，后者按工具名区分。

如果只拦截创建文件的 write_file，已有文件仍可能通过 edit_file 等其他写入动作变化。生产方案必须覆盖所有可改变目标的操作。主项目的固定轨迹只能证明当前这条创建路径经过了批准。

## 哪些地方仍然需要独立检查

文件权限由内置文件工具的中间件执行。你自己写的 Python 函数、直接调用后端的代码和独立执行环境要分别限制。声明式子代理若自己提供了 permissions，应重新检查整套权限，因为独立配置会替换原来的规则。

把 `tools=[]` 理解为不给一个角色额外的业务工具。SDK 仍可能按配置提供文件等内置能力。检查真实可用工具、后端可达范围和访问规则才能确认边界。

**练习。** 将第二节两条规则顺序调换，先让所有写操作命中 deny。再运行时两个文件都不会创建，末尾原本的断言会失败。还原顺序后补一条工作区以外的测试路径。

**官方延伸阅读**　[权限规则](https://docs.langchain.com/oss/python/deepagents/permissions) · [文件后端](https://docs.langchain.com/oss/python/deepagents/backends) · [人工审批](https://docs.langchain.com/oss/python/deepagents/human-in-the-loop)
