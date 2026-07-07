import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from selenium import webdriver
import pandas as pd
import time
import json
import random
import os  # Necesario para verificar si el archivo ya existe

# --- 1. DEFINIMOS LA FUNCIÓN EXTRAER ---
def extraer(driver, nombre_temp):
    # (Mantenemos tu lógica de extracción igual)
    tabla_clasificacion = driver.find_element(By.CLASS_NAME, "table-wrapper").get_attribute("outerHTML")
    soup = BeautifulSoup(tabla_clasificacion, "html.parser")
    equipos = {}
    
    for a in soup.find_all("tr")[1:]:
        celdas = a.find_all("td")
        if len(celdas) > 1:
            equipo = celdas[2].text.strip()
            equipos[equipo] = {"pos": celdas[0].text.strip()}
            equipos[equipo]["link"] = celdas[2].find("a")["href"]
            
            for celda in celdas[3:11]:
                clases_lista = celda.get("class", []) 
                clave = " ".join(clases_lista).strip()
                equipos[equipo][clave] = celda.text.strip()
            for celda in celdas[13:16]:
                clases_lista = celda.get("class", []) 
                clave = " ".join(clases_lista).strip()
                equipos[equipo][clave] = celda.text.strip()

    for equipo in list(equipos.keys()): 
        try: #if equipo != "AC Chievo Verona":
            print(f"  -> Extrayendo datos del equipo: {equipo}")
            driver.get(f"https://footystats.org{equipos[equipo]['link']}")
            
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[@id="h2h_content1"]/div/div/div[2]/div[3]/div[2]/div[1]')))

            temporada = driver.find_element(By.XPATH, '//*[@id="h2h_content1"]/div/div/div[2]/div[3]/div[2]/div[1]').text.split()[0]
            if temporada != nombre_temp:
                    driver.find_element(By.XPATH, '//*[@id="h2h_content1"]/div/div/div[2]/div[3]/div[2]/div[1]/i[1]').click()
                    selector = driver.find_element(By.XPATH, '//*[@id="h2h_content1"]/div/div/div[2]/div[3]/div[2]') 
                    
                    time.sleep(random.uniform(1.5, 3.5)) 
                    
                    selector2 = selector.find_element(By.CLASS_NAME, "dropdown-options")
                    opciones = selector2.find_elements(By.TAG_NAME, "button")
                    for opcion in opciones:
                        if opcion.text.strip() == nombre_temp:
                            opcion.click()
                            time.sleep(random.uniform(1.5, 3.5)) 
                            break

            caja_tabla = driver.find_element(By.XPATH, "//div[contains(@class, 'club-data-table-header')]/..")
            soup1 = BeautifulSoup(caja_tabla.get_attribute("outerHTML"), "html.parser")
            cabeceras = soup1.find("div", class_="club-data-table-header")
            conj_cabeceras1 = [c.text.strip() for c in cabeceras.find_all("div")[1:9]]
            filas = soup1.find_all("div", class_="club-data-table-row")[:2]
            
            for fila in filas:
                celdas = fila.find_all("div")
                if len(celdas) > 1: 
                    variable = celdas[0].text.strip().split()[0]
                    for i in range(1, min(9, len(celdas))):
                        if i-1 < len(conj_cabeceras1):
                            clave = conj_cabeceras1[i-1]
                            equipos[equipo][f"{variable} {clave}"] = celdas[i].text.strip()

            tablas = driver.find_elements(By.CSS_SELECTOR, '.row.cf.h2h-tabbed-wrapper.pt1e.mt1e.r-m0')
            for tabla in tablas:
                soup2 = BeautifulSoup(tabla.get_attribute("outerHTML"), "html.parser")
                conj_cabeceras2 = ["Overall", "Home", "Away"]
                filas2 = soup2.find_all("tr", class_="row")
                for fila in filas2:
                    celdas = fila.find_all("td")
                    if len(celdas) > 1:
                        variable = celdas[0].text.strip()
                        for i in range(1, len(celdas)):
                            if i-1 < len(conj_cabeceras2):
                                clave_extra = conj_cabeceras2[i-1]
                                equipos[equipo][f"{variable} {clave_extra}"] = celdas[i].text.strip()
            time.sleep(random.uniform(1.5, 3.5))
        except:
            pass

    return equipos


# --- 2. CÓDIGO MAIN ---
links_ligas = ["https://footystats.org/spain/la-liga", "https://footystats.org/england/premier-league",
                "https://footystats.org/germany/bundesliga","https://footystats.org/italy/serie-a", 
                "https://footystats.org/france/ligue-1" ]

nombre_archivo = "footystats_historico.csv"

options = uc.ChromeOptions()
options.add_argument('--window-size=1920,1080')
options.add_argument('--disable-gpu')
options.add_argument('--disable-dev-shm-usage')
driver = uc.Chrome(options=options, version_main=145)

try:
    for link in links_ligas: 
        liga = link.split("/")[-1]
        
        driver.get(link)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, "ul.drop-down li a")))
        
        enlaces_temporadas = ["2025/26"]
        elementos_temporadas = driver.find_elements(By.CSS_SELECTOR, "ul.drop-down li a")[:10]
        for elemento in elementos_temporadas:
            nombre_temporada = elemento.get_attribute("textContent").strip()
            enlaces_temporadas.append(nombre_temporada)
        num_temporadas = len(enlaces_temporadas)

        for i in range(num_temporadas):
            driver.get(link)
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, "drop-down-parent")))
            
            opcion = enlaces_temporadas[i]
            
            # Navegación a la temporada específica
            try:
                desplegable = driver.find_element(By.CLASS_NAME, "drop-down-parent")
                driver.execute_script("arguments[0].click();", desplegable)
                time.sleep(0.5) 
                nodos_temp = driver.find_elements(By.CSS_SELECTOR, "ul.drop-down li a")
                for nodo in nodos_temp:
                    if nodo.get_attribute("textContent").strip() == opcion:
                        driver.execute_script("arguments[0].click();", nodo)
                        break
            except Exception as e:
                print(f"Error intentando cambiar la temporada: {e}")

            print(f"\n=====================================")
            print(f"Cargando liga: {liga} | Temporada: {opcion}")
            print(f"=====================================")
            
            time.sleep(2.5) 
            
            # --- EXTRACCIÓN Y GUARDADO INMEDIATO ---
            equipos_de_esta_temporada = extraer(driver, opcion)
            
            if equipos_de_esta_temporada:
                lista_filas_temporada = []
                for equipo, stats in equipos_de_esta_temporada.items():
                    fila = {"Liga": liga, "Temporada": opcion, "Equipo": equipo}
                    fila.update(stats)
                    lista_filas_temporada.append(fila)
                
                df_temp = pd.DataFrame(lista_filas_temporada)
                
                # Guardado incremental:
                # Si el archivo NO existe, se crea con cabecera.
                # Si YA existe, se añaden los datos al final sin repetir cabecera.
                header_necesario = not os.path.exists(nombre_archivo)
                df_temp.to_csv("footystats_historico.csv", mode='a', index=False, header=header_necesario, encoding="utf-8-sig")
                
                print(f"✅ ¡Datos de {opcion} guardados automáticamente!")

finally:
    driver.quit()
    print("\nProceso finalizado.")