"""执行引擎：基于 PostgreSQL 的任务状态机，支持持久化与异常恢复"""

from typing import Any, Dict, List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import (
    AsyncSessionLocal, TaskORM, TaskStepORM,
    TaskStatusEnum, RiskLevelEnum, CognitiveLevelEnum,
)
from app.models.schemas import Task, TaskStep, TaskStatus


class ExecutionEngine:
    def __init__(self):
        pass

    async def _session(self) -> AsyncSession:
        return AsyncSessionLocal()

    async def create_task(self, task: Task) -> Task:
        async with await self._session() as session:
            orm = TaskORM(
                task_id=task.task_id,
                user_id=task.user_id,
                goal=task.goal,
                domain=task.domain,
                status=TaskStatusEnum[task.status.value],
                cognitive_level=CognitiveLevelEnum[task.cognitive_level.value],
                current_step_index=task.current_step_index,
            )
            session.add(orm)
            for step in task.steps:
                session.add(TaskStepORM(
                    step_id=step.step_id,
                    task_id=task.task_id,
                    action=step.action,
                    parameters=step.parameters,
                    risk_level=RiskLevelEnum[step.risk_level.value],
                    status=TaskStatusEnum[step.status.value],
                    result=step.result,
                    error=step.error,
                    confirmed=step.confirmed,
                ))
            await session.commit()
        return task

    async def get_task(self, task_id: str) -> Optional[Task]:
        async with await self._session() as session:
            result = await session.execute(select(TaskORM).where(TaskORM.task_id == task_id))
            orm = result.scalar_one_or_none()
            if not orm:
                return None
            steps_result = await session.execute(
                select(TaskStepORM).where(TaskStepORM.task_id == task_id)
            )
            step_orms = steps_result.scalars().all()
        return self._orm_to_task(orm, step_orms)

    async def next_step(self, task_id: str) -> Optional[TaskStep]:
        task = await self.get_task(task_id)
        if not task:
            return None
        idx = task.current_step_index
        if idx < len(task.steps):
            return task.steps[idx]
        return None

    async def complete_step(self, task_id: str, step_id: str, result: Any = None, error: Optional[str] = None):
        async with await self._session() as session:
            await session.execute(
                update(TaskStepORM)
                .where(TaskStepORM.task_id == task_id, TaskStepORM.step_id == step_id)
                .values(
                    status=TaskStatusEnum.FAILED if error else TaskStatusEnum.COMPLETED,
                    result=result,
                    error=error,
                )
            )
            # 推进索引
            await session.execute(
                update(TaskORM)
                .where(TaskORM.task_id == task_id)
                .values(current_step_index=TaskORM.current_step_index + 1,
                        updated_at=datetime.utcnow())
            )
            # 检查是否全部完成
            steps = await session.execute(
                select(TaskStepORM).where(TaskStepORM.task_id == task_id)
            )
            all_steps = steps.scalars().all()
            if all(s.status == TaskStatusEnum.COMPLETED for s in all_steps):
                await session.execute(
                    update(TaskORM)
                    .where(TaskORM.task_id == task_id)
                    .values(status=TaskStatusEnum.COMPLETED, completed_at=datetime.utcnow())
                )
            elif error:
                await session.execute(
                    update(TaskORM)
                    .where(TaskORM.task_id == task_id)
                    .values(status=TaskStatusEnum.FAILED)
                )
            else:
                await session.execute(
                    update(TaskORM)
                    .where(TaskORM.task_id == task_id)
                    .values(status=TaskStatusEnum.IN_PROGRESS)
                )
            await session.commit()

    async def confirm_step(self, task_id: str, step_id: str, confirmed: bool):
        async with await self._session() as session:
            await session.execute(
                update(TaskStepORM)
                .where(TaskStepORM.task_id == task_id, TaskStepORM.step_id == step_id)
                .values(confirmed=confirmed)
            )
            await session.commit()

    @staticmethod
    def _orm_to_task(orm: TaskORM, step_orms: List[TaskStepORM]) -> Task:
        return Task(
            task_id=orm.task_id,
            user_id=orm.user_id,
            goal=orm.goal,
            domain=orm.domain,
            status=TaskStatus(orm.status.value),
            cognitive_level=CognitiveLevel(orm.cognitive_level.value),
            steps=[
                TaskStep(
                    step_id=s.step_id,
                    action=s.action,
                    parameters=s.parameters or {},
                    risk_level=RiskLevel(s.risk_level.value),
                    status=TaskStatus(s.status.value),
                    result=s.result,
                    error=s.error,
                    confirmed=s.confirmed,
                )
                for s in sorted(step_orms, key=lambda x: x.step_id)
            ],
            current_step_index=orm.current_step_index,
            created_at=orm.created_at,
            updated_at=orm.updated_at,
            completed_at=orm.completed_at,
        )
