"""Vista de Respaldos y Recuperación Reforzados (RF-10, RN-03, Obs. Docente Avance 3)."""

import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, filedialog
from typing import Any

from pos_app.logic.backup_service import BackupService


class BackupView(ttk.Frame):
    """Creación de respaldos con sqlite3.backup(), verificación PRAGMA integrity_check y bitácora."""

    def __init__(self, master: tk.Misc, current_user: dict[str, Any], backup_service: BackupService, on_restored=None) -> None:
        super().__init__(master, padding=16)
        self.current_user = current_user
        self.backup_service = backup_service
        self.on_restored = on_restored
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Respaldos y Recuperación de Base de Datos (RF-10)", style="Header.TLabel").pack(anchor="w", pady=(0, 10))
        card = ttk.Frame(self, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)

        actions = ttk.Frame(card, style="Card.TFrame")
        actions.pack(fill="x", pady=(0, 10))
        ttk.Button(actions, text="Crear Respaldo Ahora (.db)", style="Accent.TButton", command=self._create_backup).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Restaurar desde Archivo .db", style="Danger.TButton", command=self._restore_backup).pack(side="left")

        ttk.Label(card, text="Bitácora de Respaldos y Verificación de Integridad", style="CardTitle.TLabel").pack(anchor="w", pady=(6, 4))
        cols = ("fecha", "accion", "archivo", "integridad", "usuario", "notas")
        self.log_tree = ttk.Treeview(card, columns=cols, show="headings", height=12)
        for cid, txt, w in [
            ("fecha", "Fecha", 135),
            ("accion", "Acción", 130),
            ("archivo", "Archivo", 190),
            ("integridad", "PRAGMA integrity", 105),
            ("usuario", "Usuario", 85),
            ("notas", "Notas", 190),
        ]:
            self.log_tree.heading(cid, text=txt)
            self.log_tree.column(cid, width=w)
        self.log_tree.pack(fill="both", expand=True)

    def refresh_data(self) -> None:
        for row in self.log_tree.get_children():
            self.log_tree.delete(row)
        for item in self.backup_service.list_backup_log(self.current_user):
            self.log_tree.insert(
                "", "end",
                values=(item["fecha"], item["accion"], item["archivo"], item["integridad"], item["usuario"], item["notas"]),
            )

    def _create_backup(self) -> None:
        try:
            res = self.backup_service.create_backup(self.current_user, notas="Respaldo manual desde interfaz")
            messagebox.showinfo(
                "Respaldo verificado",
                f"Archivo: {res['nombre']}\nIntegridad (PRAGMA integrity_check): {res['integridad']}",
                parent=self,
            )
            self.refresh_data()
        except Exception as exc:
            messagebox.showerror("Error en respaldo", str(exc), parent=self)

    def _restore_backup(self) -> None:
        filepath = filedialog.askopenfilename(
            title="Seleccionar archivo de respaldo .db",
            filetypes=[("SQLite Database", "*.db")],
        )
        if not filepath:
            return
        if not messagebox.askyesno(
            "Confirmar restauración",
            "Se creará automáticamente un respaldo preventivo antes de restaurar.\n¿Desea continuar?",
            parent=self,
        ):
            return
        try:
            res = self.backup_service.restore_backup(self.current_user, Path(filepath))
            messagebox.showinfo(
                "Restauración exitosa",
                f"Base restaurada con integridad: {res['integridad']}\n"
                f"Respaldo preventivo: {Path(res['respaldo_preventivo']).name}",
                parent=self,
            )
            self.refresh_data()
            if self.on_restored:
                self.on_restored()
        except Exception as exc:
            messagebox.showerror("Error al restaurar", str(exc), parent=self)
