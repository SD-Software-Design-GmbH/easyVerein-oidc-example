import os
import secrets

import httpx2
from authlib.common.errors import AuthlibBaseError
from authlib.integrations.starlette_client import OAuth
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from joserfc.errors import JoseError
from starlette.middleware.sessions import SessionMiddleware

EASYVEREIN_URL = "https://easyverein.com"
BASE_URL = os.getenv("base_url", "http://localhost:8090").rstrip("/")
CLIENT_ID = os.environ["client_id"]

oauth = OAuth()
oauth.register(
    "easyverein",
    client_id=CLIENT_ID,
    client_secret=os.environ["client_secret"],
    server_metadata_url=f"{EASYVEREIN_URL}/oauth2/.well-known/openid-configuration",
    client_kwargs={"scope": "openid profile myself", "code_challenge_method": "S256"},
)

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
async def start_login(request: Request):
    return await oauth.easyverein.authorize_redirect(request, f"{BASE_URL}/oauth/callback/easyVerein")


@app.get("/oauth/callback/easyVerein")
async def finish_login(request: Request):
    try:
        token = await oauth.easyverein.authorize_access_token(request)
        claims = token["userinfo"]
        response = await oauth.easyverein.get(f"{EASYVEREIN_URL}/api/v3.0/member/me", token=token)
        response.raise_for_status()
    except (AuthlibBaseError, JoseError, httpx2.HTTPError, KeyError) as error:
        print(f"Login failed: {error!r}")
        return templates.TemplateResponse(request, "login_failed.html", status_code=400)

    login_id = secrets.token_urlsafe(32)
    members[login_id] = {
        "id": claims["sub"],
        "name": claims.get("name"),
        "email": claims.get("email"),
        "groups": claims.get("groups", []),
        "membership_number": response.json().get("membership_number"),
    }
    request.session.clear()
    request.session["login_id"] = login_id
    return RedirectResponse("/")


@app.post("/oauth/logout")
async def log_out(request: Request):
    members.pop(request.session.get("login_id"), None)
    request.session.clear()
    response = await oauth.easyverein.logout_redirect(
        request, post_logout_redirect_uri=f"{BASE_URL}/", client_id=CLIENT_ID
    )
    response.status_code = 303
    return response
