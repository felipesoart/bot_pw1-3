import pyautogui
import time
from pynput import keyboard
import pytesseract
from PIL import Image, ImageOps, ImageFilter
import re
import os
from datetime import datetime
import json
from pathlib import Path

# ==============================
# Caminhos automáticos
# ==============================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = Path(os.path.join(BASE_DIR, "config_bot.json"))
LOG_PATH = os.path.join(BASE_DIR, "logs_app.txt")
CONFIG_ANTIBOT_PATH = Path(os.path.join(BASE_DIR, "config_antibot.json"))

# ==============================
# Caminho do Tesseract (ajuste se necessário)
# ==============================
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# ==============================
# Flag global
# ==============================
stop_flag = False


# ==============================
# Função para carregar região
# ==============================
def load_region_from_config():
    """Lê a região salva no config_bot.json (gerado pelo app.py)"""
    try:
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                region = data.get("region", [850, 100, 190, 20])
                return tuple(region)
    except Exception as e:
        print(f"[WARN] Erro ao carregar config_bot.json: {e}")
    # Caso não exista ou falhe, retorna padrão
    return (850, 100, 190, 20)

# ========== FUNÇÕES EXCLUSIVAS DO ANTIBOT ==========



def load_antibot_region():
    """Lê a região salva no config_antibot.json"""
    try:
        if CONFIG_ANTIBOT_PATH.exists():
            with open(CONFIG_ANTIBOT_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                region = data.get("region", [20, 720, 382, 250])
                return tuple(region)
    except Exception as e:
        print(f"[WARN] Erro ao carregar config_antibot.json: {e}")
    return (20, 720, 382, 250)

# ==============================
# Função central de LOG
# ==============================
def log(msg):
    """Grava logs no arquivo e também mostra no terminal"""
    timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    full_msg = f"{timestamp} {msg}"
    print(full_msg)

    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(full_msg + "\n")
    except Exception as e:
        print(f"[ERRO LOG] Não foi possível escrever no arquivo: {e}")


# ==============================
# Funções do bot
# ==============================
def selecionar_mob():
    pyautogui.press('tab')
    log("[INFO] Procurando mob (TAB)")


def coleta_itens():
    pyautogui.press('4')
    log("[INFO] Coletando itens (4)")


def buff():
    pyautogui.press('8')
    log("[INFO] Buffar (8)")


def verificar_mob3(nomes_esperados, region=None):
    """
    Faz OCR na área do mob. Pode receber a região por parâmetro.
    region = (x, y, largura, altura)
    """
    ret = False

    if region is None:
        region = load_region_from_config()

    log(f"[DEBUG] Região usada verificar_mob3: X={region[0]}, Y={region[1]}, W={region[2]}, H={region[3]}")

    # Screenshot
    screenshot = pyautogui.screenshot(region=region)
    debug_original = os.path.join(BASE_DIR, "debug_original.png")
    screenshot.save(debug_original)

    gray = screenshot.convert('L')
    gray_path = os.path.join(BASE_DIR, "debug_gray.png")
    gray.save(gray_path)

    thresholds = [
        ("Branco", 175),
        ("Meio termo", 125),
        ("Verde escuro", 72)
    ]

    nomes = [n.strip().lower() for n in nomes_esperados.split(';')]

    for label, limiar in thresholds:
        threshold = gray.point(lambda x: 255 if x > limiar else 0)
        path = os.path.join(BASE_DIR, f"debug_{label.replace(' ', '_').lower()}.png")
        threshold.save(path)

        log(f"[DEBUG] {label} - Salvo {path}")

        texto = pytesseract.image_to_string(threshold, lang='eng')
        log(f"[OCR] Texto detectado: '{texto.strip()}'")

        texto_detectado = texto.lower()

        for nome in nomes:
            if nome in texto_detectado:
                log(f"[INFO] MOB '{nome}' ENCONTRADO!")
                return True

    log("[INFO] MOB NÃO ENCONTRADO!")
    return False


def responder_antibot(region=None):
    """
    Executa OCR da área de AntiBot.
    Pode receber a região por parâmetro, senão usa a padrão salva no config_antibot.json.
    """
    if region is None:
        region = load_antibot_region()

    log(f"[DEBUG] Região AntiBot usada: X={region[0]}, Y={region[1]}, W={region[2]}, H={region[3]}")

    pergunta = pyautogui.screenshot(region=region)
    debug_antibot = os.path.join(BASE_DIR, "debug_antibot.png")
    pergunta.save(debug_antibot)

    texto = pytesseract.image_to_string(pergunta, lang='eng').strip()
    log(f"[OCR] Pergunta detectada: '{texto}'")

    nome_esperado = "AntiBot"
    jaRespondeu = "Obrigado"

    if  jaRespondeu.lower() in texto.lower():
        log("[INFO] AntiBot Respondido!")
        return -1
    else:
        if nome_esperado.lower() in texto.lower():
            log("[INFO] AntiBot detectado!")
            pos_interrogacao = texto.find('?')

            if pos_interrogacao != -1:
                inicio = max(0, pos_interrogacao - 9)
                conta = texto[inicio:pos_interrogacao]
                conta_sem_espaco = conta.replace(' ', '')
                log(f"[INFO] Trecho da conta (sem espaços): '{conta_sem_espaco}'")

                expressao = re.findall(r'\d+|\+', conta_sem_espaco)
                log(f"[DEBUG] Expressão filtrada: {expressao}")

                resultado = sum(int(x) for x in expressao if x.isdigit())
                log(f"[INFO] Resposta do AntiBot: {resultado}")
                return resultado
            else:
                log("[WARN] Não encontrou '?' no texto.")
                return -1
        else:
            log("[INFO] AntiBot Não detectado!")
            return -1



def atacar_mob():
    log("[INFO] Atacando mob...")
    pyautogui.press('1')
    log("[INFO] Ataque disparado (1)")
    time.sleep(6)
    pyautogui.press('1')
    log("[INFO] Ataque disparado (1)")
    time.sleep(6)
    time.sleep(2)
    coleta_itens()
    time.sleep(2)
    coleta_itens()


def replay_clicks(repeat_count, nome_mob):
    time.sleep(10)
    buff()
    time.sleep(5)
    global stop_flag
    nbuff = 0

    for i in range(repeat_count):
        nbuff += 1
        log(f"Rodada {i+1} - Procurando mob...")

        while True:
            antBot = responder_antibot()
            log(f"[antBot] '{antBot}'")

            if antBot != -1:
                pyautogui.press('enter')
                for digito in str(antBot):
                    pyautogui.press(digito)
                    log(f"[INFO] Digitou: {digito}")
                pyautogui.press('enter')
                time.sleep(15)

            verificaMobs = True

            if nbuff == 50:
                nbuff = 0
                log("[INFO] BUFFAR")
                buff()
                time.sleep(15)

            if verificaMobs:
                verificaMobs_metodo = verificar_mob3(nome_mob)

                if verificaMobs_metodo:
                    log("[INFO] Mob com hp continuar a atacar!")
                else:
                    selecionar_mob()

                if verificaMobs_metodo:
                    atacar_mob()
                    log("[INFO] Mob atacado com sucesso!")
                    break
                else:
                    log("[INFO] Mob errado, tentando de novo em 3s...")
                    time.sleep(3)
            else:
                selecionar_mob()
                atacar_mob()
                log("[INFO] Mob atacado com sucesso!")
                break


def on_press(key):
    global stop_flag
    pass


if __name__ == "__main__":
    repeat_times = int(input("Quantas vezes deseja repetir? "))
    nome_mob = input("Digite o nome do mob que quer atacar: ")

    listener = keyboard.Listener(on_press=on_press)
    listener.start()

    log("[SYSTEM] Iniciando bot...")
    replay_clicks(repeat_times, nome_mob)
    log("[SYSTEM] Execução finalizada.")

    listener.stop()


# https://github.com/UB-Mannheim/tesseract/wiki
