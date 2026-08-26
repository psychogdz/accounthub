# AccountHub

**A portable, multi-account browser session manager for Windows.**

AccountHub gives every account you use on a website its own isolated, persistent
browser session. Click an account — its browser opens already authenticated.
No signing out and signing back in just to switch accounts.

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Features

- **Isolated sessions** — every account gets its own Chromium profile (cookies,
  localStorage, IndexedDB are fully separated between accounts).
- **Persistent sessions** — log in once; the session survives browser closes,
  app restarts and Windows reboots.
- **Fast switching** — click an account card, its session opens. Multiple
  account browsers can run simultaneously without interference.
- **Portable** — everything lives in one folder. Copy it to another Windows PC
  and run it; no installation, no Python, no dependencies.
- **Account management** — create, rename, reset (wipe session data) and delete
  accounts, with confirmation on destructive actions.
- **Instant search** — filter accounts as you type.
- **Recent accounts** — one-click access to your most recently used sessions.
- **Professional dark UI** — modern, minimal, distraction-free.
- **Bundled browser** — a pinned Chromium build ships with the app; your normal
  Chrome profile is never touched.

## Installation

Download `AccountHub-vX.Y.Z-Windows-x64-Portable.zip` from the
[Releases](../../releases) page, extract it anywhere (e.g. `D:\Tools\AccountHub`)
and double-click **AccountHub.exe**.

Requirements: Windows 10 or 11, 64-bit. Nothing else.

## How accounts work

1. Click **+ Add Account** and name it (e.g. "Work 01").
2. AccountHub creates a fresh, isolated browser profile and opens it.
3. Log in to your website in that window — AccountHub never sees or stores
   your password; the website's own session cookie is saved inside the
   account's private profile.
4. Close the window whenever you like. Next time you click the account, the
   session is still there.

Switching accounts is just clicking a different card. Each open account is a
separate browser process with its own profile directory — accounts can never
share or leak session state to each other.

### Session storage

```
AccountHub/
├── AccountHub.exe     # the application
├── browser/           # bundled Chromium (pinned version)
├── config/            # accounts.json (names + timestamps only) + settings.json
├── sessions/          # one isolated Chromium profile per account
│   ├── account-001/
│   ├── account-002/
│   └── ...
└── logs/              # rotating diagnostic logs
```

- No passwords, tokens or credentials are stored by AccountHub — ever.
- Session data lives **inside the application folder** (portable), not in
  AppData.
- `config/accounts.json` contains only account names and usage timestamps.
- Move the whole folder to migrate all sessions to another PC. (Some sites
  bind sessions to device characteristics and may ask you to log in again on
  the new machine — that's a website-side policy, not data loss.)

## Building from source

Prerequisites: Python 3.10+ (x64) on Windows.

```bash
git clone <repo-url>
cd account-hub
pip install -r requirements-dev.txt
python scripts/setup-browser.py     # downloads the pinned Chromium (~190 MB)
python build.py                    # builds release/AccountHub + the portable ZIP
```

Run the app during development:

```bash
set PYTHONPATH=src
python src/main.py
```

Run the test suite (the browser persistence/isolation tests need the browser
downloaded first):

```bash
python -m pytest
```

The packaged build can verify itself:

```bash
release/AccountHub/AccountHub.exe --selftest
```

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| "The bundled browser could not be found" | Keep the `browser/` folder next to `AccountHub.exe`. |
| "This account's browser is currently running" | Close that account's browser window before resetting or deleting it. |
| A website logged me out | The site invalidated the session server-side. Open the account and log in again. |
| SmartScreen warning on first run | The executable is unsigned; choose "More info" → "Run anyway", or verify the release hash. |
| Reset/Delete failed with "files are still locked" | Wait a few seconds after closing the browser, then retry. |

## Security considerations

- Session profiles contain live authentication cookies, stored **unencrypted**
  (like any normal browser profile). Anyone with access to the folder has
  access to your logged-in sessions — protect the folder accordingly.
- AccountHub performs **no** network communication of its own: no telemetry,
  no analytics, no updates, no cloud sync. The only network traffic is your
  own browsing inside the account browsers.
- Never commit or share your `sessions/` folder.

## Known limitations

- Windows 10/11 x64 only.
- The bundled browser is a pinned Chromium build; it does not auto-update.
- Websites that bind sessions to hardware/device fingerprints may require a
  fresh login when the folder moves to a different PC.
- Session profiles are not encrypted at rest.
- No proxy/fingerprint configuration per account (by design — v1 keeps the
  surface small and reliable).

## License

[MIT](LICENSE)
