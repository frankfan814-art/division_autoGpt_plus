#!/bin/bash
# 同时启动前后端开发服务
# 使用 Ctrl+C 停止所有服务

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  AI 玄幻小说创作系统 - 开发环境启动${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 检查是否安装了必要的工具
check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}✗ $1 未安装，请先安装 $1${NC}"
        exit 1
    fi
}

# 检查端口是否被占用
check_port() {
    local port=$1
    local name=$2

    if lsof -ti:$port &> /dev/null; then
        return 0  # 端口被占用，服务可能正在运行
    else
        return 1  # 端口未被占用
    fi
}

# 检查 Docker 容器是否运行
check_docker_container() {
    local container_name=$1
    if docker ps --format '{{.Names}}' | grep -q "^${container_name}$"; then
        return 0  # 容器正在运行
    else
        return 1  # 容器未运行
    fi
}

echo -e "${YELLOW}检查环境...${NC}"
check_command python3
check_command pnpm

# 检查后端虚拟环境
if [ ! -d "$PROJECT_ROOT/.venv" ]; then
    echo -e "${RED}✗ 未找到虚拟环境，请先运行: uv venv .venv --python 3.11${NC}"
    exit 1
fi

# 激活虚拟环境
source "$PROJECT_ROOT/.venv/bin/activate"

# 检查前端依赖
if [ ! -d "$PROJECT_ROOT/frontend/node_modules" ]; then
    echo -e "${YELLOW}安装前端依赖...${NC}"
    cd "$PROJECT_ROOT/frontend"
    pnpm install
    cd "$PROJECT_ROOT"
fi

# 检查并启动数据库和 Redis
echo ""
echo -e "${YELLOW}检查数据库和 Redis...${NC}"

POSTGRES_RUNNING=false
REDIS_RUNNING=false

# 检查 Docker 是否可用
if command -v docker &> /dev/null && docker info &> /dev/null; then
    echo -e "${BLUE}检测到 Docker，检查容器状态...${NC}"

    # 检查 PostgreSQL 容器
    if check_docker_container "novel_ai_postgres" || check_docker_container "division_autogpt_plus-postgres-1"; then
        echo -e "${GREEN}✓ PostgreSQL 容器正在运行${NC}"
        POSTGRES_RUNNING=true
    fi

    # 检查 Redis 容器
    if check_docker_container "novel_ai_redis" || check_docker_container "division_autogpt_plus-redis-1"; then
        echo -e "${GREEN}✓ Redis 容器正在运行${NC}"
        REDIS_RUNNING=true
    fi

    # 如果容器未运行，尝试启动
    if [ "$POSTGRES_RUNNING" = false ] || [ "$REDIS_RUNNING" = false ]; then
        echo ""
        echo -e "${YELLOW}启动数据库服务...${NC}"

        if [ -f "$PROJECT_ROOT/docker-compose.yml" ]; then
            cd "$PROJECT_ROOT"

            # 启动 postgres 和 redis
            if [ "$POSTGRES_RUNNING" = false ] && [ "$REDIS_RUNNING" = false ]; then
                docker compose up -d postgres redis
            elif [ "$POSTGRES_RUNNING" = false ]; then
                docker compose up -d postgres
            elif [ "$REDIS_RUNNING" = false ]; then
                docker compose up -d redis
            fi

            # 等待服务启动
            echo -e "${YELLOW}等待数据库启动...${NC}"
            sleep 5

            # 重新检查
            if check_docker_container "novel_ai_postgres" || check_docker_container "division_autogpt_plus-postgres-1" || check_port 5432 "PostgreSQL"; then
                echo -e "${GREEN}✓ PostgreSQL 已启动${NC}"
                POSTGRES_RUNNING=true
            fi

            if check_docker_container "novel_ai_redis" || check_docker_container "division_autogpt_plus-redis-1" || check_port 6379 "Redis"; then
                echo -e "${GREEN}✓ Redis 已启动${NC}"
                REDIS_RUNNING=true
            fi
        else
            echo -e "${YELLOW}未找到 docker-compose.yml，跳过自动启动${NC}"
        fi

        cd "$PROJECT_ROOT"
    fi
fi

# 如果 Docker 检查失败，尝试直接检查端口
if [ "$POSTGRES_RUNNING" = false ]; then
    if check_port 5432 "PostgreSQL"; then
        echo -e "${GREEN}✓ 检测到 PostgreSQL 在端口 5432 运行${NC}"
        POSTGRES_RUNNING=true
    else
        echo -e "${RED}✗ PostgreSQL 未运行${NC}"
        echo -e "${YELLOW}请运行以下命令启动数据库：${NC}"
        echo -e "  ${BLUE}docker compose up -d postgres redis${NC}"
        echo ""
        read -p "是否继续启动（可能会导致后端连接失败）？(y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
fi

if [ "$REDIS_RUNNING" = false ]; then
    if check_port 6379 "Redis"; then
        echo -e "${GREEN}✓ 检测到 Redis 在端口 6379 运行${NC}"
        REDIS_RUNNING=true
    else
        echo -e "${RED}✗ Redis 未运行${NC}"
        echo -e "${YELLOW}请运行以下命令启动：${NC}"
        echo -e "  ${BLUE}docker compose up -d redis${NC}"
        echo ""
        read -p "是否继续启动（可能会导致后端功能异常）？(y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
fi

# 清理函数
cleanup() {
    echo ""
    echo -e "${YELLOW}正在停止所有服务...${NC}"

    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
    fi

    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
    fi

    # 等待进程结束
    wait $BACKEND_PID 2>/dev/null || true
    wait $FRONTEND_PID 2>/dev/null || true

    echo -e "${GREEN}✓ 所有服务已停止${NC}"
    echo -e "${YELLOW}注意: Docker 容器 (PostgreSQL/Redis) 仍在后台运行${NC}"
    echo -e "${YELLOW}如需停止，请运行: docker compose down${NC}"
    exit 0
}

# 捕获退出信号
trap cleanup SIGINT SIGTERM

echo ""
echo -e "${GREEN}✓ 环境检查完成${NC}"
echo ""

# 启动后端服务
echo -e "${BLUE}启动后端服务 (FastAPI)...${NC}"
cd "$PROJECT_ROOT"
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8080 &
BACKEND_PID=$!

# 等待后端启动
sleep 3

# 检查后端是否启动成功
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo -e "${RED}✗ 后端服务启动失败${NC}"
    echo -e "${YELLOW}可能的原因：${NC}"
    echo -e "  1. 数据库未启动或连接失败"
    echo -e "  2. 端口 8000 被占用"
    echo -e "  3. 代码有错误"
    echo ""
    echo -e "${YELLOW}检查命令：${NC}"
    echo -e "  ${BLUE}docker compose ps${NC}    # 检查数据库状态"
    echo -e "  ${BLUE}lsof -ti:8080 | xargs kill -9${NC}  # 清理占用端口"
    exit 1
fi

# 启动前端服务
echo -e "${BLUE}启动前端服务 (Next.js)...${NC}"
cd "$PROJECT_ROOT/frontend"
pnpm dev --port 3030 &
FRONTEND_PID=$!

# 等待前端启动
sleep 3

# 检查前端是否启动成功
if ! kill -0 $FRONTEND_PID 2>/dev/null; then
    echo -e "${RED}✗ 前端服务启动失败${NC}"
    cleanup
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  ✓ 所有服务启动成功！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${BLUE}后端服务:${NC}  http://localhost:8080"
echo -e "${BLUE}前端服务:${NC}  http://localhost:3030"
echo -e "${BLUE}API 文档:${NC}   http://localhost:8080/docs"
echo ""
if [ "$POSTGRES_RUNNING" = true ] || [ "$REDIS_RUNNING" = true ]; then
    echo -e "${GREEN}数据库服务:${NC} Docker 容器运行中"
fi
echo ""
echo -e "${YELLOW}按 Ctrl+C 停止所有服务${NC}"
echo ""

# 等待任一子进程退出（兼容 macOS）
wait $BACKEND_PID 2>/dev/null || true
wait $FRONTEND_PID 2>/dev/null || true
cleanup
