# 安装环境与第一次调用

先用本地模型替身跑通一条链，再接入可选的在线模型。遇到错误时，你能分清是环境、消息还是模型服务出了问题。

## 准备独立的 Python 环境

示例使用 Python 3.12。安装 Python 和 Git 后，在一个空目录中执行下面的命令。已下载源码的读者直接进入 [examples 目录](https://github.com/Swyoung-dd/study-atlas/tree/main/ai/applications/langchain/examples) 即可。

```bash
git clone https://github.com/Swyoung-dd/study-atlas.git
cd study-atlas/ai/applications/langchain/examples
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "import langchain; print(langchain.__version__)"
```

Windows PowerShell 用户把创建、激活环境的两行换成 `py -3.12 -m venv .venv` 和 `.venv\Scripts\Activate.ps1`。最后一行应打印 `1.6.0`。安装时需要联网下载包，之后的离线实验不需要模型账号。

`langchain` 提供 Agent 等高层接口，`langchain-core` 提供消息、提示模板等基础类型，`langgraph` 管理执行和状态。模型厂商通常有单独的集成包。看到旧教程的 `LLMChain` 和 `AgentExecutor` 时，先核对教程的主版本。

## 第一条不花模型费用的链

```bash
python library_lab.py chain
```

输出应包含“续借规则”、`R1` 和“14 天”。打开 [library_lab.py](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langchain/examples/library_lab.py)，找到 `chain_demo`。脚本拼接了提示模板、模型和文本解析器，最后调用检索工具。

这里模型已经被设定为回复“续借规则”。要看清固定回复的局限，可以新建 `first.py`，把模型单独拿出来。

```python
from langchain.messages import AIMessage, HumanMessage
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel

model = FakeMessagesListChatModel(
    responses=[AIMessage(content="续借规则")]
)
reply = model.invoke([HumanMessage(content="借的书还能多看几天吗？")])
print(type(reply).__name__, reply.text)
```

运行 `python first.py`，应得到 `AIMessage 续借规则`。换成“阅览室几点开门”，它仍然回复同一句。这个小实验说明，离线模式适合检查程序把结果传到了哪里，不能据此评价语言理解能力。

## 可选实验：接入真实模型

以下命令仅在你准备使用 OpenAI 服务时执行。先安装适配器，再通过终端输入自己有权限使用的模型 ID。示例不会把密钥写进文件。真实请求可能产生费用。

```bash
python -m pip install "langchain-openai==1.8.9"
export LIBRARY_MODEL="替换成可用的模型ID"
```

在 PowerShell 中用 `$env:LIBRARY_MODEL="替换成可用的模型ID"` 设置变量。在同一终端中用 `python online.py` 运行下面的文件。密钥只在当前进程中设置，输入内容不会回显。为方便识别差异，把问题换成“阅览室几点开门”。

```python
import os
from getpass import getpass
from langchain.chat_models import init_chat_model

os.environ["OPENAI_API_KEY"] = getpass("输入 API Key：")
model = init_chat_model(os.environ["LIBRARY_MODEL"], model_provider="openai")
reply = model.invoke([
    ("system", "把问题改成简短的图书馆检索词，只返回检索词。"),
    ("human", "阅览室几点开门？"),
])
print(reply.text)
print(reply.usage_metadata)
```

观察是否提到了“阅览室”和“开放时间”。厂商返回的用量信息可能为空。不要要求不同模型逐字输出相同内容。

## 从第一条报错排查

| 现象 | 先验证哪一步 |
|---|---|
| 找不到 langchain | 比较 `python -m pip --version` 和 `python -c "import sys; print(sys.executable)"` 的环境路径 |
| 找不到 library_lab | 在含有 `library_lab.py` 的 examples 目录运行 |
| 错误指向认证或模型访问权限 | 在服务商控制台核对当前项目和模型授权，不要打印密钥 |
| 返回限流或超时 | 检查并发、额度、网络和超时设置，先用单条请求复现 |

**练习。** 先断开模型服务依赖，只运行 `python library_lab.py chain`。如果它正常，而在线调用失败，优先检查适配器、配置和服务端响应。下一章将拆开这条链，逐个观察输入和输出。

**官方延伸阅读**　[安装](https://docs.langchain.com/oss/python/langchain/install) · [快速开始](https://docs.langchain.com/oss/python/langchain/quickstart) · [模型](https://docs.langchain.com/oss/python/langchain/models) · [ChatOpenAI](https://docs.langchain.com/oss/python/integrations/chat/openai)
