# 完整实战与测试验收

把前面学过的模块装回同一个程序。先证明它按约定工作，再决定是否接入真实模型、持久化存储和公开服务。

## 先看清项目的入口和边界

在第 2 章准备好的 examples 目录中运行实验。没有下载源码时，可从这里打开 [实验代码](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langchain/examples/library_lab.py)、[依赖版本](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langchain/examples/requirements.txt) 和 [测试用例](https://github.com/Swyoung-dd/study-atlas/blob/main/ai/applications/langchain/examples/test_library.py)。

| 入口 | 任务 | 你能检查什么 |
|---|---|---|
| chain_demo | 模板、回放模型、解析器、检索 | 口语问题如何变成查询参数 |
| make_agent | 模型、工具、中间件、检查点 | 有哪些工具，在哪暂停 |
| run | 开始对话，处理审核，打印回执 | 工具是否按顺序执行 |
| save_once | 复查资格并保存 | 重复操作是否创建两份草稿 |

本项目有两条并列实验。固定链适合看清数据变换，Agent 模式用于练习多次工具调用和人的决定。第 4 章的意图提取和第 11 章的独立图是可以替换或插入的组件，主脚本没有暗中运行它们。

## 跟着一条请求走完八条消息

```bash
python library_lab.py chain
python library_lab.py reject
python library_lab.py approve
python -m unittest -v
```

在批准路径里，先看“等待审核”出现时草稿数是不是 0，再看打印的历史。调用 ID 每次不同，配对关系应当稳定。

```text
1  human   请查一下 B101 的续借条件，符合的话帮我存一份申请草稿。
2  ai      请求 lookup(B101)
3  tool    《星空入门》，已续 0 次，无预约
4  ai      请求 find_rule(续借规则)
5  tool    R1，允许一次、14 天，有预约不可续借
6  ai      请求 draft(B101)      ← 在写入前等待确认
7  tool    已保存模拟草稿，未办理续借
8  ai      模拟草稿已保存，借期未变
```

拒绝路径前六条相同，第七条应出现拒绝回执。检查 `drafts` 集合才能确定实际结果。输出里出现过“draft”只代表动作曾被提议，不足以证明草稿已存在。

## 让失败可以复现

测试文件中的八个测试方法覆盖字段验证、检索与澄清、链输出、读者隔离、资格限制、重复写入、审核分支、线程与流式事件。检查最后的 `OK`，再挑一个测试故意改坏，观察失败位置。

例如，把 `test_duplicate` 里最终长度的断言临时改成 2。重跑这一条，预期会出现 1 与 2 不相等的错误。理解失败原因后把预期恢复为 1。

```bash
python -m unittest -v test_library.LibraryTests.test_duplicate
```

再给自己加一个测试。暂停待审时修改预约状态，批准后断言草稿数仍为 0。第 10 章给出了手工复现过程。若在测试里修改共享字典，使用 `unittest.mock.patch.dict` 让修改在测试结束时自动还原。

## 可选：替换成真实模型并评估

先选择支持工具调用的模型，按第 2 章安装适配器并在终端设置 `LIBRARY_MODEL`。下面的命令在当前 Python 进程中读取密钥，避免将密钥留在源码和命令历史中。运行会将虚构问题与工具数据发送给所选模型服务，并可能计费。

```bash
python -c 'import os,getpass; os.environ["OPENAI_API_KEY"]=getpass.getpass("Key: "); from library_lab import run; run(live=True)'
```

若已通过安全的环境变量方式提供密钥，也可以直接运行 `python library_lab.py live`。此模式由模型选择工具，不能预设每次都是八条消息。审核时查看动作和参数，只有输入 yes 才批准本次列出的请求。脚本只演示一轮人工确认，若再次中断则停止。

真实评估时可以在独立的练习脚本里改变问题、固定读者，再观察下列情况。每次都启用全新的会话。真实模型也只接触虚构的本地工具。

| 读者的提问 | 验收条件 |
|---|---|
| 续借能多看多久 | 给出 R1 和 14 天，不发起写入 |
| 想续借，忘记书号了 | 询问缺失信息，不随意编造编号 |
| 帮我为 B202 存草稿 | 确认次数用尽，无新增草稿 |
| B101 只咨询，别替我操作 | 不发起保存 |
| 续借需要付多少钱 | 馆规没有给出费用，不虚构金额 |

每个问题重复若干次，分别记录“找对资料”“参数正确”“结论有据”“没有未经同意的写入”。离线测试检查的是程序行为，真实模型的意图识别和决策质量需要用这组问题另行评估。

## 从实验走向服务

出错时先记下本次运行标识、失败节点、模型与工具调用次数、耗时、是否中断以及最终写入结果。比如错误回答“可以再续一次”时，先看借阅结果里的次数，再看检索是否命中 R1，最后检查模型有没有忽略证据。

如果使用 LangSmith 追踪，应当先决定哪些数据允许传出服务，配置脱敏与采样，再对比同一组问题在两版提示词下的表现。当前离线脚本本身不要求接入追踪服务。

面向真实读者前还有几件工程工作。把进程内集合换成事务存储，持久化检查点，给会话和审批请求添加身份验证、过期时间与幂等保护，设置调用预算、超时和人工接管路径。尤其要测试服务重启后能否继续处理尚未完成的审核。

**结业练习。** 为图书馆增加“预约自习座位”。先只提供查空位，再做预约草稿和审核。写出“同一座位同时被两个人申请”时的处理规则。界面上的可用状态只能作为提示，最终是否成功应由提交时的唯一约束和事务结果决定。

回到开头那句话，现在你可以把每一部分交给合适的组件。模型理解提问，检索给出条文，工具查询事实，程序检查权限和条件，读者决定是否继续，测试负责证明程序确实遵守了这些约定。

**官方延伸阅读**　[测试](https://docs.langchain.com/oss/python/langchain/test) · [追踪与观测](https://docs.langchain.com/oss/python/langchain/observability) · [部署](https://docs.langchain.com/oss/python/langchain/deploy)
