# CLAUDE.md - Athena (AI 决策助理)

本文件为 Athena AI Agent 微服务的开发提供指引。

## 项目生态导航 (Ecosystem Navigation)

- **[主控入口 (Meta)](../hotwheel_project_meta/CLAUDE.md)**: 核心规范、工作流与需求池。
- **[管理前端 (Hermes)](../hermes/CLAUDE.md)**: 交互界面与 BFF 转发。
- **[阿波罗 (Apollo)](../apollo/CLAUDE.md)**: 数据 API 与鉴权中心。
- **[阿耳戈斯 (Argus)](../argus/CLAUDE.md)**: 数据采集引擎。

## ⚠️ 强制性开发工作流 (Strict Implementation Workflow)

在开始新功能或需求时，必须严格遵守以下工作流：
1. **分析与规划**: 创建清晰、正式的 `implementation_plan.md` 算子说明解决方案。
2. **寻求批准**: 必须获得用户明确确认后再修改源代码。
3. **逐项执行**: 每次只处理一个需求，严禁大规模并行修改。
4. **测试驱动交付 (TDD)**: 为每一个功能变更编写测试用例（`unittest`）。
5. **验证无回归**: 执行全量测试套件。
6. **标记完成**: 验证成功后在 `../hotwheel_project_meta/requirement.md` 中标记 `[x]`。

## 环境配置

```bash
cd athena
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 构建与运行命令

- **启动 Agent 服务器 (开发模式)**: `PYTHONPATH=. python src/main.py`
- **运行全量测试**: `PYTHONPATH=. python -m unittest discover tests`
- **运行审计审计脚本**: `python tests/test_e2e_scenarios.py`

## 代码架构

### 核心组件

- `src/main.py`: FastAPI 应用入口，定义了 `/chat` 接口。
- `src/agent/graph.py`: LangGraph 状态机定义，包含模型工厂和工具节点。
- `src/agent/tools.py`: 自定义工具集（检索全球库、检索个人车库、统计摘要）。
- `tests/`: 包含针对工厂、鉴权注入、分页和 E2E 场景的测试。

## 开发准则

- **模型中立**: 始终通过 `get_llm()` 工厂获取模型，严禁在节点中硬编码特定供应商的 SDK。
- **身份透传**: 在 `tool_node` 中必须显式从 `config` 提取并注入 `user_token` 到工具参数中。
- **视觉排版**: 
    - 严禁输出 Markdown 表格。
    - 统一采用 **`**[Year] Name**`** + **项目列表** 格式。
- **语言一致性**: 必须实时检测用户语言，并以相同的语言进行总结和回复。
- **安全性**: 
    - 严禁在代码中硬编码 API Key。
    - 敏感 Token 必须通过 Authorization 头透传。
