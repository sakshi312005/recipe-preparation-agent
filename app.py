"""Zero-dependency web server (runs locally and on IBM Cloud Code Engine).
API:  POST /api/recipes  {ingredients, diet, allergies, max_time, cuisine, servings}
      GET  /api/health   -> generation mode (IBM Granite vs local fallback)
"""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from agent import run_agent, granite_configured

ROOT = Path(__file__).parent
MIME = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        routes = {"/": "templates/index.html",
                  "/static/style.css": "static/style.css",
                  "/static/app.js": "static/app.js"}
        if self.path == "/api/health":
            return self._send(200, json.dumps({
                "status": "ok", "problem_statement": 16,
                "generation_mode": "ibm-granite-watsonx" if granite_configured()
                                   else "local-fallback (set IBM env vars)"}))
        if self.path in routes:
            f = ROOT / routes[self.path]
            return self._send(200, f.read_bytes(), MIME[f.suffix])
        self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/api/recipes":
            return self._send(404, json.dumps({"error": "not found"}))
        try:
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            result = run_agent(
                payload.get("ingredients", []), payload.get("diet", "any"),
                payload.get("allergies", []), payload.get("max_time"),
                payload.get("cuisine", "any"), payload.get("servings", 2))
            self._send(400 if "error" in result else 200, json.dumps(result))
        except Exception as exc:
            self._send(500, json.dumps({"error": str(exc)}))

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    print(f"Recipe Preparation Agent on http://localhost:{port} "
          f"({'IBM Granite' if granite_configured() else 'local fallback'} mode)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
