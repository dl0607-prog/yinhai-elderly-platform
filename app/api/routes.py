"""银海平台 REST API 路由（适配异步数据库引擎）"""

from fastapi import APIRouter, HTTPException
from typing import Optional
import uuid
from datetime import datetime

from app.config import settings
from app.models.schemas import (
    ChatRequest, ChatResponse, UserProfile, UserProfileCreate,
    Task, TaskCreate, TaskStatus, CognitiveLevel,
)
from app.agents.understanding import UnderstandingAgent
from app.agents.planning import PlanningAgent
from app.agents.retrieval import RetrievalAgent
from app.agents.execution import ExecutionAgent
from app.agents.security import SecurityAgent
from app.agents.base import AgentContext
from app.planning.adaptive import AdaptivePlanner
from app.execution.engine import ExecutionEngine
from app.execution.permissions import PermissionManager
from app.memory.kg import kg

router = APIRouter()

understanding_agent = UnderstandingAgent()
planning_agent = PlanningAgent()
retrieval_agent = RetrievalAgent()
execution_agent = ExecutionAgent()
security_agent = SecurityAgent()
adaptive_planner = AdaptivePlanner()
engine = ExecutionEngine()
perm_manager = PermissionManager()


@router.post("/users/profile", response_model=UserProfile)
async def create_profile(profile: UserProfileCreate):
    kg.upsert_user(profile.user_id, {
        "name": profile.name,
        "cognitive_level": profile.cognitive_level,
        "preferred_interaction": profile.preferred_interaction,
        "confirmation_preference": profile.confirmation_preference,
    })
    return UserProfile(**profile.model_dump())


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    主对话入口：
    1. 需求理解 -> 2. 任务规划 -> 3. 信息检索 -> 4. 安全审核 -> 5. 任务执行
    """
    session_id = req.session_id or str(uuid.uuid4())
    user_id = req.user_id

    user_node = kg.get_user_profile(user_id)
    cognitive_level = user_node["properties"]["cognitive_level"] if user_node else settings.COGNITIVE_LEVEL_DEFAULT

    ctx = AgentContext(user_id=user_id, session_id=session_id, cognitive_level=cognitive_level)

    res1 = await understanding_agent.invoke(ctx, req.message)
    if not res1.success:
        return ChatResponse(session_id=session_id, reply=f"理解需求失败：{res1.message}")

    task_data = res1.content
    task_id = str(uuid.uuid4())

    res2 = await planning_agent.invoke(ctx, task_data)
    if not res2.success:
        return ChatResponse(session_id=session_id, reply=f"任务规划失败：{res2.message}")

    steps_data = res2.content.get("steps", [])
    steps = []
    for i, s in enumerate(steps_data):
        step = TaskStep(
            step_id=s.get("step_id", f"step_{i}"),
            action=s.get("action", ""),
            parameters=s.get("parameters", {}),
            risk_level=s.get("risk_level", "low"),
        )
        step = adaptive_planner.adjust_risk_confirmation(step, cognitive_level)
        steps.append(step)

    task = Task(
        task_id=task_id,
        user_id=user_id,
        goal=req.message,
        domain=task_data.get("domain", "life"),
        cognitive_level=CognitiveLevel(cognitive_level),
        steps=steps,
        status=TaskStatus.PLANNED,
    )
    await engine.create_task(task)

    res3 = await retrieval_agent.invoke(ctx, req.message)

    next_step = await engine.next_step(task_id)
    if not next_step:
        return ChatResponse(session_id=session_id, reply="未生成可执行步骤", task_id=task_id, task_status=task.status)

    res4 = await security_agent.invoke(ctx, next_step.model_dump())
    requires_confirm = res4.metadata.get("requires_confirm", False)

    reply = f"{res4.message}\n\n建议下一步：{next_step.action}"
    if requires_confirm:
        reply += "\n👉 此操作涉及敏感信息，请确认后继续。"

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        task_id=task_id,
        task_status=task.status,
        requires_confirm=requires_confirm,
        confirm_payload=next_step.model_dump() if requires_confirm else None,
        suggested_actions=[s.action for s in steps],
    )


@router.post("/tasks/{task_id}/confirm")
async def confirm_task(task_id: str, confirmed: bool):
    task = await engine.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    next_step = await engine.next_step(task_id)
    if next_step:
        await engine.confirm_step(task_id, next_step.step_id, confirmed)
        if confirmed:
            res = await execution_agent.invoke(
                AgentContext(user_id=task.user_id, session_id="confirm", cognitive_level=task.cognitive_level.value),
                next_step.model_dump(),
            )
            await engine.complete_step(task_id, next_step.step_id, result=res.content)
        return {"task_id": task_id, "confirmed": confirmed, "message": "确认已记录"}
    return {"task_id": task_id, "message": "无待确认步骤"}


@router.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: str):
    task = await engine.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task
