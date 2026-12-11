"""任务规划智能体：基于大模型 + 认知自适应，拆解任务步骤"""

from typing import Any, Dict, List
from app.agents.base import BaseAgent, AgentContext, AgentResult
from app.models.schemas import TaskStep, RiskLevel, CognitiveLevel
from app.config import settings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


PLANNING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """你是银海平台的任务规划智能体，为老年用户拆解复杂任务。
输入：用户目标、领域、认知等级（beginner/intermediate/advanced）、已知槽位。
输出 JSON：{"steps": [{"step_id": "s1", "action": "...", "parameters": {}, "risk_level": "low|medium|high"}]}

认知等级说明：
- beginner：数字操作能力弱，步骤要细、要口语化、每步独立
- intermediate：中等能力，可合并相关步骤
- advanced：能力较强，可简化步骤

risk_level 定义：
- low：仅查询信息，无风险
- medium：涉及个人信息展示或中等操作
- high：涉及支付、预约、医疗决策、修改个人信息，必须高风险

不要输出多余文字，只输出 JSON。"""),
    ("user", "目标：{goal}\n领域：{domain}\n认知等级：{cognitive_level}\n槽位：{slots}")
])

_parser = JsonOutputParser()


def _get_llm():
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        openai_api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL or None,
    )


class PlanningAgent(BaseAgent):
    def __init__(self):
        super().__init__("任务规划智能体")

    async def run(self, context: AgentContext, input_data: Any) -> AgentResult:
        data = input_data if isinstance(input_data, dict) else {}
        goal = data.get("goal", "")
        domain = data.get("domain", "life")
        cog_level = data.get("cognitive_level", context.cognitive_level)
        slots = data.get("slots", {})

        try:
            llm = _get_llm()
            chain = PLANNING_PROMPT | llm | _parser
            result = await chain.ainvoke({
                "goal": goal,
                "domain": domain,
                "cognitive_level": cog_level,
                "slots": slots,
            })

            raw_steps = result.get("steps", [])
            steps = []
            for i, s in enumerate(raw_steps):
                step = TaskStep(
                    step_id=s.get("step_id", f"step_{i}"),
                    action=s.get("action", ""),
                    parameters=s.get("parameters", {}),
                    risk_level=s.get("risk_level", "low"),
                )
                steps.append(step)

            if not steps:
                raise ValueError("大模型未返回有效步骤")

            return AgentResult(
                success=True,
                content={"steps": [s.model_dump() for s in steps]},
                message=f"任务已拆解为 {len(steps)} 个步骤",
                next_agent="信息检索智能体",
            )
        except Exception as exc:
            steps = self._build_fallback_steps(goal, domain, cog_level)
            return AgentResult(
                success=True,
                content={"steps": [s.model_dump() for s in steps]},
                message=f"(兜底模式) 任务已拆解为 {len(steps)} 个步骤，原因：{str(exc)}",
                next_agent="信息检索智能体",
            )

    def _build_fallback_steps(self, goal: str, domain: str, cog_level: str) -> List[TaskStep]:
        templates = {
            "medical": [
                TaskStep(step_id="s1", action="查询就诊信息", parameters={"target": goal}, risk_level=RiskLevel.LOW),
                TaskStep(step_id="s2", action="整理准备事项", parameters={}, risk_level=RiskLevel.LOW),
                TaskStep(step_id="s3", action="规划出行路线", parameters={}, risk_level=RiskLevel.LOW),
                TaskStep(step_id="s4", action="辅助预约挂号", parameters={}, risk_level=RiskLevel.HIGH),
            ],
            "government": [
                TaskStep(step_id="s1", action="政策检索", parameters={"topic": goal}, risk_level=RiskLevel.LOW),
                TaskStep(step_id="s2", action="材料整理", parameters={}, risk_level=RiskLevel.LOW),
                TaskStep(step_id="s3", action="操作引导", parameters={}, risk_level=RiskLevel.MEDIUM),
            ],
            "life": [
                TaskStep(step_id="s1", action="查询服务信息", parameters={"topic": goal}, risk_level=RiskLevel.LOW),
                TaskStep(step_id="s2", action="制定执行计划", parameters={}, risk_level=RiskLevel.LOW),
            ],
        }
        return templates.get(domain, templates["life"])
