# 预算超支时怎样安全地循环

雨天先看科学馆，90 元超支后再试图书馆。让每次循环都推进到一个新候选，并在候选耗尽时有明确结果。

## 列出三种出口

报价之后有三种情况。当前费用在预算内就进入确认。超支且还有地点就移动候选下标，再算一次。超支且没有地点就结束，并告知用户现有预算不足。

| 当前候选 | 预算 | 本次判断 | 下一步 |
|---|---:|---|---|
| 科学馆 90 元 | 90 | 刚好够 | review |
| 科学馆 90 元 | 80 | 超支，仍有备选 | 下标改为 1，回到 propose |
| 图书馆 50 元 | 40 | 超支，没有备选 | no_plan |

注意回到的节点是 propose。如果重新回到 prepare，它会把下标设回 0，就会永远只看第一个地点。

## 单独检查路由函数

配套程序把判断写成普通 Python 函数。直接调用它，能够在没有检查点和其他节点的情况下验证每条分支。

```python
from trip import check

row = {"place": "科学馆", "cost": 90, "budget": 80,
       "places": ["科学馆", "图书馆"], "index": 0}
action = check(row)
print(action.goto, action.update)
assert action.goto == "propose"
assert action.update["index"] == 1
assert check({**row, "budget": 90}).goto == "review"
```

`check` 把本次地点追加到 checked 并决定下一站。它没有再次调用自己。循环由图的边和 Command 形成，因而每一轮都有可观察的状态边界。

## 证明循环会停

设有 n 个候选，当前从下标 i 开始。最多还需要比较 n − i 个地点。每次回到 propose 前，i 必须加 1，候选列表保持不变。剩余数量严格下降，降到 0 前必然进入确认或超支结束。

```python
from trip import build, config, InMemorySaver

graph = build(InMemorySaver())
out = graph.invoke({"sky": "rain", "budget": 40}, config("loop"))
print(out["status"], out["checked"])
assert out["status"] == "over_budget"
assert out["checked"] == ["科学馆", "图书馆"]
```

这里 no_plan 会写入状态，但上一次尝试的 place 和 cost 仍留在字典里。展示层必须先看 status，再决定能否把 place 显示为推荐地点。最后尝试过的方案可能根本不符合预算。

## 设置运行上限并读懂异常

```python
from langgraph.errors import GraphRecursionError

try:
    graph.invoke({"sky": "rain", "budget": 40},
                 {**config("short"), "recursion_limit": 2})
except GraphRecursionError:
    print("还没走到业务终点，运行步数已达上限")
```

`recursion_limit` 限制图运行的超步数，和 Python 函数调用栈的深度不同。两个并行节点可能只占一个超步。这里刻意把上限设得太低，正常流程也会失败。

**练习。** 如果候选由模型临时生成，旧地点可能换个叫法再次出现。设计两个停止条件，例如按稳定地点 ID 去重，最多尝试三次。超过限制后让用户修改偏好，而不是自动放宽预算。

**官方延伸阅读**　[图的循环与限制](https://docs.langchain.com/oss/python/langgraph/graph-api) · [常见递归错误](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT)
