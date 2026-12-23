# 规格设计文件 — DeepSeek 聊天页面

> 项目：2601B 第一周周考技能试卷 · 项目名称「DeepSeek 的聊天页面」
> 版本：v1.0 | 编写方式：vibe coding（规格先行，代码随后）

## 1. 项目目标

使用 vibe coding 开发一套类 DeepSeek 的 Web 聊天页面，支持用户登录注册、SSE 流式对话、Markdown 流式渲染、深度思考、联网搜索、会话管理与模型切换，并完成 GitFlow 协作与 Docker 三容器编排。

## 2. 技术栈与版本基线

| 层 | 技术 | 说明 |
|---|---|---|
| 前端 | React 18 + Vite 5 + TypeScript + Tailwind CSS | 静态构建产物由 Nginx 托管 |
| Markdown | react-markdown + remark-gfm | 支持流式增量渲染、代码块、表格、列表 |
| 后端 | FastAPI + Uvicorn + Pydantic v2 | 提供 REST 与 SSE 接口 |
| 数据库 | MySQL 8 + SQLAlchemy 2 + PyMySQL | 用户、会话、消息持久化 |
| 鉴权 | JWT（PyJWT）+ bcrypt | 所有业务接口按 user_id 隔离 |
| 外部调用 | httpx（AsyncClient，stream 模式） | 转发 DeepSeek API 与联网搜索 |
| 部署 | Docker + Docker Compose | frontend / backend / mysql 三容器 |

## 3. 功能规格与验收标准

### F1 用户登录与注册（10 分）
- 注册：用户名 3–32 字符、密码 ≥6 位，用户名唯一；密码 bcrypt 哈希存储，禁止明文。
- 登录：校验通过后签发 JWT（7 天有效），前端存 localStorage 并在请求头带 `Authorization: Bearer <token>`。
- 验收：重复用户名返回 409；错误密码返回 401；未登录访问业务接口返回 401；刷新页面仍保持登录态。

### F2 SSE 流式对话输出（功能说明隐含，主链路）
- 前端通过 `fetch` 读取 `text/event-stream`，逐块解析 SSE `data:` 行；支持「停止生成」（AbortController）。
- 后端以 `StreamingResponse(media_type="text/event-stream")` 转发上游流，禁用代理缓冲（Nginx `X-Accel-Buffering: no`、`proxy_buffering off`）。
- 验收：首字延迟可见、逐字/逐块输出、断连后不崩溃、网络异常有错误提示。

### F3 Markdown 流式渲染（5 分）
- 回答正文在流式到达过程中实时以 Markdown 渲染，支持标题、列表、加粗、引用、代码块、表格、行内代码。
- 代码块带语言标识与复制按钮；未闭合代码块在流式过程中不报错。
- 验收：发送「用表格列出 3 个前端框架」等提示词，表格与代码块格式正确。

### F4 深度思考（10 分）
- 开关 `enable_deep_think` 开启后，请求 DeepSeek 兼容接口并开启思考模式，透传 `reasoning_content` 增量。
- 前端以可折叠「深度思考」面板实时展示思考过程，正文到达后可默认折叠但可展开。
- 验收：开启开关时思考面板有内容且先于/伴随正文出现；关闭开关时不展示思考面板。

### F5 联网搜索（10 分）
- 开关 `enable_web_search` 开启后，后端先调用可配置的搜索适配层获取 Top-N 结果，将来源标题、URL、摘要注入对话上下文，再请求模型生成带引用的回答。
- SSE 通过 `search` 事件推送来源列表，前端展示可点击的引用卡片。
- 验收：开启开关时返回来源卡片且不阻塞过久；搜索服务不可用时降级为「搜索暂不可用」提示，对话仍可继续。

### F6 会话管理（5 分）
- 会话列表按 `updated_at` 倒序；新建会话（生成默认标题并跳转）；重命名（行内编辑或弹窗）；删除（二次确认，级联删除消息）。
- 所有操作严格按 `user_id` 过滤，A 用户不可见/不可操作 B 用户会话。
- 验收：新建→发消息→重命名→删除全链路刷新后状态一致。

### F7 模型切换（5 分）
- 顶部提供 `flash` / `v4 Pro` 手动切换，映射为可配置的上游模型标识（`.env` 中 `DEEPSEEK_MODEL_FLASH`、`DEEPSEEK_MODEL_V4_PRO`）。
- 切换仅影响后续请求，消息记录保存当次所用 `model` 字段。
- 验收：切换后发送的每条消息在数据库中记录对应模型，界面显示当前模型。

### F8 运行质量（5 分）
- 全功能无报错、无控制台异常、无未处理 Promise rejection；空输入、超长输入、断网、接口 401/500 均有明确处理。

## 4. 数据模型（MySQL DDL）

```sql
CREATE TABLE users (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(32) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE conversations (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  title VARCHAR(100) NOT NULL DEFAULT '新会话',
  model VARCHAR(32) NOT NULL DEFAULT 'flash',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_user_updated (user_id, updated_at),
  CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE messages (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  conversation_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  role ENUM('user','assistant') NOT NULL,
  content TEXT NOT NULL,
  reasoning_content LONGTEXT NULL,
  search_sources JSON NULL,
  model VARCHAR(32) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_msg_conv (conversation_id, id),
  CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 5. API 契约

| 方法 | 路径 | 请求 | 响应 |
|---|---|---|---|
| POST | `/api/auth/register` | `{username, password}` | `{access_token, token_type}` |
| POST | `/api/auth/login` | `{username, password}` | `{access_token, token_type}` |
| GET | `/api/conversations` | — | `[{id, title, model, updated_at}]` |
| POST | `/api/conversations` | `{title?}` | `{id, title, model, updated_at}` |
| PATCH | `/api/conversations/{id}` | `{title}` | `{id, title, ...}` |
| DELETE | `/api/conversations/{id}` | — | `204` |
| GET | `/api/conversations/{id}/messages` | — | `[{id, role, content, reasoning_content, search_sources, model, created_at}]` |
| POST | `/api/chat/stream` | `{conversation_id, content, model, enable_deep_think, enable_web_search}` | `text/event-stream` |

### SSE 事件格式

```
event: meta
data: {"message_id": 123, "model": "flash", "search": true}

event: search
data: {"sources": [{"title": "...", "url": "...", "snippet": "..."}]}

event: reasoning
data: {"delta": "..."}

event: delta
data: {"delta": "..."}

event: done
data: {"message_id": 123, "usage": {"prompt_tokens": 0, "completion_tokens": 0}}

event: error
data: {"message": "上游服务异常"}
```

## 6. 页面与交互规格

- **布局**：左侧固定宽度会话栏（260px，可折叠）+ 右侧主聊天区（顶部模型/开关工具条 + 中部消息流 + 底部输入框）。
- **视觉**：参考 DeepSeek 简洁风格，浅色为主、圆角卡片、清晰层级；发送中显示「停止」按钮与流式光标。
- **消息区**：用户消息右对齐气泡；助手消息左对齐，含深度思考折叠块、联网来源卡片、Markdown 正文。
- **响应式**：窄屏时会话栏以抽屉形式呼出。

## 7. 安全与配置

- 所有密钥、数据库口令经环境变量注入，**禁止硬编码**；仓库仅提交 `.env.example`。
- 用户输入在 React 中默认转义；Markdown 渲染禁用原始 HTML（`rehype-raw` 不启用），防 XSS。
- SQL 全部通过 SQLAlchemy ORM 参数化绑定；查询按 `user_id` 下推到 SQL 层过滤。
- 上游 API 超时与错误统一捕获，不向前端泄露密钥或内部堆栈。

## 8. 部署规格

- `backend/Dockerfile`：`python:3.11-slim`，安装 `requirements.txt`，`uvicorn app.main:app --host 0.0.0.0 --port 8000`。
- `frontend/Dockerfile`：多阶段构建，`node:20-alpine` 构建 Vite → `nginx:alpine` 托管，`nginx.conf` 将 `/api` 反代到 `backend:8000` 并关闭缓冲。
- `docker-compose.yml`：编排 `mysql:8`（healthcheck + 数据卷）、`backend`（depends_on mysql healthy）、`frontend`（depends_on backend）。
- 验收：`docker compose up --build` 后访问 `http://localhost:8080` 完成一次完整登录→流式对话。

## 9. 评分对照总表（100 分）

| 类别 | 得分点 | 分值 |
|---|---|---|
| 开发规范 | 前端 React / 后端 FastAPI / MySQL 初始化配置 | 5 |
| 开发规范 | 规格设计文件、计划文档 | 5 |
| 开发规范 | GitFlow 设计与 Agent 严格遵守 | 10 |
| 开发规范 | 推 dev 到远程 + 提交 PR 合并 main | 10 |
| 开发规范 | 远程仓库 main 分支保护（禁删/禁推，仅 PR） | 5 |
| 开发规范 | Docker 容器化部署 | 5 |
| 开发规范 | AI 生成前后端 Dockerfile | 5 |
| 开发规范 | Docker Compose 三容器编排 | 5 |
| 开发任务 | 全功能正常、无报错无 bug | 5 |
| 开发任务 | 登录、注册 | 10 |
| 开发任务 | Markdown 流式渲染 | 5 |
| 开发任务 | 深度思考 | 10 |
| 开发任务 | 联网搜索 | 10 |
| 开发任务 | 会话管理（列表/新建/删除/重命名） | 5 |
| 开发任务 | 模型切换（flash / v4 Pro） | 5 |
