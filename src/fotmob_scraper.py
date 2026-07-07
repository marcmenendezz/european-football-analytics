"""
Scraper FotMob – 5 Grans Lligues Europees
=========================================
Cobreix: LaLiga, Serie A, Premier League, Bundesliga, Ligue 1
Estratègia:
  1. Obtenir llista d'equips per lliga via __NEXT_DATA__
  2. Per cada equip, obtenir plantilla
  3. Per cada jugador, capturar __NEXT_DATA__ + crides API (CDP)
  4. Guardar per lliga + fitxer global al final

Estimació: ~2.500 jugadors × ~3s = ~2h d'execució
"""

import json
import time
import os
import traceback
from pathlib import Path
from datetime import datetime

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ──────────────────────────────────────────────────────────────────
# CONFIGURACIÓ DE LLIGUES
# IDs de FotMob (estables, verificats)
# ──────────────────────────────────────────────────────────────────

LEAGUES = {
    "LaLiga": {
        "id": 87,
        "url_name": "laliga",
        "url": "https://www.fotmob.com/leagues/87/overview/laliga",
    },
    "SerieA": {
        "id": 55,
        "url_name": "serie-a",
        "url": "https://www.fotmob.com/leagues/55/overview/serie-a",
    },
    "PremierLeague": {
        "id": 47,
        "url_name": "premier-league",
        "url": "https://www.fotmob.com/leagues/47/overview/premier-league",
    },
    "Bundesliga": {
        "id": 54,
        "url_name": "bundesliga",
        "url": "https://www.fotmob.com/leagues/54/overview/bundesliga",
    },
    "Ligue1": {
        "id": 53,
        "url_name": "ligue-1",
        "url": "https://www.fotmob.com/leagues/53/overview/ligue-1",
    },
}

OUTPUT_DIR = Path("fotmob_output")
OUTPUT_DIR.mkdir(exist_ok=True)

SLEEP_BETWEEN_PLAYERS = 1.5   # segons entre jugadors
SLEEP_AFTER_PAGE_LOAD  = 2.0  # temps d'espera per crides API
MAX_RETRIES            = 2


# ──────────────────────────────────────────────────────────────────
# DRIVER
# ──────────────────────────────────────────────────────────────────

def build_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--blink-settings=imagesEnabled=false')
    options.add_argument('--log-level=3')
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-infobars')
    options.page_load_strategy = 'eager'
    options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    options.add_experimental_option("prefs", {
        "profile.managed_default_content_settings.images": 2,
        "profile.managed_default_content_settings.stylesheets": 2,
    })
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    driver.set_page_load_timeout(30)
    return driver


# ──────────────────────────────────────────────────────────────────
# UTILITATS
# ──────────────────────────────────────────────────────────────────

def _val(obj):
    if isinstance(obj, dict):
        for k in ('fallback', 'numberValue', 'value', 'key'):
            if obj.get(k) is not None:
                return obj[k]
    return obj


def get_next_data(driver) -> dict:
    try:
        el = driver.find_element(By.ID, "__NEXT_DATA__")
        return json.loads(el.get_attribute('innerHTML'))
    except Exception:
        return {}


def get_network_responses(driver, keywords: list) -> list:
    results = []
    try:
        raw_logs = driver.get_log('performance')
    except Exception:
        return results

    for entry in raw_logs:
        try:
            msg = json.loads(entry['message'])['message']
            if msg.get('method') != 'Network.responseReceived':
                continue
            resp_url = msg['params']['response']['url']
            if not any(kw in resp_url for kw in keywords):
                continue
            content_type = msg['params']['response'].get('mimeType', '')
            if 'json' not in content_type and 'javascript' not in content_type:
                continue
            request_id = msg['params']['requestId']
            try:
                body_raw = driver.execute_cdp_cmd(
                    'Network.getResponseBody', {'requestId': request_id}
                )
                body = json.loads(body_raw.get('body', '{}'))
                results.append({'url': resp_url, 'data': body})
            except Exception:
                pass
        except Exception:
            continue
    return results


# ──────────────────────────────────────────────────────────────────
# EXTRACCIÓ DE DADES
# ──────────────────────────────────────────────────────────────────

def extract_stats(obj: dict | list, prefix_override: str = None) -> dict:
    """
    Extreu recursivament totes les estadístiques d'un JSON de FotMob.
    Cobreix: playerInformation, topStats, statGroups, statsSection,
             seasonStats, stats planes, bioInformation.
    """
    stats: dict = {}

    def walk(o):
        if not isinstance(o, (dict, list)):
            return

        if isinstance(o, dict):

            # FITXA DE PERFIL
            if 'playerInformation' in o:
                for info in o['playerInformation']:
                    t = info.get('title') or info.get('key')
                    v = _val(info.get('value') or info.get('stat'))
                    if t:
                        stats[f"Perfil_{t}"] = v

            # TOP STATS
            for tk in ('topStatCards', 'topStats', 'highlightedStats'):
                if tk in o:
                    items = o[tk]
                    if isinstance(items, dict):
                        items = items.get('items', [])
                    if isinstance(items, list):
                        for item in items:
                            t = item.get('title') or item.get('name')
                            v = _val(item.get('stat') or item.get('value'))
                            if t:
                                stats[f"Top_{t}"] = v

            # STAT GROUPS
            if 'statGroups' in o and isinstance(o['statGroups'], list):
                for group in o['statGroups']:
                    cat = group.get('title') or group.get('name') or 'General'
                    for s in group.get('stats', []):
                        t = s.get('title') or s.get('name') or s.get('key')
                        v = _val(s.get('value') or s.get('stat') or s.get('statValue'))
                        if t:
                            stats[f"{cat}_{t}"] = v

            # STATS SECTION (estructura alternativa de l'API)
            if 'statsSection' in o and isinstance(o['statsSection'], dict):
                sec = o['statsSection']
                for sub in sec.get('items', sec.get('sections', [])):
                    grp = sub.get('title') or sub.get('name') or 'Stat'
                    for item in sub.get('items', sub.get('stats', [])):
                        t = item.get('title') or item.get('name') or item.get('key')
                        v = _val(item.get('value') or item.get('stat') or item.get('statValue'))
                        if t:
                            stats[f"{grp}_{t}"] = v

            # SEASON STATS (llista plana)
            if 'seasonStats' in o and isinstance(o['seasonStats'], list):
                for s in o['seasonStats']:
                    t = s.get('title') or s.get('name') or s.get('key')
                    v = _val(s.get('value') or s.get('stat'))
                    if t:
                        stats[f"Temporada_{t}"] = v

            # STATS PLANES
            if 'stats' in o and isinstance(o['stats'], list):
                for s in o['stats']:
                    if isinstance(s, dict):
                        t = s.get('title') or s.get('name') or s.get('key')
                        v = _val(s.get('value') or s.get('stat') or s.get('statValue'))
                        if t:
                            stats[f"Stat_{t}"] = v

            # BIO / PROFILE
            for bk in ('bioInformation', 'playerBio', 'playerProfile'):
                if bk in o:
                    src = o[bk]
                    if isinstance(src, dict):
                        src = [src]
                    if isinstance(src, list):
                        for item in src:
                            if isinstance(item, dict):
                                t = item.get('title') or item.get('key')
                                v = _val(item.get('value') or item.get('stat'))
                                if t:
                                    stats[f"Perfil_{t}"] = v

            for v in o.values():
                walk(v)

        elif isinstance(o, list):
            for item in o:
                walk(item)

    # Punt d'entrada: props.pageProps o directament l'arrel
    root = obj.get('props', {}).get('pageProps', obj) if isinstance(obj, dict) else obj
    walk(root)
    return stats


# ──────────────────────────────────────────────────────────────────
# OBTENIR EQUIPS D'UNA LLIGA
# ──────────────────────────────────────────────────────────────────

def get_teams(driver, league: dict) -> list[dict]:
    """Retorna llista de {id, name, url_slug} dels equips de la lliga."""
    print(f"  📋 Llegint equips de {league['url_name']}...")
    driver.get(league['url'])

    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "__NEXT_DATA__"))
        )
    except Exception:
        print("    ⚠ Timeout llegint equips")
        return []

    data = get_next_data(driver)
    teams = []

    def find_teams(obj):
        if isinstance(obj, dict):
            # FotMob posa els equips a 'table' o 'standings' o 'teams'
            for key in ('table', 'standings', 'teams', 'allTeams'):
                if key in obj and isinstance(obj[key], list):
                    for item in obj[key]:
                        # Pot ser llista de llistes (grups) o llista d'equips
                        if isinstance(item, list):
                            for team in item:
                                if isinstance(team, dict) and 'id' in team and 'name' in team:
                                    teams.append({
                                        'id': str(team['id']),
                                        'name': team.get('shortName') or team['name'],
                                        'full_name': team['name'],
                                    })
                        elif isinstance(item, dict) and 'id' in item and 'name' in item:
                            teams.append({
                                'id': str(item['id']),
                                'name': item.get('shortName') or item['name'],
                                'full_name': item['name'],
                            })
            for v in obj.values():
                find_teams(v)
        elif isinstance(obj, list):
            for i in obj:
                find_teams(i)

    find_teams(data)

    # Eliminar duplicats per id
    seen = set()
    unique = []
    for t in teams:
        if t['id'] not in seen:
            seen.add(t['id'])
            unique.append(t)

    return unique


# ──────────────────────────────────────────────────────────────────
# OBTENIR PLANTILLA D'UN EQUIP
# ──────────────────────────────────────────────────────────────────

def get_squad(driver, team: dict) -> list[dict]:
    """Retorna llista de {id, name} dels jugadors de l'equip."""
    # Construïm un slug a partir del nom (FotMob accepta qualsevol slug)
    slug = team['full_name'].lower().replace(' ', '-').replace("'", '').replace('.', '')
    url = f"https://www.fotmob.com/teams/{team['id']}/squad/{slug}"

    for attempt in range(MAX_RETRIES):
        try:
            driver.get(url)
            WebDriverWait(driver, 12).until(
                EC.presence_of_element_located((By.ID, "__NEXT_DATA__"))
            )
            data = get_next_data(driver)
            break
        except Exception:
            if attempt < MAX_RETRIES - 1:
                time.sleep(2)
            else:
                return []

    jugadors = []

    def find_squad(obj):
        if isinstance(obj, dict):
            for key in ('squad', 'squadData', 'teamData'):
                if key in obj and isinstance(obj[key], list) and obj[key]:
                    if isinstance(obj[key][0], dict) and 'members' in obj[key][0]:
                        return obj[key]
            for v in obj.values():
                r = find_squad(v)
                if r:
                    return r
        elif isinstance(obj, list):
            for i in obj:
                r = find_squad(i)
                if r:
                    return r
        return None

    raw = find_squad(data)
    if not raw:
        return []

    for seccio in raw:
        if seccio.get('title', '').lower() in ('coach', 'entrenador', 'coaches', 'manager'):
            continue
        for member in seccio.get('members', []):
            jugadors.append({
                'id': str(member['id']),
                'name': member['name'],
                'position': member.get('role') or member.get('position') or '',
            })

    return jugadors


# ──────────────────────────────────────────────────────────────────
# SCRAPE D'UN JUGADOR
# ──────────────────────────────────────────────────────────────────

def scrape_player(driver, p_id: str) -> dict:
    api_keywords = [f'/players/{p_id}', 'playerStats', 'player-stats', 'seasonstat']
    dades: dict = {}

    for url_suffix in ('/stats', '/'):
        url = f"https://www.fotmob.com/players/{p_id}{url_suffix}"
        try:
            driver.execute_cdp_cmd('Network.enable', {})
            driver.get(url)
            WebDriverWait(driver, 12).until(
                EC.presence_of_element_located((By.ID, "__NEXT_DATA__"))
            )
            time.sleep(SLEEP_AFTER_PAGE_LOAD)

            # __NEXT_DATA__
            nd = get_next_data(driver)
            dades.update(extract_stats(nd))

            # Respostes API capturades
            for resp in get_network_responses(driver, api_keywords):
                dades.update(extract_stats(resp['data']))

            if len(dades) >= 15:
                break

        except Exception:
            continue

    return dades


# ──────────────────────────────────────────────────────────────────
# GUARDAT INCREMENTAL
# ──────────────────────────────────────────────────────────────────

def save_league(league_name: str, maestro: dict):
    """Guarda JSON + CSV d'una lliga."""
    base = OUTPUT_DIR / league_name
    with open(f"{base}.json", "w", encoding="utf-8") as f:
        json.dump(maestro, f, indent=2, ensure_ascii=False)

    df = pd.DataFrame.from_dict(maestro, orient='index')
    df.index.name = 'Jugador'
    df.sort_index(axis=1, inplace=True)
    df.to_csv(f"{base}.csv", encoding='utf-8-sig')
    return df


def save_global(all_data: dict):
    """Combina totes les lligues en un sol fitxer."""
    with open(OUTPUT_DIR / "totes_les_lligues.json", "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)

    df = pd.DataFrame.from_dict(
        {k: v for league in all_data.values() for k, v in league.items()},
        orient='index'
    )
    df.index.name = 'Jugador'
    df.sort_index(axis=1, inplace=True)
    df.to_csv(OUTPUT_DIR / "totes_les_lligues.csv", encoding='utf-8-sig')
    print(f"\n📦 Fitxer global: {len(df)} jugadors, {len(df.columns)} columnes")


# ──────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────

def run():
    print("=" * 60)
    print("  FotMob Scraper – 5 Grans Lligues")
    print(f"  Inici: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)

    # Comprovem si hi ha progrés previ (reprendre si es va interrompre)
    progress_file = OUTPUT_DIR / "progress.json"
    completed_leagues = set()
    if progress_file.exists():
        with open(progress_file) as f:
            completed_leagues = set(json.load(f).get('done', []))
        if completed_leagues:
            print(f"\n▶ Reprenent des del punt anterior. Ja completades: {completed_leagues}")

    driver = build_driver()
    driver.execute_cdp_cmd('Network.enable', {})

    all_data: dict = {}

    # Carregar dades ja guardades
    for lg_name in completed_leagues:
        p = OUTPUT_DIR / f"{lg_name}.json"
        if p.exists():
            with open(p) as f:
                all_data[lg_name] = json.load(f)

    try:
        for league_name, league_cfg in LEAGUES.items():
            if league_name in completed_leagues:
                print(f"\n⏭  {league_name} ja completada, saltant...")
                continue

            print(f"\n{'─'*60}")
            print(f"  ⚽ LLIGA: {league_name}")
            print(f"{'─'*60}")

            league_data: dict = {}   # nom_jugador → stats
            errors_equip = []

            # ── Equips ──────────────────────────────────────────────
            teams = get_teams(driver, league_cfg)
            if not teams:
                print(f"  ❌ No s'han trobat equips per a {league_name}")
                continue
            print(f"  ✅ {len(teams)} equips trobats\n")

            # ── Per cada equip ───────────────────────────────────────
            for t_idx, team in enumerate(teams, 1):
                t_name = team['full_name']
                print(f"  [{t_idx:02d}/{len(teams)}] {t_name}")

                squad = get_squad(driver, team)
                if not squad:
                    print(f"        ⚠ Plantilla buida")
                    errors_equip.append(t_name)
                    continue

                print(f"        {len(squad)} jugadors")

                # ── Per cada jugador ─────────────────────────────────
                for p in squad:
                    p_id, p_name = p['id'], p['name']
                    print(f"        · {p_name}...", end=" ", flush=True)

                    # Saltar si ja l'hem processat (pot passar amb cedits)
                    if p_name in league_data:
                        print("ja processat")
                        continue

                    for attempt in range(MAX_RETRIES):
                        try:
                            dades = scrape_player(driver, p_id)
                            # Afegim metadades
                            dades['_equip'] = t_name
                            dades['_lliga'] = league_name
                            dades['_posicio'] = p.get('position', '')
                            league_data[p_name] = dades
                            print(f"✔ {len(dades)-3} stats")
                            break
                        except Exception as e:
                            if attempt < MAX_RETRIES - 1:
                                print(f"reintent...", end=" ", flush=True)
                                time.sleep(3)
                            else:
                                print(f"⚠ error")

                    time.sleep(SLEEP_BETWEEN_PLAYERS)

                # Guardat incremental per equip (per si peta a mig camí)
                save_league(f"{league_name}_parcial", league_data)

            # ── Guardar lliga completa ───────────────────────────────
            df_league = save_league(league_name, league_data)
            all_data[league_name] = league_data

            # Marcar lliga com completada
            completed_leagues.add(league_name)
            with open(progress_file, 'w') as f:
                json.dump({'done': list(completed_leagues)}, f)

            print(f"\n  ✅ {league_name} completada:")
            print(f"     Jugadors: {len(league_data)}")
            print(f"     Columnes: {len(df_league.columns)}")
            if errors_equip:
                print(f"     Errors:   {errors_equip}")

        # ── Fitxer global final ──────────────────────────────────────
        print(f"\n{'='*60}")
        save_global(all_data)
        print(f"\n🏁 Procés completat: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print(f"   Fitxers a: {OUTPUT_DIR.resolve()}/")

    except KeyboardInterrupt:
        print("\n\n⛔ Interromput per l'usuari. Guardant progrés parcial...")
        save_global(all_data)

    except Exception as e:
        print(f"\n💥 Error inesperat: {e}")
        traceback.print_exc()
        save_global(all_data)

    finally:
        driver.quit()


if __name__ == "__main__":
    run()