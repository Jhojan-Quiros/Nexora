"""Pantalla de reportes (RF-10) con exportación a CSV (RF-11)."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from app.gui.componentes import Columna, Tabla, ejecutar
from app.gui.secciones import Seccion
from app.servicios.soporte import Reportes

NOMBRES = {
    "TECNICOS": "Tickets por técnico",
    "ESTADOS": "Tickets por estado",
    "RESOLUCION": "Tiempo promedio de resolución",
    "EQUIPOS_DEPARTAMENTO": "Equipos por departamento",
    "LICENCIAS_VENCER": "Licencias próximas a vencer",
}
TITULOS = {
    "TECNICO": "Técnico", "ESPECIALIDAD": "Especialidad", "NIVEL": "Nivel", "TOTAL": "Total",
    "ABIERTOS": "Abiertos", "EN_PROCESO": "En proceso", "RESUELTOS": "Resueltos", "CERRADOS": "Cerrados",
    "PROMEDIO_HORAS": "Prom. horas", "MINIMO_HORAS": "Mín. horas", "MAXIMO_HORAS": "Máx. horas",
    "TICKETS_RESUELTOS": "Resueltos", "CATEGORIA": "Categoría", "PRIORIDAD": "Prioridad", "ESTADO": "Estado",
    "DEPARTAMENTO": "Departamento", "EQUIPOS_ASIGNADOS": "Equipos", "LAPTOPS": "Laptops",
    "ESCRITORIOS": "Escritorios", "MONITORES": "Monitores", "OTROS": "Otros", "SOFTWARE": "Software",
    "PROVEEDOR": "Proveedor", "FECHA_VENCIMIENTO": "Vence", "DIAS_RESTANTES": "Días", "CANTIDAD": "Puestos",
    "DISPONIBLES": "Libres", "ESTADO_LICENCIA": "Estado",
}
OCULTAS = {"ID_TECNICO", "ID_DEPARTAMENTO", "ID_LICENCIA", "EN_EMPLEADOS", "EN_EQUIPOS", "ASIGNADAS"}


class SeccionReportes(Seccion):
    titulo = "Reportes"
    subtitulo = "Indicadores para la toma de decisiones y exportación a CSV (RF-10, RF-11)"

    def construir(self) -> None:
        self.barra.boton("Generar", self.refrescar, "Primario.TButton")
        self.barra.boton("Exportar a CSV", self.exportar)

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(0, 10))
        ttk.Label(filtros, text="Reporte:").pack(side="left")
        self.tipo = ttk.Combobox(filtros, values=list(NOMBRES.values()), state="readonly", width=34)
        self.tipo.set(NOMBRES["TECNICOS"])
        self.tipo.pack(side="left", padx=(6, 14))
        self.tipo.bind("<<ComboboxSelected>>", lambda _e: self.refrescar())
        ttk.Label(filtros, text="Días (licencias):").pack(side="left")
        self.dias = tk.StringVar(value="30")
        ttk.Spinbox(filtros, from_=1, to=365, textvariable=self.dias, width=6).pack(side="left", padx=(6, 14))
        self.total = ttk.Label(filtros, text="", style="Subtitulo.TLabel")
        self.total.pack(side="right")

        self.contenedor = ttk.Frame(self)
        self.contenedor.pack(fill="both", expand=True)
        self.tabla: Tabla | None = None

    def _codigo(self) -> str:
        return next(c for c, n in NOMBRES.items() if n == self.tipo.get())

    def _dias(self) -> int:
        try:
            return max(1, int(self.dias.get()))
        except ValueError:
            self.dias.set("30")
            return 30

    def refrescar(self) -> None:
        codigo, dias = self._codigo(), self._dias()
        r = ejecutar(self, lambda: Reportes.generar(codigo, dias))
        if r is None or r is True:
            return
        # Las columnas cambian según el reporte, por eso la tabla se reconstruye
        if self.tabla is not None:
            self.tabla.destroy()
        columnas = [Columna(c, TITULOS.get(c, c.replace("_", " ").capitalize()),
                            110 if c not in ("TECNICO", "DEPARTAMENTO", "SOFTWARE") else 200)
                    for c in r.columnas if c not in OCULTAS]
        self.tabla = Tabla(self.contenedor, columnas,
                           columna_color="ESTADO_LICENCIA" if codigo == "LICENCIAS_VENCER" else "ESTADO")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.cargar(r, "El reporte no tiene datos.")
        self.total.configure(text=f"{len(r)} fila(s)")

    def exportar(self) -> None:
        codigo, dias = self._codigo(), self._dias()
        ruta = filedialog.asksaveasfilename(
            parent=self, title="Guardar reporte", defaultextension=".csv",
            initialfile=f"reporte_{codigo.lower()}_{date.today():%Y%m%d}.csv",
            filetypes=[("Archivo CSV", "*.csv")])
        if not ruta:
            return
        filas = ejecutar(self, lambda: Reportes.exportar_csv(codigo, ruta, dias))
        if filas is not None:
            messagebox.showinfo("Exportado", f"Se guardaron {0 if filas is True else filas} fila(s) en:\n{ruta}",
                                parent=self)
