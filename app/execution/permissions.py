"""权限分级与人工确认机制"""

from typing import Dict, Any
from app.models.schemas import RiskLevel


class PermissionManager:
    HIGH_RISK_ACTIONS = {"支付", "预约", "提现", "修改个人信息", "医疗决策"}

    def classify_risk(self, action: str, parameters: Dict[str, Any]) -> RiskLevel:
        for keyword in self.HIGH_RISK_ACTIONS:
            if keyword in action:
                return RiskLevel.HIGH
        return RiskLevel.LOW

    def requires_confirm(self, risk_level: RiskLevel, cognitive_level: str) -> bool:
        if risk_level == RiskLevel.HIGH:
            return True
        # 新手用户对中风险也要求确认
        if risk_level == RiskLevel.MEDIUM and cognitive_level == "beginner":
            return True
        return False