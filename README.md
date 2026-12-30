# mtg-data — Scryfall-spejl

Henter Scryfalls bulk-data én gang i døgnet med GitHub Actions og lægger kompakte filer
på branchen `data`. Formålet: kortdata og Cardmarket-trendpriser kan hentes fra
`raw.githubusercontent.com` i miljøer, hvor Scryfall selv er blokeret (fx Claudes sandkasse).

Data leveres af [Scryfall](https://scryfall.com/docs/api/bulk-data). Priser er Scryfalls
daglige snapshot af Cardmarket trend (EUR) — ikke live.

## Filer på `data`-branchen

| Fil | Indhold |
|---|---|
| `oracle.jsonl.gz` | Ét kort pr. linje: oracle-tekst, faces, color identity, Commander-legalitet, game_changer, billigste print (EUR) |
| `prints.csv.gz` | Ét papirprint pr. række: set, nummer, finishes, `eur`/`eur_foil`, `cardmarket_id` (= idProduct) |
| `rulings.jsonl.gz` | Officielle rulings pr. kort |
| `meta.json` | Byggetidspunkt og antal |

URL-mønster: `https://raw.githubusercontent.com/<ejer>/mtg-data/data/<fil>`

## Opslag med mtgdata.py

```
python3 mtgdata.py card "Sol Ring" "Mana Crypt"          # fuld visning
python3 mtgdata.py card -s "Sol Ring" "Mana Crypt"       # én linje pr. kort (kompakt)
python3 mtgdata.py prints "Urza's Saga"
python3 mtgdata.py set SLD 1512
python3 mtgdata.py cm 763687
python3 mtgdata.py rulings "Thassa's Oracle"
python3 mtgdata.py search "draw a card" --ci UR --type instant --max-cmc 2 --commander
python3 mtgdata.py deck vivi.txt                          # pris pr. kort + total + Game Changers
python3 mtgdata.py deck vivi.txt --text                   # oracle-tekst for hele listen, én linje pr. kort
python3 mtgdata.py deck vivi.txt -o vivi_priser.csv --skip-basics
```

Henter fra `sadammis-stack/mtg-data` som standard (kan overstyres med `MTGDATA_REPO`).
Kræver kun Python 3 — virker også lokalt på Windows: `py mtgdata.py card -s "Sol Ring"`.

## Drift

- Kører dagligt kl. ~05:37 UTC; kan startes manuelt under **Actions → Scryfall mirror → Run workflow**.
- Fejler bygget (fx Scryfall nede), bliver gårsdagens data liggende — der publiceres kun, hvis sanity-tjekket består.
- `data`-branchen er altid én commit, så repoet vokser ikke.

## Turneringslister (branch `turnering`)

`turnering.py` henter hver tirsdag nye cEDH-turneringslister for Vivi Ornitier og Chatterfang fra de
offentlige sider på [edhtop16.com](https://edhtop16.com) (**Actions → Turneringsdata**; kan startes manuelt).

| Fil | Indhold |
|---|---|
| `vivi_turneringsdecks.csv`, `chatterfang_turneringsdecks.csv` | `Kort;Type;Antal decks;D1_…;D2_…` — antal af kortet i hver liste |
| `vivi_kilder.csv`, `chatterfang_kilder.csv` | Spiller, turnering, dato, placering og link for hver kolonne |
| `lister.json` | Databasen, som CSV-filerne skrives ud fra |

URL-mønster: `https://raw.githubusercontent.com/<ejer>/mtg-data/turnering/<fil>`

- Vivi: top 16 i turneringer med 30+ spillere. Chatterfang: top 16 i turneringer med 16+ spillere;
  under 30 spillere kræves øverste halvdel. Bracket 1-3- og budgetturneringer tælles ikke med.
- Hver spiller tæller én gang, med sin nyeste liste. Ældre versioner står i kildefilen med `Tæller med` = nej, men ikke i tabellen.
- Kort for kort identiske lister tælles én gang; de øvrige resultater står i `Note`.
- Lister uden præcis 99 kort + commander springes over. Er siden lavet om, stopper jobbet uden at ændre data.
- Filter og commandere står i `DECKS` øverst i `turnering.py`.
