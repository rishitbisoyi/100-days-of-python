from __future__ import annotations

import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk
from typing import Optional

from PIL import Image, ImageTk

from watermark_engine import Position, WatermarkConfig, apply_watermark

IMAGE_FILETYPES = [
    ("Image files", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"),
    ("PNG", "*.png"),
    ("JPEG", "*.jpg *.jpeg"),
    ("All files", "*.*"),
]

POSITIONS: list[Position] = [
    "bottom-right",
    "bottom-center",
    "bottom-left",
    "center",
    "top-right",
    "top-center",
    "top-left",
    "tiled",
]


class WatermarkApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Watermark Studio")
        self.geometry("1120x720")
        self.minsize(900, 600)

        self.base_image: Optional[Image.Image] = None
        self.base_image_path: Optional[str] = None
        self.logo_image: Optional[Image.Image] = None
        self._preview_photo: Optional[ImageTk.PhotoImage] = None
        self._after_id: Optional[str] = None

        self.config_state = WatermarkConfig()

        # Tk variables
        self.mode_var = tk.StringVar(value=self.config_state.mode)
        self.text_var = tk.StringVar(value=self.config_state.text)
        self.font_size_var = tk.IntVar(value=self.config_state.font_size)
        self.logo_scale_var = tk.IntVar(value=int(self.config_state.logo_scale * 100))
        self.opacity_var = tk.IntVar(value=self.config_state.opacity)
        self.rotation_var = tk.IntVar(value=self.config_state.rotation)
        self.position_var = tk.StringVar(value=self.config_state.position)
        self.margin_var = tk.IntVar(value=self.config_state.margin)
        self.status_var = tk.StringVar(value="Upload an image to get started.")

        self._build_ui()
        self._bind_events()
        self._toggle_mode_frames()

    def _build_ui(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Left control panel
        sidebar = ttk.Frame(self, padding=14, width=320)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ttk.Label(sidebar, text="Watermark Studio", font=("TkDefaultFont", 14, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        # Upload & Export buttons
        btn_row = ttk.Frame(sidebar)
        btn_row.pack(fill="x", pady=(0, 12))
        ttk.Button(btn_row, text="Upload Image", command=self._upload_image).pack(
            side="left", expand=True, fill="x", padx=(0, 4)
        )
        ttk.Button(btn_row, text="Save / Export", command=self._export_image).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        # Mode selector
        mode_frame = ttk.LabelFrame(sidebar, text="Watermark Type", padding=8)
        mode_frame.pack(fill="x", pady=(0, 10))
        ttk.Radiobutton(
            mode_frame,
            text="Text",
            value="text",
            variable=self.mode_var,
            command=self._on_mode_change,
        ).pack(side="left", expand=True)
        ttk.Radiobutton(
            mode_frame,
            text="Logo / Image",
            value="logo",
            variable=self.mode_var,
            command=self._on_mode_change,
        ).pack(side="left", expand=True)

        # Text options frame
        self.text_frame = ttk.LabelFrame(sidebar, text="Text Settings", padding=8)
        self.text_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(self.text_frame, text="Watermark Text:").pack(anchor="w")
        ttk.Entry(self.text_frame, textvariable=self.text_var).pack(fill="x", pady=(2, 8))

        color_row = ttk.Frame(self.text_frame)
        color_row.pack(fill="x", pady=(0, 8))
        ttk.Label(color_row, text="Color:").pack(side="left")
        self.color_preview = tk.Label(
            color_row, width=4, bg=self._rgb_to_hex(self.config_state.color), relief="solid"
        )
        self.color_preview.pack(side="left", padx=8)
        ttk.Button(color_row, text="Pick Color", command=self._pick_color).pack(side="right")

        self._add_slider(self.text_frame, "Font Size (px)", self.font_size_var, 12, 180)

        # Logo options frame
        self.logo_frame = ttk.LabelFrame(sidebar, text="Logo Settings", padding=8)
        self.logo_frame.pack(fill="x", pady=(0, 10))
        ttk.Button(self.logo_frame, text="Upload Logo Image", command=self._upload_logo).pack(
            fill="x", pady=(0, 8)
        )
        self.logo_label = ttk.Label(self.logo_frame, text="No logo selected", foreground="gray")
        self.logo_label.pack(anchor="w", pady=(0, 6))
        self._add_slider(self.logo_frame, "Logo Width (%)", self.logo_scale_var, 5, 80)

        # Shared placement & appearance options
        shared_frame = ttk.LabelFrame(sidebar, text="Appearance & Placement", padding=8)
        shared_frame.pack(fill="x", pady=(0, 10))

        self._add_slider(shared_frame, "Opacity (%)", self.opacity_var, 5, 100)
        self._add_slider(shared_frame, "Rotation (deg)", self.rotation_var, -180, 180)
        self._add_slider(shared_frame, "Margin (px)", self.margin_var, 0, 150)

        ttk.Label(shared_frame, text="Position:").pack(anchor="w", pady=(4, 2))
        pos_combo = ttk.Combobox(
            shared_frame,
            textvariable=self.position_var,
            values=POSITIONS,
            state="readonly",
        )
        pos_combo.pack(fill="x")
        pos_combo.bind("<<ComboboxSelected>>", lambda _e: self._schedule_preview())

        # Right preview area
        preview_container = ttk.Frame(self, padding=(0, 14, 14, 14))
        preview_container.grid(row=0, column=1, sticky="nsew")
        preview_container.rowconfigure(0, weight=1)
        preview_container.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(preview_container, bg="#1e1e1e", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda _e: self._schedule_preview())

        # Status bar
        status_bar = ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w", padding=6)
        status_bar.grid(row=1, column=0, columnspan=2, sticky="ew")

    def _add_slider(
        self, parent: ttk.Frame, label: str, variable: tk.IntVar, from_: int, to: int
    ) -> None:
        header = ttk.Frame(parent)
        header.pack(fill="x")
        ttk.Label(header, text=label).pack(side="left")
        ttk.Label(header, textvariable=variable).pack(side="right")
        scale = ttk.Scale(
            parent,
            from_=from_,
            to=to,
            orient="horizontal",
            command=lambda val, v=variable: self._on_slider(v, val),
        )
        scale.set(variable.get())
        scale.pack(fill="x", pady=(0, 6))

    def _on_slider(self, variable: tk.IntVar, raw_value: str) -> None:
        variable.set(int(float(raw_value)))
        self._schedule_preview()

    def _bind_events(self) -> None:
        self.text_var.trace_add("write", lambda *_: self._schedule_preview())

    def _on_mode_change(self) -> None:
        self._toggle_mode_frames()
        self._schedule_preview()

    def _toggle_mode_frames(self) -> None:
        if self.mode_var.get() == "logo":
            self.text_frame.pack_forget()
            self.logo_frame.pack(fill="x", pady=(0, 10))
        else:
            self.logo_frame.pack_forget()
            self.text_frame.pack(fill="x", pady=(0, 10))

    @staticmethod
    def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"

    def _pick_color(self) -> None:
        chosen = colorchooser.askcolor(color=self._rgb_to_hex(self.config_state.color))
        if chosen and chosen[0]:
            r, g, b = (int(c) for c in chosen[0])
            self.config_state.color = (r, g, b)
            self.color_preview.config(bg=self._rgb_to_hex((r, g, b)))
            self._schedule_preview()

    def _upload_image(self) -> None:
        path = filedialog.askopenfilename(title="Select an Image", filetypes=IMAGE_FILETYPES)
        if not path:
            return
        try:
            self.base_image = Image.open(path).convert("RGBA")
            self.base_image_path = path
            self.status_var.set(
                f"Loaded: {os.path.basename(path)} ({self.base_image.width}x{self.base_image.height})"
            )
            self._schedule_preview()
        except Exception as exc:
            messagebox.showerror("Error", f"Could not open image:\n{exc}")

    def _upload_logo(self) -> None:
        path = filedialog.askopenfilename(title="Select a Logo Image", filetypes=IMAGE_FILETYPES)
        if not path:
            return
        try:
            self.logo_image = Image.open(path).convert("RGBA")
            self.logo_label.config(text=os.path.basename(path), foreground="black")
            self._schedule_preview()
        except Exception as exc:
            messagebox.showerror("Error", f"Could not open logo:\n{exc}")

    def _sync_config(self) -> WatermarkConfig:
        self.config_state.mode = "logo" if self.mode_var.get() == "logo" else "text"
        self.config_state.text = self.text_var.get()
        self.config_state.font_size = self.font_size_var.get()
        self.config_state.logo_scale = self.logo_scale_var.get() / 100.0
        self.config_state.opacity = self.opacity_var.get()
        self.config_state.rotation = self.rotation_var.get()
        self.config_state.position = self.position_var.get()  # type: ignore[assignment]
        self.config_state.margin = self.margin_var.get()
        return self.config_state

    def _schedule_preview(self) -> None:
        if self._after_id is not None:
            self.after_cancel(self._after_id)
        self._after_id = self.after(40, self._render_preview)

    def _render_preview(self) -> None:
        self._after_id = None
        if self.base_image is None:
            return

        cw = max(1, self.canvas.winfo_width())
        ch = max(1, self.canvas.winfo_height())

        # Create a scaled-down copy for fast interactive preview
        scale = min(cw / self.base_image.width, ch / self.base_image.height, 1.0)
        preview_w = max(1, int(self.base_image.width * scale))
        preview_h = max(1, int(self.base_image.height * scale))
        preview_base = self.base_image.resize((preview_w, preview_h), Image.Resampling.LANCZOS)

        cfg = self._sync_config()
        scaled_cfg = WatermarkConfig(
            mode=cfg.mode,
            text=cfg.text,
            font_size=max(8, int(cfg.font_size * scale)),
            color=cfg.color,
            logo_scale=cfg.logo_scale,
            opacity=cfg.opacity,
            rotation=cfg.rotation,
            position=cfg.position,
            margin=max(0, int(cfg.margin * scale)),
        )

        result = apply_watermark(preview_base, scaled_cfg, self.logo_image)
        self._preview_photo = ImageTk.PhotoImage(result)

        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, image=self._preview_photo, anchor="center")

    def _export_image(self) -> None:
        if self.base_image is None:
            messagebox.showwarning("No Image", "Please upload an image first.")
            return

        default_name = "watermarked.png"
        if self.base_image_path:
            stem, _ = os.path.splitext(os.path.basename(self.base_image_path))
            default_name = f"{stem}_watermarked.png"

        save_path = filedialog.asksaveasfilename(
            title="Save Watermarked Image",
            initialfile=default_name,
            defaultextension=".png",
            filetypes=[
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("WebP", "*.webp"),
            ],
        )
        if not save_path:
            return

        try:
            cfg = self._sync_config()
            output = apply_watermark(self.base_image, cfg, self.logo_image)
            ext = os.path.splitext(save_path)[1].lower()
            if ext in (".jpg", ".jpeg"):
                output.convert("RGB").save(save_path, quality=95)
            else:
                output.save(save_path)
            self.status_var.set(f"Saved: {save_path}")
            messagebox.showinfo("Success", f"Watermarked image saved to:\n{save_path}")
        except Exception as exc:
            messagebox.showerror("Export Error", f"Failed to save image:\n{exc}")


if __name__ == "__main__":
    app = WatermarkApp()
    app.mainloop()
