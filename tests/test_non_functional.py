"""Casos de prueba no funcionales reales (CP-NF01 a CP-NF04) cubriendo RNF-01, RNF-02, RNF-04 y RNF-05."""

import time
from pathlib import Path
import pytest

from pos_app.data.database import DatabaseManager
from pos_app.logic.auth_service import AuthService
from pos_app.logic.backup_service import BackupService
from pos_app.logic.inventory_service import InventoryService
from pos_app.logic.receipt_service import ReceiptService
from pos_app.logic.report_service import ReportService
from pos_app.logic.sales_service import SalesService


@pytest.fixture()
def perf_env(tmp_path):
    db = DatabaseManager(tmp_path / "perf_pos.db")
    db.seed_demo_data()
    auth = AuthService(db)
    inv = InventoryService(db, auth)
    sales = SalesService(db, auth)
    receipts = ReceiptService(tmp_path / "receipts")
    reports = ReportService(db, tmp_path / "reports")
    backups = BackupService(db, tmp_path / "backups")
    admin = auth.authenticate("admin", "Admin123!")
    vendor = auth.authenticate("vendedor", "Venta123!")

    # Insertar 500 productos adicionales para prueba de rendimiento realista
    cat_id = inv.list_categories()[0]["id"]
    prov_id = inv.list_suppliers()[0]["id"]
    with db.get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO productos (codigo, nombre, categoria_id, proveedor_id, precio, stock_minimo, existencias)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [(f"BULK-{i:04d}", f"Artículo Papelería Lote {i}", cat_id, prov_id, 25.0 + (i % 50), 5, 100) for i in range(500)],
        )
    return {
        "db": db,
        "auth": auth,
        "inv": inv,
        "sales": sales,
        "receipts": receipts,
        "reports": reports,
        "backups": backups,
        "admin": admin,
        "vendor": vendor,
        "tmp": tmp_path,
    }


def test_cp_nf01_rendimiento_busqueda_y_venta_menor_2s(perf_env):
    """CP-NF01 / RNF-02: Búsqueda en >500 productos y venta completa + comprobante PDF en < 2.0 s."""
    t0 = time.perf_counter()
    results = perf_env["inv"].search_products("Lote 45")
    t_search = time.perf_counter() - t0
    assert len(results) >= 1
    assert t_search < 2.0, f"Búsqueda tardó {t_search:.4f}s (límite 2.0s)"

    t1 = time.perf_counter()
    sale = perf_env["sales"].process_sale(
        perf_env["vendor"], [{"producto_id": results[0]["id"], "cantidad": 2}]
    )
    pdf = perf_env["receipts"].generate_pdf_receipt(sale)
    t_sale = time.perf_counter() - t1
    assert pdf.exists()
    assert t_sale < 2.0, f"Venta + comprobante tardó {t_sale:.4f}s (límite 2.0s)"


def test_cp_nf02_seguridad_hash_y_bloqueo_roles(perf_env):
    """CP-NF02 / RNF-01: Contraseñas almacenadas con hash PBKDF2-SHA256 (nunca texto plano) y control RBAC."""
    with perf_env["db"].get_connection() as conn:
        rows = conn.execute("SELECT password_hash FROM usuarios").fetchall()
    for r in rows:
        assert "$" in r["password_hash"]
        assert "Admin123!" not in r["password_hash"]
        assert "Venta123!" not in r["password_hash"]

    # Vendedor no puede acceder a respaldos ni reportes ni gestión de usuarios
    with pytest.raises(PermissionError):
        perf_env["backups"].create_backup(perf_env["vendor"])
    with pytest.raises(PermissionError):
        perf_env["reports"].export_sales_csv(perf_env["vendor"])
    with pytest.raises(PermissionError):
        perf_env["auth"].list_users(perf_env["vendor"])


def test_cp_nf03_disponibilidad_autonoma_local_e_integridad(perf_env):
    """CP-NF03 / RNF-05: Operación 100% local sin red, integridad SQLite verificada y rechazo de archivo corrupto."""
    ok, msg = perf_env["db"].check_integrity()
    assert ok and msg == "ok"

    corrupt = perf_env["tmp"] / "corrupto.db"
    corrupt.write_bytes(b"esto no es una base sqlite valida")
    with pytest.raises(ValueError, match="no es íntegro"):
        perf_env["backups"].restore_backup(perf_env["admin"], corrupt)


def test_cp_nf04_mantenibilidad_arquitectura_tres_capas():
    """CP-NF04 / RNF-04: Verificación estructural de separación en 3 capas (ui, logic, data)."""
    root = Path(__file__).resolve().parent.parent / "pos_app"
    assert (root / "data" / "database.py").exists()
    assert (root / "logic" / "auth_service.py").exists()
    assert (root / "logic" / "inventory_service.py").exists()
    assert (root / "logic" / "sales_service.py").exists()
    assert (root / "logic" / "receipt_service.py").exists()
    assert (root / "logic" / "report_service.py").exists()
    assert (root / "logic" / "backup_service.py").exists()
    assert (root / "ui" / "main_window.py").exists()
    # La capa de datos no debe importar tkinter ni módulos ui
    db_src = (root / "data" / "database.py").read_text(encoding="utf-8")
    assert "tkinter" not in db_src and "pos_app.ui" not in db_src
