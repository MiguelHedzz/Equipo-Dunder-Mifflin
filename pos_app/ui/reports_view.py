"""Vista de Alertas de Stock Mínimo y Exportación de Reportes CSV (RF-06, RF-07, RN-03)."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any

from pos_app.logic.report_service import ReportService


class ReportsView(ttk.Frame):
    """Muestra alertas automáticas de stock bajo y permite exportar reportes CSV (solo Admin)."""

    def __init__(self, master: tk.Misc, current_user: dict[str, Any], report_service: ReportService) -> None:
        super().__init__(master, padding=16)
        self.current_user = current_user
        self.report_service = report_service
        self._build_ui()
        self.refresh_alerts()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Alertas de Stock Mínimo y Reportes CSV", style="Header.TLabel").pack(anchor="w", pady=(0, 10))

        card = ttk.Frame(self, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)

        ttk.Label(card, text="Productos en Nivel Crítico (Existencias <= Stock Mínimo)", style="CardTitle.TLabel").pack(anchor="w")
        cols = ("codigo", "nombre", "categoria", "proveedor", "stock", "minimo")
        self.alert_tree = ttk.Treeview(card, columns=cols, show="headings", height=10)
        for cid, txt, w in [
            ("codigo", "Código", 90),
            ("nombre", "Producto", 230),
            ("categoria", "Categoría", 120),
            ("proveedor", "Proveedor", 150),
            ("stock", "Stock", 70),
            ("minimo", "Mínimo", 70),
        ]:
            self.alert_tree.heading(cid, text=txt)
            self.alert_tree.column(cid, width=w)
        self.alert_tree.pack(fill="both", expand=True, pady=10)

        if self.current_user.get("rol") == "Administrador":
            btns = ttk.Frame(card, style="Card.TFrame")
            btns.pack(fill="x", pady=(6, 0))
            ttk.Button(btns, text="Exportar Inventario CSV", style="Primary.TButton", command=lambda: self._export("inv")).pack(side="left", padx=(0, 8))
            ttk.Button(btns, text="Exportar Ventas CSV", style="Primary.TButton", command=lambda: self._export("sales")).pack(side="left", padx=(0, 8))
            ttk.Button(btns, text="Exportar Movimientos CSV", style="Primary.TButton", command=lambda: self._export("mov")).pack(side="left")

    def refresh_alerts(self) -> None:
        for row in self.alert_tree.get_children():
            self.alert_tree.delete(row)
        for a in self.report_service.get_low_stock_alerts():
            self.alert_tree.insert(
                "", "end",
                values=(a["codigo"], a["nombre"], a["categoria"], a["proveedor"], a["existencias"], a["stock_minimo"]),
            )

    def _export(self, kind: str) -> None:
        try:
            if kind == "inv":
                path = self.report_service.export_inventory_csv(self.current_user)
            elif kind == "sales":
                path = self.report_service.export_sales_csv(self.current_user)
            else:
                path = self.report_service.export_movements_csv(self.current_user)
            messagebox.showinfo("Reporte exportado", f"Archivo generado:\n{path}", parent=self)
        except PermissionError as exc:
            messagebox.showerror("Acceso denegado", str(exc), parent=self)
