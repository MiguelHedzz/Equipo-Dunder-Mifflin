"""Diálogo modal de autorización de Administrador en tiempo real (RN-02, RNF-03, RNF-05)."""

import tkinter as tk
from tkinter import ttk, messagebox

from pos_app.config import COLORS


def ask_admin_authorization(parent: tk.Misc, action_description: str) -> tuple[str, str, str] | None:
    """Solicita credenciales de Administrador y motivo en tiempo real. Retorna (user, pass, motivo) o None."""
    result: dict[str, tuple[str, str, str] | None] = {"value": None}

    dialog = tk.Toplevel(parent)
    dialog.title("Autorización de Administrador (RN-02)")
    dialog.geometry("420x310")
    dialog.resizable(False, False)
    dialog.configure(bg=COLORS["bg_card"])
    dialog.transient(parent)
    dialog.grab_set()

    frame = ttk.Frame(dialog, style="Card.TFrame", padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Autorización Requerida (RN-02)", style="CardTitle.TLabel").pack(anchor="w")
    ttk.Label(frame, text=action_description, style="Muted.TLabel", wraplength=370).pack(anchor="w", pady=(4, 12))

    ttk.Label(frame, text="Usuario Administrador:", background=COLORS["bg_card"]).pack(anchor="w")
    user_var = tk.StringVar()
    user_entry = ttk.Entry(frame, textvariable=user_var, width=40)
    user_entry.pack(fill="x", pady=(2, 8))

    ttk.Label(frame, text="Contraseña Administrador:", background=COLORS["bg_card"]).pack(anchor="w")
    pwd_var = tk.StringVar()
    ttk.Entry(frame, textvariable=pwd_var, show="*", width=40).pack(fill="x", pady=(2, 8))

    ttk.Label(frame, text="Motivo:", background=COLORS["bg_card"]).pack(anchor="w")
    reason_var = tk.StringVar()
    ttk.Entry(frame, textvariable=reason_var, width=40).pack(fill="x", pady=(2, 14))

    def on_confirm() -> None:
        if not user_var.get().strip() or not pwd_var.get() or not reason_var.get().strip():
            messagebox.showwarning("Campos requeridos", "Complete usuario, contraseña y motivo.", parent=dialog)
            return
        result["value"] = (user_var.get().strip(), pwd_var.get(), reason_var.get().strip())
        dialog.destroy()

    btns = ttk.Frame(frame, style="Card.TFrame")
    btns.pack(fill="x")
    ttk.Button(btns, text="Cancelar", command=dialog.destroy).pack(side="right", padx=(8, 0))
    ttk.Button(btns, text="Autorizar", style="Accent.TButton", command=on_confirm).pack(side="right")

    user_entry.focus_set()
    dialog.wait_window()
    return result["value"]
