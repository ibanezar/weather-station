#!/usr/bin/env python3
"""Preizkus, kaj vse servisni račun vidi v okviru dostopa WeatherNext (8. 12. 2026): surovi ansambel (Cloud Storage,
Requester Pays), BigQuery in Earth Engine. NIČ NE ZAPIŠE in ničesar ne prenese čez nekaj kB (samo seznami in metapodatki).

Zakaj: statistična zbirka (log_wn3.py) nima pravih dnevnih ekstremov članov in verjetnosti preseganja; surov ansambel jih ima,
a ima Requester Pays (prenos plača projekt), zato je treba najprej izmeriti velikost kosov, preden se karkoli zajema.
Izpis gre v javni dnevnik Actions: **ime projekta in e-naslov računa se iz izpisa zbrišeta** (`say()`), ključa ni nikjer.

    python3 tools/probe_wn3_assets.py            # vse tri dele, vsak izoliran (napaka enega ne podre drugih)
    python3 tools/probe_wn3_assets.py gcs|bq|ee  # samo en del
"""
import json
import os
import sys

RAW_BUCKET = "weathernext3_spatial"
STATS_BUCKET = "weathernext3_statistics_spatial"
# Imena sredstev Earth Engine niso znana (Google jih objavi v vodniku za dostop): poskusimo splošne korene, izpis pove, kaj odgovorijo.
EE_CANDIDATES = [
    "projects/gcp-public-data-weathernext/assets",
    "projects/earthengine-public/assets",
]

_REDACT = set()
_REDACT_RE = []


def _creds():
    path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if not path or not os.path.exists(path):
        return None, {}
    d = json.load(open(path))
    for k in ("project_id", "client_email", "client_id", "private_key_id"):
        if d.get(k):
            _REDACT.add(str(d[k]))
    # številka projekta (v sporočilih Googla, npr. »project 123456789012«) tudi ni za javni dnevnik
    import re
    _REDACT_RE.append(re.compile(r"\b\d{10,14}\b"))
    return path, d


def say(*a):
    s = " ".join(str(x) for x in a)
    for r in sorted(_REDACT, key=len, reverse=True):
        s = s.replace(r, "<skrito>")
    for rx in _REDACT_RE:
        s = rx.sub("<skrito>", s)
    print(s, flush=True)


def section(name):
    say(f"\n=== {name} ===")


def human(n):
    for u in ("B", "kB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return f"{n:.1f} {u}" if u != "B" else f"{int(n)} B"
        n /= 1024


# ── 1. Cloud Storage: surovi ansambel ───────────────────────────────────────────────────────────────────

def probe_gcs():
    section("Cloud Storage: surovi ansambel (Requester Pays)")
    import obstore
    path, d = _creds()
    if not path:
        say("ni poverilnic")
        return
    project = d.get("project_id", "")
    for bucket, label, rp in ((RAW_BUCKET, "surovi ansambel", True), (STATS_BUCKET, "statistike", False)):
        say(f"\n-- {bucket} ({label})")
        variants = [("brez userProject", {})]
        if rp and project:
            variants.append(("z userProject (Requester Pays)", {"default_headers": {"x-goog-user-project": project}}))
        for vname, opts in variants:
            try:
                kw = {"service_account_path": path}
                if opts:
                    kw["client_options"] = opts
                store = obstore.store.GCSStore(bucket=bucket, **kw)
                res = obstore.list_with_delimiter(store)
                prefixes = [str(p) for p in res["common_prefixes"]]
                say(f"[{vname}] najvišja raven: {len(prefixes)} map, {len(res['objects'])} datotek")
                for p in prefixes[:15]:
                    say("   ", p)
                _descend(store, prefixes[:3], depth=2)
                if not opts:
                    pass
                break  # uspelo: ne poskušaj naslednje različice
            except Exception as e:
                say(f"[{vname}] NAPAKA: {type(e).__name__}: {str(e)[:300]}")


def _descend(store, prefixes, depth):
    import obstore
    for p in prefixes:
        if depth <= 0:
            return
        try:
            res = obstore.list_with_delimiter(store, p)
            subs = [str(x) for x in res["common_prefixes"]]
            files = res["objects"]
            say(f"  {p}: {len(subs)} podmap, {len(files)} datotek")
            for x in subs[:6]:
                say("     ", x)
            for f in files[:6]:
                say("     datoteka", f["path"], human(f["size"]))
            _descend(store, subs[:2], depth - 1)
        except Exception as e:
            say(f"  {p}: NAPAKA {type(e).__name__}: {str(e)[:200]}")


# ── 2. BigQuery ─────────────────────────────────────────────────────────────────────────────────────────

def probe_bq():
    section("BigQuery")
    path, d = _creds()
    if not path:
        say("ni poverilnic")
        return
    from google.cloud import bigquery
    from google.oauth2 import service_account
    cr = service_account.Credentials.from_service_account_file(
        path, scopes=["https://www.googleapis.com/auth/cloud-platform"])
    client = bigquery.Client(credentials=cr, project=d.get("project_id"))
    say("lasten projekt: dostop do API-ja", "OK")
    try:
        ds = list(client.list_datasets(include_all=True))
        say(f"nabori v lastnem projektu: {len(ds)}")
        for x in ds[:20]:
            say("   ", x.dataset_id)
            try:
                tabs = list(client.list_tables(x.reference, max_results=10))
                for t in tabs:
                    tt = client.get_table(t.reference)
                    say(f"       {t.table_id}: {tt.num_rows} vrstic, {human(tt.num_bytes or 0)}, "
                        f"razdeljena po: {getattr(tt.time_partitioning, 'field', None) or (tt.time_partitioning and 'čas')}, "
                        f"gručena po: {tt.clustering_fields}")
            except Exception as e:
                say(f"       NAPAKA pri tabelah: {type(e).__name__}: {str(e)[:200]}")
    except Exception as e:
        say(f"NAPAKA pri naborih: {type(e).__name__}: {str(e)[:300]}")
    # Deljenje prek Analytics Hub (Googlov način za javne zbirke): naročnine na seznam
    try:
        import requests
        from google.auth.transport.requests import AuthorizedSession
        s = AuthorizedSession(cr)
        r = s.get(f"https://analyticshub.googleapis.com/v1/projects/{d.get('project_id')}/locations/-/subscriptions", timeout=30)
        say("Analytics Hub naročnine: HTTP", r.status_code, str(r.text)[:400].replace("\n", " "))
    except Exception as e:
        say(f"Analytics Hub: {type(e).__name__}: {str(e)[:200]}")


# ── 3. Earth Engine ─────────────────────────────────────────────────────────────────────────────────────

def probe_ee():
    section("Earth Engine")
    path, d = _creds()
    if not path:
        say("ni poverilnic")
        return
    import ee
    cr = ee.ServiceAccountCredentials(d["client_email"], path)
    try:
        ee.Initialize(cr, project=d.get("project_id"))
        say("inicializacija: OK (projekt je registriran za Earth Engine)")
    except Exception as e:
        say(f"inicializacija NI uspela: {type(e).__name__}: {str(e)[:400]}")
        say("(brez registracije projekta za Earth Engine sredstev ni mogoče brati; registracija in vrsta projekta "
            "(nekomercialni/komercialni) je odločitev lastnika projekta)")
        return
    for parent in EE_CANDIDATES:
        try:
            res = ee.data.listAssets({"parent": parent, "pageSize": 20})
            assets = res.get("assets", [])
            say(f"{parent}: {len(assets)} sredstev")
            for a in assets[:20]:
                say("    ", a.get("id"), a.get("type"))
        except Exception as e:
            say(f"{parent}: {type(e).__name__}: {str(e)[:250]}")


def main():
    which = sys.argv[1:] or ["gcs", "bq", "ee"]
    _creds()
    fns = {"gcs": probe_gcs, "bq": probe_bq, "ee": probe_ee}
    bad = 0
    for k in which:
        if k not in fns:
            say("neznan del:", k)
            return 2
        try:
            fns[k]()
        except Exception as e:  # vsak del je izoliran
            bad += 1
            say(f"[{k}] NAPAKA: {type(e).__name__}: {str(e)[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
