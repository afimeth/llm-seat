# llm-seat

**Status: proof of concept.**

A private browser "seat" for an LLM agent: a Firefox instance that runs in its own
headless Wayland compositor and is driven over Firefox's Marionette protocol. The
agent can browse, read, click and type on real sites without touching the human's
screen, keyboard focus or main browser profile.

## What it demonstrates

- Running Firefox fully headless inside `labwc` (wlroots headless backend, pixman renderer).
- A dependency-free Marionette client (`seat.py`, standard library only) with a small CLI.
- Seeding a dedicated profile with the cookies and site storage of a chosen list of
  hosts only, so the seat is signed in to those sites and nothing else.

## How it works

1. `start.sh` launches `labwc` with headless outputs; its startup command runs Firefox
   with a separate profile and `--marionette` (port 2828 from the profile's `user.js`).
2. `seat.py` speaks Marionette's length-prefixed JSON protocol on `127.0.0.1:2828`
   and maps CLI verbs to WebDriver commands.
3. `seed_profile.py` copies `cookies.sqlite` (+WAL) from an existing profile, deletes every
   cookie not matching `SEED_HOSTS`, copies matching `storage/default` entries and writes `user.js`.
4. `start-visible.sh` is an optional variant that opens the agent browser as a normal
   window on an existing Wayland session, for watching it work.

## Run it

Requirements: Linux, `labwc`, `firefox`, Python 3.

```sh
cp .env.example .env          # edit values as needed
set -a; . ./.env; set +a

./seed_profile.py ~/.mozilla/firefox/<your-profile>   # optional: sign the seat in to SEED_HOSTS
./start.sh https://example.com

./seat.py url
./seat.py nav https://example.com
./seat.py text h1
./seat.py shot /tmp/page.png
./seat.py type 'input[name=q]' 'hello'
./seat.py key 'input[name=q]' enter

./start.sh stop
```

Run `seed_profile.py` before the first `start.sh`; without it, create the profile directory
and a `user.js` containing `user_pref("marionette.port", 2828);` yourself.

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `SEAT_DIR` | `~/.local/share/llm-seat` | all scripts (profiles, pid and log files) |
| `SEAT_HOST` / `SEAT_PORT` | `127.0.0.1` / `2828` | `seat.py` |
| `SEED_HOSTS` | `chatgpt.com,openai.com` | `seed_profile.py` |
| `SEAT_WAYLAND_DISPLAY` | `wayland-0` | `start-visible.sh` |
| `SEAT_VISIBLE_URL` | `about:blank` | `start-visible.sh` |

Seeded profiles contain live session cookies: keep `SEAT_DIR` private (the script sets it to mode 700)
and never commit it.
