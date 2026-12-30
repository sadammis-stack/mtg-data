#!/usr/bin/env python3
"""
turnering.py — turneringslister for udvalgte commandere fra edhtop16.com.

  python3 turnering.py opdater MAPPE    hent nye lister og skriv filerne i MAPPE
  python3 turnering.py eksport MAPPE    skriv kun CSV-filerne igen ud fra lister.json

MAPPE/lister.json er databasen. Ud fra den skrives pr. commander:
  <navn>_turneringsdecks.csv   Kort;Type;Antal decks;D1_...;D2_...   (antal af kortet i hver liste)
  <navn>_kilder.csv            Kolonne;Kilde;Spiller;Turnering;Dato;Placering;Link;Note

Læser kun de offentlige sider, én ad gangen med pause imellem. Commanderen selv står ikke i
tabellen, så hver kolonne summer til 99. Kort med to sider står under forsidens navn.
Bracket 1-3- og budgetturneringer tælles ikke med, og under 30 spillere kræves øverste halvdel.
"""
import csv
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

SITE = "https://edhtop16.com"
UA = "mtg-data (github.com/sadammis-stack/mtg-data)"
PAUSE = 5            # sekunder mellem kald
MAX_LISTER = 150     # loft pr. kørsel; resten tages næste gang

DECKS = {
    "vivi": dict(commander="Vivi Ornitier", spillere=30, top=16, periode="THREE_MONTHS", fra="2026-10-01"),
    "chatterfang": dict(commander="Chatterfang, Squirrel General", spillere=16, top=16, periode="SIX_MONTHS", fra="2026-07-01"),
}
# Turneringer, der ikke er cEDH / højeste niveau
IKKE_CEDH = re.compile(r"\bB\s?[1-3]\b|\bbracket\s*[1-3]\b|\bbudget\b|\bpauper\b", re.I)
# Ekstra udsnit, når der er flere resultater, end der er plads til på én oversigtsside
EKSTRA = [dict(top=4), dict(spillere=60), dict(spillere=100), dict(sort="TOP"), dict(top=4, sort="TOP")]


# ---------------------------------------------------------------- hentning

_sidst = 0.0


def hent(url):
    global _sidst
    for forsoeg in range(3):
        time.sleep(max(0, _sidst + PAUSE - time.time()))
        _sidst = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as e:
            kode = getattr(e, "code", None)
            if kode in (401, 403, 404, 410):
                raise
            print(f"  forsøg {forsoeg + 1} fejlede ({e}): {url}", flush=True)
            time.sleep(20 * (forsoeg + 1))
    raise RuntimeError(f"kunne ikke hente {url}")


def _objekter(html, start):
    """Alle JSON-objekter i siden, der begynder med teksten `start`."""
    dec, i = json.JSONDecoder(), 0
    while (i := html.find(start, i)) >= 0:
        try:
            obj, slut = dec.raw_decode(html, i + start.index("{") if not start.startswith("{") else i)
            yield obj
            i = slut
        except ValueError:
            i += 1


def oversigt(cfg, **aendring):
    c = {**cfg, "sort": "NEW", **aendring}
    q = urllib.parse.urlencode(dict(sortBy=c["sort"], timePeriod=c["periode"], minEventSize=c["spillere"], maxStanding=c["top"]))
    html = hent(f"{SITE}/commander/{urllib.parse.quote(c['commander'])}?{q}")
    ud = {}
    for o in _objekter(html, '{"node":{'):
        n = o["node"]
        t = n.get("tournament") or {}
        if not n.get("decklistUrl") or not t.get("tournamentDate"):
            continue
        ud[n["decklistUrl"]] = dict(
            link=n["decklistUrl"], spiller=ren((n.get("player") or {}).get("name") or "Ukendt"),
            turnering=ren(t["name"]), dato=t["tournamentDate"][:10], plads=n["standing"], spillere=t["size"])
    flere = re.search(r'"hasNextPage":(true|false)', html)
    return ud, bool(flere and flere[1] == "true")


def deckliste(link):
    """({kortnavn: antal}, {kortnavn: type}, commander) for én liste."""
    html = hent(SITE + link)
    entry = next(_objekter(html, '"tournamentEntry":{'), None)
    if not entry:
        raise ValueError("ingen liste på siden")
    kort, typer = {}, {}
    for o in _objekter(html, '{"count":'):
        c = o.get("card") or {}
        if not c.get("name"):
            continue
        navn = forside(c["name"])
        kort[navn] = kort.get(navn, 0) + o["count"]
        typer[navn] = typenavn(c.get("type") or "")
    return kort, typer, (entry.get("commander") or {}).get("name", "")


# ---------------------------------------------------------------- navne

def ren(s):
    return " ".join(s.split())


def forside(navn):
    return re.split(r"\s+//?\s+", navn.strip())[0]


def noegle(navn):
    s = unicodedata.normalize("NFKD", forside(navn)).replace("’", "'").lower()
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def typenavn(t):
    t = t.split(" // ")[0]
    return "Land" if "Land" in t else "Væsen" if "Creature" in t else "Øvrig"


# ---------------------------------------------------------------- database

def laes(mappe):
    p = Path(mappe, "lister.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def gem(mappe, db):
    linjer = []
    for navn, d in db.items():
        lister = ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in d["lister"])
        rest = json.dumps({k: v for k, v in d.items() if k != "lister"}, ensure_ascii=False, separators=(",", ":"))
        linjer.append(f"{json.dumps(navn)}:{rest[:-1]}{',' if len(rest) > 2 else ''}\"lister\":[\n{lister}\n]}}")
    Path(mappe, "lister.json").write_text("{" + ",\n".join(linjer) + "}\n", encoding="utf-8")


def taeller_med(e):
    """Top 16 siger intet i en turnering med 16 spillere: under 30 spillere kræves øverste halvdel."""
    return not IKKE_CEDH.search(e["turnering"]) and (e["spillere"] >= 30 or e["plads"] * 2 <= e["spillere"])


def beskriv(e):
    return f"{e['spiller']}, {e['turnering']} ({e['dato']}, {e['plads']}/{e['spillere']})"


def gammel_kopi(lister, kort, e):
    """Samme turneringsresultat, som allerede er hentet fra mtgtop8 (samme deltagerantal, højst 3 korts forskel)."""
    for x in lister:
        if x["kilde"] == "mtgtop8" and x["placering"].endswith(f"/{e['spillere']}") \
                and sum(min(n, x["kort"].get(k, 0)) for k, n in kort.items()) >= 96:
            return x


def opdater(mappe):
    db, budget, i_dag = laes(mappe), MAX_LISTER, date.today().isoformat()
    for navn, cfg in DECKS.items():
        d = db.setdefault(navn, {})
        d.setdefault("lister", [])
        d.setdefault("typer", {})
        d.setdefault("set", {})          # link -> kolonne (eller grund til, at den er sprunget over)
        foer = len(d["lister"])
        fund, flere = oversigt(cfg)
        if not fund:
            raise SystemExit(f"{navn}: ingen resultater på oversigten — siden er måske lavet om. Intet er ændret.")
        aeldst = min(e["dato"] for e in fund.values())
        graense = max(cfg["fra"], (date.fromisoformat(d["opdateret"]) - timedelta(days=21)).isoformat() if d.get("opdateret") else "")
        if flere and aeldst > graense:
            for ae in EKSTRA:
                if ae.get("spillere", 999) > cfg["spillere"]:
                    fund.update(oversigt(cfg, **ae)[0])
            print(f"{navn}: oversigten er fuld (ældste {aeldst}); ekstra udsnit hentet")
        nye = sorted((e for l, e in fund.items() if e["dato"] >= cfg["fra"] and l not in d["set"] and taeller_med(e)), key=lambda e: (e["dato"], -e["plads"]))
        print(f"{navn}: {len(fund)} resultater på oversigten, {len(nye)} ikke set før", flush=True)
        kendt = {frozenset((noegle(k), n) for k, n in x["kort"].items()): x for x in d["lister"]}
        vis = {noegle(k): k for x in d["lister"] for k in x["kort"]}
        for e in nye:
            if budget <= 0:
                print("  loft nået; resten tages næste gang")
                break
            budget -= 1
            try:
                kort, typer, cmd = deckliste(e["link"])
            except (urllib.error.HTTPError, ValueError) as fejl:
                print(f"  sprunget over ({fejl}): {beskriv(e)}")
                continue
            kort = {vis.setdefault(noegle(k), k): n for k, n in kort.items() if noegle(k) != noegle(cfg["commander"])}
            if noegle(cmd) != noegle(cfg["commander"]) or sum(kort.values()) != 99:
                print(f"  sprunget over ({cmd}, {sum(kort.values())} kort): {beskriv(e)}")
                if e["dato"] < (date.today() - timedelta(days=30)).isoformat():
                    d["set"][e["link"]] = "ufuldstændig"
                continue
            d["typer"].update({vis[noegle(k)]: t for k, t in typer.items() if noegle(k) in vis and vis[noegle(k)] not in d["typer"]})
            aftryk = frozenset((noegle(k), n) for k, n in kort.items())
            x = kendt.get(aftryk) or gammel_kopi(d["lister"], kort, e)
            if x:
                d["set"][e["link"]] = x["kolonne"]
                if e["turnering"] not in x.get("note", "") + "|" + x.get("turnering", ""):
                    x["note"] = " · ".join(filter(None, [x.get("note", ""), f"Samme liste: {beskriv(e)}"]))
                print(f"  samme liste som {x['kolonne']}: {beskriv(e)}")
                continue
            kol = f"D{len(d['lister']) + 1}_et16"
            x = dict(kolonne=kol, kilde="edhtop16", spiller=e["spiller"], turnering=e["turnering"], dato=e["dato"],
                     placering=f"{e['plads']}/{e['spillere']}", link=SITE + e["link"], note="", tilfoejet=i_dag, kort=kort)
            d["lister"].append(x)
            d["set"][e["link"]] = kol
            kendt[aftryk] = x
            print(f"  + {kol}: {beskriv(e)}", flush=True)
        d["opdateret"] = i_dag
        print(f"{navn}: {len(d['lister']) - foer} nye lister, {len(d['lister'])} i alt")
    gem(mappe, db)
    eksport(mappe, db)


# ---------------------------------------------------------------- CSV

def eksport(mappe, db=None):
    for navn, d in (db or laes(mappe)).items():
        L = d["lister"]
        for x in L:
            assert sum(x["kort"].values()) == 99, f"{navn} {x['kolonne']}: {sum(x['kort'].values())} kort"
        assert len({x["kolonne"] for x in L}) == len(L), f"{navn}: to kolonner med samme navn"
        antal = {}
        for x in L:
            for k in x["kort"]:
                antal[k] = antal.get(k, 0) + 1
        with open(Path(mappe, f"{navn}_turneringsdecks.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";", lineterminator="\n")
            w.writerow(["Kort", "Type", "Antal decks"] + [x["kolonne"] for x in L])
            for k in sorted(antal, key=lambda k: (-antal[k], noegle(k))):
                w.writerow([k, d["typer"].get(k, "Øvrig"), antal[k]] + [x["kort"].get(k, 0) for x in L])
        with open(Path(mappe, f"{navn}_kilder.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";", lineterminator="\n")
            w.writerow(["Kolonne", "Kilde", "Spiller", "Turnering", "Dato", "Placering", "Link", "Note"])
            for x in L:
                w.writerow([x.get(k, "") for k in ("kolonne", "kilde", "spiller", "turnering", "dato", "placering", "link", "note")])


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("opdater", "eksport"):
        raise SystemExit(__doc__)
    {"opdater": opdater, "eksport": eksport}[sys.argv[1]](sys.argv[2])
