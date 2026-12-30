@echo off
title Video Downloader
set "OUTDIR=%USERPROFILE%\Downloads\VideoDownloads"
set "TOOLS=%LOCALAPPDATA%\VideoDownloader"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"
if not exist "%TOOLS%" mkdir "%TOOLS%"

if not exist "%TOOLS%\yt-dlp.exe" (
  echo First run: downloading yt-dlp engine, please wait...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe' -OutFile '%TOOLS%\yt-dlp.exe'"
)
if not exist "%TOOLS%\yt-dlp.exe" (
  echo.
  echo Download of yt-dlp failed. Check your network and try again.
  echo If GitHub cannot be opened on your network, contact the seller.
  pause
  exit /b
)

if not exist "%TOOLS%\ffmpeg.exe" (
  echo Downloading ffmpeg for merging audio and video, please wait...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile '%TOOLS%\ffmpeg.zip'; Expand-Archive -Force '%TOOLS%\ffmpeg.zip' '%TOOLS%\ffmpeg-extract'; $f=Get-ChildItem -Recurse '%TOOLS%\ffmpeg-extract' -Filter ffmpeg.exe | Select-Object -First 1; if ($f) { Copy-Item $f.FullName '%TOOLS%\ffmpeg.exe' }"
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
if exist "%TOOLS%\ffmpeg.exe" (
  "%TOOLS%\yt-dlp.exe" --ffmpeg-location "%TOOLS%" --no-playlist --max-filesize 100M --match-filter "duration <= 7200" -f "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b" --merge-output-format mp4 -P "%OUTDIR%" "%URL%"
) else (
  "%TOOLS%\yt-dlp.exe" --no-playlist --max-filesize 100M --match-filter "duration <= 7200" -f "b[ext=mp4]/b" -P "%OUTDIR%" "%URL%"
)
echo.
if errorlevel 1 (
  echo Download failed. Check: link is public, size under 100MB,
  echo duration under 2 hours, and your network can open the site.
) else (
  echo Done. Saved to Downloads\VideoDownloads folder.
)
goto loop
