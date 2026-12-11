"""安全审核智能体：拦截高风险操作，执行权限分级与人工确认"""

from typing import Any, Dict
from app.agents.base import BaseAgent, AgentContext, AgentResult
from app.models.schemas import RiskLevel


class SecurityAgent(BaseAgent):
    def __init__(self):
        super().__init__("安全审核智能体")

    async def run(self, context: AgentContext, input_data: Any) -> AgentResult:
        """
        输入: 待执行步骤 (dict)
        输出: 审核通过/拒绝/待确认
        """
        step = input_data if isinstance(input_data, dict) else {}
        action = step.get("action", "")
        risk = step.get("risk_level", RiskLevel.LOW.value)

        # 风险分级策略
        if risk == RiskLevel.HIGH.value:
            return AgentResult(
                success=False,
                content=step,
                message=f"⚠️ 高风险操作 '{action}' 已拦截，需老年人或家庭成员确认后方可执行",
                next_agent=None,
                metadata={"requires_confirm": True, "confirm_payload": step},
            )
        elif risk == RiskLevel.MEDIUM.value:
            return AgentResult(
                success=True,
                content=step,
                message=f"中风险操作 '{action}' 建议确认，如无异议可继续",
                next_agent="任务执行智能体",
            )
        else:
            return AgentResult(
                success=True,
                content=step,
                message=f"低风险操作 '{action}' 审核通过",
                next_agent="任务执行智能体",
            )