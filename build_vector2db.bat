@echo off
chcp 65001 >nul
echo ========================================
echo vector2db 模块 Docker 镜像构建脚本
echo ========================================
echo.

:: 检查 Docker 是否运行
echo [1/5] 检查 Docker 服务状态...
docker info >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker 服务未运行，请先启动 Docker Desktop
    pause
    exit /b 1
)
echo ✅ Docker 服务运行正常

:: 设置变量
set IMAGE_NAME=oge-vector-import
set IMAGE_TAG=latest
set BUILD_CONTEXT=.

:: 清理旧镜像（可选）
echo.
echo [2/5] 清理旧镜像...
docker rmi %IMAGE_NAME%:%IMAGE_TAG% >nul 2>&1
if errorlevel 1 (
    echo ℹ️  没有找到旧镜像需要清理
) else (
    echo ✅ 旧镜像清理完成
)

:: 构建新镜像
echo.
echo [3/5] 开始构建 Docker 镜像...
echo 📦 镜像名称: %IMAGE_NAME%:%IMAGE_TAG%
echo 📁 构建上下文: %BUILD_CONTEXT% (根目录)
echo 🐳 使用: Dockerfile (针对vector2db模块优化)
echo.
docker build -t %IMAGE_NAME%:%IMAGE_TAG% .

:: 检查构建结果
if errorlevel 1 (
    echo.
    echo ❌ Docker 镜像构建失败！
    echo 请检查错误信息并修复问题
    pause
    exit /b 1
)

echo.
echo [4/5] 验证构建结果...
docker images %IMAGE_NAME%:%IMAGE_TAG%

:: 显示镜像信息
echo.
echo [5/5] 镜像构建完成！
echo.
echo 📋 镜像信息:
docker images %IMAGE_NAME%:%IMAGE_TAG% --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}"
echo.
echo 🚀 运行容器命令:
echo docker run -it --rm %IMAGE_NAME%:%IMAGE_TAG%
echo.
echo 🐳 进入容器命令:
echo docker run -it --rm %IMAGE_NAME%:%IMAGE_TAG% /bin/bash
echo.
echo 📁 模块路径: /app/vector2db/
echo.
echo ========================================
echo 构建完成！vector2db模块已优化
echo ========================================
pause
