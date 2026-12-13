# 工具设计与可靠报价

让模型负责识别“十来个人”和“十二个人”的差别，把容量、计价和边界条件交给可重复测试的函数。

## 先写不依赖模型的规则

读书会有两种活动场地。先按容量排除坐不下的房间，再从能容纳全部人的场地中选最便宜的。两种场地的材料费相同，因此按场租升序依次查找就能得到最便宜的可行选择。

```python
from club import quote

for people, budget in [(10, 90), (11, 130), (12, 140), (19, 500)]:
    print(people, budget, quote(people, budget))
```

10 人正好坐满阅览角，费用 30 + 60 = 90 元。11 人要换到分享厅，费用由 90 跳到 131 元，多出 41 元，其中 35 元是换场地造成的。19 人超过两个场地的容量，预算再高也没有答案。

这条规则依赖 ROOMS 已按租金排序。如果加入一个容量 16、租金 45 元的新房间，却把它放在列表末尾，12 人时仍会先命中 65 元的分享厅。新增场地时应同步调整排序或改成对所有可行候选显式求最小值。

## 把业务函数包装成工具

```python
from langchain_core.tools import tool

@tool
def estimate(people: int, budget: int) -> dict:
    """按到场人数与整场预算（整数元）核对房间和费用。"""
    return quote(people, budget)

print(estimate.name, estimate.args)
print(estimate.invoke({"people": 12, "budget": 140}))
```

工具的名称和说明影响模型如何选择，参数类型帮助框架形成输入结构，函数内部的判断承担业务校验。这里刻意不提供 room、price 两个输入，因为它们应当从场地表算出来。

“人均 140 元”和“总共 140 元”差别很大。如果用户没说明预算口径，应该先问清。整数类型无法解决语义上的歧义。

## 把异常、无解和超支分开

| 信号 | 含义 | 给组织者的下一步 |
|---|---|---|
| ok | 有能容纳且费用合适的房间 | 写草稿 |
| over_budget | 有房间，但最便宜的也超支 | 给出差额并询问预算 |
| no_room | 容量不足 | 询问能否分组或另找场地 |
| ValueError | 人数或费用参数不合法 | 修正输入 |
| 查询超时 | 暂时拿不到可靠数据 | 明确说明未查到，稍后重试 |

示例只用本地表，不会真实超时。将来换成外部服务时，如果超时也返回 no_room，就会把技术问题误报成“没有场地”。

## 从回执确认实际用了哪个工具

```python
import json
from club import session, receipts

agent, cfg, inputs = session(12, 120)
state = agent.invoke(inputs, cfg)
receipt = next(m for m in receipts(state) if m.name == "find_room")
data = json.loads(receipt.text)
print(data["status"], data["total"] - 120)
request = next(c for m in state["messages"] for c in getattr(m, "tool_calls", [])
               if c["id"] == receipt.tool_call_id)
print(request["args"])
```

预期超支 17 元，工具拿到的参数是 12 人、120 元。若最终答复说只差 7 元，先看参数是否正确，再看工具计算，最后检查模型总结。一次只定位一层，容易判断哪里出了错。

**练习。** 把预算换成 137 元。为什么会出现审核请求？本例使用小于等于判断，刚好够也是可行方案。

**官方延伸阅读**　[工具](https://docs.langchain.com/oss/python/deepagents/tools) · [定制工具](https://docs.langchain.com/oss/python/langchain/tools) · [故障处理](https://docs.langchain.com/oss/python/deepagents/fault-tolerance)
