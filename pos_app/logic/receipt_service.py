"""C-04: Servicio de Generación y Emisión de Comprobantes de Venta (RF-11)."""

from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

from pos_app.config import RECEIPTS_DIR, STORE_ADDRESS, STORE_NAME


class ReceiptService:
    """Genera comprobantes formales de venta en PDF (ReportLab) y texto plano."""

    def __init__(self, receipts_dir: Path = RECEIPTS_DIR) -> None:
        self.receipts_dir = Path(receipts_dir)
        self.receipts_dir.mkdir(parents=True, exist_ok=True)

    def generate_text_receipt(self, sale_data: dict[str, Any]) -> Path:
        """Genera un comprobante legible en formato TXT."""
        out_path = self.receipts_dir / f"comprobante_{sale_data['folio']}.txt"
        lines = [
            "=" * 54,
            f"{STORE_NAME.upper():^54}",
            f"{STORE_ADDRESS:^54}",
            "=" * 54,
            f"Folio:    {sale_data['folio']}",
            f"Fecha:    {sale_data['fecha']}",
            f"Vendedor: {sale_data['vendedor']}",
            f"Estado:   {sale_data.get('estado', 'COMPLETADA')}",
            "-" * 54,
            f"{'Cant':<5} {'Artículo':<26} {'P.Unit':>10} {'Importe':>10}",
            "-" * 54,
        ]
        for item in sale_data["items"]:
            nombre = item["nombre"][:25]
            lines.append(
                f"{item['cantidad']:<5} {nombre:<26} ${item['precio']:>9.2f} ${item['subtotal']:>9.2f}"
            )
        lines.extend(
            [
                "-" * 54,
                f"{'Subtotal:':>42} ${sale_data['subtotal']:>9.2f}",
                f"{'Descuento (' + str(sale_data['descuento_porcentaje']) + '%):':>42} -${sale_data['descuento_monto']:>8.2f}",
                f"{'TOTAL A PAGAR:':>42} ${sale_data['total']:>9.2f}",
                "=" * 54,
                f"{'¡Gracias por su compra en Dunder Mifflin!':^54}",
                "=" * 54,
            ]
        )
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path

    def generate_pdf_receipt(self, sale_data: dict[str, Any]) -> Path:
        """Genera un comprobante de venta en formato PDF con ReportLab (RF-11)."""
        out_path = self.receipts_dir / f"comprobante_{sale_data['folio']}.pdf"
        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=letter,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"<b>{STORE_NAME}</b>", styles["Title"]),
            Paragraph(f"{STORE_ADDRESS} — Comprobante de Venta", styles["Normal"]),
            Spacer(1, 0.4 * cm),
            Paragraph(
                f"<b>Folio:</b> {sale_data['folio']} &nbsp;&nbsp; "
                f"<b>Fecha:</b> {sale_data['fecha']} &nbsp;&nbsp; "
                f"<b>Vendedor:</b> {sale_data['vendedor']}",
                styles["Normal"],
            ),
            Spacer(1, 0.5 * cm),
        ]

        table_data = [["Código", "Artículo", "Cant.", "Precio Unit.", "Importe"]]
        for item in sale_data["items"]:
            table_data.append(
                [
                    item["codigo"],
                    item["nombre"],
                    str(item["cantidad"]),
                    f"${item['precio']:.2f}",
                    f"${item['subtotal']:.2f}",
                ]
            )
        table_data.append(["", "", "", "Subtotal:", f"${sale_data['subtotal']:.2f}"])
        table_data.append(
            [
                "",
                "",
                "",
                f"Descuento ({sale_data['descuento_porcentaje']}%):",
                f"-${sale_data['descuento_monto']:.2f}",
            ]
        )
        table_data.append(["", "", "", "TOTAL:", f"${sale_data['total']:.2f}"])

        table = Table(table_data, colWidths=[2.8 * cm, 7.5 * cm, 1.8 * cm, 2.7 * cm, 2.7 * cm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B5B84")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -4), 0.5, colors.HexColor("#D1D5DB")),
                    ("FONTNAME", (3, -1), (-1, -1), "Helvetica-Bold"),
                    ("BACKGROUND", (3, -1), (-1, -1), colors.HexColor("#EBF2F7")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 0.8 * cm))
        elements.append(Paragraph("Documento de control interno. ¡Gracias por su preferencia!", styles["Italic"]))

        doc.build(elements)
        return out_path
