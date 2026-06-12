from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent
PORT = 8081


class FrontendHandler(SimpleHTTPRequestHandler):
    """Local frontend server that mirrors nginx /static/frontend/ mapping."""

    def translate_path(self, path):
        parsed_path = unquote(urlsplit(path).path)
        if parsed_path.startswith("/static/frontend/"):
            parsed_path = "/static/" + parsed_path[len("/static/frontend/"):]
        target = ROOT / parsed_path.lstrip("/")
        return str(target)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), FrontendHandler)
    print(f"Frontend dev server: http://127.0.0.1:{PORT}/")
    server.serve_forever()
