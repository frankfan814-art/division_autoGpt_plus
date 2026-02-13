"""缓存管理 API 路由。"""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.services.cache_service import get_cache_service, CacheService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/cache", tags=["cache"])


@router.get(
    "/stats",
    response_model=ApiResponse[dict],
    summary="获取缓存统计",
    description="""
获取缓存服务的统计信息。

## 响应示例

```json
{
  "success": true,
  "data": {
    "hits": 1523,
    "misses": 89,
    "sets": 234,
    "deletes": 12,
    "errors": 0,
    "hit_rate": 0.9447
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def get_cache_stats(
    user=Depends(get_current_user),
):
    """获取缓存统计信息。"""
    cache = get_cache_service()
    stats = cache.get_stats()
    return ApiResponse(data=stats)


@router.post(
    "/stats/reset",
    response_model=ApiResponse[dict],
    summary="重置缓存统计",
    description="""
重置缓存服务的统计信息计数器。

## 响应示例

```json
{
  "success": true,
  "data": {
    "reset": true,
    "message": "缓存统计已重置"
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def reset_cache_stats(
    user=Depends(get_current_user),
):
    """重置缓存统计信息。"""
    cache = get_cache_service()
    cache.reset_stats()
    return ApiResponse(data={"reset": True, "message": "缓存统计已重置"})


@router.delete(
    "/{namespace}",
    response_model=ApiResponse[dict],
    summary="清空命名空间缓存",
    description="""
清空指定命名空间下的所有缓存。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| namespace | string | 缓存命名空间，如 `projects`, `engines` |

## 常用命名空间

| 命名空间 | 描述 |
|----------|------|
| projects | 项目相关缓存 |
| engines | 引擎输出缓存 |
| chapters | 章节内容缓存 |
| characters | 角色状态缓存 |
| user | 用户相关缓存 |

## 响应示例

```json
{
  "success": true,
  "data": {
    "deleted": 15,
    "namespace": "projects"
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def clear_namespace_cache(
    namespace: str,
    user=Depends(get_current_user),
):
    """清空指定命名空间的缓存。"""
    cache = get_cache_service()
    count = await cache.delete_namespace(namespace)
    return ApiResponse(data={"deleted": count, "namespace": namespace})


@router.delete(
    "/{namespace}/{key}",
    response_model=ApiResponse[dict],
    summary="删除指定缓存",
    description="""
删除指定命名空间下的特定缓存键。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| namespace | string | 缓存命名空间 |
| key | string | 缓存键 |

## 响应示例

```json
{
  "success": true,
  "data": {
    "deleted": true,
    "namespace": "projects",
    "key": "proj_123"
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def delete_cache_key(
    namespace: str,
    key: str,
    user=Depends(get_current_user),
):
    """删除指定的缓存键。"""
    cache = get_cache_service()
    deleted = await cache.delete(namespace, key)
    return ApiResponse(data={"deleted": deleted, "namespace": namespace, "key": key})


@router.get(
    "/{namespace}/{key}/exists",
    response_model=ApiResponse[dict],
    summary="检查缓存是否存在",
    description="""
检查指定的缓存键是否存在。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| namespace | string | 缓存命名空间 |
| key | string | 缓存键 |

## 响应示例

```json
{
  "success": true,
  "data": {
    "exists": true,
    "namespace": "projects",
    "key": "proj_123"
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def check_cache_exists(
    namespace: str,
    key: str,
    user=Depends(get_current_user),
):
    """检查缓存是否存在。"""
    cache = get_cache_service()
    exists = await cache.exists(namespace, key)
    return ApiResponse(data={"exists": exists, "namespace": namespace, "key": key})


@router.get(
    "/{namespace}/{key}/ttl",
    response_model=ApiResponse[dict],
    summary="获取缓存剩余时间",
    description="""
获取指定缓存键的剩余过期时间。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| namespace | string | 缓存命名空间 |
| key | string | 缓存键 |

## 响应示例

```json
{
  "success": true,
  "data": {
    "ttl": 234,
    "namespace": "projects",
    "key": "proj_123"
  },
  "requestId": "trace_xyz789"
}
```

## 返回值说明

| TTL 值 | 含义 |
|--------|------|
| > 0 | 剩余秒数 |
| -1 | 永不过期 |
| -2 | 键不存在 |
    """,
)
async def get_cache_ttl(
    namespace: str,
    key: str,
    user=Depends(get_current_user),
):
    """获取缓存剩余时间。"""
    cache = get_cache_service()
    ttl = await cache.ttl(namespace, key)
    return ApiResponse(data={"ttl": ttl, "namespace": namespace, "key": key})
