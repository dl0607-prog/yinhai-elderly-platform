from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ================= 枚举 =================
class CognitiveLevel(str, Enum):
    BEGINNER = "beginner"      # 数字操作能力弱，需细粒度拆解、高确认频率
    INTERMEDIATE = "intermediate"  # 中等能力
    ADVANCED = "advanced"      # 能独立操作大部分数字服务


class TaskStatus(str, Enum):
    PENDING = "pending"
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    WAITING_CONFIRM = "waiting_confirm"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RiskLevel(str, Enum):
    LOW = "low"        # 自动执行
    MEDIUM = "medium"  # 建议确认
    HIGH = "high"      # 必须人工确认后执行


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


# ================= 用户与认知画像 =================
class UserProfile(BaseModel):
    user_id: str
    name: Optional[str] = None
    cognitive_level: CognitiveLevel = CognitiveLevel.INTERMEDIATE
    preferred_interaction: str = "voice"  # voice | text | mixed
    confirmation_preference: str = "high"  # low | medium | high
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class UserProfileCreate(BaseModel):
    user_id: str
    name: Optional[str] = None
    cognitive_level: CognitiveLevel = CognitiveLevel.INTERMEDIATE
    preferred_interaction: str = "voice"
    confirmation_preference: str = "high"


# ================= 对话与消息 =================
class ChatMessage(BaseModel):
    message_id: Optional[str] = None
    user_id: str
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Optional[Dict[str, Any]] = None


class ChatRequest(BaseModel):
    user_id: str
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    task_id: Optional[str] = None
    task_status: Optional[TaskStatus] = None
    requires_confirm: bool = False
    confirm_payload: Optional[Dict[str, Any]] = None
    suggested_actions: Optional[List[str]] = None


# ================= 任务 =================
class TaskStep(BaseModel):
    step_id: str
    action: str
    parameters: Dict[str, Any] = {}
    risk_level: RiskLevel = RiskLevel.LOW
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None
    confirmed: bool = False


class TaskCreate(BaseModel):
    user_id: str
    goal: str
    domain: str  # medical | government | life | family
    cognitive_level: Optional[CognitiveLevel] = None


class Task(BaseModel):
    task_id: str
    user_id: str
    goal: str
    domain: str
    status: TaskStatus = TaskStatus.PENDING
    cognitive_level: CognitiveLevel
    steps: List[TaskStep] = []
    current_step_index: int = 0
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


# ================= 记忆 =================
class MemoryItem(BaseModel):
    memory_id: Optional[str] = None
    user_id: str
    content: str
    category: str  # habit | preference | history | contact | medical
    importance: float = 0.5
    created_at: datetime = Field(default_factory=datetime.now)