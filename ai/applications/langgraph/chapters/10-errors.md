# 重试、失败恢复与幂等

网络抖动、预算不足和朋友拒绝都让计划无法按原样继续。先判断发生了哪种情况，再决定要不要重试。

## 用一种失败测试一个假设

| 遇到的情况 | 谁能解决 | 合适的处理 |
|---|---|---|
| 天气查询临时超时 | 服务可能自行恢复 | 有上限地重试读取 |
| 预算只有 40 元 | 用户改变条件 | 结束并告知最低费用 |
| 预算传入字符串 | 调用方修正输入 | 明确报错 |
| 对方还没有回复 | 等待人做决定 | 持久化并中断 |
| 远端已操作，本地没收到回执 | 核对实际结果 | 先查操作记录，再决定是否重发 |

最危险的是最后一种。超时只说明等待的一方没在限时内收到结果，无法单独证明另一方没有执行。

## 给一个节点配置 RetryPolicy

做一次可重复的故障注入。天气服务第一次抛出 TimeoutError，第二次返回晴天。把重试间隔压缩到 0.01 秒，方便观察。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from trip import config, InMemorySaver

class Weather(TypedDict, total=False):
    sky: str

calls = []
def forecast(s):
    calls.append(len(calls) + 1)
    if len(calls) == 1:
        raise TimeoutError("模拟超时")
    return {"sky": "sun"}

b = StateGraph(Weather)
b.add_node("forecast", forecast, retry_policy=RetryPolicy(
    max_attempts=3, initial_interval=0.01,
    retry_on=TimeoutError, jitter=False,
))
b.add_edge(START, "forecast")
b.add_edge("forecast", END)
print(b.compile().invoke({}), calls)
assert calls == [1, 2]
```

`max_attempts=3` 把首次执行也算入了上限。这里只有 TimeoutError 能触发该策略，改成 ValueError 时应直接报错。实际网络服务还要给调用配置超时，按服务负载选择退避与抖动，别让很多客户端在同一时刻集中重试。

## 重试用完后怎样继续

这次让一个节点第一次运行时一直失败。先记录失败现场，随后模拟服务修复，再从同一线程继续。

```python
ready = False
def query(s):
    if not ready:
        raise ConnectionError("服务暂时不可用")
    return {"sky": "rain"}

b = StateGraph(Weather)
b.add_node("query", query)
b.add_edge(START, "query")
b.add_edge("query", END)
g = b.compile(checkpointer=InMemorySaver())
cfg = config("repair")
try:
    g.invoke({}, cfg)
except ConnectionError:
    print("尚未完成", g.get_state(cfg).next)
ready = True
print(g.invoke(None, cfg))
```

`invoke(None, cfg)` 表示沿着现有执行位置继续。在本例中失败节点没有成功提交更新，恢复后重新查询。这里没有人类答复要传入。若上次停在动态 interrupt，则需要第 9 章的 `Command(resume=...)`。

同一超步里如果一条并行分支成功，另一条失败，检查点机制可以保存成功分支的待提交写入，恢复时不必重新运行所有成功任务。不要把这种优化当成外部写入刚好一次的保证。

## 重放不会自动撤销现实操作

假设给出游计划生成一张本地收藏卡。重复点击“收藏”只应该产生一张。把每次计划的稳定编号作为唯一键，比在每次重试时重新生成编号更有效。

```python
import sqlite3
from contextlib import closing

with closing(sqlite3.connect(":memory:")) as db:
    db.execute("CREATE TABLE cards (plan_id TEXT PRIMARY KEY, place TEXT)")
    for _ in range(2):
        db.execute("INSERT INTO cards VALUES (?, ?) ON CONFLICT(plan_id) DO NOTHING",
                   ("weekend-01", "图书馆"))
    db.commit()
    print(db.execute("SELECT COUNT(*) FROM cards").fetchone()[0])
```

两次提交同一个计划，结果只有一行。这叫幂等，即重复执行同一意图不会额外产生副作用。使用外部服务时，需要服务端支持相同语义，或者维护操作记录并核对远端结果。示例用内存数据库演示唯一性，不会跨进程保存。

**练习。** 若同一个编号第二次提交的地点改成了公园，直接忽略冲突是否足够？应该对比原记录与请求内容，按产品约定拒绝不一致的输入，或生成新的计划版本重新确认。

**官方延伸阅读**　[容错策略](https://docs.langchain.com/oss/python/langgraph/fault-tolerance) · [持久化执行](https://docs.langchain.com/oss/python/langgraph/durable-execution) · [检查点](https://docs.langchain.com/oss/python/langgraph/persistence)
