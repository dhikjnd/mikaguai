# GitFlow 规范与 Agent 协作约束

> 对应试卷评分：设计合理的 GitFlow 并要求 Agent 严格遵守（10 分）+ 远程 main 保护（5 分）+ 推 dev 并提交 PR（10 分）

## 1. 分支模型

| 分支 | 角色 | 权限规则 |
|---|---|---|
| `main` | 生产/最终交付分支 | **禁止修改、提交、推送、删除**；只允许通过 PR 从 `dev` 合并 |
| `dev` | 集成分支 | 接收各 `feature/*` 合并；开发完毕后推送到远程并发 PR 合并 `main` |
| `feature/*` | 任务分支 | 必须从 `dev` 新建；开发完毕后合并回 `dev`，不得直接合并 `main` |

## 2. 标准操作流程

```bash
# 初始化（仅一次）
git init -b main
git add . && git commit -m "chore: init project with spec and plan"
git remote add origin <远程仓库地址>
git push -u origin main
git checkout -b dev && git push -u origin dev

# 每个 task（以 T2 认证为例）
git checkout dev && git pull origin dev
git checkout -b feature/auth
# ... 开发、验证 ...
git add . && git commit -m "feat(auth): implement register and login"
git checkout dev && git merge --no-ff feature/auth
git push origin dev

# 全部功能完成后：推 dev → 提 PR 合并 main
git push origin dev
# 在远程平台创建 PR: dev -> main，检查通过后合并
```

## 3. 远程仓库保护配置（必做，5 分）

在 GitHub / Gitee / GitLab 仓库设置中配置 `main` 分支保护规则：
- 勾选「禁止直接推送（Restrict pushes / Require pull request）」
- 勾选「禁止删除分支」
- 合并方式仅允许 PR / Merge Request

## 4. Commit 与 PR 规范

- Commit 前缀：`feat:` 新功能 / `fix:` 修复 / `docs:` 文档 / `chore:` 配置 / `test:` 测试
- PR 标题：`dev -> main: <本次交付内容>`，描述中列出已完成功能点与验证结果
- 每个 feature 分支只承载一个任务，便于评审与回退

## 5. 给 Agent 的硬性约束（每次 vibe coding 对话开头粘贴）

```text
本项目严格遵守 docs/GITFLOW.md：
1. 禁止在 main 分支上修改、提交、推送任何代码；
2. 每个 task 必须先从 dev 分支新建对应的 feature 分支，在 feature 分支开发；
3. feature 开发并验证完毕后合并回 dev，不得直接合并 main；
4. 全部功能完成后推送 dev 到远程，通过 PR 合并到 main；
5. 远程仓库 main 分支已开启保护，禁止删除与直接推送；
6. 每次操作前先执行 git branch --show-current 确认当前分支，若处于 main 立即切换到 dev。
```

## 6. 分支与任务对应表

| 分支 | 对应任务 |
|---|---|
| `feature/backend-init` | T1 后端骨架与数据库建表 |
| `feature/auth` | T2 注册登录与 JWT |
| `feature/conversation` | T3 会话管理 |
| `feature/sse-chat` | T4 SSE 流式对话 |
| `feature/markdown` | T5 Markdown 流式渲染 |
| `feature/deep-think` | T6 深度思考 |
| `feature/web-search` | T7 联网搜索 |
| `feature/model-switch` | T8 模型切换 |
| `feature/dockerize` | T11 Dockerfile 与 Compose 编排 |
