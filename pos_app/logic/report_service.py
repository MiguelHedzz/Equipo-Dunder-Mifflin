"""C-05: Servicio de Alertas de Stock Mínimo y Reportes CSV (RF-06, RF-07, RN-03)."""

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

from pos_app.config import REPORTS_DIR
from pos_app.data.database import DatabaseManager
from pos_app.logic.security import require_admin


class ReportService:
    """Detecta alertas automáticas de stock mínimo y exporta reportes operativos en CSV."""

    def __init__(self, db: DatabaseManager, reports_dir: Path = REPORTS_DIR) -> None:
        self.db = db
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def get_low_stock_alerts(self) -> list[dict[str, Any]]:
        """Retorna productos cuya existencia es menor o igual al stock mínimo (RF-06)."""
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT p.id, p.codigo, p.nombre, c.nombre AS categoria,
                       pr.nombre AS proveedor, p.existencias, p.stock_minimo,
                       (p.stock_minimo - p.existencias) AS deficit
                FROM productos p
                JOIN categorias c ON p.categoria_id = c.id
                JOIN proveedores pr ON p.proveedor_id = pr.id
                WHERE p.activo = 1 AND p.existencias <= p.stock_minimo
                ORDER BY p.existencias ASC, p.nombre ASC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def export_inventory_csv(self, current_user: dict[str, Any], out_path: Path | None = None) -> Path:
        """Exporta el inventario actual en formato CSV (RF-07, RN-03)."""
        require_admin(current_user)
        target = Path(out_path) if out_path else self.reports_dir / f"inventario_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT p.codigo, p.nombre, c.nombre AS categoria, pr.nombre AS proveedor,
                       p.precio, p.stock_minimo, p.existencias,
                       CASE WHEN p.existencias <= p.stock_minimo THEN 'ALERTA' ELSE 'NORMAL' END AS estado_stock
                FROM productos p
                JOIN categorias c ON p.categoria_id = c.id
                JOIN proveedores pr ON p.proveedor_id = pr.id
                ORDER BY p.codigo ASC
                """
            ).fetchall()

        headers = ["codigo", "nombre", "categoria", "proveedor", "precio", "stock_minimo", "existencias", "estado_stock"]
        self._write_csv(target, headers, [dict(r) for r in rows])
        return target

    def export_sales_csv(self, current_user: dict[str, Any], out_path: Path | None = None) -> Path:
        """Exporta las ventas realizadas en formato CSV (RF-07, RN-03)."""
        require_admin(current_user)
        target = Path(out_path) if out_path else self.reports_dir / f"ventas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT v.folio, v.fecha, u.nombre_completo AS vendedor,
                       v.subtotal, v.descuento_porcentaje, v.descuento_monto, v.total,
                       v.estado, COALESCE(a.username, '') AS autorizado_por
                FROM ventas v
                JOIN usuarios u ON v.usuario_id = u.id
                LEFT JOIN usuarios a ON v.autorizado_por_id = a.id
                ORDER BY v.id DESC
                """
            ).fetchall()

        headers = [
            "folio",
            "fecha",
            "vendedor",
            "subtotal",
            "descuento_porcentaje",
            "descuento_monto",
            "total",
            "estado",
            "autorizado_por",
        ]
        self._write_csv(target, headers, [dict(r) for r in rows])
        return target

    def export_movements_csv(self, current_user: dict[str, Any], out_path: Path | None = None) -> Path:
        """Exporta el historial de movimientos de inventario en formato CSV (RF-07, RN-03)."""
        require_admin(current_user)
        target = Path(out_path) if out_path else self.reports_dir / f"movimientos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT m.fecha, p.codigo, p.nombre AS producto, m.tipo,
                       m.cantidad, m.stock_anterior, m.stock_nuevo, m.motivo,
                       u.username AS usuario, COALESCE(a.username, '') AS autorizado_por
                FROM movimientos_inventario m
                JOIN productos p ON m.producto_id = p.id
                JOIN usuarios u ON m.usuario_id = u.id
                LEFT JOIN usuarios a ON m.autorizado_por_id = a.id
                ORDER BY m.id DESC
                """
            ).fetchall()

        headers = [
            "fecha",
            "codigo",
            "producto",
            "tipo",
            "cantidad",
            "stock_anterior",
            "stock_nuevo",
            "motivo",
            "usuario",
            "autorizado_por",
        ]
        self._write_csv(target, headers, [dict(r) for r in rows])
        return target

    @staticmethod
    def _write_csv(path: Path, headers: list[str], rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)
