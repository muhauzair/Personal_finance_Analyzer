"""Railway entry point for a single-instance classroom demo."""
import os
import secrets
import re
from datetime import timedelta
from flask import Flask, request, session, redirect, abort
from cachetools import TTLCache
import psycopg
from database.connection import connect, parse_pooler
from database.accounts import authenticate, prepare_signup, create_verified
import verification
from database.repository import load, save
from views import ROOT, Page, esc, render
from actions import handle_action

app = Flask(__name__, static_folder="Static", static_url_path="/Static")
app.url_map.redirect_defaults=False
app.config.update(SECRET_KEY=os.environ.get("SESSION_SECRET") or secrets.token_bytes(32), SESSION_COOKIE_SECURE=True,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  MAX_CONTENT_LENGTH=65536, PERMANENT_SESSION_LIFETIME=timedelta(hours=2))
pages = {p.stem for p in (ROOT/"templates").glob("*.html")}
labs = TTLCache(maxsize=64, ttl=1800)


def database():
    try:
        cfg = parse_pooler(os.environ["SUPABASE_POOLER_URI"])
        cfg["password"] = os.environ["SUPABASE_DB_PASSWORD"]
        if not cfg["password"]:
            raise ValueError()
        return cfg
    except (ValueError, KeyError):
        app.logger.error("Verify SUPABASE_POOLER_URI and SUPABASE_DB_PASSWORD in Railway.")
        abort(503)


@app.errorhandler(psycopg.Error)
def db_error(error):
    app.logger.error("Database error %s %s",type(error).__name__,error.sqlstate)
    return "Database unavailable. Check Railway settings and Supabase status.",503


@app.after_request
def protect(response):
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="same-origin"
    if response.mimetype=="text/html":
        response.headers["Cache-Control"]="no-store"
    return response


def forms(html):
    token = session.setdefault("csrf",secrets.token_hex(32))
    return re.sub(r'<form\b[^>]*method="post"[^>]*>',lambda m:m[0]+
                  f'<input type="hidden" name="_csrf" value="{token}">',html,flags=re.I)


def signed_in(uid):
    verification.pending.pop(session.get("pending"),None)
    session.clear()
    session.permanent=True
    session["uid"]=uid
    session["csrf"]=secrets.token_hex(32)
    return redirect("/",303)


@app.get("/logout")
def logout():
    verification.pending.pop(session.get("pending"),None)
    labs.pop(session.get("csrf"),None)
    session.clear()
    return redirect("/signin.html")


@app.route("/",defaults={"page":"dashboard"},methods=["GET","POST"])
@app.route("/<page>.html",methods=["GET","POST"])
def show(page):
    if page not in pages:
        abort(404)
    post = request.method=="POST"
    fields = request.form.to_dict()
    token = session.get("csrf","")
    if post and (not token or not secrets.compare_digest(token.encode(),fields.get("_csrf","").encode())):
        return "Session expired. Reload the page and try again.",403
    if page == "verify":
        challenge = session.get("pending")
        item = verification.pending.get(challenge)
        notice = session.pop("notice","")
        if not item:
            session.pop("pending",None)
            session["signup_error"] = "Verification expired. Please start signup again."
            return redirect("/signup.html",303)
        if post:
            try:
                if fields.get("action") == "resend":
                    session["pending"] = verification.issue(item["account"],token,challenge)
                    session["notice"] = "New code sent. Use the latest email."
                    return redirect("/verify.html",303)
                account = verification.consume(challenge,fields.get("code","").strip())
                with connect(database()) as sql:
                    uid = create_verified(sql,account)
                return signed_in(uid)
            except ValueError as exc:
                notice = str(exc)
                if challenge not in verification.pending:
                    session.pop("pending",None)
                    session["signup_error"] = notice
                    return redirect("/signup.html",303)
        local,domain = item["account"][2].rsplit("@",1)
        html = Page("verify")
        html.content(destination=local[0]+"***@"+domain, notice=notice)
        return forms(html.finish())
    if page in ("signin","signup"):
        html = Page(page).finish()
        if page=="signup" and not post and "signup_error" in session:
            html = html.replace('<form method="post">',f'<p role="alert">{esc(session.pop("signup_error"))}</p><form method="post">')
        if post:
            try:
                if page=="signup":
                    with connect(database()) as sql:
                        account = prepare_signup(sql,fields)
                    challenge = verification.issue(account,token,session.get("pending"))
                    session.pop("uid",None)
                    session["pending"] = challenge
                    return redirect("/verify.html",303)
                with connect(database()) as sql:
                    uid = authenticate(sql,fields)
            except (ValueError,KeyError) as exc:
                return forms(html.replace('<form method="post">',f'<p role="alert">{esc(exc)}</p><form method="post">'))
            return signed_in(uid)
        return forms(html)
    uid=session.get("uid")
    if not uid:
        return redirect("/signin.html",303)
    try:
        with connect(database()) as sql:
            if post:
                sql.execute("SELECT id FROM users WHERE id=%s FOR UPDATE",(uid,))
            db=load(sql,uid)
            if page=="algorithms" and token in labs:
                db.array,db.tree=labs[token]
            if post:
                message,result=handle_action(db,page,fields)
                if page in ("algorithms","graph"):
                    if page=="algorithms":
                        labs[token]=(db.array,db.tree)
                    return forms(render(db,page,message=message,result=result))
                save(sql,db,page)
                if page in ("transaction","activity","history"):
                    labs.pop(token,None)
                session["message"]=message
                return redirect(f"/{page}.html",303)
        return forms(render(db,page,request.args.to_dict(),session.pop("message","")))
    except (ValueError,KeyError,TypeError):
        session["message"]="Check the entered values and try again."
        return redirect(f"/{page}.html",303)

# Also support an existing Railway service with a python app.py override.
if __name__ == "__main__":
    import sys
    port = int(os.environ.get("PORT", "8080"))
    os.execv(sys.executable, [sys.executable, "-m", "gunicorn", "--workers", "1",
                              "--timeout", "120", "--bind", f"0.0.0.0:{port}", "app:app"])
