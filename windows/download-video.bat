@echo off
title Video Downloader
set "OUTDIR=%USERPROFILE%\Downloads\VideoDownloads"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

where yt-dlp >nul 2>nul
if errorlevel 1 (
  echo First run: installing yt-dlp, please wait a few minutes...
  winget install --id yt-dlp.yt-dlp -e --accept-source-agreements --accept-package-agreements
  where yt-dlp >nul 2>nul
  if errorlevel 1 (
    echo.
    echo Install finished but this window needs a refresh.
    echo Close this window and double-click this file again.
    pause
    exit /b
  )
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo Installing ffmpeg, please wait...
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
)

:loop
echo.
echo ========================================
echo   Video Downloader
echo   Facebook / YouTube / TikTok /
echo   Instagram / X / Bilibili public videos
echo   Public videos only. No login needed.
echo ========================================
echo.
set "URL="
set /p "URL=Paste video link and press Enter (empty = exit): "
if "%URL%"=="" exit /b
echo.
echo Downloading, please wait...
yt-dlp --no-playlist --max-filesize 100M --match-filter "duration <= 7200" -f "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b" --merge-output-format mp4 -P "%OUTDIR%" "%URL%"
echo.
if errorlevel 1 (
  echo Download failed. Check: link is public, size under 100MB,
  echo duration under 2 hours, and your network can open the site.
) else (
  echo Done. Saved to Downloads\VideoDownloads folder.
)
goto loop
