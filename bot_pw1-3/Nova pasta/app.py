from flask import Flask, render_template, request, Response, jsonify
import subprocess
import threading
import sys
import os
import queue

app = Flask(__name__)

bot_process = None
log_queue = queue.Queue()

def enqueue_output(out, queue):
    """Lê stdout do processo e joga na fila"""
    for line in iter(out.readline, ''):
        queue.put(line)
    out.close()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/start", methods=["POST"])
def start_bot():
    global bot_process, log_queue

    if bot_process and bot_process.poll() is None:
        return jsonify({"status": "⚠️ Já está em execução."})

    repeat_count = request.form.get("repeat_count")
    nome_mob = request.form.get("nome_mob")

    cmd = [sys.executable, "bot_script.py"]

    # Cria novo processo
    bot_process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    # Passa parâmetros como input
    bot_process.stdin.write(f"{repeat_count}\n")
    bot_process.stdin.write(f"{nome_mob}\n")
    bot_process.stdin.flush()

    # Thread pra capturar prints
    threading.Thread(target=enqueue_output, args=(bot_process.stdout, log_queue), daemon=True).start()

    return jsonify({"status": "✅ Bot iniciado!"})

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
