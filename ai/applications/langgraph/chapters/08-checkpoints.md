# 检查点、线程与持久化

周五晚上先做好计划，周六早上再确认。用同一个线程找回执行位置，再试一次真正关闭并重新启动 Python 的恢复。

## 先分清三个标识

一次行程可以经历多次调用。thread_id 标识这条连续的执行历史。checkpoint_id 指向历史中某一版状态。checkpoint_ns 用于区分根图及子图中的检查点命名空间。

可以把它们想成一本旅行笔记、其中某次存档，以及这次存档属于哪一册子笔记。只传线程 ID 通常读到该线程的最新状态。指定历史检查点时，才是在选择一个旧版本。

检查点保存的是执行状态以及继续执行需要的调度信息。屏幕上的聊天记录、外部订票系统是否成功、登录用户的访问权限，都需要分别处理。

## 读取暂停现场

```python
from trip import build, config, InMemorySaver

graph = build(InMemorySaver())
cfg = config("trip-a")
graph.invoke({"sky": "rain", "budget": 80}, cfg)
snap = graph.get_state(cfg)
print(snap.values["checked"])
print(snap.next)
print(snap.interrupts[0].value)
print(graph.get_state(config("trip-b")).values)
```

第一条线程已比较科学馆和图书馆，下一步仍是 review。因为 review 在返回更新之前暂停了，`snap.values["status"]` 可能仍是 planning。识别待确认状态要查看 interrupts。另一条线程 trip-b 还没有记录。

`InMemorySaver` 适合测试。即使重建一张结构相同的图，只要没有复用原来的存储对象，也无法从一个全新的内存存储中找回历史。

## 让 SQLite 跨进程保存进度

在 examples 目录中执行下面的命令。它会在当前目录新建一个练习用 SQLite 文件，运行到等待确认后退出。

```bash
python trip.py --sky rain --budget 80 --db weekend.sqlite
```

记录输出中的 thread_id。此时进程已经结束。打开另一个终端，回到相同目录并激活虚拟环境。把下面的 THREAD_ID 换成刚才打印的实际值。

```bash
python trip.py --db weekend.sqlite --resume THREAD_ID --answer yes
```

第二个进程会打开相同的文件，用线程 ID 读取等待中的请求，恢复后输出 confirmed。再执行同一条恢复命令，脚本会提示当前没有待确认计划。这个保护来自示例对检查点的显式检查。

如果找不到线程，先看两个终端的工作目录和数据库文件绝对路径，再核对线程 ID。当你使用相对路径时，同名文件可能位于两个不同目录。

## 短期状态和跨行程的偏好

周末 A 的预算是 80 元，周末 B 的预算是 150 元。两次行程应生成两个不同线程，避免追加列表串在一起。若用户希望一直优先安排室内活动，可把这个偏好保存到单独的 Store 中，按用户和用途组织。

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
space = ("travelers", "reader-1", "preferences")
store.put(space, "venue", {"prefer": "indoor"})
print(store.get(space, "venue").value)
store.delete(space, "venue")
```

这段代码只演示接口，内存 Store 同样不会跨进程持久化。程序需要决定何时读取偏好、如何处理用户本次明确给出的新要求，以及用户如何清除已保存的数据。

**练习。** 在同一个 SQLite 文件里发起两次新计划，只批准其中一个。检查另一个是否仍在等待。服务端还必须验证当前用户能否读取这个线程，知道 thread_id 本身不等于有权限。

**官方延伸阅读**　[持久化](https://docs.langchain.com/oss/python/langgraph/persistence) · [记忆](https://docs.langchain.com/oss/python/langgraph/add-memory) · [SQLite 检查点](https://pypi.org/project/langgraph-checkpoint-sqlite/3.2.0/)
