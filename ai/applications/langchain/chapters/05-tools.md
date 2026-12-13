# 把普通函数变成工具

从一张小借阅表开始，区分模型可填写的参数、应用提供的读者身份，以及只有数据库才能确定的事实。

## 先写一个普通查询函数

进入 examples 目录，新建一个 `practice.py`。先绕过模型调用借阅查询，输入同一个书号和两位不同的读者。

```python
from library_lab import inspect_loan

print(inspect_loan("r1", "B101"))
print(inspect_loan("r2", "B101"))
```

第一行返回书名、已续次数和预约标记，第二行只返回 `{"status": "not_found"}`。实验里用元组 `(reader_id, book_id)` 作查询键。真实应用应在数据访问层施加同样的归属限制。

如果数据库连不上，应该报告“暂时无法查询”。它与成功查询后得到空结果不同。把两者都写成“没有借阅”，读者就可能以为自己的借阅丢失了。

## 工具的名称、说明和参数

下面写一个不涉及读者身份的小工具，可以直接在 Python 中调用。它只查询虚构图书馆的公共信息。

```python
from langchain.tools import tool

@tool
def hours(room: str) -> str:
    """查询指定阅览室的开放时间。仅支持普通阅览室。"""
    if room == "普通阅览室":
        return "每天 09:00 至 18:00，来源 R2"
    return "尚无该阅览室的开放时间"

print(hours.name, hours.description)
print(hours.args)
print(hours.invoke({"room": "普通阅览室"}))
```

函数名告诉模型有哪种动作，说明文字帮助判断什么时候调用，类型注解描述参数形状。把说明改成“查询信息”，想一想模型如何区分它和馆规检索。好的说明会写出范围和限制。

## 读者身份由应用注入

如果把 `reader_id` 也开放给模型填写，读者就可能要求查询别人的借阅。实验里的 `lookup` 使用 ToolRuntime 接收由应用传入的上下文。

```python
from library_lab import Reader, lookup

print(lookup.tool_call_schema.model_json_schema()["properties"])
reader = Reader("r1")
```

输出只应暴露 `book_id`，看不到 `runtime`。工具内部通过 `runtime.context.reader_id` 取身份。下面是它的核心定义，代码中已存在，无需重复注册。

```python
from langchain.tools import ToolRuntime, tool
from library_lab import Reader, inspect_loan

@tool
def lookup(book_id: str, runtime: ToolRuntime[Reader]) -> dict:
    """按图书编号查询当前读者的有效借阅。"""
    return inspect_loan(runtime.context.reader_id, book_id)
```

下一章会用 `context_schema=Reader` 创建 Agent，在调用时传入 `context=Reader("r1")`。真实系统要从已认证会话构造这个对象，不能让网页表单直接决定读者身份。

## 查读与写入要分别设计

查询通常能够安全重试，保存草稿则可能重复创建数据。工具返回值需要让上层分清“新增成功”“已存在”和“不符合条件”。

```python
from library_lab import save_once

drafts = set()
print(save_once("r1", "B101", drafts))
print(save_once("r1", "B101", drafts))
print(save_once("r1", "B202", drafts))
print(len(drafts))
```

三次调用之后集合长度为 1。第二次命中同一个键，第三次在资格检查中被拒绝。集合只适合单进程教学。多实例服务应使用持久化唯一约束或事务，并把一次借阅的唯一标识纳入去重键，以免误伤以后重新借出的同一本书。

**练习。** 用 `r2` 查询 `B303`。预期能找到记录，但不能保存草稿。核对代码中的 `reserved` 分支，说明“找到了”为什么不能等同于“允许执行”。

**官方延伸阅读**　[工具](https://docs.langchain.com/oss/python/langchain/tools) · [运行时上下文](https://docs.langchain.com/oss/python/langchain/runtime)
