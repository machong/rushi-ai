"""Local-only baseline chat. Conversation state stays in the open page."""
import json
from local_memory import profile, context
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1:8765"
URL = "http://" + HOST
SYSTEM = ("你是如是的对话体验版。用简体中文简短自然地回应，尊重对方是否希望听建议。"
          "不要假定对方的经历。没有提供核实过的老师讲解，不自行解经，不编造出处。")


class Chat(BaseHTTPRequestHandler):
    def send_body(self, data, status=200, mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data.encode())

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send_body("", 403)
        if self.path == "/health":
            return self.send_body("rushi-memory-v1")
        if self.path == "/":
            return self.send_body(Path(__file__).with_name("chat.html").read_text(), mime="text/html")
        self.send_body("", 404)

    def do_POST(self):
        if (self.path not in ("/chat", "/memory") or self.headers.get("Host") != HOST or
                self.headers.get("Origin") != URL or self.headers.get_content_type() != "application/json"):
            return self.send_body("", 403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 65536:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError
            key = payload.get("key")
            if self.path == "/memory":
                result = profile(key, payload.get("data"))
                return self.send_body(json.dumps(result), mime="application/json")
            items = payload.get("items")
            if not isinstance(items, list) or not 1 <= len(items) <= 11 or len(items) % 2 == 0:
                raise ValueError
            messages = [dict(role="system", content=SYSTEM + context(profile(key)))]
            for i, item in enumerate(items):
                if not isinstance(item, str) or not item.strip() or len(item) > 3000:
                    raise ValueError
                messages.append(dict(role="assistant" if i % 2 else "user", content=item))
        except (TypeError, ValueError):
            return self.send_body("请刷新页面或缩短对话与记忆内容。", 400)
        try:
            prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                        add_generation_prompt=True, enable_thinking=False)
            answer = generate(model, tokenizer, prompt=prompt, max_tokens=384,
                              sampler=make_sampler(temp=0), verbose=False)
        except Exception:
            return self.send_body("本机推理失败，请重新启动如是。", 500)
        self.send_body(answer.strip())


if __name__ == "__main__":
    try:
        server = HTTPServer(("127.0.0.1", 8765), Chat)
    except OSError:
        with urlopen(URL + "/health", timeout=3) as response:
            if response.read(64) != b"rushi-memory-v1":
                raise RuntimeError("端口已被其他应用占用")
        webbrowser.open(URL)
        sys.exit()
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    config = json.loads((ROOT / "configs/model.json").read_text())
    model, tokenizer = load(str(ROOT / config["local_path"]))
    print("如是基线版", URL, "关闭此窗口或按 Control+C 停止服务。")
    if "--no-open" not in sys.argv:
        webbrowser.open(URL)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
