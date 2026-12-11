"""知识图谱模块（简化版）：用户画像、生活习惯、服务偏好关系图

原型使用内存字典模拟图结构，生产环境可替换为 Neo4j。
"""

from typing import Dict, List, Any, Optional
from datetime import datetime


class KnowledgeGraph:
    def __init__(self):
        # nodes: {node_id: {label, properties}}
        self.nodes: Dict[str, Dict] = {}
        # edges: {source_id: {target_id: [relation, ...]}}
        self.edges: Dict[str, Dict[str, List[str]]] = {}

    def upsert_user(self, user_id: str, properties: Dict[str, Any]):
        self.nodes[user_id] = {"label": "User", "properties": properties, "updated_at": datetime.now().isoformat()}

    def add_relation(self, source: str, target: str, relation: str):
        self.edges.setdefault(source, {}).setdefault(target, [])
        if relation not in self.edges[source][target]:
            self.edges[source][target].append(relation)

    def get_user_profile(self, user_id: str) -> Optional[Dict]:
        return self.nodes.get(user_id)

    def get_related(self, user_id: str, relation: str) -> List[str]:
        targets = self.edges.get(user_id, {})
        result = []
        for target, rels in targets.items():
            if relation in rels:
                result.append(target)
        return result


kg = KnowledgeGraph()