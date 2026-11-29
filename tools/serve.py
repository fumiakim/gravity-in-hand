"""開発用のローカルサーバー（ブラウザにキャッシュさせない・このMacからのみ接続可）
使い方: python3 tools/serve.py [ポート=8803] [公開するフォルダ=このファイルの1つ上]

POST /log で受け取った1行JSONを <公開フォルダ>/logs/play.jsonl に追記する（スイングの調整用記録）。
"""
import functools
import http.server
import os
import sys

MAX_BODY = 64 * 1024


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    log_path = None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        if self.path.split("?")[0] != "/log":
            self.send_error(404)
            return
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            self.send_error(413)
            return
        body = self.rfile.read(n).replace(b"\n", b" ").replace(b"\r", b" ")
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        with open(self.log_path, "ab") as f:
            f.write(body + b"\n")
        self.send_response(204)
        self.end_headers()

    def log_message(self, fmt, *args):
        if self.command == "POST":  # 記録の POST は毎回出すとうるさいので省略
            return
        super().log_message(fmt, *args)


class Server(http.server.ThreadingHTTPServer):
    # 既定の待ち行列（5）だと、ブラウザが JS を同時に 8 本読みに来た時に接続が切られる
    request_queue_size = 64
    daemon_threads = True


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8803
    root = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    NoCacheHandler.log_path = os.path.join(root, "logs", "play.jsonl")
    handler = functools.partial(NoCacheHandler, directory=root)
    with Server(("127.0.0.1", port), handler) as httpd:
        print(f"http://localhost:{port}/ で公開中（{root}）。記録: {NoCacheHandler.log_path}。終了は Ctrl+C", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()
