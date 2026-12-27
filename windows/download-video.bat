@echo off
chcp 65001 >nul
title 多平台视频下载工具
set "OUTDIR=%USERPROFILE%\Downloads\视频下载"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

where yt-dlp >nul 2>nul
if errorlevel 1 (
  echo 第一次运行，正在安装下载引擎 yt-dlp，请等几分钟...
  winget install --id yt-dlp.yt-dlp -e --accept-source-agreements --accept-package-agreements
  echo 安装完成。如果下面提示找不到 yt-dlp，关掉窗口重新双击一次。
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo 正在安装 ffmpeg（合并音视频用）...
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
)

echo.
echo 支持 Facebook、YouTube、TikTok、Instagram、X、Bilibili 的公开视频。
echo 只下公开视频，不登录任何账号。视频保存在：%OUTDIR%
echo.

:loop
set "URL="
set /p "URL=粘贴视频链接后回车（直接回车退出）："
if "%URL%"=="" goto end
yt-dlp --no-playlist --max-filesize 100M --match-filter "duration <= 7200" -f "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b" --merge-output-format mp4 -P "%OUTDIR%" "%URL%"
if errorlevel 1 (
  echo.
  echo 下载失败。确认链接是公开视频，私密、群内、付费视频下不了。
) else (
  echo.
  echo 下载完成。
)
echo.
goto loop

:end
start "" "%OUTDIR%"
