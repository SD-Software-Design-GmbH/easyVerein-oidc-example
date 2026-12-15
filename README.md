# easyVerein OpenID-Connect-Beispiel

Mitglieder melden sich mit ihrem [easyVerein](https://easyverein.com)-Zugang in deiner Anwendung an. Das Beispiel nutzt Python, [FastAPI](https://fastapi.tiangolo.com) und [Authlib](https://docs.authlib.org).

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## Anwendung registrieren

Ein Admin des Vereins legt die Anwendung in easyVerein unter [Einstellungen → Integrationen → Identity Provider / SSO](https://easyverein.com/app/settings/identityprovider/) an:

| Feld | Wert |
|---|---|
| Redirect URIs | `http://localhost:8090/oauth/callback/easyVerein` |
| Post-logout redirect URIs | `http://localhost:8090/` |
| Client-Type | `Confidential` |
| OpenID Connect | aktiviert |
| Erlaubte Scopes | `openid`, `profile`, `myself` |

Kopiere das Client Secret vor dem Speichern, easyVerein zeigt es nur einmal an.

## Beispiel starten

Benötigt Python 3.11 oder neuer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export client_id="..."
export client_secret="..."
fastapi dev main.py --port 8090
```

Öffne `http://localhost:8090` in Firefox. Chromium-basierte Browser leiten von easyVerein nur auf Adressen mit `https:` zurück.

Für eine andere Adresse setzt du `base_url`, zum Beispiel `https://login.example.org`, und registrierst die Redirect URIs mit dieser Adresse.

## Ablauf der Anmeldung

1. `/oauth/login` leitet das Mitglied zu easyVerein weiter, mit `state`, `nonce` und PKCE.
2. easyVerein leitet mit einem Code auf `/oauth/callback/easyVerein` zurück. Authlib prüft `state`, tauscht den Code gegen Tokens und prüft das ID-Token: Signatur, Aussteller, Empfänger, Ablaufzeit und `nonce`.
3. Das Beispiel liest mit dem Access-Token die Mitgliedsnummer aus der REST-API. Dafür ist der Scope `myself` nötig.
4. Die Daten des Mitglieds liegen im Arbeitsspeicher, der Browser bekommt nur ein signiertes Session-Cookie. Eine echte Anwendung speichert die Anmeldung in ihrer Datenbank und ordnet Mitglieder über `sub` zu, nicht über die E-Mail-Adresse.
5. `/oauth/logout` beendet die Sitzung hier und bei easyVerein. Das Mitglied wird dabei auch in den anderen Anwendungen des Vereins abgemeldet.

Alle Endpunkte stehen im [Discovery-Dokument](https://easyverein.com/oauth2/.well-known/openid-configuration). Scopes, Claims und Fehlerfälle beschreibt die [Dokumentation](https://docs.easyverein.com/sso/).

---

[easyVerein](https://easyverein.com) ist ein Produkt der [SD Software-Design GmbH](https://software-design.de) · [MIT-Lizenz](LICENSE)
