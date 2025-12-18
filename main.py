# -------------------------
# IMPORTS
# -------------------------
# Módulos de la biblioteca estándar
import os # Interacción con el sistema operativo (Archivos directorios, rutas, etc)(comprobar si existe 'credentials.txt', escribir/leer archivos, etc.)
import time # Pausas y mediciones de tiempo de ejecución
import random # Genera valores aleatorios - Usado para generar retardos aleatorios para simular comportamientos humanos

# Bibliotecas externas
#manipulación de datos tabulares (Excel, CSV, etc.). - DataFrames
import pandas as pd # Manipulación de dataframes y lectura/escritura de Excel
#cálculos matemáticos y numéricos rápidos sobre grandes arreglos de datos.
import numpy as np # Operaciones numéricas y matemáticas (p.ej. log10 para Benford)
#crear gráficos (barras, líneas, tablas, figuras, etc.)
import matplotlib.pyplot as plt # Creación de gráficas y tablas para el PDF
#controlar los “ticks” o marcas de los ejes de los gráficos.
from matplotlib import ticker # Utilidades para controlar ticks en ejes
#guardar múltiples gráficos en un solo archivo PDF.
from matplotlib.backends.backend_pdf import PdfPages # Guardar varias figuras en un solo archivo PDF

# Selenium: automatización de navegador para hacer scraping de Instagram
from selenium import webdriver
# especificar el tipo de selector al buscar elementos (por XPATH, CSS, nombre, id, etc.)
from selenium.webdriver.common.by import By
# esperar hasta que un elemento aparezca o esté listo antes de interactuar.
from selenium.webdriver.support.ui import WebDriverWait
# define condiciones de espera (clicable, visible, presente, etc.)
from selenium.webdriver.support import expected_conditions as EC
# manejar errores comunes de Selenium.
from selenium.common.exceptions import NoSuchElementException, TimeoutException
# administra la comunicación entre Selenium y el ChromeDriver.
from selenium.webdriver.chrome.service import Service

# -------------------------
# Gestión de credenciales
# -------------------------
def save_credentials(username, password):
    """Guarda las credenciales en un archivo 'credentials.txt'.
    Nota: el archivo se sobrescribe cada vez que se llama (modo 'w') de escritura.
    """
    with open('credentials.txt', 'w') as file:
        # Escribe el nombre de usuario y la contraseña en el archivo
        file.write(f"{username}\n{password}")

def load_credentials():
    """Carga credenciales desde 'credentials.txt'.
        Devuelve (username, password) o
        None si no existe o está incompleto.
    """
    # Verifica si el archivo 'credentials.txt' existe
    if not os.path.exists('credentials.txt'):
        return None

    # Abre el archivo en modo lectura ('r')
    with open('credentials.txt', 'r') as file:
        # Lee todas las líneas del archivo y las guarda en una lista
        lines = file.readlines()
        if len(lines) >= 2:
            # Retorna una tupla con el usuario y la contraseña, eliminando espacios o saltos de línea
            return lines[0].strip(), lines[1].strip()
    # Si el archivo existe pero no tiene las dos líneas esperadas, retorna None
    return None

def prompt_credentials():
    #Pide por consola el usuario y contraseña
    username = input("Enter your Instagram username: ")
    password = input("Enter your Instagram password: ")
    # Los guarda y los retorna
    save_credentials(username, password)
    return username, password

# -------------------------
# Simulación de pausa
# -------------------------
def human_delay(a=2.0, b=5.0):
    """Genera un retardo aleatorio entre 'a' y 'b' segundos.
        Para simular el comportamiento humano
    """
    delay = random.uniform(a, b)
    time.sleep(delay)

# -------------------------
# Función de login con Selenium
# -------------------------
def login(bot, username, password):
    """Realiza el proceso de inicio de sesión en Instagram usando Selenium."""
    # Abre la página de inicio de sesión de Instagram
    bot.get('https://www.instagram.com/accounts/login/')
    human_delay(2, 4)

    # Intentar aceptar/cerrar un pop-up de cookies si aparece el botón correspondiente
    try:
        # Busca el botón de aceptar cookies mediante su XPath
        element = bot.find_element(By.XPATH, "/html/body/div[4]/div/div/div[3]/div[2]/button")
        element.click()
    except NoSuchElementException:
        print("[Info] - Instagram did not require to accept cookies this time.")

    print("[Info] - Logging in...")

    # Espera hasta que el campo de usuario y contraseña sean clickables
    username_input = WebDriverWait(bot, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "input[name='username']"))
    )
    password_input = WebDriverWait(bot, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "input[name='password']"))
    )

    # Limpia cualquier valor existente en los campos y escribe las credenciales
    username_input.clear()
    username_input.send_keys(username)
    password_input.clear()
    password_input.send_keys(password)

    # Espera hasta que el botón de "Iniciar sesión" sea clickable
    login_button = WebDriverWait(bot, 5).until(
        EC.element_to_be_clickable(
            (By.XPATH, "//div[@role='button']//span[contains(text(), 'Iniciar sesión')]")
        )
    )

    login_button.click()
    human_delay(12, 16)

# ---------------------------------------------------------------------------
# Función: iniciar_navegador
# ---------------------------------------------------------------------------
def iniciar_navegador(headless=False):
    """Configura y devuelve un navegador Chrome en modo móvil.
    Se usa la emulación para que Instagram cargue la versión móvil, más fácil de scrapear.
    """
    # Configura el navegador Chrome en modo móvil,
    service = Service() #Instancia de Chrome Driver
    options = webdriver.ChromeOptions() #Define configuraciones adicionales
    if headless: #Permite ejecutar sin interfaz grafica
        options.add_argument("--headless")
    options.add_argument('--no-sandbox') #Evita problemas en sistemas Linux
    options.add_argument("--log-level=3")
    # Cambia el User-Agent para simular un celular
    mobile_emulation = {
        "userAgent": "Mozilla/5.0 (Linux; Android 4.2.1; en-us; Nexus 5 Build/JOP40D) AppleWebKit/535.19 (KHTML, like Gecko) Chrome/90.0.1025.166 Mobile Safari/535.19"}
    options.add_experimental_option("mobileEmulation", mobile_emulation)
    bot = webdriver.Chrome(service=service, options=options)
    bot.set_page_load_timeout(30) # Aborta si la pagina tarda mas de 30 segundos
    return bot

# ---------------------------------------------------------------------------
# Función: get_profile_stats
# ---------------------------------------------------------------------------
def get_profile_stats(bot, username):
    """Extrae el número de seguidores y seguidos de un perfil (público o privado) dado.
    Navega al perfil de 'user' y obtiene los valores mostrados.
    """
    try:
        bot.get(f"https://www.instagram.com/{username}/")
        human_delay(1, 3)

        # ============================
        # Obtener biografía REAL desde meta og:description
        # ============================
        bio_text = ""
        description_text = ""

        try:
            meta_desc = bot.find_element(
                By.XPATH,
                "//meta[@property='og:description']"
            ).get_attribute("content")

            if meta_desc:
                # Quita la parte de seguidores/seguidos
                parts = meta_desc.split("•")
                if len(parts) > 1:
                    bio_text = parts[-1].strip()
                    description_text = bio_text
                else:
                    bio_text = meta_desc
                    description_text = meta_desc

        except NoSuchElementException:
            bio_text = ""
            description_text = ""



        num_followers = num_following = "N/A"

        # Detectar si la cuenta es privada buscando el texto de privacidad
        private_text_elems = bot.find_elements(
            By.XPATH,
            "//span[contains(text(), 'privada') or contains(text(), 'private')]"
        )
        is_private = False
        for elem in private_text_elems:
            text = elem.text.lower()
            if "privada" in text or "private" in text:
                is_private = True
                break

        if not is_private:
            # Perfil público
            try:
                # Encuentra los elementos de seguidores y seguidos mediante su XPATH
                followers_elem = WebDriverWait(bot, 4).until(
                    EC.presence_of_element_located(
                        (By.XPATH, "//a[contains(@href, '/followers/')]/span/span")
                    )
                )
                following_elem = WebDriverWait(bot, 4).until(
                    EC.presence_of_element_located(
                        (By.XPATH, "//a[contains(@href, '/following/')]/span/span")
                    )
                )
                num_followers = followers_elem.get_attribute("title") or followers_elem.text
                num_following = following_elem.get_attribute("title") or following_elem.text
            except Exception:
                print("[Warning] - No se pudieron leer los contadores de perfil público")
        else:
            # Perfil privado
            print("[Info] - Perfil privado detectado.")
            #Debido a que en los perfiles privados la estructura es diferente se busca un path distinto
            all_links = bot.find_elements(By.XPATH, "//a[@href='#']")
            for a in all_links:
                text = a.text.lower()
                try:
                    number_elem = a.find_element(By.XPATH, ".//span/span")
                    value = number_elem.get_attribute("title") or number_elem.text
                except Exception:
                    continue

                if "seguidores" in text or "followers" in text:
                    num_followers = value
                elif "seguidos" in text or "following" in text:
                    num_following = value

        # Normalizar números
        def limpiar_numero(valor):
            if not valor or valor == "N/A":
                return ""
            #Quita espacios, caracteres especiales, puntos, comas
            valor = valor.strip().replace("\xa0", "").replace(" ", "")
            valor = valor.replace(".", "").replace(",", "")
            # Basado en la letra correspondiente hace una multiplicacion de M millones, K miles
            if valor.lower().endswith("m"):
                return str(int(float(valor[:-1].replace(",", ".")) * 1_000_000))
            elif valor.lower().endswith("k"):
                return str(int(float(valor[:-1].replace(",", ".")) * 1_000))
            return valor if valor.isdigit() else ""

        num_followers = limpiar_numero(num_followers)
        num_following = limpiar_numero(num_following)

        # Se obtiene el primer dígito de los valores de seguidores y seguidos
        first_digit_followers = num_followers[0] if num_followers else ""
        first_digit_following = num_following[0] if num_following else ""

        print(f"[Info] - Seguidores: {num_followers}, Seguidos: {num_following}")
        return (
            is_private,
            num_followers,
            first_digit_followers,
            num_following,
            first_digit_following,
            bio_text,
            description_text
        )

    except TimeoutException:
            print(f"[Warning] - Timeout leyendo perfil de {username}")
            return (
            "",
            "",
            "",
            "",
            "",
            "",
            ""
            )

    except Exception as e:
            print(f"[Error] - Falló extracción de {username}: {e}")
            return (
                "",
                "",
                "",
                "",
                "",
                "",
                ""
            )


# ---------------------------------------------------------------------------
# Función: scrape_followers
# ---------------------------------------------------------------------------
def scrape_followers(bot, profile_username, user_input):
    """Abre la lista de seguidores de un perfil e itera con scroll para extraer
        los usuarios visibles. Implementa filtros básicos y límites de scroll.
    """
    # Abrir la página del perfil que queremos escrapear
    bot.get(f'https://www.instagram.com/{profile_username}/')
    human_delay(3, 6)

    # Lista de posibles ventanas emergentes que pueden aparecer (cookies, sugerencias, etc.)
    popup_xpaths = [
        "//button[contains(text(), 'Ahora no')]",
        "//button[contains(text(), 'Not now')]",
        "//button[contains(text(), 'Cerrar')]",
        "//div[@aria-label='Cerrar' and @role='button']"
    ]

    # Intentar cerrar todas las ventanas emergentes encontradas
    for xpath in popup_xpaths:
        try:
            popups = bot.find_elements(By.XPATH, xpath)
            for popup in popups:
                if popup.is_displayed() and popup.is_enabled():
                    try:
                        popup.click()
                    except:
                        # Si Selenium falla, usa JavaScript como fallback
                        bot.execute_script("arguments[0].click();", popup)
                    human_delay(1, 2)
                    print("[Info] - Ventana emergente cerrada")
        except Exception:
            pass # Ignora errores si no encuentra popups

    # Abrir la lista de seguidores haciendo clic en el enlace correspondiente
    WebDriverWait(bot, TIMEOUT).until(
        EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '/following')]"))
    ).click()

    human_delay(6, 10)

    print(f"[Info] - Scraping followers for {profile_username}...")

    # Conjunto vacio para almacenar a los usuarios y evitar valores repetidos
    users = set()
    scroll_count = 0
    max_scrolls = 150
    # Contador de pasadas sin usuarios nuevos, se utiliza para dejar de hacer scroll cuando no encuentre mas seguidores
    no_new_count = 0

    # ==== Loop principal de scroll ====
    while len(users) < user_input and scroll_count < max_scrolls:
        print(f"🔁 Scroll {scroll_count + 1} | Seguidores actuales: {len(users)}")

        # Pasada única por los elementos visibles antes del scroll
        followers_elements = bot.find_elements(
            By.XPATH,
            "//a[@role='link']/div/div/span[contains(@class,'_ap3a') and contains(@class,'_aaco')]"
        )

        #Contador de usuarios encontrados
        new_users = 0
        for elem in followers_elements:
            try:
                follower_username = elem.text.strip() # elimina espacios en blanco del inicio y final de un texto
                #Si encontro un usuario o ya esta presente pasa al siguiente
                if not follower_username or follower_username in users:
                    continue

                # Filtro de palabras excluidas
                banned_keywords = [
                    "about", "explore", "api", "reels", "stories", "locations",
                    "privacy", "blog", "inbox", "terms", "help", "meta_verified",
                    "session", "accounts"
                ]

                #Si el nombre de usuario es mayor a 1 caracter y no esta dentro de las palabras excluidas
                if len(follower_username) > 1 and follower_username.lower() not in banned_keywords:
                    #Agrega el nuevo usuario al conjunto
                    users.add(follower_username)
                    new_users += 1
                    print(f"{len(users)}. {follower_username}")

            except Exception:
                continue
        # Si no se cargaron usuarios nuevos, aumentamos el contador de salida del scroll
        if new_users == 0:
            no_new_count += 1
            print(f"[Info] - No se cargaron nuevos usuarios en esta pasada ({no_new_count}/3).")
            if no_new_count >= 3:
                print("[Info] - No se encontraron más usuarios, saliendo del scroll.")
                break
        else:
            no_new_count = 0  # Reiniciamos si sí se encontraron nuevos usuarios

        # Scroll hacia abajo
        bot.execute_script("window.scrollBy(0, 1500);")
        bot.execute_script("window.scrollBy(0, 1500);")
        human_delay(3, 4)
        scroll_count += 1

    print(f"[Info] - Total de usuarios obtenidos: {len(users)}")

    # Convierte el conjunto a lista y limita al número solicitado por el usuario
    users = list(users)[:user_input]  # Limita al número solicitado
    print(f"[Info] - Found {len(users)} followers for {profile_username}.")
    return users

def scrapear_usuarios(bot, usernames, user_input):
    """Funcion que obtiene la cantidad de seguidores y seguidos del usuario
        a scrapear y su lista de seguidores junto con sus respectivas cantidades de
        seguidores y seguidos"""

    # Lista de resultados
    all_data = []
    num = 1
    profile_info = {}

    #Itera sobre la lista de usuarios a scrapear pasados por la terminal
    for user in usernames:
        user = user.strip()
        # Obteniene los datos del usuario objetivo antes de scrapear seguidores
        (
            is_private_user,
            num_followers_user,
            fd_fol_user,
            num_following_user,
            fd_fing_user,
            bio_user,
            description_user
        ) = get_profile_stats(bot, user)


        # Obtener info del perfil objetivo
        profile_info = {
            "user_name": user,
            "type_profile": "private" if is_private_user else "public",
            "num_followers": num_followers_user,
            "num_following": num_following_user,
            "biography": bio_user,
            "description": description_user
        }

        # Retorna la lista de seguidores del usuario objetivo
        followers = scrape_followers(bot, user, user_input)

        # Obtener estadísticas de cada perfil
        for follower in followers:
            print(f"{num}. {follower} --------------------")
            (
                is_private,
                num_followers,
                fd_fol,
                num_following,
                fd_fing,
                bio,
                description
            ) = get_profile_stats(bot, follower)


            all_data.append({
                "num": num,
                "user_name": follower,
                "type_profile": "private" if is_private else "public",
                "num_followers": num_followers,
                "first_digit_followers": fd_fol,
                "num_following": num_following,
                "first_digit_following": fd_fing,
                "biography": bio,
                "description": description
            })


            num += 1
            human_delay(3, 7)

    return all_data, profile_info

# ------------------------
# Funciones para Excel
# ------------------------
def guardar_datos_excel(data, filename=None):
    """Guarda la lista de diccionarios 'datos' en un archivo Excel."""
    # Si no recibe un nombre para el archivo se genera uno
    if filename is None:
        filename = f"followers_data_{int(time.time())}.xlsx"
    # Genera una tabla de datos
    df = pd.DataFrame(data)
    # Guarda la tabla dentro del archivo excel
    df.to_excel(filename, index=False)
    print(f"[Success] - Data saved in {filename}")
    return filename

def agregar_frecuencias_primer_digito(excel_file, sheet_name="Sheet1"):
    """Agrega columnas con el primer dígito de las columnas numéricas indicadas,
    a nuevas hojas de excel
    """
    # Leer archivo Excel
    df = pd.read_excel(excel_file, sheet_name=sheet_name)

    # Columnas a analizar
    cols = ["first_digit_followers", "first_digit_following"]
    # Limpiar: quitar espacios y tomar solo el primer dígito
    for col in cols:
        df[col] = df[col].astype(str).str.strip()  # eliminar espacios en blanco
        df[col] = df[col].str[0]  # tomar primer dígito
        df[col] = df[col].where(df[col].str.isdigit(), pd.NA)  # solo dígitos 0-9

    #Abre un excel existente para agregar hojas sin borrar las anteriores
    with pd.ExcelWriter(excel_file, engine="openpyxl", mode="a") as writer:
        for col in cols:
            # Contar frecuencia de cada dígito
            freq = df[col].value_counts().reindex([str(i) for i in range(10)], fill_value=0)
            freq_df = freq.reset_index()
            freq_df.columns = [col + "_digit", "frequency"]

            # Guardar en hoja nueva
            freq_df.to_excel(writer, sheet_name=col + "_freq", index=False)
            print(f"[Info] - Frecuencia de {col} agregada a la hoja '{col}_freq'")

# ------------------------
# Funciones para PDF
# ------------------------
def add_table_page(pdf, df, title=None, fontsize=10):
    """ Agrega una o varias páginas con la tabla del dataframe df.
        Se divide en varias páginas si hay demasiadas filas.
    """
    # Calcula la cantidad de páginas necesarias basado en el total de registros del df y las que queremos en c/página
    max_rows_per_page = 30
    n_rows_total = df.shape[0]
    n_pages = int(np.ceil(n_rows_total / max_rows_per_page))

    for i in range(n_pages):
        #Define las dimensiones de las páginas
        fig, ax = plt.subplots(figsize=(8.27, 11.69))  # A4 vertical
        ax.axis('off')
        #Agrega el titulo unicamente en la primera página
        if title and i == 0:
            ax.text(0, 0.91, title, fontsize=fontsize + 2, fontweight='bold', ha='left')
            start_y = 0.95 #Ubicaciones de inicio de posicion del texto
        else:
            start_y = 1.0

        # Filas para esta página
        start_idx = i * max_rows_per_page
        end_idx = min((i + 1) * max_rows_per_page, n_rows_total)
        df_page = df.iloc[start_idx:end_idx]

        n_rows = df_page.shape[0] + 1  # +1 para el header
        row_height = 1.0 / n_rows

        #Carga del encabezado y valores del dataframe dentro de una tabla
        table = ax.table(
            cellText=df_page.values,
            colLabels=df_page.columns,
            cellLoc='center',
            loc='center',
            bbox=[0, 0, 1, start_y - 0.05]  # Deja un pequeño margen arriba
        )
        table.auto_set_font_size(False)
        table.set_fontsize(fontsize)

        for (row, col), cell in table.get_celld().items():
            cell.set_height(row_height)

        pdf.savefig(fig)
        plt.close()

def generar_pdf_benford(excel_file, profile_info,
                        sheet_followers="first_digit_followers_freq",
                        sheet_following="first_digit_following_freq"):
    """Lee los datos scrapeados guardados dentro de un archivo Excel para convertirlos
        En un PDF recopilatorio de la tabla de registros, tablas de frecuencia para seguidores
        y seguidos y sus respectivos gráficos representativos de la Ley de Benford"""

    # Leer datos scrapeados de un Excel
    df_users = pd.read_excel(excel_file, sheet_name="Sheet1")  # Supone que Sheet1 contiene usuarios
    df_followers = pd.read_excel(excel_file, sheet_name=sheet_followers) #Supone que sheet_followers tiene la tabla de frecuencia de followers
    df_following = pd.read_excel(excel_file, sheet_name=sheet_following) #Supone que sheet_following tiene la tabla de frecuencia de following

    # --- Detectar la columna de dígitos que contiene (1-9)---
    digit_col_fol = [c for c in df_followers.columns if "_digit" in c][0]
    digit_col_fing = [c for c in df_following.columns if "_digit" in c][0]

    # --- Filtrar dígitos del 1 al 9 para evitar el registro que tiene el valor 0 ---
    df_followers = df_followers[df_followers[digit_col_fol].isin(range(1, 10))].copy()
    df_following = df_following[df_following[digit_col_fing].isin(range(1, 10))].copy()

    # --- Calcular porcentajes para cada tabla de frecuencia---
    for df, col in [(df_followers, digit_col_fol), (df_following, digit_col_fing)]:
        #Obtiene la suma total de la columna de frecuencias
        total = df["frequency"].sum()
        # Porcentaje obtenido
        df["percent_observed"] = df["frequency"] / total * 100
        #Porcentaje de benford
        df["percent_benford"] = [np.log10(1 + 1 / d) * 100 for d in df[col]]

    # Crea el archivo PDF
    pdf_file = excel_file.replace('.xlsx', '_benford_completo.pdf')
    with PdfPages(pdf_file) as pdf:
        # ============================
        # Página 1: Encabezado + Usuarios
        # ============================
        header_text = (
            f"UNIVERSIDAD CENTRAL DEL ECUADOR\n"
            f"Faculta de Ingeniería y Ciencias Aplicadas\n"
            f"Carrera: Ingeniería en Sistemas de información\n"
            f"Materia: Desarrollo de Sistemas de Información\n"
            f"Docente: Ing. Diego Noguera\n"
            f"Integrantes:\n"
            f"      Chiluisa Alexis\n"
            f"      Lumbi Washington\n"
            f"      Males Jhonatan\n"
            f"Red Social: Instagram\n"
            f"Usuario({profile_info.get('type_profile', '')}): @{profile_info.get('user_name', '')}\n"
            f"Número de seguidores: {profile_info.get('num_followers', '')}     -    Número de seguidos: {profile_info.get('num_following', '')}"
        )

        #Agrega un encabezado a la tabla de usuarios
        df_users_table = df_users[['num', 'user_name', 'type_profile', 'num_followers', 'num_following']].fillna('')

        # Creamos un dataframe temporal con el encabezado como primera fila
        add_table_page(pdf, df_users_table, title=header_text, fontsize=9)

        # ============================
        # Página 2: Tablas de frecuencia
        # ============================
        fig, ax = plt.subplots(figsize=(8.27, 11.69))  # Tamano definido para la hoja del pdf A4 vertical
        ax.axis('off')

        # --- Título principal ---
        ax.text(0, 1, "Tablas de Frecuencia con Porcentajes", fontsize=14, fontweight='bold', va='top', ha='left')

        # ================== Primera tabla ==================
        ax.text(0, 0.93, "Frecuencia - Seguidores", fontsize=12, fontweight="bold", va="top", ha="left")

        df_fol_table = df_followers[[digit_col_fol, "frequency", "percent_observed", "percent_benford"]].copy()
        df_fol_table["percent_observed"] = df_fol_table["percent_observed"].round(2).astype(str) + " %"
        df_fol_table["percent_benford"] = df_fol_table["percent_benford"].round(2).astype(str) + " %"

        n_rows1 = df_fol_table.shape[0] + 1
        row_height1 = 0.35 / n_rows1  # Ajuste dinámico

        #Crea la tabla de frecuencia con los valores pasados
        table1 = ax.table(cellText=df_fol_table.values,
                          colLabels=df_fol_table.columns,
                          cellLoc="center",
                          loc="upper center",
                          bbox=[0, 0.55, 1, 0.35])
        table1.auto_set_font_size(False)
        table1.set_fontsize(10)

        for (i, j), cell in table1.get_celld().items():
            cell.set_height(row_height1)

        # ================== Segunda tabla ==================
        ax.text(0, 0.47, "Frecuencia - Seguidos", fontsize=12, fontweight="bold", va="top", ha="left")

        df_fing_table = df_following[[digit_col_fing, "frequency", "percent_observed", "percent_benford"]].copy()
        df_fing_table["percent_observed"] = df_fing_table["percent_observed"].round(2).astype(str) + " %"
        df_fing_table["percent_benford"] = df_fing_table["percent_benford"].round(2).astype(str) + " %"

        n_rows2 = df_fing_table.shape[0] + 1
        row_height2 = 0.35 / n_rows2

        table2 = ax.table(cellText=df_fing_table.values,
                          colLabels=df_fing_table.columns,
                          cellLoc="center",
                          loc="upper center",
                          bbox=[0, 0.1, 1, 0.35])
        table2.auto_set_font_size(False)
        table2.set_fontsize(10)

        for (i, j), cell in table2.get_celld().items():
            cell.set_height(row_height2)

        # --- Guardar la página ---
        pdf.savefig(fig)
        plt.close()

        # ============================
        # Página 3: Gráfico combinado - SOLO SEGUIDORES
        # ============================
        fig, ax1 = plt.subplots(figsize=(11.69, 8.27))  # A4 horizontal

        digits_fol = df_followers[digit_col_fol].astype(str)

        # Barras: frecuencia de seguidores
        ax1.bar(digits_fol, df_followers["frequency"], color="skyblue", alpha=0.7, label="Frecuencia Seguidores")
        ax1.set_xlabel("Primer dígito")
        ax1.set_ylabel("Frecuencia")
        ax1.set_title("Ley de Benford - Seguidores", fontsize=14, fontweight="bold")
        ax1.set_xticks(range(1, 10))  # Asegura que empiece en 1 y termine en 9

        # --- Grilla en ambos ejes (X e Y) ---
        ax1.grid(
            True,  # activa la grilla
            which="both",  # tanto mayor como menor
            axis="both",  # aplica a ambos ejes (X e Y)
            linestyle="--",  # línea discontinua
            linewidth=0.6,
            color="gray",
            alpha=0.7
        )

        # Líneas: porcentaje observado y Benford
        ax2 = ax1.twinx()
        ax2.plot(digits_fol, df_followers["percent_observed"], color="green", marker="o",
                 label="% Observado Seguidores")
        ax2.plot(digits_fol, df_followers["percent_benford"], color="red", marker="x", linestyle="--",
                 label="% Ley Benford")
        ax2.set_ylabel("Porcentaje (%)")
        # Más ticks en el eje derecho
        ax2.yaxis.set_major_locator(ticker.MultipleLocator(5))  # Muestra ticks cada 5%
        ax2.yaxis.set_minor_locator(ticker.MultipleLocator(1))  # Líneas menores cada 1%

        # Leyenda combinada
        lines, labels = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax2.legend(lines + lines2, labels + labels2, loc="upper right")

        plt.tight_layout()
        pdf.savefig(fig)
        plt.close()

        # ============================
        # Página 4: Gráfico combinado - SOLO SEGUIDOS
        # ============================
        fig, ax1 = plt.subplots(figsize=(11.69, 8.27))  # A4 horizontal

        digits_fing = df_following[digit_col_fing].astype(str)

        # Barras: frecuencia de seguidos
        ax1.bar(digits_fing, df_following["frequency"], color="orange", alpha=0.7, label="Frecuencia Seguidos")
        ax1.set_xlabel("Primer dígito")
        ax1.set_ylabel("Frecuencia")
        ax1.set_title("Ley de Benford - Seguidos", fontsize=14, fontweight="bold")
        ax1.set_xticks(range(1, 10))

        # --- Grilla en ambos ejes (X e Y) ---
        ax1.grid(
            True,  # activa la grilla
            which="both",  # tanto mayor como menor
            axis="both",  # aplica a ambos ejes (X e Y)
            linestyle="--",  # línea discontinua
            linewidth=0.6,
            color="gray",
            alpha=0.7
        )

        # Líneas: porcentaje observado y Benford
        ax2 = ax1.twinx()
        ax2.plot(digits_fing, df_following["percent_observed"], color="purple", marker="o",
                 label="% Observado Seguidos")
        ax2.plot(digits_fing, df_following["percent_benford"], color="red", marker="x", linestyle="--",
                 label="% Ley Benford")
        ax2.set_ylabel("Porcentaje (%)")
        # Más ticks en el eje derecho
        ax2.yaxis.set_major_locator(ticker.MultipleLocator(5))  # Muestra ticks cada 5%
        ax2.yaxis.set_minor_locator(ticker.MultipleLocator(1))  # Líneas menores cada 1%

        # Leyenda combinada
        lines, labels = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax2.legend(lines + lines2, labels + labels2, loc="upper right")

        plt.tight_layout()
        pdf.savefig(fig)
        plt.close()

    print(f"[Success] - PDF completo generado: {pdf_file}")

def scrape():
    """Función Principal que llama a las demas para el funcionamiento del Web Scraping"""
    #Carga de credenciales
    credentials = load_credentials()
    if credentials is None: username, password = prompt_credentials()
    else: username, password = credentials

    # Solicita la cantidad de seguidores a Scrapear, se puede colocar la cantidad total o una fracción de ellos
    user_input = int(input('[Required] - How many followers do you want to scrape (100-2000 recommended): '))
    #Solicita el usuario del cual se va a Scrapear
    usernames = input("Enter the Instagram usernames you want to scrape (separated by commas): ").split(",")

    # Inicia el navegador
    bot = iniciar_navegador()
    # Inicia Sesión en Instagram
    login(bot, username, password)
    # Inicia el proceso de scraping, retorna la información de usuario objetivo y de sus respectivos seguidores
    all_data, profile_info = scrapear_usuarios(bot, usernames, user_input)
    # Cierra el navegador
    bot.quit()

    # Guarda los datos en un archivo excel y genera un pdf como reporte
    excel_file  = guardar_datos_excel(all_data)
    agregar_frecuencias_primer_digito(excel_file)
    generar_pdf_benford(excel_file, profile_info)

if __name__ == '__main__':
    TIMEOUT = 15
    scrape()
