# Web Scrapping Base De Datos

import time
import collections
import pandas as pd 
import seaborn as sns 
from selenium import webdriver
import matplotlib.pyplot as plt
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from bs4 import BeautifulSoup
import json
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def aceptar_cookies():
    try:
        aceptar = driver.find_element(By.XPATH, "//*[@id='cmpwelcomebtnyes']/a")
        aceptar.click()
    except:
        pass

def obtener_links_liga(url, links):
    driver = webdriver.Chrome()
    driver.maximize_window() 
    driver.get(url)
    time.sleep(2)
    tabla = driver.find_element(By.CLASS_NAME, "league-stats-table__standing-teams").get_attribute("outerHTML")
    soup = BeautifulSoup(tabla, "html.parser")
    for a in soup.find_all("a", href=True):
        links.append(a["href"])

    return links


# 1 vs 1

links = []
links_ligas = ["https://one-versus-one.com/en/league-stats/laliga/standings", 
              "https://one-versus-one.com/en/league-stats/premier-league/standings", 
              "https://one-versus-one.com/en/league-stats/bundesliga/standings", 
              "https://one-versus-one.com/en/league-stats/serie-a/standings", 
              "https://one-versus-one.com/en/league-stats/ligue-1/standings"]

time.sleep(2)



for url in links_ligas:
    links = obtener_links_liga(url, links)

dic_equipos_24_25 = {}
dic_equipos_25_26 = {}
dic_explicaciones = {}
ascendidos = ["Levante-Ud", "elche", "Real-Oviedo", "FC-Burnley", "leeds-united", "Afc-Sunderland", "u.s.-sassuolo","cremonese", "Pisa-Sporting-Club", "koln", "Hamburger-Sv", "FC-Metz", "Paris-Fc", "lorient"]


for i,link in enumerate(links):
    driver = webdriver.Chrome()
    driver.maximize_window()
    equipo = link.split("/")[-1]
    dic_equipos_25_26[equipo] = {}
    dic_equipos_24_25[equipo] = {}
    driver.get(link)
    print(link)
    time.sleep(3)
    aceptar_cookies()

    analyse = driver.find_element(By.XPATH, "//*[@id='tabs-hero']/div[2]/span").click()
    
    time.sleep(3)
    aceptar_cookies()
    
    wait = WebDriverWait(driver, 10)
    
    boton90 = wait.until(EC.element_to_be_clickable((By.XPATH, "/html/body/div[3]/main/div/div[7]/div[2]/div[2]/div/div/div[2]/span")))  
    driver.execute_script("arguments[0].click();", boton90)

    time.sleep(3)

    tabla_elemento = wait.until(EC.presence_of_element_located((By.XPATH, "/html/body/div[3]/main/div/div[7]/div[2]/div[3]/table")))
    tabla_arriba = tabla_elemento.get_attribute("outerHTML")
    soup = BeautifulSoup(tabla_arriba, "html.parser")
    tabla = soup.find("table", class_="key-stats__table")
    filas = tabla.find_all("tr")
    for fila in filas:
        celdas = fila.find_all("td")
        if len(celdas) >= 2:     
            estadistica =celdas[0].find("span",class_= "model-name__text text-14 font-normal").get_text(strip=True)
            valor = celdas[1].get_text(strip=True)
            if estadistica:
                dic_equipos_25_26[equipo][estadistica] = valor
            if i == 0:
                    span_tooltip = celdas[0].find("span", class_=lambda x: x and "model-name__tooltip" in x)
                    explicacion = span_tooltip.get_text(strip=True) if span_tooltip else "Sin explicación disponible."
                    dic_explicaciones[estadistica] = explicacion
    
    tabla_grande2 = driver.find_element(By.XPATH, "/html/body/div[3]/main/div/div[7]/div[7]")
    
    boton_90_span = wait.until(lambda d: tabla_grande2.find_element(By.CSS_SELECTOR, "div[data-id='1'] span"))
    driver.execute_script("arguments[0].click();", boton_90_span)
    tabla_arriba2 = tabla_grande2.find_element(By.XPATH, "/html/body/div[3]/main/div/div[7]/div[7]/div[3]/div[2]").get_attribute("outerHTML")
    soup = BeautifulSoup(tabla_arriba2, "html.parser")
    filas = soup.find_all("tr")[4:]
    for fila in filas:
        celdas = fila.find_all("td")
        if len(celdas) >= 2:     
            estadistica =celdas[0].find("span",class_= "model-name__text text-14 font-normal").get_text(strip=True)
            valor = celdas[1].get_text(strip=True)
            if estadistica:
                dic_equipos_25_26[equipo][estadistica] = valor
            if i == 0:
                    span_tooltip = celdas[0].find("span", class_=lambda x: x and "model-name__tooltip" in x)
                    explicacion = span_tooltip.get_text(strip=True) if span_tooltip else "Sin explicación disponible."
                    dic_explicaciones[estadistica] = explicacion

    time.sleep(2)

    wait = WebDriverWait(driver, 10)
    if equipo not in ascendidos:
        try:
                # Buscamos el desplegable y seleccionamos el año anterior
                desplegable = wait.until(EC.presence_of_element_located((By.NAME, "season")))
                Select(desplegable).select_by_value("https://one-versus-one.com/change-season/24")
                
                time.sleep(4)

                # ==========================================
                # 3. EXTRACCIÓN TEMPORADA 24/25
                # ==========================================

                # Como la página se ha refrescado, volvemos a la pestaña 'Resumen'.
                aceptar_cookies()

                analyse = driver.find_element(By.XPATH, "//*[@id='tabs-hero']/div[2]/span").click()
                
                time.sleep(3)
                aceptar_cookies()
                
                wait = WebDriverWait(driver, 10)
                
                boton90 = wait.until(EC.element_to_be_clickable((By.XPATH, "/html/body/div[3]/main/div/div[7]/div[2]/div[2]/div/div/div[2]/span")))  
                driver.execute_script("arguments[0].click();", boton90)

                time.sleep(2)

                tabla_elemento = wait.until(EC.presence_of_element_located((By.XPATH, "/html/body/div[3]/main/div/div[7]/div[2]/div[3]/table")))
                tabla_arriba = tabla_elemento.get_attribute("outerHTML")
                soup = BeautifulSoup(tabla_arriba, "html.parser")
                tabla = soup.find("table", class_="key-stats__table")
                filas = tabla.find_all("tr")
                for fila in filas:
                    celdas = fila.find_all("td")
                    if len(celdas) >= 2:     
                        estadistica =celdas[0].find("span",class_= "model-name__text text-14 font-normal").get_text(strip=True)
                        valor = celdas[1].get_text(strip=True)
                        if estadistica:
                            dic_equipos_24_25[equipo][estadistica] = valor

                
                tabla_grande2 = driver.find_element(By.XPATH, "/html/body/div[3]/main/div/div[7]/div[7]")
                
                boton_90_span = wait.until(lambda d: tabla_grande2.find_element(By.CSS_SELECTOR, "div[data-id='1'] span"))
                driver.execute_script("arguments[0].click();", boton_90_span)
                tabla_arriba2 = tabla_grande2.find_element(By.XPATH, "/html/body/div[3]/main/div/div[7]/div[7]/div[3]/div[2]").get_attribute("outerHTML")
                soup = BeautifulSoup(tabla_arriba2, "html.parser")
                filas = soup.find_all("tr")[4:]
                for fila in filas:
                    celdas = fila.find_all("td")
                    if len(celdas) >= 2:     
                        estadistica =celdas[0].find("span",class_= "model-name__text text-14 font-normal").get_text(strip=True)
                        valor = celdas[1].get_text(strip=True)
                        if estadistica:
                            dic_equipos_24_25[equipo][estadistica] = valor
        
                time.sleep(2)

        except Exception as e:
                print(f" Error al cambiar a la temporada 24/25 para {equipo}: {e}")
    else:
         dic_equipos_24_25[equipo] = {estadistica: None for estadistica in dic_equipos_25_26[equipo].keys()}
    driver.quit()
    time.sleep(2)
   

# print(dic_equipos_25_26)
# print(dic_equipos_24_25)
# print(dic_explicaciones)


# Convertir el diccionario de explicaciones a un DataFrame de Pandas
df_explicaciones = pd.DataFrame(list(dic_explicaciones.items()), columns=['Métrica', 'Explicación'])

# Guardarlo como CSV

df_explicaciones.to_csv("/Users/maaarc14/Desktop/explicaciones_metricas.csv", index=False, encoding='utf-8-sig')
print("✅ CSV de explicaciones guardado.")


# 1. Convertir los diccionarios a DataFrames. 
# La orientación 'index' significa que las llaves (los equipos) serán las filas.
df_25_26 = pd.DataFrame.from_dict(dic_equipos_25_26, orient='index')
df_24_25 = pd.DataFrame.from_dict(dic_equipos_24_25, orient='index')

# 2. Añadir la columna de la temporada a cada uno 
df_25_26['Temporada'] = '2025/2026'
df_24_25['Temporada'] = '2024/2025'

# 3. Mover el nombre del equipo a una columna normal
df_25_26 = df_25_26.reset_index().rename(columns={'index': 'Equipo'})
df_24_25 = df_24_25.reset_index().rename(columns={'index': 'Equipo'})

# 4. Unir ambos DataFrames 
df_final_equipos = pd.concat([df_25_26, df_24_25], ignore_index=True)

# 5. Reordenar las columnas para que 'Equipo' y 'Temporada' estén al principio
columnas = ['Equipo', 'Temporada'] + [col for col in df_final_equipos.columns if col not in ['Equipo', 'Temporada']]
df_final_equipos = df_final_equipos[columnas]

# 6. Guardar en CSV
df_final_equipos.to_csv("/Users/maaarc14/Desktop/estadisticas_top5_europa.csv", index=False, encoding='utf-8-sig')
print("✅ CSV de estadísticas guardado con éxito.")





