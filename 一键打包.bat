@echo off
chcp 65001 >nul
title Iris Fulcrum 一键打包
cd /d "%~dp0"

echo ============================================================
echo   Iris Fulcrum  —  Windows 离线免安装包  一键打包
echo ============================================================
echo.

rem --- 找 Python（优先 py 启动器，其次 python）---
where py >nul 2>&1
if %errorlevel%==0 (
    set "PY=py -3"
) else (
    where python >nul 2>&1
    if %errorlevel%==0 (
        set "PY=python"
    ) else (
        echo [错误] 没找到 Python。
        echo 请先安装 Python 3.9+：https://www.python.org/downloads/
        echo 安装时勾选 "Add Python to PATH"，装完重新双击本文件。
        pause
        exit /b 1
    )
)

echo 使用 Python: %PY%
echo 开始打包，过程较长（首次约 10-20 分钟），请耐心等待...
echo.

%PY% scripts\build-portable.py %*

echo.
if %errorlevel%==0 (
    echo [成功] 打包完成！产物在 release\ 目录下。
) else (
    echo [失败] 打包中断，请看上面的错误信息。
)
echo.
pause
