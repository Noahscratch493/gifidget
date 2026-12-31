import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageSequence
import configparser
import os
import uuid
import sys
import shutil
from pathlib import Path

# ============================================================
# GIFIDGET
# ============================================================

APP_NAME = "Gifidget"

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

CONFIG_DIR = (
    Path(os.environ["APPDATA"]) / APP_NAME
)

CONFIG_DIR.mkdir(parents=True, exist_ok=True)

TRANSPARENT = "#ff00ff"
MIN_SIZE = 32

widgets = {}
root = tk.Tk()
root.withdraw()


# ============================================================
# THEME
# ============================================================

BG = "#20232b"
PANEL = "#292d37"
INPUT = "#353a46"
TEXT = "#f1f3f8"
MUTED = "#a5adbd"
ACCENT = "#729cff"
ACCENT_DARK = "#527ddc"
BORDER = "#414754"


def setup_theme():
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", font=("Segoe UI", 10), background=BG, foreground=TEXT)

    style.configure("TFrame", background=BG)

    style.configure("Panel.TFrame", background=PANEL)

    style.configure("TLabel", background=BG, foreground=TEXT)

    style.configure("Muted.TLabel", background=BG, foreground=MUTED)

    style.configure(
        "Title.TLabel", font=("Segoe UI", 17, "bold"), background=BG, foreground=TEXT
    )

    style.configure(
        "Section.TLabel",
        font=("Segoe UI", 10, "bold"),
        background=BG,
        foreground=ACCENT,
    )

    style.configure(
        "TEntry",
        fieldbackground=INPUT,
        foreground=TEXT,
        insertcolor=TEXT,
        bordercolor=BORDER,
        padding=7,
    )

    style.configure(
        "TButton", background=INPUT, foreground=TEXT, borderwidth=0, padding=(12, 8)
    )

    style.map("TButton", background=[("active", BORDER), ("pressed", ACCENT_DARK)])

    style.configure(
        "Accent.TButton",
        background=ACCENT_DARK,
        foreground="white",
        padding=(15, 9),
        font=("Segoe UI", 10, "bold"),
    )

    style.map(
        "Accent.TButton", background=[("active", ACCENT), ("pressed", ACCENT_DARK)]
    )

    style.configure("TCheckbutton", background=BG, foreground=TEXT)

    style.map(
        "TCheckbutton", background=[("active", BG)], foreground=[("active", TEXT)]
    )

    style.configure("TRadiobutton", background=BG, foreground=TEXT)

    style.configure("TSeparator", background=BORDER)


setup_theme()


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULTS = {
    "gif_path": "anim.gif",
    "path_mode": "relative",
    "width": "300",
    "height": "300",
    "pos_x": "200",
    "pos_y": "200",
    "always_on_top": "true",
    "window_controls": "false",
    "lock_aspect": "true",
}


def config_path(widget_id):
    return CONFIG_DIR / widget_id / "config.txt"


def read_config(widget_id):
    config = configparser.ConfigParser()
    path = config_path(widget_id)

    if path.exists():
        config.read(path, encoding="utf-8")

    if not config.has_section("Settings"):
        config.add_section("Settings")

    for key, value in DEFAULTS.items():
        if not config.has_option("Settings", key):
            config.set("Settings", key, value)

    return config


def write_config(widget_id, config):
    path = config_path(widget_id)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        config.write(file)


def get_gif_path(config):
    settings = config["Settings"]
    path = Path(settings["gif_path"])

    if settings["path_mode"] == "relative":
        return BASE_DIR / path

    return path


def create_config(gif_path):
    widget_id = "widget_" + uuid.uuid4().hex[:10]

    gif_path = Path(gif_path).resolve()

    try:
        stored_path = str(gif_path.relative_to(BASE_DIR))
        mode = "relative"
    except ValueError:
        stored_path = str(gif_path)
        mode = "absolute"

    try:
        gif = Image.open(gif_path)
        width, height = gif.size
    except Exception:
        width, height = 300, 300

    config = configparser.ConfigParser()
    config.add_section("Settings")

    values = {
        "gif_path": stored_path,
        "path_mode": mode,
        "width": str(width),
        "height": str(height),
        "pos_x": "200",
        "pos_y": "200",
        "always_on_top": "true",
        "window_controls": "false",
        "lock_aspect": "true",
    }

    for key, value in values.items():
        config.set("Settings", key, value)

    write_config(widget_id, config)

    return widget_id, config


# ============================================================
# CUSTOM CONTEXT MENU
# ============================================================


class ContextMenu:

    def __init__(self, parent):
        self.menu = tk.Menu(
            parent,
            tearoff=False,
            bg=PANEL,
            fg=TEXT,
            activebackground=ACCENT_DARK,
            activeforeground="white",
            disabledforeground=MUTED,
            bd=1,
            relief="solid",
            borderwidth=1,
            font=("Segoe UI", 10),
        )

    def add(self, label, command):
        self.menu.add_command(
            label=label,
            command=lambda: self.run_command(command)
        )

    def run_command(self, command):
        self.menu.unpost()
        command()

    def separator(self):
        self.menu.add_separator()

    def show(self, event):
        try:
            self.menu.tk_popup(
                event.x_root,
                event.y_root
            )
        finally:
            self.menu.grab_release()

# ============================================================
# APPLICATION
# ============================================================


def exit_app():
    for widget in list(widgets.values()):
        widget.close(save=True, force=True)

    root.destroy()


# ============================================================
# GIFIDGET WINDOW
# ============================================================


class Gifidget:

    def __init__(self, widget_id, config):

        self.widget_id = widget_id
        self.config = config
        self.settings = config["Settings"]

        self.window = tk.Toplevel(root)
        self.window.title("Gifidget")

        self.window.configure(bg=TRANSPARENT)
        self.window.wm_attributes("-transparentcolor", TRANSPARENT)

        self.window.attributes("-topmost", self.settings.getboolean("always_on_top"))

        self.controls = self.settings.getboolean("window_controls")

        self.window.overrideredirect(not self.controls)

        self.frames = []
        self.photos = []
        self.durations = []
        self.original_frames = []

        self.original_width = 1
        self.original_height = 1

        self.animation_id = None
        self.current_frame = 0

        self.drag_data = None
        self.resize_data = None
        self.settings_window = None

        # GIF display
        self.label = tk.Label(self.window, bg=TRANSPARENT, bd=0, highlightthickness=0)
        self.label.pack(fill="both", expand=True)

        # Resize handle
        self.resize_handle = tk.Label(
            self.window,
            text="◢",
            bg="#303642",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            cursor="sizing",
            bd=0,
        )

        self.resize_handle.place(relx=1, rely=1, anchor="se", width=19, height=19)

        self.resize_handle.bind("<Button-1>", self.start_resize)
        self.resize_handle.bind("<B1-Motion>", self.resize)
        self.resize_handle.bind("<ButtonRelease-1>", self.end_resize)

        # Dragging
        self.label.bind("<Button-1>", self.start_drag)
        self.label.bind("<B1-Motion>", self.drag)
        self.label.bind("<ButtonRelease-1>", self.end_drag)

        # Context menu
        self.menu = ContextMenu(self.window)

        self.menu.add("＋   Add Widget", add_widget)
        self.menu.add("⚙   Settings", self.open_settings)
        self.menu.separator()
        self.menu.add("✕   Close Widget", self.close)
        self.menu.add("⏻   Exit Gifidget", exit_app)

        for target in (self.window, self.label, self.resize_handle):
            target.bind("<Button-3>", self.menu.show)

        self.window.protocol("WM_DELETE_WINDOW", self.close)

        # Initial geometry
        x = self.settings.getint("pos_x")
        y = self.settings.getint("pos_y")
        width = self.settings.getint("width")
        height = self.settings.getint("height")

        self.window.geometry(f"{width}x{height}+{x}+{y}")

        self.load_gif()

        widgets[widget_id] = self

    # ========================================================
    # GIF LOADING
    # ========================================================

    def load_gif(self):

        self.stop_animation()

        path = get_gif_path(self.config)

        if not path.is_file():
            messagebox.showerror("Gifidget", f"GIF not found:\n{path}")
            return False

        try:
            gif = Image.open(path)

            if gif.format != "GIF":
                raise ValueError("The selected file is not a GIF.")

            self.original_width = gif.width
            self.original_height = gif.height

            self.original_frames = []
            self.durations = []

            for frame in ImageSequence.Iterator(gif):

                self.original_frames.append(frame.convert("RGBA").copy())

                self.durations.append(max(20, frame.info.get("duration", 100)))

            self.render_frames()
            return True

        except Exception as error:
            messagebox.showerror("GIF Error", str(error))
            return False

    # ========================================================
    # TRANSPARENT FRAME RENDERING
    # ========================================================

    def render_frames(self):

        if not self.original_frames:
            return

        width = self.settings.getint("width")
        height = self.settings.getint("height")

        if width < 1 or height < 1:
            return

        self.stop_animation()

        self.frames = []
        self.photos = []

        for frame in self.original_frames:

            resized = frame.resize((width, height), Image.Resampling.LANCZOS)

            # Do NOT composite visible pixels over magenta.
            # Preserve their original RGB values instead.
            rgba = resized.copy()

            pixels = rgba.load()

            for y in range(height):
                for x in range(width):

                    r, g, b, a = pixels[x, y]

                    if a < 128:
                        pixels[x, y] = (255, 0, 255, 255)
                    else:
                        pixels[x, y] = (r, g, b, 255)

            self.frames.append(rgba.convert("RGB"))

        self.photos = [ImageTk.PhotoImage(frame) for frame in self.frames]

        self.current_frame = 0

        self.animate()

    # ========================================================
    # ANIMATION
    # ========================================================

    def stop_animation(self):

        if self.animation_id is not None:
            try:
                self.window.after_cancel(self.animation_id)
            except tk.TclError:
                pass

            self.animation_id = None

    def animate(self):

        if not self.photos:
            return

        self.label.configure(image=self.photos[self.current_frame])

        delay = self.durations[self.current_frame]

        self.current_frame = (self.current_frame + 1) % len(self.photos)

        self.animation_id = self.window.after(delay, self.animate)

    # ========================================================
    # SAVE SETTINGS
    # ========================================================

    def save_position(self):

        try:
            self.settings["pos_x"] = str(self.window.winfo_x())

            self.settings["pos_y"] = str(self.window.winfo_y())

            write_config(self.widget_id, self.config)

        except tk.TclError:
            pass

    # ========================================================
    # DRAGGING
    # ========================================================

    def start_drag(self, event):

        if self.controls:
            return

        self.drag_data = (
            event.x_root,
            event.y_root,
            self.window.winfo_x(),
            self.window.winfo_y(),
        )

    def drag(self, event):

        if self.controls or self.drag_data is None:
            return

        sx, sy, wx, wy = self.drag_data

        x = wx + event.x_root - sx
        y = wy + event.y_root - sy

        self.window.geometry(f"+{x}+{y}")

    def end_drag(self, event):

        if self.drag_data is not None:
            self.drag_data = None
            self.save_position()

    # ========================================================
    # RESIZING
    # ========================================================

    def start_resize(self, event):

        self.resize_data = (
            event.x_root,
            event.y_root,
            self.settings.getint("width"),
            self.settings.getint("height"),
        )

    def resize(self, event):

        if self.resize_data is None:
            return

        sx, sy, sw, sh = self.resize_data

        dx = event.x_root - sx
        dy = event.y_root - sy

        width = max(MIN_SIZE, sw + dx)
        height = max(MIN_SIZE, sh + dy)

        if self.settings.getboolean("lock_aspect"):

            ratio = self.original_width / self.original_height

            # Use whichever drag direction changed more.
            if abs(dx) / max(sw, 1) >= abs(dy) / max(sh, 1):
                height = max(MIN_SIZE, round(width / ratio))
            else:
                width = max(MIN_SIZE, round(height * ratio))

        self.settings["width"] = str(width)
        self.settings["height"] = str(height)

        x = self.window.winfo_x()
        y = self.window.winfo_y()

        self.window.geometry(f"{width}x{height}+{x}+{y}")

    def end_resize(self, event):

        if self.resize_data is None:
            return

        self.resize_data = None

        write_config(self.widget_id, self.config)

        self.render_frames()

    # ========================================================
    # SETTINGS WINDOW
    # ========================================================

    def open_settings(self):

        if self.settings_window is not None:
            try:
                if self.settings_window.winfo_exists():
                    self.settings_window.lift()
                    return
            except tk.TclError:
                pass

        window = tk.Toplevel(self.window)
        self.settings_window = window

        window.title("Gifidget | Settings")
        window.geometry("570x750")
        window.resizable(False, False)
        window.configure(bg=BG)

        window.transient(self.window)
        window.attributes("-topmost", True)

        def close_settings():
            self.settings_window = None
            window.destroy()

        window.protocol("WM_DELETE_WINDOW", close_settings)

        settings = self.settings

        # Variables
        path_var = tk.StringVar(value=settings["gif_path"])
        mode_var = tk.StringVar(value=settings["path_mode"])
        width_var = tk.StringVar(value=settings["width"])
        height_var = tk.StringVar(value=settings["height"])

        topmost_var = tk.BooleanVar(value=settings.getboolean("always_on_top"))

        controls_var = tk.BooleanVar(value=settings.getboolean("window_controls"))

        aspect_var = tk.BooleanVar(value=settings.getboolean("lock_aspect"))

        # Main container
        container = ttk.Frame(window, padding=(22, 18))
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Widget Settings", style="Title.TLabel").pack(
            anchor="w"
        )

        ttk.Label(
            container, text="Customize this GIF widget.", style="Muted.TLabel"
        ).pack(anchor="w", pady=(2, 15))

        def section(title, description=None):

            ttk.Label(container, text=title.upper(), style="Section.TLabel").pack(
                anchor="w", pady=(12, 5)
            )

            if description:
                ttk.Label(container, text=description, style="Muted.TLabel").pack(
                    anchor="w", pady=(0, 6)
                )

        # GIF section
        section("GIF source", "Choose the animation this widget displays.")

        path_frame = ttk.Frame(container)
        path_frame.pack(fill="x")

        ttk.Entry(path_frame, textvariable=path_var).pack(
            side="left", fill="x", expand=True
        )

        def browse():

            selected = filedialog.askopenfilename(
                parent=window,
                title="Choose a GIF",
                filetypes=[("GIF animations", "*.gif"), ("All files", "*.*")],
            )

            if selected:

                if mode_var.get() == "relative":
                    try:
                        selected = os.path.relpath(selected, BASE_DIR)
                    except ValueError:
                        pass

                path_var.set(selected)

        ttk.Button(path_frame, text="Browse", command=browse).pack(
            side="left", padx=(7, 0)
        )

        mode_frame = ttk.Frame(container)
        mode_frame.pack(anchor="w", pady=8)

        ttk.Radiobutton(
            mode_frame, text="Relative", variable=mode_var, value="relative"
        ).pack(side="left", padx=(0, 14))

        ttk.Radiobutton(
            mode_frame, text="Absolute", variable=mode_var, value="absolute"
        ).pack(side="left")

        ttk.Separator(container).pack(fill="x", pady=8)

        # Size section
        section("Dimensions", "Set the widget's display size in pixels.")

        dimensions = ttk.Frame(container)
        dimensions.pack(anchor="w")

        ttk.Label(dimensions, text="Width").grid(row=0, column=0, sticky="w")

        ttk.Entry(dimensions, textvariable=width_var, width=10).grid(
            row=1, column=0, padx=(0, 12), pady=5
        )

        ttk.Label(dimensions, text="Height").grid(row=0, column=1, sticky="w")

        ttk.Entry(dimensions, textvariable=height_var, width=10).grid(
            row=1, column=1, pady=5
        )

        ttk.Checkbutton(
            container, text="Lock aspect ratio to original GIF", variable=aspect_var
        ).pack(anchor="w", pady=7)

        ttk.Separator(container).pack(fill="x", pady=8)

        # Window section
        section("Window behavior", "Control how the widget behaves on your desktop.")

        ttk.Checkbutton(container, text="Always on top", variable=topmost_var).pack(
            anchor="w", pady=4
        )

        ttk.Checkbutton(
            container, text="Enable normal window controls", variable=controls_var
        ).pack(anchor="w", pady=4)

        ttk.Label(
            container,
            text="With normal controls enabled, use the title bar to move the window.",
            style="Muted.TLabel",
            wraplength=400,
        ).pack(anchor="w", pady=(4, 0))

        # Bottom buttons
        ttk.Separator(container).pack(fill="x", pady=14)

        button_frame = ttk.Frame(container)
        button_frame.pack(fill="x", side="bottom")

        def delete_widget():
            if len(widgets) <= 1:
                messagebox.showinfo(
                    "Keep One Widget",
                    "You cannot delete the last remaining widget.",
                    parent=window,
                )
                return

            confirmed = messagebox.askyesno(
                "Delete Widget?",
                "Are you sure you want to permanently delete this widget?\n\n"
                "Its saved settings will also be deleted. This cannot be undone.",
                parent=window,
                icon="warning",
            )

            if not confirmed:
                return

            try:
                widget_folder = CONFIG_DIR / self.widget_id
                if widget_folder.exists():
                    shutil.rmtree(widget_folder)
            except OSError as error:
                messagebox.showerror(
                    "Could Not Delete Widget",
                    f"The widget's saved files could not be deleted:\n{error}",
                    parent=window,
                )
                return

            # Close without saving, so the deleted configuration is not recreated.
            self.close(save=False)

        ttk.Button(
            button_frame,
            text="Delete Widget",
            command=delete_widget,
        ).pack(side="left")

        def apply():

            try:
                width = int(width_var.get())
                height = int(height_var.get())

                if width < MIN_SIZE or height < MIN_SIZE:
                    raise ValueError

            except ValueError:

                messagebox.showerror(
                    "Invalid dimensions",
                    f"Width and height must be at least {MIN_SIZE}.",
                    parent=window,
                )
                return

            new_path = path_var.get().strip()

            if not new_path:
                messagebox.showerror(
                    "Missing GIF", "Please select a GIF.", parent=window
                )
                return

            old_mode = settings["path_mode"]
            new_mode = mode_var.get()

            if old_mode != new_mode:

                if old_mode == "relative":
                    new_path = str((BASE_DIR / new_path).resolve())
                else:
                    new_path = os.path.relpath(new_path, BASE_DIR)

            full_path = (
                BASE_DIR / new_path if new_mode == "relative" else Path(new_path)
            )

            if not full_path.is_file():
                messagebox.showerror("GIF not found", str(full_path), parent=window)
                return

            try:
                test_gif = Image.open(full_path)

                if test_gif.format != "GIF":
                    raise ValueError("File is not a GIF.")

                test_gif.close()

            except Exception as error:
                messagebox.showerror("Invalid GIF", str(error), parent=window)
                return

            # Apply aspect ratio to manually entered dimensions.
            if aspect_var.get():

                with Image.open(full_path) as source:
                    ratio = source.width / source.height

                height = max(MIN_SIZE, round(width / ratio))

                height_var.set(str(height))

            settings["gif_path"] = new_path
            settings["path_mode"] = new_mode
            settings["width"] = str(width)
            settings["height"] = str(height)

            settings["always_on_top"] = str(topmost_var.get()).lower()

            settings["window_controls"] = str(controls_var.get()).lower()

            settings["lock_aspect"] = str(aspect_var.get()).lower()

            self.controls = controls_var.get()

            self.window.attributes("-topmost", topmost_var.get())

            self.window.overrideredirect(not self.controls)

            x = self.window.winfo_x()
            y = self.window.winfo_y()

            self.window.geometry(f"{width}x{height}+{x}+{y}")

            write_config(self.widget_id, self.config)

            if self.load_gif():
                close_settings()

        ttk.Button(button_frame, text="Cancel", command=close_settings).pack(
            side="right"
        )

        ttk.Button(
            button_frame, text="Save & Apply", style="Accent.TButton", command=apply
        ).pack(side="right", padx=(0, 8))

    # ========================================================
    # CLOSE
    # ========================================================

    def close(self, save=True, force=False):

        # Keep at least one widget open unless the whole application is exiting.
        if not force and self.widget_id in widgets and len(widgets) <= 1:
            messagebox.showinfo(
                "Keep One Widget",
                "You cannot close the last remaining widget. Add another widget first.",
                parent=self.window,
            )
            return

        self.stop_animation()

        if save:
            self.save_position()

        if self.settings_window is not None:
            try:
                self.settings_window.destroy()
            except tk.TclError:
                pass

        widgets.pop(self.widget_id, None)

        try:
            self.window.destroy()
        except tk.TclError:
            pass


# ============================================================
# ADD WIDGET
# ============================================================


def add_widget():

    selected = filedialog.askopenfilename(
        parent=root,
        title="Add a GIF widget",
        filetypes=[("GIF animations", "*.gif"), ("All files", "*.*")],
    )

    if not selected:
        return

    try:
        with Image.open(selected) as gif:
            if gif.format != "GIF":
                raise ValueError("Please select a GIF file.")

        widget_id, config = create_config(selected)

        Gifidget(widget_id, config)

    except Exception as error:
        messagebox.showerror("Gifidget", str(error))


# ============================================================
# STARTUP
# ============================================================


def startup():

    loaded = 0

    for folder in CONFIG_DIR.iterdir():

        if not folder.is_dir():
            continue

        widget_id = folder.name

        if not config_path(widget_id).exists():
            continue

        try:
            config = read_config(widget_id)
            Gifidget(widget_id, config)
            loaded += 1

        except Exception as error:
            print(f"Could not load {widget_id}: {error}")

    if loaded == 0:

        default_gif = BASE_DIR / "anim.gif"

        if default_gif.is_file():

            widget_id, config = create_config(default_gif)
            Gifidget(widget_id, config)

        else:
            root.after(300, add_widget)


root.after(100, startup)
root.mainloop()
