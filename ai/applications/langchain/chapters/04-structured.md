# 结构化输出与输入校验

把“帮我续借 B101”转换成程序能检查的字段。区分格式有效、信息齐全和业务允许这三个判断。

## 自然语言为什么难以直接驱动程序

读者提出“我想续借 B101”。模型可能回答“好的，我来查询”，也可能返回一段含有书名、日期和编号的说明。用字符串中是否出现“续借”来决定动作会误判“不要续借”。

先给模型一个清晰的小任务。只提取请求类型和图书编号。无法确定编号时保留空值，原始问题和读者身份由应用另行维护。

```python
from typing import Literal
from pydantic import BaseModel, Field

class Request(BaseModel):
    intent: Literal["renew", "rule", "other"]
    book_id: str | None = Field(default=None, pattern=r"^B[0-9]{3}$")
```

`Literal` 限制可用的意图，正则限定编号由大写 B 和三位数字组成。允许空值有实际用途，读者只问规则时没有必要提供图书编号。

## 验证结构，再判断下一步

接下来直接用 Python 字典模拟模型交出的数据。把代码接到上一节后面，先排除模型本身的不确定性。

```python
from pydantic import ValidationError

def route(payload):
    try:
        req = Request.model_validate(payload)
    except ValidationError:
        return "格式错误，请核对输入"
    if req.intent == "rule":
        return "检索馆规"
    if req.intent == "renew":
        return "查询本人借阅" if req.book_id else "请补充图书编号"
    return "请说明想办理的事项"

for p in [{"intent":"rule"}, {"intent":"renew"},
          {"intent":"renew","book_id":"B12"},
          {"intent":"renew","book_id":"B101"}]:
    print(route(p))
```

第三个输入是错误，第二个输入只是缺少信息。第四个输入允许启动查询，尚未说明 B101 是否属于这位读者。把这三个判断分开，出错时才能给读者准确的指引。

## 从模型或 Agent 获取对象

若已完成第 2 章的在线配置，并且所选聊天模型支持结构化输出，可把下面的片段接在创建 `model` 与定义 `Request` 之后。这里会产生真实模型请求。

```python
extract = model.with_structured_output(Request)
request = extract.invoke("提取意图和图书编号，缺失就留空。我想续借 B101。")
print(request.model_dump())
```

单次提取使用模型即可。若前面还有多轮工具调用，Agent 可以在循环结束时交出一个结构化结果。两种接口取结果的位置不同。

```python
from langchain.agents import create_agent

agent = create_agent(model, tools=[], response_format=Request)
state = agent.invoke({"messages": [("user", "帮我续借 B101")]})
print(state["structured_response"].model_dump())
```

传入类型时，框架可按模型能力选择厂商原生结构化输出或工具调用策略。也能显式指定 `ProviderStrategy` 或 `ToolStrategy`。切换服务商前，分别验证模型版本、支持的 schema，以及是否允许工具调用和结构化输出一起使用。

## 改一次需求，找出设计漏洞

读者说“只想问 B101 能不能续借，先别帮我办理”。现有结构里 `renew` 同时可能表示咨询与办理，模型即使抽对编号，程序也分不清二者。

**练习。** 新增字段 `action: Literal["ask", "draft"] = "ask"`。把默认值设为咨询，只有明确请求草稿时才考虑进入审核。试着覆盖这三句话。

| 输入 | 应走的路径 |
|---|---|
| 能续几天 | 只查规则 |
| B101 可以续吗 | 查记录与规则，不保存 |
| 请为 B101 存草稿 | 查资格，再请求确认 |

即使模型选了 draft，后面的程序仍要验证读者权限、重查状态并等待确认。结构化输出只能降低解释数据的成本。

**官方延伸阅读**　[结构化输出](https://docs.langchain.com/oss/python/langchain/structured-output) · [聊天模型](https://docs.langchain.com/oss/python/langchain/models)
