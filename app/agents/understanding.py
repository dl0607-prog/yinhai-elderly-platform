"""需求理解智能体：基于大模型将老年人自然语言转化为结构化任务意图"""

from typing import Any, Dict
from app.agents.base import BaseAgent, AgentContext, AgentResult
from app.models.schemas import TaskCreate
from app.config import settings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


UNDERSTANDING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """你是银海平台的需求理解智能体，专门服务老年用户。
用户可能通过语音输入，表达口语化、不完整，请你：
1. 识别用户真实意图（就医、政务、生活、家庭协同）
2. 提取关键槽位（时间、地点、人名、金额、医院、科目等）
3. 判定任务领域：medical | government | life | family
4. 输出 JSON，格式：{"goal": "...", "domain": "...", "slots": {}}

如果用户表达太模糊无法判定，domain 设为 "life"，goal 保留原话。
不要拒绝用户请求，尽量理解。"""),
    ("user", "{message}")
])

_llm = None
_parser = JsonOutputParser()


def _get_llm():
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            openai_api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL or None,
        )
    return _llm


class UnderstandingAgent(BaseAgent):
    def __init__(self):
        super().__init__("需求理解智能体")

    async def run(self, context: AgentContext, input_data: Any) -> AgentResult:
        user_message = input_data if isinstance(input_data, str) else str(input_data)

        try:
            llm = _get_llm()
            chain = UNDERSTANDING_PROMPT | llm | _parser
            result = await chain.ainvoke({"message": user_message})

            domain = result.get("domain", "life")
            goal = result.get("goal", user_message)
            slots = result.get("slots", {})

            task_data = TaskCreate(
                user_id=context.user_id,
                goal=goal,
                domain=domain,
                cognitive_level=context.cognitive_level,
            )

            return AgentResult(
                success=True,
                content={
                    **task_data.model_dump(),
                    "slots": slots,
                },
                message=f"已理解需求，领域：{domain}",
                next_agent="任务规划智能体",
            )
        except Exception as exc:
            domain = "life"
            if any(k in user_message for k in ["医生", "医院", "挂号", "复查", "药"]):
                domain = "medical"
            elif any(k in user_message for k in ["社保", "养老", "待遇", "认证", "政务"]):
                domain = "government"

            task_data = TaskCreate(
                user_id=context.user_id,
                goal=user_message,
                domain=domain,
                cognitive_level=context.cognitive_level,
            )

            return AgentResult(
                success=True,
                content={
                    **task_data.model_dump(),
                    "slots": {},
                },
                message=f"(兜底模式) 已理解需求，领域：{domain}，原因：LLM 调用失败({str(exc)})",
                next_agent="任务规划智能体",
            )
