"""借阅助手实验室。默认不连接模型服务，使用虚构数据和脚本化模型回复。"""
from dataclasses import dataclass
from typing import Literal
from math import sqrt
from uuid import uuid4
import argparse

from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, ModelCallLimitMiddleware
from langchain.messages import HumanMessage, AIMessage
from langchain.tools import tool, ToolRuntime
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


class Request(BaseModel):
    intent: Literal["renew", "rule", "other"]
    book_id: str | None = Field(default=None, pattern=r"^B[0-9]{3}$")


@dataclass(frozen=True)
class Reader:
    reader_id: str


# 借阅表中每个条目都是某位读者的一笔有效借阅。
LOANS = {
    ("r1", "B101"): ("星空入门", 0, False),
    ("r1", "B202"): ("植物观察课", 1, False),
    ("r2", "B303"): ("海边散步", 0, True),
}
RULES = {
    "R1": "普通图书可续借一次，续借期为 14 天。已有预约的图书不可续借。",
    "R2": "阅览室每天九点开放，十八点闭馆。",
    "R3": "办证需要填写读者登记表。",
}


def inspect_loan(reader_id: str, book_id: str) -> dict:
    record = LOANS.get((reader_id, book_id))
    if record is None:
        return {"status": "not_found"}
    title, times, reserved = record
    return {"status": "found", "title": title, "times": times, "reserved": reserved}


@tool
def lookup(book_id: str, runtime: ToolRuntime[Reader]) -> dict:
    """按 B 加三位数字的图书编号，查询当前读者的有效借阅。"""
    return inspect_loan(runtime.context.reader_id, book_id)


class ClassroomEmbeddings(Embeddings):
    """手写三维词频向量，便于观察相似度，不具备通用语义理解能力。"""
    terms = ("续借", "阅览室", "办证")

    def embed_query(self, text: str) -> list[float]:
        counts = [text.count(t) for t in self.terms]
        size = sqrt(sum(n*n for n in counts)) or 1
        return [n/size for n in counts]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(t) for t in texts]


def build_index():
    docs = [Document(page_content=t, metadata={"source": k}) for k, t in RULES.items()]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=80, chunk_overlap=8, separators=["\n\n", "\n", "。", "，", ""]
    )
    return InMemoryVectorStore.from_documents(
        splitter.split_documents(docs), embedding=ClassroomEmbeddings()
    )


INDEX = build_index()


@tool
def find_rule(question: str) -> dict:
    """检索续借、阅览室或办证规则，每次只传入一个主题。"""
    if sum(t in question for t in ClassroomEmbeddings.terms) != 1:
        return {"status": "clarify"}
    hits = INDEX.similarity_search_with_score(question, k=1)
    if not hits or hits[0][1] < 0.8:
        return {"status": "no_evidence"}
    doc, _ = hits[0]
    return {"source": doc.metadata["source"], "text": doc.page_content}


def save_once(reader_id: str, book_id: str, drafts: set) -> str:
    record = inspect_loan(reader_id, book_id)
    if record["status"] != "found" or record["times"] >= 1 or record["reserved"]:
        return "不符合条件，未保存。"
    key = (reader_id, book_id)
    if key in drafts:
        return "草稿已存在。"
    drafts.add(key)
    return "已保存模拟草稿，未办理续借。"


class Replay(FakeMessagesListChatModel):
    """测试替身只回放预先准备的消息，工具仍由 Agent 实际执行。"""
    def bind_tools(self, tools, **kwargs):
        return self


def call(name, args):
    return AIMessage(content="", tool_calls=[
        {"name": name, "args": args, "id": uuid4().hex, "type": "tool_call"}
    ])


def make_agent(drafts, *, live=False, approve=False):
    @tool
    def draft(book_id: str, runtime: ToolRuntime[Reader]) -> str:
        """读者明确请求时保存一份续借申请草稿，不直接办理续借。"""
        return save_once(runtime.context.reader_id, book_id, drafts)

    if live:
        import os
        from langchain.chat_models import init_chat_model
        model = init_chat_model(os.environ["LIBRARY_MODEL"], model_provider="openai")
    else:
        final = "模拟草稿已保存，借期未变。" if approve else "审核未通过，未保存草稿。"
        model = Replay(responses=[
            call("lookup", {"book_id": "B101"}),
            call("find_rule", {"question": "续借规则"}),
            call("draft", {"book_id": "B101"}),
            AIMessage(content=final),
        ])
    return create_agent(
        model=model,
        tools=[lookup, find_rule, draft],
        system_prompt=(
            "你是图书馆借阅助手。先查本人借阅和规则，给出规则编号。"
            "只有明确要求且符合规则才可准备草稿。以实际工具回执为准，不声称已续借。"
        ),
        context_schema=Reader,
        checkpointer=InMemorySaver(),
        middleware=[
            ModelCallLimitMiddleware(run_limit=8, exit_behavior="error"),
            HumanInTheLoopMiddleware(interrupt_on={
                "draft": {"allowed_decisions": ["approve", "reject"]},
                "lookup": False, "find_rule": False,
            }),
        ],
    )


QUESTION = "请查一下 B101 的续借条件，符合的话帮我存一份申请草稿。"


def run(live=False, approve=False):
    drafts = set()
    agent = make_agent(drafts, live=live, approve=approve)
    config = {"configurable": {"thread_id": uuid4().hex}, "recursion_limit": 30}
    reader = Reader("r1")
    state = agent.invoke({"messages": [HumanMessage(QUESTION)]}, config, context=reader)
    if state.get("__interrupt__"):
        requests = state["__interrupt__"][0].value["action_requests"]
        print("等待审核", requests, "当前草稿数", len(drafts))
        if live:
            approve = input("确认以上动作均可执行？输入 yes 批准，其余拒绝：") == "yes"
        decisions = [{"type": "approve" if approve else "reject"} for _ in requests]
        state = agent.invoke(Command(resume={"decisions": decisions}), config, context=reader)
    for msg in state["messages"]:
        print(msg.type, getattr(msg, "tool_calls", None) or msg.content)
    if state.get("__interrupt__"):
        print("模型又发起了请求，演示到此停止，未继续批准。")
    print("当前草稿数", len(drafts))
    return state, drafts


def chain_demo():
    prompt = ChatPromptTemplate.from_messages([
        ("system", "将读者的问题改写成简短的检索词。"),
        ("human", "{question}"),
    ])
    model = Replay(responses=[AIMessage(content="续借规则")])
    chain = prompt | model | StrOutputParser()
    query = chain.invoke({"question": "借的书还能多看几天吗？"})
    print(query, find_rule.invoke({"question": query}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["chain", "approve", "reject", "live"], nargs="?", default="reject")
    mode = parser.parse_args().mode
    if mode == "chain":
        chain_demo()
    else:
        run(live=mode == "live", approve=mode == "approve")
