"""智能体基类：定义所有银海智能体的统一接口"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel


class AgentContext(BaseModel):
    """智能体执行上下文，在多智能体之间传递状态"""
    user_id: str
    session_id: str
    task_id: Optional[str] = None
    cognitive_level: str = "intermediate"
    metadata: Dict[str, Any] = {}


class AgentResult(BaseModel):
    """智能体执行结果"""
    success: bool
    content: Any = None
    message: str = ""
    next_agent: Optional[str] = None  # 建议下一跳智能体
    metadata: Dict[str, Any] = {}


class BaseAgent(ABC):
    """所有业务智能体的基类"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def run(self, context: AgentContext, input_data: Any) -> AgentResult:
        """执行智能体核心逻辑"""
        ...

    async def invoke(self, context: AgentContext, input_data: Any) -> AgentResult:
        """对外统一入口，包含日志与异常兜底"""
        try:
            return await self.run(context, input_data)
        except Exception as exc:
            return AgentResult(
                success=False,
                message=f"{self.name} 执行失败: {str(exc)}",
            )