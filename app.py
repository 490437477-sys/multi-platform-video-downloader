#!/usr/bin/env python3
"""多平台公开视频下载工具。

只下载公开视频，不登录任何平台，不读取 Cookie。
后端调用 yt-dlp，下载完成后把文件返回给浏览器，并删除服务器临时副本。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_DURATION_SECONDS = 2 * 60 * 60
DOWNLOAD_TIMEOUT_SECONDS = 600
MAX_CONCURRENT_DOWNLOADS = 2

ALLOWED_HOSTS = (
    "facebook.com",
    "fb.watch",
    "youtube.com",
    "youtu.be",
    "tiktok.com",
    "instagram.com",
    "x.com",
    "twitter.com",
    "bilibili.com",
    "b23.tv",
)

_download_slots = threading.BoundedSemaphore(MAX_CONCURRENT_DOWNLOADS)

PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>多平台视频下载工具</title>
<style>
  body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; margin: 0;
         background: #f6f7f9; color: #1c1e21; }
  main { max-width: 680px; margin: 8vh auto; padding: 28px; background: #fff;
         border-radius: 16px; box-shadow: 0 8px 30px rgba(0,0,0,.08); }
  h1 { font-size: 24px; margin: 0 0 8px; }
  p { color: #555; line-height: 1.6; }
  input { width: 100%; box-sizing: border-box; padding: 13px 14px; font-size: 16px;
          border: 1px solid #ccd0d5; border-radius: 10px; }
  button { width: 100%; margin-top: 14px; padding: 13px; font-size: 16px; border: 0;
           border-radius: 10px; background: #1877f2; color: #fff; cursor: pointer; }
  button:disabled { background: #9db9dd; cursor: wait; }
  #status { min-height: 24px; margin-top: 14px; }
  .note { font-size: 13px; color: #777; }
</style>
</head>
<body>
<main>
  <h1>多平台视频下载工具</h1>
  <p>粘贴 Facebook、YouTube、TikTok、Instagram、X、Bilibili 的公开视频链接，
     点下载即可保存到本地。不登录任何账号。</p>
  <input id="url" type="url" placeholder="粘贴公开视频链接" autocomplete="off">
  <button id="go">开始下载</button>
  <p id="status"></p>
  <p class="note">只支持公开视频。私密、群内、好友可见、付费视频下不了。
     单个视频上限 100MB、时长 2 小时。请只下载你有权保存的内容。</p>
</main>
<script>
const input = document.getElementById('url');
const button = document.getElementById('go');
const status = document.getElementById('status');

async function download() {
  const url = input.value.trim();
  if (!url) { status.textContent = '先粘贴视频链接。'; return; }
  button.disabled = true;
  status.textContent = '正在下载，大视频要等一会儿，别关页面……';
  try {
    const resp = await fetch('/api/download', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({url})
    });
    if (!resp.ok) {
      const data = await resp.json().catch(() => ({}));
      throw new Error(data.error || '下载失败，请确认链接是公开视频。');
    }
    const blob = await resp.blob();
    let name = 'video.mp4';
    const disposition = resp.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename\\*=UTF-8''([^;]+)/);
    if (match) name = decodeURIComponent(match[1]);
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    URL.revokeObjectURL(a.href);
    status.textContent = '下载完成，已保存到本地。';
  } catch (err) {
    status.textContent = err.message;
  } finally {
    button.disabled = false;
  }
}
button.addEventListener('click', download);
input.addEventListener('keydown', (e) => { if (e.key === 'Enter') download(); });
</script>
</body>
</html>
"""


def validate_url(url: str) -> str:
    """只接受白名单平台的 http/https 公开链接。"""
    if not isinstance(url, str) or len(url) > 2048:
        raise ValueError("链接不对，请重新粘贴。")
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("链接不对，请粘贴完整的视频链接。")
    host = parsed.hostname.lower().rstrip(".")
    if not any(host == allowed or host.endswith("." + allowed) for allowed in ALLOWED_HOSTS):
        raise ValueError("只支持 Facebook、YouTube、TikTok、Instagram、X、Bilibili 的公开视频链接。")
    return url.strip()


def yt_dlp_command() -> list[str]:
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    return [sys.executable, "-m", "yt_dlp"]


def download_video(url: str, workdir: Path) -> Path:
    """调用 yt-dlp 下载到临时目录，返回文件路径。"""
    template = str(workdir / "%(title).80s-%(id)s.%(ext)s")
    cmd = yt_dlp_command() + [
        "--no-playlist",
        "--no-progress",
        "--restrict-filenames",
        "--socket-timeout", "30",
        "--retries", "2",
        "--max-filesize", "100M",
        "--match-filter", f"duration <= {MAX_DURATION_SECONDS}",
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format", "mp4",
        "-o", template,
        "--print", "after_move:filepath",
        url,
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=DOWNLOAD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("下载超时，视频可能太大了。") from exc
    except FileNotFoundError as exc:
        raise RuntimeError("服务器还没装 yt-dlp，先按 README 安装依赖。") from exc

    if result.returncode != 0:
        tail = (result.stderr or result.stdout or "").strip().splitlines()
        print("yt-dlp failed:", tail[-1] if tail else "unknown error", file=sys.stderr)
        raise RuntimeError("下载失败。确认链接是公开视频，私密、群内、付费视频下不了。")

    printed = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    candidates = [Path(line) for line in printed if Path(line).is_file()]
    if not candidates:
        candidates = [p for p in workdir.iterdir() if p.is_file()]
    if not candidates:
        raise RuntimeError("下载失败，视频可能超过 100MB 或 2 小时上限。")

    path = max(candidates, key=lambda p: p.stat().st_size)
    if path.stat().st_size > MAX_FILE_BYTES:
        raise RuntimeError("视频超过 100MB 上限，下不了。")
    return path


class Handler(BaseHTTPRequestHandler):
    server_version = "VideoDownloader/1.0"

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'",
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path == "/health":
            self._send_json(200, {"ok": True})
            return
        if self.path != "/":
            self._send_json(404, {"error": "页面不存在。"})
            return
        body = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._security_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        if self.path != "/api/download":
            self._send_json(404, {"error": "接口不存在。"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 4096:
            self._send_json(400, {"error": "请求不对。"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            url = validate_url(payload.get("url", ""))
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc) or "链接不对。"})
            return

        if not _download_slots.acquire(blocking=False):
            self._send_json(429, {"error": "现在下载的人有点多，等一会儿再试。"})
            return
        try:
            with tempfile.TemporaryDirectory(prefix="video-download-") as tmp:
                path = download_video(url, Path(tmp))
                size = path.stat().st_size
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(size))
                self.send_header(
                    "Content-Disposition",
                    f"attachment; filename*=UTF-8''{quote(path.name)}",
                )
                self._security_headers()
                self.end_headers()
                with path.open("rb") as fh:
                    shutil.copyfileobj(fh, self.wfile, length=1024 * 256)
            # 临时目录退出即删除，服务器不留副本。
        except (RuntimeError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            _download_slots.release()


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"多平台视频下载工具已启动：http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
