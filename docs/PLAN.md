# 计划文档 — DeepSeek 聊天页面

> 依据 `docs/SPEC.md` 制定 | 考试总时长 3 小时 30 分钟（含理论试卷）| 机试目标用时约 2 小时 55 分钟

## 1. 执行策略

- **规格先行**：先落 `SPEC.md` / `PLAN.md` / `GITFLOW.md`，再写任何业务代码。
- **单任务单分支**：每个 task 从 `dev` 切 `feature/xxx`，完成即合并回 `dev`，禁止在 `main` 上改代码。
- **纵向切片**：每个功能切片尽量打通「数据库 → API → 前端」，每完成一片立即运行验证，不堆积未验证代码。
- **容器后置但预留**：初始化阶段就按容器化目录结构组织，最后补齐 Dockerfile 与 Compose。

## 2. 任务分解与分支映射

| 编号 | 任务 | 分支 | 依赖 | 复杂度 | 验收方式 |
|---|---|---|---|---|---|
| T0 | 项目初始化、SPEC/PLAN/GITFLOW、远程 main 保护 | `dev` | — | 低 | 目录齐备、分支保护生效 |
| T1 | 后端骨架：FastAPI + MySQL 连接 + 建表 + 配置 | `feature/backend-init` | T0 | 低 | `uvicorn` 启动、MySQL 连通 |
| T2 | 用户注册/登录/JWT 鉴权 | `feature/auth` | T1 | 中 | 注册→登录→鉴权冒烟通过 |
| T3 | 会话 CRUD（列表/新建/重命名/删除） | `feature/conversation` | T2 | 中 | 四操作 + 用户隔离验证 |
| T4 | DeepSeek SSE 流式对话 + 历史消息落库 | `feature/sse-chat` | T3 | 高 | 真实 SSE 逐字输出、无报错 |
| T5 | Markdown 流式渲染前端 | `feature/markdown` | T4 | 中 | 表格/代码块流式渲染正确 |
| T6 | 深度思考（reasoning_content 透传与折叠展示） | `feature/deep-think` | T4 | 中 | 开关生效、思考面板有内容 |
| T7 | 联网搜索（检索适配层 + 来源卡片） | `feature/web-search` | T4 | 高 | 开关生效、来源卡片展示 |
| T8 | 模型切换 flash / v4 Pro | `feature/model-switch` | T4 | 低 | 切换后消息 model 字段正确 |
| T9 | 全功能联调与异常边界处理 | `dev` | T2–T8 | 中 | 端到端走查无控制台报错 |
| T10 | 推 dev → PR 合并 main | `dev → main` | T9 | 低 | PR 记录与合并完成 |
| T11 | 前后端 Dockerfile + Compose 三容器 | `feature/dockerize` | T10 | 中 | `docker compose up --build` 跑通 |

## 3. 时间盒

| 阶段 | 任务 | 建议用时 | 累计 |
|---|---|---|---|
| 0 | 考前合规（录屏/录音/桌面标识）+ T0 | 20 min | 0:20 |
| 1 | T1 + T2 后端与认证 | 25 min | 0:45 |
| 2 | T3 会话管理 | 20 min | 1:05 |
| 3 | T4 SSE 主链路 | 35 min | 1:40 |
| 4 | T5 + T6 + T8 渲染/思考/切换 | 30 min | 2:10 |
| 5 | T7 联网搜索 | 20 min | 2:30 |
| 6 | T9 联调排错 | 15 min | 2:45 |
| 7 | T10 推 dev + PR 合并 main | 10 min | 2:55 |
| 8 | T11 Docker 化与验收 | 20 min | 3:15 |
| 9 | 文档归档、命名、拷 U 盘、停录屏 | 15 min | 3:30 |

> 若理论试卷占用部分时间，按 T4 → T2/T3 → T5/T6/T8 → T7 → T10/T11 的优先级压缩，确保核心流式链路与 30 分规范项不丢。

## 4. 关键路径与风险

| 风险 | 影响 | 缓解措施 |
|---|---|---|
| DeepSeek API Key 未写入 `.env` 或额度不足 | T4/T6/T7 全部阻塞 | 开考前验证 Key 可用性；准备兼容 OpenAI 格式的兜底地址 |
| 上游思考模式字段名差异 | T6 无内容 | 同时兼容 `reasoning_content` 与 `delta.reasoning_content` |
| 联网搜索无可用第三方 API | T7 失分 | 检索层做成可替换接口，先用可配置搜索源；搜索失败时降级提示而非中断对话 |
| Nginx / SSE 缓冲导致流式变「一次性输出」 | T4/T5 失分 | 响应头 `Cache-Control: no-cache`、`X-Accel-Buffering: no`，Nginx 关闭 `proxy_buffering` |
| GitFlow 证据缺失 | 30 分规范项失分 | 每步保留 commit 与 PR 记录；严格遵守 main 禁改 |
| 容器内 MySQL 启动慢于后端 | Compose 启动失败 | Compose 配置 healthcheck + `depends_on: condition: service_healthy` + 后端重试 |

## 5. 每一步的验证清单

- 写 → 验 → 报：每完成一个 T 编号，执行编译/构建/启动/冒烟四类检查中的适用项，再进入下一任务。
- T0 结束：文档齐备、分支结构建好、`.env.example` 不含真实密钥。
- T4 结束：curl 直连 `/api/chat/stream` 能看到连续 `event: delta` 数据块。
- T9 结束：注册→登录→新建会话→开深度思考与联网→流式输出→重命名→删除→切换模型→刷新，全程无报错。
- T11 结束：`docker compose ps` 三个容器均 Up，浏览器访问前端可完成一次完整对话。

## 6. 交付物清单

- `docs/SPEC.md`、`docs/PLAN.md`、`docs/GITFLOW.md`
- `backend/`、`frontend/`、`docker-compose.yml`、`.env.example`、`README.md`
- Git 仓库：main / dev / feature 分支与 PR 记录
- 按「学院+班级+姓名+周考」命名的试卷文档与完整考试录屏，存入 U 盘
