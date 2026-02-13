"""API v1 路由汇总。"""

from fastapi import APIRouter

from src.api.v1 import (
    projects,
    engines,
    traces,
    chapters,
    characters,
    auth,
    pipeline,
    quality,
    project_positioning,
    story_theme,
    world_rules,
    cultivation_system,
    golden_finger,
    artifacts,
    factions,
    timeline,
    volume_structure,
    character_states,
    foreshadowing,
    chapter_spec,
    overall_outline,
    generation,
    quality_review,
    rag,
    metrics,
    cache,
    tasks,
)

api_v1_router = APIRouter()

# 注册各模块路由
api_v1_router.include_router(auth.router)
api_v1_router.include_router(projects.router)
api_v1_router.include_router(engines.router)
api_v1_router.include_router(traces.router)
api_v1_router.include_router(chapters.router)
api_v1_router.include_router(characters.router)
api_v1_router.include_router(pipeline.router)
api_v1_router.include_router(quality.router)
api_v1_router.include_router(tasks.router)
api_v1_router.include_router(tasks.queue_router)
api_v1_router.include_router(project_positioning.router)
api_v1_router.include_router(story_theme.router)
api_v1_router.include_router(world_rules.router)
api_v1_router.include_router(cultivation_system.router)
api_v1_router.include_router(golden_finger.router)
api_v1_router.include_router(artifacts.router)
api_v1_router.include_router(factions.router)
api_v1_router.include_router(timeline.router)
api_v1_router.include_router(volume_structure.router)
api_v1_router.include_router(character_states.router)
api_v1_router.include_router(foreshadowing.router)
api_v1_router.include_router(chapter_spec.router)
api_v1_router.include_router(overall_outline.router)
api_v1_router.include_router(generation.router)
api_v1_router.include_router(quality_review.router)
api_v1_router.include_router(rag.router)
api_v1_router.include_router(metrics.router)
api_v1_router.include_router(cache.router)
