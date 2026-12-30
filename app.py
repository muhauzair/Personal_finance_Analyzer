"""Local SmartSpend server. Start with python app.py."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import secrets

from database.connection import connect, initialize, settings
from database.accounts import authenticate
from database.repository import load, save
from actions import handle_action
from views import render, Page, esc, ROOT

PAGES = {p.stem for p in (ROOT / "templates").glob("*.html")}
PUBLIC = {"signin", "signup"}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def redirect(self, page, token=None):
        self.send_response(303)
        if token is not None:
            self.send_header("Set-Cookie", f"session={token}; Path=/; HttpOnly; SameSite=Strict")
        self.send_header("Location", "/" + page + ".html")
        self.end_headers()

    def send_page(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def session_token(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        return cookie["session"].value if "session" in cookie else ""

    def do_GET(self):
        url = urlparse(self.path)
        if url.path.startswith("/Static/"):
            target = Path(self.translate_path(url.path)).resolve()
            if not target.is_relative_to(ROOT / "Static") or not target.is_file():
                return self.send_error(404)
            return super().do_GET()
        token = self.session_token()
        if url.path == "/logout":
            self.server.sessions.pop(token, None)
            return self.redirect("signin", "")
        page = "dashboard" if url.path == "/" else url.path[1:].removesuffix(".html")
        if page not in PAGES:
            return self.send_error(404)
        if page in PUBLIC:
            return self.send_page(Page(page).finish())
        session = self.server.sessions.get(token)
        if not session:
            return self.redirect("signin")
        with connect(self.server.database) as sql:
            db = load(sql, session["uid"])
        if page == "algorithms" and "lab" in session:
            db.array, db.tree = session["lab"]
        params = {k:v[0] for k,v in parse_qs(url.query).items()}
        try:
            html = render(db, page, params, session.pop("message",""))
        except (ValueError, KeyError):
            html = render(db, page, message="Check your filter values.")
        self.send_page(html)

    do_HEAD = do_GET

    def do_POST(self):
        page = urlparse(self.path).path[1:].removesuffix(".html")
        if page not in PAGES:
            return self.send_error(404)
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.send_error(403)
        size = self.headers.get("Content-Length","0")
        if not size.isdecimal() or len(size)>6 or int(size)>65536:
            return self.send_error(413)
        data = self.rfile.read(int(size)).decode(errors="replace")
        fields = {k:v[0] for k,v in parse_qs(data,keep_blank_values=True).items()}
        token = self.session_token()
        if page in PUBLIC:
            try:
                with connect(self.server.database) as sql:
                    uid = authenticate(sql, fields, page=="signup")
            except (ValueError, KeyError) as error:
                html = Page(page).finish()
                return self.send_page(html.replace('<form method="post">',f'<p role="alert">{esc(error)}</p><form method="post">'))
            self.server.sessions.pop(token, None)
            token = secrets.token_urlsafe(32)
            self.server.sessions[token] = {"uid":uid}
            return self.redirect("dashboard", token)

        session = self.server.sessions.get(token)
        if not session:
            return self.redirect("signin")
        try:
            with connect(self.server.database) as sql:
                sql.execute("SELECT id FROM users WHERE id=%s FOR UPDATE", (session["uid"],))
                db = load(sql, session["uid"])
                if page == "algorithms" and "lab" in session:
                    db.array, db.tree = session["lab"]
                message, result = handle_action(db, page, fields)
                if page in ("algorithms", "graph"):
                    if page == "algorithms":
                        session["lab"] = (db.array, db.tree)
                    return self.send_page(render(db,page,message=message,result=result))
                save(sql, db, page)
                if page in ("transaction","history","activity"):
                    session.pop("lab",None)
        except (ValueError,KeyError,TypeError) as error:
            message = "Check your input. " + str(error)
        session["message"] = message
        self.redirect(page)


def create_server(port=8000, path=None):
    if path is None:
        path = settings()
    initialize(path)
    server = ThreadingHTTPServer(("127.0.0.1",port), Handler)
    server.database = path
    server.sessions = {}
    return server


if __name__ == "__main__":
    try:
        import psycopg
    except ImportError:
        raise SystemExit("Install the driver first with python -m pip install -r requirements.txt")
    try:
        config = settings()
        print("Checking the Supabase connection and SmartSpend tables...")
        server = create_server(path=config)
    except ValueError as exc:
        raise SystemExit(str(exc))
    except psycopg.Error as exc:
        from database.diagnostics import diagnose
        raise SystemExit(diagnose(exc, config)) from None
    except OSError as exc:
        raise SystemExit("Could not start the local server. Check if port 8000 is already in use.") from None
    with server:
        print("Open http://127.0.0.1:8000 in your browser. Press Ctrl+C to stop.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
