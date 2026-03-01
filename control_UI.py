"""
Cozmo Control UI — Test Panel

A simple tkinter GUI to test all Cozmo actions and moods
without using Ollama. Connect to Cozmo and press buttons.

Usage:  python control_UI.py
"""

import tkinter as tk
from tkinter import ttk
import pycozmo
import threading
import time
import os
import json

import pythoncom
from dotenv import load_dotenv
from animations import head_anim, arm_anim, wheel_anim
from voice import generate_speech, set_voice_volume
import inspect
import pycozmo.expressions as pycozmo_expressions
import pycozmo.event
import Original_Animations  # Import the new module
from face_tracker import FaceTracker
import COZMO_control
import voice

load_dotenv()


class CozmoControlUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Cozmo Control Panel")
        self.root.resizable(False, False)
        self.cli = None
        self.connected = False
        self.all_anim_names = [] # Store full list for filtering
        self.tracker = None

        # ── Connection Frame ──────────────────────────────────
        conn_frame = ttk.LabelFrame(root, text="Connection", padding=10)
        conn_frame.pack(fill="x", padx=10, pady=5)

        self.conn_btn = ttk.Button(conn_frame, text="Connect to Cozmo", command=self.toggle_connection)
        self.conn_btn.pack(side="left")

        self.status_label = ttk.Label(conn_frame, text="⚪ Disconnected", foreground="gray")
        self.status_label.pack(side="left", padx=15)

        # ── Direct Drive Launch ─────────────────────────────
        dd_frame = ttk.LabelFrame(root, text="Manual Control", padding=10)
        dd_frame.pack(fill="x", padx=10, pady=5)
        
        self.dd_btn = ttk.Button(dd_frame, text="🎮 Launch Direct Drive (Keyboard/Mouse)",
                                 command=self.launch_direct_drive)
        self.dd_btn.pack(expand=True, fill="x", padx=3)

        self.lab_btn = ttk.Button(dd_frame, text="🧪 Launch Cozmo Lab (Visual Programming)",
                                  command=self.launch_cozmo_lab)
        self.lab_btn.pack(expand=True, fill="x", padx=3, pady=(3, 0))

        # ── LLM Launch Buttons ──────────────────────────────
        llm_frame = ttk.LabelFrame(root, text="LLM Voice Control", padding=10)
        llm_frame.pack(fill="x", padx=10, pady=5)

        self.ollama_btn = ttk.Button(llm_frame, text="🧠 Start Ollama",
                                     command=lambda: self.start_llm("ollama"))
        self.ollama_btn.pack(side="left", expand=True, fill="x", padx=3)

        self.gemini_btn = ttk.Button(llm_frame, text="✨ Start Gemini",
                                     command=lambda: self.start_llm("gemini"))
        self.gemini_btn.pack(side="left", expand=True, fill="x", padx=3)

        self.stop_llm_btn = ttk.Button(llm_frame, text="⏹ Stop LLM",
                                        command=self.stop_llm)
        self.stop_llm_btn.pack(side="left", expand=True, fill="x", padx=3)

        self._llm_thread = None
        self._llm_stop_event = None

        # ── Face Tracking Toggle ────────────────────────────
        ft_frame = ttk.LabelFrame(root, text="Face Tracking", padding=10)
        ft_frame.pack(fill="x", padx=10, pady=5)

        self.ft_var = tk.BooleanVar(value=False)
        self.ft_check = ttk.Checkbutton(ft_frame, text="Enable Face Tracking & Camera", 
                                        variable=self.ft_var, command=self.toggle_face_tracking)
        self.ft_check.pack(side="left")

        # ── Speech Frame ──────────────────────────────────────
        speech_frame = ttk.LabelFrame(root, text="Speech (with Animations)", padding=10)
        speech_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(speech_frame, text="Tension:").pack(side="left")
        self.tension_var = tk.IntVar(value=5)
        self.tension_spin = ttk.Spinbox(speech_frame, from_=1, to=10, textvariable=self.tension_var, width=3)
        self.tension_spin.pack(side="left", padx=(2, 10))

        self.speech_entry = ttk.Entry(speech_frame, width=30)
        self.speech_entry.pack(side="left", padx=5, fill="x", expand=True)
        self.speech_entry.bind("<Return>", lambda event: self.do_speak())

        ttk.Button(speech_frame, text="Say", command=self.do_speak).pack(side="left", padx=3)
        
        # Tension Settings Sub-frame
        tension_cfg_frame = ttk.Frame(speech_frame)
        tension_cfg_frame.pack(side="left", padx=(10, 0))
        
        ttk.Label(tension_cfg_frame, text="Pitch Min/Max:").grid(row=0, column=0, sticky="e", padx=2, pady=1)
        self.pitch_min_var = tk.DoubleVar(value=1.30)
        self.pitch_max_var = tk.DoubleVar(value=1.50)
        ttk.Entry(tension_cfg_frame, textvariable=self.pitch_min_var, width=5).grid(row=0, column=1)
        ttk.Entry(tension_cfg_frame, textvariable=self.pitch_max_var, width=5).grid(row=0, column=2)
        
        ttk.Label(tension_cfg_frame, text="Speed Min/Max:").grid(row=1, column=0, sticky="e", padx=2, pady=1)
        self.speed_min_var = tk.IntVar(value=100)
        self.speed_max_var = tk.IntVar(value=115)
        ttk.Entry(tension_cfg_frame, textvariable=self.speed_min_var, width=5).grid(row=1, column=1)
        ttk.Entry(tension_cfg_frame, textvariable=self.speed_max_var, width=5).grid(row=1, column=2)
        
        ttk.Label(tension_cfg_frame, text="Vol Min/Max:").grid(row=2, column=0, sticky="e", padx=2, pady=1)
        self.vol_min_var = tk.DoubleVar(value=-1.0)
        self.vol_max_var = tk.DoubleVar(value=2.0)
        ttk.Entry(tension_cfg_frame, textvariable=self.vol_min_var, width=5).grid(row=2, column=1)
        ttk.Entry(tension_cfg_frame, textvariable=self.vol_max_var, width=5).grid(row=2, column=2)
        
        ttk.Button(tension_cfg_frame, text="Apply", command=self.apply_tension_settings, width=6).grid(row=0, column=3, rowspan=3, padx=(5,0), sticky="ns")

        # ── Global Volume Slider ──────────────────────────────
        vol_frame = ttk.LabelFrame(root, text="Voice Volume", padding=10)
        vol_frame.pack(fill="x", padx=10, pady=5)

        self.vol_var = tk.DoubleVar(value=0.5)
        self.vol_slider = ttk.Scale(vol_frame, from_=0.0, to=1.0, orient="horizontal", 
                                    variable=self.vol_var, command=self._on_vol_change)
        self.vol_slider.pack(side="left", expand=True, fill="x", padx=5)
        
        self.vol_label = ttk.Label(vol_frame, text="50%", width=5)
        self.vol_label.pack(side="left", padx=5)
        
        # Initialize voice module with current slider value
        set_voice_volume(0.5)


        # ── Mood Buttons Frame (auto-discovered) ─────────────
        mood_frame = ttk.LabelFrame(root, text="Mood Animations", padding=10)
        mood_frame.pack(fill="x", padx=10, pady=5)

        # Auto-discover animations from modules
        _EMOJI = {"idle": "�", "happy": "😊", "angry": "😠", "sad": "�", "yawn": "🥱"}
        _SKIP = {"arm_set", "head_set", "move", "turn_left", "turn_right"}
        _modules = [head_anim, arm_anim, wheel_anim]
        # Collect all public callable names from any animation module
        all_names = set()
        for mod in _modules:
            for name, obj in inspect.getmembers(mod, inspect.isfunction):
                if not name.startswith("_") and name not in _SKIP and not any(c.isdigit() for c in name):
                    all_names.add(name)
        # Sort: known moods first in fixed order, then alphabetical extras
        _KNOWN_ORDER = ["idle", "happy", "angry", "sad"]
        ordered = [m for m in _KNOWN_ORDER if m in all_names]
        ordered += sorted(all_names - set(_KNOWN_ORDER))

        mood_row = None
        for i, mood in enumerate(ordered):
            if i % 5 == 0:  # new row every 5 buttons
                mood_row = ttk.Frame(mood_frame)
                mood_row.pack(fill="x", pady=2)
            emoji = _EMOJI.get(mood, "🎭")
            btn = ttk.Button(mood_row, text=f"{emoji} {mood.capitalize()}",
                             command=lambda m=mood: self.play_mood(m))
            btn.pack(side="left", expand=True, fill="x", padx=3)

        # ── Face Expressions Frame (auto-discovered) ─────────
        expr_frame = ttk.LabelFrame(root, text="Face Expressions", padding=10)
        expr_frame.pack(fill="x", padx=10, pady=5)

        # Discover all expression classes from pycozmo.expressions
        self._expressions = []
        for name, obj in sorted(inspect.getmembers(pycozmo_expressions, inspect.isclass)):
            if hasattr(obj, 'render') and not name.startswith('_') and 'pycozmo' in str(obj.__module__):
                self._expressions.append((name, obj))

        # Awake (reset) button first
        expr_row = ttk.Frame(expr_frame)
        expr_row.pack(fill="x", pady=2)
        btn_count = 0
        ttk.Button(expr_row, text="😊 Awake",
                   command=lambda: self.play_expression("Awake", None)).pack(side="left", expand=True, fill="x", padx=2)
        btn_count += 1

        for name, cls in self._expressions:
            if btn_count % 6 == 0:
                expr_row = ttk.Frame(expr_frame)
                expr_row.pack(fill="x", pady=2)
            ttk.Button(expr_row, text=name,
                       command=lambda n=name, c=cls: self.play_expression(n, c)).pack(
                           side="left", expand=True, fill="x", padx=2)
            btn_count += 1

        # ── Original Animations Frame ────────────────────────
        anim_frame = ttk.LabelFrame(root, text="Original Animations (Resources)", padding=10)
        anim_frame.pack(fill="x", padx=10, pady=5)

        # Search Bar
        search_frame = ttk.Frame(anim_frame)
        search_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(search_frame, text="🔍 Search:").pack(side="left")
        self.anim_search_var = tk.StringVar()
        self.anim_search_entry = ttk.Entry(search_frame, textvariable=self.anim_search_var)
        self.anim_search_entry.pack(side="left", fill="x", expand=True, padx=5)
        self.anim_search_entry.bind("<KeyRelease>", self._on_anim_search)

        # Dropdown
        self.anim_var = tk.StringVar()
        self.anim_combo = ttk.Combobox(anim_frame, textvariable=self.anim_var, state="readonly", width=35)
        self.anim_combo.pack(side="left", padx=5)
        self.anim_combo.set("Click 'Load List' first →")

        # Load Button
        self.load_anim_btn = ttk.Button(anim_frame, text="📥 Load List", command=self.do_load_anims)
        self.load_anim_btn.pack(side="left", padx=2)

        # Play Button
        self.play_anim_btn = ttk.Button(anim_frame, text="▶ Play", command=self.do_play_original_anim)
        self.play_anim_btn.pack(side="left", padx=2)

        # ── Wheel Actions Frame ───────────────────────────────
        wheel_frame = ttk.LabelFrame(root, text="Wheel Actions", padding=10)
        wheel_frame.pack(fill="x", padx=10, pady=5)

        # Move
        move_row = ttk.Frame(wheel_frame)
        move_row.pack(fill="x", pady=3)
        ttk.Label(move_row, text="Move (mm):").pack(side="left")
        self.move_entry = ttk.Entry(move_row, width=8)
        self.move_entry.insert(0, "50")
        self.move_entry.pack(side="left", padx=5)
        ttk.Button(move_row, text="▲ Forward", command=lambda: self.do_move(1)).pack(side="left", padx=3)
        ttk.Button(move_row, text="▼ Backward", command=lambda: self.do_move(-1)).pack(side="left", padx=3)

        # Turn
        turn_row = ttk.Frame(wheel_frame)
        turn_row.pack(fill="x", pady=3)
        ttk.Label(turn_row, text="Turn (deg):").pack(side="left")
        self.turn_entry = ttk.Entry(turn_row, width=8)
        self.turn_entry.insert(0, "90")
        self.turn_entry.pack(side="left", padx=5)
        ttk.Button(turn_row, text="◄ Left", command=lambda: self.do_turn("left")).pack(side="left", padx=3)
        ttk.Button(turn_row, text="► Right", command=lambda: self.do_turn("right")).pack(side="left", padx=3)

        # ── Arm Actions Frame ─────────────────────────────────
        arm_frame = ttk.LabelFrame(root, text="Arm Control (0-10)", padding=10)
        arm_frame.pack(fill="x", padx=10, pady=5)

        arm_row = ttk.Frame(arm_frame)
        arm_row.pack(fill="x")
        ttk.Label(arm_row, text="Level:").pack(side="left")
        self.arm_entry = ttk.Entry(arm_row, width=8)
        self.arm_entry.insert(0, "5")
        self.arm_entry.pack(side="left", padx=5)
        ttk.Button(arm_row, text="Set Arm", command=self.do_arm).pack(side="left", padx=3)
        ttk.Button(arm_row, text="⬆ Max", command=lambda: self.do_arm_preset(10)).pack(side="left", padx=3)
        ttk.Button(arm_row, text="⬇ Min", command=lambda: self.do_arm_preset(0)).pack(side="left", padx=3)

        # ── Head Actions Frame ────────────────────────────────
        head_frame = ttk.LabelFrame(root, text="Head Control (0-10)", padding=10)
        head_frame.pack(fill="x", padx=10, pady=5)

        head_row = ttk.Frame(head_frame)
        head_row.pack(fill="x")
        ttk.Label(head_row, text="Level:").pack(side="left")
        self.head_entry = ttk.Entry(head_row, width=8)
        self.head_entry.insert(0, "5")
        self.head_entry.pack(side="left", padx=5)
        ttk.Button(head_row, text="Set Head", command=self.do_head).pack(side="left", padx=3)
        ttk.Button(head_row, text="⬆ Up", command=lambda: self.do_head_preset(10)).pack(side="left", padx=3)
        ttk.Button(head_row, text="⬇ Down", command=lambda: self.do_head_preset(0)).pack(side="left", padx=3)

        # ── Stop Button ──────────────────────────────────────
        ttk.Button(root, text="🛑 STOP ALL MOTORS", command=self.stop_all).pack(fill="x", padx=10, pady=10)

        # ── Log ───────────────────────────────────────────────
        log_frame = ttk.LabelFrame(root, text="Log", padding=5)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.log_text = tk.Text(log_frame, height=8, width=50, state="disabled", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)
        
        self.load_tension_settings()

    def apply_tension_settings(self):
        try:
            voice.PITCH_MIN = float(self.pitch_min_var.get())
            voice.PITCH_MAX = float(self.pitch_max_var.get())
            voice.RATE_MIN = int(self.speed_min_var.get())
            voice.RATE_MAX = int(self.speed_max_var.get())
            voice.VOLUME_MIN = float(self.vol_min_var.get())
            voice.VOLUME_MAX = float(self.vol_max_var.get())
            
            # Save to file
            settings = {
                "pitch_min": voice.PITCH_MIN, "pitch_max": voice.PITCH_MAX,
                "speed_min": voice.RATE_MIN, "speed_max": voice.RATE_MAX,
                "vol_min": voice.VOLUME_MIN, "vol_max": voice.VOLUME_MAX
            }
            with open("tension_settings.json", "w") as f:
                json.dump(settings, f)
                
            self.log("Tension settings applied & saved!")
        except Exception as e:
            self.log(f"Error applying tension settings: {e}")

    def load_tension_settings(self):
        if os.path.exists("tension_settings.json"):
            try:
                with open("tension_settings.json", "r") as f:
                    settings = json.load(f)
                    self.pitch_min_var.set(settings.get("pitch_min", 1.30))
                    self.pitch_max_var.set(settings.get("pitch_max", 1.50))
                    self.speed_min_var.set(settings.get("speed_min", 100))
                    self.speed_max_var.set(settings.get("speed_max", 115))
                    self.vol_min_var.set(settings.get("vol_min", -1.0))
                    self.vol_max_var.set(settings.get("vol_max", 2.0))
                self.apply_tension_settings() # propagate to voice.py variables
            except Exception as e:
                self.log(f"Error loading tension settings: {e}")

    def log(self, msg):
        """Append a message to the log area."""
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"{msg}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def run_async(self, func, *args):
        """Run a function in a background thread so the UI doesn't freeze."""
        if not self.connected:
            self.log("⚠ Not connected!")
            return
        threading.Thread(target=func, args=args, daemon=True).start()

    # ── Connection ────────────────────────────────────────────
    def toggle_connection(self):
        if not self.connected:
            self.log("Connecting to Cozmo...")
            self.conn_btn.config(state="disabled")
            threading.Thread(target=self._connect, daemon=True).start()
        else:
            self._disconnect()

    def _connect(self):
        try:
            # Set resource dir for pycozmo so it finds assets (it expects the PARENT of the 'assets' folder)
            # RESOURCE_DIR points to .../cozmo_resources
            # We need PYCOZMO_DIR to be .../main.11.comdigitaldreamlabs
            # So that get_cozmo_asset_dir() -> .../main.11.comdigitaldreamlabs/assets
            
            # Go up two levels: (1) .../assets (2) .../main.11.comdigitaldreamlabs
            resource_root = os.path.dirname(os.path.dirname(Original_Animations.RESOURCE_DIR))
            os.environ["PYCOZMO_DIR"] = resource_root

            self._ctx = pycozmo.connect()
            self.cli = self._ctx.__enter__()
            
            # Load animations metadata
            # LAZY LOAD: We do NOT load anims here anymore to speed up connection/LLM.
            # User must click "Load List" button.
            self.log("Connected! Click 'Load List' to use Original Animations.")

            # Listen for animation completion
            self.cli.add_handler(pycozmo.event.EvtAnimationCompleted, self._on_anim_completed)

            self.connected = True
            self.root.after(0, lambda: self.status_label.config(text="🟢 Connected", foreground="green"))
            self.root.after(0, lambda: self.conn_btn.config(text="Disconnect", state="normal"))
            self.log("Connected + Ready!")
        except Exception as e:
            self.root.after(0, lambda: self.status_label.config(text="🔴 Failed", foreground="red"))
            self.root.after(0, lambda: self.conn_btn.config(state="normal"))
            self.log(f"Connection/Load failed: {e}")

    def _on_vol_change(self, event):
        val = self.vol_var.get()
        self.vol_label.config(text=f"{int(val*100)}%")
        set_voice_volume(val)

    def _on_anim_completed(self, cli, *args):
        self.root.after(0, lambda: self.log("  → Animation finished event received."))

    def _disconnect(self):
        if self.cli:
            try:
                if self.tracker:
                    self.tracker.stop()
                    self.tracker.cleanup()
                    self.tracker = None
                    self.ft_var.set(False)
                    COZMO_control._tracker_ref = None

                self.cli.stop_all_motors()
                self._ctx.__exit__(None, None, None)
            except:
                pass
        self.cli = None
        self._ctx = None
        self.connected = False
        self.status_label.config(text="⚪ Disconnected", foreground="gray")
        self.conn_btn.config(text="Connect to Cozmo")
        self.log("Disconnected.")

    # ── Face Tracking ─────────────────────────────────────────
    def toggle_face_tracking(self):
        if not self.connected:
            self.log("⚠ Connect to Cozmo first!")
            self.ft_var.set(False)
            return

        if self.ft_var.get():
            self.log("Starting Face Tracker...")
            try:
                self.tracker = FaceTracker(self.cli)
                self.tracker.start()
                COZMO_control._tracker_ref = self.tracker
                self.log("👁 Face tracking & Camera ON")
            except Exception as e:
                self.log(f"❌ Failed to start tracker: {e}")
                self.ft_var.set(False)
        else:
            if self.tracker:
                self.tracker.stop()
                self.tracker.cleanup()
                self.tracker = None
                COZMO_control._tracker_ref = None
                self.log("👁 Face tracking & Camera OFF")

    # ── Mood Buttons ──────────────────────────────────────────
    def play_mood(self, mood):
        self.log(f"Playing mood: {mood}")
        self.run_async(self._play_mood, mood)

    def _play_mood(self, mood):
        # Auto-find the function in each animation module
        _modules = {
            "head":  head_anim,
            "arm":   arm_anim,
            "wheel": wheel_anim,
        }
        fns = {}
        for part, mod in _modules.items():
            fn = getattr(mod, mood, None)
            if fn and callable(fn):
                fns[part] = fn

        if not fns:
            self.root.after(0, lambda: self.log(f"⚠ No animation '{mood}' found"))
            return

        # Collect variant names from each dispatcher
        results = []
        def run_and_capture(fn):
            name = fn(self.cli)
            if name:
                results.append(name)

        threads = [
            threading.Thread(target=run_and_capture, args=(fn,), daemon=True)
            for fn in fns.values()
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Log which variants played
        if results:
            self.root.after(0, lambda: self.log(f"  → {', '.join(results)}"))

    # ── Face Expressions ──────────────────────────────────────
    def play_expression(self, name, expr_class):
        self.log(f"Expression: {name}")
        self.run_async(self._play_expression, name, expr_class)

    def _play_expression(self, name, expr_class):
        try:
            if expr_class is None:  # Awake = reset
                self.cli.enable_procedural_face(True)
                self.root.after(0, lambda: self.log("  → Normal face restored"))
            else:
                self.cli.enable_procedural_face(False)
                factory = expr_class()
                im = factory.render()
                im = im.resize((128, 32))
                self.cli.display_image(im)
                self.root.after(0, lambda: self.log(f"  → Displaying: {name}"))
        except Exception as e:
            self.root.after(0, lambda: self.log(f"Expression error: {e}"))

    # ── Original Animations ───────────────────────────────────
    def do_load_anims(self):
        if not self.connected:
            self.log("⚠ Connect to Cozmo first!")
            return
        
        self.load_anim_btn.config(state="disabled")
        self.anim_combo.set("Loading... please wait...")
        self.log("Loading animation list (this takes ~5-10s)...")
        
        self.run_async(self._load_anims_async)

    def _load_anims_async(self):
        try:
            # This is the heavy operation
            self.cli.load_anims()
            
            # Post-load update in main thread
            def _update_ui():
                self.anim_combo['values'] = []
                if self.cli.anim_names:
                    self.all_anim_names = sorted(list(self.cli.anim_names))
                    self.anim_combo['values'] = self.all_anim_names
                    self.anim_combo.current(0)
                    self.log(f"✅ Loaded {len(self.all_anim_names)} animations.")
                else:
                    self.anim_combo.set("No animations found.")
                    self.log("⚠ No animations found in resource folder.")
                self.load_anim_btn.config(state="normal")
            
            self.root.after(0, _update_ui)

        except Exception as e:
            def _err_ui():
                self.log(f"❌ Load failed: {e}")
                self.anim_combo.set("Error loading.")
                self.load_anim_btn.config(state="normal")
            self.root.after(0, _err_ui)

    def _on_anim_search(self, event=None):
        search_text = self.anim_search_var.get().lower()
        if not self.all_anim_names:
            return
            
        if not search_text:
            self.anim_combo['values'] = self.all_anim_names
        else:
            filtered = [name for name in self.all_anim_names if search_text in name.lower()]
            self.anim_combo['values'] = filtered
            
        if self.anim_combo['values']:
            self.anim_combo.current(0)
        else:
            self.anim_combo.set("")

    def do_play_original_anim(self):
        anim_name = self.anim_var.get()
        if not anim_name or "Click 'Load List'" in anim_name or "Loading..." in anim_name:
            self.log("⚠ Please click 'Load List' first.")
            return
        
        self.log(f"Playing Original Anim: {anim_name}")
        self.run_async(self._play_original_anim, anim_name)

    def _play_original_anim(self, anim_name):
        Original_Animations.play_animation(self.cli, anim_name)
        self.root.after(0, lambda: self.log(f"  → Finished {anim_name}"))

    # ── Wheel Actions ─────────────────────────────────────────
    def do_move(self, direction):
        try:
            distance = float(self.move_entry.get()) * direction
            self.log(f"Move: {distance}mm")
            self.run_async(wheel_anim.move, self.cli, distance)
        except ValueError:
            self.log("⚠ Invalid move value")

    def do_turn(self, side):
        try:
            degrees = float(self.turn_entry.get())
            self.log(f"Turn {side}: {degrees}°")
            if side == "left":
                self.run_async(wheel_anim.turn_left, self.cli, degrees)
            else:
                self.run_async(wheel_anim.turn_right, self.cli, degrees)
        except ValueError:
            self.log("⚠ Invalid turn value")

    # ── Arm Actions ───────────────────────────────────────────
    def do_arm(self):
        try:
            level = float(self.arm_entry.get())
            self.log(f"Arm set: {level}")
            self.run_async(arm_anim.arm_set, self.cli, level)
        except ValueError:
            self.log("⚠ Invalid arm value")

    def do_arm_preset(self, level):
        self.arm_entry.delete(0, "end")
        self.arm_entry.insert(0, str(level))
        self.do_arm()

    # ── Head Actions ──────────────────────────────────────────
    def do_head(self):
        try:
            level = float(self.head_entry.get())
            self.log(f"Head set: {level}")
            self.run_async(head_anim.head_set, self.cli, level)
        except ValueError:
            self.log("⚠ Invalid head value")

    def do_head_preset(self, level):
        self.head_entry.delete(0, "end")
        self.head_entry.insert(0, str(level))
        self.do_head()

    # ── Stop ──────────────────────────────────────────────────
    def stop_all(self):
        if self.connected:
            self.log("🛑 Stopping all motors!")
            self.cli.stop_all_motors()

    # ── Speech ────────────────────────────────────────────────
    def do_speak(self):
        text = self.speech_entry.get()
        if not text:
            return
            
        try:
            tension = int(self.tension_var.get())
        except ValueError:
            tension = 5
            
        self.log(f"Speaking: '{text}' (Tension: {tension})")
        
        if not self.connected:
            self.log("⚠ Connect to Cozmo first!")
            return
            
        self.run_async(self._speak, text, tension)

    def _speak(self, text, tension):
        import pythoncom
        pythoncom.CoInitialize()
        # Use LLM engine's response function to get procedural body language while typing manually
        COZMO_control.respond_as_cozmo(self.cli, "idle", [], text, tension=tension)

    # ── LLM Launch ───────────────────────────────────────
    def start_llm(self, backend):
        if self._llm_thread and self._llm_thread.is_alive():
            self.log("⚠ LLM already running. Stop it first.")
            return

        if not self.connected:
            self.log("⚠ Connect to Cozmo first!")
            return

        # Import the chat function based on backend
        try:
            if backend == "ollama":
                import requests as _requests
                
                _ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
                # Ollama sets OLLAMA_HOST=0.0.0.0 system-wide (listen address, not client URL)
                if _ollama_host.startswith("0.0.0.0"):
                    _ollama_host = "http://127.0.0.1:11434"
                if not _ollama_host.startswith("http"):
                    _ollama_host = f"http://{_ollama_host}"
                _ollama_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")

                def llm_fn(messages):
                    try:
                        resp = _requests.post(
                            f"{_ollama_host}/api/chat",
                            json={"model": _ollama_model, "messages": messages, "stream": False},
                            timeout=120
                        )
                        data = resp.json()
                        return {
                            "text": data["message"]["content"],
                            "input_tokens": data.get("prompt_eval_count", 0),
                            "output_tokens": data.get("eval_count", 0)
                        }
                    except Exception as e:
                        print(f"   ⚠ Ollama error: {e}")
                        return {"text": "[mood:idle] [speech:Sorry brain error]"}

            elif backend == "gemini":
                import requests as _requests
                _GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
                _GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
                if not _GEMINI_KEY or _GEMINI_KEY == "your-gemini-api-key-here":
                    self.log("⚠ GEMINI_API_KEY not set in .env file!")
                    return
                _GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{_GEMINI_MODEL}:generateContent?key={_GEMINI_KEY}"

                def llm_fn(messages):
                    system_prompt = ""
                    gemini_contents = []
                    for msg in messages:
                        if msg["role"] == "system":
                            system_prompt = msg["content"]
                        else:
                            role = "user" if msg["role"] == "user" else "model"
                            gemini_contents.append({"role": role, "parts": [{"text": msg["content"]}]})
                    payload = {
                        "system_instruction": {"parts": [{"text": system_prompt}]},
                        "contents": gemini_contents,
                    }
                    try:
                        resp = _requests.post(_GEMINI_URL, headers={"Content-Type": "application/json"},
                                              json=payload, timeout=30)
                        if resp.status_code != 200:
                            return {"text": f"[mood:idle] [speech:Brain error {resp.status_code}]"}
                        
                        data = resp.json()
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                        usage = data.get("usageMetadata", {})
                        
                        return {
                            "text": text,
                            "input_tokens": usage.get("promptTokenCount", 0),
                            "output_tokens": usage.get("candidatesTokenCount", 0)
                        }
                    except Exception as e:
                        print(f"   ⚠ Gemini error: {e}")
                        return {"text": "[mood:idle] [speech:Sorry brain error]"}
            else:
                self.log(f"⚠ Unknown backend: {backend}")
                return
        except ImportError as e:
            self.log(f"⚠ Import error: {e}")
            return

        from COZMO_control import start_llm_session

        self._llm_stop_event = threading.Event()
        self.log(f"🚀 Starting {backend.capitalize()} (shared connection)...")

        def _run():
            try:
                # Set hardware volume to max baseline once before session
                self.cli.set_volume(65535)
                start_llm_session(self.cli, llm_fn, self._llm_stop_event)
            except Exception as e:
                import traceback
                traceback.print_exc()
                err_msg = str(e)
                self.root.after(0, lambda: self.log(f"LLM error: {err_msg}"))
            finally:
                self.root.after(0, lambda: self.log("LLM session ended."))

        self._llm_thread = threading.Thread(target=_run, daemon=True)
        self._llm_thread.start()

    def stop_llm(self):
        if self._llm_stop_event:
            self._llm_stop_event.set()
            self.log("⏹ Stopping LLM...")

    # ── Direct Drive ─────────────────────────────────────────
    def launch_direct_drive(self):
        self.log("Checking connection for Direct Drive...")
        # PyCozmo only allows 1 connection. We must disconnect before launching.
        if self.connected:
            self.log("Disconnecting from Cozmo to free up port...")
            self._disconnect()
            
        import subprocess
        script_path = os.path.join(os.path.dirname(__file__), "Keyboard Mause Control", "direct_drive.py")
        cwd_path = os.path.dirname(script_path)
        
        self.log("🎮 Launching Direct Drive Controller...")
        # Launch independently so it doesn't block the UI
        subprocess.Popen(["python", script_path], cwd=cwd_path)

    def launch_cozmo_lab(self):
        """Launch the Cozmo Lab visual programming UI."""
        self.log("Checking connection for Cozmo Lab...")
        if self.connected:
            self.log("Disconnecting from Cozmo to free up port...")
            self._disconnect()
        
        import subprocess
        script_path = os.path.join(os.path.dirname(__file__), "LAB_Cozmo", "Lab_ui.py")
        cwd_path = os.path.dirname(os.path.abspath(__file__))
        
        self.log("🧪 Launching Cozmo Lab...")
        subprocess.Popen(["python", script_path], cwd=cwd_path)




def main():
    root = tk.Tk()
    app = CozmoControlUI(root)

    def on_close():
        if app.connected:
            app._disconnect()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
