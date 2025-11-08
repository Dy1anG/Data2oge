@echo off
chcp 65001
echo ========================================
echo OGE 矢量数据入库系统 - 快速打包脚本
echo ========================================
echo.

echo 正在清理旧的构建文件...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
echo.

echo 正在使用 PyInstaller 打包 app_complete.py...
pyinstaller --clean app_complete.spec
echo.

echo 检查打包结果...
if exist "dist\OGE矢量数据入库系统_完整版.exe" (
    echo ✅ 打包成功！
    echo 可执行文件位置: dist\OGE矢量数据入库系统_完整版.exe
    echo.
    echo 文件大小:
    dir "dist\OGE矢量数据入库系统_完整版.exe" | find "OGE矢量数据入库系统_完整版.exe"
) else (
    echo ❌ 打包失败！
    echo 请检查错误信息
)

echo.
echo 打包完成！
pause
