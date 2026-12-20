"""Vista de Gestión de Usuarios (RF-09, RN-03 — solo Administrador activo)."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any

from pos_app.config import COLORS, ROLES
from pos_app.logic.auth_service import AuthService


class UsersView(ttk.Frame):
    """Administración de cuentas, roles y estado activo/inactivo."""

    def __init__(self, master: tk.Misc, current_user: dict[str, Any], auth_service: AuthService) -> None:
        super().__init__(master, padding=16)
        self.current_user = current_user
        self.auth_service = auth_service
        self._build_ui()
        self.refresh_users()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Gestión de Usuarios y Roles (RF-09)", style="Header.TLabel").pack(anchor="w", pady=(0, 10))
        card = ttk.Frame(self, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)

        cols = ("id", "username", "nombre", "rol", "activo")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=9)
        for cid, txt, w in [("id", "ID", 45), ("username", "Usuario", 120), ("nombre", "Nombre completo", 220), ("rol", "Rol", 120), ("activo", "Estado", 90)]:
            self.tree.heading(cid, text=txt)
            self.tree.column(cid, width=w)
        self.tree.pack(fill="both", expand=True, pady=(0, 10))

        form = ttk.Frame(card, style="Card.TFrame")
        form.pack(fill="x")
        self.u_user = tk.StringVar()
        self.u_name = tk.StringVar()
        self.u_pwd = tk.StringVar()
        self.u_rol = tk.StringVar(value="Vendedor")

        ttk.Label(form, text="Usuario:", background=COLORS["bg_card"]).grid(row=0, column=0, padx=4, sticky="e")
        ttk.Entry(form, textvariable=self.u_user, width=14).grid(row=0, column=1, padx=4)
        ttk.Label(form, text="Nombre:", background=COLORS["bg_card"]).grid(row=0, column=2, padx=4, sticky="e")
        ttk.Entry(form, textvariable=self.u_name, width=22).grid(row=0, column=3, padx=4)
        ttk.Label(form, text="Contraseña:", background=COLORS["bg_card"]).grid(row=0, column=4, padx=4, sticky="e")
        ttk.Entry(form, textvariable=self.u_pwd, show="*", width=14).grid(row=0, column=5, padx=4)
        ttk.Combobox(form, textvariable=self.u_rol, values=ROLES, state="readonly", width=13).grid(row=0, column=6, padx=4)
        ttk.Button(form, text="Crear Usuario", style="Accent.TButton", command=self._create_user).grid(row=0, column=7, padx=6)

        ttk.Button(card, text="Activar / Desactivar Seleccionado", style="Primary.TButton", command=self._toggle_active).pack(anchor="e", pady=(10, 0))

    def refresh_users(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._users = self.auth_service.list_users(self.current_user)
        for u in self._users:
            self.tree.insert("", "end", iid=str(u["id"]), values=(u["id"], u["username"], u["nombre_completo"], u["rol"], "Activo" if u["activo"] else "Inactivo"))

    def _create_user(self) -> None:
        try:
            self.auth_service.create_user(self.current_user, self.u_user.get(), self.u_name.get(), self.u_pwd.get(), self.u_rol.get(), True)
            self.u_user.set("")
            self.u_name.set("")
            self.u_pwd.set("")
            self.refresh_users()
            messagebox.showinfo("Usuario creado", "Cuenta registrada correctamente.", parent=self)
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    def _toggle_active(self) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        uid = int(sel[0])
        user = next(u for u in self._users if u["id"] == uid)
        try:
            self.auth_service.update_user_role_and_status(self.current_user, uid, user["rol"], not bool(user["activo"]))
            self.refresh_users()
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)
