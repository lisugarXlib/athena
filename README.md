![Athena](./LOGO.png)

# Athena (雅典娜) - Hot Wheels AI 决策助理

> **“智慧女神，统筹全局。”**

## 🏛️ 寓意与起源
**寓意：智慧女神** —— 统筹全局知识，为收藏家提供专业咨询。

## 🏛️ 核心职责
- **独立 AI Agent 微服务**: 基于 LangGraph 构建的决策中心。
- **多轮对话逻辑**: 支持复杂的意图理解与上下文关联。
- **私人车库数据检索**: 智能连接 Apollo API，实现个性化数据查询。

## 🛠️ 核心能力
- **可插拔 LLM**: 完美适配本地 MLX (Apple Silicon 加速) 与云端 Gemini 模型。
- **全链路身份透传**: 支持 JWT 安全传递，代表用户安全访问私有数据。
- **精准统计**: 自动纠正 LLM 的计数幻觉，提供 100% 准确的库存报告。

## 🚀 快速启动

### 环境准备
```bash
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
