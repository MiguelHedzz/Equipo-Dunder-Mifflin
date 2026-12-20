"""Vista de Inventario: Productos, Categorías, Proveedores y Movimientos (RF-01, RF-02, RF-03, RF-04)."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any

from pos_app.config import COLORS
from pos_app.logic.inventory_service import InventoryService
from pos_app.ui.dialogs import ask_admin_authorization


class InventoryView(ttk.Frame):
    """Gestión integral de inventario y catálogos con pestañas organizadas."""

    def __init__(self, master: tk.Misc, current_user: dict[str, Any], inventory_service: InventoryService, on_data_changed=None) -> None:
        super().__init__(master, padding=16)
        self.current_user = current_user
        self.inventory_service = inventory_service
        self.on_data_changed = on_data_changed
        self.is_admin = current_user.get("rol") == "Administrador"
        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Control de Inventario y Catálogos", style="Header.TLabel").pack(anchor="w", pady=(0, 10))
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        # Pestaña 1: Productos
        tab_prod = ttk.Frame(nb, style="Card.TFrame", padding=12)
        nb.add(tab_prod, text="Productos (RF-01 / RF-02)")
        self._build_products_tab(tab_prod)

        # Pestaña 2: Movimientos
        tab_mov = ttk.Frame(nb, style="Card.TFrame", padding=12)
        nb.add(tab_mov, text="Entradas y Salidas (RF-04)")
        self._build_movements_tab(tab_mov)

        # Pestaña 3: Categorías y Proveedores (solo Admin modifica)
        tab_cat = ttk.Frame(nb, style="Card.TFrame", padding=12)
        nb.add(tab_cat, text="Categorías y Proveedores (RF-03)")
        self._build_catalogs_tab(tab_cat)

    def _build_products_tab(self, parent: ttk.Frame) -> None:
        cols = ("codigo", "nombre", "categoria", "proveedor", "precio", "minimo", "stock")
        self.prod_tree = ttk.Treeview(parent, columns=cols, show="headings", height=11)
        for cid, txt, w in [
            ("codigo", "Código", 85),
            ("nombre", "Nombre", 210),
            ("categoria", "Categoría", 115),
            ("proveedor", "Proveedor", 145),
            ("precio", "Precio", 75),
            ("minimo", "Mín.", 55),
            ("stock", "Stock", 60),
        ]:
            self.prod_tree.heading(cid, text=txt)
            self.prod_tree.column(cid, width=w)
        self.prod_tree.pack(fill="both", expand=True)

        if self.is_admin:
            form = ttk.Frame(parent, style="Card.TFrame", padding=(0, 10, 0, 0))
            form.pack(fill="x")
            self.p_code = tk.StringVar()
            self.p_name = tk.StringVar()
            self.p_price = tk.StringVar(value="0.00")
            self.p_min = tk.StringVar(value="5")
            self.p_stock = tk.StringVar(value="10")
            self.p_cat = tk.StringVar()
            self.p_prov = tk.StringVar()

            for idx, (lbl, var, w) in enumerate([
                ("Código:", self.p_code, 10),
                ("Nombre:", self.p_name, 22),
                ("Precio:", self.p_price, 8),
                ("Mín.:", self.p_min, 5),
                ("Inicial:", self.p_stock, 6),
            ]):
                ttk.Label(form, text=lbl, background=COLORS["bg_card"]).grid(row=0, column=idx * 2, sticky="e", padx=4)
                ttk.Entry(form, textvariable=var, width=w).grid(row=0, column=idx * 2 + 1, padx=4)

            ttk.Label(form, text="Categoría:", background=COLORS["bg_card"]).grid(row=1, column=0, sticky="e", padx=4, pady=6)
            self.cat_combo = ttk.Combobox(form, textvariable=self.p_cat, state="readonly", width=20)
            self.cat_combo.grid(row=1, column=1, columnspan=2, sticky="w", padx=4, pady=6)

            ttk.Label(form, text="Proveedor:", background=COLORS["bg_card"]).grid(row=1, column=3, sticky="e", padx=4, pady=6)
            self.prov_combo = ttk.Combobox(form, textvariable=self.p_prov, state="readonly", width=22)
            self.prov_combo.grid(row=1, column=4, columnspan=3, sticky="w", padx=4, pady=6)

            ttk.Button(form, text="Registrar Producto", style="Accent.TButton", command=self._create_product).grid(row=1, column=8, columnspan=2, padx=6, pady=6)

    def _build_movements_tab(self, parent: ttk.Frame) -> None:
        form = ttk.Frame(parent, style="Card.TFrame")
        form.pack(fill="x", pady=(0, 10))
        self.m_prod = tk.StringVar()
        self.m_tipo = tk.StringVar(value="ENTRADA")
        self.m_qty = tk.StringVar(value="1")
        self.m_reason = tk.StringVar(value="Reposición de mercancía")

        ttk.Label(form, text="Producto:", background=COLORS["bg_card"]).pack(side="left", padx=4)
        self.m_prod_combo = ttk.Combobox(form, textvariable=self.m_prod, state="readonly", width=32)
        self.m_prod_combo.pack(side="left", padx=4)
        ttk.Combobox(form, textvariable=self.m_tipo, values=("ENTRADA", "SALIDA", "AJUSTE"), state="readonly", width=10).pack(side="left", padx=4)
        ttk.Entry(form, textvariable=self.m_qty, width=6).pack(side="left", padx=4)
        ttk.Entry(form, textvariable=self.m_reason, width=26).pack(side="left", padx=4)
        ttk.Button(form, text="Registrar", style="Primary.TButton", command=self._register_movement).pack(side="left", padx=4)

        cols = ("fecha", "codigo", "producto", "tipo", "cant", "ant", "nuevo", "motivo", "usuario")
        self.mov_tree = ttk.Treeview(parent, columns=cols, show="headings", height=12)
        for cid, txt, w in [
            ("fecha", "Fecha", 130),
            ("codigo", "Código", 75),
            ("producto", "Producto", 180),
            ("tipo", "Tipo", 85),
            ("cant", "Cant", 45),
            ("ant", "Ant", 45),
            ("nuevo", "Nuevo", 50),
            ("motivo", "Motivo", 160),
            ("usuario", "Usuario", 80),
        ]:
            self.mov_tree.heading(cid, text=txt)
            self.mov_tree.column(cid, width=w)
        self.mov_tree.pack(fill="both", expand=True)

    def _build_catalogs_tab(self, parent: ttk.Frame) -> None:
        split = ttk.Panedwindow(parent, orient="horizontal")
        split.pack(fill="both", expand=True)

        c_frame = ttk.Frame(split, style="Card.TFrame", padding=8)
        p_frame = ttk.Frame(split, style="Card.TFrame", padding=8)
        split.add(c_frame, weight=1)
        split.add(p_frame, weight=1)

        ttk.Label(c_frame, text="Categorías", style="CardTitle.TLabel").pack(anchor="w")
        self.cat_tree = ttk.Treeview(c_frame, columns=("nombre", "desc"), show="headings", height=10)
        self.cat_tree.heading("nombre", text="Nombre")
        self.cat_tree.heading("desc", text="Descripción")
        self.cat_tree.pack(fill="both", expand=True, pady=6)
        if self.is_admin:
            self.new_cat = tk.StringVar()
            row = ttk.Frame(c_frame, style="Card.TFrame")
            row.pack(fill="x")
            ttk.Entry(row, textvariable=self.new_cat).pack(side="left", fill="x", expand=True, padx=(0, 6))
            ttk.Button(row, text="Agregar", style="Primary.TButton", command=self._add_category).pack(side="left")

        ttk.Label(p_frame, text="Proveedores", style="CardTitle.TLabel").pack(anchor="w")
        self.prov_tree = ttk.Treeview(p_frame, columns=("nombre", "tel"), show="headings", height=10)
        self.prov_tree.heading("nombre", text="Proveedor")
        self.prov_tree.heading("tel", text="Teléfono")
        self.prov_tree.pack(fill="both", expand=True, pady=6)
        if self.is_admin:
            self.new_prov = tk.StringVar()
            row2 = ttk.Frame(p_frame, style="Card.TFrame")
            row2.pack(fill="x")
            ttk.Entry(row2, textvariable=self.new_prov).pack(side="left", fill="x", expand=True, padx=(0, 6))
            ttk.Button(row2, text="Agregar", style="Primary.TButton", command=self._add_supplier).pack(side="left")

    def refresh_all(self) -> None:
        self._cats = self.inventory_service.list_categories()
        self._provs = self.inventory_service.list_suppliers()
        self._prods = self.inventory_service.search_products("")

        for row in self.prod_tree.get_children():
            self.prod_tree.delete(row)
        for p in self._prods:
            self.prod_tree.insert(
                "", "end", iid=str(p["id"]),
                values=(p["codigo"], p["nombre"], p["categoria"], p["proveedor"], f"${p['precio']:.2f}", p["stock_minimo"], p["existencias"]),
            )

        if self.is_admin:
            self.cat_combo["values"] = [c["nombre"] for c in self._cats]
            self.prov_combo["values"] = [pr["nombre"] for pr in self._provs]

        self.m_prod_combo["values"] = [f"{p['id']} | {p['codigo']} - {p['nombre']}" for p in self._prods]

        for row in self.mov_tree.get_children():
            self.mov_tree.delete(row)
        for m in self.inventory_service.list_movements():
            self.mov_tree.insert(
                "", "end",
                values=(m["fecha"], m["codigo"], m["producto"], m["tipo"], m["cantidad"], m["stock_anterior"], m["stock_nuevo"], m["motivo"], m["usuario"]),
            )

        for row in self.cat_tree.get_children():
            self.cat_tree.delete(row)
        for c in self._cats:
            self.cat_tree.insert("", "end", values=(c["nombre"], c["descripcion"]))

        for row in self.prov_tree.get_children():
            self.prov_tree.delete(row)
        for pr in self._provs:
            self.prov_tree.insert("", "end", values=(pr["nombre"], pr["telefono"]))

    def _create_product(self) -> None:
        try:
            cat_id = next(c["id"] for c in self._cats if c["nombre"] == self.p_cat.get())
            prov_id = next(pr["id"] for pr in self._provs if pr["nombre"] == self.p_prov.get())
            self.inventory_service.create_product(
                self.current_user,
                self.p_code.get(),
                self.p_name.get(),
                cat_id,
                prov_id,
                float(self.p_price.get()),
                int(self.p_min.get()),
                int(self.p_stock.get()),
            )
            messagebox.showinfo("Éxito", "Producto registrado correctamente.", parent=self)
            self.refresh_all()
            if self.on_data_changed:
                self.on_data_changed()
        except (StopIteration, ValueError, PermissionError) as exc:
            messagebox.showerror("Error", f"Verifique los datos: {exc}", parent=self)

    def _register_movement(self) -> None:
        if not self.m_prod.get():
            return
        pid = int(self.m_prod.get().split("|")[0].strip())
        tipo = self.m_tipo.get()
        admin_u = admin_p = None
        if tipo == "AJUSTE" and not self.is_admin:
            auth = ask_admin_authorization(self, "Autorizar ajuste manual de inventario (RN-02).")
            if not auth:
                return
            admin_u, admin_p, _ = auth
        try:
            self.inventory_service.register_movement(
                self.current_user, pid, tipo, int(self.m_qty.get()), self.m_reason.get(), admin_u, admin_p
            )
            messagebox.showinfo("Movimiento registrado", "Existencias actualizadas en tiempo real.", parent=self)
            self.refresh_all()
            if self.on_data_changed:
                self.on_data_changed()
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    def _add_category(self) -> None:
        try:
            self.inventory_service.create_category(self.current_user, self.new_cat.get())
            self.new_cat.set("")
            self.refresh_all()
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    def _add_supplier(self) -> None:
        try:
            self.inventory_service.create_supplier(self.current_user, self.new_prov.get())
            self.new_prov.set("")
            self.refresh_all()
        except (ValueError, PermissionError) as exc:
            messagebox.showerror("Error", str(exc), parent=self)
