---
title: LangChain 学习指南
date: 2026-12-13
summary: 从第一次模型调用到一个能查书、检索馆规、等待人工审核的借阅助手。用 Python 分步学习 LangChain 1.x，每一章都能动手验证。
cover: library
series: true
---

> “我借的《星空入门》还能多看几天吗？可以的话，帮我存一份申请草稿。”

回答这句话需要三种不同的能力。理解“多看几天”指的是续借，要靠语言理解。判断这本书有没有人预约，需要查记录。决定能否保存申请，要按规则检查并等待读者确认。我们就用这句话，把模型、工具和程序控制逐个分开。

**适合谁读**　会运行 Python 脚本，认识函数、字典和列表即可。无需训练模型或配置显卡。图书馆、读者和馆规均为虚构，实验不会连接任何借阅系统。

**怎样读**　第一次接触大模型应用，从第 1 章开始。熟悉模型调用后，可直接看第 5 至 7 章的工具与检索。想验证完整流程，先照第 2 章安装，再运行第 12 章的验收用例。

**配套材料**　[示例与测试](https://github.com/Swyoung-dd/study-atlas/tree/main/ai/applications/langchain/examples) · [LangChain 官方文档](https://docs.langchain.com/oss/python/langchain/overview)。示例以 Python 3.12、LangChain 1.6.0 为基线。离线模式回放固定模型消息，真实执行框架流程。可选的在线调用需要自己的模型服务和密钥。
