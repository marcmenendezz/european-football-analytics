import time
import random
import os
import csv
import re
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium_stealth import stealth
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- CONFIGURACIÓN ---
CARPETA_SALIDA = "data_fbref_completo"
ARCHIVO_STATS = f"{CARPETA_SALIDA}/stats_global_15_24.csv"
ARCHIVO_DICCIONARIO = f"{CARPETA_SALIDA}/diccionario_variables.csv"
ARCHIVO_FIXTURES = f"{CARPETA_SALIDA}/fixtures_global_15_24.csv"
diccionario_creado = False

if not os.path.exists(CARPETA_SALIDA): 
    os.makedirs(CARPETA_SALIDA)

def extraer_datos_tabla(tabla, lista_ids, lista_nombres, lista_mapeo, capturar_explicacion):
    """
    Analiza el encabezado de la tabla para obtener los IDs de datos y sus nombres.
    """
    if not tabla:
        return
    
    # Buscamos las celdas de la fila de encabezado (usualmente la última del thead)
    header_cells = tabla.find_elements(By.CSS_SELECTOR, "thead tr:last-child th")
    
    for cell in header_cells:
        data_stat = cell.get_attribute("data-stat")
        nombre_visible = cell.text.strip()
        explicacion = cell.get_attribute("title") or "Sin descripción"
        
        # Ignoramos columnas que ya tenemos o que son básicas (jugador, edad, etc.)
        columnas_ignoradas = ['ranker', 'player', 'nationality', 'position', 'team', 'age', 'birth_year']
        
        if data_stat not in columnas_ignoradas and data_stat not in lista_ids:
            lista_ids.append(data_stat)
            lista_nombres.append(nombre_visible)
            
            if capturar_explicacion:
                lista_mapeo.append([nombre_visible, explicacion])

def extract_scores_fixtures(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table', {'id': 'matchlogs_for'}) # ID común para esta tabla
    
    if not table:
        # Intento alternativo si el ID varía
        table = soup.select_one('table[class*="stats_table"]')

    data = []
    # Buscamos las filas del cuerpo de la tabla
    rows = table.find('tbody').find_all('tr')

    for row in rows:
        # Saltamos filas de separación (como las que dividen meses)
        if row.get('class') and 'spacer' in row.get('class'):
            continue
            
        cells = row.find_all(['th', 'td'])
        if len(cells) > 0:
            entry = {
                'Date': row.find('th', {'data-stat': 'date'}).text.strip() if row.find('th', {'data-stat': 'date'}) else None,
                'Time': row.find('td', {'data-stat': 'start_time'}).text.strip() if row.find('td', {'data-stat': 'start_time'}) else None,
                'Comp': row.find('td', {'data-stat': 'comp'}).text.strip() if row.find('td', {'data-stat': 'comp'}) else None,
                'Round': row.find('td', {'data-stat': 'round'}).text.strip() if row.find('td', {'data-stat': 'round'}) else None,
                'Day': row.find('td', {'data-stat': 'day'}).text.strip() if row.find('td', {'data-stat': 'day'}) else None,
                'Venue': row.find('td', {'data-stat': 'venue'}).text.strip() if row.find('td', {'data-stat': 'venue'}) else None,
                'Result': row.find('td', {'data-stat': 'result'}).text.strip() if row.find('td', {'data-stat': 'result'}) else None,
                'GF': row.find('td', {'data-stat': 'goals_for'}).text.strip() if row.find('td', {'data-stat': 'goals_for'}) else None,
                'GA': row.find('td', {'data-stat': 'goals_against'}).text.strip() if row.find('td', {'data-stat': 'goals_against'}) else None,
                'Opponent': row.find('td', {'data-stat': 'opponent'}).text.strip() if row.find('td', {'data-stat': 'opponent'}) else None,
                'Possession': row.find('td', {'data-stat': 'possession'}).text.strip() if row.find('td', {'data-stat': 'possession'}) else None,
                'Attendance': row.find('td', {'data-stat': 'attendance'}).text.strip() if row.find('td', {'data-stat': 'attendance'}) else None,
                'Captain': row.find('td', {'data-stat': 'captain'}).text.strip() if row.find('td', {'data-stat': 'captain'}) else None,
                'Formation': row.find('td', {'data-stat': 'formation'}).text.strip() if row.find('td', {'data-stat': 'formation'}) else None,
                'Referee': row.find('td', {'data-stat': 'referee'}).text.strip() if row.find('td', {'data-stat': 'referee'}) else None
            }
            data.append(entry)
            
    return pd.DataFrame(data)

def configurar_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    driver = webdriver.Chrome(options=options)
    stealth(driver, languages=["en-US", "en"], vendor="Google Inc.", platform="Win32", webgl_vendor="Intel Inc.", renderer="Intel Iris OpenGL Engine", fix_hairline=True)
    return driver

def esperar_tabla_o_captcha(driver, selector):
    try:
        # Espera un poco más por si hay lag en tablas secundarias
        return WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
    except:
        print(f"\n⚠️ TABLA {selector} NO DETECTADA. Verifica Captcha o carga de página.")
        return WebDriverWait(driver, 600).until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))

driver = configurar_driver()

urls_ligas = ["https://fbref.com/en/comps/9/Premier-League-Stats",
              "https://fbref.com/en/comps/11/Serie-A-Stats","https://fbref.com/en/comps/20/Bundesliga-Stats",
              "https://fbref.com/en/comps/13/Ligue-1-Stats"]

todos_los_equipos = []

for url_base in urls_ligas:
    url_actual = url_base
    a = 10
    while a > 0:
        driver.get(url_actual) # <--- CAMBIADO: Antes tenías url_base
        tabla_liga = esperar_tabla_o_captcha(driver, "table.stats_table")
        
        # Extraer los equipos de la temporada actual
        enlaces = tabla_liga.find_elements(By.CSS_SELECTOR, "td[data-stat='team'] a")
        for enlace in enlaces:
            href = enlace.get_attribute("href")
            if href not in todos_los_equipos:
                todos_los_equipos.append(href)
        
        # BUSCAR EL BOTÓN DE TEMPORADA ANTERIOR
        try:
            # Selector más robusto para el botón 'Previous Season'
            boton_previo = driver.find_element(By.CSS_SELECTOR, "a.button2.prev")
            url_actual = boton_previo.get_attribute("href")
            print(f"Retrocediendo a: {url_actual}")
        except:
            print(f"No se encontraron más temporadas previas para esta liga.")
            break 
            
        a -= 1
        time.sleep(random.uniform(3, 5)) 

for enlace_equipo in todos_los_equipos:
    try:
        driver.get(enlace_equipo)
        
        try:
    # FBRef tiene una jerarquía de enlaces arriba: Home > Comps > Liga > Equipo
    # El tercer o cuarto enlace suele ser el nombre de la competición
            liga_element = driver.find_element(By.XPATH, "//div[@id='meta']//a[contains(@href, '/comps/')]")
            liga_nombre = liga_element.text.strip()
        except:
            liga_nombre = "Desconocida"
        # 1. LOCALIZAR TABLAS (Standard y Miscellaneous)
        # Usamos un selector que sea flexible con los IDs
        t_std = esperar_tabla_o_captcha(driver, "table[id*='stats_standard']")
        
        # Scroll suave para asegurar carga de elementos dinámicos
        driver.execute_script("window.scrollTo(0, 800);")
        time.sleep(1) 
        
        try:
            t_misc = esperar_tabla_o_captcha(driver, "table[id*='stats_misc']")
        except:
            t_misc = None # Por si alguna temporada antigua no tiene tabla misc

        # Extraer Temporada y Equipo del H1
        h1_text = driver.find_element(By.TAG_NAME, "h1").text
        # Buscamos el patrón 2023-2024 o 2023
        match_temp = re.search(r'\d{4}-\d{4}', h1_text)
        temporada = match_temp.group(0) if match_temp else "N/A"
        equipo_nombre = h1_text.split(temporada)[1].replace("Stats", "").strip()
        
        print(f"📊 Procesando: {equipo_nombre} | {temporada}")

        # 2. GESTIÓN DE COLUMNAS (Solo se ejecuta profundamente la primera vez)
        col_ids = []
        col_names = []
        mapeo_explicaciones = []

        # Extraer IDs de columnas de ambas tablas para el mapeo
        extraer_datos_tabla(t_std, col_ids, col_names, mapeo_explicaciones, not diccionario_creado)
        if t_misc:
            extraer_datos_tabla(t_misc, col_ids, col_names, mapeo_explicaciones, not diccionario_creado)

        if not diccionario_creado:
            with open(ARCHIVO_DICCIONARIO, 'w', newline='', encoding='utf-8-sig') as f_dict:
                writer_dict = csv.writer(f_dict, delimiter=';')
                writer_dict.writerow(["Variable", "Explicacion"])
                writer_dict.writerows([["League", "Liga"], ["Team", "Equipo"], ["Season", "Temporada"]])
                writer_dict.writerows(mapeo_explicaciones)
                writer_dict.writerows([["Weekly Wages", "Sueldo Semanal"], ["Annual Wages", "Sueldo Anual"]])
            diccionario_creado = True
        try:
            # Obtenemos el HTML actual para BeautifulSoup
            html_pagina = driver.page_source
            df_fixtures = extract_scores_fixtures(html_pagina)
            
            if not df_fixtures.empty:
                # Añadimos info de contexto para saber de qué equipo son estos partidos
                df_fixtures.insert(0, 'Season', temporada)
                df_fixtures.insert(0, 'Team', equipo_nombre)
                df_fixtures.insert(0, 'League', liga_nombre)
                
                # Guardamos en un CSV aparte (modo 'a' de append)
                file_exists_fixtures = os.path.isfile(ARCHIVO_FIXTURES)
                df_fixtures.to_csv(ARCHIVO_FIXTURES, mode='a', index=False, 
                                 header=not file_exists_fixtures, sep=';', encoding='utf-8-sig')
                print(f"✅ Partidos guardados para {equipo_nombre}")
        except Exception as e_fix:
            print(f"⚠️ Error extrayendo fixtures de {equipo_nombre}: {e_fix}")
        # ---------------------------------------------------------

        # 1. LOCALIZAR TABLAS (Standard y Miscellaneous)
        t_std = esperar_tabla_o_captcha(driver, "table[id*='stats_standard']")
        # 3. EXTRAER JUGADORES
        datos_jugadores = {}

        # Datos de Tabla Standard
        for f in t_std.find_elements(By.CSS_SELECTOR, "tbody tr"):
            classes = f.get_attribute("class") or ""
            if "thead" in classes or "spacer" in classes: continue
            
            try:
                nombre = f.find_element(By.CSS_SELECTOR, "[data-stat='player']").text.strip()
                if not nombre: continue
                
                # Inicializamos fila: Liga, Equipo, Temporada
                fila = [liga_nombre, equipo_nombre, temporada, nombre]
                
                for cid in col_ids:
                    try:
                        val = f.find_element(By.CSS_SELECTOR, f"[data-stat='{cid}']").text.strip()
                        fila.append(val if val != "" else "0")
                    except:
                        fila.append("SKIP")
                datos_jugadores[nombre] = fila
            except: continue

        # Datos de Tabla Miscellaneous (Completar los 'SKIP')
        if t_misc:
            for f in t_misc.find_elements(By.CSS_SELECTOR, "tbody tr"):
                if "thead" in (f.get_attribute("class") or ""): continue
                try:
                    nombre = f.find_element(By.CSS_SELECTOR, "[data-stat='player']").text.strip()
                    if nombre in datos_jugadores:
                        for i, cid in enumerate(col_ids):
                            # El índice es i+3 porque los 3 primeros son Liga, Equipo, Temp
                            if datos_jugadores[nombre][i+3] == "SKIP":
                                try:
                                    val = f.find_element(By.CSS_SELECTOR, f"[data-stat='{cid}']").text.strip()
                                    datos_jugadores[nombre][i+3] = val if val != "" else "0"
                                except:
                                    datos_jugadores[nombre][i+3] = "0"
                except: continue

        # 4. SALARIOS (Opcional, FBRef no tiene salarios para todas las temporadas/ligas)
        try:
            link_wages = driver.find_element(By.XPATH, "//a[contains(@href, '/wages/')]")
            url_wages = link_wages.get_attribute("href")
            
            # Guardamos la URL actual para volver si es necesario
            url_equipo_principal = driver.current_url 
            
            driver.get(url_wages)
            t_w = esperar_tabla_o_captcha(driver, "table#wages")
            
            for fw in t_w.find_elements(By.CSS_SELECTOR, "tbody tr"):

                try:

                    n_w = fw.find_element(By.CSS_SELECTOR, "[data-stat='player']").text.strip()

                    if n_w in datos_jugadores:

                        ws = re.sub(r'[^\d]', '', fw.find_element(By.CSS_SELECTOR, "[data-stat='weekly_wages']").text.split('(')[0])

                        wa = re.sub(r'[^\d]', '', fw.find_element(By.CSS_SELECTOR, "[data-stat='annual_wages']").text.split('(')[0])

                        datos_jugadores[n_w] += [ws or "0", wa or "0"]

                except: continue

        except:

            # Si no hay salarios, añadimos "0" al final para mantener consistencia de columnas

            for nombre in datos_jugadores:

                datos_jugadores[nombre] += ["0", "0"]

        # 5. GUARDADO FINAL
        header_final = ["League", "Team", "Season", "Player"] + col_names + ["Weekly Wages", "Annual Wages"]
        file_exists = os.path.isfile(ARCHIVO_STATS)
        
        with open(ARCHIVO_STATS, 'a', newline='', encoding='utf-8-sig') as f_out:
            writer = csv.writer(f_out, delimiter=';')
            if not file_exists: 
                writer.writerow(header_final)
            
            for d in datos_jugadores.values():
                # Limpieza de seguridad
                procesado = [x if x != "SKIP" else "0" for x in d]
                # Rellenar si faltan columnas por desajustes de tablas
                while len(procesado) < len(header_final):
                    procesado.append("0")
                writer.writerow(procesado)

        # Respetar el sitio para evitar baneos
        time.sleep(random.uniform(6, 10))

    except Exception as e:
        print(f"❌ Error crítico en enlace {enlace_equipo}: {e}")
        continue