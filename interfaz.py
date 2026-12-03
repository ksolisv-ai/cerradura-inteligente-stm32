"""
Interfaz de la Cerradura Electronica (STM32 Nucleo) por UART.
Requiere:  python -m pip install pyserial pywin32
Ejecutar:  python interfaz.py
Los datos secretos de Telegram van en config_secreta.py (no en este archivo).
"""
import json
import queue
import smtplib
import ssl
import threading
import time
import tkinter as tk
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from tkinter import messagebox, ttk

import serial
from serial.tools import list_ports

try:
    import pythoncom             # viene con pywin32 (se instaló junto con pyttsx3)
    import win32com.client
except ImportError:
    pythoncom = None
    win32com = None

try:
    import winsound              # alarma sonora del computador (solo Windows)
except ImportError:
    winsound = None

BAUDIOS = 9600

# ---------- ALERTA DE INTRUSO (opcional) ----------
# 2.º error seguido: advertencia. 3.º error seguido: alerta crítica que pide respuesta.
INTENTOS_ALERTA = 2
# Los datos secretos viven en config_secreta.py (junto a este archivo), así no quedan escritos aquí.
try:
    from config_secreta import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
except ImportError:
    TELEGRAM_TOKEN = ""
    TELEGRAM_CHAT_ID = ""
try:
    from config_secreta import PALABRA_SECRETA   # opcional: si la defines, el desbloqueo la exige
except ImportError:
    PALABRA_SECRETA = ""
# Opción B: correo Gmail (necesita "contraseña de aplicación")
CORREO_ORIGEN = ""       # tu Gmail
CORREO_CLAVE = ""        # contraseña de aplicación de 16 letras
CORREO_DESTINO = ""      # a quién avisar (puede ser el mismo)
BLOQUEO_SEG = 3  # mismo tiempo que el firmware
ALARMA_SEG = 8   # duración de la alarma sonora al bloquear por completo

# Colores (tema rosa)
ROSA = "#F3A6C8"          # rosa pastel
ROSA_OSCURO = "#A64D79"    # rosa malva oscuro
FONDO = "#FFF6FA"          # fondo rosado muy claro
MORADO = "#C7B6E8"         # lila pastel
MORADO_OSCURO = "#75618F"
BLANCO = "#FFFFFF"
VERDE = "#3B9B78"
ROJO = "#C75B78"
GRIS = "#817783"
BORDE = "#F0DCE7"


def enviar_alerta(texto):
    """Envía el aviso por Telegram y/o correo. Devuelve una lista de mensajes de resultado."""
    resultados = []
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        try:
            datos = urllib.parse.urlencode({"chat_id": TELEGRAM_CHAT_ID, "text": texto}).encode()
            urllib.request.urlopen(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", datos, timeout=10)
            resultados.append("Mensaje de Telegram enviado")
        except Exception as e:
            resultados.append(f"No se pudo enviar el Telegram: {e}")
    if CORREO_ORIGEN and CORREO_CLAVE and CORREO_DESTINO:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Alerta de tu cerradura"
            msg["From"] = CORREO_ORIGEN
            msg["To"] = CORREO_DESTINO
            msg.set_content(texto)
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=10) as s:
                s.login(CORREO_ORIGEN, CORREO_CLAVE)
                s.send_message(msg)
            resultados.append("Correo enviado")
        except Exception as e:
            resultados.append(f"No se pudo enviar el correo: {e}")
    if not resultados:
        resultados.append("Alerta sin enviar: configura Telegram en config_secreta.py")
    return resultados


class Voz:
    """Dice frases en voz alta con la voz en español de Windows, sin bloquear la ventana."""

    def __init__(self):
        self.cola = queue.Queue()
        self.disponible = win32com is not None
        if self.disponible:
            threading.Thread(target=self._trabajo, daemon=True).start()

    def _trabajo(self):
        try:
            pythoncom.CoInitialize()
            voz = win32com.client.Dispatch("SAPI.SpVoice")
            for v in voz.GetVoices():
                desc = v.GetDescription().lower()
                if any(k in desc for k in ("spanish", "espa", "sabina", "helena", "laura", "pablo")):
                    voz.Voice = v
                    break
            voz.Volume = 100
        except Exception:
            self.disponible = False
            return
        while True:
            frase = self.cola.get()
            try:
                voz.Speak(frase)
            except Exception:
                pass

    def decir(self, frase):
        if self.disponible:
            self.cola.put(frase)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Cerradura Electrónica - Interfaz UART")
        self.geometry("1080x720")
        self.configure(bg=FONDO)
        self.minsize(960, 650)

        self.ser = None
        self.leyendo = False
        self.cola = queue.Queue()
        self.digitos = ""
        self.estado = "DESCONECTADO"
        self.t_error = 0.0
        self.aciertos = 0
        self.errores = 0
        self.errores_seguidos = 0
        self.alarma_activa = False
        self.escuchando_tg = False
        self.voz = Voz()
        self.voz_activa = tk.BooleanVar(value=True)

        self._crear_widgets()
        self._actualizar_puertos()
        if not self.voz.disponible:
            self._registrar("Voz del computador no disponible. Instala con: python -m pip install pywin32", "info")
        if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
            self.escuchando_tg = True
            threading.Thread(target=self._escuchar_telegram, daemon=True).start()
            self._registrar("Escuchando tus respuestas de Telegram (bloqueate / desbloqueate)", "info")
        else:
            self._registrar("Telegram sin configurar: crea config_secreta.py con tu token y tu id", "info")
        self.bind("<Key>", self._tecla_fisica)
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.after(100, self._procesar)

    # ---------- Interfaz ----------
    def _crear_widgets(self):
        # Estilo general: panel de seguridad en rosa y malva pastel
        self.configure(bg=FONDO)
        estilo = ttk.Style(self)
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure(
            "Pastel.TCombobox",
            fieldbackground=BLANCO,
            background=BLANCO,
            foreground=ROSA_OSCURO,
            padding=7
        )
        estilo.configure(
            "Pastel.Vertical.TScrollbar",
            background=MORADO,
            troughcolor="#F8EDF4",
            bordercolor="#F8EDF4",
            arrowcolor=ROSA_OSCURO
        )

        # Encabezado principal
        header = tk.Frame(self, bg=ROSA_OSCURO, height=105)
        header.pack(fill="x")
        header.pack_propagate(False)

        identidad = tk.Frame(header, bg=ROSA_OSCURO)
        identidad.pack(side="left", padx=28, pady=18)
        tk.Label(
            identidad, text="⌑", font=("Segoe UI Symbol", 27, "bold"),
            bg=ROSA_OSCURO, fg="#F8DCE9"
        ).pack(side="left", padx=(0, 13))
        textos = tk.Frame(identidad, bg=ROSA_OSCURO)
        textos.pack(side="left")
        tk.Label(
            textos, text="CERRADURA INTELIGENTE",
            font=("Segoe UI", 17, "bold"), bg=ROSA_OSCURO, fg="white"
        ).pack(anchor="w")
        tk.Label(
            textos, text="Panel de control y monitoreo · STM32 Nucleo",
            font=("Segoe UI", 9), bg=ROSA_OSCURO, fg="#F8DCE9"
        ).pack(anchor="w", pady=(3, 0))

        # Conexión serial en el extremo derecho
        conexion = tk.Frame(header, bg=ROSA_OSCURO)
        conexion.pack(side="right", padx=24, pady=20)
        tk.Label(conexion, text="PUERTO SERIAL", font=("Segoe UI", 8, "bold"),
                 bg=ROSA_OSCURO, fg="#F8DCE9").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 5))
        self.combo = ttk.Combobox(conexion, width=22, state="readonly", style="Pastel.TCombobox")
        self.combo.grid(row=1, column=0, padx=(0, 6))
        tk.Button(conexion, text="↻", font=("Segoe UI", 12, "bold"), width=3,
                  bg=MORADO, fg=MORADO_OSCURO, activebackground="#D8C9EF",
                  relief="flat", cursor="hand2",
                  command=self._actualizar_puertos).grid(row=1, column=1, padx=3)
        self.btn_conectar = tk.Button(
            conexion, text="Conectar", font=("Segoe UI", 9, "bold"),
            bg="#F8DCE9", fg=ROSA_OSCURO, activebackground="#F2C5D9",
            relief="flat", padx=15, pady=7, cursor="hand2",
            command=self._alternar_conexion
        )
        self.btn_conectar.grid(row=1, column=2, padx=(5, 0))
        tk.Checkbutton(
            header, text="Voz", variable=self.voz_activa,
            font=("Segoe UI", 9, "bold"), bg=ROSA_OSCURO, fg="white",
            selectcolor=ROSA_OSCURO, activebackground=ROSA_OSCURO,
            activeforeground="white"
        ).pack(side="right", padx=(0, 18), pady=29)

        # Área central: columna de operación + columna de monitoreo
        cuerpo = tk.Frame(self, bg=FONDO)
        cuerpo.pack(fill="both", expand=True, padx=22, pady=20)

        izquierda = tk.Frame(cuerpo, bg=FONDO, width=390)
        izquierda.pack(side="left", fill="y")
        izquierda.pack_propagate(False)

        derecha = tk.Frame(cuerpo, bg=FONDO)
        derecha.pack(side="left", fill="both", expand=True, padx=(18, 0))

        # Tarjeta de estado: protagonista del panel
        estado_card = tk.Frame(izquierda, bg=BLANCO, highlightthickness=1,
                               highlightbackground=BORDE)
        estado_card.pack(fill="x", pady=(0, 14))
        tk.Label(estado_card, text="ESTADO DEL SISTEMA", font=("Segoe UI", 9, "bold"),
                 bg=BLANCO, fg=GRIS).pack(anchor="w", padx=18, pady=(15, 8))
        self.lbl_estado = tk.Label(
            estado_card, text="DESCONECTADO", font=("Segoe UI", 19, "bold"),
            bg=GRIS, fg="white", padx=16, pady=13
        )
        self.lbl_estado.pack(fill="x", padx=16)
        self.lbl_info = tk.Label(
            estado_card, text="Conéctate a la placa para comenzar",
            bg=BLANCO, fg=GRIS, font=("Segoe UI", 9),
            wraplength=330, justify="center"
        )
        self.lbl_info.pack(fill="x", padx=14, pady=(10, 15))

        # Tarjeta de contraseña / teclado
        teclado_card = tk.Frame(izquierda, bg=BLANCO, highlightthickness=1,
                                highlightbackground=BORDE)
        teclado_card.pack(fill="both", expand=True)
        tk.Label(teclado_card, text="ACCESO", font=("Segoe UI", 9, "bold"),
                 bg=BLANCO, fg=GRIS).pack(anchor="w", padx=18, pady=(15, 0))
        tk.Label(teclado_card, text="Digita tu contraseña", font=("Segoe UI", 13, "bold"),
                 bg=BLANCO, fg=ROSA_OSCURO).pack(pady=(4, 0))
        self.lbl_digitos = tk.Label(
            teclado_card, text="—  —  —  —", font=("Consolas", 25, "bold"),
            bg="#FFF2F7", fg=ROSA_OSCURO, pady=10
        )
        self.lbl_digitos.pack(fill="x", padx=22, pady=12)

        pad = tk.Frame(teclado_card, bg=BLANCO)
        pad.pack(pady=(0, 7))
        orden = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "#", "0", "*"]
        self.botones = []
        for i, t in enumerate(orden):
            if t == "#":
                bg, fg, texto = MORADO, MORADO_OSCURO, "⌑\nBloquear"
            elif t == "*":
                bg, fg, texto = ROSA, ROSA_OSCURO, "↗\nAbrir"
            else:
                bg, fg, texto = "#FFF8FB", ROSA_OSCURO, t
            b = tk.Button(
                pad, text=texto, width=8, height=2,
                font=("Segoe UI", 11, "bold"), bg=bg, fg=fg,
                activebackground="#F2D7E5", activeforeground=ROSA_OSCURO,
                disabledforeground="#C8B8C1", relief="flat",
                highlightthickness=1, highlightbackground=BORDE,
                cursor="hand2", state="disabled",
                command=lambda c=t: self._enviar(c)
            )
            b.grid(row=i // 3, column=i % 3, padx=5, pady=4, sticky="nsew")
            self.botones.append(b)

        tk.Button(
            teclado_card, text="◎  Simular presencia",
            font=("Segoe UI", 9, "bold"), bg="#F0EAF8", fg=MORADO_OSCURO,
            activebackground="#E5D9F2", relief="flat", cursor="hand2",
            command=lambda: self.cola.put("PRESENCIA")
        ).pack(fill="x", padx=22, pady=(7, 16))

        # Tarjetas de métricas
        tk.Label(derecha, text="RESUMEN DE ACTIVIDAD",
                 font=("Segoe UI", 9, "bold"), bg=FONDO, fg=GRIS).pack(anchor="w", pady=(0, 8))
        metricas = tk.Frame(derecha, bg=FONDO)
        metricas.pack(fill="x", pady=(0, 16))

        tarjeta_ok = tk.Frame(metricas, bg="#F0F8F4", highlightthickness=1,
                              highlightbackground="#D9EDE3")
        tarjeta_ok.pack(side="left", fill="both", expand=True, padx=(0, 7))
        tk.Label(tarjeta_ok, text="✓", font=("Segoe UI", 18, "bold"),
                 bg="#F0F8F4", fg=VERDE).pack(anchor="w", padx=14, pady=(10, 0))
        self.lbl_ok = tk.Label(tarjeta_ok, text="Aperturas: 0", font=("Segoe UI", 13, "bold"),
                               bg="#F0F8F4", fg=VERDE)
        self.lbl_ok.pack(anchor="w", padx=14, pady=(0, 12))

        tarjeta_err = tk.Frame(metricas, bg="#FFF1F5", highlightthickness=1,
                               highlightbackground="#F0D6E0")
        tarjeta_err.pack(side="left", fill="both", expand=True, padx=(7, 0))
        tk.Label(tarjeta_err, text="!", font=("Segoe UI", 18, "bold"),
                 bg="#FFF1F5", fg=ROJO).pack(anchor="w", padx=14, pady=(10, 0))
        self.lbl_err = tk.Label(tarjeta_err, text="Errores: 0", font=("Segoe UI", 13, "bold"),
                                bg="#FFF1F5", fg=ROJO)
        self.lbl_err.pack(anchor="w", padx=14, pady=(0, 12))

        # Registro de eventos en una tarjeta amplia
        registro_card = tk.Frame(derecha, bg=BLANCO, highlightthickness=1,
                                 highlightbackground=BORDE)
        registro_card.pack(fill="both", expand=True)
        cabecera_log = tk.Frame(registro_card, bg=BLANCO)
        cabecera_log.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(cabecera_log, text="Registro de eventos", font=("Segoe UI", 13, "bold"),
                 bg=BLANCO, fg=ROSA_OSCURO).pack(side="left")
        tk.Button(
            cabecera_log, text="Limpiar", font=("Segoe UI", 8, "bold"),
            bg="#F7ECF2", fg=ROSA_OSCURO, activebackground="#F0DCE7",
            relief="flat", cursor="hand2", command=self._limpiar_log
        ).pack(side="right")

        marco = tk.Frame(registro_card, bg=BLANCO)
        marco.pack(fill="both", expand=True, padx=15, pady=(0, 14))
        self.log = tk.Text(
            marco, height=12, state="disabled", font=("Consolas", 9),
            bg="#FFFBFD", fg="#625560", relief="flat",
            padx=12, pady=10, wrap="word", insertbackground=ROSA_OSCURO
        )
        sb = ttk.Scrollbar(marco, command=self.log.yview, style="Pastel.Vertical.TScrollbar")
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log.tag_config("ok", foreground=VERDE)
        self.log.tag_config("err", foreground=ROJO)
        self.log.tag_config("info", foreground=GRIS)
        self.log.tag_config("tx", foreground=ROSA_OSCURO)

        tk.Label(
            derecha, text="También puedes usar el teclado físico del computador: 0–9, * y #",
            bg=FONDO, fg=GRIS, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(9, 0))

    # ---------- Puerto serial ----------
    def _actualizar_puertos(self):
        puertos = [f"{p.device} - {p.description}" for p in list_ports.comports()]
        self.combo["values"] = puertos
        if puertos:
            elegido = next((p for p in puertos if "STLink" in p or "STMicro" in p), puertos[0])
            self.combo.set(elegido)
        else:
            self.combo.set("")

    def _alternar_conexion(self):
        if self.ser:
            self._desconectar()
            return
        if not self.combo.get():
            messagebox.showwarning("Sin puerto", "No hay puerto seleccionado. Conecta la placa y pulsa Actualizar.")
            return
        nombre = self.combo.get().split(" - ")[0]
        try:
            self.ser = serial.Serial(nombre, BAUDIOS, timeout=0.2)
        except serial.SerialException as e:
            messagebox.showerror("No se pudo abrir el puerto",
                                 f"{e}\n\nCierra cualquier otro programa que use el puerto (miniterm, Tera Term, PuTTY).")
            self.ser = None
            return
        self.leyendo = True
        threading.Thread(target=self._leer, daemon=True).start()
        self.btn_conectar.config(text="Desconectar")
        for b in self.botones:
            b.config(state="normal")
        self._set_estado("BLOQUEADO", GRIS, f"Conectado a {nombre}")
        self._registrar(f"Conectado a {nombre} a {BAUDIOS} baudios", "info")

    def _desconectar(self):
        self.leyendo = False
        self.alarma_activa = False
        time.sleep(0.3)
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        self.btn_conectar.config(text="Conectar")
        for b in self.botones:
            b.config(state="disabled")
        self._set_estado("DESCONECTADO", GRIS, "Conéctate a la placa")
        self._registrar("Desconectado", "info")

    def _leer(self):
        while self.leyendo and self.ser:
            try:
                linea = self.ser.readline().decode(errors="ignore").strip()
            except Exception:
                self.cola.put("__PERDIDA__")
                return
            if linea:
                self.cola.put(linea)

    def _enviar(self, c):
        if not self.ser:
            return
        if self.estado == "BLOQUEO TOTAL":
            self._registrar("Bloqueo total activo: el sistema no acepta entradas", "info")
            return
        if self.estado == "ERROR":
            self._registrar("Teclado bloqueado, espera unos segundos", "info")
            return
        try:
            self.ser.write(c.encode())
        except Exception as e:
            self._registrar(f"Error al enviar: {e}", "err")
            return
        if c.isdigit():
            self.digitos = (self.digitos + c)[-4:]
        else:
            self.digitos = ""
        self._pintar_digitos()
        self._registrar(f"Enviado: {c}", "tx")

    def _tecla_fisica(self, ev):
        if ev.char and ev.char in "0123456789*#" and self.ser:
            self._enviar(ev.char)

    # ---------- Telegram: escuchar tus respuestas ----------
    def _escuchar_telegram(self):
        base = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
        offset = None
        try:   # ignora los mensajes viejos: solo cuentan los que lleguen a partir de ahora
            with urllib.request.urlopen(base + "/getUpdates?offset=-1&timeout=0", timeout=15) as r:
                res = json.load(r).get("result", [])
            if res:
                offset = res[-1]["update_id"] + 1
        except Exception as e:
            self.cola.put("__ALERTA__|No se pudo iniciar la escucha de Telegram: " + str(e))
            return
        while self.escuchando_tg:
            try:
                url = base + "/getUpdates?timeout=25"
                if offset is not None:
                    url += f"&offset={offset}"
                with urllib.request.urlopen(url, timeout=35) as r:
                    datos = json.load(r)
                for u in datos.get("result", []):
                    offset = u["update_id"] + 1
                    m = u.get("message") or {}
                    # solo se obedece a tu chat; los demás mensajes se ignoran
                    if str(m.get("chat", {}).get("id")) == str(TELEGRAM_CHAT_ID) and m.get("text"):
                        self.cola.put("__TG__|" + m["text"])
            except Exception:
                time.sleep(5)

    def _comando_telegram(self, texto):
        t = unicodedata.normalize("NFD", texto.lower())
        t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")   # quita tildes
        self._registrar(f"Telegram: {texto}", "info")
        if "desbloque" in t:
            if PALABRA_SECRETA and PALABRA_SECRETA.lower() not in t:
                self._avisar("Falta la palabra secreta. No se desbloqueó.")
            elif not self.ser:
                self._avisar("La cerradura no está conectada al computador.")
            elif self.estado != "BLOQUEO TOTAL":
                self._avisar("La cerradura no está en bloqueo total.")
            else:
                self.ser.write(b"U")
        elif "bloque" in t:
            if not self.ser:
                self._avisar("La cerradura no está conectada al computador.")
            elif self.estado == "BLOQUEO TOTAL":
                self._avisar("La cerradura ya está bloqueada por completo.")
            else:
                self.ser.write(b"L")

    def _avisar(self, texto):
        def tarea():
            for r in enviar_alerta(texto):
                self.cola.put("__ALERTA__|" + r)
        threading.Thread(target=tarea, daemon=True).start()

    def _alarma(self, segundos=ALARMA_SEG):
        if winsound is None:
            return
        self.alarma_activa = True

        def tarea():
            fin = time.time() + segundos
            while self.alarma_activa and time.time() < fin:
                for f in (1000, 1600):
                    if not self.alarma_activa:
                        break
                    try:
                        winsound.Beep(f, 250)
                    except Exception:
                        return
        threading.Thread(target=tarea, daemon=True).start()

    # ---------- Procesar mensajes de la placa ----------
    def _procesar(self):
        try:
            while True:
                linea = self.cola.get_nowait()
                self._manejar(linea)
        except queue.Empty:
            pass

        if self.estado == "ERROR":
            restante = max(0.0, BLOQUEO_SEG - (time.time() - self.t_error))
            self.lbl_info.config(text=f"Teclado bloqueado: {restante:.1f} s")
        self.after(100, self._procesar)

    def _manejar(self, linea):
        if linea == "__PERDIDA__":
            self._registrar("Se perdió la conexión con la placa", "err")
            self._desconectar()
        elif linea.startswith("__ALERTA__|"):
            self._registrar(linea.split("|", 1)[1], "err")
        elif linea.startswith("__TG__|"):
            self._comando_telegram(linea.split("|", 1)[1])
        elif linea.startswith("TECLA=") and len(linea) >= 7:
            # tecla pulsada en el teclado de la placa: se muestra como si se hubiera escrito en el PC
            c = linea[6]
            if c.isdigit():
                self.digitos = (self.digitos + c)[-4:]
            elif c in "*#AB":
                self.digitos = ""
            self._pintar_digitos()
            self._registrar(f"Tecla de la placa: {c}", "tx")
        elif linea == "ABIERTO":
            self.aciertos += 1
            self.lbl_ok.config(text=f"Aperturas: {self.aciertos}")
            self._set_estado("ABIERTO", VERDE, "Cerradura abierta (LED encendido)")
            self.digitos = ""
            self._pintar_digitos()
            self._registrar("ABIERTO - clave correcta", "ok")
            self._hablar("Bienvenida Karen, puerta abierta")
            self.errores_seguidos = 0
        elif linea == "ERROR":
            self.errores += 1
            self.lbl_err.config(text=f"Errores: {self.errores}")
            self.t_error = time.time()
            self._set_estado("ERROR", ROJO, "Clave incorrecta")
            self.digitos = ""
            self._pintar_digitos()
            self._registrar("ERROR - clave incorrecta, bloqueo de 3 s", "err")
            self._hablar("Tú no eres Karen... Vuelve a digitar tu contraseña.")
            self.errores_seguidos += 1
            if self.errores_seguidos == 2:
                self._lanzar_alerta(self.errores_seguidos, nivel="advertencia")
            elif self.errores_seguidos == 3:
                self._lanzar_alerta(self.errores_seguidos, nivel="critica")
        elif linea == "BLOQUEO_TOTAL":
            self.digitos = ""
            self._pintar_digitos()
            self._set_estado("BLOQUEO TOTAL", ROJO,
                             "Bloqueo total: no acepta entradas hasta que escribas «desbloqueate que soy yo»")
            for b in self.botones:
                b.config(state="disabled")
            self._registrar("BLOQUEO TOTAL activado por orden de Telegram", "err")
            self._hablar("Alarma. Bloqueo total activado.")
            self._alarma()
            self._avisar("Cerradura bloqueada por completo. Para desbloquearla responde: desbloqueate que soy yo")
        elif linea == "DESBLOQUEADO":
            self.alarma_activa = False
            self.errores_seguidos = 0
            self.digitos = ""
            self._pintar_digitos()
            self._set_estado("BLOQUEADO", GRIS, "Esperando clave")
            if self.ser:
                for b in self.botones:
                    b.config(state="normal")
            self._registrar("Sistema desbloqueado por orden de Telegram", "ok")
            self._hablar("Sistema desbloqueado")
            self._avisar("Cerradura desbloqueada. Vuelve a operar con normalidad.")
        elif linea == "PRESENCIA":
            self._registrar("Alguien se acerca", "info")
            if self.estado != "BLOQUEO TOTAL":
                self._hablar("Bienvenida Karen, digita tu contraseña")
        elif linea in ("BLOQUEADO", "LISTO", "CERRADURA LISTA"):
            estaba_abierta = (self.estado == "ABIERTO")
            self.digitos = ""
            self._pintar_digitos()
            self._set_estado("BLOQUEADO", GRIS, "Esperando clave")
            self._registrar(linea, "info")
            if linea == "BLOQUEADO" and estaba_abierta:
                self._hablar("Puerta cerrada")
        else:
            self._registrar(linea, "info")  # por ejemplo las líneas de diagnóstico F? C????

    # ---------- Ayudas de pantalla ----------
    def _lanzar_alerta(self, n, nivel="advertencia"):
        hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        if nivel == "advertencia":
            texto = (
                f"ADVERTENCIA: se registraron {n} intentos fallidos consecutivos "
                f"en la cerradura ({hora})."
            )
        else:
            texto = (
                f"ALERTA CRÍTICA: se registraron {n} intentos fallidos consecutivos. "
                f"Podría tratarse de un intento de acceso no autorizado ({hora}). "
                "Se recomienda contactar a las autoridades. "
                "Si no eres tú, responde BLOQUEATE y me bloqueo por completo "
                "hasta recibir tus indicaciones."
            )
        self._registrar(texto, "err")

        def tarea():
            for r in enviar_alerta(texto):
                self.cola.put("__ALERTA__|" + r)
        threading.Thread(target=tarea, daemon=True).start()

    def _hablar(self, frase):
        if self.voz_activa.get():
            self.voz.decir(frase)
            self._registrar(f"Voz: {frase}", "info")

    def _set_estado(self, texto, color, info):
        self.estado = texto
        self.lbl_estado.config(text=texto, bg=color)
        self.lbl_info.config(text=info)

    def _pintar_digitos(self):
        puntos = ["●"] * len(self.digitos) + ["-"] * (4 - len(self.digitos))
        self.lbl_digitos.config(text=" ".join(puntos))

    def _registrar(self, texto, tag="info"):
        hora = datetime.now().strftime("%H:%M:%S")
        self.log.config(state="normal")
        self.log.insert("end", f"[{hora}] {texto}\n", tag)
        self.log.see("end")
        self.log.config(state="disabled")

    def _limpiar_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")

    def _cerrar(self):
        self.leyendo = False
        self.escuchando_tg = False
        self.alarma_activa = False
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
