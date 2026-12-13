# 选择存储后端与共享范围

一次试写、跨天继续、每月复用规则，三者对保存范围的要求不同。用两个会话验证数据究竟保存在什么地方。

## 先问数据应该活多久

| 后端 | 适合放什么 | 数据边界 |
|---|---|---|
| StateBackend | 本次活动的简报与草稿 | 图状态，随线程和检查点管理 |
| FilesystemBackend | 需要用本地编辑器打开的资料 | 指定磁盘目录与进程权限 |
| StoreBackend | 多次活动复用的规则 | 由命名空间和底层 Store 决定 |
| CompositeBackend | 多种寿命的文件共存 | 按路径选择具体后端 |

同一个线程能否在下一轮继续，取决于状态是否被保存。不同线程能否看到同一份规则，取决于是否使用共享存储与相同命名空间。服务重启后数据是否存在，还要看底层介质有没有持久化。

## 在临时目录中做一次真实磁盘实验

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from deepagents.backends import FilesystemBackend

with TemporaryDirectory() as folder:
    disk = FilesystemBackend(root_dir=folder, virtual_mode=True)
    result = disk.write("/draft.txt", "周六 14:00")
    assert not result.error
    print((Path(folder) / "draft.txt").read_text(encoding="utf-8"))
    print(disk.read("/draft.txt").file_data["content"])
```

两行输出相同。第一行从 Python 的磁盘路径读，第二行从后端虚拟路径读。退出 with 后临时目录由 Python 清理。本例直接调用后端，便于看清路径映射。它没有经过代理的文件工具权限中间件。

使用真实目录时只提供为本任务建立的工作目录。虚拟路径映射不能代替操作系统隔离、服务身份和访问控制。处理来源不明的可执行内容时要另外考虑沙箱。

## 让共享规则跨线程可见

假设每期读书会都要求“使用整场总费用”。把这条规则放到 /shared/，其他临时材料仍保存在各自的状态里。

```python
from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend
from langgraph.store.memory import InMemoryStore
from club import Replay, AIMessage, ask, InMemorySaver, receipts

store = InMemoryStore()
backend = CompositeBackend(
    default=StateBackend(),
    routes={"/shared/": StoreBackend(namespace=lambda rt: ("demo", "book-club"))},
)
path = "/shared/style.md"
model = Replay(responses=[
    ask("write_file", file_path=path, content="费用写整场总价。"),
    AIMessage("第一期结束。"),
    ask("read_file", file_path=path),
    AIMessage("第二期读完规则。"),
])
agent = create_deep_agent(model=model, backend=backend, store=store,
                          checkpointer=InMemorySaver())
for thread in ["march", "april"]:
    cfg = {"configurable": {"thread_id": thread}}
    out = agent.invoke({"messages": [("user", "处理写作约定。")]}, cfg)
    print(thread, receipts(out)[0].text)
```

第二个会话可以读回第一个会话写入的规则。共享来自同一个 Store 和命名空间，和会话名称相似无关。这里是内存 Store，关闭进程就会消失。

## 避免把所有用户放进一个共享抽屉

实验中的固定命名空间只适合一组虚构读者。多组织系统应从已认证的运行上下文构造命名空间，例如按组织、社团和使用目的分层。用户可以提出“请参考上一期的约定”，但不能靠一句话取得另一个社团的资料。

**练习。** 把上节 path 换成 `/work/style.md`，保持两条不同线程。第二次读取应找不到第一期的文件。再把两次调用改为同一个线程，检查回执列表的最后一项，观察文件是否保留。

**官方延伸阅读**　[存储后端](https://docs.langchain.com/oss/python/deepagents/backends) · [LangGraph 持久化](https://docs.langchain.com/oss/python/langgraph/persistence) · [生产准备](https://docs.langchain.com/oss/python/deepagents/going-to-production)
