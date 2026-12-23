# DeepSeek 聊天页面

2601B 第一周周考技能试卷项目：使用 vibe coding 开发类 DeepSeek 聊天页面，含 SSE 流式对话、Markdown 流式渲染、深度思考、联网搜索、会话管理、模型切换与 Docker 三容器编排。

## 目录结构

```
.
├── docs/
│   ├── SPEC.md          规格设计文件
│   ├── PLAN.md          计划文档
│   └── GITFLOW.md       GitFlow 与 Agent 协作约束
├── backend/             FastAPI 后端 + Dockerfile
├── frontend/            React 前端 + Dockerfile + nginx.conf
├── docker-compose.yml   三容器编排（frontend / backend / mysql）
├── .env.example         环境变量模板
└── .gitignore
```

## 环境变量

复制 `.env.example` 为 `.env` 并填入真实值（`.env` 已加入 `.gitignore`，不得提交）：

```bash
cp .env.example .env
```

| 变量 | 说明 |
|---|---|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥（必填） |
| `DEEPSEEK_BASE_URL` | 兼容接口地址，默认 `https://api.deepseek.com` |
| `DEEPSEEK_MODEL_FLASH` | flash 模型标识 |
| `DEEPSEEK_MODEL_V4_PRO` | v4 Pro 模型标识 |
| `SEARCH_API_KEY` | 联网搜索服务密钥（按实际搜索源配置） |
| `JWT_SECRET` | JWT 签名密钥 |
| `MYSQL_ROOT_PASSWORD` / `MYSQL_DATABASE` | 数据库口令与库名 |

## 运行方式

```bash
# 一键启动前端、后端、MySQL 三个容器
docker compose up --build -d
# 访问 http://localhost:8080
```

本地开发模式（不启容器）：

```bash
# 后端（需本地 MySQL 8 与 .env）
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --reload
# 前端（Vite 代理 /api 到 127.0.0.1:8000）
cd frontend && npm run dev
```

测试：`backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v`

## 开发规范

严格遵循 `docs/GITFLOW.md`：`main` 禁改禁推，任务从 `dev` 切 `feature/*`，完成后合并 `dev`，最终推 `dev` 并提 PR 合并 `main`。
