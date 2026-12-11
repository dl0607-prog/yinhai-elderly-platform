"""银海平台简单接口测试脚本（本地运行）"""

import asyncio
import httpx

BASE = "http://localhost:8000/api/v1"


async def main():
    async with httpx.AsyncClient(timeout=30.0) as client:
        # 1. 健康检查
        r = await client.get("http://localhost:8000/health")
        print("健康检查:", r.json())

        # 2. 创建用户画像
        r = await client.post(f"{BASE}/users/profile", json={
            "user_id": "elder_001",
            "name": "张大爷",
            "cognitive_level": "beginner",
            "preferred_interaction": "voice",
            "confirmation_preference": "high"
        })
        print("创建用户:", r.status_code, r.json())

        # 3. 发起对话
        r = await client.post(f"{BASE}/chat", json={
            "user_id": "elder_001",
            "message": "我想去医院复查心脏",
            "session_id": "sess_001"
        })
        data = r.json()
        print("对话回复:", data.get("reply"))
        print("任务ID:", data.get("task_id"))
        print("需要确认:", data.get("requires_confirm"))

        task_id = data.get("task_id")
        if task_id:
            # 4. 查询任务
            r = await client.get(f"{BASE}/tasks/{task_id}")
            print("任务详情:", r.status_code, r.json())

            # 5. 确认任务（模拟老年人/家属点击同意）
            r = await client.post(f"{BASE}/tasks/{task_id}/confirm", json={"confirmed": True})
            print("确认结果:", r.status_code, r.json())


if __name__ == "__main__":
    asyncio.run(main())
