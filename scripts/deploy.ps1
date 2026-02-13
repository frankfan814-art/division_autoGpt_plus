# ========================================
# AI 长篇玄幻小说创作系统 - 部署脚本 (PowerShell)
# ========================================
# 用途: Windows 环境下的自动化部署和更新应用
# 使用: .\scripts\deploy.ps1 [Command]
#
# Commands:
#   Init     - 初始化部署（首次部署）
#   Start    - 启动所有服务
#   Stop     - 停止所有服务
#   Restart  - 重启所有服务
#   Status   - 查看服务状态
#   Logs     - 查看服务日志
#   Migrate  - 执行数据库迁移
#   Backup   - 备份数据库
#   Clean    - 清理未使用的资源
#   Help     - 显示帮助信息
# ========================================

#Requires -Version 7.0

# 错误时停止
$ErrorActionPreference = "Stop"

# 日志函数
function Log-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Log-Warn {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Log-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Log-Step {
    param([string]$Message)
    Write-Host "[STEP] $Message" -ForegroundColor Cyan
}

# 检查依赖
function Test-Dependencies {
    Log-Step "检查依赖..."

    try {
        $null = Get-Command docker -ErrorAction Stop
        Log-Info "Docker 已安装"
    }
    catch {
        Log-Error "Docker 未安装，请先安装 Docker Desktop"
        exit 1
    }

    try {
        $null = docker compose version
        Log-Info "Docker Compose 可用"
    }
    catch {
        Log-Error "Docker Compose 不可用"
        exit 1
    }

    Log-Info "依赖检查通过"
}

# 初始化环境变量
function Initialize-Env {
    Log-Step "初始化环境变量..."

    if (-not (Test-Path .env)) {
        if (Test-Path .env.example) {
            Log-Info "从 .env.example 创建 .env 文件"
            Copy-Item .env.example .env
            Log-Warn "请编辑 .env 文件，配置必要的环境变量（如 DASHSCOPE_API_KEY）"
        }
        else {
            Log-Error ".env.example 文件不存在"
            exit 1
        }
    }
    else {
        Log-Info ".env 文件已存在"
    }
}

# 初始化部署
function Initialize-Deployment {
    Log-Step "开始初始化部署..."

    Test-Dependencies
    Initialize-Env

    Log-Step "创建必要的目录..."
    $directories = @(
        "logs",
        "data/postgres",
        "data/redis",
        "data/grafana",
        "data/prometheus",
        "nginx/ssl"
    )

    foreach ($dir in $directories) {
        if (-not (Test-Path $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
            Log-Info "创建目录: $dir"
        }
    }

    Log-Step "构建镜像..."
    docker compose build

    Log-Step "启动基础服务..."
    docker compose up -d postgres redis

    Log-Step "等待数据库就绪..."
    Start-Sleep -Seconds 15

    Log-Step "执行数据库迁移..."
    docker compose exec backend alembic upgrade head

    Log-Step "启动所有服务..."
    docker compose up -d

    Log-Info "初始化部署完成！"
    Log-Info "访问 http://localhost:3000 查看前端界面"
    Log-Info "访问 http://localhost:5555 查看 Flower 监控"
    Log-Info "访问 http://localhost:3001 查看 Grafana 仪表板"
}

# 启动服务
function Start-Services {
    Log-Step "启动服务..."
    docker compose up -d
    Log-Info "服务已启动"
}

# 停止服务
function Stop-Services {
    Log-Step "停止服务..."
    docker compose down
    Log-Info "服务已停止"
}

# 重启服务
function Restart-Services {
    Log-Step "重启服务..."
    docker compose restart
    Log-Info "服务已重启"
}

# 查看状态
function Show-Status {
    Log-Step "服务状态:"
    docker compose ps
}

# 查看日志
function Show-Logs {
    param(
        [string]$Service
    )

    if ([string]::IsNullOrEmpty($Service)) {
        docker compose logs -f --tail=100
    }
    else {
        docker compose logs -f --tail=100 $Service
    }
}

# 执行数据库迁移
function Invoke-Migration {
    Log-Step "执行数据库迁移..."
    docker compose exec backend alembic upgrade head
    Log-Info "数据库迁移完成"
}

# 创建数据库备份
function Backup-Database {
    $backupDir = "backups/$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

    Log-Step "备份数据库到 $backupDir..."

    # 备份 PostgreSQL
    docker compose exec -T postgres pg_dump -U postgres novel_ai > "$backupDir/postgres_backup.sql"

    Log-Info "数据库备份完成: $backupDir"
}

# 清理未使用的资源
function Clean-Resources {
    Log-Step "清理未使用的 Docker 资源..."

    # 清理停止的容器
    docker container prune -f

    # 清理未使用的镜像
    docker image prune -a -f

    # 清理未使用的卷
    docker volume prune -f

    # 清理未使用的网络
    docker network prune -f

    Log-Info "清理完成"
}

# 健康检查
function Test-Health {
    Log-Step "执行健康检查..."

    # 检查后端 API
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
        Log-Info "后端 API: 正常"
    }
    catch {
        Log-Error "后端 API: 异常"
    }

    # 检查前端
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 5
        Log-Info "前端: 正常"
    }
    catch {
        Log-Error "前端: 异常"
    }

    # 检查数据库连接
    $dbReady = docker compose exec -T postgres pg_isready -U postgres 2>$null
    if ($LASTEXITCODE -eq 0) {
        Log-Info "数据库: 正常"
    }
    else {
        Log-Error "数据库: 异常"
    }

    # 检查 Redis
    $redisPing = docker compose exec -T redis redis-cli ping 2>$null
    if ($redisPing -eq "PONG") {
        Log-Info "Redis: 正常"
    }
    else {
        Log-Error "Redis: 异常"
    }
}

# 显示帮助信息
function Show-Help {
    @'
AI 长篇玄幻小说创作系统 - 部署脚本 (PowerShell)

用法: .\scripts\deploy.ps1 [Command]

命令:
  Init              初始化部署（首次部署）
  Start             启动所有服务
  Stop              停止所有服务
  Restart           重启所有服务
  Status            查看服务状态
  Logs [Service]    查看服务日志（可选指定服务名称）
  Migrate           执行数据库迁移
  Backup            备份数据库
  Clean             清理未使用的 Docker 资源
  Health            执行健康检查
  Help              显示此帮助信息

示例:
  .\scripts\deploy.ps1 Init           # 首次部署
  .\scripts\deploy.ps1 Start          # 启动服务
  .\scripts\deploy.ps1 Logs backend   # 查看后端日志
  .\scripts\deploy.ps1 Migrate        # 执行数据库迁移
  .\scripts\deploy.ps1 Backup         # 备份数据库

服务端口:
  - 前端: 3000
  - 后端 API: 8000
  - PostgreSQL: 5432
  - Redis: 6379
  - Flower (Celery 监控): 5555
  - Grafana: 3001
  - Prometheus: 9090
  - Redis Commander: 8082

'@
}

# 主函数
function Main {
    param(
        [Parameter(Position = 0)]
        [string]$Command
    )

    switch ($Command) {
        "Init" {
            Initialize-Deployment
        }
        "Start" {
            Start-Services
        }
        "Stop" {
            Stop-Services
        }
        "Restart" {
            Restart-Services
        }
        "Status" {
            Show-Status
        }
        "Logs" {
            $service = $args[0]
            Show-Logs -Service $service
        }
        "Migrate" {
            Invoke-Migration
        }
        "Backup" {
            Backup-Database
        }
        "Clean" {
            Clean-Resources
        }
        "Health" {
            Test-Health
        }
        "Help" {
            Show-Help
        }
        default {
            Log-Error "未知命令: $Command"
            Show-Help
            exit 1
        }
    }
}

# 执行主函数
Main -Command $Command @args
