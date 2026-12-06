#!/usr/bin/env python3
"""Generate fully synthetic sample logs for TalentHub Recruiters SOC baseline.

All hosts, users and IPs are fictional. IPs use RFC 5737 / RFC 1918 ranges
and .invalid/.example names, so nothing maps to a real person or system.
Seeded for reproducibility.
"""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

random.seed(1337)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "logs")
OUT.mkdir(parents=True, exist_ok=True)

START = datetime(2026, 12, 1, 0, 0, 0)
DAYS = 3

# ---------------------------------------------------------------- auth.log
HOST = "th-bastion01"
STAFF = ["asmith", "bjones", "cpatel", "dlee", "emorgan", "fkhan"]
INTERNAL = ["10.10.5.21", "10.10.5.34", "10.10.6.12", "10.10.6.40", "10.10.7.8"]
VPN_NET = "192.0.2."          # TEST-NET-1, documentation range
SCANNERS = ["198.51.100.23", "198.51.100.77", "203.0.113.9"]  # TEST-NET-2/3
BAD_USERS = ["root", "admin", "test", "oracle", "ubuntu", "postgres", "user"]


def ts(dt):
    return dt.strftime("%b %e %H:%M:%S")


def auth_lines():
    rows = []
    pid = 2000
    for d in range(DAYS):
        day = START + timedelta(days=d)
        weekend = day.weekday() >= 5
        # normal working-hours logins
        for _ in range(random.randint(4, 8) if weekend else random.randint(30, 45)):
            t = day + timedelta(hours=random.choice([7, 8, 8, 9, 9, 10, 11, 13, 14, 15, 16, 17]),
                                minutes=random.randint(0, 59), seconds=random.randint(0, 59))
            u = random.choice(STAFF)
            ip = random.choice(INTERNAL) if random.random() < 0.8 else VPN_NET + str(random.randint(10, 60))
            pid += random.randint(1, 40)
            method = "publickey" if random.random() < 0.85 else "password"
            rows.append((t, f"{ts(t)} {HOST} sshd[{pid}]: Accepted {method} for {u} from {ip} port {random.randint(40000, 60000)} ssh2"))
            if random.random() < 0.9:
                t2 = t + timedelta(hours=random.randint(1, 5), minutes=random.randint(0, 59))
                rows.append((t2, f"{ts(t2)} {HOST} sshd[{pid}]: pam_unix(sshd:session): session closed for user {u}"))
        # occasional typo failures by real staff
        for _ in range(random.randint(2, 5)):
            t = day + timedelta(hours=random.randint(8, 17), minutes=random.randint(0, 59), seconds=random.randint(0, 59))
            u = random.choice(STAFF)
            ip = random.choice(INTERNAL)
            pid += random.randint(1, 40)
            rows.append((t, f"{ts(t)} {HOST} sshd[{pid}]: Failed password for {u} from {ip} port {random.randint(40000, 60000)} ssh2"))
        # internet background noise: low-rate scans on invalid users
        for _ in range(random.randint(6, 14)):
            t = day + timedelta(seconds=random.randint(0, 86399))
            ip = random.choice(SCANNERS)
            u = random.choice(BAD_USERS)
            pid += random.randint(1, 40)
            rows.append((t, f"{ts(t)} {HOST} sshd[{pid}]: Invalid user {u} from {ip} port {random.randint(30000, 65000)}"))
            rows.append((t + timedelta(seconds=1), f"{ts(t + timedelta(seconds=1))} {HOST} sshd[{pid}]: Failed password for invalid user {u} from {ip} port {random.randint(30000, 65000)} ssh2"))
        # sudo activity
        for _ in range(random.randint(3, 8)):
            t = day + timedelta(hours=random.randint(8, 17), minutes=random.randint(0, 59))
            u = random.choice(STAFF[:3])
            cmd = random.choice(["/usr/bin/systemctl status nginx", "/usr/bin/apt update", "/usr/bin/journalctl -u sshd"])
            rows.append((t, f"{ts(t)} {HOST} sudo: {u} : TTY=pts/0 ; PWD=/home/{u} ; USER=root ; COMMAND={cmd}"))
    rows.sort(key=lambda r: r[0])
    return [r[1] for r in rows]


# -------------------------------------------------------------- access.log
WEB_HOST_IPS = ["10.10.5.21", "10.10.6.12"] + [VPN_NET + str(i) for i in range(70, 90)] \
    + ["198.51.100." + str(i) for i in range(100, 140)]
GOOD_PATHS = ["/", "/jobs", "/jobs/search?q=engineer", "/jobs/1042", "/jobs/1077", "/candidates/apply",
              "/login", "/static/app.css", "/static/app.js", "/static/logo.png", "/api/v1/jobs", "/about", "/contact"]
MISSING = ["/jobs/9999", "/favicon.ico", "/old-careers", "/apple-touch-icon.png", "/robots.txt"]
FORBIDDEN = ["/admin", "/admin/login", "/.git/config", "/.env", "/wp-login.php", "/phpmyadmin/"]
UAS = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36",
       "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) Safari/605.1.15",
       "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148",
       "Mozilla/5.0 (X11; Linux x86_64) Firefox/121.0"]
BOT_UA = "Mozilla/5.0 (compatible; ExampleBot/1.0; +https://bot.example/info)"
SCAN_UA = "curl/8.4.0"


def clf(t):
    return t.strftime("%d/%b/%Y:%H:%M:%S +0000")


def web_lines():
    rows = []
    for d in range(DAYS):
        day = START + timedelta(days=d)
        weekend = day.weekday() >= 5
        n = random.randint(250, 350) if weekend else random.randint(700, 900)
        for _ in range(n):
            hour = random.choices(range(24), weights=[1, 1, 1, 1, 1, 2, 3, 6, 9, 10, 10, 9, 8, 9, 10, 10, 9, 8, 6, 5, 4, 3, 2, 1])[0]
            t = day + timedelta(hours=hour, minutes=random.randint(0, 59), seconds=random.randint(0, 59))
            ip = random.choice(WEB_HOST_IPS)
            r = random.random()
            if r < 0.90:
                path, status = random.choice(GOOD_PATHS), random.choices([200, 304], [85, 15])[0]
                if path == "/candidates/apply" and random.random() < 0.5:
                    method = "POST"
                    status = 302
                else:
                    method = "GET"
            elif r < 0.98:
                method, path, status = "GET", random.choice(MISSING), 404
            else:
                method, path, status = "GET", random.choice(["/jobs/1042", "/api/v1/jobs"]), 500
            size = random.randint(300, 48000) if status != 304 else 0
            rows.append((t, f'{ip} - - [{clf(t)}] "{method} {path} HTTP/1.1" {status} {size} "-" "{random.choice(UAS)}"'))
        # a harmless crawler
        for _ in range(random.randint(15, 30)):
            t = day + timedelta(seconds=random.randint(0, 86399))
            rows.append((t, f'198.51.100.200 - - [{clf(t)}] "GET {random.choice(GOOD_PATHS[:5])} HTTP/1.1" 200 {random.randint(2000, 20000)} "-" "{BOT_UA}"'))
        # low-rate probing for sensitive paths -> 403 / 404
        for _ in range(random.randint(8, 18)):
            t = day + timedelta(seconds=random.randint(0, 86399))
            ip = random.choice(SCANNERS)
            p = random.choice(FORBIDDEN)
            st = 403 if p in ("/admin", "/admin/login", "/.git/config", "/.env") else 404
            rows.append((t, f'{ip} - - [{clf(t)}] "GET {p} HTTP/1.1" {st} {random.randint(150, 600)} "-" "{SCAN_UA}"'))
    rows.sort(key=lambda r: r[0])
    return [r[1] for r in rows]


# --------------------------------------------------- Windows event export
WIN_HOST = "TH-WS-014"
WIN_USERS = ["asmith", "bjones", "cpatel", "dlee", "emorgan", "fkhan", "svc_backup"]


def win_rows():
    rows = []
    rid = 100000
    for d in range(DAYS):
        day = START + timedelta(days=d)
        weekend = day.weekday() >= 5
        for u in random.sample(WIN_USERS[:6], 2 if weekend else 6):
            t = day + timedelta(hours=random.randint(7, 9), minutes=random.randint(0, 59), seconds=random.randint(0, 59))
            rid += 1
            rows.append((t, (rid, t, 4624, "Information", "Security", WIN_HOST, u, "LogonType=2", "Successful logon")))
            t2 = t + timedelta(hours=random.randint(8, 9))
            rid += 1
            rows.append((t2, (rid, t2, 4634, "Information", "Security", WIN_HOST, u, "LogonType=2", "Account logoff")))
        # service account batch logon nightly
        t = day + timedelta(hours=2, minutes=0, seconds=random.randint(0, 20))
        rid += 1
        rows.append((t, (rid, t, 4624, "Information", "Security", WIN_HOST, "svc_backup", "LogonType=5", "Successful logon (service)")))
        # a few mistyped passwords
        for _ in range(random.randint(1, 3)):
            t = day + timedelta(hours=random.randint(8, 16), minutes=random.randint(0, 59), seconds=random.randint(0, 59))
            rid += 1
            rows.append((t, (rid, t, 4625, "Audit Failure", "Security", WIN_HOST, random.choice(WIN_USERS[:6]), "LogonType=2", "Failed logon: bad password")))
        # routine system events
        for eid, src, msg in [(7036, "Service Control Manager", "Windows Update service entered running state"),
                              (6013, "EventLog", "System uptime reported")]:
            t = day + timedelta(hours=random.randint(0, 6), minutes=random.randint(0, 59))
            rid += 1
            rows.append((t, (rid, t, eid, "Information", "System", WIN_HOST, "SYSTEM", src, msg)))
        # a patch install
        if d == 1:
            t = day + timedelta(hours=3, minutes=15)
            rid += 1
            rows.append((t, (rid, t, 19, "Information", "System", WIN_HOST, "SYSTEM", "WindowsUpdateClient", "Installation Successful: KB5000000")))
    rows.sort(key=lambda r: r[0])
    return [r[1] for r in rows]


def main():
    (OUT / "auth.log").write_text("\n".join(auth_lines()) + "\n")
    (OUT / "access.log").write_text("\n".join(web_lines()) + "\n")
    import csv
    with open(OUT / "windows_events.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["RecordId", "TimeCreated", "EventId", "Level", "Channel", "Computer", "Account", "Detail", "Message"])
        for r in win_rows():
            rid, t, eid, lvl, ch, comp, acct, detail, msg = r
            w.writerow([rid, t.strftime("%Y-%m-%dT%H:%M:%SZ"), eid, lvl, ch, comp, acct, detail, msg])
    print("wrote", [p.name for p in OUT.iterdir()])


if __name__ == "__main__":
    main()
