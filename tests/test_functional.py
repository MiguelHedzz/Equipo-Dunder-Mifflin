"""Casos de prueba funcionales reales (CP-F01 a CP-F12) cubriendo RF-01 a RF-11 y RN-01 a RN-03."""

import csv
import pytest

from pos_app.data.database import DatabaseManager
from pos_app.logic.auth_service import AuthService
from pos_app.logic.backup_service import BackupService
from pos_app.logic.inventory_service import InventoryService
from pos_app.logic.receipt_service import ReceiptService
from pos_app.logic.report_service import ReportService
from pos_app.logic.sales_service import SalesService


@pytest.fixture()
def env(tmp_path):
    db = DatabaseManager(tmp_path / "test_pos.db")
    db.seed_demo_data()
    auth = AuthService(db)
    inv = InventoryService(db, auth)
    sales = SalesService(db, auth)
    receipts = ReceiptService(tmp_path / "receipts")
    reports = ReportService(db, tmp_path / "reports")
    backups = BackupService(db, tmp_path / "backups")
    admin = auth.authenticate("admin", "Admin123!")
    vendor = auth.authenticate("vendedor", "Venta123!")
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


def test_cp_f01_autenticacion_y_bloqueo_inactivo(env):
    """CP-F01 / RF-08, RNF-01: Login válido y rechazo de contraseña errónea o cuenta inactiva."""
    assert env["admin"]["rol"] == "Administrador"
    assert env["vendor"]["rol"] == "Vendedor"
    with pytest.raises(PermissionError):
        env["auth"].authenticate("admin", "WrongPass!")
    with pytest.raises(PermissionError):
        env["auth"].authenticate("inactivo", "Inactivo123!")


def test_cp_f02_gestion_usuarios_y_restriccion_rol(env):
    """CP-F02 / RF-09, RN-03: Admin crea y desactiva usuario; Vendedor es bloqueado."""
    uid = env["auth"].create_user(env["admin"], "cajero2", "Pam Beesly", "Pam12345!", "Vendedor", True)
    assert uid > 0
    env["auth"].update_user_role_and_status(env["admin"], uid, "Vendedor", False)
    with pytest.raises(PermissionError):
        env["auth"].authenticate("cajero2", "Pam12345!")
    with pytest.raises(PermissionError):
        env["auth"].create_user(env["vendor"], "intruso", "Intruso", "123456", "Administrador", True)


def test_cp_f03_registro_producto_codigo_unico(env):
    """CP-F03 / RF-01: Alta de producto con código único y rechazo de duplicado."""
    cat_id = env["inv"].list_categories()[0]["id"]
    prov_id = env["inv"].list_suppliers()[0]["id"]
    pid = env["inv"].create_product(env["admin"], "TST-001", "Tijeras Escolares", cat_id, prov_id, 29.5, 5, 20)
    assert pid > 0
    with pytest.raises(ValueError):
        env["inv"].create_product(env["admin"], "TST-001", "Duplicado", cat_id, prov_id, 10.0, 2, 5)


def test_cp_f04_busqueda_productos(env):
    """CP-F04 / RF-02: Búsqueda por código exacto y por coincidencia de nombre."""
    by_code = env["inv"].search_products("PAP-001")
    assert len(by_code) == 1 and by_code[0]["codigo"] == "PAP-001"
    by_name = env["inv"].search_products("Cuaderno")
    assert any("Cuaderno" in p["nombre"] for p in by_name)


def test_cp_f05_crud_categorias_y_proveedores(env):
    """CP-F05 / RF-03: Altas, consultas, modificaciones y bajas de categorías y proveedores."""
    cid = env["inv"].create_category(env["admin"], "Arte y Dibujo", "Pinturas y pinceles")
    env["inv"].update_category(env["admin"], cid, "Arte", "Material artístico")
    assert any(c["nombre"] == "Arte" for c in env["inv"].list_categories())
    env["inv"].delete_category(env["admin"], cid)

    sid = env["inv"].create_supplier(env["admin"], "ArteMex SA", "667-555-9999")
    env["inv"].update_supplier(env["admin"], sid, "ArteMex Distribuidora", "667-555-8888")
    assert any(s["nombre"] == "ArteMex Distribuidora" for s in env["inv"].list_suppliers())
    env["inv"].delete_supplier(env["admin"], sid)


def test_cp_f06_entradas_salidas_y_ajuste_autorizado(env):
    """CP-F06 / RF-04, RN-02: Entradas, salidas y ajuste manual con autorización de Admin."""
    prod = env["inv"].get_product_by_code("PAP-001")
    initial = prod["existencias"]
    r1 = env["inv"].register_movement(env["vendor"], prod["id"], "ENTRADA", 10, "Compra proveedor")
    assert r1["stock_nuevo"] == initial + 10
    r2 = env["inv"].register_movement(env["vendor"], prod["id"], "SALIDA", 5, "Merma registrada")
    assert r2["stock_nuevo"] == initial + 5
    # Ajuste por vendedor sin autorización Admin debe fallar (RN-02)
    with pytest.raises(PermissionError):
        env["inv"].register_movement(env["vendor"], prod["id"], "AJUSTE", 25, "Conteo físico")
    # Con autorización de Admin en tiempo real debe aprobar
    r3 = env["inv"].register_movement(
        env["vendor"], prod["id"], "AJUSTE", 25, "Conteo físico verificado", "admin", "Admin123!"
    )
    assert r3["stock_nuevo"] == 25


def test_cp_f07_venta_descuento_stock_y_bloqueo_sobreventa(env):
    """CP-F07 / RF-05, RN-01: Venta descuenta stock en tiempo real y bloquea sobreventa."""
    prod = env["inv"].get_product_by_code("CUA-001")
    stock_before = prod["existencias"]
    sale = env["sales"].process_sale(env["vendor"], [{"producto_id": prod["id"], "cantidad": 3}])
    assert sale["total"] == pytest.approx(prod["precio"] * 3)
    assert env["inv"].get_product_by_code("CUA-001")["existencias"] == stock_before - 3
    # Intento de vender más que el stock disponible (RN-01)
    with pytest.raises(ValueError, match="RN-01"):
        env["sales"].process_sale(env["vendor"], [{"producto_id": prod["id"], "cantidad": 9999}])


def test_cp_f08_descuento_y_cancelacion_autorizados(env):
    """CP-F08 / RF-05, RN-02: Descuento y cancelación exigen autorización en tiempo real de Admin."""
    prod = env["inv"].get_product_by_code("OFI-001")
    stock_before = prod["existencias"]
    # Sin autorización -> denegado
    with pytest.raises(PermissionError):
        env["sales"].process_sale(env["vendor"], [{"producto_id": prod["id"], "cantidad": 2}], discount_pct=10)
    # Con autorización de Admin -> aprobado
    sale = env["sales"].process_sale(
        env["vendor"],
        [{"producto_id": prod["id"], "cantidad": 2}],
        discount_pct=10,
        admin_username="admin",
        admin_password="Admin123!",
        discount_reason="Cliente frecuente",
    )
    assert sale["descuento_porcentaje"] == 10.0
    assert sale["total"] == pytest.approx(round(prod["precio"] * 2 * 0.9, 2))
    # Cancelación autorizada devuelve stock
    cancel = env["sales"].cancel_sale(env["vendor"], sale["id"], "admin", "Admin123!", "Devolución inmediata")
    assert cancel["estado"] == "CANCELADA"
    assert env["inv"].get_product_by_code("OFI-001")["existencias"] == stock_before


def test_cp_f09_comprobante_pdf_y_txt(env):
    """CP-F09 / RF-11: Generación de comprobante PDF y TXT con detalle completo."""
    prod = env["inv"].get_product_by_code("ESC-001")
    sale = env["sales"].process_sale(env["vendor"], [{"producto_id": prod["id"], "cantidad": 2}])
    pdf_path = env["receipts"].generate_pdf_receipt(sale)
    txt_path = env["receipts"].generate_text_receipt(sale)
    assert pdf_path.exists() and pdf_path.stat().st_size > 500
    assert txt_path.exists() and sale["folio"] in txt_path.read_text(encoding="utf-8")


def test_cp_f10_alertas_stock_minimo(env):
    """CP-F10 / RF-06: Generación automática de alertas cuando existencias <= stock_minimo."""
    alerts = env["reports"].get_low_stock_alerts()
    codes = {a["codigo"] for a in alerts}
    assert {"PAP-002", "ESC-002", "OFI-002"}.issubset(codes)


def test_cp_f11_exportacion_reportes_csv(env):
    """CP-F11 / RF-07, RN-03: Exportación CSV de inventario, ventas y movimientos solo para Admin."""
    with pytest.raises(PermissionError):
        env["reports"].export_inventory_csv(env["vendor"])
    inv_csv = env["reports"].export_inventory_csv(env["admin"])
    sales_csv = env["reports"].export_sales_csv(env["admin"])
    mov_csv = env["reports"].export_movements_csv(env["admin"])
    for path in (inv_csv, sales_csv, mov_csv):
        assert path.exists()
        with path.open(encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
            assert len(rows) >= 1


def test_cp_f12_respaldo_integridad_y_restauracion(env):
    """CP-F12 / RF-10, RN-03: Respaldo con sqlite3.backup(), PRAGMA integrity_check y restauración con preventivo."""
    bkp = env["backups"].create_backup(env["admin"], notas="Respaldo de prueba")
    assert bkp["integridad"] == "ok"

    # Modificar inventario después del respaldo
    prod = env["inv"].get_product_by_code("PAP-001")
    stock_original = prod["existencias"]
    env["inv"].register_movement(env["admin"], prod["id"], "SALIDA", 15, "Prueba previa a restaurar")
    assert env["inv"].get_product_by_code("PAP-001")["existencias"] == stock_original - 15

    # Restaurar y comprobar recuperación + respaldo preventivo + bitácora
    res = env["backups"].restore_backup(env["admin"], bkp["archivo"])
    assert res["integridad"] == "ok"
    assert env["inv"].get_product_by_code("PAP-001")["existencias"] == stock_original
    log = env["backups"].list_backup_log(env["admin"])
    acciones = {entry["accion"] for entry in log}
    assert {"RESPALDO", "RESPALDO_PREVENTIVO", "RESTAURACION"}.issubset(acciones)
