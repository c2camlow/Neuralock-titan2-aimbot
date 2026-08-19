import ctypes
import threading
from tkinter import filedialog
import customtkinter as ctk

from config import AimbotConfig, AIM_KEYS, TOGGLE_KEYS
from input_handler import InputHandler
from core import AimbotEngine


class AimbotUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Neuralock")
        self.geometry("780x700")
        self.resizable(False, False)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.config = AimbotConfig()
        self.input_handler = InputHandler()
        self.engine = AimbotEngine(self.config, self.input_handler)
        self.engine.status_callback = self._on_status

        self._visible = True
        self._toggle_held = False
        self._user32 = ctypes.windll.user32

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._poll_toggle_key()

    def _build_ui(self):
        # -- Header --
        header = ctk.CTkFrame(self, height=50, corner_radius=0)
        header.pack(fill="x", padx=0, pady=0)
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="Neuralock  |  YOLOv11",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(side="left", padx=16)

        self._toggle_btn = ctk.CTkButton(
            header, text="START", width=100, fg_color="#2ecc71",
            hover_color="#27ae60", command=self._toggle,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self._toggle_btn.pack(side="right", padx=16, pady=10)

        # -- Body --
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=6)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        self._build_model_section(left)
        self._build_aim_section(left)
        self._build_trigger_section(left)
        self._build_input_section(right)
        self._build_menu_section(right)
        self._build_status_section(right)
        self._build_log_section(right)

    # ---- Sections ----

    def _build_model_section(self, parent):
        frame = self._section(parent, "Model")

        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        self._model_label = ctk.CTkLabel(row, text="best_PfYipLn.onnx", anchor="w")
        self._model_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="Browse", width=70, command=self._browse_model).pack(side="right")

        self._conf_slider = self._labeled_slider(
            frame, "Confidence", 0.1, 0.95, self.config.confidence,
            lambda v: self._set("confidence", round(v, 2)),
        )

        row2 = ctk.CTkFrame(frame, fg_color="transparent")
        row2.pack(fill="x", pady=2)
        ctk.CTkLabel(row2, text="Device").pack(side="left")
        self._device_menu = ctk.CTkOptionMenu(
            row2, values=["GPU (0)", "CPU"],
            command=lambda v: self._set("device", "0" if "GPU" in v else "cpu"),
            width=100,
        )
        self._device_menu.pack(side="right")

    def _build_aim_section(self, parent):
        frame = self._section(parent, "Aiming")

        self._fov_slider = self._labeled_slider(
            frame, "FOV", 64, 640, self.config.fov,
            lambda v: self._set("fov", int(v)), integer=True,
        )
        self._sens_slider = self._labeled_slider(
            frame, "Sensitivity", 0.05, 1.5, self.config.sensitivity,
            lambda v: self._set("sensitivity", round(v, 2)),
        )
        self._smooth_slider = self._labeled_slider(
            frame, "Smoothing", 0.05, 1.0, self.config.smooth_factor,
            lambda v: self._set("smooth_factor", round(v, 2)),
        )
        self._offset_slider = self._labeled_slider(
            frame, "Head Offset", 0.0, 1.0, self.config.head_offset,
            lambda v: self._set("head_offset", round(v, 2)),
        )

        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Aim Key").pack(side="left")
        self._key_menu = ctk.CTkOptionMenu(
            row, values=list(AIM_KEYS.keys()),
            command=lambda v: self._set("aim_key", v),
            width=130,
        )
        self._key_menu.set(self.config.aim_key)
        self._key_menu.pack(side="right")

    def _build_trigger_section(self, parent):
        frame = self._section(parent, "Triggerbot")

        self._trigger_switch = ctk.CTkSwitch(
            frame, text="Enable Triggerbot",
            command=lambda: self._set(
                "triggerbot_enabled", self._trigger_switch.get() == 1
            ),
        )
        self._trigger_switch.pack(anchor="w", pady=2)

        self._trig_delay_slider = self._labeled_slider(
            frame, "Delay (s)", 0.0, 0.3, self.config.trigger_delay,
            lambda v: self._set("trigger_delay", round(v, 3)),
        )
        self._trig_zone_slider = self._labeled_slider(
            frame, "Zone (px)", 1, 60, self.config.trigger_zone,
            lambda v: self._set("trigger_zone", int(v)), integer=True,
        )

    def _build_input_section(self, parent):
        frame = self._section(parent, "Input Method")

        self._input_var = ctk.StringVar(value="mouse")
        ctk.CTkRadioButton(
            frame, text="Mouse  (Win32 SendInput)",
            variable=self._input_var, value="mouse",
            command=self._input_changed,
        ).pack(anchor="w", pady=2)

        vigem_label = "Controller  (ViGEm)"
        if not self.input_handler.vigem_available:
            vigem_label += "  [not installed]"
        self._vigem_radio = ctk.CTkRadioButton(
            frame, text=vigem_label,
            variable=self._input_var, value="vigem",
            command=self._input_changed,
        )
        self._vigem_radio.pack(anchor="w", pady=2)

        ctk.CTkRadioButton(
            frame, text="Titan Two  (USB Serial)",
            variable=self._input_var, value="titan",
            command=self._input_changed,
        ).pack(anchor="w", pady=2)

        self._titan_frame = ctk.CTkFrame(frame, fg_color="transparent")
        self._titan_frame.pack(fill="x", pady=(2, 0))

        port_row = ctk.CTkFrame(self._titan_frame, fg_color="transparent")
        port_row.pack(fill="x")
        ctk.CTkLabel(port_row, text="COM Port", width=65, anchor="w",
                      font=ctk.CTkFont(size=12)).pack(side="left")
        self._port_menu = ctk.CTkOptionMenu(
            port_row, values=["--"], width=90,
            font=ctk.CTkFont(size=12),
        )
        self._port_menu.pack(side="left", padx=4)
        ctk.CTkButton(
            port_row, text="Scan", width=50,
            font=ctk.CTkFont(size=12), command=self._scan_ports,
        ).pack(side="left", padx=(0, 4))
        self._titan_connect_btn = ctk.CTkButton(
            port_row, text="Connect", width=65,
            font=ctk.CTkFont(size=12), command=self._titan_connect,
        )
        self._titan_connect_btn.pack(side="left")

        self._titan_status = ctk.CTkLabel(
            self._titan_frame, text="Not connected",
            font=ctk.CTkFont(size=11), text_color="#888888",
        )
        self._titan_status.pack(anchor="w", pady=(2, 0))

    def _build_menu_section(self, parent):
        frame = self._section(parent, "Menu Toggle")

        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Show / Hide Key").pack(side="left")
        self._toggle_key_menu = ctk.CTkOptionMenu(
            row, values=list(TOGGLE_KEYS.keys()),
            command=lambda v: self._set("toggle_key", v),
            width=100,
        )
        self._toggle_key_menu.set(self.config.toggle_key)
        self._toggle_key_menu.pack(side="right")

        ctk.CTkLabel(
            frame, text="Press the key to hide/show this window",
            font=ctk.CTkFont(size=11), text_color="#888888",
        ).pack(anchor="w")

    def _build_status_section(self, parent):
        frame = self._section(parent, "Status")

        self._status_indicator = ctk.CTkLabel(
            frame, text="  IDLE  ",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#555555", corner_radius=6,
        )
        self._status_indicator.pack(anchor="w", pady=(0, 6))

        grid = ctk.CTkFrame(frame, fg_color="transparent")
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        labels = ["FPS:", "Detections:", "Aiming:"]
        self._stat_values = []
        for i, lbl in enumerate(labels):
            ctk.CTkLabel(grid, text=lbl, anchor="w").grid(row=i, column=0, sticky="w", padx=(0, 8))
            val = ctk.CTkLabel(grid, text="--", anchor="w")
            val.grid(row=i, column=1, sticky="w")
            self._stat_values.append(val)

    def _build_log_section(self, parent):
        frame = self._section(parent, "Log")
        self._log = ctk.CTkTextbox(frame, height=130, state="disabled")
        self._log.pack(fill="both", expand=True)

    # ---- Helpers ----

    def _section(self, parent, title) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", pady=4)
        ctk.CTkLabel(
            frame, text=title,
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=10, pady=(6, 2))
        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="x", padx=10, pady=(0, 8))
        return inner

    def _labeled_slider(self, parent, label, lo, hi, default, callback, integer=False):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=1)
        ctk.CTkLabel(row, text=label, width=90, anchor="w").pack(side="left")
        val_lbl = ctk.CTkLabel(row, text=str(int(default) if integer else default), width=45, anchor="e")
        val_lbl.pack(side="right")

        def _on_change(v):
            display = str(int(v)) if integer else str(round(v, 2))
            val_lbl.configure(text=display)
            callback(v)

        slider = ctk.CTkSlider(row, from_=lo, to=hi, command=_on_change)
        slider.set(default)
        slider.pack(side="left", fill="x", expand=True, padx=6)
        return slider

    def _set(self, attr, value):
        setattr(self.config, attr, value)

    def _browse_model(self):
        path = filedialog.askopenfilename(
            filetypes=[("YOLO Model", "*.pt *.onnx"), ("All", "*.*")]
        )
        if path:
            self.config.model_path = path
            short = path.split("/")[-1].split("\\")[-1]
            self._model_label.configure(text=short)
            self._log_msg(f"Model set: {short}")

    def _input_changed(self):
        choice = self._input_var.get()
        if choice == "vigem" and not self.input_handler.vigem_available:
            self._log_msg("ViGEm driver not installed. Install vgamepad + ViGEm Bus Driver.")
            self._input_var.set("mouse")
            return

        self.config.use_vigem = choice == "vigem"
        self.config.use_titan = choice == "titan"

        names = {"mouse": "Win32 Mouse", "vigem": "ViGEm Controller", "titan": "Titan Two"}
        self._log_msg(f"Input: {names[choice]}")

    def _scan_ports(self):
        from input_handler import TitanTwoController
        ports = TitanTwoController.list_ports()
        if ports:
            self._port_menu.configure(values=ports)
            self._port_menu.set(ports[0])
            self._log_msg(f"Found ports: {', '.join(ports)}")
        else:
            self._port_menu.configure(values=["--"])
            self._port_menu.set("--")
            self._log_msg("No COM ports found")

    def _titan_connect(self):
        port = self._port_menu.get()
        if port == "--":
            self._log_msg("Select a COM port first (click Scan)")
            return

        if self.input_handler.titan.available:
            self.input_handler.titan.disconnect()
            self._titan_connect_btn.configure(text="Connect")
            self._titan_status.configure(text="Disconnected", text_color="#e74c3c")
            self._log_msg(f"Titan Two disconnected from {port}")
            return

        self._log_msg(f"Connecting to Titan Two on {port}...")
        if self.input_handler.titan.connect(port):
            self.config.titan_port = port
            self._titan_connect_btn.configure(text="Disconnect")
            self._titan_status.configure(text=f"Connected on {port}", text_color="#2ecc71")
            self._log_msg(f"Titan Two connected on {port}")
        else:
            self._titan_status.configure(text="Connection failed", text_color="#e74c3c")
            self._log_msg(f"Failed to connect on {port}")

    # ---- Menu show/hide ----

    def _poll_toggle_key(self):
        vk = self.config.toggle_key_code
        pressed = bool(self._user32.GetAsyncKeyState(vk) & 0x8000)

        if pressed and not self._toggle_held:
            self._toggle_held = True
            if self._visible:
                self.withdraw()
                self._visible = False
            else:
                self.deiconify()
                self._visible = True
        elif not pressed:
            self._toggle_held = False

        self.after(50, self._poll_toggle_key)

    # ---- Toggle ----

    def _toggle(self):
        if self.engine.running:
            self._stop()
        else:
            self._start()

    def _start(self):
        self._toggle_btn.configure(state="disabled", text="...")
        self._log_msg("Loading model...")

        def _do():
            try:
                self.engine.load_model()
                self.engine.start()
                self.after(0, self._started)
            except Exception as e:
                self.after(0, lambda: self._start_failed(str(e)))

        threading.Thread(target=_do, daemon=True).start()

    def _started(self):
        self._toggle_btn.configure(
            state="normal", text="STOP",
            fg_color="#e74c3c", hover_color="#c0392b",
        )
        self._status_indicator.configure(text="  RUNNING  ", fg_color="#2ecc71")
        res = f"{self.config.screen_width}x{self.config.screen_height}"
        self._log_msg(f"Started  |  Screen: {res}  |  FOV: {self.config.fov}")
        self._poll_status()

    def _start_failed(self, err):
        self._toggle_btn.configure(state="normal", text="START")
        self._log_msg(f"Error: {err}")

    def _stop(self):
        self.engine.stop()
        self._toggle_btn.configure(
            text="START", fg_color="#2ecc71", hover_color="#27ae60",
        )
        self._status_indicator.configure(text="  IDLE  ", fg_color="#555555")
        for v in self._stat_values:
            v.configure(text="--")
        self._log_msg("Stopped")

    # ---- Status polling ----

    def _poll_status(self):
        if not self.engine.running:
            return
        self._stat_values[0].configure(text=f"{self.engine.fps:.0f}")
        self._stat_values[1].configure(text=str(self.engine.detection_count))
        self._stat_values[2].configure(text="Yes" if self.engine.aiming else "No")
        self.after(60, self._poll_status)

    def _on_status(self, fps, detections, aiming):
        pass

    # ---- Log ----

    def _log_msg(self, msg):
        self._log.configure(state="normal")
        self._log.insert("end", msg + "\n")
        self._log.see("end")
        self._log.configure(state="disabled")

    def _on_close(self):
        self.engine.stop()
        self.input_handler.titan.disconnect()
        self.destroy()
