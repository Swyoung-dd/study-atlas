# Deep Agents 学习指南 · 参考资料

示例基线为 Python 3.12、[deepagents 0.7.49](https://pypi.org/project/deepagents/0.7.49/)、langchain 1.6.0、langchain-core 1.9.4、langgraph 1.3.3。官方在线文档会持续更新，运行行为以配套版本和本地测试为准。

本指南按读书会项目的学习顺序组织。以下列出各章选用的官方主题，方便对照 API 和继续阅读。读书会素材与实验代码为本指南编写。

## 01 · 从一场读书会认识 Deep Agents

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/01-overview/)

- [Deep Agents 概览](https://docs.langchain.com/oss/python/deepagents/overview)
- [快速开始](https://docs.langchain.com/oss/python/deepagents/quickstart)
- [LangGraph 运行基础](https://docs.langchain.com/oss/python/langgraph/overview)

## 02 · 安装 SDK，跑通第一个代理

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/02-setup/)

- [快速开始](https://docs.langchain.com/oss/python/deepagents/quickstart)
- [模型配置](https://docs.langchain.com/oss/python/deepagents/models)
- [对应发布版本](https://pypi.org/project/deepagents/0.7.49/)

## 03 · 模型、系统提示与工具绑定

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/03-models/)

- [模型选择](https://docs.langchain.com/oss/python/deepagents/models)
- [定制代理](https://docs.langchain.com/oss/python/deepagents/customization)
- [模型配置档案](https://docs.langchain.com/oss/python/deepagents/profiles)

## 04 · 让任务清单真正有用

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/04-planning/)

- [内置中间件](https://docs.langchain.com/oss/python/langchain/middleware/built-in)
- [清单界面](https://docs.langchain.com/oss/python/deepagents/frontend/todo-list)
- [深度研究示例](https://docs.langchain.com/oss/python/deepagents/deep-research)

## 05 · 工具设计与可靠报价

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/05-tools/)

- [工具](https://docs.langchain.com/oss/python/deepagents/tools)
- [定制工具](https://docs.langchain.com/oss/python/langchain/tools)
- [故障处理](https://docs.langchain.com/oss/python/deepagents/fault-tolerance)

## 06 · 把长任务放进虚拟文件

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/06-files/)

- [文件工具](https://docs.langchain.com/oss/python/deepagents/tools)
- [后端](https://docs.langchain.com/oss/python/deepagents/backends)
- [上下文管理](https://docs.langchain.com/oss/python/deepagents/context-engineering)

## 07 · 选择存储后端与共享范围

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/07-backends/)

- [存储后端](https://docs.langchain.com/oss/python/deepagents/backends)
- [LangGraph 持久化](https://docs.langchain.com/oss/python/langgraph/persistence)
- [生产准备](https://docs.langchain.com/oss/python/deepagents/going-to-production)

## 08 · 上下文、长期记忆与 Skills

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/08-context/)

- [上下文工程](https://docs.langchain.com/oss/python/deepagents/context-engineering)
- [记忆](https://docs.langchain.com/oss/python/deepagents/memory)
- [技能](https://docs.langchain.com/oss/python/deepagents/skills)

## 09 · 分工协作与子代理

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/09-subagents/)

- [子代理](https://docs.langchain.com/oss/python/deepagents/subagents)
- [动态分发](https://docs.langchain.com/oss/python/deepagents/dynamic-subagents)
- [异步任务](https://docs.langchain.com/oss/python/deepagents/async-subagents)

## 10 · 文件权限与工具边界

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/10-permissions/)

- [权限规则](https://docs.langchain.com/oss/python/deepagents/permissions)
- [文件后端](https://docs.langchain.com/oss/python/deepagents/backends)
- [人工审批](https://docs.langchain.com/oss/python/deepagents/human-in-the-loop)

## 11 · 人工审核、中断与恢复

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/11-review/)

- [人工审核](https://docs.langchain.com/oss/python/deepagents/human-in-the-loop)
- [中断与恢复](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [线程与检查点](https://docs.langchain.com/oss/python/langgraph/persistence)

## 12 · 流式展示与进度追踪

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/12-streaming/)

- [流式输出](https://docs.langchain.com/oss/python/deepagents/streaming)
- [前端接入](https://docs.langchain.com/oss/python/deepagents/frontend/overview)
- [子任务界面](https://docs.langchain.com/oss/python/deepagents/frontend/subagent-streaming)
- [事件迁移](https://docs.langchain.com/oss/python/migrate/event-streaming)

## 13 · 检索资料与长任务研究

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/13-retrieval/)

- [检索与 RAG](https://docs.langchain.com/oss/python/deepagents/retrieval)
- [深度研究](https://docs.langchain.com/oss/python/deepagents/deep-research)
- [内容生成](https://docs.langchain.com/oss/python/deepagents/content-builder)

## 14 · 何时需要沙箱、浏览器和多模态

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/14-sandbox/)

- [沙箱](https://docs.langchain.com/oss/python/deepagents/sandboxes)
- [解释器](https://docs.langchain.com/oss/python/deepagents/interpreters)
- [多模态](https://docs.langchain.com/oss/python/deepagents/multimodal)
- [浏览器](https://docs.langchain.com/oss/python/deepagents/browser-use)
- [数据分析示例](https://docs.langchain.com/oss/python/deepagents/data-analysis)

## 15 · 评审标准、自动修订与测试

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/15-evaluation/)

- [评分与修订](https://docs.langchain.com/oss/python/deepagents/rubric)
- [自动化测试](https://docs.langchain.com/oss/python/langchain/test)
- [故障处理](https://docs.langchain.com/oss/python/deepagents/fault-tolerance)

## 16 · 完整项目与上线前检查

[阅读本章](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/16-project/)

- [走向生产](https://docs.langchain.com/oss/python/deepagents/going-to-production)
- [容错](https://docs.langchain.com/oss/python/deepagents/fault-tolerance)
- [持久化](https://docs.langchain.com/oss/python/langgraph/persistence)
