# 完整项目、测试与上线准备

把代码合回一张图，用可重复的验收用例确认它在晴天、雨天、超支、取消和重启之后都按预期工作。

## 先读入口，再读节点

[项目目录](https://github.com/Swyoung-dd/study-atlas/tree/main/ai/applications/langgraph/examples) 包含主程序、依赖版本、自动测试、演示数据导出器和回放数据。推荐先看 [trip.py](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langgraph/examples/trip.py) 的 build 函数，了解各节点如何相连，再回头看每个函数的几行逻辑。

| 步骤 | 读取什么 | 产生什么 |
|---|---|---|
| prepare | 天气、预算 | 校验输入，初始化候选下标 |
| weather 与 expenses | 天气、固定价格 | 候选顺序、基础费用、来源 |
| propose | 下标、地点、价格表 | 当前地点及总价 |
| check | 预算、总价、候选数 | 记录检查历史，决定下一站 |
| review | 计划、人的选择 | 已确认或已取消 |
| no_plan | 候选已耗尽 | 明确的超支状态 |

最终项目采用固定的 Graph API 路径。第 5 章的全量比价、第 13 章的模型循环和第 14 章的函数式实现是独立实验，主程序不会偷偷调用模型。项目不产生真实预订。

## 用命令覆盖四种走法

进入第 2 章的 examples 目录，在同一个虚拟环境中依次执行。

```bash
python trip.py --sky sun --budget 70 --answer yes
python trip.py --sky rain --budget 80 --answer yes
python trip.py --sky rain --budget 90 --answer no
python trip.py --sky sun --budget 40
```

| 输入 | 经过的地点 | 预期终态 |
|---|---|---|
| 晴天 70，确认 | 湖畔公园 | confirmed |
| 雨天 80，确认 | 科学馆 → 图书馆 | confirmed |
| 雨天 90，取消 | 科学馆 | cancelled |
| 晴天 40 | 湖畔公园 → 图书馆 | over_budget |

脚本传入 answer 时也会先打印等待确认的计划，再执行恢复。它只是把朋友的回答预先写进命令行，方便反复测试。希望真正分两次执行时，按第 8 章加上 `--db`，使用新进程恢复。

## 把预期变成回归测试

```bash
python -m unittest -v
python -m unittest -v test_trip.TripTests.test_fork
```

[自动测试](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langgraph/examples/test_trip.py) 中共有 11 个测试方法。先看预算边界和候选顺序，再看线程隔离、错误输入、步数上限、SQLite 重启恢复、历史分支，以及网页回放数据与程序是否一致。

一个容易忽略的边界是 49 和 50。最低花费为 50 元，输入 49 应当直接结束，输入 50 则要先征得确认。自己再写一段断言验证。

```python
from trip import build, config, InMemorySaver

g = build(InMemorySaver())
for budget in [49, 50]:
    out = g.invoke({"sky": "rain", "budget": budget},
                   config(f"limit-{budget}"), version="v2")
    if budget == 49:
        assert not out.interrupts
        assert out.value["status"] == "over_budget"
    else:
        assert out.interrupts[0].value["place"] == "图书馆"
        assert out.interrupts[0].value["cost"] == 50
```

第一章的按钮使用 `export_traces.py` 输出的十组记录。改了规则后，先让测试暴露差异，人工确认新行为符合预期后才能重新导出数据。不要为了把测试变绿而直接覆盖基准。

## 失败时怎样缩小范围

出现“雨天 80 元却推荐科学馆”时，按数据实际流动顺序排查。先看 weather 是否给出科学馆和图书馆，再检查 expenses 的结果是否为 50，接着核对 propose 的总价和 check 的比较条件，最后确认界面显示的是通过审核的计划。

若问题只在线程恢复后发生，查清使用的是哪个 thread_id、哪个检查点以及恢复前最后完成的节点。若发现同一笔外部操作重复执行，检查中断前代码、重试策略和幂等键。若工具参数本身就不对，再定位到模型消息。

观察记录至少要能串起一次运行，包括线程、节点、耗时、重试次数、中断和终态。给真实用户使用时，按需要记录最少数据，不要默认把完整对话和精确行程输出到公共日志。

## 上线前还有哪些差距

SQLite 文件适合个人练习。多进程或多实例部署还需要按并发和可用性要求选择共享持久化方案，明确读写权限、线程所有权、数据保存期限，以及旧检查点如何兼容新图版本。特别是有用户还停留在旧版 review 节点时，不能随意删除这个节点或改变恢复值的含义。

本例的 yes 只改变本地状态。接入真实预订前，应先重新核对价格、余量和用户授权，在用户能看见的地方列出变化，并为外部写入设计幂等、超时核对和取消路径。建议先用模拟接口完成断网、重复确认和服务重启测试。

**结业练习。** 给计划加一个“最晚回家时间”。每个地点另有一份预计返回时间，第一关检查预算，第二关检查能否按时回家。试着让科学馆价格合格却回家太晚、图书馆两关都通过，再让所有候选都失败。最后区分“费用过高”和“时间太晚”两种原因。

如果你能指出这项新需求改变了哪些状态字段、哪个节点产生它们、哪条边要回到报价，以及从哪个检查点重跑，便已经掌握了 LangGraph 最重要的建模方法。

**官方延伸阅读**　[测试](https://docs.langchain.com/oss/python/langgraph/test) · [故障处理](https://docs.langchain.com/oss/python/langgraph/fault-tolerance) · [图的运行机制](https://docs.langchain.com/oss/python/langgraph/pregel)
