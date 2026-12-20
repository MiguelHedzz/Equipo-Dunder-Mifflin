"""Vista Punto de Venta: venta estándar en <= 3 pasos (RF-02, RF-05, RF-11, RNF-03, RN-01, RN-02)."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any

from pos_app.config import COLORS
from pos_app.logic.inventory_service import InventoryService
from pos_app.logic.receipt_service import ReceiptService
from pos_app.logic.sales_service import SalesService
from pos_app.ui.dialogs import ask_admin_authorization


class PosView(ttk.Frame):
    """Interfaz ágil de mostrador: 1) Buscar/agregar, 2) Revisar carrito, 3) Cobrar y emitir comprobante."""

    def __init__(
        self,
        master: tk.Misc,
        current_user: dict[str, Any],
        inventory_service: InventoryService,
        sales_service: SalesService,
        receipt_service: ReceiptService,
        on_data_changed=None,
    ) -> None:
        super().__init__(master, padding=16)
        self.current_user = current_user
        self.inventory_service = inventory_service
        self.sales_service = sales_service
        self.receipt_service = receipt_service
        self.on_data_changed = on_data_changed
        self.cart: dict[int, dict[str, Any]] = {}
        self._build_ui()
        self.refresh_products()
        self.refresh_recent_sales()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Punto de Venta (Mostrador)", style="Header.TLabel").pack(anchor="w", pady=(0, 10))

        paned = ttk.Panedwindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True)

        # Panel izquierdo: Búsqueda rápida de productos (Paso 1)
        left = ttk.Frame(paned, style="Card.TFrame", padding=12)
        paned.add(left, weight=3)

        ttk.Label(left, text="1. Buscar Producto (Nombre o Código)", style="CardTitle.TLabel").pack(anchor="w")
        search_row = ttk.Frame(left, style="Card.TFrame")
        search_row.pack(fill="x", pady=(8, 8))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_row, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        search_entry.bind("<KeyRelease>", lambda _e: self.refresh_products())
        ttk.Button(search_row, text="Buscar", style="Primary.TButton", command=self.refresh_products).pack(side="left")

        cols = ("codigo", "nombre", "precio", "stock")
        self.prod_tree = ttk.Treeview(left, columns=cols, show="headings", height=12)
        for cid, text, w in [("codigo", "Código", 90), ("nombre", "Producto", 230), ("precio", "Precio", 80), ("stock", "Stock", 65)]:
            self.prod_tree.heading(cid, text=text)
            self.prod_tree.column(cid, width=w, anchor="w" if cid in ("codigo", "nombre") else "e")
        self.prod_tree.pack(fill="both", expand=True)
        self.prod_tree.bind("<Double-1>", lambda _e: self._add_selected_to_cart())

        add_bar = ttk.Frame(left, style="Card.TFrame")
        add_bar.pack(fill="x", pady=(8, 0))
        ttk.Label(add_bar, text="Cantidad:", background=COLORS["bg_card"]).pack(side="left")
        self.qty_var = tk.StringVar(value="1")
        ttk.Entry(add_bar, textvariable=self.qty_var, width=6).pack(side="left", padx=(6, 12))
        ttk.Button(add_bar, text="+ Agregar al Carrito", style="Primary.TButton", command=self._add_selected_to_cart).pack(side="left")

        # Panel derecho: Carrito y Cobro (Pasos 2 y 3)
        right = ttk.Frame(paned, style="Card.TFrame", padding=12)
        paned.add(right, weight=2)

        ttk.Label(right, text="2. Carrito de Venta", style="CardTitle.TLabel").pack(anchor="w")
        cart_cols = ("nombre", "cant", "precio", "subtotal")
        self.cart_tree = ttk.Treeview(right, columns=cart_cols, show="headings", height=8)
        for cid, text, w in [("nombre", "Artículo", 170), ("cant", "Cant", 50), ("precio", "P.Unit", 75), ("subtotal", "Importe", 80)]:
            self.cart_tree.heading(cid, text=text)
            self.cart_tree.column(cid, width=w, anchor="w" if cid == "nombre" else "e")
        self.cart_tree.pack(fill="both", expand=True, pady=(8, 6))

        cart_actions = ttk.Frame(right, style="Card.TFrame")
        cart_actions.pack(fill="x", pady=(0, 8))
        ttk.Button(cart_actions, text="Quitar seleccionado", command=self._remove_selected_from_cart).pack(side="left")
        ttk.Button(cart_actions, text="Vaciar", command=self._clear_cart).pack(side="left", padx=(6, 0))

        disc_row = ttk.Frame(right, style="Card.TFrame")
        disc_row.pack(fill="x", pady=(4, 8))
        ttk.Label(disc_row, text="Descuento % (requiere Admin RN-02):", background=COLORS["bg_card"]).pack(side="left")
        self.discount_var = tk.StringVar(value="0")
        disc_entry = ttk.Entry(disc_row, textvariable=self.discount_var, width=6)
        disc_entry.pack(side="right")
        disc_entry.bind("<KeyRelease>", lambda _e: self._update_totals_label())

        self.totals_label = tk.Label(
            right,
            text="Subtotal: $0.00  |  Desc.: $0.00  |  TOTAL: $0.00",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["primary_light"],
            fg=COLORS["primary_dark"],
            pady=10,
        )
        self.totals_label.pack(fill="x", pady=(0, 10))

        ttk.Button(
            right,
            text="3. Confirmar Venta y Emitir Comprobante PDF",
            style="Accent.TButton",
            command=self._checkout,
        ).pack(fill="x")

        # Ventas recientes + cancelación con autorización Admin
        ttk.Label(right, text="Ventas Recientes (Cancelación con RN-02)", style="Muted.TLabel").pack(anchor="w", pady=(12, 4))
        self.sales_tree = ttk.Treeview(right, columns=("folio", "total", "estado"), show="headings", height=4)
        for cid, text, w in [("folio", "Folio", 160), ("total", "Total", 80), ("estado", "Estado", 95)]:
            self.sales_tree.heading(cid, text=text)
            self.sales_tree.column(cid, width=w)
        self.sales_tree.pack(fill="x")
        ttk.Button(right, text="Cancelar Venta Seleccionada (Admin)", style="Danger.TButton", command=self._cancel_selected_sale).pack(anchor="e", pady=(6, 0))

    def refresh_products(self) -> None:
        for row in self.prod_tree.get_children():
            self.prod_tree.delete(row)
        for p in self.inventory_service.search_products(self.search_var.get()):
            self.prod_tree.insert(
                "",
                "end",
                iid=str(p["id"]),
                values=(p["codigo"], p["nombre"], f"${p['precio']:.2f}", p["existencias"]),
            )

    def refresh_recent_sales(self) -> None:
        for row in self.sales_tree.get_children():
            self.sales_tree.delete(row)
        for s in self.sales_service.list_sales(limit=15):
            self.sales_tree.insert("", "end", iid=str(s["id"]), values=(s["folio"], f"${s['total']:.2f}", s["estado"]))

    def _add_selected_to_cart(self) -> None:
        sel = self.prod_tree.selection()
        if not sel:
            return
        pid = int(sel[0])
        try:
            qty = int(self.qty_var.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Cantidad inválida", "Ingrese una cantidad entera mayor a cero.", parent=self)
            return

        prods = {p["id"]: p for p in self.inventory_service.search_products("")}
        prod = prods.get(pid)
        if not prod:
            return
        new_qty = self.cart.get(pid, {}).get("cantidad", 0) + qty
        if new_qty > prod["existencias"]:
            messagebox.showerror(
                "Stock insuficiente (RN-01)",
                f"Disponible: {prod['existencias']}, solicitado en carrito: {new_qty}.",
                parent=self,
            )
            return

        self.cart[pid] = {
            "producto_id": pid,
            "codigo": prod["codigo"],
            "nombre": prod["nombre"],
            "precio": prod["precio"],
            "cantidad": new_qty,
        }
        self._render_cart()

    def _remove_selected_from_cart(self) -> None:
        for sel in self.cart_tree.selection():
            self.cart.pop(int(sel), None)
        self._render_cart()

    def _clear_cart(self) -> None:
        self.cart.clear()
        self.discount_var.set("0")
        self._render_cart()

    def _render_cart(self) -> None:
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)
        for pid, item in self.cart.items():
            sub = item["precio"] * item["cantidad"]
            self.cart_tree.insert(
                "",
                "end",
                iid=str(pid),
                values=(item["nombre"], item["cantidad"], f"${item['precio']:.2f}", f"${sub:.2f}"),
            )
        self._update_totals_label()

    def _update_totals_label(self) -> None:
        try:
            disc = float(self.discount_var.get() or 0)
            totals = self.sales_service.calculate_totals(list(self.cart.values()), disc)
            self.totals_label.configure(
                text=f"Subtotal: ${totals['subtotal']:.2f}  |  Desc.: -${totals['descuento_monto']:.2f}  |  TOTAL: ${totals['total']:.2f}"
            )
        except ValueError:
            self.totals_label.configure(text="Descuento inválido (use un valor de 0 a 100)")

    def _checkout(self) -> None:
        if not self.cart:
            messagebox.showwarning("Carrito vacío", "Agregue al menos un producto antes de cobrar.", parent=self)
            return
        try:
            disc = float(self.discount_var.get() or 0)
        except ValueError:
            messagebox.showerror("Error", "Descuento inválido.", parent=self)
            return

        admin_user = admin_pwd = reason = ""
        if disc > 0:
            auth = ask_admin_authorization(self, f"Autorizar descuento del {disc:.1f}% en la venta actual.")
            if not auth:
                return
            admin_user, admin_pwd, reason = auth

        try:
            sale = self.sales_service.process_sale(
                current_user=self.current_user,
                cart_items=list(self.cart.values()),
                discount_pct=disc,
                admin_username=admin_user or None,
                admin_password=admin_pwd or None,
                discount_reason=reason,
            )
            pdf_path = self.receipt_service.generate_pdf_receipt(sale)
            txt_path = self.receipt_service.generate_text_receipt(sale)
            alert_msg = ""
            if sale["alertas_stock_bajo"]:
                nombres = ", ".join(f"{a['nombre']} ({a['existencias']})" for a in sale["alertas_stock_bajo"])
                alert_msg = f"\n\nALERTA DE STOCK BAJO (RF-06): {nombres}"
            messagebox.showinfo(
                "Venta registrada",
                f"Folio: {sale['folio']}\nTotal cobrado: ${sale['total']:.2f}\n\n"
                f"Comprobante PDF: {pdf_path.name}\nComprobante TXT: {txt_path.name}{alert_msg}",
                parent=self,
            )
            self._clear_cart()
            self.refresh_products()
            self.refresh_recent_sales()
            if self.on_data_changed:
                self.on_data_changed()
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("No se pudo completar la venta", str(exc), parent=self)

    def _cancel_selected_sale(self) -> None:
        sel = self.sales_tree.selection()
        if not sel:
            messagebox.showwarning("Seleccione una venta", "Elija una venta de la lista.", parent=self)
            return
        venta_id = int(sel[0])
        auth = ask_admin_authorization(self, f"Autorizar cancelación de la venta ID #{venta_id} y devolución al inventario.")
        if not auth:
            return
        admin_user, admin_pwd, reason = auth
        try:
            res = self.sales_service.cancel_sale(self.current_user, venta_id, admin_user, admin_pwd, reason)
            messagebox.showinfo("Venta cancelada", f"Folio {res['folio']} cancelado y existencias restauradas.", parent=self)
            self.refresh_products()
            self.refresh_recent_sales()
            if self.on_data_changed:
                self.on_data_changed()
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Error al cancelar", str(exc), parent=self)
