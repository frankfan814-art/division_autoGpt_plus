# 一键生成功能实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在项目总览页添加"开始生成"按钮，一键执行 M01→M14 全部引擎，生成所有目标章节，并提供实时进度和全内容预览功能。

**Architecture:** 后端新增 Celery 异步任务执行完整流水线，通过 Redis 存储进度；前端新增生成面板和侧边抽屉组件，复用现有的 generation-store 和 SSE 机制。

**Tech Stack:** FastAPI, Celery, Redis, Next.js 14, Zustand, SSE

---

## Phase 1: 后端 API

### Task 1: 添加流水线状态 Pydantic Schema

**Files:**
- Modify: `src/schemas/pipeline.py`

**Step 1: 添加 FullPipelineStatus Schema**

在 `src/schemas/pipeline.py` 末尾添加：

```python
from pydantic import BaseModel
from typing import Any
from datetime import datetime


class EngineProgress(BaseModel):
    """单个引擎进度."""
    engine_id: str
    engine_name: str
    status: str  # pending, running, completed, failed
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None


class FullPipelineStatus(BaseModel):
    """完整流水线状态."""
    project_id: str
    status: str  # idle, running, completed, failed, cancelled
    current_phase: str  # foundation, planning, generation, quality
    current_engine: str | None = None
    engines: list[EngineProgress] = []
    chapters_total: int = 0
    chapters_completed: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None


class FullPipelineRequest(BaseModel):
    """完整流水线执行请求."""
    start_from_engine: str | None = None  # 从哪个引擎开始，默认 M01
    target_chapters: int | None = None  # 目标章节数，默认使用项目配置
    config: dict[str, Any] | None = None  # 额外配置
```

**Step 2: 运行类型检查**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus && python -c "from src.schemas.pipeline import FullPipelineStatus; print('OK')"`
Expected: OK

**Step 3: Commit**

```bash
git add src/schemas/pipeline.py
git commit -m "feat(schema): add FullPipelineStatus and FullPipelineRequest schemas"
```

---

### Task 2: 添加 Celery 全量流水线任务

**Files:**
- Modify: `src/tasks/celery_app.py`

**Step 1: 添加 execute_full_pipeline 任务**

在 `src/tasks/celery_app.py` 中添加：

```python
from celery import shared_task
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import logging
import json
from datetime import datetime

from src.config import settings
from src.services.engine_service import EngineService
from src.services.pipeline import GenerationPipeline

logger = logging.getLogger(__name__)

# Redis 进度存储 key 前缀
PIPELINE_PROGRESS_PREFIX = "pipeline:progress:"


def _get_redis_client():
    """获取 Redis 客户端."""
    import redis
    return redis.from_url(settings.REDIS_URL)


def _update_progress(project_id: str, progress_data: dict):
    """更新流水线进度到 Redis."""
    redis_client = _get_redis_client()
    key = f"{PIPELINE_PROGRESS_PREFIX}{project_id}"
    progress_data["updated_at"] = datetime.utcnow().isoformat()
    redis_client.setex(key, 86400 * 7, json.dumps(progress_data))  # 7天过期


def _get_progress(project_id: str) -> dict | None:
    """获取流水线进度."""
    redis_client = _get_redis_client()
    key = f"{PIPELINE_PROGRESS_PREFIX}{project_id}"
    data = redis_client.get(key)
    if data:
        return json.loads(data)
    return None


# 引擎执行顺序
ENGINE_ORDER = {
    "foundation": [
        "engine.project-positioning",  # M01
        "engine.story-theme",          # M02
        "engine.world-rules",          # M03
        "engine.cultivation-system",   # M04
        "engine.golden-finger",        # M05
        "engine.artifacts",            # M06
        "engine.faction",              # M07
    ],
    "planning": [
        "engine.timeline",             # M08
        "engine.volume-structure",     # M09
        "engine.character-state",      # M10
        "engine.foreshadowing",        # M11
        "engine.chapter-spec",         # M12
    ],
    "generation": [
        "engine.chapter-generation",   # M13
        "engine.quality-review",       # M14
    ],
}


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def execute_full_pipeline(self, project_id: str, target_chapters: int | None = None, config: dict | None = None):
    """执行完整流水线 (M01→M14)."""
    from src.db.session import get_session_factory

    config = config or {}
    progress = _get_progress(project_id) or {
        "project_id": project_id,
        "status": "running",
        "current_phase": "foundation",
        "current_engine": None,
        "engines": [],
        "chapters_total": target_chapters or 0,
        "chapters_completed": 0,
        "started_at": datetime.utcnow().isoformat(),
    }

    SessionLocal = get_session_factory()

    try:
        # 阶段 1: 基础设定 (M01-M07)
        progress["current_phase"] = "foundation"
        for engine_id in ENGINE_ORDER["foundation"]:
            _execute_single_engine(SessionLocal, project_id, engine_id, progress)

        # 阶段 2: 规划 (M08-M12)
        progress["current_phase"] = "planning"
        for engine_id in ENGINE_ORDER["planning"]:
            _execute_single_engine(SessionLocal, project_id, engine_id, progress)

        # 阶段 3: 章节生成 (M13-M14)
        progress["current_phase"] = "generation"
        if target_chapters and target_chapters > 0:
            _execute_chapter_generation(SessionLocal, project_id, target_chapters, progress, config)

        # 完成
        progress["status"] = "completed"
        progress["completed_at"] = datetime.utcnow().isoformat()
        _update_progress(project_id, progress)

        logger.info(f"Full pipeline completed for project {project_id}")
        return {"status": "completed", "project_id": project_id}

    except Exception as e:
        progress["status"] = "failed"
        progress["error"] = str(e)
        progress["completed_at"] = datetime.utcnow().isoformat()
        _update_progress(project_id, progress)
        logger.error(f"Full pipeline failed for project {project_id}: {e}")
        raise self.retry(exc=e)


def _execute_single_engine(SessionLocal, project_id: str, engine_id: str, progress: dict):
    """执行单个引擎."""
    from src.services.engine_service import EngineService

    engine_progress = {
        "engine_id": engine_id,
        "status": "running",
        "started_at": datetime.utcnow().isoformat(),
    }
    progress["current_engine"] = engine_id
    progress["engines"].append(engine_progress)
    _update_progress(project_id, progress)

    try:
        with SessionLocal() as db:
            service = EngineService(db)
            result = service.execute(
                project_id=project_id,
                engine_id=engine_id,
                task_type="generate",
            )
            engine_progress["status"] = "completed"
            engine_progress["completed_at"] = datetime.utcnow().isoformat()
    except Exception as e:
        engine_progress["status"] = "failed"
        engine_progress["error"] = str(e)
        engine_progress["completed_at"] = datetime.utcnow().isoformat()
        _update_progress(project_id, progress)
        raise


def _execute_chapter_generation(SessionLocal, project_id: str, target_chapters: int, progress: dict, config: dict):
    """执行章节生成."""
    from src.services.pipeline import GenerationPipeline

    progress["chapters_total"] = target_chapters

    for chapter_num in range(1, target_chapters + 1):
        progress["current_engine"] = f"engine.chapter-generation (Chapter {chapter_num})"
        _update_progress(project_id, progress)

        try:
            with SessionLocal() as db:
                pipeline = GenerationPipeline(db)
                result = pipeline.generate_chapter(
                    project_id=project_id,
                    chapter_number=chapter_num,
                    include_quality=True,
                )
                progress["chapters_completed"] = chapter_num
                _update_progress(project_id, progress)
        except Exception as e:
            logger.error(f"Chapter {chapter_num} generation failed: {e}")
            # 继续生成下一章，不中断整个流程
            continue


@shared_task
def get_pipeline_progress(project_id: str) -> dict | None:
    """获取流水线进度."""
    return _get_progress(project_id)


@shared_task
def cancel_pipeline(project_id: str) -> dict:
    """取消流水线."""
    progress = _get_progress(project_id)
    if progress:
        progress["status"] = "cancelled"
        progress["completed_at"] = datetime.utcnow().isoformat()
        _update_progress(project_id, progress)
        return {"status": "cancelled", "project_id": project_id}
    return {"status": "not_found", "project_id": project_id}
```

**Step 2: 验证语法**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus && python -c "from src.tasks.celery_app import execute_full_pipeline; print('OK')"`
Expected: OK

**Step 3: Commit**

```bash
git add src/tasks/celery_app.py
git commit -m "feat(celery): add execute_full_pipeline task for M01-M14 full generation"
```

---

### Task 3: 添加流水线 API 路由

**Files:**
- Modify: `src/api/v1/pipeline.py`

**Step 1: 添加完整流水线 API**

在 `src/api/v1/pipeline.py` 中添加：

```python
from src.schemas.pipeline import FullPipelineStatus, FullPipelineRequest
from src.tasks.celery_app import execute_full_pipeline, get_pipeline_progress, cancel_pipeline


@router.post(
    "/projects/{project_id}/full",
    response_model=ApiResponse[dict],
    summary="执行完整流水线",
    description="执行 M01→M14 全部引擎，生成所有目标章节。",
)
async def start_full_pipeline(
    project_id: str,
    data: FullPipelineRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """启动完整流水线."""
    from src.services.project_service import ProjectService

    service = ProjectService(db)
    project = await service.get_by_id(project_id)
    if not project:
        raise NotFoundException(message="项目不存在", details={"project_id": project_id})

    # 获取目标章节数
    target_chapters = data.target_chapters if data and data.target_chapters else project.target_chapters

    # 启动 Celery 任务
    task = execute_full_pipeline.delay(
        project_id=project_id,
        target_chapters=target_chapters,
        config=data.config if data else None,
    )

    return ApiResponse(data={
        "task_id": task.id,
        "project_id": project_id,
        "status": "started",
        "target_chapters": target_chapters,
    })


@router.get(
    "/projects/{project_id}/full/status",
    response_model=ApiResponse[FullPipelineStatus],
    summary="获取完整流水线状态",
)
async def get_full_pipeline_status(
    project_id: str,
    current_user = Depends(require_auth_any),
):
    """获取完整流水线状态."""
    progress = get_pipeline_progress(project_id)
    if not progress:
        return ApiResponse(data=FullPipelineStatus(
            project_id=project_id,
            status="idle",
            current_phase="",
            chapters_total=0,
            chapters_completed=0,
        ))

    return ApiResponse(data=FullPipelineStatus(**progress))


@router.post(
    "/projects/{project_id}/full/cancel",
    response_model=ApiResponse[dict],
    summary="取消完整流水线",
)
async def cancel_full_pipeline(
    project_id: str,
    current_user = Depends(require_auth_any),
):
    """取消完整流水线."""
    result = cancel_pipeline(project_id)
    return ApiResponse(data=result)
```

**Step 2: 添加必要的导入**

确保文件顶部有以下导入：

```python
from src.core.exceptions import NotFoundException
from src.api.dependencies import get_db, require_auth_any
```

**Step 3: 验证语法**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus && python -c "from src.api.v1.pipeline import router; print('OK')"`
Expected: OK

**Step 4: Commit**

```bash
git add src/api/v1/pipeline.py
git commit -m "feat(api): add full pipeline endpoints (start/status/cancel)"
```

---

### Task 4: 添加 Prompt 获取 API

**Files:**
- Modify: `src/api/v1/engines.py`

**Step 1: 添加获取 Prompt 的路由**

在 `src/api/v1/engines.py` 中添加：

```python
@router.get(
    "/projects/{project_id}/engines/{engine_id}/prompt",
    response_model=ApiResponse[dict],
    summary="获取引擎 Prompt",
    description="获取指定引擎的完整 Prompt 模板和填充后的内容。",
)
async def get_engine_prompt(
    project_id: str,
    engine_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """获取引擎 Prompt."""
    from src.engines import get_registry
    from src.services.engine_service import EngineService

    registry = get_registry()
    engine_class = registry.get(engine_id)
    if not engine_class:
        raise AppException(
            code=ErrorCode.ENGINE_NOT_FOUND,
            message=f"引擎不存在: {engine_id}",
        )

    # 获取模板
    template_name = getattr(engine_class, 'template_name', None)
    template_content = None
    if template_name:
        try:
            from src.prompts.builder import PromptBuilder
            builder = PromptBuilder()
            template_content = builder.get_template_content(template_name)
        except Exception as e:
            logger.warning(f"Failed to load template {template_name}: {e}")

    # 获取最近执行的输出
    service = EngineService(db)
    trace = await service.get_trace(project_id, engine_id)
    output_data = trace.output_data if trace else None

    return ApiResponse(data={
        "engine_id": engine_id,
        "template_name": template_name,
        "template_content": template_content,
        "last_output": output_data,
    })
```

**Step 2: 验证语法**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus && python -c "from src.api.v1.engines import router; print('OK')"`
Expected: OK

**Step 3: Commit**

```bash
git add src/api/v1/engines.py
git commit -m "feat(api): add engine prompt endpoint for preview"
```

---

## Phase 2: 前端组件

### Task 5: 添加前端 API 类型和方法

**Files:**
- Modify: `frontend/lib/api/types.ts`
- Modify: `frontend/lib/api/generation.ts`

**Step 1: 添加类型定义**

在 `frontend/lib/api/types.ts` 中添加：

```typescript
// 完整流水线状态
export interface FullPipelineStatus {
  project_id: string;
  status: 'idle' | 'running' | 'completed' | 'failed' | 'cancelled';
  current_phase: 'foundation' | 'planning' | 'generation' | 'quality' | '';
  current_engine: string | null;
  engines: EngineProgress[];
  chapters_total: number;
  chapters_completed: number;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
}

export interface EngineProgress {
  engine_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
}

export interface FullPipelineRequest {
  start_from_engine?: string;
  target_chapters?: number;
  config?: Record<string, unknown>;
}

export interface EnginePromptResponse {
  engine_id: string;
  template_name: string | null;
  template_content: string | null;
  last_output: Record<string, unknown> | null;
}
```

**Step 2: 添加 API 方法**

在 `frontend/lib/api/generation.ts` 中添加：

```typescript
import type { FullPipelineStatus, FullPipelineRequest, ApiResponse } from './types';

// 启动完整流水线
export async function startFullPipeline(
  projectId: string,
  request?: FullPipelineRequest
): Promise<{ task_id: string; project_id: string; status: string; target_chapters: number }> {
  const response = await apiFetch<ApiResponse<{
    task_id: string;
    project_id: string;
    status: string;
    target_chapters: number;
  }>>(
    `/projects/${projectId}/pipeline/full`,
    {
      method: 'POST',
      body: JSON.stringify(request || {}),
    }
  );
  return unwrap(response);
}

// 获取完整流水线状态
export async function getFullPipelineStatus(projectId: string): Promise<FullPipelineStatus> {
  const response = await apiFetch<ApiResponse<FullPipelineStatus>>(
    `/projects/${projectId}/pipeline/full/status`
  );
  return unwrap(response);
}

// 取消完整流水线
export async function cancelFullPipeline(projectId: string): Promise<{ status: string }> {
  const response = await apiFetch<ApiResponse<{ status: string }>>(
    `/projects/${projectId}/pipeline/full/cancel`,
    { method: 'POST' }
  );
  return unwrap(response);
}

// 获取引擎 Prompt
export async function getEnginePrompt(
  projectId: string,
  engineId: string
): Promise<EnginePromptResponse> {
  const response = await apiFetch<ApiResponse<EnginePromptResponse>>(
    `/projects/${projectId}/engines/${engineId}/prompt`
  );
  return unwrap(response);
}
```

**Step 3: 验证 TypeScript**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus/frontend && pnpm exec tsc --noEmit 2>&1 | head -20`
Expected: 无类型错误（可能有其他文件的警告）

**Step 4: Commit**

```bash
git add frontend/lib/api/types.ts frontend/lib/api/generation.ts
git commit -m "feat(frontend): add full pipeline API types and methods"
```

---

### Task 6: 创建 GeneratePanel 组件

**Files:**
- Create: `frontend/components/generation/GeneratePanel.tsx`

**Step 1: 创建 GeneratePanel 组件**

```tsx
"use client";

import { useState, useEffect } from "react";
import { Minus, X, Play, Loader2 } from "lucide-react";
import type { FullPipelineStatus } from "../../lib/api/types";
import { getFullPipelineStatus, cancelFullPipeline } from "../../lib/api/generation";

interface GeneratePanelProps {
  projectId: string;
  targetChapters: number;
  onStart: () => void;
}

const PHASE_NAMES: Record<string, string> = {
  foundation: "基础设定 (M01-M07)",
  planning: "剧情规划 (M08-M12)",
  generation: "章节生成 (M13-M14)",
  quality: "质量审核",
};

const ENGINE_NAMES: Record<string, string> = {
  "engine.project-positioning": "M01 项目定位",
  "engine.story-theme": "M02 故事主题",
  "engine.world-rules": "M03 世界规则",
  "engine.cultivation-system": "M04 修炼体系",
  "engine.golden-finger": "M05 金手指",
  "engine.artifacts": "M06 法宝体系",
  "engine.faction": "M07 势力配置",
  "engine.timeline": "M08 时间轴",
  "engine.volume-structure": "M09 分卷结构",
  "engine.character-state": "M10 人物状态",
  "engine.foreshadowing": "M11 伏笔系统",
  "engine.chapter-spec": "M12 章节规格",
  "engine.chapter-generation": "M13 章节生成",
  "engine.quality-review": "M14 质量审核",
};

export default function GeneratePanel({ projectId, targetChapters, onStart }: GeneratePanelProps) {
  const [status, setStatus] = useState<FullPipelineStatus | null>(null);
  const [minimized, setMinimized] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let interval: NodeJS.Timeout;

    const fetchStatus = async () => {
      try {
        const s = await getFullPipelineStatus(projectId);
        setStatus(s);
      } catch (e) {
        console.error("Failed to fetch pipeline status:", e);
      }
    };

    fetchStatus();
    interval = setInterval(fetchStatus, 3000);

    return () => clearInterval(interval);
  }, [projectId]);

  const handleCancel = async () => {
    setLoading(true);
    try {
      await cancelFullPipeline(projectId);
    } catch (e) {
      console.error("Failed to cancel:", e);
    }
    setLoading(false);
  };

  if (!status || status.status === "idle") {
    return (
      <button
        onClick={onStart}
        className="flex items-center gap-2 px-4 py-2 bg-moss text-white rounded-lg hover:bg-moss/90 transition-colors"
      >
        <Play className="w-4 h-4" />
        开始生成
      </button>
    );
  }

  const progress = status.chapters_total > 0
    ? Math.round((status.chapters_completed / status.chapters_total) * 100)
    : 0;

  if (minimized) {
    return (
      <div className="fixed bottom-4 right-4 bg-surface-card rounded-lg shadow-lg p-4 flex items-center gap-3">
        <Loader2 className="w-4 h-4 animate-spin text-moss" />
        <span className="text-sm text-shell">
          {status.status === "running" ? "生成中..." : status.status}
        </span>
        <span className="text-sm text-muted">
          {status.chapters_completed}/{status.chapters_total} 章
        </span>
        <button
          onClick={() => setMinimized(false)}
          className="text-muted hover:text-shell"
        >
          展开详情
        </button>
      </div>
    );
  }

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
      {/* 头部 */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {status.status === "running" ? (
            <Loader2 className="w-5 h-5 animate-spin text-moss" />
          ) : status.status === "completed" ? (
            <span className="text-moss">✓</span>
          ) : status.status === "failed" ? (
            <span className="text-ember">✗</span>
          ) : null}
          <span className="font-medium text-shell">
            {status.status === "running" ? "正在生成..." :
             status.status === "completed" ? "生成完成" :
             status.status === "failed" ? "生成失败" : status.status}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {status.status === "running" && (
            <button
              onClick={handleCancel}
              disabled={loading}
              className="text-sm text-ember hover:text-ember/80"
            >
              取消
            </button>
          )}
          <button onClick={() => setMinimized(true)} className="text-muted hover:text-shell">
            <Minus className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* 当前阶段 */}
      {status.current_phase && (
        <div className="text-sm text-muted">
          当前阶段: {PHASE_NAMES[status.current_phase] || status.current_phase}
        </div>
      )}

      {/* 进度条 */}
      <div className="space-y-2">
        <div className="h-2 bg-white/10 rounded-full overflow-hidden">
          <div
            className="h-full bg-moss transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
        <div className="flex justify-between text-sm">
          <span className="text-muted">{status.chapters_completed}/{status.chapters_total} 章</span>
          <span className="text-shell">{progress}%</span>
        </div>
      </div>

      {/* 引擎进度 */}
      {status.engines.length > 0 && (
        <div className="space-y-1 text-sm">
          <div className="text-muted mb-2">引擎进度:</div>
          {status.engines.slice(-5).map((engine, i) => (
            <div key={i} className="flex items-center gap-2">
              <span className={engine.status === "completed" ? "text-moss" :
                              engine.status === "failed" ? "text-ember" : "text-muted"}>
                {engine.status === "completed" ? "✓" :
                 engine.status === "running" ? "●" :
                 engine.status === "failed" ? "✗" : "○"}
              </span>
              <span className="text-shell">{ENGINE_NAMES[engine.engine_id] || engine.engine_id}</span>
            </div>
          ))}
        </div>
      )}

      {/* 错误信息 */}
      {status.error && (
        <div className="text-sm text-ember bg-ember/10 rounded-lg p-3">
          {status.error}
        </div>
      )}
    </div>
  );
}
```

**Step 2: Commit**

```bash
git add frontend/components/generation/GeneratePanel.tsx
git commit -m "feat(frontend): add GeneratePanel component for full pipeline progress"
```

---

### Task 7: 创建 ContentPreviewDrawer 组件

**Files:**
- Create: `frontend/components/generation/ContentPreviewDrawer.tsx`

**Step 1: 创建侧边抽屉预览组件**

```tsx
"use client";

import { useState, useEffect } from "react";
import { X, FileText, Settings, BookOpen, Award, Code } from "lucide-react";

interface ContentPreviewDrawerProps {
  projectId: string;
  isOpen: boolean;
  onClose: () => void;
}

type TabType = "settings" | "planning" | "chapters" | "quality";

const TABS: { id: TabType; label: string; icon: React.ReactNode }[] = [
  { id: "settings", label: "基础设定", icon: <Settings className="w-4 h-4" /> },
  { id: "planning", label: "规划", icon: <FileText className="w-4 h-4" /> },
  { id: "chapters", label: "章节", icon: <BookOpen className="w-4 h-4" /> },
  { id: "quality", label: "质量", icon: <Award className="w-4 h-4" /> },
];

const SETTINGS_ENGINES = [
  { id: "engine.project-positioning", name: "M01 项目定位" },
  { id: "engine.story-theme", name: "M02 故事主题" },
  { id: "engine.world-rules", name: "M03 世界规则" },
  { id: "engine.cultivation-system", name: "M04 修炼体系" },
  { id: "engine.golden-finger", name: "M05 金手指" },
  { id: "engine.artifacts", name: "M06 法宝体系" },
  { id: "engine.faction", name: "M07 势力配置" },
];

const PLANNING_ENGINES = [
  { id: "engine.timeline", name: "M08 时间轴" },
  { id: "engine.volume-structure", name: "M09 分卷结构" },
  { id: "engine.character-state", name: "M10 人物状态" },
  { id: "engine.foreshadowing", name: "M11 伏笔系统" },
  { id: "engine.chapter-spec", name: "M12 章节规格" },
];

export default function ContentPreviewDrawer({ projectId, isOpen, onClose }: ContentPreviewDrawerProps) {
  const [activeTab, setActiveTab] = useState<TabType>("settings");
  const [selectedEngine, setSelectedEngine] = useState<string | null>(null);
  const [content, setContent] = useState<Record<string, unknown> | null>(null);
  const [promptContent, setPromptContent] = useState<string | null>(null);
  const [showPrompt, setShowPrompt] = useState(false);
  const [chapters, setChapters] = useState<Array<{ number: number; title: string; word_count: number }>>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (selectedEngine) {
      fetchEngineContent(selectedEngine);
    }
  }, [selectedEngine, projectId]);

  useEffect(() => {
    if (activeTab === "chapters") {
      fetchChapters();
    }
  }, [activeTab, projectId]);

  const fetchEngineContent = async (engineId: string) => {
    setLoading(true);
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1"}/projects/${projectId}/engines/${engineId}/prompt`,
        {
          headers: {
            Authorization: `Bearer ${localStorage.getItem("token")}`,
          },
        }
      );
      const data = await response.json();
      if (data.success) {
        setContent(data.data.last_output);
        setPromptContent(data.data.template_content);
      }
    } catch (e) {
      console.error("Failed to fetch engine content:", e);
    }
    setLoading(false);
  };

  const fetchChapters = async () => {
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1"}/projects/${projectId}/chapters?limit=1000`,
        {
          headers: {
            Authorization: `Bearer ${localStorage.getItem("token")}`,
          },
        }
      );
      const data = await response.json();
      if (data.success || data.items) {
        setChapters((data.items || data.data?.items || []).map((c: Record<string, unknown>) => ({
          number: c.chapter_number as number,
          title: c.title as string || `第${c.chapter_number}章`,
          word_count: c.word_count as number || 0,
        })));
      }
    } catch (e) {
      console.error("Failed to fetch chapters:", e);
    }
  };

  if (!isOpen) return null;

  const engines = activeTab === "settings" ? SETTINGS_ENGINES : PLANNING_ENGINES;

  return (
    <>
      {/* 遮罩 */}
      <div
        className="fixed inset-0 bg-black/50 z-40"
        onClick={onClose}
      />

      {/* 抽屉 */}
      <div className="fixed right-0 top-0 h-full w-[600px] bg-surface z-50 shadow-2xl flex flex-col">
        {/* 头部 */}
        <div className="flex items-center justify-between p-4 border-b border-white/10">
          <h2 className="text-lg font-medium text-shell">内容预览</h2>
          <button onClick={onClose} className="text-muted hover:text-shell">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* 标签页 */}
        <div className="flex border-b border-white/10">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                setSelectedEngine(null);
                setContent(null);
              }}
              className={`flex items-center gap-2 px-4 py-3 text-sm transition-colors ${
                activeTab === tab.id
                  ? "text-moss border-b-2 border-moss"
                  : "text-muted hover:text-shell"
              }`}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>

        {/* 内容区域 */}
        <div className="flex-1 overflow-auto">
          {activeTab === "chapters" ? (
            <div className="p-4 space-y-2">
              <div className="text-sm text-muted mb-4">共 {chapters.length} 章</div>
              {chapters.map((chapter) => (
                <div
                  key={chapter.number}
                  className="flex items-center justify-between p-3 rounded-lg bg-white/5 hover:bg-white/10 cursor-pointer"
                >
                  <div>
                    <div className="text-shell">第{chapter.number}章 {chapter.title}</div>
                    <div className="text-sm text-muted">{chapter.word_count} 字</div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => {
                        setSelectedEngine(`chapter-${chapter.number}`);
                        setContent({ chapter_number: chapter.number, title: chapter.title });
                        setShowPrompt(false);
                      }}
                      className="text-sm text-moss hover:text-moss/80"
                    >
                      预览
                    </button>
                    <button
                      onClick={() => setShowPrompt(true)}
                      className="text-sm text-muted hover:text-shell flex items-center gap-1"
                    >
                      <Code className="w-3 h-3" />
                      Prompt
                    </button>
                  </div>
                </div>
              ))}
              {chapters.length === 0 && (
                <div className="text-center text-muted py-8">暂无章节</div>
              )}
            </div>
          ) : activeTab === "quality" ? (
            <div className="p-4">
              <div className="text-center text-muted py-8">质量报告将在章节生成后显示</div>
            </div>
          ) : (
            <div className="flex h-full">
              {/* 引擎列表 */}
              <div className="w-48 border-r border-white/10 p-2">
                {engines.map((engine) => (
                  <button
                    key={engine.id}
                    onClick={() => setSelectedEngine(engine.id)}
                    className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                      selectedEngine === engine.id
                        ? "bg-moss/20 text-moss"
                        : "text-muted hover:text-shell hover:bg-white/5"
                    }`}
                  >
                    {engine.name}
                  </button>
                ))}
              </div>

              {/* 内容预览 */}
              <div className="flex-1 p-4">
                {loading ? (
                  <div className="text-center text-muted py-8">加载中...</div>
                ) : selectedEngine ? (
                  <div className="space-y-4">
                    <div className="flex justify-end">
                      <button
                        onClick={() => setShowPrompt(!showPrompt)}
                        className="text-sm text-muted hover:text-shell flex items-center gap-1"
                      >
                        <Code className="w-3 h-3" />
                        {showPrompt ? "查看输出" : "查看 Prompt"}
                      </button>
                    </div>
                    <pre className="text-sm text-shell bg-white/5 rounded-lg p-4 overflow-auto max-h-[60vh] whitespace-pre-wrap">
                      {showPrompt
                        ? promptContent || "Prompt 模板未找到"
                        : JSON.stringify(content, null, 2)}
                    </pre>
                  </div>
                ) : (
                  <div className="text-center text-muted py-8">
                    选择左侧引擎查看内容
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
```

**Step 2: Commit**

```bash
git add frontend/components/generation/ContentPreviewDrawer.tsx
git commit -m "feat(frontend): add ContentPreviewDrawer for full content preview"
```

---

### Task 8: 集成到项目总览页

**Files:**
- Create: `frontend/app/(dashboard)/projects/[projectId]/GeneratePanelClient.tsx`
- Create: `frontend/app/(dashboard)/projects/[projectId]/PreviewButtonClient.tsx`

**Step 1: 创建客户端组件**

创建 `frontend/app/(dashboard)/projects/[projectId]/GeneratePanelClient.tsx`:

```tsx
"use client";

import { useState } from "react";
import GeneratePanel from "../../../../components/generation/GeneratePanel";
import ContentPreviewDrawer from "../../../../components/generation/ContentPreviewDrawer";
import { startFullPipeline } from "../../../../lib/api/generation";
import { Eye } from "lucide-react";

interface GeneratePanelClientProps {
  projectId: string;
  targetChapters: number;
}

export default function GeneratePanelClient({ projectId, targetChapters }: GeneratePanelClientProps) {
  const [showPreview, setShowPreview] = useState(false);

  const handleStart = async () => {
    try {
      await startFullPipeline(projectId, { target_chapters: targetChapters });
    } catch (e) {
      console.error("Failed to start pipeline:", e);
    }
  };

  return (
    <>
      <div className="flex items-center gap-3">
        <GeneratePanel
          projectId={projectId}
          targetChapters={targetChapters}
          onStart={handleStart}
        />
        <button
          onClick={() => setShowPreview(true)}
          className="flex items-center gap-2 px-3 py-2 text-muted hover:text-shell transition-colors"
        >
          <Eye className="w-4 h-4" />
          预览
        </button>
      </div>

      <ContentPreviewDrawer
        projectId={projectId}
        isOpen={showPreview}
        onClose={() => setShowPreview(false)}
      />
    </>
  );
}
```

创建 `frontend/app/(dashboard)/projects/[projectId]/PreviewButtonClient.tsx`:

```tsx
"use client";

import { useState } from "react";
import ContentPreviewDrawer from "../../../../components/generation/ContentPreviewDrawer";
import { Eye } from "lucide-react";

interface PreviewButtonClientProps {
  projectId: string;
}

export default function PreviewButtonClient({ projectId }: PreviewButtonClientProps) {
  const [showPreview, setShowPreview] = useState(false);

  return (
    <>
      <button
        onClick={() => setShowPreview(true)}
        className="flex items-center gap-2 px-4 py-3 bg-moss text-white rounded-full shadow-lg hover:bg-moss/90 transition-colors"
      >
        <Eye className="w-5 h-5" />
        内容预览
      </button>

      <ContentPreviewDrawer
        projectId={projectId}
        isOpen={showPreview}
        onClose={() => setShowPreview(false)}
      />
    </>
  );
}
```

**Step 2: 修改项目总览页**

在 `frontend/app/(dashboard)/projects/[projectId]/page.tsx` 中导入并使用这些组件。

**Step 3: Commit**

```bash
git add frontend/app/\(dashboard\)/projects/\[projectId\]/
git commit -m "feat(frontend): integrate GeneratePanel and ContentPreviewDrawer into project page"
```

---

## Phase 3: 测试与验证

### Task 9: 手动测试完整流程

**Step 1: 启动后端服务**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus && source .venv/bin/activate && python -m uvicorn src.main:app --reload --port 8888`

**Step 2: 启动前端服务**

Run: `cd /Users/fanhailiang/Desktop/ai/division_autoGpt_plus/frontend && pnpm dev`

**Step 3: 测试功能**

1. 访问 http://localhost:3000/projects/3ef433bc-b0fd-43f3-b2ab-7991ece30277
2. 点击"开始生成"按钮
3. 验证进度面板显示
4. 点击"预览"按钮，验证侧边抽屉打开
5. 切换标签页，验证内容显示

---

### Task 10: 最终 Commit

**Step 1: 确认所有更改**

Run: `git status`

**Step 2: 提交所有更改**

```bash
git add -A
git commit -m "feat: implement one-click generation with full content preview

- Add FullPipelineStatus schema and Celery task for M01-M14 execution
- Add API endpoints for full pipeline start/status/cancel
- Add engine prompt endpoint for preview
- Add frontend GeneratePanel and ContentPreviewDrawer components
- Integrate into project overview page

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"
```

---

## 验收清单

- [ ] 点击"开始生成"按钮后，能执行完整流水线
- [ ] 进度条实时更新
- [ ] 刷新页面后能恢复显示进度
- [ ] 能预览所有 M01-M14 的输出内容
- [ ] 能查看每个引擎的 Prompt
- [ ] 章节内容能在侧边抽屉中预览
- [ ] 支持取消生成
- [ ] 支持最小化进度面板
