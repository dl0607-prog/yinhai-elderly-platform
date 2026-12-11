"""银海数据库层：SQLAlchemy 异步连接 + 模型定义"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, String, DateTime, Integer, Text, Enum, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
from datetime import datetime
from app.config import settings
import enum


Base = declarative_base()

engine = create_async_engine(settings.DATABASE_URL, echo=False, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# -------------------- 枚举 --------------------
class TaskStatusEnum(enum.Enum):
    PENDING = "pending"
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    WAITING_CONFIRM = "waiting_confirm"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RiskLevelEnum(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class CognitiveLevelEnum(enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


# -------------------- 表模型 --------------------
class UserProfileORM(Base):
    __tablename__ = "user_profiles"

    user_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=True)
    cognitive_level = Column(Enum(CognitiveLevelEnum), default=CognitiveLevelEnum.INTERMEDIATE)
    preferred_interaction = Column(String, default="voice")
    confirmation_preference = Column(String, default="high")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class TaskORM(Base):
    __tablename__ = "tasks"

    task_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False, index=True)
    goal = Column(Text, nullable=False)
    domain = Column(String, default="life")
    status = Column(Enum(TaskStatusEnum), default=TaskStatusEnum.PENDING)
    cognitive_level = Column(Enum(CognitiveLevelEnum), default=CognitiveLevelEnum.INTERMEDIATE)
    current_step_index = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class TaskStepORM(Base):
    __tablename__ = "task_steps"

    step_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String, ForeignKey("tasks.task_id"), nullable=False, index=True)
    action = Column(String, nullable=False)
    parameters = Column(JSONB, default={})
    risk_level = Column(Enum(RiskLevelEnum), default=RiskLevelEnum.LOW)
    status = Column(Enum(TaskStatusEnum), default=TaskStatusEnum.PENDING)
    result = Column(JSONB, nullable=True)
    error = Column(Text, nullable=True)
    confirmed = Column(Boolean, default=False)


class ChatMessageORM(Base):
    __tablename__ = "chat_messages"

    message_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSONB, default={})
