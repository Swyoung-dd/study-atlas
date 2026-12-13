# 学习手记 · Study Atlas

[打开学习目录](https://swyoung-dd.github.io/study-atlas/) · [Deep Agents 学习指南](https://swyoung-dd.github.io/study-atlas/ai/applications/deepagents/) · [LangGraph 学习指南](https://swyoung-dd.github.io/study-atlas/ai/applications/langgraph/) · [强化学习入门](https://swyoung-dd.github.io/study-atlas/ai/reinforcement-learning/dqn-ppo/) · [LangChain 学习指南](https://swyoung-dd.github.io/study-atlas/ai/applications/langchain/) · [阅读《图解 Transformer》](https://swyoung-dd.github.io/study-atlas/ai/deep-learning/transformer/)

这里按主题存放中文学习笔记。首页按分类列出文章，可搜索标题、分类、摘要和章节名。按 `/` 聚焦搜索框。

## 目录约定

每篇笔记有自己的文件夹。最后一层是文章名，上层目录是分类，可以按需增加层级。

```text
ai/                         人工智能
  applications/             AI 应用开发
    deepagents/
      index.md              社区读书会导读
      chapters/             从任务规划到审核与评估
      examples/             本地实验、测试和回放样本
    langgraph/
      index.md              出游规划导读
      chapters/             从状态图到恢复与测试
      examples/             本地程序、测试和演示轨迹
    langchain/
      index.md              导读与学习路线
      chapters/             每章一份 Markdown
      examples/             虚构图书馆的练习与测试
  deep-learning/            深度学习
    transformer/
      index.md              文章正文
      images/               可选的文章配图
  reinforcement-learning/   强化学习
    dqn-ppo/
      index.md              迷宫算例与策略裁剪实验
categories.yml              分类路径对应的中文名称
assets/                     公共样式和交互脚本
scripts/                    网页生成器与插图
.github/workflows/          GitHub Pages 自动发布
```

## 添加一篇笔记

例如，要写一篇关于数据库索引的笔记，在 `databases/mysql/indexes/index.md` 中写入以下内容，日期换成实际笔记日期。

```markdown
---
title: MySQL 索引
date: 2026-12-13
summary: 从一条查询看 B+ 树如何定位记录。
---

## 查询要读哪些页

这里写正文。

## 如何阅读执行计划

这里写第二节。
```

标题会自动生成，二级标题会成为文章目录。配图可放在同级 `images/`，正文通过 `![查询计划](images/plan.png)` 引用。公式用标注 `math` 的围栏代码块，构建时由 KaTeX 排版。代码块标注语言即可高亮。

可在 [categories.yml](categories.yml) 追加以下名称。未设置中文名的分类直接显示文件夹名。

```yaml
databases: 数据库
databases/mysql: MySQL
```

将改动推送到 `main`，GitHub Actions 会自动构建目录和文章并发布到 GitHub Pages。文章地址与文件夹路径一致，移动目录会改变链接。首页展示日期最新的笔记。

## 添加多章长文

在文章的 `index.md` 文件头中增加 `series: true`。正文作为导读，不使用二级标题。将章节按顺序命名为 `chapters/01-start.md`、`chapters/02-next.md` 等。每章依次写一级标题、空行、一行简介、空行、若干二级标题与正文。构建会生成总目录、分节链接与前后章导航。示例可参考 [LangChain 章节](ai/applications/langchain/chapters/)。

## 本地构建

使用 Node.js 24 或更新版本。在仓库根目录运行以下命令。

```sh
npm ci --ignore-scripts
npm run build
```

静态网页输出到 `dist/`。通过本地静态文件服务预览该目录即可。构建产物不提交到仓库。
