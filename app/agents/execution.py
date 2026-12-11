"""任务执行智能体：在授权边界内调用工具执行具体步骤（可扩展接入第三方 API）"""

from typing import Any, Dict
from app.agents.base import BaseAgent, AgentContext, AgentResult
from app.models.schemas import RiskLevel


class ExecutionAgent(BaseAgent):
    def __init__(self):
        super().__init__("任务执行智能体")
        # 工具注册表：后续可接入真实第三方 API（医疗挂号、社保查询、生活缴费等）
        self.tools = {
            "查询就诊信息": self._mock_query_medical,
            "政策检索": self._mock_query_policy,
            "查询服务信息": self._mock_query_life,
        }

    async def run(self, context: AgentContext, input_data: Any) -> AgentResult:
        """
        输入: 当前待执行步骤 (dict)
        输出: 执行结果
        """
        step = input_data if isinstance(input_data, dict) else {}
        action = step.get("action", "")
        parameters = step.get("parameters", {})
        risk = step.get("risk_level", RiskLevel.LOW.value)

        # 高风险操作不自动执行，返回待确认状态
        if risk == RiskLevel.HIGH.value:
            return AgentResult(
                success=False,
                content=step,
                message=f"高风险操作 '{action}' 需要人工确认后执行",
                next_agent="安全审核智能体",
            )

        # 尝试调用已注册工具
        tool_func = self.tools.get(action)
        if tool_func:
            try:
                result = await tool_func(parameters)
                return AgentResult(
                    success=True,
                    content={"step": step, "result": result},
                    message=f"步骤 '{action}' 执行完成",
                )
            except Exception as exc:
                return AgentResult(
                    success=False,
                    content=step,
                    message=f"步骤 '{action}' 执行失败: {str(exc)}",
                    next_agent="安全审核智能体",
                )

        # 未注册工具时返回模拟成功（便于原型演示）
        return AgentResult(
            success=True,
            content={"step": step, "result": f"已模拟执行: {action}，参数: {parameters}"},
            message=f"步骤 '{action}' 执行完成（模拟）",
        )

    # -------------------- 工具占位符（后续接入真实 API） --------------------
    async def _mock_query_medical(self, parameters: Dict) -> Dict:
        return {"info": "模拟就诊信息：北京协和医院 心内科，2024年12月15日 10:00，已挂号成功。"}

    async def _mock_query_policy(self, parameters: Dict) -> Dict:
        return {"info": "模拟政策信息：养老待遇资格认证可通过人脸认证APP办理，需携带身份证。"}

    async def _mock_query_life(self, parameters: Dict) -> Dict:
        return {"info": "模拟生活信息：附近社区服务中心地址：XX路XX号，电话：010-XXXXXXX。"}
