"""Ventana principal con navegación por rol y banner de alertas de stock mínimo."""

import tkinter as tk
from tkinter import ttk
from typing import Any

from pos_app.config import COLORS, STORE_NAME
from pos_app.logic.auth_service import AuthService
from pos_app.logic.backup_service import BackupService
from pos_app.logic.inventory_service import InventoryService
from pos_app.logic.receipt_service import ReceiptService
from pos_app.logic.report_service import ReportService
from pos_app.logic.sales_service import SalesService
from pos_app.ui.backup_view import BackupView
from pos_app.ui.inventory_view import InventoryView
from pos_app.ui.pos_view import PosView
from pos_app.ui.reports_view import ReportsView
from pos_app.ui.users_view import UsersView


class MainWindow(ttk.Frame):
    """Contenedor principal del sistema tras autenticación exitosa."""

    def __init__(
        self,
        master: tk.Misc,
        current_user: dict[str, Any],
        auth_service: AuthService,
        inventory_service: InventoryService,
        sales_service: SalesService,
        receipt_service: ReceiptService,
        report_service: ReportService,
        backup_service: BackupService,
        on_logout,
    ) -> None:
        super().__init__(master)
        self.current_user = current_user
        self.auth_service = auth_service
        self.inventory_service = inventory_service
        self.sales_service = sales_service
        self.receipt_service = receipt_service
        self.report_service = report_service
        self.backup_service = backup_service
        self.on_logout = on_logout
        self.current_view: ttk.Frame | None = None
        self._build_ui()
        self._update_alert_banner()
        self._show_pos()

    def _build_ui(self) -> None:
        sidebar = ttk.Frame(self, style="Sidebar.TFrame", width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text=STORE_NAME,
            font=("Segoe UI", 13, "bold"),
            bg=COLORS["primary_dark"],
            fg="white",
            pady=16,
        ).pack(fill="x")

        tk.Label(
            sidebar,
            text=f"{self.current_user['nombre_completo']}\nRol: {self.current_user['rol']}",
            font=("Segoe UI", 9),
            bg=COLORS["primary"],
            fg="white",
            pady=10,
            padx=10,
            justify="left",
        ).pack(fill="x", padx=10, pady=(0, 14))

        ttk.Button(sidebar, text="Punto de Venta", style="Nav.TButton", command=self._show_pos).pack(fill="x", pady=2)
        ttk.Button(sidebar, text="Inventario y Catálogos", style="Nav.TButton", command=self._show_inventory).pack(fill="x", pady=2)
        ttk.Button(sidebar, text="Alertas y Reportes CSV", style="Nav.TButton", command=self._show_reports).pack(fill="x", pady=2)

        if self.current_user["rol"] == "Administrador":
            ttk.Button(sidebar, text="Usuarios y Roles", style="Nav.TButton", command=self._show_users).pack(fill="x", pady=2)
            ttk.Button(sidebar, text="Respaldos (.db)", style="Nav.TButton", command=self._show_backups).pack(fill="x", pady=2)

        ttk.Button(sidebar, text="Cerrar Sesión", style="Danger.TButton", command=self.on_logout).pack(side="bottom", fill="x", padx=12, pady=16)

        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True)

        self.alert_banner = tk.Label(
            right,
            text="",
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["warning_bg"],
            fg=COLORS["warning"],
            anchor="w",
            padx=14,
            pady=6,
        )

        self.content = ttk.Frame(right)
        self.content.pack(fill="both", expand=True)

    def _update_alert_banner(self) -> None:
        alerts = self.report_service.get_low_stock_alerts()
        if alerts:
            self.alert_banner.configure(
                text=f"ALERTA DE INVENTARIO (RF-06): {len(alerts)} producto(s) en nivel de stock mínimo o crítico."
            )
            self.alert_banner.pack(fill="x", before=self.content)
        else:
            self.alert_banner.pack_forget()

    def _switch_view(self, view: ttk.Frame) -> None:
        if self.current_view is not None:
            self.current_view.destroy()
        self.current_view = view
        self.current_view.pack(fill="both", expand=True)

    def _show_pos(self) -> None:
        self._switch_view(
            PosView(
                self.content,
                self.current_user,
                self.inventory_service,
                self.sales_service,
                self.receipt_service,
                on_data_changed=self._update_alert_banner,
            )
        )

    def _show_inventory(self) -> None:
        self._switch_view(
            InventoryView(
                self.content,
                self.current_user,
                self.inventory_service,
                on_data_changed=self._update_alert_banner,
            )
        )

    def _show_reports(self) -> None:
        self._switch_view(ReportsView(self.content, self.current_user, self.report_service))

    def _show_users(self) -> None:
        self._switch_view(UsersView(self.content, self.current_user, self.auth_service))

    def _show_backups(self) -> None:
        self._switch_view(
            BackupView(
                self.content,
                self.current_user,
                self.backup_service,
                on_restored=self._update_alert_banner,
            )
        )
