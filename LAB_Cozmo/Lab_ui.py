import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import threading
import sys
import os
import math
import json
import traceback

# Add parent directory to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

try:
    import pycozmo
    import voice
    from LAB_Cozmo.Lab_nodes import StartNode, HeadNode, DelayNode, ArmNode, DriveNode, TurnNode, MoodNode, SpeechNode, LoopStartNode, LoopEndNode
except ImportError as e:
    print(f"Core Import Error: {e}")
    # We might want to exit or warn heavily here if core nodes are missing

try:
    from LAB_Cozmo.Lab_speech import SpeechListener
except ImportError as e:
    print(f"Speech Import Error: {e}")
    # Define Dummy Speech Listener to prevent crash
    class SpeechListener:
        def __init__(self):
            print("Warning: SpeechListener not available (Dummy used)")
        def start(self): pass
        def stop(self): pass
        def consume_word(self, word): return False
        def clear(self): pass

# --- Constants ---
SNAP_THRESHOLD = 50
NODE_WIDTH = 120
NODE_HEIGHT = 60
SNAP_OFFSET_Y = 120  # Increased default spacing
SAVED_DIR = os.path.join(current_dir, "Saved")
if not os.path.exists(SAVED_DIR):
    os.makedirs(SAVED_DIR)

# Centralized Theme
THEME = {
    "node_bg": "#aaffaa",        # Head (Green)
    "delay_bg": "#aaccff",       # Delay (Blue)
    "start_bg": "#ffcc00",       # Start (Yellow)
    "arm_bg": "#eebbff",         # Arm (Purple)
    "drive_bg": "#ddeeff",       # Drive (Light Blue)
    "turn_bg": "#ffddaa",        # Turn (Orange)
    "mood_bg": "#ffccff",        # Mood (Pink)
    "speech_bg": "#ffeeaa",      # Speech (Light Orange/Yellow)
    "node_fg": "black",
    "font_title": ("Arial", 10, "bold"),
    "font_body": ("Arial", 9),
    "border_width": 2,
    "relief": "raised"
}

class LabUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Cozmo Lab - Visual Programming")
        self.root.geometry("1100x750")
        
        # Handle Window Close for Autosave
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.nodes = [] 
        self.stop_flag = False
        
        self.drag_item = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.palette_drag_data = {"x": 0, "y": 0, "item": None, "ghost": None}

        # Initialize Speech Listener
        self.speech_listener = SpeechListener()

        # --- Frames ---
        self.palette_frame = tk.Frame(root, width=220, bg="#ddd", padx=10, pady=10)
        self.palette_frame.pack(side="left", fill="y")
        self.palette_frame.pack_propagate(False)

        tk.Label(self.palette_frame, text="Nodes", bg="#ddd", font=("Arial", 12, "bold")).pack(pady=5)

        self.workspace_frame = tk.Frame(root, bg="white")
        self.workspace_frame.pack(side="right", expand=True, fill="both")

        # Control Panel
        self.control_frame = tk.Frame(self.workspace_frame, height=50, bg="#eee")
        self.control_frame.pack(side="bottom", fill="x")
        
        self.play_btn = ttk.Button(self.control_frame, text="▶ Run Sequence", command=self.run_sequence)
        self.play_btn.pack(side="left", padx=10, pady=10)
        
        self.stop_btn = ttk.Button(self.control_frame, text="⏹ Stop", command=self.stop_execution, state="disabled")
        self.stop_btn.pack(side="left", padx=10, pady=10)

        self.clear_btn = ttk.Button(self.control_frame, text="🗑 Clear", command=self.clear_workspace)
        self.clear_btn.pack(side="left", padx=10, pady=10)
        
        # Save/Load Buttons
        self.save_btn = ttk.Button(self.control_frame, text="💾 Save", command=self.save_project_dialog)
        self.save_btn.pack(side="left", padx=10, pady=10)
        
        self.load_btn = ttk.Button(self.control_frame, text="📂 Load", command=self.load_project_dialog)
        self.load_btn.pack(side="left", padx=10, pady=10)

        # Volume Control
        tk.Label(self.control_frame, text="Volume:", bg="#eee", font=("Arial", 9)).pack(side="left", padx=(20, 5))
        self.vol_slider = tk.Scale(self.control_frame, from_=0, to=100, orient="horizontal", 
                                  command=self._on_volume_change, bg="#eee", highlightthickness=0,
                                  length=150)
        self.vol_slider.set(50)  # Default to 50%
        self.vol_slider.pack(side="left", padx=5)
        # Initial set
        try: voice.set_voice_volume(0.5)
        except: pass

        # Status Bar
        self.status_var = tk.StringVar(value="Ready")
        self.status_bar = tk.Label(self.workspace_frame, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor="w")
        self.status_bar.pack(side="bottom", fill="x")

        # Canvas
        self.canvas = tk.Canvas(self.workspace_frame, bg="white")
        self.canvas.pack(fill="both", expand=True)
        
        # Canvas Panning Bindings
        self.canvas.bind("<ButtonPress-1>", self.on_canvas_pan_start)
        self.canvas.bind("<B1-Motion>", self.on_canvas_pan_drag)

        # Palette Items
        self.create_palette_item("Head Action", "head", THEME["node_bg"])
        self.create_palette_item("Arm Action", "arm", THEME["arm_bg"])
        self.create_palette_item("Drive (Wheel)", "drive", THEME["drive_bg"])
        self.create_palette_item("Turn Left", "turn_left", THEME["turn_bg"])
        self.create_palette_item("Turn Right", "turn_right", THEME["turn_bg"])
        self.create_palette_item("Mood", "mood", THEME["mood_bg"])
        self.create_palette_item("Speech (TTS)", "speech", THEME["speech_bg"])
        self.create_palette_item("Delay (Timer)", "delay", THEME["delay_bg"])
        self.create_palette_item("Loop Start (ID)", "loop_start", "#ddd")
        self.create_palette_item("Loop End (ID)", "loop_end", "#ddd")

        # Auto-load last session
        self.autoload_last_session()

    def _set_node_highlight(self, node_data, active):
        """Changes the node's widget background to green if active, else restore."""
        struct = next((n for n in self.nodes if n["data"] == node_data), None)
        if not struct: return
        
        target_bg = "#44ff44" if active else struct.get("bg", "white")
        
        def update_recursive(widget):
            try:
                # Don't change background of entries or buttons as it looks weird
                if not isinstance(widget, (tk.Entry, ttk.Combobox, tk.Button, ttk.Button)):
                    widget.config(bg=target_bg)
            except:
                pass
            for child in widget.winfo_children():
                update_recursive(child)

        update_recursive(struct["widget"])

    def _on_volume_change(self, val):
        """Callback for the volume slider."""
        try:
            level = float(val) / 100.0
            voice.set_voice_volume(level)
        except Exception as e:
            print(f"Volume Change Error: {e}")

    # --- Save / Load System ---

    # --- Save / Load System ---
    def on_close(self):
        """Autosave on exit."""
        try:
            self.save_project("last_session.json", silent=True)
        except Exception as e:
            print(f"Autosave failed: {e}")
        self.root.destroy()

    def autoload_last_session(self):
        """Load last_session.json if exists, else add Start node."""
        path = os.path.join(SAVED_DIR, "last_session.json")
        if os.path.exists(path):
            try:
                self.load_project(path)
                self.status_var.set("Restored last session.")
            except Exception as e:
                print(f"Autoload failed: {e}")
                self.add_start_node()
        else:
            self.add_start_node()

    def serialize_nodes(self):
        """Convert current workspace to a list of dicts."""
        # 1. Assign temp IDs to all nodes
        node_to_id = {n["data"]: i for i, n in enumerate(self.nodes)}
        
        serialized_data = []
        for n in self.nodes:
            data_obj = n["data"]
            if hasattr(data_obj, "ui_entry"):
                try:
                    val = data_obj.ui_entry.get()
                    if n["type"] == "head": data_obj.set_level(val)
                    elif n["type"] == "delay": data_obj.set_duration(val)
                    elif n["type"] == "arm": data_obj.set_height(val)
                    elif n["type"] == "drive": data_obj.set_distance(val)
                    elif n["type"].startswith("turn"): data_obj.set_angle(val)
                    elif n["type"] == "speech": data_obj.set_text(val)
                    elif n["type"] == "mood": data_obj.set_mood(val)
                    elif n["type"] == "loop_start": 
                        data_obj.set_loop_id(val)
                        if hasattr(data_obj, "ui_cond"): data_obj.set_condition(data_obj.ui_cond.get())
                        if hasattr(data_obj, "ui_word"): data_obj.set_trigger_word(data_obj.ui_word.get())
                except:
                    pass
            
            # Loop End specific synchronization
            if n["type"] == "loop_end":
                if hasattr(data_obj, "ui_entry_id"): data_obj.set_loop_id(data_obj.ui_entry_id.get())
                if hasattr(data_obj, "ui_entry_rep"): data_obj.set_repeats(data_obj.ui_entry_rep.get())

            # Sync Loop Forever for Start Node
            if n["type"] == "start" and hasattr(data_obj, "loop_var"):
                 data_obj.params["loop_forever"] = data_obj.loop_var.get()

            # Sync Wait
            if hasattr(data_obj, "wait_var") and data_obj.wait_var:
                data_obj.params["wait"] = data_obj.wait_var.get()

            # Get Coordinates
            cx, cy = self.canvas.coords(n["canvas_id"])
            
            # Get Next ID
            next_id = -1
            if n["next"] and n["next"]["data"] in node_to_id:
                next_id = node_to_id[n["next"]["data"]]

            item = {
                "id": node_to_id[data_obj],
                "type": n["type"],
                "x": cx,
                "y": cy,
                "params": data_obj.params,
                "next_id": next_id
            }
            serialized_data.append(item)
        
        return serialized_data

    def deserialize_nodes(self, data):
        """Clear workspace and rebuild from data."""
        self.clear_workspace_completely()
        
        id_to_struct = {}
        
        # 1. Create Nodes
        for item in data:
            node_type = item["type"]
            x, y = item["x"], item["y"]
            params = item.get("params", {})
            
            # Helper to create and retrieve the struct
            if node_type == "start":
                self.add_start_node()
            else:
                self.add_node_to_workspace(node_type, x, y)
            new_struct = self.nodes[-1] # The one just added
            
            # Restore Params
            data_obj = new_struct["data"]
            data_obj.params = params
            
            # Restore UI values from params
            if hasattr(data_obj, "ui_entry"):
                val = None
                if node_type == "head": val = params.get("level")
                elif node_type == "delay": val = params.get("duration")
                elif node_type == "arm": val = params.get("height")
                elif node_type == "drive": val = params.get("distance")
                elif node_type.startswith("turn"): val = params.get("angle")
                elif node_type == "mood": val = params.get("mood")
                elif node_type == "speech": val = params.get("text")
                elif node_type == "loop_start": 
                    val = params.get("loop_id")
                    cond = params.get("condition")
                    word = params.get("trigger_word")
                    
                    if hasattr(data_obj, "ui_cond") and cond:
                        data_obj.ui_cond.set(cond)
                    if hasattr(data_obj, "ui_word") and word:
                         data_obj.ui_word.delete(0, "end")
                         data_obj.ui_word.insert(0, str(word))
                
                if val is not None:
                    try:
                        if hasattr(data_obj.ui_entry, "set"):
                            data_obj.ui_entry.set(str(val))
                        else:
                            data_obj.ui_entry.delete(0, "end")
                            data_obj.ui_entry.insert(0, str(val))
                    except:
                        pass
            
            # Restore Loop End UI
            if node_type == "loop_end":
                lid = params.get("loop_id", "A")
                rep = params.get("repeats", 1)
                if hasattr(data_obj, "ui_entry_id"):
                    data_obj.ui_entry_id.delete(0, "end")
                    data_obj.ui_entry_id.insert(0, str(lid))
                if hasattr(data_obj, "ui_entry_rep"):
                    data_obj.ui_entry_rep.delete(0, "end")
                    data_obj.ui_entry_rep.insert(0, str(rep))

            # Restore Wait Checkbox
            if hasattr(data_obj, "wait_var") and "wait" in params:
                wait_val = params.get("wait", True)
                data_obj.wait_var.set(wait_val)

            # Restore Loop Forever
            if node_type == "start" and hasattr(data_obj, "loop_var") and "loop_forever" in params:
                 data_obj.loop_var.set(params["loop_forever"])

            id_to_struct[item["id"]] = new_struct

        # 2. Link Nodes
        for item in data:
            if item["next_id"] != -1 and item["next_id"] in id_to_struct:
                current_struct = id_to_struct[item["id"]]
                next_struct = id_to_struct[item["next_id"]]
                current_struct["next"] = next_struct
        
        self.update_lines()

        # 3. Ensure Start Node Exists (Safety Check)
        start_node = next((n for n in self.nodes if n["type"] == "start"), None)
        if not start_node:
            print("Warning: No Start Node found in loaded data. Adding default.")
            self.add_start_node()

    def clear_workspace_completely(self):
        """Removes ALL nodes including Start."""
        for n in self.nodes:
            self.canvas.delete(n["canvas_id"])
        self.nodes.clear()
        self.canvas.delete("connector")

    def save_project_dialog(self):
        """Ask for name and save."""
        name = simpledialog.askstring("Save Project", "Enter project name:")
        if name:
            filename = f"{name}.json"
            self.save_project(filename)

    def save_project(self, filename, silent=False):
        try:
            data = self.serialize_nodes()
            path = os.path.join(SAVED_DIR, filename)
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            if not silent:
                self.status_var.set(f"Saved to {filename}")
                messagebox.showinfo("Saved", f"Project saved to {filename}")
        except Exception as e:
            if not silent:
                messagebox.showerror("Error", f"Failed to save: {e}")

    def load_project_dialog(self):
        """Open file dialog to load."""
        path = filedialog.askopenfilename(initialdir=SAVED_DIR, filetypes=[("JSON Files", "*.json")])
        if path:
            self.load_project(path)

    def load_project(self, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            self.deserialize_nodes(data)
            self.status_var.set(f"Loaded {os.path.basename(path)}")
        except Exception as e:
             messagebox.showerror("Error", f"Failed to load: {e}")

    # --- Palette Drag & Drop ---
    def create_palette_item(self, text, node_type, color):
        lbl = tk.Label(self.palette_frame, text=text, bg=color, relief="raised", padx=10, pady=5, cursor="hand2")
        lbl.pack(pady=5, fill="x")
        lbl.bind("<ButtonPress-1>", lambda event: self.on_palette_drag_start(event, node_type))
        lbl.bind("<B1-Motion>", self.on_palette_drag_motion)
        lbl.bind("<ButtonRelease-1>", self.on_palette_drag_drop)

    def on_palette_drag_start(self, event, node_type):
        self.palette_drag_data["item"] = node_type
        x, y = self.root.winfo_pointerx() - self.root.winfo_rootx(), self.root.winfo_pointery() - self.root.winfo_rooty()
        c_x = x - self.palette_frame.winfo_width()
        self.palette_drag_data["ghost"] = self.canvas.create_text(c_x, y, text=node_type, font=("Arial", 10), fill="gray")

    def on_palette_drag_motion(self, event):
        if self.palette_drag_data["ghost"]:
            x, y = self.root.winfo_pointerx() - self.root.winfo_rootx(), self.root.winfo_pointery() - self.root.winfo_rooty()
            c_x = x - self.palette_frame.winfo_width()
            self.canvas.coords(self.palette_drag_data["ghost"], c_x, y)

    def on_palette_drag_drop(self, event):
        if self.palette_drag_data["ghost"]:
            self.canvas.delete(self.palette_drag_data["ghost"])
        
        x_root = self.root.winfo_pointerx()
        ws_x_root = self.workspace_frame.winfo_rootx()
        
        if x_root > ws_x_root:
            node_type = self.palette_drag_data["item"]
            drop_x = x_root - ws_x_root
            drop_y = self.root.winfo_pointery() - self.workspace_frame.winfo_rooty()
            
            # Adjust drop coordinates for canvas scroll (scan_dragto shifts view)
            # canvasx/canvasy converts window coord to canvas coord
            final_x = self.canvas.canvasx(drop_x)
            final_y = self.canvas.canvasy(drop_y)
            
            self.add_node_to_workspace(node_type, final_x, final_y)
        
        self.palette_drag_data["item"] = None
        self.palette_drag_data["ghost"] = None

    # --- Canvas Panning ---
    def on_canvas_pan_start(self, event):
        # Only pan if we clicked the background (not a node items)
        self.canvas.scan_mark(event.x, event.y)

    def on_canvas_pan_drag(self, event):
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    # --- Node Management ---
    def add_start_node(self):
        bg_col = THEME["start_bg"]
        frame = tk.Frame(self.canvas, bg=bg_col, bd=THEME["border_width"], relief="solid", padx=20, pady=10)
        tk.Label(frame, text="Start", bg=bg_col, font=("Arial", 12, "bold")).pack()
        
        # Loop Forever Checkbox
        loop_var = tk.BooleanVar(value=False)
        cb = tk.Checkbutton(frame, text="Loop Forever", variable=loop_var, bg=bg_col)
        cb.pack()
        
        # Initial pos
        x, y = 400, 50
        win_item = self.canvas.create_window(x, y, window=frame, tags="node")
        
        node_data = StartNode()
        node_data.loop_var = loop_var # Attach var to data for retrieval

        node_struct = {
            "type": "start",
            "widget": frame,
            "canvas_id": win_item,
            "data": node_data,
            "next": None,
            "bg": bg_col
        }
        self.nodes.append(node_struct)
        
        self.bind_drag_events(frame, node_struct)
        for child in frame.winfo_children():
            self.bind_drag_events(child, node_struct)

    def add_node_to_workspace(self, node_type, x, y):
        if node_type == "head": self.create_head_node(x, y)
        elif node_type == "delay": self.create_delay_node(x, y)
        elif node_type == "arm": self.create_arm_node(x, y)
        elif node_type == "drive": self.create_drive_node(x, y)
        elif node_type.startswith("turn"): self.create_turn_node(x, y, node_type)
        elif node_type == "mood": self.create_mood_node(x, y)
        elif node_type == "speech": self.create_speech_node(x, y)
        elif node_type == "loop_start": self.create_loop_start_node(x, y)
        elif node_type == "loop_end": self.create_loop_end_node(x, y)

    def create_loop_start_node(self, x, y):
        node_data = LoopStartNode()
        bg_col = "#cccccc"
        
        frame = tk.Frame(self.canvas, bg=bg_col, bd=THEME["border_width"], relief=THEME["relief"], padx=10, pady=5)
        
        tk.Label(frame, text="Loop Start", bg=bg_col, font=THEME["font_title"]).pack(side="top")
        
        # Row 1: ID
        row1 = tk.Frame(frame, bg=bg_col)
        row1.pack(pady=2)
        tk.Label(row1, text="ID:", bg=bg_col, font=THEME["font_body"]).pack(side="left")
        entry_id = tk.Entry(row1, width=5)
        entry_id.insert(0, "A")
        entry_id.pack(side="left", padx=5)
        
        # Row 2: Condition (None / Voice)
        row2 = tk.Frame(frame, bg=bg_col)
        row2.pack(pady=2)
        tk.Label(row2, text="Cond:", bg=bg_col, font=THEME["font_body"]).pack(side="left")
        
        conds = ["None", "Voice Command"]
        cb_cond = ttk.Combobox(row2, values=conds, width=12, state="readonly")
        cb_cond.set("None")
        cb_cond.pack(side="left", padx=5)
        
        # Row 3: Trigger Word
        row3 = tk.Frame(frame, bg=bg_col)
        row3.pack(pady=2)
        tk.Label(row3, text="Word:", bg=bg_col, font=THEME["font_body"]).pack(side="left")
        entry_word = tk.Entry(row3, width=10)
        entry_word.insert(0, "stop")
        entry_word.pack(side="left", padx=5)

        del_btn = tk.Button(frame, text="X", font=("Arial", 8), bg="#ffaaaa",  
                            command=lambda: self.remove_node(win_item))
        del_btn.pack(side="top", anchor="ne")

        # Store references to UI elements in node_data for easy retrieval
        node_data.ui_entry = entry_id # Main ID
        node_data.ui_cond = cb_cond
        node_data.ui_word = entry_word

        win_item = self.canvas.create_window(x, y, window=frame, tags="node")
        
        node_struct = {
            "type": "loop_start",
            "widget": frame,
            "canvas_id": win_item,
            "data": node_data,
            "next": None,
            "bg": bg_col
        }
        self.nodes.append(node_struct)
        
        self.bind_drag_events(frame, node_struct)
        for child in frame.winfo_children():
            if child is not del_btn and child is not entry_id and child is not cb_cond and child is not entry_word:
                self.bind_drag_events(child, node_struct)
            if isinstance(child, tk.Frame): # rows
                for sub in child.winfo_children():
                     if sub is not entry_id and sub is not cb_cond and sub is not entry_word:
                        self.bind_drag_events(sub, node_struct)

        self.check_snap(node_struct)
        self.update_lines()

    def create_loop_end_node(self, x, y):
        node_data = LoopEndNode()
        bg_col = "#cccccc"
        
        frame = tk.Frame(self.canvas, bg=bg_col, bd=THEME["border_width"], relief=THEME["relief"], padx=10, pady=5)
        
        tk.Label(frame, text="Loop End", bg=bg_col, font=THEME["font_title"]).pack(side="top")
        
        # Row 1: ID
        row1 = tk.Frame(frame, bg=bg_col)
        row1.pack(pady=2)
        tk.Label(row1, text="ID:", bg=bg_col, font=THEME["font_body"]).pack(side="left")
        entry_id = tk.Entry(row1, width=5)
        entry_id.insert(0, "A")
        entry_id.pack(side="left", padx=5)
        
        # Row 2: Repeats
        row2 = tk.Frame(frame, bg=bg_col)
        row2.pack(pady=2)
        tk.Label(row2, text="Repeats:", bg=bg_col, font=THEME["font_body"]).pack(side="left")
        entry_rep = tk.Entry(row2, width=5)
        entry_rep.insert(0, "1")
        entry_rep.pack(side="left", padx=5)

        del_btn = tk.Button(frame, text="X", font=("Arial", 8), bg="#ffaaaa",  
                            command=lambda: self.remove_node(win_item))
        del_btn.pack(side="top", anchor="ne")

        node_data.ui_entry_id = entry_id
        node_data.ui_entry_rep = entry_rep

        win_item = self.canvas.create_window(x, y, window=frame, tags="node")
        
        node_struct = {
            "type": "loop_end",
            "widget": frame,
            "canvas_id": win_item,
            "data": node_data,
            "next": None,
            "bg": bg_col
        }
        self.nodes.append(node_struct)
        # Bind events for LoopEnd
        self.bind_drag_events(frame, node_struct)
        for child in frame.winfo_children():
             # Avoid binding functional elements
             if child is not del_btn and child is not entry_id and child is not entry_rep:
                self.bind_drag_events(child, node_struct)
             if isinstance(child, tk.Frame): # rows
                for sub in child.winfo_children():
                    if sub is not entry_id and sub is not entry_rep:
                         self.bind_drag_events(sub, node_struct)

        self.check_snap(node_struct)
        self.update_lines()

    def create_head_node(self, x, y):
        node_data = HeadNode()
        bg_col = THEME["node_bg"]
        self._create_generic_node(x, y, "Head Action", bg_col, node_data, "Level (0-10):", "5")

    def create_delay_node(self, x, y):
        node_data = DelayNode()
        bg_col = THEME["delay_bg"]
        self._create_generic_node(x, y, "Delay", bg_col, node_data, "Seconds:", "1.0", has_wait=False)

    def create_arm_node(self, x, y):
        node_data = ArmNode()
        bg_col = THEME["arm_bg"]
        self._create_generic_node(x, y, "Arm Action", bg_col, node_data, "Height (0-10):", "5")

    def create_drive_node(self, x, y):
        node_data = DriveNode()
        bg_col = THEME["drive_bg"]
        self._create_generic_node(x, y, "Drive", bg_col, node_data, "Distance (mm):", "50")

    def create_turn_node(self, x, y, node_type):
        direction = "left" if "left" in node_type else "right"
        node_data = TurnNode(direction=direction)
        bg_col = THEME["turn_bg"]
        title = f"Turn {direction.capitalize()}"
        self._create_generic_node(x, y, title, bg_col, node_data, "Angle (deg):", "90")

    def create_speech_node(self, x, y):
        node_data = SpeechNode()
        bg_col = THEME["speech_bg"]
        self._create_generic_node(x, y, "Speech", bg_col, node_data, "Text:", "Hi there!", entry_width=15)

    def create_mood_node(self, x, y):
        node_data = MoodNode()
        bg_col = THEME["mood_bg"]
        
        frame = tk.Frame(self.canvas, bg=bg_col, bd=THEME["border_width"], relief=THEME["relief"], padx=10, pady=5)
        
        tk.Label(frame, text="Mood", bg=bg_col, font=THEME["font_title"]).pack(side="top")
        
        row = tk.Frame(frame, bg=bg_col)
        row.pack(pady=2)
        tk.Label(row, text="Select:", bg=bg_col, font=THEME["font_body"]).pack(side="left")
        
        # Combobox for Moods
        moods = ["idle", "happy", "sad", "angry", "yawn", "sleep"]
        cb = ttk.Combobox(row, values=moods, width=8, state="readonly")
        cb.default_val = "idle" # Helper
        cb.set("idle")
        cb.pack(side="left", padx=5)
        node_data.ui_entry = cb
        
        del_btn = tk.Button(frame, text="X", font=("Arial", 8), bg="#ffaaaa",  
                            command=lambda: self.remove_node(win_item))
        del_btn.pack(side="top", anchor="ne")

        # Wait Checkbox for Mood
        wait_var = tk.BooleanVar(value=True)
        node_data.wait_var = wait_var
        cb_wait = tk.Checkbutton(frame, text="Wait", variable=wait_var, bg=bg_col, font=("Arial", 8))
        cb_wait.pack(side="bottom", anchor="se")

        win_item = self.canvas.create_window(x, y, window=frame, tags="node")
        
        node_struct = {
            "type": node_data.node_type,
            "widget": frame,
            "canvas_id": win_item,
            "data": node_data,
            "next": None,
            "bg": bg_col
        }
        self.nodes.append(node_struct)

        self.bind_drag_events(frame, node_struct)
        for child in frame.winfo_children():
            if child is not del_btn and child is not cb and child is not cb_wait:
                self.bind_drag_events(child, node_struct)
            if child is row:
                for sub in child.winfo_children():
                    if sub is not cb:
                        self.bind_drag_events(sub, node_struct)

        self.check_snap(node_struct)
        self.update_lines()

    def _create_generic_node(self, x, y, title, bg_col, node_data, label_text, default_val, entry_width=5, has_wait=True):
        frame = tk.Frame(self.canvas, bg=bg_col, bd=THEME["border_width"], relief=THEME["relief"], padx=10, pady=5)
        
        tk.Label(frame, text=title, bg=bg_col, font=THEME["font_title"]).pack(side="top")
        
        row = tk.Frame(frame, bg=bg_col)
        row.pack(pady=2)
        tk.Label(row, text=label_text, bg=bg_col, font=THEME["font_body"]).pack(side="left")
        entry = tk.Entry(row, width=entry_width)
        entry.insert(0, default_val)
        entry.pack(side="left", padx=5)
        node_data.ui_entry = entry
        
        del_btn = tk.Button(frame, text="X", font=("Arial", 8), bg="#ffaaaa",  
                            command=lambda: self.remove_node(win_item))
        del_btn.pack(side="top", anchor="ne")

        # Add Wait Checkbox
        if has_wait:
            wait_var = tk.BooleanVar(value=True)
            node_data.wait_var = wait_var
            # Using Checkbutton with text="Wait"
            # It should be small
            cb_wait = tk.Checkbutton(frame, text="Wait", variable=wait_var, bg=bg_col, font=("Arial", 8))
            cb_wait.pack(side="bottom", anchor="se")
        
        win_item = self.canvas.create_window(x, y, window=frame, tags="node")
        
        node_struct = {
            "type": node_data.node_type,
            "widget": frame,
            "canvas_id": win_item,
            "data": node_data,
            "next": None,
            "bg": bg_col
        }
        self.nodes.append(node_struct)

        self.bind_drag_events(frame, node_struct)
        for child in frame.winfo_children():
            # Check for our new widget being excluded from drag?
            # Actually Checkbuttons consume click events usually, so binding might be tricky or fine.
            # We want drag on frame background.
            # We'll reassert binding on all children except functional ones
            is_functional = (child is del_btn) or (child is entry) or (isinstance(child, tk.Checkbutton))
            if not is_functional:
                self.bind_drag_events(child, node_struct)
            
            if child is row:
                for sub in child.winfo_children():
                    if sub is not entry:
                        self.bind_drag_events(sub, node_struct)

        self.check_snap(node_struct)
        self.update_lines()

    def remove_node(self, canvas_id):
        # Find struct
        target = None
        for n in self.nodes:
            if n["canvas_id"] == canvas_id:
                target = n
                break
        if not target: return
        
        if target["type"] == "start":
            return

        # Unlink any parent pointing to this
        for n in self.nodes:
            if n["next"] == target:
                n["next"] = None
        
        self.canvas.delete(canvas_id)
        if target in self.nodes:
            self.nodes.remove(target)
        self.update_lines()

    def clear_workspace(self):
        """Removes all nodes except Start."""
        # Find start node
        start_node = next((n for n in self.nodes if n["type"] == "start"), None)
        
        # Identify nodes to remove (all except start)
        to_remove = [n for n in self.nodes if n != start_node]
        
        for n in to_remove:
            self.canvas.delete(n["canvas_id"])
            if n in self.nodes:
                self.nodes.remove(n)
        
        # Reset connections on remaining (Start) node
        if start_node:
            start_node["next"] = None
            
        self.update_lines()

    # --- User Interaction ---
    def bind_drag_events(self, widget, node_struct):
        widget.bind("<ButtonPress-1>", lambda e: self.on_ws_drag_start(e, node_struct))
        widget.bind("<B1-Motion>", self.on_ws_drag_motion)
        widget.bind("<ButtonRelease-1>", self.on_ws_drag_release)

    def on_ws_drag_start(self, event, node_struct):
        self.drag_item = node_struct
        cx, cy = self.canvas.coords(node_struct["canvas_id"])[:2] # Defensive slicing
        
        self.drag_start_mouse_x = self.canvas.winfo_pointerx() - self.canvas.winfo_rootx()
        self.drag_start_mouse_y = self.canvas.winfo_pointery() - self.canvas.winfo_rooty()
        self.drag_start_item_x = cx
        self.drag_start_item_y = cy
        
        self.canvas.tag_raise(node_struct["canvas_id"])

    def on_ws_drag_motion(self, event):
        if not self.drag_item: return
        
        cur_mouse_x = self.canvas.winfo_pointerx() - self.canvas.winfo_rootx()
        cur_mouse_y = self.canvas.winfo_pointery() - self.canvas.winfo_rooty()
        
        dx = cur_mouse_x - self.drag_start_mouse_x
        dy = cur_mouse_y - self.drag_start_mouse_y
        
        new_x = self.drag_start_item_x + dx
        new_y = self.drag_start_item_y + dy
        
        self.canvas.coords(self.drag_item["canvas_id"], new_x, new_y)
        self.update_lines()

    def on_ws_drag_release(self, event):
        if self.drag_item:
            self.check_snap(self.drag_item)
            self.update_lines()
            self.drag_item = None

    def check_snap(self, moved_node):
        """Checks connections for the moved node (both as child and parent)."""
        coords = self.canvas.coords(moved_node["canvas_id"])
        # Defensive check against crash
        if not coords or len(coords) < 2: 
            return
            
        cx, cy = coords[0], coords[1]
        
        # --- 1. Disconnect Logic (if moved too far) ---
        
        # Check if we moved away from our Parent (Upstream)
        current_parent = next((n for n in self.nodes if n["next"] == moved_node), None)
        if current_parent:
            p_coords = self.canvas.coords(current_parent["canvas_id"])
            if len(p_coords) >= 2:
                px, py = p_coords[0], p_coords[1]
                # Ideal child pos is below parent
                target_cx, target_cy = px, py + SNAP_OFFSET_Y
                dist = math.hypot(cx - target_cx, cy - target_cy)
                
                if dist > SNAP_THRESHOLD:
                    current_parent["next"] = None

        # Check if we moved away from our Child (Downstream)
        current_child = moved_node["next"]
        if current_child:
            c_coords = self.canvas.coords(current_child["canvas_id"])
            if len(c_coords) >= 2:
                ccx, ccy = c_coords[0], c_coords[1]
                # Ideal child pos is below us
                target_ccx, target_ccy = cx, cy + SNAP_OFFSET_Y
                dist = math.hypot(ccx - target_ccx, ccy - target_ccy)
                
                if dist > SNAP_THRESHOLD:
                    moved_node["next"] = None

        # --- 2. Connect Logic (Snap to new) ---
        
        # A. Try to snap as a CHILD (Find a parent ABOVE me)
        best_parent = None
        min_dist_p = SNAP_THRESHOLD
        
        for n in self.nodes:
            if n == moved_node: continue
            if moved_node["next"] == n: continue # Cycle prevention
            
            p_coords = self.canvas.coords(n["canvas_id"])
            if len(p_coords) < 2: continue
            px, py = p_coords[0], p_coords[1]
            
            target_x = px
            target_y = py + SNAP_OFFSET_Y
            
            dist = math.hypot(cx - target_x, cy - target_y)
            
            if dist < min_dist_p:
                min_dist_p = dist
                best_parent = n

        if best_parent:
            p_coords = self.canvas.coords(best_parent["canvas_id"])
            px, py = p_coords[0], p_coords[1]
            self.canvas.coords(moved_node["canvas_id"], px, py + SNAP_OFFSET_Y)
            
            # Logic: If I had a parent, disconnect
            old_parent = next((n for n in self.nodes if n["next"] == moved_node), None)
            if old_parent: old_parent["next"] = None
            
            # If best_parent had a child, I replace it (disconnect old child)
            if best_parent["next"] and best_parent["next"] != moved_node:
                 best_parent["next"] = None
            
            best_parent["next"] = moved_node
            return 

        # B. Try to snap as a PARENT (Find a child BELOW me)
        best_child = None
        min_dist_c = SNAP_THRESHOLD
        
        for n in self.nodes:
            if n == moved_node: continue
            if next((p for p in self.nodes if p["next"] == moved_node), None) == n: continue # Cycle prevention
            
            c_coords = self.canvas.coords(n["canvas_id"])
            if len(c_coords) < 2: continue
            nx, ny = c_coords[0], c_coords[1]
            
            target_child_x = cx
            target_child_y = cy + SNAP_OFFSET_Y
            
            dist = math.hypot(nx - target_child_x, ny - target_child_y)
            
            if dist < min_dist_c:
                min_dist_c = dist
                best_child = n

        if best_child:
            # Snap CHILD to ME
            # So Child moves to (cx, cy + offset)
            new_child_x = cx
            new_child_y = cy + SNAP_OFFSET_Y
            
            self.canvas.coords(best_child["canvas_id"], new_child_x, new_child_y)
            
            # If child had a parent, disconnect
            old_p = next((p for p in self.nodes if p["next"] == best_child), None)
            if old_p: old_p["next"] = None
            
            moved_node["next"] = best_child
            return 

    def update_lines(self):
        self.canvas.delete("connector")
        
        for n in self.nodes:
            if n["next"]:
                bbox1 = self.canvas.bbox(n["canvas_id"])
                bbox2 = self.canvas.bbox(n["next"]["canvas_id"])
                
                if bbox1 and bbox2:
                    start_x = (bbox1[0] + bbox1[2]) / 2
                    start_y = bbox1[3] 
                    
                    end_x = (bbox2[0] + bbox2[2]) / 2
                    end_y = bbox2[1] 
                    
                    self.canvas.create_line(start_x, start_y, end_x, end_y, arrow=tk.LAST, width=3, tags="connector", fill="#555")
        
        self.canvas.tag_lower("connector")

    # --- Execution ---
    def stop_execution(self):
        self.stop_flag = True
        self.status_var.set("Stopping...")
    
    def run_sequence(self):
        self.stop_flag = False
        self.status_var.set("Running...")
        self.play_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

        # Build Logical Chain
        start_struct = next((n for n in self.nodes if n["type"] == "start"), None)
        if not start_struct: return
        
        start_node = start_struct["data"]
        
        # Update Start Params (Loop Forever)
        if hasattr(start_node, "loop_var"):
             start_node.params["loop_forever"] = start_node.loop_var.get()

        # Update all node values from UI
        # Need to handle LoopStart/End specifically as they have different UI
        curr = start_struct
        nodes_list = [] # For loop resolution
        
        # 1. Update Values & Build Chain in Memory
        # Iterate all nodes to update values first
        for n in self.nodes:
            d = n["data"]
            # Generic update
            if hasattr(d, "ui_entry"):
                try:
                    # Generic entries - Both Entry and Combobox support .get()
                    val = d.ui_entry.get()
                    
                    if n["type"] == "loop_start": 
                        d.set_loop_id(val)
                        if hasattr(d, "ui_cond"): d.set_condition(d.ui_cond.get())
                        if hasattr(d, "ui_word"): d.set_trigger_word(d.ui_word.get())
                    elif n["type"] == "head": d.set_level(val)
                    elif n["type"] == "delay": d.set_duration(val)
                    elif n["type"] == "arm": d.set_height(val)
                    elif n["type"] == "drive": d.set_distance(val)
                    elif n["type"].startswith("turn"): d.set_angle(val)
                    elif n["type"] == "speech": d.set_text(val)
                    elif n["type"] == "mood": 
                        print(f"DEBUG: Mood selected: '{val}'")
                        if not val: val = "idle"
                        d.set_mood(val)
                except Exception as e:
                    print(f"Error updating node {n['type']}: {e}")
                    import traceback
                    traceback.print_exc()
            
            # Loop End Update
            if n["type"] == "loop_end":
                if hasattr(d, "ui_entry_id"): d.set_loop_id(d.ui_entry_id.get())
                if hasattr(d, "ui_entry_rep"): d.set_repeats(d.ui_entry_rep.get())

            if hasattr(d, "wait_var"): d.params["wait"] = d.wait_var.get()
            
            # Link Next
            if n["next"]:
                d.set_next(n["next"]["data"])
            else:
                d.set_next(None)
            
            nodes_list.append(d)

        # 2. Resolve Loops
        loop_starts = {node.params.get("loop_id"): node for node in nodes_list if isinstance(node, LoopStartNode)}
        for node in nodes_list:
            if isinstance(node, LoopEndNode):
                lid = node.params.get("loop_id")
                if lid in loop_starts:
                    node.jump_node = loop_starts[lid]
                    loop_starts[lid].end_node = node # Link back for immediate break
                else:
                    print(f"Warning: Loop Start ID '{lid}' not found for Loop End.")
                    node.jump_node = None

        threading.Thread(target=self._execute_thread, args=(start_node,), daemon=True).start()

    def _execute_thread(self, start_node):
        # Start Speech Listener
        self.speech_listener.start()

        try:
            import Original_Animations 
            resource_root = os.path.dirname(os.path.dirname(Original_Animations.RESOURCE_DIR))
            os.environ["PYCOZMO_DIR"] = resource_root

            context = {
                "counts": {},
                "speech_listener": self.speech_listener
            }
            
            active_loops = [] # Stack of LoopStartNodes

            with pycozmo.connect() as cli:
                cli.wait_for_robot()
                
                # Iterative Execution
                current_node = start_node
                while current_node and not self.stop_flag:
                    # Update active loops stack
                    if current_node.node_type == "loop_start":
                        active_loops.append(current_node)
                    elif current_node.node_type == "loop_end":
                        # If we just reached end of a loop, it might continue or finish
                        # But get_next_node handles the logic. 
                        # We only pop if get_next_node returns something AFTER the end.
                        pass

                    # Execute and get next
                    self.root.after(0, lambda n=current_node: self._set_node_highlight(n, True))
                    next_node = current_node.run(cli, context)
                    self.root.after(0, lambda n=current_node: self._set_node_highlight(n, False))
                    
                    # --- Immediate Voice Break Check ---
                    if active_loops and self.speech_listener:
                        triggered_loop_idx = -1
                        for i, loop_node in enumerate(active_loops):
                            cond = loop_node.params.get("condition", "None")
                            trigger = loop_node.params.get("trigger_word", "").lower()
                            
                            if cond == "Voice Command" and trigger:
                                if self.speech_listener.consume_word(trigger):
                                    print(f"IMMEDIATE BREAK: Loop {loop_node.params['loop_id']} triggered by '{trigger}'")
                                    triggered_loop_idx = i
                                    break
                        
                        if triggered_loop_idx != -1:
                            # Break the triggered loop and all nested loops
                            broken_loop = active_loops[triggered_loop_idx]
                            # Reset count
                            lid = broken_loop.params.get("loop_id")
                            context["counts"][lid] = 0
                            
                            # Jump to after the loop end
                            if hasattr(broken_loop, "end_node") and broken_loop.end_node:
                                next_node = broken_loop.end_node.next_node
                            
                            # Pop broken loop and any nested
                            active_loops = active_loops[:triggered_loop_idx]

                    if current_node.node_type == "loop_end" and next_node != current_node.jump_node:
                        # We finished a loop iteration and are NOT jumping back
                        if active_loops: active_loops.pop()

                    current_node = next_node

                    # Global Loop Logic
                    if current_node is None and start_node.params.get("loop_forever", False) and not self.stop_flag:
                        print("Global Loop returning to Start...")
                        current_node = start_node
                        active_loops = [] # Clear stack for global restart
                        time.sleep(0.5) # Prevent tight loop if empty

            self.root.after(0, lambda: self.status_var.set("Finished."))
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Error: {e}"))
            print(f"Exec Error: {e}")
            traceback.print_exc()
        finally:
            self.stop_flag = False
            self.root.after(0, lambda: self.play_btn.config(state="normal"))
            self.root.after(0, lambda: self.stop_btn.config(state="disabled"))
            self.speech_listener.stop()

def main():
    root = tk.Tk()
    app = LabUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
