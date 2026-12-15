import base64
import hashlib
import os
import secrets
from urllib.parse import urlencode

import requests
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

EASYVEREIN_URL = "https://easyverein.com"
BASE_URL = os.getenv("base_url", "http://localhost:8090").rstrip("/")
REDIRECT_URI = f"{BASE_URL}/oauth/callback/easyVerein"
CLIENT_ID = os.environ["client_id"]
CLIENT_SECRET = os.environ["client_secret"]

app = FastAPI()
app.add_middleware(
    SessionMiddleware,
    secret_key=secrets.token_urlsafe(32),
    https_only=BASE_URL.startswith("https://"),
)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
members = {}


@app.get("/")
def show_home(request: Request):
    member = members.get(request.session.get("login_id"))
    return templates.TemplateResponse(request, "index.html", {"member": member})


@app.get("/oauth/login")
def start_login(request: Request):
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = hashlib.sha256(code_verifier.encode()).digest()
    request.session["login"] = {"state": state, "code_verifier": code_verifier}
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "openid profile myself",
        "state": state,
        "code_challenge": base64.urlsafe_b64encode(code_challenge).decode().rstrip("="),
        "code_challenge_method": "S256",
    }
    return RedirectResponse(f"{EASYVEREIN_URL}/oauth2/authorize/?{urlencode(params)}")


@app.get("/oauth/callback/easyVerein")
def finish_login(request: Request, code: str = "", state: str = "", error: str = ""):
    login = request.session.pop("login", None)
    if error or not login or state != login["state"]:
        return reject_login(request, error or "state does not match")

    form = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "code_verifier": login["code_verifier"],
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    try:
        token_response = requests.post(f"{EASYVEREIN_URL}/oauth2/token/", data=form, timeout=10)
        token_response.raise_for_status()
        access_token = token_response.json()["access_token"]
        claims = get_from_easyverein("/oauth2/userinfo/", access_token)
        member = get_from_easyverein("/api/v3.0/member/me", access_token)
    except requests.RequestException as request_error:
        answer = request_error.response.text[:300] if request_error.response is not None else ""
        return reject_login(request, f"{request_error} {answer}")

    members.pop(request.session.get("login_id"), None)
    login_id = secrets.token_urlsafe(32)
    members[login_id] = {
        "id": claims["sub"],
        "name": claims.get("name"),
        "email": claims.get("email"),
        "groups": claims.get("groups", []),
        "membership_number": member.get("membership_number"),
    }
    request.session["login_id"] = login_id
    return RedirectResponse("/")


@app.post("/oauth/logout")
def log_out(request: Request):
    members.pop(request.session.get("login_id"), None)
    request.session.clear()
    params = {"client_id": CLIENT_ID, "post_logout_redirect_uri": f"{BASE_URL}/"}
    return RedirectResponse(f"{EASYVEREIN_URL}/oauth2/logout/?{urlencode(params)}", status_code=303)


def get_from_easyverein(path, access_token):
    response = requests.get(f"{EASYVEREIN_URL}{path}", headers={"Authorization": f"Bearer {access_token}"}, timeout=10)
    response.raise_for_status()
    return response.json()


def reject_login(request, reason):
    print(f"Login failed: {reason!r}")
    return templates.TemplateResponse(request, "login_failed.html", status_code=400)
