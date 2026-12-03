#!/usr/bin/env python3
"""Stats del export de claude.ai, unidos con data/local.json.

1. Inspecciona el esquema real del export (archivos, campos y tipos, sin valores)
   y lo escribe en data/export-schema.md (docs/export-schema.md es una copia sin conteos).
2. Calcula todo lo que sale del export y lo une con data/local.json.
3. Escribe:
   - data/export_stats.json  métricas completas (conteos, fechas, horas)
   - data/wrapped.json       el data.json de la plantilla (ver docs/data-schema.md)
   - data/for_review.md      candidatos para elegir a mano (títulos de chats y conteos)
   Con --web copia data/wrapped.json a web/data.json (ignorado por git).

Acepta un zip, una carpeta con JSON/JSONL sueltos o una carpeta con los zips del
export por partes (conversations-000.zip, projects-000.zip, …).

Uso:
  python3 scripts/export_stats.py RUTA [--year AAAA] [--web] [--inspect-only]
                                  [--handle @usuario] [--named "Proyecto A,Proyecto B"]

La slide de paciencia se configura en config/patience.json.
"""
import argparse
import collections
import datetime as dt
import io
import json
import os
import re
import statistics
import sys
import unicodedata
import zipfile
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
PASTED = 2000  # mensajes míos más largos que esto: cuentan como mensaje, no entran a los conteos de texto
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Todas las regex corren sobre texto plegado: minúsculas y sin tildes (ver fold()).
CATCHPHRASES = {
    "weón": r"\b(?:weon|wn)\b",
    "po": r"\b(?:po|poh)\b",
    "cachai": r"\bcachai\b",
    "güey": r"\b(?:guey|wey)\b",
    "boludo": r"\bboludo\b",
    "che": r"\bche\b",
    "parce": r"\bparce\b",
    "tío": r"\btio\b",
    "bro": r"\bbro\b",
}
MANNERS = {
    "gracias": r"\bgracias\b",
    "porFavor": r"\bpor ?favor\b|\bporfa\b|\bporfis?\b|\bpls\b|\bplis\b|\bplz\b",
    "perdon": r"\bperdon\b",
}
SELF_QUESTION = r"que piensas de mi|como me describirias|que sabes de mi|como soy\b"
BRANDING = r"branding|identidad|\blogo|paleta|naming|\bmarca\b|tipograf"
PROJECT_HINT = r"\bapp\b|landing|proyecto|mvp|prd|spec|onboarding|pitch|deck|lanzamiento|\bweb\b|sitio"
WORK_WORDS = (r"\b(apps?|aplicacion|codigo|script|repo|deploy|error|bug|sql|api|prd|spec|landing|figma|swift|python|excel|deck|mail|correo|"
              r"contrato|factura|informe|reporte|branding|logos?|copy|prompts?|linear|"
              r"dashboard|claude|notion|slack|gmail|apple|developer|terminal|tokens?|bigquery|monetizacion|suscripcion\w*|"
              r"proyectos?|design|nichos?|integraciones|metricas|automatizar|ios|xcode|github|mcp|skills?|workflow|estrategia|"
              r"marketing|ventas|clientes?|negocio|startup|saas|pricing|kpi|crm|seo|ads|campana|contenido|reel|guion)\b")
NAME = re.compile(r"(?<![.!?¿¡:\n]\s)(?<!^)\b([A-ZÁÉÍÓÚÑ][a-záéíóúñü]{2,})\b")
NOT_NAMES = set("""
Claude Anthropic Chile Santiago Argentina México Perú Colombia España Brasil Valparaíso Viña
Google Apple Instagram TikTok YouTube Meta Facebook WhatsApp Figma Notion Slack Linear GitHub Github
Shopify Railway Python Swift SwiftUI React Node Postgres Cloudflare Vercel Stripe Amplitude PostHog
Lunes Martes Miércoles Jueves Viernes Sábado Domingo Enero Febrero Marzo Abril Mayo Junio Julio
Agosto Septiembre Octubre Noviembre Diciembre Hola Gracias Porfa Ok Okay Dale Bueno Ya Sí Este Esta
Eso Esto Ese Esa Los Las Del Por Para Con Que Qué Como Cómo Cuando Pero Tienes Puedes Haz Mira
The And For With You This That What How Can Reel Reels Wrapped Code Opus Sonnet Haiku
Spec Kit Design Studio Store
Xcode Gmail Drive Sheets Docs Chrome Safari Mac MacBook iPhone iPad iOS Android Windows Railway Supabase
Users Workspace Dev Run Phase Fase Workflow Admin Ops Producto Diseño Filosofía App Apps Ok
Jan Feb Mar Apr Jun Jul Aug Sep Sept Oct Nov Dec Ene Abr Ago Dic Spanish English Cmd Homebrew Tailwind
Lisboa Londres Madrid Buenos Aires Lima Bogotá Miami Nueva York París Roma Berlín Tokio
TestFlight Canva Mercado Libre Webpay Flow Kingfisher StoreKit Spotify
""".split())


# ---------- lectura ----------

def _parse(name, raw, files):
    text = raw.decode("utf-8", errors="replace")
    if name.endswith(".jsonl"):
        files[name] = [json.loads(l) for l in text.splitlines() if l.strip()]
    else:
        files[name] = json.loads(text)


def _read_zip(data, prefix, files):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if n.startswith("__MACOSX") or n.endswith("/"):
                continue
            full = f"{prefix}/{n}"
            if n.endswith(".zip"):
                _read_zip(z.read(n), full, files)
            elif n.endswith((".json", ".jsonl")):
                _parse(full, z.read(n), files)


def load_export(path):
    """Devuelve {ruta: objeto_json}. Lee los zips en memoria, sin descomprimir a disco."""
    files = {}
    if os.path.isdir(path):
        for dirpath, _, names in os.walk(path):
            for n in sorted(names):
                full = os.path.join(dirpath, n)
                rel = os.path.relpath(full, path)
                if n.endswith((".json", ".jsonl")):
                    with open(full, "rb") as fh:
                        _parse(rel, fh.read(), files)
                elif n.endswith(".zip"):
                    with open(full, "rb") as fh:
                        _read_zip(fh.read(), rel, files)
    elif zipfile.is_zipfile(path):
        with open(path, "rb") as fh:
            _read_zip(fh.read(), os.path.basename(path), files)
    else:
        sys.exit(f"No encuentro un zip ni una carpeta en {path}")
    return files


# Campos cuyo interior depende de cada herramienta o integración: sus claves pueden ser
# datos de la persona, así que solo se anota el tipo y no se entra.
OPAQUE = {"input", "structured_content", "meta", "context", "display_content", "approval_options",
          "citations", "attachments", "files", "settings", "docs", "prompt_template", "content.content"}


def shape(obj, path="$", acc=None, depth=0):
    """Recorre la estructura y anota ruta -> tipos y cantidad. Nunca guarda valores."""
    acc = acc if acc is not None else collections.OrderedDict()
    e = acc.setdefault(path, {"types": set(), "n": 0})
    e["types"].add(type(obj).__name__)
    e["n"] += 1
    if depth > 8 or path.rsplit(".", 1)[-1].rstrip("[]") in OPAQUE or path.endswith("content[].content"):
        return acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            # claves que son ids (uuid) se colapsan para no listar miles de rutas
            key = "<id>" if re.fullmatch(r"[0-9a-f-]{32,36}", str(k)) else k
            shape(v, f"{path}.{key}", acc, depth + 1)
    elif isinstance(obj, list):
        for v in obj[:5000]:
            shape(v, f"{path}[]", acc, depth + 1)
    return acc


def write_schema_doc(files, out, manifest=None):
    lines = ["# Esquema del export de claude.ai", "",
             "Generado por `scripts/export_stats.py` desde un export real. Solo nombres de",
             "archivos y campos, tipos y cuántas veces aparecen: ningún valor ni contenido.", ""]
    if manifest:
        lines += ["## Cómo llega", "",
                  "El export llega como un `manifest-….json` con links de descarga que vencen en 24 horas",
                  "(y pueden dejar de funcionar después del primer uso). Cada link baja un zip por categoría:", ""]
        lines += [f"- `{c}`" for c in manifest] + [""]
    # agrupa archivos con el mismo patrón (p. ej. una conversación por archivo)
    groups = collections.OrderedDict()
    for name in sorted(files):
        pat = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "<uuid>", name)
        pat = re.sub(r"\d{3,}", "<n>", pat)
        groups.setdefault(pat, []).append(name)
    for pat, names in groups.items():
        acc = collections.OrderedDict()
        for n in names:
            shape(files[n], "$", acc)
        title = f"`{pat}`" + (f" ({len(names)} archivos)" if len(names) > 1 else "")
        lines += [f"## {title}", "", "| Ruta | Tipos | Veces |", "|---|---|---|"]
        for p, e in acc.items():
            lines.append(f"| `{p}` | {', '.join(sorted(e['types']))} | {e['n']} |")
        lines.append("")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        fh.write("\n".join(lines))


# ---------- normalización ----------

def first(d, *keys):
    for k in keys:
        if isinstance(d, dict) and d.get(k) not in (None, ""):
            return d[k]
    return None


def parse_ts(s):
    if not s:
        return None
    try:
        if isinstance(s, (int, float)):
            return dt.datetime.fromtimestamp(s, dt.timezone.utc).astimezone(TZ)
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(TZ)
    except (ValueError, OSError):
        return None


def msg_text(m):
    """Solo el texto escrito en el mensaje: bloques de tipo text. Los adjuntos van aparte y no entran."""
    parts = [b.get("text") or "" for b in (m.get("content") or [])
             if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(parts) if parts else (first(m, "text") or "")


def is_conv(o):
    return isinstance(o, dict) and isinstance(first(o, "chat_messages", "messages"), list)


def iter_convs(files):
    for name, obj in files.items():
        if is_conv(obj):
            yield obj
        elif isinstance(obj, list):
            for o in obj:
                if is_conv(o):
                    yield o
        elif isinstance(obj, dict):
            for v in obj.values():
                if isinstance(v, list) and v and is_conv(v[0]):
                    yield from (o for o in v if is_conv(o))


def iter_projects(files):
    for name, obj in files.items():
        if "project" not in os.path.basename(name).lower() and "project" not in name.lower():
            continue
        items = obj if isinstance(obj, list) else [obj]
        for p in items:
            if isinstance(p, dict) and first(p, "name") and not is_conv(p):
                yield p


def normalize(files):
    convs, seen = [], set()
    for c in iter_convs(files):
        cid = first(c, "uuid", "id")
        if cid in seen:
            continue
        seen.add(cid)
        msgs = []
        for m in first(c, "chat_messages", "messages") or []:
            sender = first(m, "sender", "role")
            msgs.append({
                "me": sender in ("human", "user"),
                "ts": parse_ts(first(m, "created_at", "create_time")),
                "text": msg_text(m),
            })
        convs.append({
            "id": cid,
            "title": first(c, "name", "title") or "(sin título)",
            "created": parse_ts(first(c, "created_at", "create_time")),
            "project": first(c, "project_uuid", "project_id") or first(c["project"] if isinstance(c.get("project"), dict) else {}, "uuid", "id"),
            "model": first(c, "model"),
            "msgs": msgs,
        })
    projects, pseen = [], set()
    for p in iter_projects(files):
        pid = first(p, "uuid", "id")
        if pid in pseen:
            continue
        pseen.add(pid)
        projects.append({"id": pid, "name": first(p, "name"), "created": parse_ts(first(p, "created_at"))})
    return convs, projects


# ---------- automatizaciones ----------

def norm(t):
    return " ".join((t or "").split()).strip().lower()


def drop_automated(convs, min_chats=3, min_len=150):
    """Saca lo que no escribió la persona.
    - Chats automáticos: su primer mensaje es <scheduled-task …> o un prompt largo idéntico
      al primer mensaje de otros min_chats-1 chats (tareas programadas).
    - Plantillas: mensajes largos idénticos que se repiten en min_chats chats o más; salen
      ellos y la respuesta que viene justo después.
    """
    def first_me(c):
        return next((m for m in c["msgs"] if m["me"]), None)
    firsts = collections.Counter()
    for c in convs:
        m = first_me(c)
        if m and len(norm(m["text"])) > min_len:
            firsts[norm(m["text"])] += 1
    auto_ids, kept = set(), []
    for c in convs:
        m = first_me(c)
        t = norm(m["text"]) if m else ""
        if t.startswith("<scheduled-task") or (len(t) > min_len and firsts[t] >= min_chats):
            auto_ids.add(c["id"])
        else:
            kept.append(c)
    in_chats = collections.defaultdict(set)
    for c in kept:
        for m in c["msgs"]:
            if m["me"] and len(norm(m["text"])) > min_len:
                in_chats[norm(m["text"])].add(c["id"])
    templates = {t for t, ids in in_chats.items() if len(ids) >= min_chats}
    dropped, out = 0, []
    for c in kept:
        msgs, skip_reply = [], False
        for m in c["msgs"]:
            if m["me"] and norm(m["text"]) in templates:
                dropped += 1
                skip_reply = True
                continue
            if skip_reply and not m["me"]:
                skip_reply = False
                continue
            skip_reply = False
            msgs.append(m)
        out.append({**c, "msgs": msgs})
    return out, {"automatedChats": len(auto_ids), "templateMessages": dropped,
                 "templates": len(templates)}


# ---------- muletillas ----------

def rank_phrases(texts, cfg, extra_exclude=()):
    """Muletillas informales del diccionario. Devuelve (top, top15, conteos)."""
    counts = collections.Counter()
    alts = {k: "|".join(re.escape(fold(v)) for v in sorted(vs, key=len, reverse=True))
            for k, vs in cfg["informal"].items()}
    positional = set(cfg.get("positional", []))
    for t in texts:
        f = fold(t).strip()
        for k, alt in alts.items():
            if k in positional:  # palabra normal: solo al inicio de frase, sola o seguida de coma
                rx = rf"(?:^|[.!?;:\n¿¡]\s*)(?:{alt})\b|\b(?:{alt})\s*,|\b(?:{alt})\s*$"
            else:
                rx = rf"(?<![\w])(?:{alt})(?![\w])"
            counts[k] += len(re.findall(rx, f))
        if cfg.get("laugh"):
            counts[cfg["laugh"]] += len([w for w in re.findall(r"\b[ja]{4,}\b", f) if "ja" in w and w.count("j") >= 2])
    ranked = [(k, n) for k, n in counts.most_common() if n > 0]
    top15 = [{"text": k, "count": n} for k, n in ranked[:15]]
    top = top15[:5]
    if len(top) >= 4 and min(x["count"] for x in top[3:]) < cfg["minUses"]:
        top = top[:3]
    return top, top15, dict(counts)


# ---------- texto ----------

def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def clean(s):
    """Texto escrito por mí: sin bloques de código, código en línea ni citas."""
    s = re.sub(r"```.*?(```|\Z)", " ", s, flags=re.S)
    s = re.sub(r"`[^`\n]*`", " ", s)
    s = "\n".join(l for l in s.splitlines() if not l.lstrip().startswith(">"))
    return s


def english_words():
    """Palabras comunes en inglés (en minúscula en el diccionario del sistema), para sacar ruido de logs pegados."""
    try:
        with open("/usr/share/dict/words") as fh:
            return {fold(w.strip()) for w in fh if w.strip() and w[0].islower()} | {
                "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec"}
    except OSError:
        return set()


def count(rx, text):
    return len(re.findall(rx, text))


def keyword_rx(kw):
    """Palabra clave de config/patience.json → regex sobre texto plegado. 'emoji*' acepta lo que sigue."""
    k = fold(kw.strip())
    if k.endswith("*"):
        return rf"\b{re.escape(k[:-1])}"
    return rf"\b{re.escape(k)}\b"


# ---------- métricas ----------

def cluster(stamps):
    out = []
    for ts in sorted(stamps):
        if out and ts - out[-1][1] <= GAP:
            out[-1][1] = ts
        else:
            out.append([ts, ts])
    return out


def union(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def longest_streak(days):
    best, start, prev = (0, None, None), None, None
    for d in sorted(days):
        start = start if prev and d - prev == dt.timedelta(days=1) else d
        prev = d
        n = (d - start).days + 1
        if n > best[0]:
            best = (n, start, d)
    return best


def snippet(text, rx, width=70):
    f = fold(text)
    m = re.search(rx, f)
    if not m:
        return None
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    s = " ".join(text[a:b].split())
    return ("…" if a else "") + s + ("…" if b < len(text) else "")


def compute(convs, projects, year, local, cfg, patience_cfg, phrase_cfg=None, extra_exclude=()):
    nulls = []
    start = dt.datetime(year, 1, 1, tzinfo=TZ)
    now = dt.datetime.now(TZ)
    end = min(now, dt.datetime(year + 1, 1, 1, tzinfo=TZ))
    in_range = lambda ts: ts is not None and start <= ts < end

    no_ts = sum(1 for c in convs for m in c["msgs"] if m["ts"] is None)
    if no_ts:
        nulls.append(f"{no_ts} mensajes sin fecha: quedaron fuera")

    in_year = []
    for c in convs:
        ms = [m for m in c["msgs"] if in_range(m["ts"])]
        if ms:
            in_year.append({**c, "msgs": ms, "first": min(m["ts"] for m in ms)})
    in_year.sort(key=lambda c: c["first"])

    mine = [m for c in in_year for m in c["msgs"] if m["me"]]
    theirs = [m for c in in_year for m in c["msgs"] if not m["me"]]
    typed = [m for m in mine if len(m["text"]) <= PASTED]
    pasted = len(mine) - len(typed)
    typed_clean = [clean(m["text"]) for m in typed]
    my_fold = "\n".join(fold(t) for t in typed_clean)
    their_fold = "\n".join(fold(clean(m["text"])) for m in theirs)

    # tiempo, horas, días: chats + Claude Code
    stamps = [m["ts"] for c in in_year for m in c["msgs"]]
    intervals = [(a, b) for a, b in cluster(stamps) if b > a]
    hours_chats = sum((b - a).total_seconds() for a, b in intervals) / 3600
    hist = [0] * 24
    per_day = collections.Counter()
    for m in mine:
        hist[m["ts"].hour] += 1
        per_day[m["ts"].date()] += 1
    cc = (local or {}).get("claudeCode") or {}
    hours_cc = cc.get("hoursEstimated") or 0
    if cc:
        intervals += [(parse_ts(a), parse_ts(b)) for a, b in cc.get("activityIntervals", [])]
        hist = [x + y for x, y in zip(hist, cc.get("hourHistogram", [0] * 24))]
        for d, n in cc.get("messagesPerDay", {}).items():
            per_day[dt.date.fromisoformat(d)] += n
    merged = union(intervals)
    hours = sum((b - a).total_seconds() for a, b in merged) / 3600
    total_msgs = sum(hist)
    s_n, s_from, s_to = longest_streak(per_day)
    top = per_day.most_common(1)
    days_in_range = (end.date() - start.date()).days + 1

    first_chat = ({"date": in_year[0]["first"].date().isoformat(), "title": in_year[0]["title"], "message": None}
                  if in_year else None)

    ranking = rank_phrases(typed_clean, phrase_cfg, extra_exclude) if phrase_cfg else ([], [], {})
    card_word = (phrase_cfg or {}).get("cardWord")
    card_word_count = sum(len(re.findall(rf"\b{re.escape(card_word)}\b", fold(t))) for t in typed_clean) if card_word else 0
    cp = {w: count(rx, my_fold) for w, rx in CATCHPHRASES.items()}
    word = max(cp, key=cp.get) if any(cp.values()) else None
    catch = {"word": word, "count": cp[word], "claudeCount": count(CATCHPHRASES[word], their_fold), "all": cp} if word else None

    manners = {k: count(rx, my_fold) for k, rx in MANNERS.items()}
    kws = {k: keyword_rx(k) for k in patience_cfg.get("keywords", []) if k.strip()}
    any_kw = "|".join(f"(?:{rx})" for rx in kws.values()) or r"(?!x)x"
    patience = {k: count(rx, my_fold) for k, rx in kws.items()}
    patience_msgs = [t for t in typed_clean if re.search(any_kw, fold(t))]
    # Candidatas para "Cómo fue escalando": quejas cortas, con fecha, en orden.
    escalation = sorted(({"date": m["ts"].date().isoformat(), "text": " ".join(t.split())}
                         for m, t in zip(typed, typed_clean)
                         if re.search(any_kw, fold(t)) and len(t) <= 160), key=lambda x: x["date"])

    w_me = [len(t.split()) for t in typed_clean]
    w_cl = sum(len(clean(m["text"]).split()) for m in theirs)

    corr_cfg = cfg["corrections"]
    def is_corr(t):
        t = fold(t.strip())
        return any(t.startswith(fold(p)) for p in corr_cfg["startsWith"]) or any(fold(p) in t for p in corr_cfg["contains"])
    corrections = sum(1 for t in typed_clean if is_corr(t))

    # Gente: palabras con mayúscula que no van a principio de frase, sin rutas, URLs ni
    # etiquetas, y que casi siempre escribes con mayúscula (así se van "Hoy", "Diseño", "App").
    people = collections.Counter()
    lower = collections.Counter()
    for t in typed_clean:
        t = re.sub(r"\S*[/\\@_]\S*|\S+\.\w{2,4}\b|https?:\S+", " ", t)
        t = re.sub(r"\[[^\]\n]{1,40}\]", " ", t)
        for w in re.findall(r"\b[a-záéíóúñü]{3,}\b", t):
            lower[w] += 1
        for n in NAME.findall(t):
            if n not in NOT_NAMES:
                people[n] += 1
    english = english_words()
    people = collections.Counter({n: c for n, c in people.items()
                                  if c >= 3 and c / (c + lower[n.lower()]) >= 0.9
                                  and not (len(n) >= 6 and fold(n) in english)
                                  and not re.search(r"(ed|ing|tion|ly)$", n)})

    code_chats = sum(1 for c in in_year if any("```" in m["text"] for m in c["msgs"] if not m["me"]))
    projects_year = [p for p in projects if p["created"] and in_range(p["created"])]

    if not any(c["model"] for c in convs):
        nulls.append("model: el export no trae el modelo de cada chat")
    if not projects:
        nulls.append("projects: no vienen proyectos en el export")
    if not any(c["project"] for c in convs):
        nulls.append("conversation.project: los chats no dicen a qué proyecto pertenecen (el más rápido y el eterno no se pueden calcular)")
    if not local:
        nulls.append("data/local.json no existe: corre primero scripts/local_stats.py")

    gh = (local or {}).get("github") or {}
    return {
        "year": year,
        "range": [start.date().isoformat(), end.date().isoformat()],
        "chats": len(in_year),
        "chatsAllTime": len(convs),
        "projectsAllTime": len(projects),
        "projectsYear": len(projects_year),
        "messagesMine": len(mine),
        "messagesMinePasted": pasted,
        "messagesClaude": len(theirs),
        "wordsMine": sum(w_me),
        "wordsClaude": w_cl,
        "medianWordsMine": statistics.median(w_me) if w_me else None,
        "firstChat": first_chat,
        "hoursChats": round(hours_chats, 1),
        "hoursClaudeCode": hours_cc,
        "hoursTotal": round(hours, 1),
        "daysTotal": round(hours / 24, 1),
        "hourHistogram": hist,
        "peakHour": max(range(24), key=lambda h: hist[h]) if total_msgs else None,
        "lateNightShare": round(sum(hist[0:5]) / total_msgs, 3) if total_msgs else None,
        "activeDays": sorted(d.isoformat() for d in per_day),
        "streak": {"days": s_n, "from": s_from and s_from.isoformat(), "to": s_to and s_to.isoformat()},
        "topDay": {"date": top[0][0].isoformat(), "messages": top[0][1]} if top else None,
        "daysInRange": days_in_range,
        "catchphrase": catch,
        "catchphraseRanking": ranking[0],
        "catchphraseTop15": ranking[1],
        "catchphraseCounts": ranking[2],
        "cardWord": {"word": card_word, "count": card_word_count} if card_word else None,
        "manners": manners,
        "patience": patience,
        "patienceCount": sum(patience.values()),
        "patienceMessages": len(patience_msgs),
        "corrections": corrections,
        "codeChats": code_chats,
        "claudeCodeMessages": cc.get("messages"),
        "commitsWithClaude": gh.get("commitsWithClaude"),
        "commitsTotal": gh.get("commitsTotal"),
        "prsMerged": gh.get("prsMerged"),
        "nulls": nulls,
        "_private": {
            "people": people.most_common(15),
            "patienceExamples": [s for s in (snippet(t, any_kw) for t in patience_msgs) if s][:10],
            "escalation": escalation,
            "projectsYear": projects_year,
            "convs": in_year,
        },
    }


def pick_type(s, cfg):
    typed = max(s["messagesMine"] - s["messagesMinePasted"], 1)
    b = cfg["buildScore"]
    metrics = {
        "lateNightShare": s["lateNightShare"] or 0,
        "correctionsPerChat": s["corrections"] / max(s["chats"], 1),
        "mannersPerMessage": sum(s["manners"].values()) / typed,
        "medianWordsMine": s["medianWordsMine"] or 0,
        "claudeToMeWords": s["wordsClaude"] / max(s["wordsMine"], 1),
        "streakDays": s["streak"]["days"],
        "activeDaysShare": len(s["activeDays"]) / max(s["daysInRange"], 1),
        "messagesPerChat": s["messagesMine"] / max(s["chats"], 1),
        "buildScore": max(s["codeChats"] / max(s["chats"], 1) / b["codeChatShare_ref"],
                          (s["commitsWithClaude"] or 0) / b["commits_ref"],
                          (s["claudeCodeMessages"] or 0) / b["claudeCodeMessages_ref"]),
    }
    scored = []
    for i, t in enumerate(cfg["types"]):
        parts = []
        for r in t["rules"]:
            v = metrics[r["metric"]]
            parts.append(v / r["value"] if r["op"] == ">" else r["value"] / max(v, 1e-9))
        score = min(parts)
        scored.append((score >= 1, score, -i, t))
    scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    t = scored[0][3]
    fill = {
        "lateNightPct": round(metrics["lateNightShare"] * 100),
        "correctionsPerChat": f"{metrics['correctionsPerChat']:.1f}".replace(".", ","),
        "mannersEvery": round(1 / metrics["mannersPerMessage"]) if metrics["mannersPerMessage"] else "∞",
        "medianWordsMine": round(metrics["medianWordsMine"]),
        "claudeToMeWords": round(metrics["claudeToMeWords"]),
        "activeDaysPct": round(metrics["activeDaysShare"] * 100),
        "streakDays": metrics["streakDays"],
        "activeDays": len(s["activeDays"]),
        "codeChatsPct": round(s["codeChats"] / max(s["chats"], 1) * 100),
        "commits": fmt(s["commitsWithClaude"] or 0),
    }
    rank = [{"id": x[3]["id"], "name": x[3]["name"], "score": round(x[1], 2), "passes": x[0]} for x in scored]
    near = next((r for r in rank[1:] if 0.9 <= r["score"] < 1), None)
    return ({"id": t["id"], "name": t["name"], "why": t["why"].format(**fill), "remate": t["remate"],
             "near": near["name"] if near else None},
            {k: round(v, 3) for k, v in metrics.items()}, rank)


def merge(base, over):
    """Mezcla over sobre base: los objetos se mezclan por clave; lo demás se reemplaza."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = merge(base.get(k), v) if k in base else v
        return out
    return over


def fmt(n):
    return f"{round(n):,}".replace(",", ".")


def catch_block(s, phrase_cfg):
    """Slide de muletillas: ranking si lo hay; si no, la muletilla por país."""
    rk = s.get("catchphraseRanking") or []
    if rk:
        w = rk[0]["text"]
        cfg = phrase_cfg or {}
        rem = cfg.get("remates", {})
        weon = cfg.get("weon")
        if weon and weon not in [x["text"] for x in rk] and "_weon" in rem:
            n = (s.get("catchphraseCounts") or {}).get(weon, 0)
            remate = rem["_weon"].format(n=fmt(n), vez="vez" if n == 1 else "veces")
        else:
            remate = rem.get(w, rem.get("_default"))
        return {"ranking": rk, "word": w, "count": rk[0]["count"],
                "claudeCount": s.get("catchphraseClaudeCount"), "remate": remate,
                **({"cardWord": s["cardWord"]["word"], "cardCount": s["cardWord"]["count"]}
                   if (s.get("cardWord") or {}).get("count") else {})}
    c = s["catchphrase"]
    return {k: v for k, v in c.items() if k != "all"} if c else None


def wrapped(s, ttype, handle, named, patience_cfg, phrase_cfg=None):
    cp = catch_block(s, phrase_cfg)
    out = {
        "year": s["year"],
        "handle": handle,
        "firstChat": s["firstChat"],
        "hoursTotal": s["hoursTotal"],
        "daysTotal": s["daysTotal"],
        "peakHour": s["peakHour"],
        "hourHistogram": s["hourHistogram"],
        "lateNightShare": s["lateNightShare"],
        "streak": s["streak"],
        "activeDays": s["activeDays"],
        "topDay": s["topDay"],
        "catchphrase": cp,
        "manners": {**s["manners"], "total": s["messagesMine"]},
        "patience": {"count": s["patienceCount"], "detail": s["patience"],
                     **{k: patience_cfg.get(k) for k in ("label", "remate", "rotan", "pairs", "banned", "cardLabel")}},
        "randomQuestion": None,
        "people": [{"name": n, "count": c} for n, c in s["_private"]["people"][:5]],
        "work": {"commits": s["commitsWithClaude"], "commitsTotal": s["commitsTotal"], "prs": s["prsMerged"],
                 "named": named or None, "projects": None, "brandings": None, "fastest": None, "slowest": None},
        "type": ttype,
        "claudeLine": None,
        "hidden": ["people"],
        "copy": {},
    }
    out["card"] = build_card(out)
    return out


def build_card(d):
    """Tarjeta final: % de commits con Claude, muletilla, paciencia y días juntos (o racha)."""
    card = []
    w = d.get("work") or {}
    if w.get("commits") and w.get("commitsTotal"):
        card.append({"value": f"{round(w['commits'] / w['commitsTotal'] * 100)}%", "label": "de mis commits, firmados con Claude"})
    cp = d.get("catchphrase")
    if cp and cp.get("cardCount"):  # la palabra de la tarjeta puede no ser la del ranking ("dale")
        card.append({"value": fmt(cp["cardCount"]), "label": f"veces “{cp['cardWord']}”"})
    elif cp and cp.get("count"):
        card.append({"value": fmt(cp["count"]), "label": f"veces “{cp['word']}”"})
    pa = d.get("patience") or {}
    if pa.get("count") and pa.get("cardLabel"):
        card.append({"value": fmt(pa["count"]), "label": pa["cardLabel"]})
    if d.get("daysTotal"):
        card.append({"value": fmt(d["daysTotal"]), "label": "días juntos, estimado"})
    if (d.get("streak") or {}).get("days"):
        card.append({"value": fmt(d["streak"]["days"]), "label": "días seguidos de racha"})
    return card[:4]


def for_review(s, projects, rank):
    P = s["_private"]
    convs = P["convs"]
    L = ["# Para revisar a mano", "",
         "Archivo local (data/ no entra a git). Escribe lo que elijas en data/overrides.json",
         "(ver docs/data-schema.md) y vuelve a correr export_stats.py con --web.", ""]

    def line(c):
        return f"- {c['first'].date().isoformat()} · {c['title']}"

    L += [f"## Primer chat de {s['year']} (`firstChat`)", ""]
    L += [line(convs[0]) if convs else "- (nada)", "",
          "La burbuja muestra el título. Si quieres el texto del primer mensaje, escríbelo en `firstChat.message`;",
          "si prefieres no mostrarlo, agrega `firstChat` a `hidden`.", ""]

    rq = os.path.join(ROOT, "data", "random_candidates.md")
    if os.path.exists(rq):
        L += ["## Pregunta más random: candidatos elegidos de tus primeros mensajes", "", open(rq).read().strip(), ""]

    t15 = s.get("catchphraseTop15") or []
    if t15:
        L += ["## Muletillas: top 15 del diccionario (`config/catchphrases.json`)", ""]
        L += [f"{i}. {x['text']}: {x['count']}" for i, x in enumerate(t15, 1)] + [""]
        cw = s.get("cardWord")
        if cw:
            L += [f"Para la tarjeta y el roast: “{cw['word']}” {cw['count']} veces.", ""]

    a = s.get("automated") or {}
    if a:
        L += ["## Automatizaciones fuera de los conteos", "",
              f"{a['automatedChats']} chats de tareas programadas y {a['templateMessages']} mensajes de plantilla "
              f"({a['templates']} plantilla{'s' if a['templates'] != 1 else ''} distinta{'s' if a['templates'] != 1 else ''}). Cómo cambió cada número:", ""]
        L += [f"- {k}: {v['antes']} → {v['después']}" for k, v in s["automatedImpact"].items()] + [""]

    short = [c for c in convs if sum(m["me"] for m in c["msgs"]) <= 3
             and not re.search(WORK_WORDS, fold(c["title"])) and c["title"] != "(sin título)"
             and not re.match(r"\s*\[", c["title"])]
    short.sort(key=lambda c: (-("?" in c["title"]), c["first"]))
    if not os.path.exists(rq):  # sin candidatos elegidos a mano, quedan los títulos
        L += ["## Pregunta más random (`randomQuestion`), 15 candidatos", "",
              "Chats cortos cuyo título no suena a pega. Escribe la pregunta como quieres que aparezca.", ""]
        L += [line(c) for c in short[:15]] or ["- (nada)"]
        L += [""]

    L += ["## Gente más mencionada (`people`, oculta)", "",
          "Nombres de pila en tus mensajes escritos (sin código, citas ni textos pegados). Saca `people` de `hidden` cuando la apruebes.", ""]
    L += [f"{i}. {n}: {c}" for i, (n, c) in enumerate(P["people"], 1)] or ["- (nada)"]
    L += [""]

    L += ["## Proyectos del año (`work.projects`, `work.fastest`, `work.slowest`)", ""]
    by_proj = collections.defaultdict(list)
    for c in convs:
        if c["project"]:
            by_proj[c["project"]].append(c["first"])
    if P["projectsYear"]:
        L += [f"Proyectos de claude.ai creados en {s['year']}: {len(P['projectsYear'])}", ""]
        for p in sorted(P["projectsYear"], key=lambda p: p["created"]):
            ds = by_proj.get(p["id"])
            span = f" · {len(ds)} chats · {(max(ds) - min(ds)).days} días" if ds else ""
            L.append(f"- {p['created'].date().isoformat()} · {p['name']}{span}")
        L.append("")
    pj = [c for c in convs if re.search(PROJECT_HINT, fold(c["title"]))]
    L += ["Chats con título de proyecto (app, landing, spec, deck…):", ""] + ([line(c) for c in pj[:40]] or ["- (nada)"]) + [""]

    br = [c for c in convs if re.search(BRANDING, fold(c["title"]))]
    L += ["## Brandings (`work.brandings`)", "", "Chats con título de branding, logo, paleta, naming o marca.", ""]
    L += [line(c) for c in br[:40]] or ["- (nada)"]
    L += [""]

    pr = os.path.join(ROOT, "data", "patience_review.md")
    if os.path.exists(pr):
        L += ["## Paciencia: revisión a mano", "", open(pr).read().strip(), ""]
    det = ", ".join(f"“{k}” {v}" for k, v in s["patience"].items()) or "sin palabras clave"
    L += [f"## Paciencia: {s['patienceCount']} veces en {s['patienceMessages']} mensajes ({det})", "",
          "Palabras clave en `config/patience.json`. 10 ejemplos para revisar que el conteo tenga sentido:", ""]
    L += [f"- {x}" for x in P["patienceExamples"]] or ["- (nada)"]
    L += [""]
    L += ["## Cómo fue escalando (`patience.quotes`): candidatas", "",
          "Quejas cortas que matchean la regla, en orden de fecha. Elige tres y cópialas a `data/overrides.json` como "
          "`\"patience\": {\"quotes\": [{\"date\": \"AAAA-MM-DD\", \"text\": \"…\"}]}`.", ""]
    L += [f"- {x['date']} · \"{x['text']}\"" for x in P["escalation"]] or ["- (nada)"]
    L += [""]

    lines_path = os.path.join(ROOT, "data", "claude_lines.md")
    L += ["## Lo que Claude piensa de ti (`claudeLine`)", ""]
    if os.path.exists(lines_path):
        L += [open(lines_path).read().strip(), ""]
    else:
        L += ["Pídele a Claude Code 5 opciones de roast cariñoso con estos números (sin temas de salud,",
              "plata ni personas) y guarda la que elijas en `claudeLine`.", ""]
    sq = [c for c in convs if any(m["me"] and re.search(SELF_QUESTION, fold(m["text"])) for m in c["msgs"])]
    if sq:
        L += ["Chats donde le preguntaste qué piensa de ti:", ""] + [line(c) for c in sq[:10]] + [""]

    L += ["## Tipo: los 8 puntajes", "", "Puntaje = qué tanto superas el umbral (1 = justo en el umbral).", "",
          "| Tipo | Puntaje | Cumple |", "|---|---|---|"]
    L += [f"| {r['name']} | {r['score']} | {'sí' if r['passes'] else 'no'} |" for r in rank] + [""]
    L += [f"Mensajes tuyos fuera de los conteos de texto por pegados (más de {PASTED} caracteres): {s['messagesMinePasted']} de {s['messagesMine']}.", ""]
    if s["nulls"]:
        L += ["## Campos que no salieron", ""] + [f"- {n}" for n in s["nulls"]] + [""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Calcula tu Claude Wrapped desde el export de claude.ai. Todo corre en tu computador.")
    ap.add_argument("export", help="carpeta con el export (zips o JSON sueltos) o un zip")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--handle", default="@tunombre")
    ap.add_argument("--named", default="", help="proyectos que pueden ir con nombre en la slide Obra, separados por coma")
    ap.add_argument("--local", default=os.path.join(ROOT, "data", "local.json"))
    ap.add_argument("--inspect-only", action="store_true")
    ap.add_argument("--web", action="store_true", help="copia el resultado a web/data.json")
    args = ap.parse_args()

    files = load_export(args.export)
    manifest = None
    for n, o in list(files.items()):
        if os.path.basename(n).startswith("manifest") and isinstance(o, dict) and "data_files" in o:
            manifest = sorted({f.get("category") for f in o["data_files"]})
            del files[n]  # trae links firmados: no entra al esquema ni se lee más
    print(f"{len(files)} archivos JSON", file=sys.stderr)
    write_schema_doc(files, os.path.join(ROOT, "data", "export-schema.md"), manifest)
    print("Esquema en data/export-schema.md", file=sys.stderr)
    if args.inspect_only:
        return

    cfg = json.load(open(os.path.join(ROOT, "config", "types.json")))
    local = json.load(open(args.local)) if os.path.exists(args.local) else None
    convs, projects = normalize(files)
    if not convs:
        sys.exit("No encontré conversaciones. Revisa data/export-schema.md y ajusta normalize().")
    phrase_cfg = json.load(open(os.path.join(ROOT, "config", "catchphrases.json")))
    patience_cfg = json.load(open(os.path.join(ROOT, "config", "patience.json")))
    named = [x.strip() for x in args.named.split(",") if x.strip()]
    # palabras que no son muletillas: nombres de repos, de proyectos y de la persona
    extra = set()
    for r in ((local or {}).get("github") or {}).get("byRepo", {}):
        extra |= set(re.split(r"[-_./]", r.lower()))
    for p in projects:
        extra |= set(re.findall(r"\w+", p["name"].lower()))
    for n in named:
        extra |= set(re.findall(r"\w+", n.lower()))
    for obj in files.values():
        for u in (obj if isinstance(obj, list) else []):
            if isinstance(u, dict) and u.get("full_name") and "chat_messages" not in u:
                extra |= set(re.findall(r"\w+", u["full_name"].lower()))
    extra = {w for w in extra if len(w) > 2}

    before = compute(convs, projects, args.year, local, cfg, patience_cfg)
    convs, auto = drop_automated(convs)
    s = compute(convs, projects, args.year, local, cfg, patience_cfg, phrase_cfg, extra)
    s["automated"] = auto
    keys = ["chats", "messagesMine", "hoursChats", "hoursTotal", "daysTotal", "peakHour", "streak", "topDay",
            "manners", "patienceCount", "messagesMinePasted"]
    s["automatedImpact"] = {k: {"antes": before[k], "después": s[k]} for k in keys if before[k] != s[k]}
    if s["catchphraseRanking"]:
        w = fold(s["catchphraseRanking"][0]["text"])
        s["catchphraseClaudeCount"] = sum(
            len(re.findall(rf"\b{re.escape(w)}\b", fold(clean(m["text"]))))
            for c in s["_private"]["convs"] for m in c["msgs"] if not m["me"])
    ttype, metrics, rank = pick_type(s, cfg)
    s["typeMetrics"] = metrics
    s["typeScores"] = rank

    data_dir = os.path.join(ROOT, "data")
    os.makedirs(data_dir, exist_ok=True)
    out = wrapped(s, ttype, args.handle, named, patience_cfg, phrase_cfg)
    ov_path = os.path.join(data_dir, "overrides.json")
    if os.path.exists(ov_path):  # tus elecciones a mano: sobreviven a cada corrida
        ov = json.load(open(ov_path))
        out = merge(out, ov)
        if "card" not in ov:  # la tarjeta se rehace con los valores ya corregidos a mano
            out["card"] = build_card(out)
        print("  aplicado data/overrides.json", file=sys.stderr)
    public = {k: v for k, v in s.items() if k != "_private"}
    json.dump(public, open(os.path.join(data_dir, "export_stats.json"), "w"), ensure_ascii=False, indent=2)
    json.dump(out, open(os.path.join(data_dir, "wrapped.json"), "w"), ensure_ascii=False, indent=2)
    with open(os.path.join(data_dir, "for_review.md"), "w") as fh:
        fh.write(for_review(s, projects, rank))
    if args.web:
        json.dump(out, open(os.path.join(ROOT, "web", "data.json"), "w"), ensure_ascii=False, indent=2)

    print(f"{s['chats']} chats en {args.year}, {s['hoursTotal']} horas, tipo: {ttype['name']}", file=sys.stderr)
    print(f"  automatizado fuera: {auto['automatedChats']} chats, {auto['templateMessages']} mensajes de plantilla", file=sys.stderr)
    for k, v in s["automatedImpact"].items():
        print(f"    {k}: {v['antes']} → {v['después']}", file=sys.stderr)
    print("  muletillas:", ", ".join(f"{x['text']} {x['count']}" for x in s["catchphraseRanking"]), file=sys.stderr)
    for r in rank:
        print(f"  {r['name']:<18} {r['score']:>6}  {'cumple' if r['passes'] else ''}", file=sys.stderr)
    print(f"  pegados fuera de los conteos: {s['messagesMinePasted']} de {s['messagesMine']}", file=sys.stderr)
    for n in s["nulls"]:
        print("  null →", n, file=sys.stderr)
    print("Listo: data/export_stats.json, data/wrapped.json, data/for_review.md", file=sys.stderr)


if __name__ == "__main__":
    main()
