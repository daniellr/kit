#!/usr/bin/env python3
"""Stats de Claude Code y GitHub que ya están en tu computador, sin el export de claude.ai.

Escribe data/local.json. Solo conteos, fechas y horas: nunca contenido de mensajes.
Si no usas Claude Code o no tienes gh con sesión iniciada, se salta esa parte.

Uso:
  python3 scripts/local_stats.py [--year AAAA] [--no-github] [--gh-user TU_USUARIO]
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

def local_tz():
    """Zona horaria del computador (TZ o /etc/localtime); si no se puede leer, UTC."""
    name = os.environ.get("TZ")
    if not name:
        try:
            name = os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]
        except (OSError, IndexError):
            name = "UTC"
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("UTC")


TZ = local_tz()
GAP = dt.timedelta(minutes=30)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAILER = re.compile(r"co-authored-by:\s*claude", re.I)


def parse_ts(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TZ)
    except (AttributeError, ValueError):
        return None


def is_human(d):
    """Mensaje escrito por la persona: no tool_result, no meta, no notificaciones."""
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
        return False
    origin = d.get("origin")
    return isinstance(origin, dict) and origin.get("kind") == "human"


def streaks(days):
    """Racha más larga de días consecutivos: (largo, desde, hasta)."""
    best = (0, None, None)
    run_start = prev = None
    for d in sorted(days):
        if prev and d - prev == dt.timedelta(days=1):
            pass
        else:
            run_start = d
        prev = d
        n = (d - run_start).days + 1
        if n > best[0]:
            best = (n, run_start, d)
    return best


def cluster(stamps):
    """Agrupa timestamps en bloques de actividad con un corte de 30 minutos sin actividad."""
    out = []
    for ts in sorted(stamps):
        if out and ts - out[-1][1] <= GAP:
            out[-1][1] = ts
        else:
            out.append([ts, ts])
    return out


SCHEDULED = re.compile(r"\s*<scheduled-task\b")


def user_text(d):
    c = (d.get("message") or {}).get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return ""


def claude_code(year):
    base = os.path.expanduser("~/.claude/projects")
    # Solo los archivos de sesión de primer nivel: los subagentes viven en subcarpetas.
    files = glob.glob(os.path.join(base, "*", "*.jsonl"))
    if not files:
        print("  no encontré sesiones de Claude Code en ~/.claude/projects: sigo sin eso", file=sys.stderr)
        return None
    seen = set()
    human = []          # (datetime, sessionId)
    activity = []       # timestamps de cualquier evento de la conversación
    scheduled = set()
    earliest = None
    for f in files:
        with open(f, errors="ignore") as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                ts = parse_ts(d.get("timestamp"))
                if ts is None:
                    continue
                earliest = ts if earliest is None or ts < earliest else earliest
                uid = d.get("uuid")
                if uid:
                    if uid in seen:   # sesiones reanudadas repiten eventos
                        continue
                    seen.add(uid)
                if ts.year != year or d.get("isSidechain"):
                    continue
                sid = d.get("sessionId")
                if d.get("type") == "user" and SCHEDULED.match(user_text(d)):
                    scheduled.add(sid)
                if d.get("type") in ("user", "assistant"):
                    activity.append((ts, sid))
                if is_human(d):
                    human.append((ts, sid))

    # Las tareas programadas no las escribe la persona: sus sesiones salen de todo.
    human = [(ts, sid) for ts, sid in human if sid not in scheduled]
    activity = [ts for ts, sid in activity if sid not in scheduled]
    sessions = {sid for _, sid in human}

    hours = [0] * 24
    per_day = collections.Counter()
    for ts, _ in human:
        hours[ts.hour] += 1
        per_day[ts.date()] += 1

    intervals = cluster(activity)
    total = sum((b - a for a, b in intervals), dt.timedelta())
    blocks = len(intervals)

    n, s_from, s_to = streaks(per_day.keys())
    top_day, top_n = (per_day.most_common(1) or [(None, 0)])[0]
    msgs = len(human)
    late = sum(hours[0:5])
    settings = {}
    try:
        settings = json.load(open(os.path.expanduser("~/.claude/settings.json")))
    except (OSError, ValueError):
        pass
    return {
        "dataFrom": earliest.date().isoformat() if earliest else None,
        "cleanupPeriodDays": settings.get("cleanupPeriodDays"),
        "sessions": len(sessions),
        "scheduledSessionsExcluded": len(scheduled),
        "sessionFiles": len(files),
        "messages": msgs,
        "activeDays": len(per_day),
        "activeDaysList": sorted(d.isoformat() for d in per_day),
        "messagesPerDay": {d.isoformat(): n for d, n in sorted(per_day.items())},
        "hourHistogram": hours,
        "peakHour": max(range(24), key=lambda h: hours[h]) if msgs else None,
        "lateNightShare": round(late / msgs, 3) if msgs else None,
        "hoursEstimated": round(total.total_seconds() / 3600, 1),
        "activityBlocks": blocks,
        "gapMinutes": int(GAP.total_seconds() // 60),
        "streak": {"days": n, "from": s_from and s_from.isoformat(), "to": s_to and s_to.isoformat()},
        "topDay": {"date": top_day and top_day.isoformat(), "messages": top_n},
        "activityIntervals": [[a.isoformat(timespec="seconds"), b.isoformat(timespec="seconds")]
                              for a, b in intervals if b > a],
    }


def gh_api(path):
    for attempt in range(6):
        r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        if "rate limit" in (r.stderr + r.stdout).lower():
            time.sleep(20 * (attempt + 1))
            continue
        raise RuntimeError(r.stderr.strip())
    raise RuntimeError("rate limit de GitHub, intenta de nuevo en unos minutos")


def gh_login():
    """Usuario de gh con sesión iniciada, o None si gh no está o no tiene sesión."""
    try:
        r = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() or None if r.returncode == 0 else None


def months(year):
    for m in range(1, 13):
        a = dt.date(year, m, 1)
        b = dt.date(year + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        yield a.isoformat(), b.isoformat()


def search_all(kind, q):
    """Pagina una búsqueda de GitHub (tope de 1.000 por consulta, por eso se parte por mes)."""
    items, page = [], 1
    while True:
        res = gh_api(f"search/{kind}?q={q}&per_page=100&page={page}")
        items += res.get("items", [])
        if res.get("incomplete_results"):
            print(f"  aviso: resultados incompletos en {q}", file=sys.stderr)
        if len(res.get("items", [])) < 100 or page >= 10:
            return items
        page += 1
        time.sleep(2.2)  # search: 30 req/min


def github(year, user):
    commits = collections.Counter()
    all_commits = collections.Counter()
    prs = collections.Counter()
    seen = set()
    for a, b in months(year):
        for it in search_all("commits", f"author:{user}+committer-date:{a}..{b}"):
            if it["sha"] in seen:
                continue
            seen.add(it["sha"])
            repo = it["repository"]["full_name"]
            all_commits[repo] += 1
            if TRAILER.search(it["commit"]["message"]):   # se lee solo para detectar el trailer
                commits[repo] += 1
        for it in search_all("issues", f"author:{user}+is:pr+is:merged+merged:{a}..{b}"):
            prs[it["repository_url"].split("/repos/")[1]] += 1
        print(f"  {a[:7]}: {sum(commits.values())} commits con Claude, {sum(prs.values())} PRs", file=sys.stderr)
    return {
        "user": user,
        "note": "Búsqueda de GitHub: solo ramas por defecto (los squash merges cuentan como un commit).",
        "commitsWithClaude": sum(commits.values()),
        "commitsTotal": sum(all_commits.values()),
        "prsMerged": sum(prs.values()),
        "byRepo": {
            r: {"commitsWithClaude": commits[r], "commitsTotal": all_commits[r], "prsMerged": prs[r]}
            for r in sorted(set(all_commits) | set(prs), key=lambda r: -(commits[r] + prs[r]))
        },
    }


def main():
    ap = argparse.ArgumentParser(description="Suma tus sesiones de Claude Code y tus commits firmados con Claude. Todo corre en tu computador.")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--gh-user", help="tu usuario de GitHub (por defecto, el de gh con sesión iniciada)")
    ap.add_argument("--no-github", action="store_true", help="no consulta GitHub")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "local.json"))
    args = ap.parse_args()

    out = {"generatedAt": dt.datetime.now(TZ).isoformat(timespec="seconds"),
           "timezone": str(TZ), "year": args.year}
    print("Claude Code…", file=sys.stderr)
    cc = claude_code(args.year)
    if cc:
        out["claudeCode"] = cc
    user = None if args.no_github else (args.gh_user or gh_login())
    if not args.no_github and not user:
        print("  gh no está instalado o no tiene sesión: sigo sin GitHub", file=sys.stderr)
    if not user:
        try:  # conserva el bloque de GitHub de la corrida anterior
            out["github"] = json.load(open(args.out))["github"]
        except (OSError, ValueError, KeyError):
            pass
    else:
        print("GitHub…", file=sys.stderr)
        out["github"] = github(args.year, user)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(f"Listo: {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
