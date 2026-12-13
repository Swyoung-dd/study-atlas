# 把长任务放进虚拟文件

一次对话里会出现邀请函初稿、同伴意见和几版修订。给它们稳定的文件位置，下一轮就能准确指出要读和修改哪一份。

## 分清消息、文件与真实磁盘

消息适合记录“这次用户说了什么”。文件适合保存“现在要继续编辑的稿件”。使用默认的 StateBackend 时，路径是代理虚拟文件系统中的名字。`/work/draft.md` 不代表电脑根目录真的有一个 work 文件夹。

| 路径 | 用途 | 何时变化 |
|---|---|---|
| /brief.md | 原始需求 | 组织者确认变更时 |
| /work/draft.md | 工作草稿 | 生成或修订时 |
| /final/invite.md | 审核过的版本 | 审核通过后 |
| /AGENTS.md | 通用写作约定 | 管理者维护时 |

在调用前就准备好输入文件，可以避免助手为了找人数而翻遍全部聊天记录。下面的实验用包里的文件转换辅助函数构造数据。它们属于当前版本的实现接口，升级时要运行测试确认兼容。

## 新建、局部替换，再读回来

```python
from deepagents import create_deep_agent
from club import Replay, AIMessage, ask, receipts, file_data_to_string

path = "/work/note.md"
model = Replay(responses=[
    ask("write_file", file_path=path, content="时间：周六\n地点：待定"),
    ask("edit_file", file_path=path, old_string="地点：待定", new_string="地点：分享厅"),
    ask("read_file", file_path=path),
    AIMessage("已完成演示。"),
])
agent = create_deep_agent(model=model)
state = agent.invoke({"messages": [("user", "确定地点后更新通知。")]})
for m in receipts(state):
    print(m.name, m.text)
print(file_data_to_string(state["files"][path]))
```

第一个工具创建文件。第二个工具只替换指定内容，保留时间。第三个工具读回实际结果。read_file 回执可能带有行号或范围说明，提取原始稿件时直接读取文件内容更加合适。

如果模板里有两个“待定”，只替换这个词很容易改错。用“地点：待定”作为精确片段，必要时带上上下两行。若工具说目标不存在，先重读最新版本，再构造替换内容。

## 先定位再读取，避免塞入无关材料

拿到一个陌生工作区时，先列目录，用文件名匹配缩小范围，再用正文检索找关键词。最后只读相关片段。下面给两个文件预置内容，观察每种工具的返回形状。

```python
from club import create_file_data

model = Replay(responses=[
    ask("ls", path="/"),
    ask("glob", pattern="*.md", path="/"),
    ask("grep", pattern="分享厅", path="/", output_mode="files_with_matches"),
    AIMessage("查询结束。"),
])
payload = {"messages": [("user", "哪份材料提到了分享厅？")],
           "files": {"/rooms.md": create_file_data("分享厅可容纳18人"),
                     "/books.md": create_file_data("请带一本书")}}
state = create_deep_agent(model=model).invoke(payload)
for r in receipts(state):
    print(r.name, r.text)
```

ls 和 glob 都能列出两份资料。grep 根据内容找到 rooms.md。注意“出现了分享厅”只说明这份文件相关，判断是否适用还要读它的具体条文和更新时间。

## 处理文件和答复不一致的情况

回到主项目。待审核时，工作草稿有正文，正式稿还不存在。拒绝后草稿继续保留。批准后才能看到两个路径，并且内容一致。在实际系统中，最好再保存版本号或摘要，确保审批对象没有被调换。

**练习。** 在第二节中把 old_string 改为“地点：未知”。检查 edit_file 回执和最终正文。即使最后一条模拟回复仍然写着“已完成演示”，文件也可能没有改变。判断成功要看工具结果和产物。

**官方延伸阅读**　[文件工具](https://docs.langchain.com/oss/python/deepagents/tools) · [后端](https://docs.langchain.com/oss/python/deepagents/backends) · [上下文管理](https://docs.langchain.com/oss/python/deepagents/context-engineering)
