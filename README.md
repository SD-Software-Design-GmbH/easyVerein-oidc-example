# easyVerein OpenID Connect example

Let members sign in to your application with their [easyVerein](https://easyverein.com) account. This example uses Python, [FastAPI](https://fastapi.tiangolo.com) and [Authlib](https://docs.authlib.org).

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## Register the application

An admin of the club creates the application in easyVerein under [Einstellungen → Integrationen → Identity Provider / SSO](https://easyverein.com/app/settings/identityprovider/):

| Field | Value |
|---|---|
| Redirect URIs | `http://localhost:8090/oauth/callback/easyVerein` |
| Post-logout redirect URIs | `http://localhost:8090/` |
| Client-Type | `Confidential` |
| OpenID Connect | enabled |
| Erlaubte Scopes | `openid`, `profile`, `myself` |

Copy the client secret before you save, easyVerein shows it only once.

## Run the example

You need Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export client_id="..."
export client_secret="..."
fastapi dev main.py --port 8090
```

Open `http://localhost:8090` in Firefox. Chromium-based browsers only return from easyVerein to addresses with `https:`.

To run it under another address, set `base_url`, for example `https://login.example.org`, and register the redirect URIs with that address.

## What happens during the sign-in

1. `/oauth/login` sends the member to easyVerein, with `state`, `nonce` and a PKCE code challenge.
2. easyVerein returns to `/oauth/callback/easyVerein` with a code. Authlib checks the `state`, exchanges the code for tokens and validates the ID token: signature, issuer, audience, expiry and `nonce`.
3. The example reads the membership number from the REST API with the access token. This needs the scope `myself`.
4. The member is kept in memory, the browser only gets a signed session cookie. A real application stores the sign-in in its own database and identifies members by `sub`, not by email address.
5. `/oauth/logout` ends the session here and at easyVerein. This also signs the member out of the club's other applications.

All endpoints come from the [discovery document](https://easyverein.com/oauth2/.well-known/openid-configuration). Scopes, claims and error cases are described in the [documentation](https://docs.easyverein.com/sso/) (German).

---

[easyVerein](https://easyverein.com) is a product of [SD Software-Design GmbH](https://software-design.de) · [MIT License](LICENSE)
