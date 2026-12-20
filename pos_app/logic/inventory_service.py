"""C-02: Servicio de Inventario, Catálogos y Movimientos (RF-01, RF-02, RF-03, RF-04, RN-02, RN-03)."""

import sqlite3
from typing import Any

from pos_app.data.database import DatabaseManager
from pos_app.logic.auth_service import AuthService
from pos_app.logic.security import require_admin


class InventoryService:
    """Administra productos, categorías, proveedores y movimientos de entrada/salida/ajuste."""

    def __init__(self, db: DatabaseManager, auth_service: AuthService) -> None:
        self.db = db
        self.auth_service = auth_service

    # --- Categorías (RF-03) ---
    def list_categories(self) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT id, nombre, descripcion FROM categorias ORDER BY nombre ASC").fetchall()
        return [dict(r) for r in rows]

    def create_category(self, current_user: dict[str, Any], nombre: str, descripcion: str = "") -> int:
        require_admin(current_user)
        nombre = (nombre or "").strip()
        if not nombre:
            raise ValueError("El nombre de la categoría es obligatorio.")
        try:
            with self.db.get_connection() as conn:
                cur = conn.execute(
                    "INSERT INTO categorias (nombre, descripcion) VALUES (?, ?)",
                    (nombre, (descripcion or "").strip()),
                )
                return int(cur.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"La categoría '{nombre}' ya existe.") from exc

    def update_category(self, current_user: dict[str, Any], category_id: int, nombre: str, descripcion: str = "") -> None:
        require_admin(current_user)
        nombre = (nombre or "").strip()
        if not nombre:
            raise ValueError("El nombre de la categoría es obligatorio.")
        try:
            with self.db.get_connection() as conn:
                conn.execute(
                    "UPDATE categorias SET nombre = ?, descripcion = ? WHERE id = ?",
                    (nombre, (descripcion or "").strip(), category_id),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Ya existe otra categoría con el nombre '{nombre}'.") from exc

    def delete_category(self, current_user: dict[str, Any], category_id: int) -> None:
        require_admin(current_user)
        try:
            with self.db.get_connection() as conn:
                conn.execute("DELETE FROM categorias WHERE id = ?", (category_id,))
        except sqlite3.IntegrityError as exc:
            raise ValueError("No se puede eliminar la categoría porque tiene productos asociados.") from exc

    # --- Proveedores (RF-03) ---
    def list_suppliers(self) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                "SELECT id, nombre, telefono, correo, direccion FROM proveedores ORDER BY nombre ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def create_supplier(
        self,
        current_user: dict[str, Any],
        nombre: str,
        telefono: str = "",
        correo: str = "",
        direccion: str = "",
    ) -> int:
        require_admin(current_user)
        nombre = (nombre or "").strip()
        if not nombre:
            raise ValueError("El nombre del proveedor es obligatorio.")
        try:
            with self.db.get_connection() as conn:
                cur = conn.execute(
                    "INSERT INTO proveedores (nombre, telefono, correo, direccion) VALUES (?, ?, ?, ?)",
                    (nombre, telefono.strip(), correo.strip(), direccion.strip()),
                )
                return int(cur.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"El proveedor '{nombre}' ya existe.") from exc

    def update_supplier(
        self,
        current_user: dict[str, Any],
        supplier_id: int,
        nombre: str,
        telefono: str = "",
        correo: str = "",
        direccion: str = "",
    ) -> None:
        require_admin(current_user)
        nombre = (nombre or "").strip()
        if not nombre:
            raise ValueError("El nombre del proveedor es obligatorio.")
        try:
            with self.db.get_connection() as conn:
                conn.execute(
                    "UPDATE proveedores SET nombre = ?, telefono = ?, correo = ?, direccion = ? WHERE id = ?",
                    (nombre, telefono.strip(), correo.strip(), direccion.strip(), supplier_id),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Ya existe otro proveedor con el nombre '{nombre}'.") from exc

    def delete_supplier(self, current_user: dict[str, Any], supplier_id: int) -> None:
        require_admin(current_user)
        try:
            with self.db.get_connection() as conn:
                conn.execute("DELETE FROM proveedores WHERE id = ?", (supplier_id,))
        except sqlite3.IntegrityError as exc:
            raise ValueError("No se puede eliminar el proveedor porque tiene productos asociados.") from exc

    # --- Productos (RF-01, RF-02) ---
    def create_product(
        self,
        current_user: dict[str, Any],
        codigo: str,
        nombre: str,
        categoria_id: int,
        proveedor_id: int,
        precio: float,
        stock_minimo: int,
        existencias: int,
    ) -> int:
        """Registra un nuevo producto con código único (RF-01, RN-03)."""
        require_admin(current_user)
        codigo = (codigo or "").strip().upper()
        nombre = (nombre or "").strip()
        if not codigo or not nombre:
            raise ValueError("El código único y el nombre del producto son obligatorios.")
        if precio < 0:
            raise ValueError("El precio no puede ser negativo.")
        if stock_minimo < 0 or existencias < 0:
            raise ValueError("El stock mínimo y las existencias iniciales deben ser >= 0.")

        try:
            with self.db.get_connection() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO productos (codigo, nombre, categoria_id, proveedor_id, precio, stock_minimo, existencias)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (codigo, nombre, categoria_id, proveedor_id, float(precio), int(stock_minimo), int(existencias)),
                )
                product_id = int(cur.lastrowid)
                if existencias > 0:
                    conn.execute(
                        """
                        INSERT INTO movimientos_inventario
                        (producto_id, tipo, cantidad, stock_anterior, stock_nuevo, motivo, usuario_id)
                        VALUES (?, 'ENTRADA', ?, 0, ?, 'Inventario inicial', ?)
                        """,
                        (product_id, int(existencias), int(existencias), current_user["id"]),
                    )
                return product_id
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"El código de producto '{codigo}' ya existe o la categoría/proveedor es inválida.") from exc

    def update_product(
        self,
        current_user: dict[str, Any],
        product_id: int,
        codigo: str,
        nombre: str,
        categoria_id: int,
        proveedor_id: int,
        precio: float,
        stock_minimo: int,
    ) -> None:
        """Actualiza datos de catálogo y stock mínimo (RF-01, RN-03)."""
        require_admin(current_user)
        codigo = (codigo or "").strip().upper()
        nombre = (nombre or "").strip()
        if not codigo or not nombre:
            raise ValueError("El código único y el nombre del producto son obligatorios.")
        if precio < 0 or stock_minimo < 0:
            raise ValueError("El precio y stock mínimo deben ser >= 0.")
        try:
            with self.db.get_connection() as conn:
                conn.execute(
                    """
                    UPDATE productos
                    SET codigo = ?, nombre = ?, categoria_id = ?, proveedor_id = ?, precio = ?, stock_minimo = ?
                    WHERE id = ?
                    """,
                    (codigo, nombre, categoria_id, proveedor_id, float(precio), int(stock_minimo), product_id),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"El código '{codigo}' ya pertenece a otro producto.") from exc

    def search_products(self, query: str = "", only_active: bool = True) -> list[dict[str, Any]]:
        """Consulta y busca productos por nombre o código único (RF-02)."""
        q = f"%{(query or '').strip()}%"
        sql = """
            SELECT p.id, p.codigo, p.nombre, p.categoria_id, c.nombre AS categoria,
                   p.proveedor_id, pr.nombre AS proveedor, p.precio, p.stock_minimo,
                   p.existencias, p.activo
            FROM productos p
            JOIN categorias c ON p.categoria_id = c.id
            JOIN proveedores pr ON p.proveedor_id = pr.id
            WHERE (p.codigo LIKE ? OR p.nombre LIKE ?)
        """
        params: list[Any] = [q, q]
        if only_active:
            sql += " AND p.activo = 1"
        sql += " ORDER BY p.nombre ASC"
        with self.db.get_connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_product_by_code(self, codigo: str) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT p.id, p.codigo, p.nombre, p.categoria_id, c.nombre AS categoria,
                       p.proveedor_id, pr.nombre AS proveedor, p.precio, p.stock_minimo,
                       p.existencias, p.activo
                FROM productos p
                JOIN categorias c ON p.categoria_id = c.id
                JOIN proveedores pr ON p.proveedor_id = pr.id
                WHERE UPPER(p.codigo) = UPPER(?)
                """,
                ((codigo or "").strip(),),
            ).fetchone()
        return dict(row) if row else None

    # --- Movimientos de Inventario (RF-04, RN-02) ---
    def register_movement(
        self,
        current_user: dict[str, Any],
        product_id: int,
        tipo: str,
        cantidad: int,
        motivo: str,
        admin_username: str | None = None,
        admin_password: str | None = None,
    ) -> dict[str, Any]:
        """Registra entrada, salida o ajuste manual actualizando existencias (RF-04, RN-02)."""
        tipo = (tipo or "").strip().upper()
        if tipo not in ("ENTRADA", "SALIDA", "AJUSTE"):
            raise ValueError("El tipo de movimiento debe ser ENTRADA, SALIDA o AJUSTE.")
        if not motivo or not motivo.strip():
            raise ValueError("Debe indicar un motivo para el movimiento.")

        autorizado_por_id = None
        if tipo == "AJUSTE":
            if current_user.get("rol") == "Administrador" and current_user.get("activo"):
                autorizado_por_id = current_user["id"]
            else:
                if not admin_username or not admin_password:
                    raise PermissionError(
                        "RN-02: Todo ajuste manual de inventario requiere autorización de un Administrador."
                    )
                admin = self.auth_service.authorize_admin(admin_username, admin_password)
                autorizado_por_id = admin["id"]

        with self.db.get_connection() as conn:
            prod = conn.execute(
                "SELECT id, codigo, nombre, existencias, stock_minimo FROM productos WHERE id = ?",
                (product_id,),
            ).fetchone()
            if not prod:
                raise ValueError("Producto no encontrado.")

            stock_anterior = int(prod["existencias"])
            if tipo == "ENTRADA":
                if cantidad <= 0:
                    raise ValueError("La cantidad de entrada debe ser mayor que cero.")
                stock_nuevo = stock_anterior + cantidad
            elif tipo == "SALIDA":
                if cantidad <= 0:
                    raise ValueError("La cantidad de salida debe ser mayor que cero.")
                if cantidad > stock_anterior:
                    raise ValueError(
                        f"Existencias insuficientes para salida. Disponible: {stock_anterior}, solicitado: {cantidad}."
                    )
                stock_nuevo = stock_anterior - cantidad
            else:  # AJUSTE: cantidad representa el nuevo stock objetivo
                if cantidad < 0:
                    raise ValueError("El stock ajustado no puede ser negativo.")
                stock_nuevo = cantidad

            conn.execute("UPDATE productos SET existencias = ? WHERE id = ?", (stock_nuevo, product_id))
            conn.execute(
                """
                INSERT INTO movimientos_inventario
                (producto_id, tipo, cantidad, stock_anterior, stock_nuevo, motivo, usuario_id, autorizado_por_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    product_id,
                    tipo,
                    abs(stock_nuevo - stock_anterior),
                    stock_anterior,
                    stock_nuevo,
                    motivo.strip(),
                    current_user["id"],
                    autorizado_por_id,
                ),
            )

        return {
            "producto_id": product_id,
            "codigo": prod["codigo"],
            "nombre": prod["nombre"],
            "stock_anterior": stock_anterior,
            "stock_nuevo": stock_nuevo,
            "alerta_stock_bajo": stock_nuevo <= int(prod["stock_minimo"]),
        }

    def list_movements(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT m.id, m.fecha, p.codigo, p.nombre AS producto, m.tipo,
                       m.cantidad, m.stock_anterior, m.stock_nuevo, m.motivo,
                       u.username AS usuario,
                       COALESCE(a.username, '-') AS autorizado_por
                FROM movimientos_inventario m
                JOIN productos p ON m.producto_id = p.id
                JOIN usuarios u ON m.usuario_id = u.id
                LEFT JOIN usuarios a ON m.autorizado_por_id = a.id
                ORDER BY m.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
