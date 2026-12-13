# 写出第一张可运行的图

先去掉天气、备选地点和人工确认。只做两步，算出一趟出游多少钱，再判断是否负担得起。

## 准备能复现的环境

准备 Python 3.12 和 Git。打开终端，在准备存放练习的目录执行以下命令。已经下载项目的读者直接进入 examples 目录即可。

```bash
git clone https://github.com/Swyoung-dd/study-atlas.git
cd study-atlas/ai/applications/langgraph/examples
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "from importlib.metadata import version; print(version('langgraph'))"
```

Windows PowerShell 用户可把创建与激活环境两行换为 `py -3.12 -m venv .venv` 和 `.venv\Scripts\Activate.ps1`。最后一行预期打印 `1.3.3`。安装时需要网络，之后的本地实验可以离线运行。

把后面的 Python 代码依次写进该目录下的 `first_graph.py`。不要把脚本命名为 langgraph.py，否则 Python 可能先导入你自己的文件。

## 定义计划表和两个节点

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class Plan(TypedDict, total=False):
    ticket: int
    budget: int
    cost: int
    affordable: bool

def quote(s: Plan):
    return {"cost": s["ticket"] + 20 + 30}

def compare(s: Plan):
    return {"affordable": s["cost"] <= s["budget"]}
```

`Plan` 描述运行过程中可能出现的字段。刚开始还没有 cost，直到 quote 返回它，compare 才能读取。因此我们用 `total=False` 表示这些键不要求在每一刻都齐全。

试着单独调用 `quote({"ticket": 40})`，会得到 `{"cost": 90}`。它没有把预算一起返回，预算也不会因此消失。节点交给图的是本步更新，图负责将更新合并进状态。

## 把函数连成可以执行的路径

```python
builder = StateGraph(Plan)
builder.add_node("quote", quote)
builder.add_node("compare", compare)
builder.add_edge(START, "quote")
builder.add_edge("quote", "compare")
builder.add_edge("compare", END)
graph = builder.compile()
```

`add_node` 注册名称与函数的对应关系。字符串是图里的地址，第二个参数不加括号，因为此时只登记函数，等到图运行时才传入状态调用。`START` 和 `END` 是表示入口与终点的特殊标记。

`compile()` 检查图的结构并得到可执行对象。它能发现引用了不存在的节点等结构错误，却无法提前证明所有输入都含有 ticket。修改构图代码后需要重新编译。

## 查看一次调用的完整结果

```python
result = graph.invoke({"ticket": 40, "budget": 80})
print(result)
assert result["cost"] == 90
assert result["affordable"] is False
```

执行 `python first_graph.py`。忽略字典键的排列顺序，最后会同时看到输入的 ticket、budget，以及新算出的 cost、affordable。

| 时刻 | 状态里有哪些关键值 |
|---|---|
| 进入图 | ticket 为 40，budget 为 80 |
| quote 结束 | 新增 cost 为 90 |
| compare 结束 | 新增 affordable 为 False |

注意本章使用默认的 invoke 返回格式，结果可以像字典一样访问。后面人机交互示例显式指定 `version="v2"`，会从返回对象的 `.value` 取状态，`.interrupts` 取暂停信息。

## 改坏一次，认识执行顺序

**练习。** 保留两段函数，单独调用 `compare({"ticket": 20, "budget": 80})`。你会得到 `KeyError: 'cost'`。虽然输入里有票价，但这个函数需要的是包含车费和午餐的总价。

现在把最后的测试换成 `assert graph.invoke({"ticket": 20, "budget": 70})["affordable"]`。它会通过。以后排查缺字段时，先定位哪个节点负责产生它，再检查这条路径是否真的经过该节点。

**官方延伸阅读**　[安装与快速开始](https://docs.langchain.com/oss/python/langgraph/quickstart) · [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
