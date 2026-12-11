"""信息检索智能体：基于 RAG 从个人生活知识库与公共服务知识库检索信息"""

from typing import Any, Dict, List
from app.agents.base import BaseAgent, AgentContext, AgentResult
from app.memory.rag import rag_search


class RetrievalAgent(BaseAgent):
    def __init__(self):
        super().__init__("信息检索智能体")

    async def run(self, context: AgentContext, input_data: Any) -> AgentResult:
        """
        输入: 用户查询字符串 或 任务步骤字典
        输出: 检索到的相关服务信息列表
        """
        if isinstance(input_data, dict):
            query = input_data.get("action", "") or input_data.get("goal", "")
        else:
            query = str(input_data)

        docs = await rag_search(query, user_id=context.user_id, top_k=3)

        # 将检索结果组织成老年人易读的摘要
        summaries = []
        for d in docs:
            text = d.get("text", "")
            if text and not text.startswith("向量数据库不可用") and not text.startswith("未检索到"):
                summaries.append(text)

        if not summaries:
            summaries.append("未检索到匹配的服务信息，建议您提供更多细节（如医院名称、科室、具体业务），我再帮您查询。")

        return AgentResult(
            success=True,
            content={"documents": docs, "summaries": summaries},
            message=f"已检索到 {len([s for s in summaries if not s.startswith('未检索到')])} 条相关信息",
            next_agent="任务执行智能体",
        )
