"""认知自适应任务规划：根据用户数字能力动态调整任务拆解粒度、交互复杂度、确认频率"""

from typing import Dict, Any, List
from app.models.schemas import CognitiveLevel, TaskStep, RiskLevel


class AdaptivePlanner:
    def __init__(self):
        # 各认知等级对应的策略参数
        self.strategies = {
            CognitiveLevel.BEGINNER: {
                "max_steps_per_chunk": 1,       # 每次只给一个步骤
                "interaction_complexity": "simple",
                "confirm_frequency": "high",     # 每步都要确认
                "guidance_detail": "detailed",   # 详细引导
            },
            CognitiveLevel.INTERMEDIATE: {
                "max_steps_per_chunk": 3,
                "interaction_complexity": "medium",
                "confirm_frequency": "medium",
                "guidance_detail": "moderate",
            },
            CognitiveLevel.ADVANCED: {
                "max_steps_per_chunk": 10,
                "interaction_complexity": "low",
                "confirm_frequency": "low",
                "guidance_detail": "brief",
            },
        }

    def get_strategy(self, cognitive_level: str) -> Dict[str, Any]:
        level = CognitiveLevel(cognitive_level) if cognitive_level in [e.value for e in CognitiveLevel] else CognitiveLevel.INTERMEDIATE
        return self.strategies[level]

    def adapt_steps(self, steps: List[TaskStep], cognitive_level: str) -> List[List[TaskStep]]:
        """
        将任务步骤按认知等级分块（chunk），返回多个交互轮次。
        """
        strategy = self.get_strategy(cognitive_level)
        chunk_size = strategy["max_steps_per_chunk"]

        chunks = []
        for i in range(0, len(steps), chunk_size):
            chunks.append(steps[i:i + chunk_size])
        return chunks

    def adjust_risk_confirmation(self, step: TaskStep, cognitive_level: str) -> TaskStep:
        """
        认知等级越低，越容易升级确认等级。
        """
        strategy = self.get_strategy(cognitive_level)
        if strategy["confirm_frequency"] == "high" and step.risk_level == RiskLevel.LOW:
            step.risk_level = RiskLevel.MEDIUM  # 新手低风险也建议确认
        return step