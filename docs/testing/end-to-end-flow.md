# 端到端全量流程测试文档

本文档用于验证 AI 长篇玄幻小说创作系统的完整功能覆盖，包含 14 个核心引擎（M01-M14）、数据管理、性能监控和错误处理的全面测试方案。

## 目录

- [1. 测试目标](#1-测试目标)
- [2. 前置条件](#2-前置条件)
- [3. 启动服务](#3-启动服务)
- [4. 测试执行顺序](#4-测试执行顺序)
- [5. 第一阶段：基础流程测试](#5-第一阶段基础流程测试)
- [6. 第二阶段：引擎系统测试](#6-第二阶段引擎系统测试)
- [7. 第三阶段：内容生成测试](#7-第三阶段内容生成测试)
- [8. 第四阶段：数据管理测试](#8-第四阶段数据管理测试)
- [9. 第五阶段：性能监控测试](#9-第五阶段性能监控测试)
- [10. 第六阶段：异常场景测试](#10-第六阶段异常场景测试)
- [11. 前端组件测试](#11-前端组件测试)
- [12. 测试报告与输出](#12-测试报告与输出)

---

## 1. 测试目标

### 1.1 核心目标

- 验证完整的小说创作流程可走通（项目创建 → 基础设定 → 规划 → 生成 → 审核）
- 验证 14 个核心引擎按依赖顺序正确执行
- 验证数据管理的 CRUD 功能完整性
- 验证性能指标符合预期要求
- 验证异常场景的正确处理

### 1.2 测试覆盖范围

| 模块 | 测试内容 | 优先级 |
|------|----------|--------|
| 基础流程 | 登录、项目创建、页面导航 | P0 |
| 引擎系统 | M01-M14 完整执行链 | P0 |
| 内容生成 | 单章/批量生成、质量审核 | P0 |
| 数据管理 | 角色、势力、时间线、伏笔 | P1 |
| 性能监控 | 指标采集、成本追踪 | P1 |
| 异常处理 | 错误恢复、并发控制 | P1 |

---

## 2. 前置条件

### 2.1 环境要求

- **Python**: 3.11+
- **Node.js**: 18+
- **pnpm**: 8+
- **Docker**: 20+
- **数据库**: PostgreSQL 14+ (可 Docker 启动)
- **Redis**: 7+ (可 Docker 启动)

### 2.2 配置要求

```bash
# 后端环境变量 (.env)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=novel_ai
DB_USER=postgres
DB_PASSWORD=postgres

REDIS_URL=redis://localhost:6379/0

DASHSCOPE_API_KEY=sk-xxxxxxxx
LLM_DEFAULT_MODEL=qwen-plus
LLM_FALLBACK_MODEL=qwen-flash

JWT_SECRET=test-secret-for-development
COST_BUDGET_PER_CHAPTER=0.5
COST_BUDGET_DAILY=100.0

# 前端环境变量 (frontend/.env.local)
NEXT_PUBLIC_API_URL=http://localhost:8080/api/v1
```

### 2.3 依赖安装

```bash
# 后端
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 前端
cd frontend
pnpm install
pnpm exec playwright install
```

---

## 3. 启动服务

### 3.1 一键启动（推荐）

```bash
./start-all.sh
```

### 3.2 分步启动

```bash
# 启动数据库和 Redis
docker compose up -d postgres redis

# 启动后端
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8080

# 启动前端（新终端）
cd frontend
pnpm dev
```

### 3.3 服务地址

- **前端**: http://localhost:3030
- **后端**: http://localhost:8080
- **API 文档**: http://localhost:8080/docs
- **Grafana**: http://localhost:3000 (admin/admin)

---

## 4. 测试执行顺序

测试分为六个阶段，按顺序执行：

```
第一阶段：基础流程
├── 登录认证
├── 创建项目
└── 页面导航

第二阶段：引擎系统
├── M01-M07 基础设定引擎链
├── M08-M12 规划引擎链
└── 引擎依赖验证

第三阶段：内容生成
├── 单章生成
├── 批量生成
└── 质量审核循环

第四阶段：数据管理
├── 角色/势力/时间线 CRUD
├── 伏笔管理
└── 质量报告

第五阶段：性能监控
├── 指标采集
├── 成本追踪
└── 性能基准

第六阶段：异常场景
├── 错误处理
├── 并发控制
└── 资源限制
```

---

## 5. 第一阶段：基础流程测试

### 5.1 手工测试步骤

#### 步骤 1：登录认证

1. 访问登录页：`http://localhost:3030/login`
2. 输入测试账号：
   - 用户名：`test@example.com`
   - 密码：`test123456`
3. 点击"登录"按钮

**检查点：**
- 登录成功后跳转到项目列表页
- JWT token 正确存储在 localStorage
- 用户信息正确显示

#### 步骤 2：创建项目

1. 在项目列表页点击"新建项目"
2. 填写项目信息：
   ```
   项目名称：测试修仙小说
   目标章节数：20
   类型：玄幻修仙
   ```
3. 点击"创建项目"

**检查点：**
- 项目创建成功，显示在列表中
- 项目状态为 `created`
- 返回项目 ID

#### 步骤 3：页面导航

1. 点击项目卡片进入项目详情页
2. 依次访问以下页面：
   - `/projects/{id}/chapters` - 章节管理
   - `/projects/{id}/characters` - 角色管理
   - `/projects/{id}/factions` - 势力管理
   - `/projects/{id}/timeline` - 时间线
   - `/projects/{id}/foreshadowing` - 伏笔管理
   - `/projects/{id}/quality` - 质量报告
   - `/projects/{id}/volumes` - 分卷管理
   - `/projects/{id}/export` - 数据导出

**检查点：**
- 所有页面可正常访问
- 页面不崩溃、无 JS 错误
- 空状态正确显示

### 5.2 自动化测试（Playwright）

```bash
cd frontend
pnpm test:e2e
```

测试脚本：`frontend/tests/e2e/novel-flow.spec.ts`

---

## 6. 第二阶段：引擎系统测试

### 6.1 基础设定层引擎测试（M01-M07）

#### 测试目标

验证项目创建后，7 个基础设定引擎按依赖顺序正确执行。

#### API 调用

```bash
# 执行基础设定引擎链
curl -X POST http://localhost:8080/api/v1/pipeline/execute \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "stage": "foundation"
  }'
```

#### 验证步骤

**1. M01 项目定位引擎**

```bash
# 获取 M01 输出
curl http://localhost:8080/api/v1/project-positioning/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 项目类型定义清晰（玄幻修仙）
- 目标读者群体明确
- 创作约束条件完整
- 风格指南准确

**2. M02 故事主题引擎**

```bash
# 获取 M02 输出
curl http://localhost:8080/api/v1/story-theme/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 核心冲突明确
- 主题思想深刻
- 情感基调统一
- 价值观导向正确

**3. M03 世界观规则引擎**

```bash
# 获取 M03 输出
curl http://localhost:8080/api/v1/world-rules/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 世界背景设定完整
- 物理法则/魔法体系清晰
- 地理环境详细
- 社会结构合理

**4. M04 修炼体系引擎**

```bash
# 获取 M04 输出
curl http://localhost:8080/api/v1/cultivation-system/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 境界划分合理
- 突破条件清晰
- 功法体系完整
- 资源体系平衡

**5. M05 金手指引擎**

```bash
# 获取 M05 输出
curl http://localhost:8080/api/v1/golden-finger/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 金手指类型明确
- 获得方式合理
- 成长路径清晰
- 限制条件平衡

**6. M06 功法法宝引擎**

```bash
# 获取 M06 输出
curl http://localhost:8080/api/v1/artifacts/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 功法分类完整
- 法宝体系合理
- 品级划分清晰
- 获取方式多样

**7. M07 势力结构引擎**

```bash
# 获取 M07 输出
curl http://localhost:8080/api/v1/factions/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 势力类型多样
- 层级关系清晰
- 势力冲突明确
- 地域分布合理

#### 引擎执行验证

```bash
# 查看引擎执行追踪
curl http://localhost:8080/api/v1/traces?project_id=<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 7 个引擎按顺序执行
- 每个引擎执行时间 < 2 分钟
- 无失败或重试
- 输出符合 Schema 定义

### 6.2 规划层引擎测试（M08-M12）

#### 测试目标

验证规划引擎能生成完整的章节规划结构。

#### API 调用

```bash
# 执行规划层引擎链
curl -X POST http://localhost:8080/api/v1/pipeline/execute \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "stage": "planning"
  }'
```

#### 验证步骤

**1. M08 时间轴引擎**

```bash
# 获取时间线事件
curl http://localhost:8080/api/v1/timeline/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 时间线事件数量 ≥ 20
- 事件按时间顺序排列
- 每个事件包含：时间、描述、影响
- 主线事件清晰

**2. M09 分卷结构引擎**

```bash
# 获取分卷结构
curl http://localhost:8080/api/v1/volume-structure/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 分卷数量 3-5 卷
- 每卷包含章节范围
- 卷名有主题性
- 章节数量分配合理

**3. M09a 整体大纲引擎**

```bash
# 获取整体大纲
curl http://localhost:8080/api/v1/overall-outline/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 大纲结构完整
- 开端、发展、高潮、结局清晰
- 关键转折点明确
- 伏笔埋设位置标注

**4. M10 人物状态机引擎**

```bash
# 获取角色状态
curl http://localhost:8080/api/v1/character-states/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 主要角色状态定义完整
- 状态转换规则清晰
- 初始状态合理
- 成长路径规划明确

**5. M11 伏笔系统引擎**

```bash
# 获取伏笔列表
curl http://localhost:8080/api/v1/foreshadowing/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 伏笔数量 ≥ 10
- 每个伏笔包含：类型、内容、埋设章节、回收章节
- 伏笔类型多样（能力、身世、宝物、关系等）
- 回收计划合理

**6. M12 章节规格引擎**

```bash
# 获取章节规格
curl "http://localhost:8080/api/v1/chapter-spec/<PROJECT_ID>?limit=20" \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 生成 20 个章节规格
- 每章包含：
  - 章节号（1-20）
  - 章节标题
  - 剧情概要（100-200 字）
  - 预计字数（2800-3200）
  - 出场角色列表
  - 预计冲突
  - 伏笔埋设/回收标记
- 章节之间逻辑连贯

### 6.3 引擎依赖链验证

```bash
# 获取引擎注册信息
curl http://localhost:8080/api/v1/engines \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 所有 14 个引擎已注册
- 依赖关系正确配置
- 拓扑排序无循环
- 引擎元数据完整

---

## 7. 第三阶段：内容生成测试

### 7.1 单章生成测试

#### 测试目标

验证从章节规格到内容生成的完整链路。

#### API 调用

```bash
# 生成第一章
curl -X POST http://localhost:8080/api/v1/generation/chapter \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "chapter_number": 1
  }'
```

#### 验证步骤

**1. Stage1：大纲生成**

等待约 30-60 秒后检查：

```bash
# 获取章节状态
curl http://localhost:8080/api/v1/chapters/<PROJECT_ID>/1 \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 章节状态为 `generating_outline`
- Stage1 大约 500-800 字
- 包含：场景、人物、对话、动作、心理描写
- 与章节规格一致

**2. Stage2：正文生成**

等待约 60-120 秒后检查：

**检查点：**
- 章节状态为 `generating_content`
- 正文约 2800-3200 字
- 文风符合修仙小说特征
- 剧情连贯、描写细腻

**3. M14：质量审核**

等待约 30-60 秒后检查：

```bash
# 获取质量报告
curl http://localhost:8080/api/v1/quality/<PROJECT_ID>/chapter/1 \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 质量报告生成
- 包含评分项：
  - 一致性检查（与历史无冲突）
  - 文字质量（语法、用词）
  - 剧情逻辑（时间、因果）
  - 人物塑造（性格、言行）
- 总分 ≥ 80 分
- 无 critical 级冲突

**4. 状态回写**

```bash
# 获取角色最新状态
curl http://localhost:8080/api/v1/character-states/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 主角状态已更新
- 境界、技能、物品变化记录
- 关系网络更新

**5. 最终状态**

```bash
# 获取章节最终状态
curl http://localhost:8080/api/v1/chapters/<PROJECT_ID>/1 \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 章节状态为 `completed`
- 内容完整可读
- 元数据完整（字数、生成时间、成本）

### 7.2 批量生成测试

#### API 调用

```bash
# 批量生成 20 章
curl -X POST http://localhost:8080/api/v1/batch/generate-chapters \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "chapter_range": [1, 20]
  }'
```

#### 任务监控

```bash
# 获取任务状态
curl http://localhost:8080/api/v1/tasks/<TASK_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 任务创建成功
- 任务状态变化：`pending` → `running` → `completed`
- 20 个子任务按顺序执行
- 总耗时 < 60 分钟（平均 3 分钟/章）

### 7.3 重写循环测试

#### 触发重写的场景

**1. 一致性冲突**

模拟在第二章引入冲突设定：

```bash
# 手动创建一个有冲突的章节
curl -X PUT http://localhost:8080/api/v1/chapters/<PROJECT_ID>/2 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "content": "主角突然发现自己其实是女生，这与第一卷的设定冲突。"
  }'
```

然后触发质量审核：

```bash
curl -X POST http://localhost:8080/api/v1/quality-review/<PROJECT_ID>/chapter/2 \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 检测到一致性冲突
- 触发重写流程
- 重写次数计数器 +1
- 重写后冲突解决

**2. 质量不达标**

模拟质量分数低于 60 分的场景。

**检查点：**
- 自动触发重写
- 重写后质量提升
- 最多重写 3 次
- 3 次后仍不达标则标记为 `needs_review`

### 7.4 RAG 检索验证

```bash
# 测试 RAG 检索
curl -X POST http://localhost:8080/api/v1/rag/query \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "query": "主角目前的修炼境界是什么？",
    "top_k": 5
  }'
```

**检查点：**
- 返回相关事实
- 相似度分数合理
- 来源章节标注
- 检索耗时 < 1 秒

---

## 8. 第四阶段：数据管理测试

### 8.1 角色管理测试

#### API 测试

**1. 创建角色**

```bash
curl -X POST http://localhost:8080/api/v1/characters \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "name": "叶凡",
    "type": "protagonist",
    "description": "废柴逆袭流主角",
    "personality": ["坚毅", "善良", "低调"],
    "background": "荒古圣体"
  }'
```

**检查点：**
- 角色创建成功
- 返回角色 ID
- 角色列表包含新角色

**2. 更新角色**

```bash
curl -X PUT http://localhost:8080/api/v1/characters/<CHARACTER_ID> \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "description": "荒古圣体拥有者，命运多舛"
  }'
```

**检查点：**
- 更新成功
- 数据持久化

**3. 删除角色**

```bash
curl -X DELETE http://localhost:8080/api/v1/characters/<CHARACTER_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 软删除成功
- 角色不再出现在列表
- 历史数据保留

### 8.2 势力管理测试

#### API 测试

```bash
# 创建势力
curl -X POST http://localhost:8080/api/v1/factions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "name": "遮天联盟",
    "type": "正道",
    "level": 1,
    "description": "主角建立的势力"
  }'

# 设置势力关系
curl -X POST http://localhost:8080/api/v1/factions/<FACTION_ID>/relations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "target_faction_id": "<OTHER_FACTION_ID>",
    "relation_type": "alliance"
  }'
```

**检查点：**
- 势力创建成功
- 关系设置正确
- 关系图可展示

### 8.3 时间线管理测试

#### API 测试

```bash
# 添加时间线事件
curl -X POST http://localhost:8080/api/v1/timeline/<PROJECT_ID>/events \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "timestamp": "第一章",
    "description": "主角开启修行之路",
    "importance": "high",
    "related_chapters": [1]
  }'
```

**检查点：**
- 事件添加成功
- 时间线按序显示
- 高亮重要事件

### 8.4 伏笔管理测试

#### API 测试

```bash
# 创建伏笔
curl -X POST http://localhost:8080/api/v1/foreshadowing/<PROJECT_ID> \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "type": "身世",
    "content": "主角的身世之谜",
    "planted_chapter": 1,
    "payoff_chapter": 15,
    "status": "planted"
  }'

# 标记伏笔已回收
curl -X PUT http://localhost:8080/api/v1/foreshadowing/<FORESHADOWING_ID> \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "status": "paid_off"
  }'
```

**检查点：**
- 伏笔创建成功
- 状态正确更新
- 回收时高亮显示

### 8.5 质量报告测试

#### 前端验证

1. 访问 `/projects/{id}/quality`
2. 查看质量趋势图

**检查点：**
- 质量趋势图显示
- 平均分计算正确
- 问题分类统计准确
- 可按章节筛选

---

## 9. 第五阶段：性能监控测试

### 9.1 系统指标测试

#### API 调用

```bash
# 获取系统指标摘要
curl http://localhost:8080/api/v1/metrics/summary \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 引擎执行耗时分布正确
- LLM Token 使用量统计准确
- 成本追踪数据正确
- 缓存命中率 > 30%

### 9.2 引擎性能基准

```bash
# 获取引擎执行追踪
curl "http://localhost:8080/api/v1/traces?project_id=<PROJECT_ID>" \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**性能指标验证：**

| 引擎 | 目标耗时 (P95) | 实际耗时 | 结果 |
|------|----------------|----------|------|
| M01 | < 30s | ___ | pass/fail |
| M02 | < 30s | ___ | pass/fail |
| M03 | < 45s | ___ | pass/fail |
| M04 | < 45s | ___ | pass/fail |
| M05 | < 30s | ___ | pass/fail |
| M06 | < 45s | ___ | pass/fail |
| M07 | < 45s | ___ | pass/fail |
| M08 | < 60s | ___ | pass/fail |
| M09 | < 45s | ___ | pass/fail |
| M09a | < 90s | ___ | pass/fail |
| M10 | < 30s | ___ | pass/fail |
| M11 | < 45s | ___ | pass/fail |
| M12 | < 60s | ___ | pass/fail |
| M13 | < 120s | ___ | pass/fail |
| M14 | < 45s | ___ | pass/fail |

### 9.3 成本追踪验证

```bash
# 获取成本追踪数据
curl "http://localhost:8080/api/v1/metrics/cost?project_id=<PROJECT_ID>" \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 单章成本 < $0.5
- 总成本在预算范围内
- 成本明细准确（按模型分类）
- 超预算告警触发

### 9.4 缓存效果验证

```bash
# 获取缓存统计
curl http://localhost:8080/api/v1/cache/stats \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 缓存命中率 > 30%
- 缓存大小合理
- TTL 配置正确
- 缓存失效机制正常

---

## 10. 第六阶段：异常场景测试

### 10.1 LLM 服务故障测试

#### 测试场景

**1. LLM API 超时**

模拟 LLM API 超时：

```bash
# 临时设置错误的 API 地址
export DASHSCOPE_API_BASE_URL="http://invalid-url"

# 尝试生成章节
curl -X POST http://localhost:8080/api/v1/generation/chapter \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "chapter_number": 21
  }'
```

**检查点：**
- 自动重试 3 次
- 模型降级策略生效（qwen-max → qwen-plus → qwen-flash）
- 最终失败时有明确错误信息
- 任务状态标记为 `failed`

**2. 模型降级验证**

```bash
# 监控引擎执行日志
docker compose logs -f backend | grep "Model fallback"
```

**检查点：**
- 降级日志清晰
- 降级不影响最终结果质量

### 10.2 输入校验测试

#### 测试场景

**1. 非法项目名称**

```bash
curl -X POST http://localhost:8080/api/v1/projects \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "name": "",
    "target_chapters": 20
  }'
```

**检查点：**
- 返回 400 错误
- 错误信息明确："项目名称不能为空"
- 不创建脏数据

**2. 无效章节数量**

```bash
curl -X POST http://localhost:8080/api/v1/projects \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "name": "测试项目",
    "target_chapters": -1
  }'
```

**检查点：**
- 返回 400 错误
- 错误信息明确："目标章节数必须大于 0"

### 10.3 并发控制测试

#### 测试场景

**1. 同时生成多章**

```bash
# 并发生成 5 章
for i in {21..25}; do
  curl -X POST http://localhost:8080/api/v1/generation/chapter \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer <YOUR_TOKEN>" \
    -d "{
      \"project_id\": \"<PROJECT_ID>\",
      \"chapter_number\": $i
    }" &
done
wait
```

**检查点：**
- 所有请求都被接受
- 章节按顺序生成（串行）
- 无数据竞争
- 最终所有章节都成功生成

**2. 同时编辑同一章节**

```bash
# 模拟两个用户同时编辑
curl -X PUT http://localhost:8080/api/v1/chapters/<PROJECT_ID>/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <USER1_TOKEN>" \
  -d '{"content": "用户1的修改"}' &

curl -X PUT http://localhost:8080/api/v1/chapters/<PROJECT_ID>/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <USER2_TOKEN>" \
  -d '{"content": "用户2的修改"}' &

wait
```

**检查点：**
- 使用乐观锁或版本控制
- 后提交的请求收到冲突提示
- 数据不被覆盖

### 10.4 资源限制测试

#### 测试场景

**1. 达到每日预算上限**

```bash
# 设置低预算阈值
export COST_BUDGET_DAILY=0.01

# 尝试生成章节
curl -X POST http://localhost:8080/api/v1/generation/chapter \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "chapter_number": 26
  }'
```

**检查点：**
- 返回 403 错误
- 错误信息："已达到每日预算上限"
- 不执行 LLM 调用

**2. 达到单章预算上限**

```bash
# 设置低单章预算
export COST_BUDGET_PER_CHAPTER=0.01

# 尝试生成章节
curl -X POST http://localhost:8080/api/v1/generation/chapter \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "chapter_number": 26
  }'
```

**检查点：**
- 生成过程中监控成本
- 接近上限时提前停止
- 章节状态标记为 `needs_review`

### 10.5 数据一致性测试

#### 测试场景

**1. 删除有章节的项目**

```bash
# 创建项目并生成章节
PROJECT_ID="<PROJECT_ID>"

# 尝试删除项目
curl -X DELETE http://localhost:8080/api/v1/projects/$PROJECT_ID \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 软删除项目
- 章节数据保留（用于审计）
- 查询时过滤已删除项目

**2. 外键约束验证**

```bash
# 尝试删除被引用的角色
curl -X DELETE http://localhost:8080/api/v1/characters/<CHARACTER_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 检查外键引用
- 如有引用，返回错误
- 建议先解除引用

### 10.6 错误恢复测试

#### 测试场景

**1. 数据库连接中断**

```bash
# 停止数据库
docker compose stop postgres

# 尝试生成章节
curl -X POST http://localhost:8080/api/v1/generation/chapter \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -d '{
    "project_id": "<PROJECT_ID>",
    "chapter_number": 26
  }'

# 恢复数据库
docker compose start postgres
```

**检查点：**
- 请求失败且有明确错误信息
- 任务状态标记为 `failed`
- 数据库恢复后可重试

**2. Redis 连接中断**

```bash
# 停止 Redis
docker compose stop redis

# 尝试访问缓存数据
curl http://localhost:8080/api/v1/cache/stats \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

**检查点：**
- 缓存降级到数据库查询
- 性能下降但功能正常
- Redis 恢复后缓存重建

---

## 11. 前端组件测试

### 11.1 组件单元测试（Vitest）

创建前端组件测试文件：

```typescript
// frontend/components/__tests__/ProjectCard.test.tsx
import { describe, it, expect } from 'vitest'
import { render } from '@testing-library/react'
import { ProjectCard } from '../project/ProjectCard'

describe('ProjectCard', () => {
  it('should render project information', () => {
    const project = {
      id: '1',
      name: '测试项目',
      target_chapters: 20,
      status: 'created',
      created_at: '2024-01-01T00:00:00Z'
    }
    const { getByText } = render(<ProjectCard project={project} />)
    expect(getByText('测试项目')).toBeTruthy()
  })
})
```

### 11.2 API 客户端测试

```typescript
// frontend/lib/api/__tests__/projects.test.ts
import { describe, it, expect, vi } from 'vitest'
import { createProject, getProjects } from '../projects'

describe('Projects API', () => {
  it('should create project', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ id: '1', name: '测试' })
      })
    )

    const result = await createProject({ name: '测试', target_chapters: 20 })
    expect(result.name).toBe('测试')
  })
})
```

### 11.3 运行前端测试

```bash
cd frontend

# 运行单元测试
pnpm test

# 运行组件测试（如有）
pnpm test:component

# 查看覆盖率
pnpm test:coverage
```

---

## 12. 测试报告与输出

### 12.1 自动化测试报告

#### 后端测试报告

```bash
# 运行所有测试并生成报告
pytest --cov=src --cov-report=html --cov-report=term-missing

# 报告位置
open htmlcov/index.html
```

#### 前端测试报告

```bash
# 运行 E2E 测试
cd frontend
pnpm test:e2e

# 查看 Playwright 报告
pnpm exec playwright show-report
```

### 12.2 测试覆盖率目标

| 模块 | 目标覆盖率 | 当前覆盖率 |
|------|-----------|-----------|
| 引擎层 | 80%+ | ___ |
| 服务层 | 75%+ | ___ |
| API 层 | 70%+ | ___ |
| 数据模型 | 60%+ | ___ |
| 前端组件 | 50%+ | ___ |

### 12.3 测试结果记录

使用以下模板记录测试结果：

```markdown
## 测试执行记录

**执行日期**: 2024-XX-XX
**执行人**: XXX
**测试版本**: vX.X.X

### 阶段一：基础流程
- [ ] 登录认证 - pass/fail
- [ ] 创建项目 - pass/fail
- [ ] 页面导航 - pass/fail

### 阶段二：引擎系统
- [ ] M01-M07 基础设定 - pass/fail
- [ ] M08-M12 规划 - pass/fail
- [ ] 引擎依赖验证 - pass/fail

### 阶段三：内容生成
- [ ] 单章生成 - pass/fail
- [ ] 批量生成 - pass/fail
- [ ] 重写循环 - pass/fail

### 阶段四：数据管理
- [ ] 角色管理 - pass/fail
- [ ] 势力管理 - pass/fail
- [ ] 时间线管理 - pass/fail
- [ ] 伏笔管理 - pass/fail
- [ ] 质量报告 - pass/fail

### 阶段五：性能监控
- [ ] 系统指标 - pass/fail
- [ ] 性能基准 - pass/fail
- [ ] 成本追踪 - pass/fail
- [ ] 缓存效果 - pass/fail

### 阶段六：异常场景
- [ ] LLM 故障 - pass/fail
- [ ] 输入校验 - pass/fail
- [ ] 并发控制 - pass/fail
- [ ] 资源限制 - pass/fail
- [ ] 数据一致性 - pass/fail
- [ ] 错误恢复 - pass/fail

### 发现的问题

| 编号 | 严重程度 | 问题描述 | 状态 |
|------|---------|---------|------|
| 1 | high/critical/low | XXX | open/closed |
| 2 | high/critical/low | XXX | open/closed |

### 总结

- 测试通过率: XX%
- 发现问题数: XX
- 阻塞问题: XX
- 建议跟进事项: XXX
```

---

## 13. 常见问题

### 13.1 后端问题

**问题：API 返回 401 Unauthorized**

```
原因：Token 过期或未携带
解决：
1. 重新登录获取新 token
2. 检查请求头是否包含 Authorization
```

**问题：引擎执行超时**

```
原因：LLM API 响应慢
解决：
1. 检查网络连接
2. 查看后端日志确认降级策略
3. 调整超时配置
```

**问题：数据库迁移失败**

```
原因：迁移版本冲突
解决：
1. 检查 alembic 版本
2. 手动回滚：alembic downgrade -1
3. 清理后重新迁移
```

### 13.2 前端问题

**问题：页面白屏**

```
原因：JS 错误或 API 失败
解决：
1. 打开浏览器控制台查看错误
2. 检查网络请求是否正常
3. 查看前端构建日志
```

**问题：Playwright 测试失败**

```
原因：元素未找到或超时
解决：
1. 增加等待时间：await page.waitForTimeout(1000)
2. 使用更精确的选择器
3. 检查页面是否完全加载
```

### 13.3 性能问题

**问题：单章生成耗时过长**

```
原因：模型选择或网络问题
解决：
1. 使用更快的模型（qwen-flash）
2. 启用缓存
3. 检查并发配置
```

**问题：内存占用过高**

```
原因：缓存未清理或内存泄漏
解决：
1. 清理 Redis 缓存
2. 重启后端服务
3. 检查是否有内存泄漏
```

---

## 14. 附录

### 14.1 测试数据准备

```python
# 创建测试用户
curl -X POST http://localhost:8080/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test123456",
    "username": "测试用户"
  }'

# 获取 token
curl -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test123456"
  }'
```

### 14.2 性能基准参考

| 指标 | 目标值 | 说明 |
|------|--------|------|
| 单章生成耗时 P95 | ≤ 3 分钟 | 含 Stage1+Stage2+PostProcess |
| 章节一致性冲突率 | < 1% | 无 critical 级冲突 |
| 平均重写次数 | ≤ 1 | 重写上限 3 次 |
| 单章成本 | < $0.5 | LLM token 费用 |
| 生成成功率 | ≥ 95% | 含自动重试 |
| 系统可用性 | ≥ 99.5% | 服务可用时间占比 |
| API 响应时间 P95 | < 500ms | 不含 LLM 调用的 API |

### 14.3 测试环境清理

```bash
# 清理测试数据
curl -X DELETE http://localhost:8080/api/v1/projects/<PROJECT_ID> \
  -H "Authorization: Bearer <YOUR_TOKEN>"

# 清理测试用户
curl -X DELETE http://localhost:8080/api/v1/users/<USER_ID> \
  -H "Authorization: Bearer <ADMIN_TOKEN>"

# 重置数据库（危险操作）
docker compose exec backend alembic downgrade base
docker compose exec backend alembic upgrade head

# 清理 Docker 资源
docker compose down -v
docker system prune -a
```

---

**文档版本**: v2.0
**最后更新**: 2024-XX-XX
**维护人**: 开发团队
