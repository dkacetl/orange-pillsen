# AGENTS.md — security-budget

Statická stránka **Security Budget**: kolik hodnoty se v bitcoinu denně přenese mezi
nezávislými majiteli a kolik z toho jde těžařům (nově vytěžené BTC + poplatky), plus
jejich poměr a cena BTC. Texty na stránce jsou česky, kód a komentáře anglicky.

Repo `orange-pillsen` se celé nasazuje jako statický web (GitHub Pages,
`.github/workflows/static.yml`, doména z `CNAME`), takže po pushi do `main` bude
stránka veřejně na `/security-budget/`.

## Soubory

```
security-budget/
├── index.html                 # VÝSTUP buildu — needitovat ručně, generuje build.py
├── src/template.html          # zdroj stránky: HTML + CSS + JS, data jako /*DATA*/
├── build.py                   # vloží data z CSV do šablony → index.html
├── data/
│   ├── btc-entity-adjusted-total-transfer-volume.csv
│   └── btc-miner-revenue.csv
└── scripts/
    ├── coinglass-export.js    # snippet do DevTools konzole na stránce CoinGlass → CSV
    └── merge_coinglass.py     # 4 exporty z CoinGlass → 2 CSV v data/
```

## Build

```bash
python3 build.py                        # → index.html
python3 build.py --artifact /tmp/x.html # navíc holý fragment pro publikaci jako claude.ai Artifact
```

Jen standardní knihovna Pythonu 3. Pokud je v PATH `node`, build zkontroluje syntaxi
inline skriptu a při chybě skončí. Build také ověří, že obě CSV mají stejná data ve
stejném pořadí a že jdou dny bez mezer: stránka určuje datum z pořadí dne
(`start + i * 86400000`), takže mezera by posunula všechno za ní.

Po každé změně šablony nebo dat spusť build a commitni i `index.html`.

## Data

Všechno je z CoinGlass, denně, UTC. Rozsah teď: 2009-01-03 – 2026-11-30 (6 541 dní).

| Soubor / sloupec | Zdroj (coinglass.com/pro/onchain/…) | Jednotka |
|---|---|---|
| volume `entity_adjusted_total_transfer_volume_btc` | `bitcoin-entity-adjusted-total-transfer-volume` | BTC |
| volume `ma30d` | tamtéž, řada „30D MA“ (stránka ji nepoužívá) | BTC |
| volume `btc_price_usd` | tamtéž, řada „BTC price“; od 2010-07-17, předtím prázdné | USD |
| miner `total_miner_revenue_btc` | `bitcoin-daily-miner-revenue` | BTC |
| miner `block_subsidy_btc` | `bitcoin-miner-block-reward-revenue` | BTC |
| miner `transaction_fees_btc` | `bitcoin-total-transaction-fees` (zdroj je v **sats**, ÷ 1e8) | BTC |
| miner `btc_price_usd`, `total_miner_revenue_usd` | dopočteno, stránka je nepoužívá | USD |

Platí `total = subsidy + fees` (odchylka ~1e-12 BTC), `merge_coinglass.py` ji vypíše.

### Aktualizace dat

CoinGlass nemá CSV export (jen „Download PNG“) a jeho API
(`fapi.coinglass.com/api/onchain/data`) obyčejnému `fetch` vrací odpověď bez dat. Data se
proto berou přímo z grafu na stránce (Highcharts, `window._Highcharts`):

1. Otevři v prohlížeči všechny čtyři stránky ze sloupce „Zdroj“ výše.
2. Na každé počkej, až se vykreslí graf, a vlož do DevTools konzole obsah
   `scripts/coinglass-export.js`. Stáhne se `<slug>.csv`.
3. `python3 scripts/merge_coinglass.py ~/Downloads` přepíše oba soubory v `data/`.
   Když CoinGlass přejmenuje řadu, skript skončí s chybou a vypíše dostupné sloupce.
4. `python3 build.py`.
5. Ručně uprav v `src/template.html` datum stažení a rozsah dat. Jsou na dvou
   místech: odstavec v sekci „Zdroj dat“ v metodice a `<footer>` (hledej `staženo`).

## Jak stránka funguje (`src/template.html`)

Šablona je HTML **fragment** bez `<html>/<head>/<body>`; standalone hlavičku přidává
`build.py`. Pořadí v souboru:

1. **`<style>`** — tokeny v `:root` (světlý motiv), tmavý motiv dvakrát: přes
   `@media (prefers-color-scheme: dark)` s guardem `:root:not([data-theme="light"])` a přes
   `:root[data-theme="dark"]`. Barvy křivek jsou tokeny `--btc`, `--usd`, `--miner`,
   `--subsidy`, `--fees`, `--ratio`, `--price`. Při změně barvy uprav všechny tři bloky.
2. **Markup:** `<header>` → `.panel` s checkboxy (`#toggles`), přepínači (`#smooth`,
   `#range`, `#scale`) a `#chart` → „Proč sledovat poměr“ → roční tabulka (`.yearly`) →
   metodika (`#metodika`) → závěr (`#zaver-h`) →
   `<details>` s tabulkou posledních 90 dní → `<footer>`.
3. **ECharts 5.5.0** z cdnjs (jediná externí závislost; fonty IBM Plex z Google Fonts).
4. **Inline skript:**
   - `const D = /*DATA*/` — `{start, v, p, r, s, f}`: start = UTC ms prvního dne; pole po
     dnech: `v` objem BTC, `p` cena (null bez ceny), `r` odměna těžařů, `s` subsidy, `f`
     poplatky (vše BTC).
   - USD řady = BTC × cena téhož dne (`toUsd`). Bez ceny jsou `null`.
   - `smooth(arr, w)` — klouzavý průměr přes `w` dní; `null`, dokud okno není plné.
   - `// table` — 90 dní; `// yearly miner share` — roční tabulka, věta pod ní a čísla
     v textu metodiky (`#m-ratio`, `#m-cover`, `#m-fee`) a v závěru (`#z-span`, `#z-min`,
     `#z-max`, odstavec `#z-lower`; posledních 10 celých let, rozpracovaný rok se nepočítá). Vše se počítá z dat při načtení,
     v textu nejsou natvrdo žádná čísla.
   - `// chart` — stav: `scale` (`'value'` | `'log'`), `win` (1/7/30), `range` (zoom
     v %), `visible` (zapnuté křivky, klíče = `name` série). `option()` sestaví celou
     konfiguraci ECharts z tohoto stavu a `render()` graf zahodí a postaví znovu. Tak se
     řeší každá změna: přepínač, checkbox i změna motivu (`MutationObserver` na
     `data-theme` + `matchMedia`), protože barvy se čtou z CSS tokenů.

### Graf

Jedna instance ECharts, tři `grid`y nad sebou se sdílenou časovou osou
(`axisPointer.link`, `dataZoom` přes `xAxisIndex: [0, 1, 2]`):

Index gridu neodpovídá pořadí na obrazovce. Shora dolů: cena (grid 2, 14,8 %), přenesená
hodnota (grid 0, 24,5 %), poměr (grid 1, zbytek, křivka 2.5 px; `top` v px = konec gridu 0 + 80 px + řádky nadpisu). Výška `#chart` je
1104 px (na telefonu 920 px). Název osy poměru je zároveň nadpis spodního grafu: 22 px
(na telefonu 15 px), zalamuje se ručně (`wrapText`, ECharts u názvu osy `width` ignoruje) podle šířky
grafu, a proto se při změně šířky okna graf znovu sestaví. Po načtení fontů (`document.fonts.ready`)
se graf vykreslí znovu, jinak by canvas zůstal s náhradním písmem. Popisky časové osy má
jen spodní grid 1.

| grid | obsah | yAxis |
|---|---|---|
| 0 (uprostřed) | Přenesená hodnota, Odměna těžařů, z toho nové BTC, z toho poplatky (index 1, vlevo, USD); Objem BTC (index 0, vpravo) | 0, 1 |
| 1 (dole) | Poměr těžaři / přenesená hodnota v % | 3 |
| 2 (nahoře) | Cena BTC | 2 |

- Osa BTC se zobrazí jen se zapnutou křivkou objemu BTC, USD osa jen se zapnutou
  aspoň jednou USD křivkou.
- Poměr se počítá z vyhlazených řad (`minerS / usdS`), tedy jako podíl průměrů, ne
  průměr denních poměrů. Stejně se počítá roční tabulka (podíl součtů).
- V lineárním měřítku má osa poměru strop `ratioCap = 10` (%), jinak by roky
  2009–2011 se stovkami procent zploštily zbytek. Hodnoty nad stropem se oříznou,
  tooltip ukazuje skutečnou hodnotu.
- V logaritmickém měřítku se nuly a záporné hodnoty mění na `null` (`pos()`).

### Výchozí stav

Lineární měřítko, vyhlazení 7D, rozsah ALL. Zapnuté: přenesená hodnota v USD, odměna
těžařů v USD, poměr, cena BTC. Vypnuté: objem v BTC, nové BTC, poplatky. Výchozí stav
je zapsaný na dvou místech, která musí sedět: proměnné `scale`, `win`, `visible`
v JS **a** atributy `checked` / `aria-pressed` v markupu.

## Konvence

- Nová křivka = barevný token (ve všech třech blocích) + checkbox v `#toggles`
  (`data-series` = `name` série) + klíč ve `visible` + série v `option()` + řádek
  v tooltipu.
- Při změně výpočtu uprav i text v sekci Metodika, ať popisuje skutečný výpočet.
- Grafy používají jednu osu na jednotku. Další veličina s jinou jednotkou patří do
  vlastního gridu, ne na další osu do existujícího.
- Stránka musí fungovat na šířce telefonu (~400 px) i ve světlém a tmavém motivu.
- Výchozí stránku ověř v prohlížeči (`open index.html`). Jen kontrola syntaxe nestačí:
  ukazuje, že skript jde spustit, ne že grafy vypadají správně.
