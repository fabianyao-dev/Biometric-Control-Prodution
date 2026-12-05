"""
export_rendimiento.py - Export independiente de rendimiento por parte a Excel.

Genera una hoja 'Rendimiento' con una fila por numero de parte en un rango
de fechas:

    Numero de parte | Piezas detectadas | Minutos efectivos | Horas efectivas |
    Piezas por hora

Los segmentos con 0 detectados (puro tiempo de paro) se descartan.
El tiempo efectivo excluye paros productivos (mismo criterio que el reporte
diario: no cuentan computadora apagada, baño, comida; la espera de trabajo
SÍ cuenta como paro de maquina).

Es independiente de export_dia.py: no depende del flujo de export automatico
ni del reporte del dia.
"""

import logging
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Border, Font, PatternFill, Side

from src.database import rendimiento_por_parte

log = logging.getLogger(__name__)


def exportar_rendimiento(fecha_inicio: str, fecha_fin: str, ruta_destino: str):
    """Exporta el rendimiento de piezas/hora por numero de parte a Excel.

    Genera una hoja 'Rendimiento' con una fila por numero de parte:
    Numero de parte, Piezas detectadas, Minutos efectivos, Horas efectivas,
    Piezas por hora.

    Los segmentos con 0 detectados (puro tiempo de paro) se descartan.
    El tiempo efectivo excluye paros productivos (mismo criterio que el
    reporte diario: no cuentan computadora apagada, baño, comida; la espera
    de trabajo SÍ cuenta como paro de maquina).

    Devuelve (ok, mensaje, stats). `stats` trae `partes` (numero de partes
    distintas) y `total_detectados`.
    """
    try:
        datetime.strptime(fecha_inicio, "%Y-%m-%d")
        datetime.strptime(fecha_fin, "%Y-%m-%d")
    except (ValueError, TypeError):
        return False, "Fecha invalida (usa YYYY-MM-DD).", {}

    datos = rendimiento_por_parte(fecha_inicio, fecha_fin)
    if not datos:
        return False, (
            f"No hay rendimiento que exportar del {fecha_inicio} al {fecha_fin}."
        ), {}

    if not str(ruta_destino).lower().endswith(".xlsx"):
        ruta_destino = str(ruta_destino) + ".xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "Rendimiento"
    ws.sheet_properties.tabColor = "548235"

    encabezados = [
        "Numero de parte", "Piezas detectadas", "Minutos efectivos",
        "Horas efectivas", "Piezas por hora",
    ]
    anchos = [22, 16, 16, 14, 14]

    fill = PatternFill("solid", fgColor="1F4E78")
    font = Font(bold=True, color="FFFFFF", size=11)
    thin = Side(style="thin", color="B0B0B0")
    borde = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Cabecera
    for c, texto in enumerate(encabezados, start=1):
        celda = ws.cell(row=1, column=c, value=texto)
        celda.fill = fill
        celda.font = font
        celda.border = borde
    # Anchos
    for c, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[ws.cell(row=1, column=c).column_letter].width = ancho
    ws.freeze_panes = "A2"

    # Datos
    for r, fila in enumerate(datos, start=2):
        valores = [
            fila["num_part"],
            fila["detectados"],
            fila["minutos_efectivos"],
            fila["horas_efectivas"],
            fila["piezas_por_hora"],
        ]
        for c, valor in enumerate(valores, start=1):
            celda = ws.cell(row=r, column=c, value=valor)
            celda.border = borde
            if c >= 3:
                celda.number_format = "0.000"
            if c == 5:
                celda.number_format = "0.000"

    # Totales al final
    total_det = sum(d["detectados"] for d in datos)
    total_min = sum(d["minutos_efectivos"] for d in datos)
    total_hrs = total_min / 60.0
    total_pph = total_det / total_hrs if total_hrs > 0 else 0.0

    fila_tot = len(datos) + 2
    totales = ["TOTAL", total_det, round(total_min, 3), round(total_hrs, 3),
               round(total_pph, 3)]
    for c, valor in enumerate(totales, start=1):
        celda = ws.cell(row=fila_tot, column=c, value=valor)
        celda.fill = fill
        celda.font = font
        celda.border = borde
        if c == 3:
            celda.number_format = "0.000"
        if c == 4:
            celda.number_format = "0.000"
        if c == 5:
            celda.number_format = "0.000"

    ws.auto_filter.ref = f"A1:E{len(datos) + 1}"

    wb.save(ruta_destino)
    stats = {
        "partes": len(datos),
        "total_detectados": total_det,
        "total_minutos_efectivos": round(total_min, 3),
        "total_horas_efectivas": round(total_hrs, 3),
        "total_piezas_por_hora": round(total_pph, 3),
    }
    return True, (
        f"Rendimiento exportado: {len(datos)} parte(s), "
        f"{total_det} pieza(s), {total_hrs:.2f} hrs efectivas."
    ), stats
