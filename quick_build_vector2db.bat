@echo off
echo 快速构建 vector2db 模块 Docker 镜像...
echo.

:: 检查 Docker
docker info >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker 未运行
    pause
    exit /b 1
)

:: 构建镜像
docker build -t oge-vector-import:latest .

if errorlevel 1 (
    echo ❌ 构建失败
) else (
    echo ✅ 构建成功
    echo.
    echo 运行: docker run -it --rm oge-vector-import:latest
    echo 模块路径: /app/vector2db/
)

pause
