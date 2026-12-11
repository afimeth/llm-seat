#!/usr/bin/env python3
"""Seed the llm-seat Firefox profile from an existing Firefox profile.

Copies ONLY the cookies and site storage for the hosts listed in HOSTS, so the
seat browser is signed in to those sites and nothing else.
Usage: seed_profile.py <source-profile-dir>
Environment: SEED_HOSTS (comma list), SEAT_DIR (default ~/.local/share/llm-seat).
"""
import os
import shutil
import sqlite3
import sys

HOSTS = tuple(os.environ.get("SEED_HOSTS", "chatgpt.com,openai.com").split(","))
SEAT = os.path.expanduser(os.environ.get("SEAT_DIR", "~/.local/share/llm-seat"))
DST = os.path.join(SEAT, "profile")

USER_JS = """\
user_pref("marionette.port", 2828);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("startup.homepage_welcome_url", "");
user_pref("startup.homepage_welcome_url.additional", "");
user_pref("datareporting.policy.dataSubmissionPolicyBypassNotification", true);
user_pref("datareporting.healthreport.uploadEnabled", false);
user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);
user_pref("browser.sessionstore.resume_from_crash", false);
user_pref("browser.tabs.warnOnClose", false);
user_pref("app.update.auto", false);
user_pref("trailhead.firstrun.didSeeAboutWelcome", true);
"""


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = sys.argv[1].rstrip("/")
    os.makedirs(DST, mode=0o700, exist_ok=True)
    os.chmod(SEAT, 0o700)

    # Consistent snapshot of the live cookie DB, then drop every other host.
    dst_db = os.path.join(DST, "cookies.sqlite")
    # Firefox holds an exclusive lock on the live DB, so copy the files (DB +
    # write-ahead log) and let SQLite replay the log on the copy.
    for ext in ("", "-wal"):
        if os.path.exists(dst_db + ext):
            os.remove(dst_db + ext)
        if os.path.exists(f"{src}/cookies.sqlite{ext}"):
            shutil.copy2(f"{src}/cookies.sqlite{ext}", dst_db + ext)
    d = sqlite3.connect(dst_db)
    keep = " OR ".join("host LIKE ?" for _ in HOSTS)
    d.execute(f"DELETE FROM moz_cookies WHERE NOT ({keep})", [f"%{h}" for h in HOSTS])
    d.commit()
    n = d.execute("SELECT COUNT(*) FROM moz_cookies").fetchone()[0]
    d.execute("VACUUM")
    d.close()
    os.chmod(dst_db, 0o600)

    # Site storage (localStorage / IndexedDB) for the same hosts.
    copied = []
    sdir = os.path.join(src, "storage", "default")
    for name in os.listdir(sdir):
        if any(h in name for h in HOSTS):
            target = os.path.join(DST, "storage", "default", name)
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(os.path.join(sdir, name), target)
            copied.append(name)

    with open(os.path.join(DST, "user.js"), "w") as f:
        f.write(USER_JS)
    print(f"cookies kept: {n}; storage copied: {copied}")


if __name__ == "__main__":
    main()
