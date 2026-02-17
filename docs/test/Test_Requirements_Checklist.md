# AI 长篇玄幻小说创作系统 - 测试需求清单

> **版本**: 1.0
> **日期**: 2026-02-14
> **测试类型**: 真实集成测试（需要真实调用数据库和 LLM API）
> **编写**: PM (产品经理)

---

## 一、测试环境要求

### 1.1 必需服务
- PostgreSQL 数据库（含 pgvector 扩展）
- Redis 缓存服务
- 阿里云百炼 API（DASHSCOPE_API_KEY）

### 1.2 环境变量
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=novel_ai_test
REDIS_URL=redis://localhost:6379/1
DASHSCOPE_API_KEY=sk-xxxxxxxx
```

---

## 二、后端 API 测试点（按模块分组）

### 2.1 认证模块 (`/api/v1/auth`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/auth/register` | POST | 用户注册-正常流程 | 返回 200，包含 access_token 和用户信息 |
| `/auth/register` | POST | 用户注册-重复用户名 | 返回 409，提示用户名已存在 |
| `/auth/register` | POST | 用户注册-重复邮箱 | 返回 409，提示邮箱已存在 |
| `/auth/register` | POST | 用户注册-参数校验（空用户名/空密码/无效邮箱） | 返回 422 参数验证失败 |
| `/auth/login` | POST | 用户登录-用户名登录 | 返回 200，包含有效 token |
| `/auth/login` | POST | 用户登录-邮箱登录 | 返回 200，包含有效 token |
| `/auth/login` | POST | 用户登录-错误密码 | 返回 401，提示凭证错误 |
| `/auth/login` | POST | 用户登录-用户不存在 | 返回 401，提示凭证错误 |
| `/auth/login` | POST | 用户登录-禁用用户 | 返回 403，提示用户已被禁用 |
| `/auth/refresh` | POST | Token 刷新 | 返回新的有效 token |
| `/auth/me` | GET | 获取当前用户信息 | 返回用户详细信息 |
| `/auth/me` | GET | 无 Token 访问 | 返回 401 未授权 |
| `/auth/api-keys` | POST | 创建 API Key | 返回明文 API Key（仅一次） |
| `/auth/api-keys` | GET | 获取 API Key 信息 | 返回是否存在及过期时间 |
| `/auth/api-keys` | DELETE | 撤销 API Key | 返回撤销成功 |

### 2.2 项目模块 (`/api/v1/projects`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/projects` | POST | 创建项目-正常流程 | 返回项目详情，状态为 draft |
| `/projects` | POST | 创建项目-参数校验 | 缺少必填字段返回 422 |
| `/projects` | GET | 获取项目列表-分页 | 返回分页结果，包含 total/page/pageSize |
| `/projects` | GET | 获取项目列表-空列表 | 新用户返回空列表 |
| `/{project_id}` | GET | 获取项目详情 | 返回完整项目信息含 statistics |
| `/{project_id}` | GET | 获取不存在项目 | 返回 404 |
| `/{project_id}` | GET | 无权访问他人项目 | 返回 403 |
| `/{project_id}` | PUT | 更新项目信息 | 更新后返回新数据 |
| `/{project_id}` | DELETE | 删除项目（软删除） | 返回 deleted=true |
| `/{project_id}/consistency` | GET | 检查项目一致性 | 返回 issues 列表和统计 |
| `/{project_id}/generate` | POST | 生成章节内容 | 返回 taskId 和 status |
| `/{project_id}/chapters` | GET | 获取项目章节列表 | 返回分页章节列表 |

### 2.3 章节模块 (`/api/v1/chapters`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/chapters/projects/{project_id}` | GET | 获取章节列表-分页 | 按章节号排序返回 |
| `/chapters/{chapter_id}` | GET | 获取章节详情 | 返回完整章节内容 |
| `/chapters/{chapter_id}` | GET | 获取不存在的章节 | 返回 404 |
| `/chapters/{chapter_id}` | PUT | 更新章节内容 | 更新后触发 RAG 索引 |
| `/chapters/{chapter_id}` | PUT | 更新章节-版本管理 | 内容变更时创建新版本 |
| `/chapters/{chapter_id}` | DELETE | 删除章节（软删除） | 设置 deleted_at 时间戳 |
| `/{chapter_id}/versions` | GET | 获取章节版本历史 | 返回版本列表 |
| `/{chapter_id}/versions/revert` | POST | 回滚到指定版本 | 恢复历史版本内容 |
| `/{chapter_id}/export` | GET | 导出章节-JSON | 返回 JSON 格式 |
| `/{chapter_id}/export` | GET | 导出章节-Markdown | 返回 .md 文件下载 |
| `/{chapter_id}/export` | GET | 导出章节-Text | 返回 .txt 文件下载 |

### 2.4 人物模块 (`/api/v1/characters`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/characters/projects/{project_id}` | GET | 获取人物列表 | 返回项目所有人物 |
| `/characters/projects/{project_id}` | GET | 按角色过滤 | role=protagonist 只返回主角 |
| `/characters/{character_id}` | GET | 获取人物详情 | 返回完整人物信息 |
| `/characters/{character_id}` | GET | 获取不存在人物 | 返回 404 |
| `/characters/projects/{project_id}` | POST | 创建人物 | 返回新创建的人物 |
| `/characters/{character_id}` | PUT | 更新人物信息 | 更新成功 |
| `/characters/{character_id}` | DELETE | 删除人物（软删除） | 返回 deleted=true |
| `/{character_id}/state` | GET | 获取人物当前状态 | 返回最新状态 |
| `/{character_id}/state` | GET | 获取指定章节状态 | chapter_number 参数 |

### 2.5 引擎模块 (`/api/v1/engines`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/engines` | GET | 获取所有引擎列表 | 返回 14 个引擎 |
| `/engines` | GET | 引擎元信息完整性 | 包含 id/name/version/category/dependencies |
| `/{engine_id}` | GET | 获取引擎详情 | 返回完整引擎信息 |
| `/{engine_id}` | GET | 获取不存在的引擎 | 返回 404 |
| `/{engine_id}/execute` | POST | 执行引擎-正常流程 | 返回 taskId 和 status=submitted |
| `/{engine_id}/execute` | POST | 执行引擎-缺少依赖 | 返回 400 依赖不满足 |
| `projects/{project_id}/engines/{engine_id}/execute` | POST | 执行引擎（项目路由） | 同上 |
| `projects/{project_id}/summary` | GET | 获取项目引擎状态摘要 | 返回各引擎执行状态 |
| `/{engine_id}/stream` | GET | 流式执行引擎（SSE） | 返回 text/event-stream |
| `projects/{project_id}/engines/{engine_id}/stream` | GET | 流式执行（项目路由） | SSE 事件正确推送 |

### 2.6 流水线模块 (`/api/v1/pipeline`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/pipeline/chapters/generate` | POST | 单章节生成 | 执行 M12→M13→M14→M10 流水线 |
| `/pipeline/chapters/generate` | POST | 包含质量检查 | include_quality=true 触发 M14 |
| `/pipeline/chapters/batch-generate` | POST | 批量生成章节 | 返回后台任务信息 |
| `/pipeline/chapters/batch-generate` | POST | 批量生成-范围校验 | 结束章节小于起始返回 400 |
| `/pipeline/chapters/batch-generate` | POST | 批量生成-数量限制 | 超过 50 章返回 400 |
| `projects/{project_id}/status` | GET | 获取流水线状态 | 返回引擎完成情况 |
| `batch/{task_id}` | GET | 获取批量任务状态 | 返回进度百分比 |
| `projects/{project_id}/batch-tasks` | GET | 获取批量任务列表 | 支持状态过滤 |

### 2.7 任务模块 (`/api/v1/tasks`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/tasks/{task_id}` | GET | 查询任务状态 | 返回完整任务信息含 output |
| `/tasks/{task_id}` | GET | 查询不存在任务 | 返回 404 |
| `/tasks/{task_id}/retry` | POST | 重试失败任务 | 创建新任务并关联原任务 |
| `/tasks/{task_id}/retry` | POST | 重试非失败任务 | 返回 400 状态不允许 |
| `/tasks/{task_id}/cancel` | POST | 取消运行中任务 | 状态改为 cancelled |
| `/tasks/{task_id}/cancel` | POST | 取消已完成任务 | 返回 400 不能取消 |
| `/tasks/{task_id}/logs` | GET | 获取任务日志 | 返回执行过程日志 |
| `/tasks/{task_id}/logs` | GET | 日志级别过滤 | level=ERROR 只返回错误日志 |
| `/tasks` | GET | 获取任务列表 | 支持分页和多条件过滤 |
| `/queue` | GET | 获取队列状态 | 返回 pending/running/failed 统计 |

### 2.8 时间轴模块 (`/api/v1/timeline`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/timeline/generate` | POST | 生成时间轴 | 调用 M08 引擎生成 |
| `/{project_id}` | GET | 获取时间轴列表 | 按章节号排序 |
| `/{project_id}` | POST | 创建时间线事件 | 保存到数据库 |
| `/{project_id}` | POST | 创建事件-缺少必填字段 | summary 为空返回 400 |
| `/{project_id}` | PUT | 更新时间线事件 | 更新成功 |
| `/{project_id}/{event_id}` | DELETE | 删除时间线事件 | 物理删除 |

### 2.9 伏笔模块 (`/api/v1/foreshadowing`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/foreshadowing/generate` | POST | 生成伏笔计划 | 调用 M11 引擎 |
| `/foreshadowing/plan` | POST | 创建伏笔计划 | 返回 planId 和统计信息 |
| `/{project_id}` | GET | 获取伏笔列表 | 分页返回 |
| `/{project_id}` | POST | 创建伏笔条目 | 触发 RAG 自动索引 |
| `/{project_id}` | POST | 创建伏笔-缺少必填字段 | summary 为空返回 400 |
| `/{project_id}/{foreshadowing_id}` | DELETE | 删除伏笔 | 删除成功 |
| `/{project_id}` | PUT | 更新伏笔 | 触发 RAG 自动索引 |
| `/{project_id}/chapter/{chapter_number}/instructions` | GET | 获取章节伏笔指令 | 返回 plant/hint/resolve 三类指令 |

### 2.10 质量模块 (`/api/v1/quality`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/quality/reports` | POST | 创建质量报告 | 保存到数据库 |
| `/quality/reports/{report_id}` | GET | 获取质量报告详情 | 返回完整报告 |
| `/quality/reports/{report_id}` | GET | 获取不存在报告 | 返回 404 |
| `projects/{project_id}/reports` | GET | 获取项目报告列表 | 分页返回 |
| `projects/{project_id}/metrics` | GET | 获取项目质量指标 | 返回平均分/通过率/常见问题 |
| `/quality/rules` | POST | 创建质量规则 | 保存规则配置 |
| `projects/{project_id}/rules` | GET | 获取项目规则列表 | 分页返回 |
| `projects/{project_id}/init-rules` | POST | 初始化默认规则 | 批量创建默认规则 |
| `/quality/feedback` | POST | 创建读者反馈 | 保存反馈信息 |
| `projects/{project_id}/feedback` | GET | 获取反馈列表 | 分页返回 |
| `projects/{project_id}/feedback-summary` | GET | 获取反馈摘要 | 返回聚合统计 |
| `projects/{project_id}/batch-check` | POST | 批量质量检查 | 对多章节执行检查 |
| `/quality/reports/{report_id}/export` | GET | 导出报告-JSON | 返回 JSON |
| `/quality/reports/{report_id}/export` | GET | 导出报告-Markdown | 返回 .md 文件 |
| `/quality/reports/{report_id}/export` | GET | 导出报告-Text | 返回 .txt 文件 |

### 2.11 质量审核模块 (`/api/v1/quality-review`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/quality-review/reports` | GET | 获取报告列表 | 支持 project_id/chapter_id/status 过滤 |
| `/quality-review/reports/{report_id}` | GET | 获取报告详情 | 返回完整信息 |
| `/quality-review/reports/{report_id}/approve` | POST | 批准报告 | 更新审批状态和时间 |
| `/quality-review/reports/{report_id}/reject` | POST | 拒绝报告 | 记录拒绝原因 |
| `/quality-review/reports/export` | GET | 导出报告-JSON | 批量导出 |
| `/quality-review/reports/export` | GET | 导出报告-CSV | 返回 .csv 文件 |
| `/quality-review/reports/export` | GET | 导出报告-Markdown | 返回 .md 文件 |
| `/quality-review/statistics` | GET | 获取质量统计 | 返回通过率/常见问题分布 |

### 2.12 分卷结构模块 (`/api/v1/volume-structure`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/volume-structure/generate` | POST | 生成分卷结构 | 调用 M09 引擎 |
| `/{project_id}` | GET | 获取分卷列表 | 按 volume_number 排序 |
| `/{project_id}` | POST | 创建卷 | 保存到数据库 |
| `/{project_id}` | PUT | 更新卷信息 | 更新成功 |
| `/{project_id}/{volume_id}` | DELETE | 删除卷（软删除） | 设置 deleted_at |

### 2.13 章节规格模块 (`/api/v1/chapter-spec`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/chapter-spec/generate` | POST | 生成章节规格 | 调用 M12 引擎 |
| `/{project_id}` | GET | 获取章节规格列表 | 只返回有 skeleton 的章节 |
| `/{project_id}/chapter/{chapter_number}` | GET | 按章节号获取规格 | 返回完整规格详情 |
| `/{project_id}/chapter/{chapter_number}` | GET | 获取不存在的规格 | 返回 404 |
| `/{project_id}/spec/{spec_id}` | PUT | 更新章节规格 | 部分更新 |
| `/{project_id}/spec/{spec_id}` | DELETE | 删除章节规格 | 清除 skeleton 字段 |

### 2.14 人物状态模块 (`/api/v1/character-states`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/character-states/generate` | POST | 生成人物状态 | 调用 M10 引擎 |
| `/{project_id}` | GET | 获取人物状态列表 | 分页返回 |
| `/{project_id}` | PUT | 更新人物状态 | 更新成功 |
| `/{project_id}/character/{character_id}/chapter/{chapter_number}` | GET | 获取指定章节状态 | 返回历史快照 |
| `/{project_id}/relationship-graph` | GET | 获取关系图 | 返回 nodes 和 edges |
| `/{project_id}/relationship-graph` | GET | 获取历史关系图 | chapter_number 参数 |
| `/{project_id}/character/{character_id}/snapshots` | GET | 获取角色快照列表 | 按章节降序 |
| `/{project_id}/character/{character_id}/trajectory` | GET | 获取状态变化轨迹 | 支持章节范围过滤 |

### 2.15 RAG 检索模块 (`/api/v1/rag`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/rag/retrieve` | POST | 执行 RAG 检索 | 返回相关 chunks |
| `/rag/retrieve` | POST | 检索-指定记忆层级 | level=L1/L2/L3 |
| `/rag/retrieve` | POST | 检索-章节范围过滤 | chapter_range 参数 |
| `/rag/metrics` | GET | 获取 RAG 指标 | 返回检索统计 |
| `/rag/index/settings` | POST | 索引项目设定 | 返回索引条目数 |
| `/rag/index/facts` | POST | 索引事实库 | 返回索引条目数 |
| `/rag/index/foreshadowings` | POST | 索引伏笔数据 | 返回索引条目数 |
| `/rag/index/chapters` | POST | 索引章节正文 | 返回索引条目数 |
| `/rag/index/chapters` | POST | 索引-缺少章节号 | 返回 400 |
| `/rag/index/clear` | POST | 清理向量索引 | 返回删除条目数 |

### 2.16 执行追踪模块 (`/api/v1/traces`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/traces/{trace_id}` | GET | 获取 Trace 详情 | 返回完整执行信息 |
| `/traces/{trace_id}` | GET | 获取不存在 Trace | 返回 404 |
| `/traces/projects/{project_id}` | GET | 获取项目 Trace 列表 | 分页返回 |
| `/traces/projects/{project_id}` | GET | 按引擎过滤 | engine_id 参数 |
| `/traces/projects/{project_id}/summary` | GET | 获取执行统计摘要 | 返回聚合统计 |

### 2.17 指标模块 (`/api/v1/metrics`)

| 接口 | 方法 | 测试点 | 验收标准 |
|------|------|--------|----------|
| `/metrics` | GET | 获取系统级指标 | 返回系统/项目/引擎/性能/成本/队列统计 |
| `/metrics` | GET | 系统运行时间 | uptimeSeconds 正确计算 |
| `/metrics` | GET | 成本统计 | 今日/本周/本月成本 |
| `/metrics` | GET | 错误率计算 | errorRate 正确计算 |
| `projects/{project_id}` | GET | 获取项目指标 | 返回项目/质量/引擎/RAG 聚合指标 |
| `projects/{project_id}` | GET | 项目不存在 | 返回 404 |

### 2.18 基础设定引擎模块 (M01-M07)

| 路由 | 测试点 | 验收标准 |
|------|--------|----------|
| `/project-positioning/generate` | M01 项目定位生成 | 返回项目定位约束 |
| `/story-theme/generate` | M02 故事主题生成 | 返回核心冲突和母题 |
| `/world-rules/generate` | M03 世界观规则生成 | 返回世界观设定 |
| `/cultivation-system/generate` | M04 修炼体系生成 | 返回修炼等级/功法 |
| `/golden-finger/generate` | M05 金手指系统生成 | 返回金手指配置 |
| `/artifacts/generate` | M06 功法法宝生成 | 返回法宝列表 |
| `/factions/generate` | M07 势力结构生成 | 返回势力配置 |

### 2.19 整体大纲模块

| 路由 | 测试点 | 验收标准 |
|------|--------|----------|
| `/overall-outline/generate` | M09a 整体大纲生成 | 返回完整故事大纲 |
| `/{project_id}` | GET | 获取整体大纲 | 返回已保存的大纲 |
| `/{project_id}` | PUT | 更新整体大纲 | 更新成功 |

---

## 三、前端页面测试点

### 3.1 认证页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/login` | 登录表单验证 | 空/无效输入提示正确 |
| `/login` | 登录成功跳转 | 跳转到项目列表 |
| `/login` | 登录失败提示 | 显示错误信息 |
| `/login` | Token 存储 | 正确存储到 localStorage |

### 3.2 项目管理页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects` | 项目列表展示 | 正确显示所有项目 |
| `/projects` | 创建项目弹窗 | 表单验证和提交成功 |
| `/projects/new` | 新建项目页面 | 完整创建流程 |
| `/projects/[projectId]` | 项目详情展示 | 显示统计和引擎状态 |
| `/projects/[projectId]/settings` | 项目设置 | 更新项目配置 |

### 3.3 章节管理页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/chapters` | 章节列表 | 分页显示，状态标识正确 |
| `/projects/[projectId]/chapters/[chapterNumber]` | 章节详情 | 内容展示，支持编辑 |
| `/projects/[projectId]/chapters/[chapterNumber]` | 章节导出 | JSON/MD/TXT 导出 |
| `/projects/[projectId]/chapters/[chapterNumber]` | 版本历史 | 显示历史版本，支持回滚 |

### 3.4 人物管理页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/characters` | 人物列表 | 按角色分类显示 |
| `/projects/[projectId]/characters` | 创建人物 | 表单验证和提交 |
| `/projects/[projectId]/characters` | 人物详情 | 显示完整信息 |

### 3.5 势力管理页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/factions` | 势力列表 | 显示所有势力 |
| `/projects/[projectId]/factions` | 创建势力 | 提交成功 |

### 3.6 时间线页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/timeline` | 时间线展示 | 按章节排序显示事件 |
| `/projects/[projectId]/timeline` | 创建事件 | 表单提交成功 |

### 3.7 伏笔管理页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/foreshadowing` | 伏笔列表 | 按状态分类 |
| `/projects/[projectId]/foreshadowing` | 伏笔统计 | 显示统计数据 |
| `/projects/[projectId]/foreshadowing` | 创建伏笔 | 提交成功 |

### 3.8 分卷结构页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/volumes` | 分卷列表 | 显示所有卷 |
| `/projects/[projectId]/volumes` | 创建分卷 | 提交成功 |
| `/projects/[projectId]/volumes` | 卷详情 | 显示章节范围和统计 |

### 3.9 质量审核页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/quality` | 质量指标 | 显示平均分/通过率 |
| `/projects/[projectId]/quality` | 报告列表 | 分页显示 |
| `/projects/[projectId]/quality` | 报告详情 | 显示维度评分和问题 |

### 3.10 导出页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/projects/[projectId]/export` | 导出格式选择 | JSON/Markdown/TXT |
| `/projects/[projectId]/export` | 批量导出 | 选择章节范围导出 |

### 3.11 管理后台页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/admin/users` | 用户列表 | 显示所有用户 |
| `/admin/logs` | 系统日志 | 分页显示日志 |
| `/admin/metrics` | 系统指标 | 显示性能统计 |

### 3.12 个人设置页面

| 页面 | 测试点 | 验收标准 |
|------|--------|----------|
| `/profile` | 个人信息 | 显示和编辑 |
| `/profile` | API Key 管理 | 创建/查看/撤销 |

---

## 四、引擎系统测试点

### 4.1 引擎注册中心测试

| 测试点 | 验收标准 |
|--------|----------|
| 引擎自动发现 | 所有 14 个引擎正确注册 |
| 引擎元信息获取 | 返回完整的引擎描述 |
| 引擎依赖验证 | 依赖关系正确 |
| 执行顺序计算 | 拓扑排序正确 |
| 健康检查 | 返回正确的健康状态 |
| 线程安全 | 并发访问无竞态条件 |

### 4.2 M01 项目定位引擎

| 测试点 | 验收标准 |
|--------|----------|
| 项目约束生成 | 返回 genre/scale/style 配置 |
| 受众画像生成 | 返回年龄/性别/兴趣 |
| 质量约束生成 | 返回质量要求 |
| LLM 调用 | 实际调用百炼 API |
| 输出解析 | JSON 正确解析 |

### 4.3 M02 故事主题引擎

| 测试点 | 验收标准 |
|--------|----------|
| 核心冲突生成 | 返回主冲突描述 |
| 故事母题生成 | 返回主题元素 |
| 故事基调设定 | 返回 tone 配置 |
| 依赖 M01 输出 | 正确使用前置引擎结果 |

### 4.4 M03 世界观规则引擎

| 测试点 | 验收标准 |
|--------|----------|
| 世界概览生成 | 返回世界观描述 |
| 地理设定生成 | 返回地理结构 |
| 世界规则生成 | 返回规则列表 |
| 力量体系生成 | 返回力量体系概要 |

### 4.5 M04 修炼体系引擎

| 测试点 | 验收标准 |
|--------|----------|
| 修炼等级生成 | 返回等级列表（如练气→筑基→金丹...） |
| 修炼功法生成 | 返回功法描述 |
| 修炼资源生成 | 返回资源类型 |

### 4.6 M05 金手指系统引擎

| 测试点 | 验收标准 |
|--------|----------|
| 金手指类型生成 | 返回金手指类型 |
| 能力列表生成 | 返回能力描述 |
| 成长体系生成 | 返回成长规则 |

### 4.7 M06 功法法宝引擎

| 测试点 | 验收标准 |
|--------|----------|
| 功法生成 | 返回功法列表 |
| 法宝生成 | 返回法宝列表 |
| 材料生成 | 返回材料列表 |

### 4.8 M07 势力结构引擎

| 测试点 | 验收标准 |
|--------|----------|
| 势力列表生成 | 返回势力配置 |
| 权力结构生成 | 返回权力关系 |

### 4.9 M08 时间轴引擎

| 测试点 | 验收标准 |
|--------|----------|
| 主线时间轴生成 | 返回关键事件列表 |
| 事件章节数据 | 关联章节号 |
| 事件影响级别 | 标注 impact_level |

### 4.10 M09 分卷结构引擎

| 测试点 | 验收标准 |
|--------|----------|
| 分卷规划生成 | 返回卷列表 |
| 章节范围分配 | start_chapter/end_chapter |
| 每卷冲突设定 | main_conflict |

### 4.11 M10 人物状态引擎

| 测试点 | 验收标准 |
|--------|----------|
| 人物状态快照 | 返回修炼等级/位置/状态 |
| 状态变化追踪 | 记录变化历史 |
| 关系图生成 | 返回 nodes/edges |

### 4.12 M11 伏笔系统引擎

| 测试点 | 验收标准 |
|--------|----------|
| 伏笔计划生成 | 返回伏笔列表 |
| 埋设/回收章节 | 正确关联章节 |
| 伏笔指令生成 | 返回 plant/hint/resolve |

### 4.13 M12 章节规格引擎

| 测试点 | 验收标准 |
|--------|----------|
| 章节大纲生成 | 返回 plot_goals |
| 冲突设定 | 返回 main_conflict |
| 预期结果 | 返回 expected_outcome |
| 伏笔指令 | 返回 foreshadowing_instructions |

### 4.14 M13 章节生成引擎（两阶段）

| 测试点 | 验收标准 |
|--------|----------|
| Stage1 骨架生成 | 返回大纲/场景分解 |
| Stage2 正文生成 | 基于骨架生成完整内容 |
| 后处理 | 格式化/字数统计/引用提取 |
| 字数达标 | 生成的字数符合目标 |
| 内容质量 | 无明显语法错误 |

### 4.15 M14 质量审核引擎

| 测试点 | 验收标准 |
|--------|----------|
| 多维度评分 | 返回剧情/人物/文笔/伏笔/节奏评分 |
| 一致性检查 | 检测冲突问题 |
| 重写决策 | 返回 rewrite/approve/manual_review |
| 冲突检测 | 识别 critical 级冲突 |

### 4.16 引擎流水线测试

| 测试点 | 验收标准 |
|--------|----------|
| M01→M02→...→M07 基础层流水线 | 按依赖顺序执行 |
| M08→M09→M10→M11→M12 规划层流水线 | 正确使用基础层输出 |
| M12→M13→M14→M10 生成层流水线 | 完整生成流程 |
| 重写循环 | M14 返回 rewrite 时重新执行 M13 |

---

## 五、数据库测试点

### 5.1 数据模型测试

| 模型 | 测试点 | 验收标准 |
|------|--------|----------|
| Project | 创建/更新/删除 | CRUD 操作正常 |
| Project | 软删除 | deleted_at 正确设置 |
| Project | 关联查询 | batch_tasks 正确关联 |
| Chapter | 创建/更新/删除 | CRUD 操作正常 |
| Chapter | 版本管理 | edit_history 正确记录 |
| Chapter | 软删除 | deleted_at 正确设置 |
| Character | 创建/更新/删除 | CRUD 操作正常 |
| Character | 外键关联 | project_id 关联正确 |
| CharacterState | 状态快照 | 正确存储历史状态 |
| TimelineEvent | 时间线事件 | CRUD 操作正常 |
| Volume | 分卷结构 | CRUD 操作正常 |
| Foreshadowing | 伏笔管理 | CRUD 操作正常 |
| QualityReport | 质量报告 | CRUD 操作正常 |
| EngineTrace | 执行追踪 | 完整记录执行过程 |
| Fact | 事实库 | CRUD 操作正常 |
| VectorChunk | 向量存储 | embedding 正确存储 |

### 5.2 数据库连接测试

| 测试点 | 验收标准 |
|--------|----------|
| 连接池 | 正确创建和复用连接 |
| 事务管理 | commit/rollback 正确 |
| 并发访问 | 多请求并发无问题 |
| 连接超时 | 超时正确处理 |
| 异步操作 | async/await 正确执行 |

### 5.3 向量检索测试（pgvector）

| 测试点 | 验收标准 |
|--------|----------|
| 向量插入 | embedding 正确存储 |
| 相似度检索 | 返回最相似的 chunks |
| 章节范围过滤 | 正确过滤章节范围 |
| 检索性能 | P95 < 100ms |

### 5.4 Redis 缓存测试

| 测试点 | 验收标准 |
|--------|----------|
| 缓存读写 | 正确存储和读取 |
| 缓存过期 | TTL 正确设置 |
| 缓存清除 | 正确清除缓存 |
| Celery 队列 | 任务正确入队 |

---

## 六、集成测试场景

### 6.1 完整创作流程测试

| 场景 | 步骤 | 验收标准 |
|------|------|----------|
| 新项目创作 | 1. 创建项目 2. 执行 M01-M07 3. 执行 M08-M12 4. 生成第一章 | 完整流程无错误 |
| 批量生成 | 1. 准备项目 2. 批量生成 10 章 | 所有章节成功生成 |
| 质量检查 | 1. 生成章节 2. 执行 M14 审核 | 质量报告正确 |

### 6.2 异常场景测试

| 场景 | 测试点 | 验收标准 |
|------|--------|----------|
| LLM API 限流 | 模拟 429 响应 | 正确重试或降级 |
| LLM API 超时 | 模拟超时 | 正确处理超时 |
| 数据库连接断开 | 模拟断开 | 正确重连 |
| 内存不足 | 模拟 OOM | 正确处理和恢复 |

### 6.3 并发测试

| 场景 | 测试点 | 验收标准 |
|------|--------|----------|
| 多用户并发 | 10 用户同时创建项目 | 无数据冲突 |
| 多项目并行 | 同时执行多个项目引擎 | 正确隔离 |
| 批量生成并发 | 同时提交多个批量任务 | 队列正确处理 |

---

## 七、性能测试指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 单章生成耗时 P95 | ≤ 3 分钟 | 端到端计时 |
| API 响应时间 P95 | ≤ 500ms | 压力测试 |
| RAG 检索 P95 | ≤ 100ms | 批量检索测试 |
| 数据库查询 P95 | ≤ 50ms | 慢查询分析 |
| 并发用户数 | ≥ 100 | 负载测试 |
| 系统可用性 | ≥ 99.5% | 长期运行监控 |

---

## 八、测试执行计划

### 8.1 测试阶段

| 阶段 | 内容 | 预计时间 |
|------|------|----------|
| 第一阶段 | 认证+项目+章节模块 API 测试 | 2 天 |
| 第二阶段 | 引擎系统测试（M01-M07） | 2 天 |
| 第三阶段 | 引擎系统测试（M08-M14） | 2 天 |
| 第四阶段 | 流水线+RAG+任务模块测试 | 2 天 |
| 第五阶段 | 前端页面 E2E 测试 | 2 天 |
| 第六阶段 | 集成测试+性能测试 | 2 天 |

### 8.2 测试数据准备

| 数据类型 | 数量 | 说明 |
|----------|------|------|
| 测试用户 | 5 | 不同角色用户 |
| 测试项目 | 3 | 不同状态项目 |
| 测试章节 | 50 | 用于批量测试 |
| 测试人物 | 20 | 主角/配角/反派 |

---

## 九、验收标准

### 9.1 功能验收

- 所有 API 接口返回正确的响应结构
- 所有引擎能成功调用 LLM API 并生成有效输出
- 数据库 CRUD 操作正常
- 前端页面功能完整

### 9.2 质量验收

- 代码覆盖率 ≥ 80%
- 无 P0/P1 级别 Bug
- 性能指标达标
- 无安全漏洞

### 9.3 文档验收

- 测试用例文档完整
- 测试报告完整
- 问题跟踪完整

---

**编写完成日期**: 2026-02-14
**下一步**: 将此文档交给 QA 团队执行测试
