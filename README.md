# 银海 —— 老年人智慧生活服务平台

基于大模型多智能体协同与认知自适应的适老化智慧生活服务平台原型。

## 项目结构

```
yinling_zhineng/
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置中心
│   ├── models/schemas.py    # 数据模型（Pydantic）
│   ├── agents/              # 五大智能体
│   │   ├── base.py          # 智能体基类
│   │   ├── understanding.py # 需求理解
│   │   ├── planning.py      # 任务规划
│   │   ├── retrieval.py     # 信息检索（RAG）
│   │   ├── execution.py     # 任务执行
│   │   └── security.py      # 安全审核
│   ├── memory/              # 长期记忆
│   │   ├── rag.py           # ChromaDB 向量检索
│   │   └── kg.py            # 知识图谱简化版
│   ├── planning/            # 认知自适应规划
│   │   └── adaptive.py
│   ├── execution/           # 执行引擎与权限
│   │   ├── engine.py        # 状态机执行
│   │   └── permissions.py   # 权限分级
│   └── api/
│       └── routes.py        # REST API
├── data/
│   ├── knowledge/           # 服务知识库文档
│   └── vector_store/        # 向量数据库持久化
├── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## 快速启动

### 1. 安装依赖
```bash
cd /Users/pengzige/yinling_zhineng
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入你的 OPENAI_API_KEY
```

### 2. 启动基础设施（可选，原型可跳过）
```bash
docker-compose up -d
```

### 3. 启动 API 服务
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 接口测试
```bash
# 创建用户画像
curl -X POST "http://localhost:8000/api/v1/users/profile" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"user_001","name":"张大爷","cognitive_level":"beginner","preferred_interaction":"voice"}'

# 发起对话
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"user_001","message":"我想去医院复查心脏","session_id":"sess_001"}'

# 查看任务
curl "http://localhost:8000/api/v1/tasks/<task_id>"
```

## Cursor / VSCode 协作建议

1. 打开项目文件夹，安装 Python 插件与 Cursor
2. 在 `app/agents/` 下每个智能体文件独立，可单独让 AI 插件补充 LLM 调用逻辑
3. `app/planning/adaptive.py` 是核心算法创新点，建议重点迭代
4. `app/memory/rag.py` 可替换为 Milvus/PGVector 等生产向量库
5. 所有文件都有完整类型注解和 docstring，方便 AI 插件理解上下文

## 后续扩展

- 接入真实 LLM（替代 `understanding.py` 中的规则兜底）
- 对接医疗/政务/生活服务第三方 API（在 `execution.py` 中实现）
- 增加语音输入输出前端（适老化大字界面）
- 增加家庭成员协同界面与权限审批流