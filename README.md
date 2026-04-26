# Athena (雅典娜) - Hot Wheels AI 决策助理

> **“智慧女神，统筹全局。”**

Athena 是 HotWheel 生态系统的智能大脑，基于 LangGraph 构建。它能够通过对话理解用户的意图，并调用后端 API 检索全球目录或用户的私人收藏。

## 🏛️ 核心职责
- **意图理解**: 将用户的自然语言（中/英）转化为精确的数据库查询参数。
- **全链路鉴权**: 支持 JWT 透传，能够安全地代表用户访问其私人收藏。
- **可插拔 LLM**: 完美适配本地 MLX (Apple Silicon 加速) 与云端 Gemini 模型。
- **视觉美化**: 将复杂的数据库数据转化为优雅的 Markdown 卡片列表。

## 🚀 快速启动

### 环境准备
```bash
cd athena
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 环境变量配置
创建 `.env` 文件：
```env
# 选择供应商: google 或 openai
MODEL_PROVIDER=openai
LLM_MODEL=gemma-4-E4B-it-MLX-4bit
LLM_BASE_URL=http://127.0.0.1:9000/v1
LLM_API_KEY=1234

APOLLO_BASE_URL=http://localhost:8000
```

### 启动服务器
```bash
PYTHONPATH=. python src/main.py
```

### 运行审计测试
```bash
python tests/test_e2e_scenarios.py
```

## 🛠️ 技术栈
- **Framework**: LangGraph, LangChain Core
- **LLM Adapters**: langchain-google-genai, langchain-openai
- **API**: FastAPI, Uvicorn, HTTPX

## 🔗 相关链接
- **[项目元管理 (Meta)](../hotwheel_project_meta/)**: 查看需求池与全局规约。
- **[API 服务器 (Apollo)](../apollo/)**: 提供核心数据支撑。
- **[管理前端 (Hermes)](../hermes/)**: Athena 的主交互界面。
