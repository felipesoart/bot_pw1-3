from flask import Flask, render_template, request, Response, jsonify
import subprocess
import threading
import sys
import os
import queue
import base64
import io
from PIL import Image
import pyautogui
import pytesseract
import json
from pathlib import Path
import tkinter as tk
from tkinter import Toplevel

# === Diretório base (onde o app.py está) ===
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = Path(os.path.join(BASE_DIR, "config_bot.json"))
CONFIG_ANTIBOT_PATH = Path(os.path.join(BASE_DIR, "config_antibot.json"))
DEFAULT_REGION = [850, 100, 190, 20]

app = Flask(__name__)

bot_process = None
log_queue = queue.Queue()


# ========== FUNÇÕES AUXILIARES ==========

def enqueue_output(out, queue):
    """Lê stdout do processo e joga na fila"""
    for line in iter(out.readline, ''):
        queue.put(line)
    out.close()

@app.route("/get_antibot_region")
def get_antibot_region():
    """Retorna a última região salva no config_antibot.json"""
    region = load_antibot_region()
    return jsonify({"region": region})

def load_region_from_config():
    """Lê a região salva no config_bot.json"""
    try:
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                region = data.get("region", DEFAULT_REGION)
                return tuple(region)
    except Exception as e:
        print(f"[WARN] Erro ao carregar config_bot.json: {e}")
    return tuple(DEFAULT_REGION)


def save_config(region):
    """Salva a região usada no config_bot.json"""
    try:
        os.makedirs(CONFIG_PATH.parent, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({"region": region}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[ERRO] Não foi possível salvar config: {e}")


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


def save_antibot_region(region):
    """Salva a região usada no config_antibot.json"""
    try:
        os.makedirs(CONFIG_ANTIBOT_PATH.parent, exist_ok=True)
        with open(CONFIG_ANTIBOT_PATH, "w", encoding="utf-8") as f:
            json.dump({"region": region}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[ERRO] Não foi possível salvar config_antibot.json: {e}")


# ========== ROTAS DO FLASK ==========

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/test_mob", methods=["POST"])
def test_mob():
    """
    Testa o método verificar_mob3() real do bot_script.py,
    mostra o overlay e salva a região testada em config_bot.json.
    """
    from bot_script import verificar_mob3  # importa direto do script

    data = request.get_json()
    nome_mob = data.get("nome_mob", "")
    region = list(map(int, data.get("region", load_region_from_config())))

    try:
        # Salva a região testada como padrão
        save_config(region)

        # --- Mostra overlay vermelho transparente ---
        def show_overlay(x, y, w, h):
            root = tk.Tk()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.attributes("-alpha", 0.3)
            root.config(bg="red")

            overlay = Toplevel(root)
            overlay.overrideredirect(True)
            overlay.attributes("-topmost", True)
            overlay.attributes("-alpha", 0.3)
            overlay.config(bg="red")
            overlay.geometry(f"{w}x{h}+{x}+{y}")

            root.after(1200, root.destroy)
            root.mainloop()

        threading.Thread(target=show_overlay, args=tuple(region), daemon=True).start()

        # --- Executa o método real do bot ---
        verificar_mob3(nome_mob, tuple(region))

        # --- Lê imagem resultante ---
        debug_path = os.path.join(BASE_DIR, "debug_original.png")
        if os.path.exists(debug_path):
            with open(debug_path, "rb") as img_file:
                img_base64 = base64.b64encode(img_file.read()).decode("utf-8")
        else:
            img_base64 = None

        return jsonify({
            "log": f"[INFO] Teste concluído e região {region} salva em {CONFIG_PATH.name}.",
            "image": img_base64
        })

    except Exception as e:
        return jsonify({
            "log": f"[ERRO] Falha ao testar mob: {e}",
            "image": None
        })

@app.route("/test_antibot", methods=["POST"])
def test_antibot():
    """
    Testa o método responder_antibot() real do bot_script.py,
    mostra o overlay e salva a região testada em config_antibot.json.
    """
    from bot_script import responder_antibot

    data = request.get_json()
    region = list(map(int, data.get("region", load_antibot_region())))

    try:
        # Salva a região testada como padrão
        save_antibot_region(region)

        # --- Mostra overlay vermelho transparente ---
        def show_overlay(x, y, w, h):
            root = tk.Tk()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.attributes("-alpha", 0.3)
            root.config(bg="red")

            overlay = Toplevel(root)
            overlay.overrideredirect(True)
            overlay.attributes("-topmost", True)
            overlay.attributes("-alpha", 0.3)
            overlay.config(bg="red")
            overlay.geometry(f"{w}x{h}+{x}+{y}")

            root.after(1200, root.destroy)
            root.mainloop()

        threading.Thread(target=show_overlay, args=tuple(region), daemon=True).start()

        # --- Executa o método real do bot ---
        resultado = responder_antibot(tuple(region))

        # --- Lê imagem resultante ---
        debug_path = os.path.join(BASE_DIR, "debug_antibot.png")
        if os.path.exists(debug_path):
            with open(debug_path, "rb") as img_file:
                img_base64 = base64.b64encode(img_file.read()).decode("utf-8")
        else:
            img_base64 = None

        return jsonify({
            "log": f"[INFO] Teste AntiBot concluído com região {region}. Resultado: {resultado}",
            "image": img_base64
        })

    except Exception as e:
        return jsonify({
            "log": f"[ERRO] Falha ao testar AntiBot: {e}",
            "image": None
        })



@app.route("/get_region")
def get_region():
    """Retorna a última região salva no config_bot.json"""
    region = load_region_from_config()
    return jsonify({"region": region})


@app.route("/start", methods=["POST"])
def start_bot():
    global bot_process, log_queue

    if bot_process and bot_process.poll() is None:
        return jsonify({"status": "⚠️ Já está em execução."})

    data = request.get_json()
    repeat_count = data.get("repeat_count")
    nome_mob = data.get("nome_mob")
    region = list(map(int, data.get("region", load_region_from_config())))

    # Salva a nova região como padrão
    save_config(region)

    # Cria novo processo
    cmd = [sys.executable, os.path.join(BASE_DIR, "bot_script.py")]

    bot_process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    # Passa parâmetros de entrada
    bot_process.stdin.write(f"{repeat_count}\n")
    bot_process.stdin.write(f"{nome_mob}\n")
    bot_process.stdin.flush()

    # Inicia thread de captura de logs
    threading.Thread(target=enqueue_output, args=(bot_process.stdout, log_queue), daemon=True).start()

    return jsonify({"status": f"✅ Bot iniciado com região {region}!"})


@app.route("/stop", methods=["POST"])
def stop_bot():
    global bot_process
    if bot_process and bot_process.poll() is None:
        bot_process.terminate()
        return jsonify({"status": "🛑 Bot parado!"})
    return jsonify({"status": "ℹ️ Nenhum bot rodando."})


@app.route("/stream")
def stream():
    """Stream dos logs em tempo real"""
    def event_stream():
        while True:
            try:
                line = log_queue.get(timeout=1)
                yield f"data: {line.strip()}\n\n"
            except queue.Empty:
                if bot_process and bot_process.poll() is not None:
                    yield "data: [INFO] Bot finalizado.\n\n"
                    break
                continue
    return Response(event_stream(), mimetype="text/event-stream")


if __name__ == "__main__":
    app.run(debug=True, threaded=True)
