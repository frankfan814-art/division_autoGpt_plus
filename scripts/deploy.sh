#!/bin/bash
# ========================================
# AI 长篇玄幻小说创作系统 - 部署脚本
# ========================================
# 用途: 自动化部署和更新应用
# 使用: ./scripts/deploy.sh [command]
#
# Commands:
#   init     - 初始化部署（首次部署）
#   start    - 启动所有服务
#   stop     - 停止所有服务
#   restart  - 重启所有服务
#   status   - 查看服务状态
#   logs     - 查看服务日志
#   migrate  - 执行数据库迁移
#   backup   - 备份数据库
#   restore  - 恢复数据库
#   clean    - 清理未使用的资源
#   help     - 显示帮助信息
# ========================================

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_step "检查依赖..."

    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi

    log_info "依赖检查通过"
}

# 初始化环境变量
init_env() {
    log_step "初始化环境变量..."

    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            log_info "从 .env.example 创建 .env 文件"
            cp .env.example .env
            log_warn "请编辑 .env 文件，配置必要的环境变量（如 DASHSCOPE_API_KEY）"
        else
            log_error ".env.example 文件不存在"
            exit 1
        fi
    else
        log_info ".env 文件已存在"
    fi
}

# 初始化部署
init_deploy() {
    log_step "开始初始化部署..."

    check_dependencies
    init_env

    log_step "创建必要的目录..."
    mkdir -p logs
    mkdir -p data/postgres
    mkdir -p data/redis
    mkdir -p data/grafana
    mkdir -p data/prometheus
    mkdir -p nginx/ssl

    log_step "构建镜像..."
    docker compose build

    log_step "启动服务..."
    docker compose up -d postgres redis

    log_step "等待数据库就绪..."
    sleep 10

    log_step "执行数据库迁移..."
    docker compose exec backend alembic upgrade head

    log_step "启动所有服务..."
    docker compose up -d

    log_info "初始化部署完成！"
    log_info "访问 http://localhost:3000 查看前端界面"
    log_info "访问 http://localhost:5555 查看 Flower 监控"
    log_info "访问 http://localhost:3001 查看 Grafana 仪表板"
}

# 启动服务
start_services() {
    log_step "启动服务..."
    docker compose up -d
    log_info "服务已启动"
}

# 停止服务
stop_services() {
    log_step "停止服务..."
    docker compose down
    log_info "服务已停止"
}

# 重启服务
restart_services() {
    log_step "重启服务..."
    docker compose restart
    log_info "服务已重启"
}

# 查看状态
show_status() {
    log_step "服务状态:"
    docker compose ps
}

# 查看日志
show_logs() {
    local service=$1
    if [ -z "$service" ]; then
        docker compose logs -f --tail=100
    else
        docker compose logs -f --tail=100 "$service"
    fi
}

# 执行数据库迁移
run_migrations() {
    log_step "执行数据库迁移..."
    docker compose exec backend alembic upgrade head
    log_info "数据库迁移完成"
}

# 回滚数据库迁移
rollback_migrations() {
    local revision=$1
    if [ -z "$revision" ]; then
        log_error "请指定目标版本号"
        exit 1
    fi
    log_step "回滚数据库迁移到 $revision..."
    docker compose exec backend alembic downgrade "$revision"
    log_info "数据库迁移已回滚"
}

# 创建数据库备份
backup_database() {
    local backup_dir="backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$backup_dir"

    log_step "备份数据库到 $backup_dir..."

    # 备份 PostgreSQL
    docker compose exec -T postgres pg_dump -U postgres novel_ai > "$backup_dir/postgres_backup.sql"

    # 备份 Redis（可选）
    # docker compose exec -T redis redis-cli SAVE
    # docker cp $(docker compose ps -q redis):/data/dump.rdb "$backup_dir/redis_backup.rdb"

    log_info "数据库备份完成: $backup_dir"
}

# 恢复数据库备份
restore_database() {
    local backup_path=$1
    if [ -z "$backup_path" ]; then
        log_error "请指定备份文件路径"
        exit 1
    fi

    if [ ! -f "$backup_path" ]; then
        log_error "备份文件不存在: $backup_path"
        exit 1
    fi

    log_warn "警告: 恢复数据库将覆盖现有数据！"
    read -p "确定要继续吗？ (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        log_info "操作已取消"
        exit 0
    fi

    log_step "恢复数据库从 $backup_path..."
    docker compose exec -T postgres psql -U postgres novel_ai < "$backup_path"
    log_info "数据库恢复完成"
}

# 清理未使用的资源
clean_resources() {
    log_step "清理未使用的 Docker 资源..."

    # 清理停止的容器
    docker container prune -f

    # 清理未使用的镜像
    docker image prune -a -f

    # 清理未使用的卷
    docker volume prune -f

    # 清理未使用的网络
    docker network prune -f

    log_info "清理完成"
}

# 更新部署
update_deploy() {
    log_step "更新部署..."

    log_step "拉取最新代码..."
    git pull

    log_step "重新构建镜像..."
    docker compose build

    log_step "执行数据库迁移..."
    docker compose exec backend alembic upgrade head

    log_step "重启服务..."
    docker compose up -d

    log_info "更新部署完成"
}

# 健康检查
health_check() {
    log_step "执行健康检查..."

    # 检查后端 API
    if curl -f -s http://localhost:8000/health > /dev/null; then
        log_info "后端 API: 正常"
    else
        log_error "后端 API: 异常"
    fi

    # 检查前端
    if curl -f -s http://localhost:3000 > /dev/null; then
        log_info "前端: 正常"
    else
        log_error "前端: 异常"
    fi

    # 检查数据库连接
    if docker compose exec -T postgres pg_isready -U postgres > /dev/null 2>&1; then
        log_info "数据库: 正常"
    else
        log_error "数据库: 异常"
    fi

    # 检查 Redis
    if docker compose exec -T redis redis-cli ping > /dev/null 2>&1; then
        log_info "Redis: 正常"
    else
        log_error "Redis: 异常"
    fi
}

# 显示帮助信息
show_help() {
    cat << EOF
AI 长篇玄幻小说创作系统 - 部署脚本

用法: ./scripts/deploy.sh [command]

命令:
  init              初始化部署（首次部署）
  start             启动所有服务
  stop              停止所有服务
  restart           重启所有服务
  status            查看服务状态
  logs [service]    查看服务日志（可选指定服务名称）
  migrate           执行数据库迁移
  rollback [rev]    回滚数据库迁移到指定版本
  backup            备份数据库
  restore [file]    从备份文件恢复数据库
  clean             清理未使用的 Docker 资源
  update            更新部署（拉取代码、重建、重启）
  health            执行健康检查
  help              显示此帮助信息

示例:
  ./scripts/deploy.sh init           # 首次部署
  ./scripts/deploy.sh start          # 启动服务
  ./scripts/deploy.sh logs backend   # 查看后端日志
  ./scripts/deploy.sh migrate        # 执行数据库迁移
  ./scripts/deploy.sh backup         # 备份数据库

服务端口:
  - 前端: 3000
  - 后端 API: 8000
  - PostgreSQL: 5432
  - Redis: 6379
  - Flower (Celery 监控): 5555
  - Grafana: 3001
  - Prometheus: 9090
  - Redis Commander: 8082

EOF
}

# 主函数
main() {
    local command=$1

    case $command in
        init)
            init_deploy
            ;;
        start)
            start_services
            ;;
        stop)
            stop_services
            ;;
        restart)
            restart_services
            ;;
        status)
            show_status
            ;;
        logs)
            show_logs "$2"
            ;;
        migrate)
            run_migrations
            ;;
        rollback)
            rollback_migrations "$2"
            ;;
        backup)
            backup_database
            ;;
        restore)
            restore_database "$2"
            ;;
        clean)
            clean_resources
            ;;
        update)
            update_deploy
            ;;
        health)
            health_check
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            log_error "未知命令: $command"
            show_help
            exit 1
            ;;
    esac
}

# 执行主函数
main "$@"
