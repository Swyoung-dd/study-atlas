# 完整项目与上线前检查

把一场读书会从开始运行到最终验收。先用命令验证四条路径，再找出离线演示与真实服务之间还缺哪些环节。

## 找到主程序的四个入口

在第 2 章准备好的 [examples 目录](https://github.com/Swyoung-dd/study-atlas/tree/main/ai/applications/deepagents/examples) 中，先打开 [club.py](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/deepagents/examples/club.py)，按下面的顺序读。

| 函数 | 主要作用 | 重点检查 |
|---|---|---|
| quote | 计算费用和容量 | 房间排序、人数上下限、预算等号 |
| session | 准备模拟模型、角色、文件与中间件 | 哪些动作能发生，哪些需要人确认 |
| decide | 验证待审动作，恢复线程 | 路径、内容、请求数量 |
| main | 读命令行参数并展示结果 | 用文件判断是否生成正式稿 |

session 会先根据输入构造固定的模型请求序列，随后 SDK 真正调用 find_room、文件工具和 task。程序还会再次调用报价函数。这里有意把模型策略固定下来，便于做自动测试。改变工具逻辑时要同时检查参照数据，避免让同一段代码既生成答案又证明答案正确。

## 用四条命令做验收

```bash
python club.py --people 8 --budget 80 --decision approve
python club.py --people 12 --budget 140 --decision reject
python club.py --people 12 --budget 120
python club.py --people 20 --budget 140
```

第一组使用阅览角，30 + 8 × 6 = 78 元，正式稿应当存在。第二组使用分享厅，137 元符合预算，但被人拒绝，正式稿应当不存在。第三组容量合适、价格超支。最后一组在容量这一步就无法满足要求。

也可以直接运行 `python club.py`。看到完整待审内容后，输入 approve 才会执行写入，其余输入按拒绝处理。程序结束后进程内文件会消失。这个实验没有真实预订、活动发布或消息发送功能。

## 运行测试并核对网页样本

```bash
python -m unittest -v
python -m unittest -v test_club.ClubTests.test_approve
python -m unittest -v test_club.ClubTests.test_web_cases
```

[测试文件](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/deepagents/examples/test_club.py) 共 12 个测试方法。包含价格边界、无解分支、子代理回执、记忆与技能加载、审核、线程隔离、权限和网页样本一致性。

第一章的实验台覆盖 8、12、20 人和 80、120、140 元的九种组合。`export_cases.py` 从每次运行读取报价、工具顺序、草稿和审批结果，存入 cases.json。成功场景的两个审核结果来自两条独立线程。

修改业务规则后，先单独验证报价与审批，再运行 `python export_cases.py` 更新样本。检查差异后重新执行测试。不要因为网页样本和程序不一致，就直接覆盖样本跳过审核。

## 接入真实模型要补什么

第一步，保留报价函数与权限规则，用支持工具调用的聊天模型替换 Replay。删除固定决策序列后，实际模型可能不按预定顺序执行。把不可越过的条件放进程序，例如人数必须已确认、费用不能超支、正式稿必须等于审核过的版本。

第二步，将临时检查点和文件换成有明确所有权的持久存储。每次恢复都校验当前操作者、线程和审批对象。每期活动有独立编号，重复提交应复用同一个操作键。服务重启后先查询真实结果，再决定是否重试。

第三步，记录每次模型调用、工具耗时、子任务数、评审轮次和终态。对短暂的读取失败设置有限重试，对预算不足、人的拒绝等明确结果停止自动尝试。判断是否要加子代理时，同时比较耗时、费用和正确率。

## 结业练习：把报名变化纳入方案

现在组织者补充一句“周五晚上可能还有人报名”。给程序加入一份带版本号的名单。草稿中记录本次人数和名单版本，审核时重读最新版本。只有人数和费用仍然相符才允许提交。

用四组输入验收。10 人增至 11 人需要换场地。12 人增至 13 人在原预算下超支。18 人增至 19 人无合适场地。名单未变化且审批通过时才保存一次正式稿。

当你可以解释为什么旧通知要失效、程序应该回到哪一步、哪些信息能复用，以及如何证明没有重复提交，就已经能把这套思路迁移到家庭聚会、旅行安排或学习小组计划中。

**官方延伸阅读**　[走向生产](https://docs.langchain.com/oss/python/deepagents/going-to-production) · [容错](https://docs.langchain.com/oss/python/deepagents/fault-tolerance) · [持久化](https://docs.langchain.com/oss/python/langgraph/persistence)
