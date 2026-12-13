# 回放历史与创建新分支

雨天 80 元选了图书馆。朋友后来愿意多出 10 元。怎样只改预算、重算受影响的部分，同时保留原来的推演结果？

## 找到最早受影响的节点

交通、午餐和天气都没变。判断“买不买得起”取决于预算。在第一次选择候选地点前创建一个历史分支，后面就可以重新尝试科学馆。

如果从已经选中图书馆的 review 节点开始，单改预算并不会自动把 index 从 1 改回 0。LangGraph 不会分析你写的所有 Python 算式来反推依赖。分支起点由开发者决定。

## 浏览状态快照

```python
from trip import build, config, InMemorySaver

g = build(InMemorySaver())
cfg = config("weekend")
original = g.invoke({"sky": "rain", "budget": 80}, cfg, version="v2")
old_pause = g.get_state(cfg)
history = list(g.get_state_history(cfg))
for snap in history:
    print(snap.metadata.get("step"), snap.next,
          snap.values.get("index"), snap.values.get("place"))
```

历史通常从新到旧返回。`next` 表示接下来将执行的节点。这里能找到两条下一站都是 propose 的记录，区别在于 index。选择第一轮报价前的版本要同时约束二者。

```python
before = next(s for s in history
              if s.next == ("propose",) and s.values["index"] == 0)
print(before.values["budget"], before.config["configurable"]["checkpoint_id"])
```

把快照的 config 一起保存。只取出 values 当新输入重新调用，会触发新的输入处理流程，无法表达“从这个检查点继续”的含义。

## 新建分支并修改预算

```python
fork = g.update_state(before.config, {"budget": 90}, as_node="expenses")
new = g.invoke(None, fork, version="v2")
print(original.interrupts[0].value)
print(new.interrupts[0].value)
assert new.interrupts[0].value["place"] == "科学馆"
assert g.get_state(old_pause.config).values["budget"] == 80
```

第一条中断是图书馆 50 元，第二条是科学馆 90 元。`update_state` 创建了一个新检查点。旧检查点仍可使用保存下来的完整配置读取。

`as_node="expenses"` 表示把这次更新视为由该节点写出，后续调度会依照图里相应的边继续。这个例子从天气和费用已经汇合的位置修改，并且 expenses 是上游之一。若在别的图上照搬该名称，可能导致后续路径不符合预期。

## 分清重看、重跑和改写

查历史用 `get_state_history`，只观察，不执行节点。沿历史配置调用 `invoke(None, before.config)` 会从该检查点之后重新执行，不改输入。先 `update_state` 再运行则会产生修改后的分支。更新字段依然使用原有的 Reducer。

检查点可以还原程序当时保存了什么，不能还原外部世界。报价服务明天可能返回新价格，模型可能给出另一段文字，中断也可能再次触发。需要精确审计时，应单独保留实际证据和版本。

**练习。** 把 90 改成 40。此时没有候选符合预算，`new.interrupts` 为空，读取第一个元素会出错。请改为先检查是否有中断，再读取 `new.value["status"]`，应得到 over_budget。

**官方延伸阅读**　[时间旅行](https://docs.langchain.com/oss/python/langgraph/use-time-travel) · [状态快照](https://docs.langchain.com/oss/python/langgraph/persistence)
