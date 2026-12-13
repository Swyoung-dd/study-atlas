# 人工确认与中断恢复

朋友的决定可能几小时后才到。把等待变成一个可恢复的中断，并用计数器观察恢复时哪些代码重新执行。

## 中断需要三个条件

第一，编译时配置检查点存储。第二，调用时指定 thread_id，恢复时继续使用它。第三，在节点里调用 `interrupt(payload)`，把需要人判断的信息交给调用方。payload 尽量选用字符串、数字、列表和字典等可序列化值。

与在函数里调用 `input()` 相比，interrupt 会把控制权交还给外部调用方。此时网页可以展示按钮，后台程序也可以退出，前提是检查点已经保存到能够跨进程读取的位置。

## 把问题交给朋友

```python
from trip import build, config, InMemorySaver, Command

graph = build(InMemorySaver())
cfg = config("ask")
first = graph.invoke({"sky": "rain", "budget": 80}, cfg, version="v2")
assert first.interrupts
print(first.interrupts[0].value)
print(first.value["checked"])
```

第一个输出包含图书馆、费用 50 元和预算 80 元。它来自 review 内部的 interrupt 参数。第二个输出显示之前已经比较过的候选。界面应当把影响决定的关键信息展示给用户，不能只放一个没有对象的“同意”按钮。

```python
done = graph.invoke(Command(resume="yes"), cfg, version="v2")
print(done.value["status"], done.interrupts)
assert done.value["status"] == "confirmed"
assert not done.interrupts
```

恢复时传入的 yes 会成为原来那次 interrupt 表达式的返回值。传 no 则走取消路径。若要测试两种结果，请各自从一条新线程开始。直接把 `{"answer": "yes"}` 当普通状态输入不具有同样的恢复语义。

## 恢复时从哪一行开始

以下实验只有一个节点，故意在 interrupt 前后留下两个可观察的痕迹。列表只用来观察本进程，不是可靠的业务存储。

```python
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from typing import TypedDict

visits = []
class Decision(TypedDict, total=False):
    answer: str

def ask(s):
    visits.append("进入节点")
    answer = interrupt("去图书馆吗？")
    visits.append("拿到答复")
    return {"answer": answer}

b = StateGraph(Decision)
b.add_node("ask", ask)
b.add_edge(START, "ask")
b.add_edge("ask", END)
g = b.compile(checkpointer=InMemorySaver())
cfg2 = config("restart")
g.invoke({}, cfg2)
print(visits)
g.invoke(Command(resume="no"), cfg2)
print(visits)
assert visits == ["进入节点", "进入节点", "拿到答复"]
```

同一个节点入口执行了两次。LangGraph 从被中断节点开头重新运行，到相同的 interrupt 时把已保存的恢复值交回来。前面已经完成并存入检查点的其他节点通常无需重算。

如果“进入节点”换成“发送一条通知”，朋友可能收到两条。把外部动作放进独立步骤，并让接收端对同一操作去重。即使写在 interrupt 后，失败后的重试也可能再次触发它。

## 多个确认和过期计划

同一节点的多个 interrupt 依赖稳定的调用顺序。不要在两次运行间随意增删前面的确认，也不要用宽泛的 try/except 包住 interrupt 吞掉中断信号。多个并行分支同时暂停时，可以用中断 ID 对应各自的恢复值，防止把 A 的决定交给 B。

假如朋友第二天才确认，门票已经从 40 元涨到 55 元，即使原预算为 90 元，新的总价也达到 105 元。程序应该在实际执行前重新核价，变化超出确认范围时再次询问。示例只确认一份本地计划，没有接入真实渠道。

**练习。** 把上一节中断前的计数移到一个单独的前置节点。再次运行，两个节点各会进入几次？前置节点完成一次，ask 仍会进入两次。

**官方延伸阅读**　[中断与恢复](https://docs.langchain.com/oss/python/langgraph/interrupts) · [持久化执行](https://docs.langchain.com/oss/python/langgraph/durable-execution)
