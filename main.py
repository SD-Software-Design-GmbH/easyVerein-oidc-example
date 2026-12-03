import os
import secrets
from html import escape
from urllib.parse import urlencode

import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi import Request
from fastapi.templating import Jinja2Templates
import base64
import hashlib

templates = Jinja2Templates(directory="templates")
app = FastAPI()

client_id = os.getenv("client_id")
client_secret = os.getenv("client_secret")
redirect_uri = "http://localhost:8090/oauth/callback/easyVerein"
authorization_path = "/oauth2/authorize/"
base_uri = "https://easyverein.com"
access_token_path = "/oauth2/token/"
scopes = ['openid', 'myself', "profile"]
state_cookie = "oauth_state"

# Maps the state of a running login to its PKCE code_verifier.
# A real application would keep this in its session store.
pending_logins = {}


@app.get('/oauth/providers')
def get_providers(request: Request):
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    pending_logins[state] = code_verifier
    code_challenge = hashlib.sha256(code_verifier.encode('utf-8')).digest()
    code_challenge = base64.urlsafe_b64encode(code_challenge).decode('utf-8').replace('=', '')

    # get the authorization url
    query = urlencode({
        "response_type": "code",
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": " ".join(scopes),
        "state": state,
    })
    easyVerein_auth_url = f"{base_uri}{authorization_path}?{query}"

    response = templates.TemplateResponse(request, "providers.html",
                                          {"easyVerein_auth_url": easyVerein_auth_url})
    # Binds the login to this browser, so the callback can check that it started here
    response.set_cookie(state_cookie, state, httponly=True, samesite="lax")
    return response


@app.get("/button")
def get_button(request: Request):
    return templates.TemplateResponse(request, "sign_in_with_easyVerein_btn.html")


@app.get('/oauth/callback/easyVerein')
def get_response_from_stack_exchange(request: Request, code: str = "", error: str = "", state: str = ""):
    # Protects against CSRF: the state must match the one we sent to easyVerein for this browser
    expected_state = request.cookies.get(state_cookie, "")
    if not state or not secrets.compare_digest(state, expected_state) or state not in pending_logins:
        return HTMLResponse("<h1>Invalid state</h1>", status_code=400)
    code_verifier = pending_logins.pop(state)

    if error:
        return HTMLResponse(f"""
        <body>
           <h1>Rejected</h1>
           <p>{escape(error)}</p>
        </body>
        
        """)
    resp = requests.post(f"{base_uri}{access_token_path}", data={
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "code_verifier": code_verifier,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code"
    })
    if resp.status_code < 400:
        print(resp.text)
        resp_json = resp.json()
    else:
        return HTMLResponse(escape(resp.content.decode("utf-8")), status_code=resp.status_code)

    access_token = resp_json["access_token"]

    user_response = requests.get(f"{base_uri}/api/latest/member/me", headers={
        "Authorization": f"Bearer {access_token}"
    })

    cd_response = requests.get(f"{base_uri}/api/latest/contact-details/me", headers={
        "Authorization": f"Bearer {access_token}"
    })

    if cd_response.status_code == 200:
        cd_data = cd_response.json()
        print(cd_data)

    user_name = "Unknown :("
    if user_response.status_code == 200:
        user_data = user_response.json()
        # API v3.0 uses snake_case field names
        user_name = user_data.get("email_or_user_name", user_name)

    oidc_user_info_request = requests.get(f"{base_uri}/oauth2/userinfo/", headers={
        "Authorization": f"Bearer {access_token}"
    })

    print("The OIDC id token contains the following content:", oidc_user_info_request.text)

    html_content = f"""
    <html>
        <head>
            <title>Connected to EasyVerein</title>
        </head>
        <body>
            <h3>Success! {escape(user_name)}</h3>
            <p>We've successfully obtained your EasyVerein access token!</p>
            <p>{escape(str(resp_json))}</p>
            <p>Verify ID Token <a href="https://jwt.io/">here</a></p>
            <p>Revoke token: <a href="/oauth/revoke?{escape(urlencode({"access_token": access_token}))}">here</a></p>
        </body>
    </html>
    """
    return HTMLResponse(html_content)


@app.get("/oauth/revoke")
def revoke_token(request: Request, access_token: str):
    response = requests.post(f"{base_uri}/oauth2/revoke_token/",
                             data=f"token={access_token}&client_id={client_id}&client_secret={client_secret}",
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
    print(response)
    if response.status_code == 200:
        return HTMLResponse(
            """
            <p>successful</p>
            <a href="/oauth/providers/">Go back</a>
            """
        )
    else:
        return HTMLResponse("error")
