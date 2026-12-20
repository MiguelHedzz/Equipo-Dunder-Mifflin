"""Punto de entrada del Sistema de Punto de Venta — Papelería Dunder Mifflin."""

import tkinter as tk

from pos_app.config import APP_TITLE
from pos_app.data.database import DatabaseManager
from pos_app.logic.auth_service import AuthService
from pos_app.logic.backup_service import BackupService
from pos_app.logic.inventory_service import InventoryService
from pos_app.logic.receipt_service import ReceiptService
from pos_app.logic.report_service import ReportService
from pos_app.logic.sales_service import SalesService
from pos_app.ui.login_view import LoginView
from pos_app.ui.main_window import MainWindow
from pos_app.ui.styles import apply_modern_theme


class DunderMifflinApp:
    """Controlador raíz de la aplicación de escritorio en arquitectura de 3 capas."""

    def __init__(self) -> None:
        self.db = DatabaseManager()
        self.db.seed_demo_data()

        self.auth_service = AuthService(self.db)
        self.inventory_service = InventoryService(self.db, self.auth_service)
        self.sales_service = SalesService(self.db, self.auth_service)
        self.receipt_service = ReceiptService()
        self.report_service = ReportService(self.db)
        self.backup_service = BackupService(self.db)

        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry("1160x700")
        self.root.minsize(980, 620)
        apply_modern_theme(self.root)

        self.active_frame: tk.Widget | None = None
        self.show_login()

    def _replace_frame(self, frame: tk.Widget) -> None:
        if self.active_frame is not None:
            self.active_frame.destroy()
        self.active_frame = frame
        self.active_frame.pack(fill="both", expand=True)

    def show_login(self) -> None:
        self._replace_frame(LoginView(self.root, self.auth_service, self.show_main))

    def show_main(self, user: dict) -> None:
        self._replace_frame(
            MainWindow(
                self.root,
                user,
                self.auth_service,
                self.inventory_service,
                self.sales_service,
                self.receipt_service,
                self.report_service,
                self.backup_service,
                on_logout=self.show_login,
            )
        )

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    DunderMifflinApp().run()
