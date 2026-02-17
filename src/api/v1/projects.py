"""项目相关 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user, verify_project_ownership
from src.core.exceptions import NotFoundException, AppException, ErrorCode
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.project import ProjectCreate, ProjectUpdate, ProjectDetail
from src.services.project_service import ProjectService
from src.services.consistency_validation import ConsistencyValidationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ApiResponse[ProjectDetail],
    summary="创建新项目",
    description="""
创建一个新的小说创作项目。

## 请求示例

```json
{
  "name": "天道修仙录",
  "description": "一个凡人逆天改命的故事",
  "config": {
    "targetChapters": 2000,
    "targetWordsPerChapter": 3000,
    "genre": "玄幻",
    "subGenre": "修仙"
  }
}
```

## 响应示例

```json
{
  "success": true,
  "data": {
    "id": "proj_abc123",
    "name": "天道修仙录",
    "description": "一个凡人逆天改命的故事",
    "status": "draft",
    "config": {
      "targetChapters": 2000,
      "targetWordsPerChapter": 3000
    },
    "createdAt": "2024-01-01T00:00:00Z"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `400`: 请求参数验证失败
- `401`: 未授权
- `409`: 项目名称已存在
    """,
    responses={
        200: {"description": "项目创建成功"},
        400: {"description": "请求参数错误"},
        401: {"description": "未授权"},
        409: {"description": "项目名称冲突"},
    },
)
async def create_project(
    data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """创建新项目。"""
    service = ProjectService(db)
    project = await service.create(data, owner_id=user.id if user else None)
    return ApiResponse(data=await service.to_detail(project))


@router.get(
    "",
    response_model=PaginatedResponse[ProjectDetail],
    summary="获取项目列表",
    description="""
获取当前用户的项目列表，支持分页。

## 查询参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| skip | integer | 否 | 0 | 跳过的记录数 |
| limit | integer | 否 | 100 | 返回的记录数（最大 100）|

## 响应示例

```json
{
  "success": true,
  "items": [
    {
      "id": "proj_abc123",
      "name": "天道修仙录",
      "description": "一个凡人逆天改命的故事",
      "status": "in_progress",
      "config": {
        "targetChapters": 2000,
        "targetWordsPerChapter": 3000
      },
      "statistics": {
        "completedChapters": 150,
        "totalWords": 450000
      },
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "pageSize": 100
}
```
    """,
)
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取用户的项目列表。"""
    service = ProjectService(db)
    projects = await service.list_by_owner(
        owner_id=user.id if user else "",
        skip=skip,
        limit=limit,
    )
    details = [await service.to_detail(p) for p in projects]
    return PaginatedResponse(items=details, total=len(details), page=skip // limit + 1, page_size=limit)


@router.get(
    "/{project_id}",
    response_model=ApiResponse[ProjectDetail],
    summary="获取项目详情",
    description="""
获取指定项目的详细信息。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |

## 响应示例

```json
{
  "success": true,
  "data": {
    "id": "proj_abc123",
    "name": "天道修仙录",
    "description": "一个凡人逆天改命的故事",
    "status": "in_progress",
    "config": {
      "targetChapters": 2000,
      "targetWordsPerChapter": 3000,
      "genre": "玄幻"
    },
    "statistics": {
      "completedChapters": 150,
      "totalWords": 450000,
      "enginesCompleted": 10
    },
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-15T12:30:00Z"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `403`: 无权访问此项目
- `404`: 项目不存在
    """,
    responses={
        200: {"description": "成功获取项目详情"},
        401: {"description": "未授权"},
        403: {"description": "无权访问此项目"},
        404: {"description": "项目不存在"},
    },
)
async def get_project(
    project_id: str = Depends(verify_project_ownership),
    db: AsyncSession = Depends(get_db),
):
    """获取项目详情（已验证权限）。"""
    service = ProjectService(db)
    project = await service.get(project_id)
    if not project:
        raise NotFoundException(resource="项目")
    return ApiResponse(data=await service.to_detail(project))


@router.put("/{project_id}", response_model=ApiResponse[ProjectDetail])
async def update_project(
    data: ProjectUpdate,
    project_id: str = Depends(verify_project_ownership),
    db: AsyncSession = Depends(get_db),
):
    """更新项目（已验证权限）。"""
    service = ProjectService(db)
    project = await service.update(project_id, data)
    if not project:
        raise NotFoundException(resource="项目")
    return ApiResponse(data=await service.to_detail(project))


@router.delete("/{project_id}")
async def delete_project(
    project_id: str = Depends(verify_project_ownership),
    db: AsyncSession = Depends(get_db),
):
    """删除项目（软删除，已验证权限）。"""
    service = ProjectService(db)
    success = await service.delete(project_id)
    if not success:
        raise NotFoundException(resource="项目")
    return ApiResponse(success=True, data={"deleted": True})


@router.get("/{project_id}/consistency", response_model=ApiResponse[dict])
async def check_project_consistency(
    project_id: str = Depends(verify_project_ownership),
    db: AsyncSession = Depends(get_db),
):
    """
    检查项目一致性（已验证权限）。

    检查项目整体一致性，包括：
    - 引擎依赖是否满足
    - 时间线与章节的对应关系
    - 卷册连续性
    - 伏笔埋设与回收的对应
    """
    # 检查项目是否存在（权限已在 verify_project_ownership 中验证）
    service = ProjectService(db)
    project = await service.get(project_id)
    if not project:
        raise AppException(
            code=ErrorCode.PROJECT_NOT_FOUND,
            message="项目不存在",
        )

    # 执行一致性校验
    consistency_service = ConsistencyValidationService(db)
    issues = await consistency_service.validate_project_consistency(project_id)

    # 统计问题
    critical_count = sum(1 for i in issues if i.severity == "critical")
    warning_count = sum(1 for i in issues if i.severity == "warning")
    info_count = sum(1 for i in issues if i.severity == "info")

    return ApiResponse(
        data={
            "project_id": project_id,
            "total_issues": len(issues),
            "critical_count": critical_count,
            "warning_count": warning_count,
            "info_count": info_count,
            "is_healthy": critical_count == 0,
            "issues": [issue.to_dict() for issue in issues],
        }
    )


@router.post(
    "/{project_id}/generate",
    response_model=ApiResponse[dict],
    summary="生成章节内容",
    description="""
为指定项目生成章节内容（符合 SRS 规范的统一入口）。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |

## 请求示例

```json
{
  "chapterNumber": 1,
  "targetWordCount": 3000,
  "plotRequirements": ["主角登场", "冲突引入"]
}
```

## 响应示例

```json
{
  "success": true,
  "data": {
    "taskId": "task_abc123",
    "projectId": "proj_xyz789",
    "chapterNumber": 1,
    "status": "submitted"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `403`: 无权访问此项目
- `404`: 项目不存在
    """,
    responses={
        200: {"description": "任务提交成功"},
        401: {"description": "未授权"},
        403: {"description": "无权访问此项目"},
        404: {"description": "项目不存在"},
    },
)
async def generate_chapter(
    project_id: str = Depends(verify_project_ownership),
    chapter_number: int | None = None,
    target_word_count: int | None = None,
    plot_requirements: list[str] | None = None,
    db: AsyncSession = Depends(get_db),
):
    """
    生成章节内容（统一入口，符合 SRS 规范，已验证权限）。

    此接口代理到 pipeline 或 M13 引擎执行章节生成。
    """
    # 检查项目是否存在（权限已在 verify_project_ownership 中验证）
    service = ProjectService(db)
    project = await service.get(project_id)
    if not project:
        raise NotFoundException(resource="项目")

    # 调用 pipeline 或生成服务
    from src.services.engine_service import EngineService
    from src.schemas.engine import EngineExecuteRequest
    import uuid

    engine_service = EngineService(db)

    # 构建引擎请求
    request = EngineExecuteRequest(
        project_id=project_id,
        task_id=str(uuid.uuid4()),
        input={
            "chapterNumber": chapter_number or 1,
            "targetWordCount": target_word_count or 3000,
            "plotRequirements": plot_requirements or [],
        },
    )

    # 执行 M13 引擎
    task_id = await engine_service.execute(
        project_id=project_id,
        engine_id="engine.chapter-generation",
        request=request,
    )

    return ApiResponse(
        data={
            "taskId": task_id,
            "projectId": project_id,
            "chapterNumber": chapter_number or 1,
            "status": "submitted",
        }
    )


@router.get(
    "/{project_id}/chapters",
    response_model=PaginatedResponse,
    summary="获取项目章节列表（符合 SRS 规范）",
    description="""
获取指定项目的章节列表（符合 SRS 规范的路径）。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |

## 查询参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| skip | integer | 否 | 0 | 跳过的记录数 |
| limit | integer | 否 | 50 | 返回的记录数（最大 100）|

## 响应示例

```json
{
  "success": true,
  "items": [
    {
      "id": "chapter_abc123",
      "chapterNumber": 1,
      "title": "初入仙门",
      "wordCount": 3000,
      "status": "completed",
      "version": 1
    }
  ],
  "total": 1,
  "page": 1,
  "pageSize": 50
}
```

## 错误响应

- `403`: 无权访问此项目
- `404`: 项目不存在
    """,
    responses={
        200: {"description": "成功获取章节列表"},
        401: {"description": "未授权"},
        403: {"description": "无权访问此项目"},
        404: {"description": "项目不存在"},
    },
)
async def list_project_chapters(
    project_id: str = Depends(verify_project_ownership),
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """获取项目章节列表（符合 SRS 规范的路径，已验证权限）。"""
    from sqlalchemy import select, func
    from src.models.chapter import Chapter
    from src.schemas.chapter import ChapterDetail

    # 构建查询
    query = (
        select(Chapter)
        .where(Chapter.project_id == project_id)
        .where(Chapter.deleted_at.is_(None))
        .order_by(Chapter.chapter_number)
    )

    # 获取总数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = await total_result.scalar_one() or 0

    # 获取分页数据
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    scalars_result = await result.scalars()
    chapters = await scalars_result.all()

    # 转换为 DTO
    items = [
        ChapterDetail(
            id=str(ch.id),
            project_id=str(ch.project_id),
            chapter_number=ch.chapter_number,
            title=ch.title,
            content=ch.content,
            status=ch.status,
            word_count=ch.word_count,
            metadata=ch.meta,
            citations=ch.citations,
            version=ch.version,
            edit_history=ch.edit_history,
            created_at=ch.created_at,
            updated_at=ch.updated_at,
        )
        for ch in chapters
    ]

    return PaginatedResponse(items=items, total=total, page=skip // limit + 1, page_size=limit)
