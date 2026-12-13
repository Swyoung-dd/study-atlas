---
title: LangGraph 学习指南
date: 2026-12-13
summary: 周六下雨，预算 80 元，去哪儿玩？从一张只有两个节点的图开始，逐步学会并行查询、循环改方案、等待确认，以及关掉程序后接着运行。
series: true
cover: trip
---

> 早上算出了行程，朋友晚上才回复。程序能否记住算到哪里，接着做完剩下的事？

这套指南用一场虚构的周末出游讲清 LangGraph。每章解决一个具体问题，先推演结果，再运行 Python，最后改一个条件检查理解。天气、费用和地点都是教学设定，不调用天气服务，也不预订门票。

**初次学习**　会写 Python 函数、字典和简单条件判断就可以开始。先在 [第一章回放一次决策](01-map/#s2)，再跟第 2 至 6 章写出能分支、并行、循环的图。

**已有开发经验**　第 7 至 11 章处理流式输出、持久化、人机协作、重试和历史分支。第 12 至 15 章拆解子图、模型与工具循环、函数式 API 和项目测试。学过 [LangChain](../langchain/) 的读者可以从第 13 章反向追踪 Agent 的内部流程。

**实验环境**　Python 3.12、LangGraph 1.3.3。安装依赖后主线实验均可在本地运行，无需模型密钥。每章的代码在本章内按顺序执行，换章时请新建脚本。书中注明的可选模型接入另需模型服务。

[下载与阅读配套代码](https://github.com/Swyoung-dd/study-atlas/tree/main/ai/applications/langgraph/examples) · [LangGraph 官方文档](https://docs.langchain.com/oss/python/langgraph/overview)
