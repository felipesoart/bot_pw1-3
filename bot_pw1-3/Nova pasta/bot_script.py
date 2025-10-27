import pyautogui
import time
from pynput import keyboard
import pytesseract
from PIL import Image
from PIL import ImageOps, ImageFilter
import re
import os
from datetime import datetime

# Caminho do Tesseract no Windows (AJUSTE!)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Caminho do arquivo de logs
LOG_PATH = r"D:\testefelipe\logs_app.txt"

# Flag global para parar com ESC
stop_flag = False


# ==============================
# Função central de LOG
# ==============================
def log(msg):
    """Grava logs no arquivo e também mostra no terminal"""
    timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    full_msg = f"{timestamp} {msg}"
    print(full_msg)

    try:
        # Garante que o diretório exista
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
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


def verificar_mob3(nomes_esperados):
    ret = False
    screenshot = pyautogui.screenshot(region=(850, 100, 190, 20))
    screenshot.save(r"d:\testefelipe\debug_original.png")

    gray = screenshot.convert('L')
    gray.save(r"d:\testefelipe\debug_gray.png")

    thresholds = [
        ("Branco", 175),
        ("Meio termo", 125),
        ("Verde escuro", 72)
    ]

    nomes = [n.strip().lower() for n in nomes_esperados.split(';')]

    for label, limiar in thresholds:
        threshold = gray.point(lambda x: 255 if x > limiar else 0)
        path = fr"d:\testefelipe\debug_{label.replace(' ', '_').lower()}.png"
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


def responder_antibot():
    pergunta = pyautogui.screenshot(region=(28, 782, 382, 189))
    pergunta.save(r"d:\testefelipe\debug_antibot.png")

    texto = pytesseract.image_to_string(pergunta, lang='eng').strip()
    log(f"[OCR] Pergunta detectada: '{texto}'")

    nome_esperado = "AntiBot"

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

            resultado = 0
            for item in expressao:
                if item != '+':
                    resultado += int(item)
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
