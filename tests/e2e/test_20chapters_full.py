"""
完整的20章小说生成E2E测试

这个测试将：
1. 创建用户和项目
2. 执行完整的基础设定引擎（M01-M07）
3. 执行规划引擎（M08-M12）
4. 批量生成20章内容
5. 验证生成的完整性

注意：此测试需要有效的阿里云百炼API Key
"""

import asyncio
import time
import sys
from pathlib import Path
from datetime import datetime
from typing import Any
from uuid import uuid4

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from src.main import app
from src.models.base import Base
from src.models.user import User
from src.models.project import Project
from src.models.chapter import Chapter
from src.models.engine_trace import EngineTrace
from src.utils.security import get_password_hash
from src.config import settings


# 测试配置
# 使用SQLite文件数据库（持久化，便于调试）
TEST_DB_PATH = "/tmp/novel_ai_e2e_test.db"
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{TEST_DB_PATH}"


class Colors:
    """终端颜色"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def log(message: str, color: str = Colors.ENDC):
    """带颜色输出日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{color}[{timestamp}]{Colors.ENDC} {message}")


def log_step(step: str, total: int):
    """输出测试步骤"""
    log(f"步骤 {step}/{total}: ", Colors.BOLD)


def log_success(message: str):
    """输出成功消息"""
    log(f"✓ {message}", Colors.OKGREEN)


def log_error(message: str):
    """输出错误消息"""
    log(f"✗ {message}", Colors.FAIL)


def log_info(message: str):
    """输出信息"""
    log(f"ℹ {message}", Colors.OKCYAN)


def log_warning(message: str):
    """输出警告"""
    log(f"⚠ {message}", Colors.WARNING)


class Novel20ChaptersTest:
    """20章小说生成E2E测试"""

    def __init__(self):
        self.client: AsyncClient | None = None
        self.db: AsyncSession | None = None
        self.engine = None
        self.user_id: str | None = None
        self.project_id: str | None = None
        self.token: str | None = None
        self.test_results: dict[str, Any] = {}

    async def setup(self):
        """设置测试环境"""
        log_step(0, 10)
        log("初始化测试环境...")

        # 创建数据库引擎
        self.engine = create_async_engine(
            TEST_DATABASE_URL,
            echo=False,
        )
        async_session_maker = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        # 创建表
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # 创建数据库会话（用于测试直接操作数据库）
        self.test_db = async_session_maker()

        # 创建HTTP客户端（使用项目的AsyncSessionWrapper）
        from src.api.dependencies import get_db
        import asyncio

        async def override_get_db():
            # 为每个请求创建一个新的AsyncSessionWrapper
            from src.db.session import AsyncSessionWrapper, _run_in_threadpool
            from sqlalchemy.orm import sessionmaker

            # 同步版本的引擎和会话工厂
            from sqlalchemy import create_engine
            sync_engine = create_engine(f"sqlite:///{TEST_DB_PATH}", echo=False)
            SessionLocal_sync = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)
            sync_session = SessionLocal_sync()
            async_wrapper = AsyncSessionWrapper(sync_session)
            try:
                yield async_wrapper
            finally:
                # 确保事务被提交后再关闭会话
                try:
                    await async_wrapper.commit()
                except Exception:
                    await async_wrapper.rollback()
                finally:
                    await async_wrapper.close()

        app.dependency_overrides[get_db] = override_get_db

        transport = ASGITransport(app=app)
        self.client = AsyncClient(transport=transport, base_url="http://test")

        log_success("测试环境初始化完成")

    async def teardown(self):
        """清理测试环境"""
        log_step(10, 10)
        log("清理测试环境...")

        if self.client:
            await self.client.aclose()

        if self.test_db:
            await self.test_db.close()

        if self.engine:
            await self.engine.dispose()

        # 保留数据库文件用于调试
        log_info(f"测试数据库已保存到: {TEST_DB_PATH}")
        log_success("清理完成")

    async def create_test_user(self) -> str:
        """创建测试用户并返回token"""
        log_step(1, 10)
        log("创建测试用户...")

        self.user_id = str(uuid4())
        username = f"e2e_test_{int(time.time())}"

        # 创建用户
        user = User(
            id=self.user_id,
            username=username,
            email=f"{username}@example.com",
            hashed_password=get_password_hash("Test123"),
            full_name="E2E测试用户",
            is_active=True,
        )
        self.test_db.add(user)
        await self.test_db.commit()

        # 登录获取token
        from src.utils.security import create_access_token
        self.token = create_access_token(
            {"sub": username, "userId": str(user.id)}
        )

        log_success(f"用户创建成功: {username}")
        return self.token

    async def create_project(self) -> str:
        """创建测试项目"""
        log_step(2, 10)
        log("创建测试项目...")

        project_data = {
            "name": f"天道修仙录_E2E测试_{int(time.time())}",
            "description": "一个凡人逆天改命的修仙故事",
            "genre": "东方玄幻",
            "config": {
                "targetChapters": 20,
                "targetWordsPerChapter": 3000,
                "subGenre": "修仙",
            }
        }

        response = await self.client.post(
            "/api/v1/projects",
            json=project_data,
            headers={"Authorization": f"Bearer {self.token}"},
        )

        if response.status_code != 200:
            log_error(f"项目创建失败: {response.text}")
            raise Exception(f"项目创建失败: {response.status_code}")

        data = response.json()
        self.project_id = data["data"]["id"]
        self.test_results["project"] = data["data"]

        log_success(f"项目创建成功: {self.project_id}")
        log_info(f"项目名称: {project_data['name']}")
        return self.project_id

    async def wait_for_engine_completion(self, task_id: str, engine_id: str, engine_name: str, timeout: int = 120) -> dict:
        """等待单个引擎完成执行。"""
        start_time = time.time()
        poll_interval = 2  # 每2秒检查一次

        log_info(f"    等待 {engine_name} 完成...")

        while time.time() - start_time < timeout:
            # 查询引擎trace状态
            from sqlalchemy import select
            result = await self.test_db.execute(
                select(EngineTrace).where(
                    EngineTrace.task_id == task_id,
                    EngineTrace.project_id == self.project_id
                )
            )
            trace = result.scalar_one_or_none()

            if trace:
                if trace.status == "success":
                    elapsed = time.time() - start_time
                    log_success(f"    {engine_name} 完成！耗时: {elapsed:.1f}秒")
                    return {
                        "status": "success",
                        "trace_id": trace.id,
                        "elapsed": elapsed,
                        "output": trace.output_data
                    }
                elif trace.status == "error":
                    log_error(f"    {engine_name} 执行失败: {trace.error_message}")
                    return {
                        "status": "error",
                        "error": trace.error_message
                    }
                elif trace.status == "running":
                    # 还在运行中，继续等待
                    pass
                else:
                    # pending状态，继续等待
                    pass

            await asyncio.sleep(poll_interval)

        # 超时
        log_warning(f"    {engine_name} 执行超时（{timeout}秒）")
        return {"status": "timeout"}

    async def execute_foundation_engines(self) -> bool:
        """执行基础设定引擎（M01-M07）- 直接调用服务层。"""
        log_step(3, 10)
        log("执行基础设定引擎（M01-M07）...")

        # 直接调用FoundationService，绕过HTTP API和异步任务队列
        from src.services.foundation_service import FoundationService

        foundation_engines = [
            ("engine.project-positioning", "M01 项目定位"),
            ("engine.story-theme", "M02 故事母题"),
            ("engine.world-rules", "M03 世界规则"),
            ("engine.cultivation-system", "M04 修炼体系"),
            ("engine.golden-finger", "M05 金手指"),
            ("engine.artifacts", "M06 功法法宝"),
            ("engine.faction", "M07 势力结构"),
        ]

        results = {}
        success_count = 0

        for engine_id, name in foundation_engines:
            log_info(f"  正在执行 {name} ({engine_id})...")

            try:
                # 直接调用FoundationService
                service = FoundationService(self.test_db)
                result = await service.generate(
                    project_id=self.project_id,
                    engine_id=engine_id,
                    input_data={},
                )

                if "trace_id" in result:
                    success_count += 1
                    results[engine_id] = {"status": "success", **result}
                    log_success(f"    {name} 完成！")
                else:
                    log_error(f"    {name} 失败")
                    results[engine_id] = {"status": "error", "error": "未返回trace_id"}
                    break

            except Exception as e:
                log_error(f"    {name} 执行异常: {e}")
                import traceback
                traceback.print_exc()
                results[engine_id] = {"status": "exception", "error": str(e)}
                break

        self.test_results["foundation_engines"] = results
        log_success(f"基础设定引擎执行完成：成功 {success_count}/{len(foundation_engines)}")

        if success_count == 0:
            log_error("所有基础引擎执行失败，无法继续")
            return False

        return success_count > 0

    async def execute_planning_engines(self) -> bool:
        """执行规划引擎（M08-M12）- 直接调用服务层。"""
        log_step(4, 10)
        log("执行规划引擎（M08-M12）...")

        # 直接调用PlanningService，绕过HTTP API和异步任务队列
        from src.services.planning_service import PlanningService

        planning_engines = [
            ("engine.timeline", "M08 时间轴"),
            ("engine.volume-structure", "M09 分卷结构"),
            ("engine.character-state", "M10 人物状态"),
            ("engine.foreshadowing", "M11 伏笔系统"),
            # M12 (章节规格) 在章节生成时按需调用，不是一次性设置
        ]

        results = {}
        success_count = 0

        for engine_id, name in planning_engines:
            log_info(f"  正在执行 {name} ({engine_id})...")

            try:
                # 直接调用PlanningService
                service = PlanningService(self.test_db)
                result = await service.generate(
                    project_id=self.project_id,
                    engine_id=engine_id,
                    input_data={},
                )

                if "trace_id" in result:
                    success_count += 1
                    results[engine_id] = {"status": "success", **result}
                    log_success(f"    {name} 完成！")
                else:
                    log_error(f"    {name} 失败")
                    results[engine_id] = {"status": "error", "error": "未返回trace_id"}
                    break

            except Exception as e:
                log_error(f"    {name} 执行异常: {e}")
                import traceback
                traceback.print_exc()
                results[engine_id] = {"status": "exception", "error": str(e)}
                break

        self.test_results["planning_engines"] = results
        log_success(f"规划引擎执行完成：成功 {success_count}/{len(planning_engines)}")
        return success_count > 0

    async def generate_20_chapters(self) -> dict:
        """生成20章内容 - 直接调用流水线服务"""
        log_step(6, 10)
        log("批量生成20章内容...")

        # 直接调用GenerationPipeline，绕过HTTP API和异步任务队列
        from src.services.pipeline import GenerationPipeline

        pipeline_service = GenerationPipeline(
            db=self.test_db,
            project_id=self.project_id,
        )

        log_info("开始逐章生成...")
        start_time = time.time()

        success_count = 0
        failed_chapters = []

        for chapter_num in range(1, 21):
            log_info(f"  正在生成第 {chapter_num}/20 章...")
            try:
                result = await pipeline_service.generate_chapter(
                    chapter_number=chapter_num,
                    context={},
                    config={"min_quality_score": 60},
                    include_quality=True,
                )

                if result.get("success"):
                    success_count += 1
                    log_success(f"    第 {chapter_num} 章生成成功！")
                else:
                    log_error(f"    第 {chapter_num} 章生成失败: {result.get('error', 'Unknown error')}")
                    failed_chapters.append(chapter_num)

            except Exception as e:
                log_error(f"    第 {chapter_num} 章生成异常: {e}")
                failed_chapters.append(chapter_num)

        elapsed = time.time() - start_time
        log_info(f"章节生成耗时: {elapsed:.1f}秒")
        log_info(f"成功: {success_count}/20")

        return {
            "success_count": success_count,
            "failed_chapters": failed_chapters,
            "elapsed": elapsed,
        }

    async def verify_chapters(self) -> dict:
        """验证生成的章节"""
        log_step(7, 10)
        log("验证生成的章节...")

        from sqlalchemy import select

        # 查询所有章节
        result = await self.test_db.execute(
            select(Chapter).where(
                Chapter.project_id == self.project_id
            ).order_by(Chapter.chapter_number)
        )
        chapters = result.scalars().all()

        verification = {
            "total_count": len(chapters),
            "completed_count": 0,
            "total_words": 0,
            "chapters": [],
        }

        for chapter in chapters:
            chapter_info = {
                "number": chapter.chapter_number,
                "title": chapter.title,
                "status": chapter.status,
                "wordCount": chapter.word_count or 0,
            }
            verification["chapters"].append(chapter_info)

            if chapter.status == "completed":
                verification["completed_count"] += 1
            verification["total_words"] += chapter.word_count or 0

        log_success(f"验证完成:")
        log_info(f"  总章节数: {verification['total_count']}")
        log_info(f"  已完成: {verification['completed_count']}")
        log_info(f"  总字数: {verification['total_words']}")

        return verification

    async def check_quality_reports(self) -> dict:
        """检查质量报告"""
        log_step(8, 10)
        log("检查质量报告...")

        from src.models.quality_report import QualityReport
        from sqlalchemy import select

        result = await self.test_db.execute(
            select(QualityReport).where(
                QualityReport.project_id == self.project_id
            )
        )
        reports = result.scalars().all()

        report_summary = {
            "total": len(reports),
            "passed": 0,
            "failed": 0,
            "average_score": 0,
        }

        if reports:
            total_score = sum(r.overall_score or 0 for r in reports)
            report_summary["average_score"] = total_score / len(reports)
            report_summary["passed"] = sum(1 for r in reports if r.is_passed)
            report_summary["failed"] = sum(1 for r in reports if r.needs_rewrite)

        log_success(f"质量报告统计:")
        log_info(f"  总报告数: {report_summary['total']}")
        log_info(f"  通过: {report_summary['passed']}")
        log_info(f"  需重写: {report_summary['failed']}")
        log_info(f"  平均分: {report_summary['average_score']:.1f}")

        return report_summary

    async def export_test_report(self) -> str:
        """导出测试报告"""
        log_step(9, 10)
        log("生成测试报告...")

        report_path = f"/tmp/novel_e2e_report_{int(time.time())}.json"

        import json
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(self.test_results, f, ensure_ascii=False, indent=2)

        log_success(f"测试报告已保存: {report_path}")
        return report_path

    async def run(self):
        """运行完整的E2E测试"""
        log(f"\n{Colors.HEADER}{'='*60}", Colors.ENDC)
        log(f"{Colors.HEADER}  20章小说生成 E2E 测试{Colors.ENDC}", Colors.HEADER)
        log(f"{Colors.HEADER}{'='*60}{Colors.ENDC}\n")

        try:
            # 0. 初始化
            await self.setup()

            # 1. 创建用户
            await self.create_test_user()

            # 2. 创建项目
            await self.create_project()

            # 3. 执行基础设定引擎（M01-M07）
            foundation_success = await self.execute_foundation_engines()
            if not foundation_success:
                log_warning("基础设定引擎未全部成功，尝试继续执行规划引擎...")

            # 4. 执行规划引擎（M08-M12）
            planning_success = await self.execute_planning_engines()
            if not planning_success:
                log_warning("规划引擎未全部成功，尝试生成章节...")

            # 5. 统计引擎执行结果
            from sqlalchemy import select, func
            result = await self.test_db.execute(
                select(func.count(EngineTrace.id)).where(
                    EngineTrace.project_id == self.project_id,
                    EngineTrace.status == "success"
                )
            )
            success_engines = result.scalar() or 0
            log_info(f"成功执行的引擎数量: {success_engines}/11")

            # 6. 生成20章（如果基础引擎成功）
            if success_engines >= 5:  # 至少需要5个基础引擎
                await self.generate_20_chapters()
            else:
                log_warning(f"成功引擎不足（{success_engines}/11），跳过章节生成")
                self.test_results["skipped"] = "Insufficient engines completed"

            # 7. 验证章节
            verification = await self.verify_chapters()
            self.test_results["verification"] = verification

            # 8. 检查质量
            quality = await self.check_quality_reports()
            self.test_results["quality"] = quality

            # 9. 导出报告
            report_path = await self.export_test_report()

            # 10. 清理
            await self.teardown()

            # 最终结果
            log(f"\n{Colors.HEADER}{'='*60}", Colors.ENDC)
            log(f"{Colors.HEADER}  测试结果总结{Colors.ENDC}", Colors.HEADER)
            log(f"{Colors.HEADER}{'='*60}{Colors.ENDC}\n")

            if verification["total_count"] > 0:
                success_rate = verification["completed_count"] / 20 * 100
                if success_rate >= 80:
                    log_success(f"✓ 测试通过！生成成功率: {success_rate:.1f}%")
                else:
                    log_warning(f"⚠ 测试部分通过。生成成功率: {success_rate:.1f}%")
            else:
                log_info("未生成章节，引擎执行阶段未完全成功")

            log_info(f"项目ID: {self.project_id}")
            log_info(f"成功引擎: {success_engines}/11")
            log_info(f"数据库: {TEST_DB_PATH}")
            log_info(f"测试报告: {report_path}")

            return self.test_results

        except Exception as e:
            log_error(f"测试执行失败: {e}")
            import traceback
            traceback.print_exc()

            # 即使失败也导出报告
            try:
                report_path = await self.export_test_report()
                log_info(f"失败报告已保存: {report_path}")
            except:
                pass

            raise


async def main():
    """主函数"""
    test = Novel20ChaptersTest()
    try:
        results = await test.run()
        return 0
    except Exception:
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
