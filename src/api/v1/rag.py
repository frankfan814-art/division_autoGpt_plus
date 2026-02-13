"""RAG 检索相关 API 路由。"""

import logging
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, require_auth_any
from src.schemas.base import ApiResponse
from src.rag import (
    get_retrieval_coordinator,
    RetrievalOptions,
    MemoryLevel,
    IndexManager,
)
from src.core.exceptions import AppException, ErrorCode

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["rag"])


class RetrievalRequest(BaseModel):
    project_id: str = Field(..., description="项目 ID")
    query: str = Field(..., description="检索查询")
    level: MemoryLevel = Field(default=MemoryLevel.L2, description="记忆层级")
    top_k: int = Field(default=5, ge=1, le=50, description="返回条数")
    min_score: float = Field(default=0.5, ge=0.0, le=1.0, description="相似度阈值")
    chapter_range: tuple[int, int] | None = Field(default=None, description="章节范围")


class IndexRequest(BaseModel):
    project_id: str = Field(..., description="项目 ID")
    chapter_number: int | None = Field(default=None, description="章节号")


@router.post("/retrieve")
async def retrieve(
    data: RetrievalRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """执行 RAG 检索。"""
    coordinator = get_retrieval_coordinator()
    options = RetrievalOptions(
        top_k=data.top_k,
        level=data.level,
        min_score=data.min_score,
        chapter_range=data.chapter_range,
    )

    result = await coordinator.retrieve(
        query=data.query,
        project_id=data.project_id,
        options=options,
    )

    return ApiResponse(
        data={
            "query": result.query,
            "level": result.level,
            "fallback_used": result.fallback_used,
            "fallback_level": result.fallback_level,
            "total_count": result.total_count,
            "latency_ms": result.latency_ms,
            "chunks": [
                {
                    "id": c.id,
                    "content": c.content,
                    "metadata": c.metadata,
                    "chapter_number": c.chapter_number,
                    "source_type": c.source_type,
                }
                for c in result.chunks
            ],
        }
    )


@router.get("/metrics")
async def get_metrics(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取 RAG 检索指标。"""
    coordinator = get_retrieval_coordinator()
    metrics = await coordinator.get_metrics(project_id)
    return ApiResponse(data=metrics)


@router.post("/index/settings")
async def index_settings(
    data: IndexRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """索引项目设定（M01-M07）。"""
    index_manager = IndexManager(db=db)
    count = await index_manager.index_project_settings(data.project_id)
    return ApiResponse(data={"project_id": data.project_id, "indexed": count})


@router.post("/index/facts")
async def index_facts(
    data: IndexRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """索引事实库。"""
    index_manager = IndexManager(db=db)
    count = await index_manager.index_facts(data.project_id, data.chapter_number)
    return ApiResponse(data={"project_id": data.project_id, "indexed": count})


@router.post("/index/foreshadowings")
async def index_foreshadowings(
    data: IndexRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """索引伏笔数据。"""
    index_manager = IndexManager(db=db)
    count = await index_manager.index_foreshadowings(data.project_id, data.chapter_number)
    return ApiResponse(data={"project_id": data.project_id, "indexed": count})


@router.post("/index/chapters")
async def index_chapters(
    data: IndexRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """索引章节正文。"""
    if data.chapter_number is None:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="chapter_number 不能为空",
        )
    index_manager = IndexManager(db=db)
    count = await index_manager.index_chapter_content(data.project_id, data.chapter_number)
    return ApiResponse(data={"project_id": data.project_id, "indexed": count})


@router.post("/index/clear")
async def clear_index(
    data: IndexRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """清理项目向量索引。"""
    index_manager = IndexManager(db=db)
    count = await index_manager.clear_project_index(data.project_id)
    return ApiResponse(data={"project_id": data.project_id, "deleted": count})
