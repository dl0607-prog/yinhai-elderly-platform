from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # LLM 配置 (支持 OpenAI、Azure、本地模型等)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TEMPERATURE: float = 0.3

    # 数据库
    DATABASE_URL: str = "postgresql+asyncpg://yinling:yinling@localhost:5432/yinling"
    REDIS_URL: str = "redis://localhost:6379/0"

    # 向量数据库 (Chroma 作为轻量级原型，生产可替换 Milvus/PGVector)
    CHROMA_PERSIST_DIR: str = "/Users/pengzige/yinling_zhineng/data/vector_store"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # 知识图谱 (Neo4j，原型可简化为内存/JSON)
    NEO4J_URI: Optional[str] = None
    NEO4J_USER: Optional[str] = None
    NEO4J_PASSWORD: Optional[str] = None

    # 系统安全
    SECRET_KEY: str = "yinling-dev-secret-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    # 自适应规划阈值
    COGNITIVE_LEVEL_DEFAULT: str = "intermediate"  # beginner | intermediate | advanced

    class Config:
        env_file = ".env"


settings = Settings()