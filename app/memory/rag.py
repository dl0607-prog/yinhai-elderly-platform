"""RAG 检索模块：基于 ChromaDB 的向量检索（原型版）"""

from typing import List, Dict, Any, Optional
import os
import json


class RagStore:
    def __init__(self, persist_dir: str = "./data/vector_store"):
        self.persist_dir = persist_dir
        self.client = None
        self.collection = None
        self._initialized = False
        self._available = False

    def _ensure(self):
        if self._initialized:
            return self._available
        try:
            import chromadb
            os.makedirs(self.persist_dir, exist_ok=True)
            self.client = chromadb.PersistentClient(path=self.persist_dir)
            self.collection = self.client.get_or_create_collection(
                name="yinhai_knowledge",
                metadata={"hnsw:space": "cosine"},
            )
            self._available = True
        except Exception as exc:
            self._available = False
            self.client = None
            self.collection = None
        self._initialized = True
        return self._available

    async def add_documents(self, docs: List[Dict[str, Any]]):
        """docs: [{id, text, metadata}]"""
        if not self._ensure():
            return {"added": 0, "error": "chromadb unavailable"}
        ids = [d["id"] for d in docs]
        texts = [d["text"] for d in docs]
        metadatas = [d.get("metadata", {}) for d in docs]
        self.collection.add(ids=ids, documents=texts, metadatas=metadatas)
        return {"added": len(docs)}

    async def search(self, query: str, top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        if not self._ensure():
            return [{"id": "fallback", "text": "向量数据库不可用，已切换到兜底模式。", "metadata": {}}]
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=filter or {},
        )
        docs = []
        ids_list = results.get("ids", [[]])
        if not ids_list or not ids_list[0]:
            return [{"id": "empty", "text": "未检索到相关知识库内容。", "metadata": {}}]
        for i in range(len(ids_list[0])):
            docs.append({
                "id": ids_list[0][i],
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                "distance": results["distances"][0][i] if results.get("distances") else None,
            })
        return docs


# 全局单例
rag_store = RagStore()


async def rag_search(query: str, user_id: str = "default", top_k: int = 3) -> List[Dict]:
    """对外检索接口"""
    try:
        return await rag_store.search(query=query, top_k=top_k, filter={"user_id": user_id})
    except Exception as exc:
        return [{"id": "fallback", "text": f"检索暂不可用: {str(exc)}", "metadata": {}}]


async def seed_knowledge_base():
    """预置银发生活常用知识（医疗、政务、生活）"""
    docs = [
        {
            "id": "medical_001",
            "text": "就医流程：1. 选择医院和科室；2. 通过医院官网或APP挂号；3. 就诊当天携带身份证、医保卡、既往病历；4. 提前30分钟到达候诊区。",
            "metadata": {"category": "medical", "user_id": "default"}
        },
        {
            "id": "medical_002",
            "text": "复查提醒：建议携带上次检查报告、医生开具的复查单、当日空腹状态（如需抽血检查）。",
            "metadata": {"category": "medical", "user_id": "default"}
        },
        {
            "id": "gov_001",
            "text": "社保查询：可通过\"国家社会保险公共服务平台\"APP或支付宝/微信城市服务查询社保缴费记录和个人账户余额。",
            "metadata": {"category": "government", "user_id": "default"}
        },
        {
            "id": "gov_002",
            "text": "养老待遇资格认证：每年需进行一次认证，可通过\"人脸认证\"APP、社区工作站或银行网点办理。",
            "metadata": {"category": "government", "user_id": "default"}
        },
        {
            "id": "life_001",
            "text": "生活缴费：水电煤气费可通过支付宝、微信城市服务或各地官方APP在线缴纳，建议开启自动续费提醒。",
            "metadata": {"category": "life", "user_id": "default"}
        },
        {
            "id": "life_002",
            "text": "交通出行：老年人可申请敬老卡享受公交地铁票价优惠，携带身份证和老年证到公交公司或地铁服务中心办理。",
            "metadata": {"category": "life", "user_id": "default"}
        },
    ]
    return await rag_store.add_documents(docs)
