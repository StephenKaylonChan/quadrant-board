# quadrant-board

> 每日四象限任务面板，单人本机使用，Docker Compose 启动。通用协作、接续流程与模型路由遵循全局 Stage 规范。

## 项目结构与技术栈

- **后端**：Python 3.12 + FastAPI + SQLAlchemy 2.0 (async) + SQLite (`aiosqlite`, `data/app.db`) + Pydantic 2，API 端口 `8000`（文档 `http://localhost:8000/docs`），图片存 `data/uploads/`（数据库只存文件名）。
  - `backend/app/routers/tasks.py`（任务、图片与每日面板查询）、`ai.py`（AI 拆任务草稿）、`maintenance.py`（数据规模统计与上传文件对账，全部只读）、`auth.py` / `routers/auth.py`（鉴权与 `require_auth` 守卫）、`models.py` / `schemas.py`。
- **前端**：React 19 + TypeScript 5.7 + Vite 6，无 UI 库，手写 CSS（暖纸色手帐风格），开发端口 `5173`（Vite 代理 `/api`、`/uploads` 到后端），组件位于 `frontend/src/components/`。
- **运行期与文档**：`docker-compose.yml`（容器时区 MUST 为 `Asia/Shanghai`）；`data/` 视为运行期数据；`docs/` 存放架构、路线图、Spec 与部署文档。

## 常用命令

```bash
docker compose up -d                              # 启动前后端（变更 .env 后重建）
docker compose up -d --build                      # 依赖或 Dockerfile 变化后重建
docker compose logs -f                            # 查看日志
docker compose down                               # 停止服务
curl http://localhost:8000/api/health             # 后端健康检查
docker compose exec frontend npm run build        # 前端类型检查 + 构建
docker compose exec frontend npm run smoke:api    # 基础接口冒烟检查
```

## 核心设计与开发不变量（改动前必读）

- **每日面板语义**：任务不属于某一天；某天 D 的面板 = `created_date <= D 且 (completed_date 为空 或 >= D)`（见 `routers/tasks.py` 的 `list_tasks`）。自动结转与历史回放依赖同一查询，MUST NOT 引入每日快照表。
- **四象限派生**：主模型为 `important`（上下）+ `due_date`（左右是否有期限，见 `models.py`、`types.ts`、`QuadrantBoard.tsx`）。旧 `urgency / importance` 打分列只为兼容老库保留，MUST NOT 在新代码读写。
- **`last_due_date` 后端只读不变式**：MUST NOT 让客户端直接设置 `last_due_date`——只在 `update_task` 中 `due_date` 由非空变 `null` 时自动记原值并只读暴露；前端拖回有期限象限时按 `due_date ?? last_due_date ?? 今天` 还原。
- **跨象限拖拽**：只改最小必要字段 `important`、`due_date`、`sort_order`。拖到左列清空 `due_date`；拖到有期限象限卡片附近沿用落点卡片截止日期；落在空白处保留原日期或按 `last_due_date` / 今天填充。
- **排序与迁移**：手动排序用 `sort_order`（float，取前后邻居中间值插队）。有期限象限先按 `due_date` 近远，同一天按状态 `doing > verify > todo > review` 和 `sort_order`；无期限象限先按状态再按 `sort_order`。加新列沿用 `database.py` 的 `init_db` 老库补列模式。
- **五档状态与三段视图**：`todo` / `doing` / `review`（PR 待审，不归档）/ `verify`（已合并待真实环境验证，不归档）/ `done`（仅 `done` 写 `completed_date` 归档）。顶部三段视图切换「当前 / 待 Review / 归档」：`review` 不进「当前」，`verify` 留在「当前」。
- **主题与深色原则**：浅/深/系统三模式（`localStorage` 键 `qb-theme`），颜色全走 CSS 变量，深色在 `[data-theme='dark']` 整组覆盖、禁写死颜色。深色原则（用户确认）：底色近中性暖炭、象限底色只带一丝色相、身份靠提亮标题色，MUST NOT 用大面积深彩色块（会“阴间”）。
- **阅读模式边界**：纯 CSS 专注开关；MUST 只用 `.app.reading-mode` 隐藏外围 chrome，MUST NOT 借它改数据或象限逻辑；只对象限布局生效，进入时 MUST 清空筛选。
- **卡片与弹窗交互**：卡片直接展示象限内位置序号（1 起，随拖拽顺序）、备注正文（`.card-desc` 两行 `line-clamp` 截断）、悬停 × 删除。删除 MUST 二次确认（App 层 `deleting` + `confirm-layer`，禁 `window.confirm`）。编辑弹窗点外部时有未保存内容 MUST 弹「保存 / 不保存 / 继续编辑」三选一（`TaskEditor` 的 `hasUnsaved` / `attemptClose`）。
- **图片交互**：卡片缩略图点击=复制剪贴板（`clipboard.ts`，非 PNG 走 canvas 转码）；弹窗点图开自制灯箱 `Lightbox.tsx`（预先准备 PNG，点“复制图片”直接写剪贴板）；右键不拦截，保留浏览器原生复制菜单兜底。
- **AI 拆任务**：`routers/ai.py` 调 OpenAI 兼容接口（httpx），只产草稿不入库；前端草稿队列逐条弹预填 `TaskEditor`（key 用序号强制重挂载），保存才入库。Prompt 标题 MUST 为 15–25 字现象列举式高度概括，时间点/数值细节放 `description`（改 `SYSTEM_PROMPT` 保留正反例，输出含 `status` 映射，`TaskCreate` 接受 `status`）。密钥仅存根 `.env`（禁提交/打印）。
- **时区与异步 ORM**：容器 `TZ=Asia/Shanghai`，前后端的「今天」都基于本地时区，前端日期 MUST 用 `toDateStr` 手拼本地日期，MUST NOT 用 `toISOString()`（UTC）。async SQLAlchemy 关系用 `lazy="selectin"`，新建 `Task` MUST 显式传 `images=[]` 避免懒加载报错。
- **登录鉴权**：用户名+密码（PBKDF2 加盐哈希存 `AppCredential` 单行表）+ 无状态签名 cookie（`auth.py` / `routers/auth.py`）。`APP_PASSWORD`+`SESSION_SECRET` 配齐才开（本机免登录、生产必配），env 仅作首次种子、之后以库为准；`require_auth` 整组挂在 `tasks`/`ai`/`maintenance`，`health`/`uploads`/`auth` 开放，新增受保护路由须在 `main.py` 挂守卫（见 `docs/DEPLOYMENT.md` §2）。

## 完成标准与回归清单

1. 后端可用：`curl http://localhost:8000/api/health`；涉及前端/类型变动跑 `docker compose exec frontend npm run build`；接口链路变动跑 `docker compose exec frontend npm run smoke:api`（不覆盖浏览器交互）。
2. 关键交互改动 MUST 手动回归：拖拽、历史日期、done/review/verify、图片复制、AI 草稿、今日同步、弹窗关闭确认。
3. 核查边界条件：空标题、无期限、过期日期、图片类型/大小、AI 未配置、历史面板只读。
4. 同步进度：更新 `docs/roadmap/` 对应 checkbox 及关联 Spec（`[x]`、Gate、`active_phase`，全部完成后置 status 为 `implemented`）。

## 约定与 Git 规范

- 界面文案、代码注释一律中文；普通提问直接回答，不默认加教程。
- 默认分支 `main` 跟踪 `origin/main`（`https://github.com/StephenKaylonChan/quadrant-board.git`）。commit MUST 使用 Conventional Commits：`<type>(<scope>): <subject>`（`feat | fix | docs | refactor | perf | test | chore`）。
- 提交前 MUST 确认 `.env`、`data/`、`frontend/dist/`、`.idea/` 仍作为 ignored 文件存在。

## 引用文档

@docs/architecture/README.md
@docs/roadmap/README.md

接续先读 `docs/roadmap/README.md` 与对应阶段 Spec，以仓内代码与文档为唯一真相（不自动读本地笔记）。
