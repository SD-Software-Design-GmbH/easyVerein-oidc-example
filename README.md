# easyVerein OpenID-Connect-Beispiel

Mitglieder melden sich mit ihrem [easyVerein](https://easyverein.com)-Zugang in deiner Anwendung an. Das Beispiel nutzt Python und [FastAPI](https://fastapi.tiangolo.com) und zeigt jeden Schritt der Anmeldung im Code.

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

1. `/oauth/login` merkt sich `state` und den `code_verifier` für PKCE in der Session und leitet das Mitglied zu easyVerein weiter.
2. easyVerein leitet mit `code` und `state` auf `/oauth/callback/easyVerein` zurück. Das Beispiel prüft `state` und tauscht den Code am Token-Endpunkt gegen ein Access-Token.
3. Mit dem Access-Token liest es die Claims vom Userinfo-Endpunkt und die Mitgliedsnummer aus der REST-API. Für die REST-API ist der Scope `myself` nötig.
4. Die Daten des Mitglieds liegen im Arbeitsspeicher, der Browser bekommt nur ein signiertes Session-Cookie. Eine echte Anwendung speichert die Anmeldung in ihrer Datenbank und ordnet Mitglieder über `sub` zu, nicht über die E-Mail-Adresse.
5. `/oauth/logout` beendet die Sitzung hier und bei easyVerein. easyVerein widerruft dabei auch die Tokens des Mitglieds für die anderen Anwendungen des Vereins.

Das ID-Token aus der Antwort des Token-Endpunkts wertet das Beispiel nicht aus, es holt die Daten direkt bei easyVerein. Nutzt deine Anwendung das ID-Token, prüfe Signatur, `iss`, `aud` und `exp`. Das übernimmt jede OpenID-Connect-Bibliothek.

Alle Endpunkte stehen im [Discovery-Dokument](https://easyverein.com/oauth2/.well-known/openid-configuration). Scopes, Claims und Fehlerfälle beschreibt die [Dokumentation](https://docs.easyverein.com/sso/).

---

[easyVerein](https://easyverein.com) ist ein Produkt der [SD Software-Design GmbH](https://software-design.de) · [MIT-Lizenz](LICENSE)
