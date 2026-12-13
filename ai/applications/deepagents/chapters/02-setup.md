# 安装 SDK，跑通第一个代理

先确认本地环境能创建代理、传入消息并读回结果。用固定回复隔离网络和模型费用，给后面每次实验留下稳定的起点。

## 创建独立环境

准备好 Python 3.12 和 Git。在空目录打开终端，执行下列命令。已经下载了项目的读者，先进入 [examples 目录](https://github.com/Swyoung-dd/study-atlas/tree/main/ai/applications/deepagents/examples)，从创建虚拟环境开始。

```bash
git clone https://github.com/Swyoung-dd/study-atlas.git
cd study-atlas/ai/applications/deepagents/examples
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "import deepagents; print(deepagents.__version__)"
```

Windows PowerShell 用户可以用 `py -3.12 -m venv .venv` 创建环境，用 `.venv\Scripts\Activate.ps1` 激活。最后一行预期输出 0.7.49。本书讨论 Python SDK。命令行客户端和托管服务有各自的配置方式，不需要为这些本地实验开通服务。

后面的代码都放在 examples 目录，避免把自己的文件命名为 deepagents.py。每章新建一个脚本，同章代码按顺序运行。第一次安装依赖需要联网，主线示例运行时不需要模型服务。

## 一个最小的 create_deep_agent

把下面内容保存为 first.py，用 `python first.py` 运行。Replay 来自同目录的 club.py，是我们为学习编写的测试替身。

```python
from deepagents import create_deep_agent
from club import Replay, AIMessage

model = Replay(responses=[AIMessage(content="我收到了读书会需求。")])
agent = create_deep_agent(
    model=model,
    system_prompt="你负责整理社区读书会的活动要求。",
)
out = agent.invoke({"messages": [("user", "周六有十二人参加。")]})
print(type(agent).__name__)
print(out["messages"][-1].text)
print(model.names)
```

第一行会打印编译后的图对象类型。第二行是提前准备的回复。第三行由 Replay 在绑定工具时记录，展示当前模型能看见的工具名。即使没显式传入 tools，也能看到 read_file、write_file、task 等内置工具。本实验没有默认启用 write_todos。

把问题改成“下周有二十个人”再运行。输出仍然一样。你现在验证了框架能收发消息，尚未验证模型能否理解人数。

## 拆开一次调用的返回值

```python
for message in out["messages"]:
    print(message.type, message.text)
print("文件数量", len(out.get("files", {})))
```

HumanMessage 表示用户输入，AIMessage 表示模型输出。真实模型也可能给出一条文本为空、tool_calls 非空的 AIMessage。这时空文本表示模型正要求调用工具。工具执行完会多出一条 ToolMessage。

`out` 是运行状态。读取最后一句适合在页面里显示答复，定位报价错误则要找出相应的工具消息。内存后端的文件和启用后的任务清单也可能出现在状态里。

## 提前看完整项目

```bash
python club.py --people 12 --budget 140 --decision approve
python club.py --people 12 --budget 120
```

第一条会打印报价、待审核动作和正式稿。第二条因超支提前停止。程序使用线程内文件，进程退出后不会在桌面上留下邀请函。后续章节会逐个拆开这些步骤。

**练习。** 如果第一段脚本报 `ModuleNotFoundError: club`，确认脚本旁边有 club.py。如果报错是 deepagents，核对 `python -m pip --version` 和 `python -c "import sys; print(sys.executable)"` 是否指向同一个虚拟环境。

**官方延伸阅读**　[快速开始](https://docs.langchain.com/oss/python/deepagents/quickstart) · [模型配置](https://docs.langchain.com/oss/python/deepagents/models) · [对应发布版本](https://pypi.org/project/deepagents/0.7.49/)
