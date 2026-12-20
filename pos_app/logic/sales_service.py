"""C-03: Servicio de Ventas, Validación de Existencias y Autorizaciones (RF-05, RN-01, RN-02)."""

from datetime import datetime
from typing import Any

from pos_app.data.database import DatabaseManager
from pos_app.logic.auth_service import AuthService


class SalesService:
    """Gestiona el carrito, validación estricta de stock, descuentos y cancelaciones autorizadas."""

    def __init__(self, db: DatabaseManager, auth_service: AuthService) -> None:
        self.db = db
        self.auth_service = auth_service

    def calculate_totals(self, items: list[dict[str, Any]], discount_pct: float = 0.0) -> dict[str, float]:
        """Calcula subtotal, monto de descuento y total."""
        if discount_pct < 0 or discount_pct > 100:
            raise ValueError("El porcentaje de descuento debe estar entre 0 y 100.")
        subtotal = round(sum(float(i["precio"]) * int(i["cantidad"]) for i in items), 2)
        descuento_monto = round(subtotal * (discount_pct / 100.0), 2)
        total = round(subtotal - descuento_monto, 2)
        return {
            "subtotal": subtotal,
            "descuento_porcentaje": round(float(discount_pct), 2),
            "descuento_monto": descuento_monto,
            "total": total,
        }

    def process_sale(
        self,
        current_user: dict[str, Any],
        cart_items: list[dict[str, Any]],
        discount_pct: float = 0.0,
        admin_username: str | None = None,
        admin_password: str | None = None,
        discount_reason: str = "",
    ) -> dict[str, Any]:
        """Procesa una venta descontando existencias en tiempo real (RF-05, RN-01, RN-02)."""
        if not cart_items:
            raise ValueError("El carrito de venta está vacío.")
        if discount_pct < 0 or discount_pct > 100:
            raise ValueError("El descuento debe estar entre 0% y 100%.")

        autorizado_por_id = None
        if discount_pct > 0:
            if not admin_username or not admin_password:
                raise PermissionError(
                    "RN-02: Todo descuento requiere autorización explícita en tiempo real de un Administrador."
                )
            admin = self.auth_service.authorize_admin(admin_username, admin_password)
            autorizado_por_id = admin["id"]

        with self.db.get_connection() as conn:
            validated_items: list[dict[str, Any]] = []
            for item in cart_items:
                pid = int(item["producto_id"])
                qty = int(item["cantidad"])
                if qty <= 0:
                    raise ValueError("La cantidad de cada artículo debe ser mayor que cero.")

                row = conn.execute(
                    "SELECT id, codigo, nombre, precio, existencias, stock_minimo FROM productos WHERE id = ? AND activo = 1",
                    (pid,),
                ).fetchone()
                if not row:
                    raise ValueError(f"Producto ID {pid} no encontrado o inactivo.")

                # RN-01: Validación estricta de existencias
                if qty > int(row["existencias"]):
                    raise ValueError(
                        f"RN-01: Existencias insuficientes para '{row['nombre']}'. "
                        f"Disponible: {row['existencias']}, solicitado: {qty}."
                    )

                validated_items.append(
                    {
                        "producto_id": row["id"],
                        "codigo": row["codigo"],
                        "nombre": row["nombre"],
                        "cantidad": qty,
                        "precio": float(row["precio"]),
                        "subtotal": round(float(row["precio"]) * qty, 2),
                        "stock_anterior": int(row["existencias"]),
                        "stock_minimo": int(row["stock_minimo"]),
                    }
                )

            totals = self.calculate_totals(validated_items, discount_pct)
            folio = f"DM-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')[:20]}"

            cur = conn.execute(
                """
                INSERT INTO ventas
                (folio, usuario_id, subtotal, descuento_porcentaje, descuento_monto, total, estado, autorizado_por_id, motivo_autorizacion)
                VALUES (?, ?, ?, ?, ?, ?, 'COMPLETADA', ?, ?)
                """,
                (
                    folio,
                    current_user["id"],
                    totals["subtotal"],
                    totals["descuento_porcentaje"],
                    totals["descuento_monto"],
                    totals["total"],
                    autorizado_por_id,
                    discount_reason.strip(),
                ),
            )
            venta_id = int(cur.lastrowid)
            low_stock_alerts: list[dict[str, Any]] = []

            for vi in validated_items:
                conn.execute(
                    """
                    INSERT INTO detalle_ventas (venta_id, producto_id, cantidad, precio_unitario, subtotal)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (venta_id, vi["producto_id"], vi["cantidad"], vi["precio"], vi["subtotal"]),
                )
                stock_nuevo = vi["stock_anterior"] - vi["cantidad"]
                conn.execute("UPDATE productos SET existencias = ? WHERE id = ?", (stock_nuevo, vi["producto_id"]))
                conn.execute(
                    """
                    INSERT INTO movimientos_inventario
                    (producto_id, tipo, cantidad, stock_anterior, stock_nuevo, motivo, usuario_id, autorizado_por_id)
                    VALUES (?, 'VENTA', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        vi["producto_id"],
                        vi["cantidad"],
                        vi["stock_anterior"],
                        stock_nuevo,
                        f"Venta folio {folio}",
                        current_user["id"],
                        autorizado_por_id,
                    ),
                )
                if stock_nuevo <= vi["stock_minimo"]:
                    low_stock_alerts.append(
                        {
                            "codigo": vi["codigo"],
                            "nombre": vi["nombre"],
                            "existencias": stock_nuevo,
                            "stock_minimo": vi["stock_minimo"],
                        }
                    )

            fecha = conn.execute("SELECT fecha FROM ventas WHERE id = ?", (venta_id,)).fetchone()["fecha"]

        return {
            "id": venta_id,
            "folio": folio,
            "fecha": fecha,
            "vendedor": current_user["nombre_completo"],
            "items": validated_items,
            **totals,
            "estado": "COMPLETADA",
            "alertas_stock_bajo": low_stock_alerts,
        }

    def cancel_sale(
        self,
        current_user: dict[str, Any],
        venta_id: int,
        admin_username: str,
        admin_password: str,
        motivo: str,
    ) -> dict[str, Any]:
        """Cancela una venta con autorización obligatoria de Administrador y devuelve stock (RF-05, RN-02)."""
        if not motivo or not motivo.strip():
            raise ValueError("Debe especificar el motivo de cancelación.")
        admin = self.auth_service.authorize_admin(admin_username, admin_password)

        with self.db.get_connection() as conn:
            venta = conn.execute("SELECT id, folio, estado FROM ventas WHERE id = ?", (venta_id,)).fetchone()
            if not venta:
                raise ValueError("Venta no encontrada.")
            if venta["estado"] == "CANCELADA":
                raise ValueError("La venta ya fue cancelada previamente.")

            detalles = conn.execute(
                "SELECT producto_id, cantidad FROM detalle_ventas WHERE venta_id = ?", (venta_id,)
            ).fetchall()

            for det in detalles:
                prod = conn.execute(
                    "SELECT existencias FROM productos WHERE id = ?", (det["producto_id"],)
                ).fetchone()
                stock_ant = int(prod["existencias"])
                stock_nuevo = stock_ant + int(det["cantidad"])
                conn.execute("UPDATE productos SET existencias = ? WHERE id = ?", (stock_nuevo, det["producto_id"]))
                conn.execute(
                    """
                    INSERT INTO movimientos_inventario
                    (producto_id, tipo, cantidad, stock_anterior, stock_nuevo, motivo, usuario_id, autorizado_por_id)
                    VALUES (?, 'CANCELACION', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        det["producto_id"],
                        int(det["cantidad"]),
                        stock_ant,
                        stock_nuevo,
                        f"Cancelación {venta['folio']}: {motivo.strip()}",
                        current_user["id"],
                        admin["id"],
                    ),
                )

            conn.execute(
                """
                UPDATE ventas
                SET estado = 'CANCELADA', autorizado_por_id = ?, motivo_autorizacion = ?
                WHERE id = ?
                """,
                (admin["id"], motivo.strip(), venta_id),
            )

        return {"id": venta_id, "folio": venta["folio"], "estado": "CANCELADA", "autorizado_por": admin["username"]}

    def list_sales(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT v.id, v.folio, v.fecha, u.nombre_completo AS vendedor,
                       v.subtotal, v.descuento_porcentaje, v.descuento_monto, v.total,
                       v.estado, COALESCE(a.username, '-') AS autorizado_por
                FROM ventas v
                JOIN usuarios u ON v.usuario_id = u.id
                LEFT JOIN usuarios a ON v.autorizado_por_id = a.id
                ORDER BY v.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_sale_detail(self, venta_id: int) -> dict[str, Any]:
        with self.db.get_connection() as conn:
            v = conn.execute(
                """
                SELECT v.*, u.nombre_completo AS vendedor
                FROM ventas v
                JOIN usuarios u ON v.usuario_id = u.id
                WHERE v.id = ?
                """,
                (venta_id,),
            ).fetchone()
            if not v:
                raise ValueError("Venta no encontrada.")
            items = conn.execute(
                """
                SELECT d.producto_id, p.codigo, p.nombre, d.cantidad, d.precio_unitario AS precio, d.subtotal
                FROM detalle_ventas d
                JOIN productos p ON d.producto_id = p.id
                WHERE d.venta_id = ?
                """,
                (venta_id,),
            ).fetchall()
        data = dict(v)
        data["items"] = [dict(i) for i in items]
        return data
