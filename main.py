import sys
import math
import psutil
import asyncio
import os
import random
import threading
import tempfile
import json
import webbrowser
import time
import base64
import ctypes
from io import BytesIO
from PySide6.QtWidgets import (
    QApplication, QWidget, QLineEdit, QComboBox,
    QTextEdit, QPushButton, QGraphicsDropShadowEffect, QMessageBox
)
from PySide6.QtCore import Qt, QUrl, QTimer, Signal, QObject
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QVideoSink
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QIcon
import ollama
from openai import OpenAI
import edge_tts

# Load environment variables from .env if present (no hardcoded secrets)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

try:
    myappid = 'jivia.personal.assistant.1.0'
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception:
    pass

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False

BRIDGE_FILE = os.path.join(os.path.expanduser("~"), ".jivia_speech_bridge.txt")
MEMORY_FILE = os.path.join(os.path.expanduser("~"), ".jivia_memory_core.json")
TODO_FILE = os.path.join(os.path.expanduser("~"), ".jivia_todo_list.json")

class WorkerSignals(QObject):
    response_ready = Signal(str)
    audio_ready = Signal(str)

class WebAutomationAgent:
    def perform_browser_task(self, query):
        if not PLAYWRIGHT_AVAILABLE:
            return
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                page = browser.new_page()
                page.goto("https://www.google.com")
                page.fill("textarea[name='q']", query)
                page.press("textarea[name='q']", "Enter")
                page.wait_for_timeout(7000)
                browser.close()
        except Exception as e:
            print(f"Web Automation Error: {e}")

class Particle:
    def __init__(self, width, height):
        self.reset(width, height)

    def reset(self, width, height):
        self.x = width / 2 + random.uniform(-150, 150)
        self.y = height / 2 + random.uniform(-150, 150)
        self.vx = random.uniform(-1.5, 1.5)
        self.vy = random.uniform(-1.5, 1.5)
        self.size = random.uniform(1.5, 3.5)
        self.mode = random.choice(['random', 'circle'])
        self.angle = random.uniform(0, 2 * math.pi)
        self.orbit_radius = random.uniform(60, 180)
        self.orbit_speed = random.uniform(0.03, 0.07)

    def update(self, width, height, is_thinking):
        cx, cy = width / 2, height / 2
        if is_thinking:
            if self.mode == 'circle':
                self.angle += self.orbit_speed
                self.x = cx + math.cos(self.angle) * self.orbit_radius
                self.y = cy + math.sin(self.angle) * self.orbit_radius
            else:
                self.x += self.vx * 1.5
                self.y += self.vy * 1.5
        else:
            self.x += self.vx * 0.5
            self.y += self.vy * 0.5

        if not (0 <= self.x <= width and 0 <= self.y <= height):
            self.reset(width, height)


class JiviaWindow(QWidget):
    def __init__(self, mp4_filename):
        super().__init__()
        self.setWindowTitle("J.I.V.I.A. | Holographic Interface")
        self.resize(1920, 1080)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet("background-color: #050a12;")
        icon_path = os.getenv("JIVIA_ICON_PATH", "assets/icon.ico")
        self.setWindowIcon(QIcon(icon_path))

        self.angle = 0
        self.cpu_usage = 0
        self.ram_usage = 0
        self.conversation_history = []
        self.current_frame = None
        self.last_command = ""
        self.pending_wiki_topic = None
        self.awaiting_search_topic = False
        self.mic_enabled = False  # voice input disabled by default; user must opt in via toggle

        self.show_intro_video = True
        self.jivia_status = "INITIALIZING..."

        self.theme_color = "#56eaff"
        self.theme_rgb = (86, 234, 255)

        groq_key = os.getenv("GROQ_API_KEY")
        if not groq_key:
            QMessageBox.warning(
                self,
                "Missing API Key",
                "GROQ_API_KEY is not set.\n"
                "Copy .env.example to .env and add your Groq key before running J.I.V.I.A.\n"
                "AI chat and screen vision will be unavailable until credentials are configured.",
            )
            self.cloud_client = None
        else:
            self.cloud_client = OpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=groq_key,
            )

        self.ai_model = "gemini-1.5-flash"
        self.model_backend = "gemini"

        self.professional_instruction = (
            "You are J.I.V.I.A., an advanced, highly efficient, and professional female personal AI assistant. "
            "Keep responses concise, direct, helpful, and natural (1-2 sentences max). Address the user as Sir. "
            "MANDATORY GRAMMAR RULE: When speaking or replying in Hindi or Hinglish, you MUST always use female pronouns and verb endings for yourself "
            "(e.g., use 'kar sakti hu', 'bataungi', 'dekh lungi', 'madad karungi', 'kar rahi hu' instead of male forms). "
            "Never reply in pure English if the user speaks Hindi/Hinglish. Use a professional yet warm tone with ellipses. Avoid emojis."
        )

        self.system_instruction = self.professional_instruction
        self.todo_list = self.load_todos()

        self.audio_queue = []
        self.is_speaking = False
        self.temp_audio_files = set()
        self.current_audio_file = None

        self.signals = WorkerSignals()
        self.signals.response_ready.connect(self.on_ai_response_received)
        self.signals.audio_ready.connect(self.on_audio_file_ready)

        self.particles = [Particle(1920, 1080) for _ in range(100)]

        self.audio_output = QAudioOutput()
        self.audio_output.setVolume(1.0)
        self.speech_player = QMediaPlayer()
        self.speech_player.setAudioOutput(self.audio_output)
        self.speech_player.playbackStateChanged.connect(self.check_audio_queue)
        self.speech_player.errorOccurred.connect(lambda error, msg: print(f"QMediaPlayer Error [{error}]: {msg}"))

        self.player = QMediaPlayer()
        self.video_sink = QVideoSink()
        self.player.setVideoSink(self.video_sink)
        self.video_sink.videoFrameChanged.connect(self.on_video_frame_changed)

        self.player.setSource(QUrl.fromLocalFile(mp4_filename))
        self.player.play()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(30)

        self.telemetry_timer = QTimer(self)
        self.telemetry_timer.timeout.connect(self.update_telemetry)
        self.telemetry_timer.start(1000)

        self.bridge_timer = QTimer(self)
        self.bridge_timer.setInterval(1000)
        self.bridge_timer.timeout.connect(self.check_voice_bridge)
        self.bridge_timer.start()

        QTimer.singleShot(1000, lambda: self.generate_and_queue("All systems online. Welcome back, Sir."))
        QTimer.singleShot(4000, self.transition_to_dashboard)

        self.init_ui()

    def init_ui(self):
        self.model_selector = QComboBox(self)
        self.model_selector.setGeometry(1640, 35, 240, 35)
        self.model_selector.addItem("🚀 GPT-OSS 20B (Groq)", ("openai/gpt-oss-20b", "groq"))
        self.model_selector.addItem("🚀 GPT-OSS 120B (Groq)", ("openai/gpt-oss-120b", "groq"))
        self.model_selector.addItem("🤖 Qwen 2.5 3B (Ollama)", ("qwen2.5:3b", "ollama"))
        self.model_selector.setStyleSheet(self.get_dropdown_stylesheet())
        self.model_selector.hide()
        self.model_selector.currentIndexChanged.connect(self.on_model_changed)

        self.theme_selector = QComboBox(self)
        self.theme_selector.setGeometry(1380, 35, 240, 35)
        self.theme_selector.addItem("💠 Cyber Cyan", "cyan")
        self.theme_selector.addItem("🔮 Neon Violet", "violet")
        self.theme_selector.addItem("🌿 Emerald Matrix", "emerald")
        self.theme_selector.setStyleSheet(self.get_dropdown_stylesheet())
        self.theme_selector.hide()
        self.theme_selector.currentIndexChanged.connect(self.on_theme_changed)

        self.chat_display = QTextEdit(self)
        self.chat_display.setGeometry(1380, 85, 500, 320)
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("""
            QTextEdit {
                background-color: rgba(5, 10, 18, 200);
                color: #56eaff;
                border: 1px solid #56eaff;
                border-radius: 12px;
                font-family: Consolas;
                font-size: 12px;
                padding: 10px;
            }
        """)
        self.chat_display.hide()

        self.command_input = QLineEdit(self)
        self.command_input.setGeometry(40, 1000, 725, 40)
        self.command_input.setStyleSheet("""
            QLineEdit {
                background-color: rgba(5, 10, 18, 220);
                color: #56eaff;
                border: 1px solid #56eaff;
                border-radius: 8px;
                font-family: Consolas;
                font-size: 13px;
                padding-left: 12px;
            }
        """)
        self.command_input.setPlaceholderText("Enter command or query...")
        self.command_input.hide()
        self.command_input.returnPressed.connect(self.process_text_command)

        self.input_glow = QGraphicsDropShadowEffect(self)
        self.input_glow.setBlurRadius(15)
        self.input_glow.setColor(QColor(86, 234, 255, 150))
        self.input_glow.setOffset(0, 0)
        self.command_input.setGraphicsEffect(self.input_glow)

        self.mic_button = QPushButton("🎙️ Mic: ON", self)
        self.mic_button.setGeometry(780, 1000, 140, 40)
        self.mic_button.setStyleSheet(self.get_mic_button_stylesheet())
        self.mic_button.hide()
        self.mic_button.clicked.connect(self.toggle_mic)

    def get_dropdown_stylesheet(self):
        return f"""
            QComboBox {{
                background-color: rgba(5, 10, 18, 220);
                color: {self.theme_color};
                border: 1px solid {self.theme_color};
                border-radius: 8px;
                font-family: Consolas;
                font-size: 12px;
                padding-left: 8px;
            }}
            QComboBox::drop-down {{ border: 0px; }}
            QComboBox QAbstractItemView {{
                background-color: #050a12;
                color: {self.theme_color};
                selection-background-color: #1b3b50;
                border: 1px solid {self.theme_color};
            }}
        """

    def get_mic_button_stylesheet(self):
        if self.mic_enabled:
            return f"""
                QPushButton {{
                    background-color: rgba(5, 10, 18, 220);
                    color: {self.theme_color};
                    border: 1px solid {self.theme_color};
                    border-radius: 8px;
                    font-family: Consolas;
                    font-size: 12px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: rgba(27, 59, 80, 220);
                }}
            """
        return """
            QPushButton {
                background-color: rgba(40, 10, 15, 220);
                color: #ff5c77;
                border: 1px solid #ff5c77;
                border-radius: 8px;
                font-family: Consolas;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(70, 15, 25, 220);
            }
        """

    def toggle_mic(self):
        self.mic_enabled = not self.mic_enabled
        self.mic_button.setText("🎙️ Mic: ON" if self.mic_enabled else "🔇 Mic: OFF")
        self.mic_button.setStyleSheet(self.get_mic_button_stylesheet())
        status_msg = "Voice input enabled, Sir." if self.mic_enabled else "Voice input muted, Sir."
        self.append_chat("System", status_msg)
        self.generate_and_queue(status_msg)

    def load_todos(self):
        if os.path.exists(TODO_FILE):
            try:
                with open(TODO_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def save_todos(self):
        try:
            with open(TODO_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.todo_list, f, indent=4)
        except Exception as e:
            print(f"Todo save error: {e}")

    def on_model_changed(self, index):
        model_data = self.model_selector.itemData(index)
        self.ai_model, self.model_backend = model_data

    def on_theme_changed(self, index):
        theme = self.theme_selector.itemData(index)
        themes = {
            "cyan": ("#56eaff", (86, 234, 255)),
            "violet": ("#d946ef", (217, 70, 239)),
            "emerald": ("#34d399", (52, 211, 153))
        }
        if theme in themes:
            self.theme_color, self.theme_rgb = themes[theme]

        sheet = self.get_dropdown_stylesheet()
        self.model_selector.setStyleSheet(sheet)
        self.theme_selector.setStyleSheet(sheet)
        self.mic_button.setStyleSheet(self.get_mic_button_stylesheet())
        self.command_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: rgba(5, 10, 18, 220);
                color: {self.theme_color};
                border: 1px solid {self.theme_color};
                border-radius: 8px;
                font-family: Consolas;
                font-size: 13px;
                padding-left: 12px;
            }}
        """)
        self.chat_display.setStyleSheet(f"""
            QTextEdit {{
                background-color: rgba(5, 10, 18, 200);
                color: {self.theme_color};
                border: 1px solid {self.theme_color};
                border-radius: 12px;
                font-family: Consolas;
                font-size: 12px;
                padding: 10px;
            }}
        """)
        self.input_glow.setColor(QColor(*self.theme_rgb, 150))
        self.update()

    def append_chat(self, sender, text):
        self.chat_display.append(f"<b>{sender}:</b> {text}")
        scrollbar = self.chat_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def generate_and_queue(self, text):
        if not text.strip():
            return

        def process_audio():
            try:
                import re
                emoji_pattern = re.compile(
                    r"["
                    r"\U00010000-\U0010ffff"
                    r"\u2600-\u27BF"
                    r"]+", flags=re.UNICODE
                )
                clean_speech_text = emoji_pattern.sub(r'', text)

                async def run_edge_tts():
                    temp_dir = tempfile.gettempdir()
                    filename = os.path.join(temp_dir, f"jivia_speech_{random.randint(10000, 99999)}.mp3")
                    communicate = edge_tts.Communicate(clean_speech_text, "hi-IN-SwaraNeural")
                    await communicate.save(filename)
                    self.signals.audio_ready.emit(filename)

                asyncio.run(run_edge_tts())
            except Exception as e:
                print(f"Edge-TTS Exception: {e}")

        threading.Thread(target=process_audio, daemon=True).start()

    def on_audio_file_ready(self, filename):
        self.audio_queue.append(filename)
        if not self.is_speaking:
            self.play_next_in_queue()

    def play_next_in_queue(self):
        # Clean up the previously played temp MP3 so artifacts don't accumulate
        if self.current_audio_file and os.path.exists(self.current_audio_file):
            try:
                os.remove(self.current_audio_file)
                self.temp_audio_files.discard(self.current_audio_file)
            except Exception:
                pass
        self.current_audio_file = None

        if self.audio_queue:
            self.is_speaking = True
            filename = os.path.abspath(self.audio_queue.pop(0))
            self.current_audio_file = filename
            self.temp_audio_files.add(filename)
            self.speech_player.setSource(QUrl.fromLocalFile(filename))
            self.speech_player.play()
        else:
            self.is_speaking = False

    def check_audio_queue(self, state):
        if state == QMediaPlayer.PlaybackState.StoppedState and self.is_speaking:
            self.play_next_in_queue()

    def transition_to_dashboard(self):
        self.player.stop()
        self.show_intro_video = False
        self.jivia_status = "AWAITING INPUT..."
        self.play_next_in_queue()
        for widget in [self.model_selector, self.theme_selector, self.chat_display, self.command_input, self.mic_button]:
            widget.show()
        self.command_input.setFocus()
        self.update()

    def check_voice_bridge(self):
        if os.path.exists(BRIDGE_FILE):
            try:
                with open(BRIDGE_FILE, "r", encoding="utf-8") as f:
                    command = f.read().strip()
                if command:
                    with open(BRIDGE_FILE, "w", encoding="utf-8") as f:
                        f.write("")
                    if not self.mic_enabled:
                        return
                    if command == self.last_command:
                        return
                    self.last_command = command
                    self.append_chat("You (Voice)", command)
                    self.handle_command_string(command)
            except Exception:
                pass

    def process_text_command(self):
        prompt = self.command_input.text().strip()
        self.command_input.clear()
        if prompt:
            self.append_chat("You (Text)", prompt)
            self.handle_command_string(prompt)

    def handle_command_string(self, prompt):
        command = prompt.lower()

        if command in ["stop", "ruk jao", "chup", "bas", "halt", "quiet"]:
            self.audio_queue.clear()
            self.speech_player.stop()
            self.is_speaking = False
            self.awaiting_search_topic = False
            self.jivia_status = "AWAITING INPUT..."
            self.update()
            # Clean up any temp audio file currently playing
            if self.current_audio_file and os.path.exists(self.current_audio_file):
                try:
                    os.remove(self.current_audio_file)
                    self.temp_audio_files.discard(self.current_audio_file)
                except Exception:
                    pass
            self.current_audio_file = None
            self.append_chat("J.I.V.I.A.", "Ruk gayi hu, Sir.")
            return

        if self.pending_wiki_topic:
            if any(k in command for k in ["yes", "haan", "open it", "khol do", "sure", "yup"]):
                webbrowser.open(f"https://en.wikipedia.org/wiki/{self.pending_wiki_topic.replace(' ', '_')}")
                reply = f"Wikipedia open kar rahi hu {self.pending_wiki_topic} ke liye, Sir."
            else:
                reply = "Theek hai, Sir."
            self.pending_wiki_topic = None
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "automate web" in command or "browse for" in command:
            query = command.replace("automate web", "").replace("browse for", "").strip()
            if query:
                reply = f"Browser automation start kar rahi hu for {query}, Sir."
                self.generate_and_queue(reply)
                self.append_chat("J.I.V.I.A.", reply)
                threading.Thread(target=WebAutomationAgent().perform_browser_task, args=(query,), daemon=True).start()
            else:
                reply = "Kya search karu browser me, Sir?"
                self.generate_and_queue(reply)
                self.append_chat("J.I.V.I.A.", reply)
            return

        if self.awaiting_search_topic:
            query = prompt
            self.awaiting_search_topic = False
            webbrowser.open(f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}")
            reply = f"YouTube pe {query} search kar rahi hu, Sir."

            if PYAUTOGUI_AVAILABLE:
                def auto_click_first_video():
                    time.sleep(4.0)
                    for _ in range(7):
                        pyautogui.press('tab')
                        time.sleep(0.15)
                    pyautogui.press('enter')
                threading.Thread(target=auto_click_first_video, daemon=True).start()

            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if any(k in command for k in ["see the screen", "see my screen", "look at my screen", "what's on my screen", "what do you see", "screen dikhai", "screen dekh"]):
            if PYAUTOGUI_AVAILABLE:
                confirm = QMessageBox.question(
                    self,
                    "Screen Vision Privacy",
                    "This will capture your desktop screen and send it to a cloud AI service (Google Gemini) for analysis. "
                    "Make sure no sensitive data, passwords, or personal information is visible on screen. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if confirm != QMessageBox.StandardButton.Yes:
                    reply = "Screen capture cancel kar diya hai, Sir."
                    self.generate_and_queue(reply)
                    self.append_chat("J.I.V.I.A.", reply)
                    return
                self.jivia_status = "THINKING..."
                self.update()
                threading.Thread(target=lambda: self.signals.response_ready.emit(self.analyze_screen_with_ai(prompt)), daemon=True).start()
            else:
                reply = "PyAutoGUI required hai screen vision ke liye, Sir."
                self.generate_and_queue(reply)
                self.append_chat("J.I.V.I.A.", reply)
            return

        if "click" in command:
            if PYAUTOGUI_AVAILABLE:
                pyautogui.click()
                reply = "Click kar diya hai, Sir."
            else:
                reply = "PyAutoGUI module installed nahi hai, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if any(k in command for k in ["minimize", "corner", "chota", "hide"]):
            self.showMinimized()
            reply = "Corner me minimize kar rahi hu, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if any(k in command for k in ["maximize", "full screen", "bada"]):
            self.showFullScreen()
            reply = "Display maximize kar di hai, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "top left" in command:
            self.showNormal()
            self.setGeometry(0, 0, 960, 540)
            reply = "Top-left corner me shift ho gayi hu, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if any(k in command for k in ["other screen", "second screen", "another display", "dusri screen"]):
            self.showNormal()
            screens = QApplication.screens()
            if len(screens) > 1:
                geom = screens[1].geometry()
                self.setGeometry(geom.x() + 50, geom.y() + 50, min(1280, geom.width() - 100), min(720, geom.height() - 100))
                reply = "Secondary monitor par move kar rahi hu, Sir."
            else:
                reply = "Koi secondary screen mili nahi, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "follow my cursor" in command or "follow me" in command:
            if PYAUTOGUI_AVAILABLE:
                pos = pyautogui.position()
                self.showNormal()
                self.move(pos.x + 20, pos.y + 20)
                reply = "Cursor follow kar rahi hu, Sir."
            else:
                reply = "PyAutoGUI available nahi hai, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if command in ["open youtube", "youtube", "search on youtube"]:
            self.awaiting_search_topic = True
            reply = "Kya search karu YouTube pe, Sir?"
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "youtube" in command or "search" in command:
            query = ""
            for kw in ["search about", "search for", "search on youtube for", "search on youtube", "search"]:
                if kw in command:
                    parts = command.split(kw, 1)
                    if len(parts) > 1 and parts[1].strip():
                        query = parts[1].strip()
                    break

            if not query:
                clean_cmd = command
                for remove_word in ["open youtube", "youtube", "kholo", "chalao", "karogi", "karo", "please"]:
                    clean_cmd = clean_cmd.replace(remove_word, "")
                query = clean_cmd.strip()

            if query and query not in ["", "per"]:
                webbrowser.open(f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}")
                reply = f"YouTube pe {query} search kar rahi hu, Sir."

                if PYAUTOGUI_AVAILABLE:
                    def auto_click_first_video():
                        time.sleep(4.0)
                        for _ in range(7):
                            pyautogui.press('tab')
                            time.sleep(0.15)
                        pyautogui.press('enter')
                    threading.Thread(target=auto_click_first_video, daemon=True).start()
            else:
                webbrowser.open("https://www.youtube.com")
                reply = "YouTube open kar diya hai, Sir."

            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if command.startswith("open ") or command.startswith("search for "):
            target = command.replace("open", "").replace("search for", "").strip()
            shortcuts = {
                "youtube": "https://www.youtube.com", "google": "https://www.google.com",
                "github": "https://github.com", "chatgpt": "https://chatgpt.com",
                "stackoverflow": "https://stackoverflow.com", "gmail": "https://mail.google.com",
                "whatsapp": "https://web.whatsapp.com", "physics wallah": "https://pw.live", "pw": "https://pw.live"
            }
            if target in shortcuts:
                webbrowser.open(shortcuts[target])
                reply = f"{target} open kar rahi hu, Sir."
            elif "." in target and " " not in target:
                webbrowser.open(target if target.startswith("http") else f"https://{target}")
                reply = f"{target} open kar di hai, Sir."
            else:
                webbrowser.open(f"https://www.google.com/search?q={target.replace(' ', '+')}")
                reply = f"Web par {target} search kar rahi hu, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "add task" in command or "todo" in command or "to-do" in command:
            task_item = prompt.replace("add task", "").replace("to-do", "").replace("todo", "").strip(": ")
            if task_item:
                self.todo_list.append(task_item)
                self.save_todos()
                reply = f"'{task_item}' add kar diya hai list me, Sir."
            else:
                reply = "Kaunsa task add karu, Sir?"
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "show tasks" in command or "my tasks" in command:
            reply = f"Aapke tasks ye hain: {', '.join(self.todo_list)}." if self.todo_list else "Aapki task list bilkul clean hai, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            return

        if "exit" in command or "shutdown" in command:
            reply = "Logging off. Apna dhyan rakhna, Sir."
            self.generate_and_queue(reply)
            self.append_chat("J.I.V.I.A.", reply)
            QTimer.singleShot(3000, self.close)
            return

        self.jivia_status = "THINKING..."
        self.update()
        threading.Thread(target=self.query_active_ai, args=(prompt,), daemon=True).start()

    def analyze_screen_with_ai(self, user_prompt):
        # Screen vision previously used Gemini. Gemini has been removed to keep only Groq (free).
        # Re-enable by restoring a vision-capable client here.
        return "Screen vision disable kar diya hai kyunki ab sirf Groq backend use ho raha hai, Sir. Gemini vision client hata diya gaya hai."

    def query_active_ai(self, prompt):
        try:
            reply = ""
            if self.model_backend == "groq":
                messages = [{"role": "system", "content": self.system_instruction}, {"role": "user", "content": prompt}]
                completion = self.cloud_client.chat.completions.create(model=self.ai_model, messages=messages)
                reply = completion.choices[0].message.content.strip()
            elif self.model_backend == "ollama":
                messages = [{"role": "system", "content": self.system_instruction}, {"role": "user", "content": prompt}]
                response = ollama.chat(model=self.ai_model, messages=messages)
                reply = response['message']['content'].strip()
            else:
                reply = "AI backend configure nahi hai, Sir."

            if "```json" in reply:
                import json as pyjson
                try:
                    start = reply.find("{")
                    end = reply.rfind("}") + 1
                    parsed = pyjson.loads(reply[start:end])
                    if "response" in parsed:
                        reply = parsed["response"]
                except Exception:
                    pass
            reply = reply.replace("```json", "").replace("```", "").strip()

            if any(kw in reply.lower() for kw in ["physics", "quantum", "relativity", "psychology", "history", "neuron", "thermodynamics", "cognition"]):
                self.pending_wiki_topic = prompt
                reply += " Kya ise Wikipedia par khol du, Sir?"

            self.signals.response_ready.emit(reply)
        except Exception as e:
            print(f"AI Core Error: {e}")
            self.signals.response_ready.emit("Connection me thodi problem hai, par main yahin hu, Sir.")

    def on_ai_response_received(self, text):
        self.jivia_status = "AWAITING INPUT..."
        self.update()
        self.append_chat("J.I.V.I.A.", text)
        self.generate_and_queue(text)

    def on_video_frame_changed(self, frame):
        if frame.isValid() and self.show_intro_video:
            self.current_frame = frame.toImage()
            self.update()

    def animate(self):
        speed = 4 if self.jivia_status == "THINKING..." else 1
        self.angle = (self.angle + speed) % 360
        is_thinking = (self.jivia_status == "THINKING...")
        for p in self.particles:
            p.update(self.width(), self.height(), is_thinking)
        self.update()

    def update_telemetry(self):
        self.cpu_usage = psutil.cpu_percent()
        self.ram_usage = psutil.virtual_memory().percent

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        if self.show_intro_video and self.current_frame and not self.current_frame.isNull():
            scaled = self.current_frame.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            painter.drawImage((w - scaled.width()) // 2, (h - scaled.height()) // 2, scaled)
            return

        painter.fillRect(self.rect(), QColor("#050a12"))

        is_thinking = (self.jivia_status == "THINKING...")
        for p in self.particles:
            alpha = 220 if is_thinking else 120
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.theme_rgb[0], self.theme_rgb[1], self.theme_rgb[2], alpha))
            painter.drawEllipse(int(p.x), int(p.y), int(p.size), int(p.size))

        tc = QColor(self.theme_color)

        painter.setPen(QPen(tc, 1))
        painter.setBrush(QColor(5, 10, 18, 200))
        painter.drawRoundedRect(30, 25, 260, 75, 12, 12)
        painter.setPen(tc)
        painter.setFont(QFont("Consolas", 18, QFont.Weight.Bold))
        painter.drawText(50, 58, "J.I.V.I.A.")
        painter.setPen(QColor(150, 180, 200))
        painter.setFont(QFont("Consolas", 9))
        painter.drawText(50, 82, f"STATUS: {self.jivia_status}")

        painter.setPen(QPen(tc, 1))
        painter.setBrush(QColor(5, 10, 18, 180))
        painter.drawRoundedRect(30, 120, 260, 160, 12, 12)
        painter.setPen(tc)
        painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        painter.drawText(50, 148, "SYSTEM TELEMETRY:")

        for i, (label, val) in enumerate([("CPU", self.cpu_usage), ("RAM", self.ram_usage)]):
            y_pos = 180 + i * 55
            painter.drawText(50, y_pos, f"{label} USAGE : {val}%")
            painter.setPen(QPen(QColor(*self.theme_rgb, 100), 1))
            painter.drawRect(50, y_pos + 12, 220, 8)
            painter.setBrush(tc)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRect(50, y_pos + 12, int(2.2 * val), 8)
            painter.setPen(tc)

        painter.end()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    video_path = os.getenv("JIVIA_VIDEO_PATH", "assets/intro.mp4")
    window = JiviaWindow(video_path)
    window.show()
    sys.exit(app.exec())