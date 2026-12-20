"""Pantalla de inicio de sesión (RF-08, RNF-01)."""

import tkinter as tk
from tkinter import ttk, messagebox

from pos_app.config import APP_VERSION, COLORS, STORE_NAME
from pos_app.logic.auth_service import AuthService


class LoginView(ttk.Frame):
    """Vista de autenticación local por usuario, contraseña y estado activo."""

    def __init__(self, master: tk.Misc, auth_service: AuthService, on_login_success) -> None:
        super().__init__(master)
        self.auth_service = auth_service
        self.on_login_success = on_login_success
        self._build_ui()

    def _build_ui(self) -> None:
        self.configure(style="TFrame")
        card = ttk.Frame(self, style="Card.TFrame", padding=32)
        card.place(relx=0.5, rely=0.5, anchor="center", width=420)

        tk.Label(
            card,
            text=STORE_NAME,
            font=("Segoe UI", 18, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["primary_dark"],
        ).pack(anchor="center")
        tk.Label(
            card,
            text=f"Sistema de Punto de Venta e Inventario v{APP_VERSION}",
            font=("Segoe UI", 9),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(anchor="center", pady=(2, 20))

        ttk.Label(card, text="Usuario", background=COLORS["bg_card"]).pack(anchor="w")
        self.username_var = tk.StringVar()
        user_entry = ttk.Entry(card, textvariable=self.username_var)
        user_entry.pack(fill="x", pady=(4, 12))

        ttk.Label(card, text="Contraseña", background=COLORS["bg_card"]).pack(anchor="w")
        self.password_var = tk.StringVar()
        pwd_entry = ttk.Entry(card, textvariable=self.password_var, show="*")
        pwd_entry.pack(fill="x", pady=(4, 18))

        ttk.Button(card, text="Iniciar Sesión", style="Primary.TButton", command=self._handle_login).pack(fill="x")

        tk.Label(
            card,
            text="Operación local autónoma sobre SQLite (RNF-05)",
            font=("Segoe UI", 8),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(anchor="center", pady=(14, 0))

        user_entry.focus_set()
        pwd_entry.bind("<Return>", lambda _e: self._handle_login())

    def _handle_login(self) -> None:
        try:
            user = self.auth_service.authenticate(self.username_var.get(), self.password_var.get())
            self.on_login_success(user)
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Acceso denegado", str(exc), parent=self)
