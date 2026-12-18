import os
import subprocess
import time
import tkinter as tk
from tkinter import messagebox


PROJECT_FOLDER = os.path.dirname(os.path.abspath(__file__))
PYTHON = os.path.join(PROJECT_FOLDER, ".venv", "Scripts", "python.exe")
PYTHONW = os.path.join(PROJECT_FOLDER, ".venv", "Scripts", "pythonw.exe")
BACKEND = os.path.join(PROJECT_FOLDER, "backend", "app.py")
GUI = os.path.join(PROJECT_FOLDER, "gui", "main_window.py")


def show_error(message):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Smart Attendance", message, parent=root)
    root.destroy()


def stop_process(process):
    if process is None or process.poll() is not None:
        return

    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main():
    if not os.path.isfile(PYTHON) or not os.path.isfile(PYTHONW):
        show_error("Uygulamanın Python ortamı bulunamadı. Proje klasöründeki  .venv klasörünü kontrol edin.")
        return

    server_process = None
    owns_server = True

    try:
        if owns_server:
            server_process = subprocess.Popen(
                [PYTHON, BACKEND],
                cwd=PROJECT_FOLDER,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

            time.sleep(1)
            if server_process.poll() is not None:
                show_error(
                    "Yoklama sunucusu başlatılamadı. 5000 numaralı bağlantı noktası kullanımda olabilir."
                )
                return

        gui_process = subprocess.Popen(
            [PYTHON, GUI],
            cwd=PROJECT_FOLDER,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        gui_process.wait()
    except OSError as error:
        show_error(f"Smart Attendance başlatılamadı:\n{error}")
    finally:
        if owns_server:
            stop_process(server_process)


if __name__ == "__main__":
    main()
