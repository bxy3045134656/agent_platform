# 🤖 AgentHub — 多智能体协作平台

让 AI 团队为你工作。一键提交需求，Agent 自动协作完成。

## 功能

- **一键部署任务**：描述需求，Agent 团队自动分析、拆解、协作、交付
- **多Agent协作系统**：Leader 协调 + 专业 Agent 分工执行
- **团队自定义**：角色、性格、技能、协作模式全部可配置
- **实时可视化**：Agent 工位、通讯流、Token 监控全部实时
- **游戏化工位**：Agent 有形象、有状态、有动画
- **多模型支持**：GPT-4o, Claude, Gemini, DeepSeek, Qwen 等

## 快速开始

### 方式一：本地开发

```bash
# 1. 启动后端
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env  # 填入你的 API Key
python -m app.main

# 2. 启动前端（新终端）
cd frontend
npm install
npm run dev

# 访问 http://localhost:5173
```

### 方式二：Docker 一键启动

```bash
cp .env.example .env  # 填入你的 API Key
docker-compose up -d

# 前端: http://localhost:3000
# API文档: http://localhost:8000/docs
```

### 方式三：Demo模式（无需API Key）

不填 API Key 也能跑，使用模拟响应体验完整流程。

```bash
cd backend
pip install -r requirements.txt
python -m app.main
# 访问 http://localhost:8000
```

## 架构

```
前端 (React + TS + Tailwind + Framer Motion)
    ↕ WebSocket + REST API
后端 (Python FastAPI)
    ├── 编排引擎 (Orchestrator)
    ├── Agent 运行时 (角色系统 + 记忆 + 工具)
    ├── LLM 网关 (LiteLLM / OpenAI / Demo)
    ├── 消息总线 (Redis Pub/Sub)
    └── 导出引擎 (Word / PDF / Code)
数据层 (PostgreSQL + Redis)
```

## 项目结构

```
agent-platform/
├── backend/              # Python FastAPI 后端
│   ├── app/
│   │   ├── api/          # REST API + WebSocket
│   │   ├── core/         # 编排引擎 + LLM 网关
│   │   ├── agents/       # Agent 定义
│   │   └── models/       # 数据模型
│   └── requirements.txt
├── frontend/             # React + TypeScript 前端
│   ├── src/
│   │   ├── components/   # UI 组件
│   │   ├── hooks/        # WebSocket 等
│   │   ├── stores/       # Zustand 状态
│   │   └── App.tsx       # 主应用
│   └── package.json
├── docker-compose.yml    # 一键部署
└── .env.example          # 环境变量模板
```

## 协作模式

| 模式 | 说明 |
|------|------|
| 层级式 | Leader 分配任务，Agent 执行后汇报 |
| 流水线 | 顺序执行，上一步输出是下一步输入 |
| 民主式 | Agent 投票决策 |
| 竞争式 | 多方案 PK，择优录用 |

## Agent 角色

- 👨‍💼 **Leader** — 项目负责人，协调调度
- ✍️ **Writer** — 内容撰写，编辑润色
- 🔍 **Researcher** — 数据调研，信息收集
- ⚛️ **Developer** — 代码开发，架构设计
- 🧪 **Tester** — 质量测试，Bug 检测
- 🎨 **Designer** — UI/UX 设计
- 📊 **Analyst** — 数据分析，洞察提炼

## License

MIT
