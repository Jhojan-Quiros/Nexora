"""Pantalla de licencias de software (RF-08 y RF-09)."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.gui import estilos as e
from app.gui.componentes import Campo, Columna, Tabla, centrar, ejecutar, pedir, requiere_seleccion
from app.gui.secciones import Seccion, _catalogo_empleados
from app.servicios.catalogos import AsignacionLicencias, Equipos, Licencias

TODAS = "Todas"
POR_VENCER = "Vencen en los próximos días"


class SeccionLicencias(Seccion):
    titulo = "Licencias de software"
    subtitulo = "Registro, asignación a empleados o equipos y alertas de vencimiento (RF-08, RF-09)"

    def construir(self) -> None:
        self.barra.boton("+ Nueva", self.nueva, "Primario.TButton")
        self.barra.boton("Editar", self.editar)
        self.barra.boton("Asignar a empleado", self.asignar_empleado)
        self.barra.boton("Asignar a equipo", self.asignar_equipo)
        self.barra.boton("Ver puestos asignados", self.puestos)
        self.barra.boton("Liberar puestos vencidos", self.revocar_vencidas)
        self.barra.boton("Eliminar", self.eliminar, "Peligro.TButton")

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(0, 10))
        ttk.Label(filtros, text="Mostrar:").pack(side="left")
        self.f_vista = ttk.Combobox(filtros, values=[TODAS, POR_VENCER], state="readonly", width=28)
        self.f_vista.set(TODAS)
        self.f_vista.pack(side="left", padx=(6, 10))
        self.f_vista.bind("<<ComboboxSelected>>", lambda _e: self.refrescar())
        ttk.Label(filtros, text="Días:").pack(side="left")
        self.dias = tk.StringVar(value="30")
        entrada = ttk.Spinbox(filtros, from_=1, to=365, textvariable=self.dias, width=6,
                              command=self.refrescar)
        entrada.pack(side="left", padx=(6, 14))
        entrada.bind("<Return>", lambda _e: self.refrescar())
        self.alerta = ttk.Label(filtros, text="", foreground=e.ROJO)
        self.alerta.pack(side="right")

        self.tabla = Tabla(self, [
            Columna("ID_LICENCIA", "ID", 50, "center"), Columna("SOFTWARE", "Software", 200),
            Columna("PROVEEDOR", "Proveedor", 120), Columna("FECHA_VENCIMIENTO", "Vence", 100),
            Columna("DIAS_RESTANTES", "Días", 60, "center"), Columna("CANTIDAD", "Puestos", 70, "center"),
            Columna("EN_EMPLEADOS", "En empleados", 95, "center"),
            Columna("EN_EQUIPOS", "En equipos", 85, "center"),
            Columna("DISPONIBLES", "Libres", 65, "center"), Columna("ESTADO_LICENCIA", "Estado", 105),
        ], columna_color="ESTADO_LICENCIA", al_doble_clic=self.puestos)
        self.tabla.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ datos
    def _dias(self) -> int:
        try:
            return max(1, int(self.dias.get()))
        except ValueError:
            self.dias.set("30")
            return 30

    def refrescar(self) -> None:
        dias = self._dias()
        if self.f_vista.get() == POR_VENCER:
            r = ejecutar(self, lambda: Licencias.por_vencer(dias))
        else:
            r = ejecutar(self, Licencias.listar)
        if r is None:
            return
        self.tabla.cargar(r, "No hay licencias para mostrar.")
        alerta = ejecutar(self, lambda: Licencias.por_vencer(dias))
        if alerta is not None:
            total = len(alerta)
            self.alerta.configure(text=f"⚠ {total} licencia(s) vencen en {dias} días o menos" if total else "")

    def _seleccion(self) -> dict | None:
        fila = self.tabla.seleccionado()
        return fila if requiere_seleccion(self, fila, "una licencia") else None

    # ------------------------------------------------------------------ CRUD
    def _campos(self, actual: dict | None = None) -> list[Campo]:
        actual = actual or {}
        vence = actual.get("FECHA_VENCIMIENTO")
        return [
            Campo("software", "Software", valor=actual.get("SOFTWARE")),
            Campo("proveedor", "Proveedor", valor=actual.get("PROVEEDOR")),
            Campo("clave", "Clave de activación (no se muestra en los listados)", valor=actual.get("CLAVE")),
            Campo("vence", "Fecha de vencimiento (dd/mm/aaaa)", "fecha", valor=vence.date() if vence else None),
            Campo("cantidad", "Cantidad de puestos", "entero", valor=actual.get("CANTIDAD")),
        ]

    def nueva(self) -> None:
        d = pedir(self, "Nueva licencia", self._campos())
        if d and ejecutar(self, lambda: Licencias.registrar(d["software"], d["proveedor"], d["clave"],
                                                           d["vence"], d["cantidad"]),
                          "Licencia registrada.") is not None:
            self.refrescar()

    def editar(self) -> None:
        fila = self._seleccion()
        if not fila:
            return
        actual = ejecutar(self, lambda: Licencias.obtener(fila["ID_LICENCIA"]))
        if not actual or actual is True:
            return
        d = pedir(self, f"Editar licencia #{fila['ID_LICENCIA']}", self._campos(actual))
        if d and ejecutar(self, lambda: Licencias.modificar(fila["ID_LICENCIA"], d["software"], d["proveedor"],
                                                           d["clave"], d["vence"], d["cantidad"]),
                          "Licencia actualizada.") is not None:
            self.refrescar()

    def eliminar(self) -> None:
        fila = self._seleccion()
        if fila and messagebox.askyesno("Eliminar", f"¿Eliminar la licencia «{fila['SOFTWARE']}»?\n"
                                        "Solo es posible si no tiene puestos asignados.", parent=self):
            if ejecutar(self, lambda: Licencias.eliminar(fila["ID_LICENCIA"]), "Licencia eliminada.") is not None:
                self.refrescar()

    # ------------------------------------------------------------------ asignaciones (RF-08)
    def asignar_empleado(self) -> None:
        fila = self._seleccion()
        if not fila:
            return
        empleados = ejecutar(self, _catalogo_empleados)
        if not empleados or empleados is True:
            return
        d = pedir(self, f"Asignar {fila['SOFTWARE']} a un empleado",
                  [Campo("empleado", "Empleado", "catalogo", empleados)], "Asignar")
        if d and ejecutar(self, lambda: AsignacionLicencias.asignar_a_empleado(fila["ID_LICENCIA"], d["empleado"]),
                          "Puesto de licencia asignado al empleado.") is not None:
            self.refrescar()

    def asignar_equipo(self) -> None:
        fila = self._seleccion()
        if not fila:
            return
        lista = ejecutar(self, Equipos.listar)
        if lista is None or lista is True:
            return
        equipos = [(q["ID_EQUIPO"], f"{q['TIPO']} {q['MARCA']} {q['MODELO']} ({q['NUMERO_SERIE']})")
                   for q in lista.como_diccionarios() if q["ESTADO"] != "BAJA"]
        if not equipos:
            messagebox.showinfo("Sin equipos", "No hay equipos activos.", parent=self)
            return
        d = pedir(self, f"Instalar {fila['SOFTWARE']} en un equipo",
                  [Campo("equipo", "Equipo", "catalogo", equipos)], "Asignar")
        if d and ejecutar(self, lambda: AsignacionLicencias.asignar_a_equipo(fila["ID_LICENCIA"], d["equipo"]),
                          "Puesto de licencia asignado al equipo.") is not None:
            self.refrescar()

    def puestos(self) -> None:
        fila = self._seleccion()
        if fila:
            VentanaPuestos(self, fila["ID_LICENCIA"], fila["SOFTWARE"])
            self.refrescar()

    def revocar_vencidas(self) -> None:
        if not messagebox.askyesno("Liberar puestos", "¿Liberar todos los puestos asignados de licencias "
                                   "que ya vencieron?", parent=self):
            return
        total = ejecutar(self, AsignacionLicencias.revocar_vencidas)
        if total is not None:
            messagebox.showinfo("Listo", f"Se liberaron {0 if total is True else total} puesto(s).", parent=self)
            self.refrescar()


class VentanaPuestos(tk.Toplevel):
    """Puestos de una licencia: a quién o en qué equipo está asignada, con opción de revocar."""

    def __init__(self, padre: tk.Misc, id_licencia: int, software: str) -> None:
        super().__init__(padre)
        self.id_licencia = id_licencia
        self.title(f"Puestos de {software}")
        self.configure(bg=e.FONDO)
        self.transient(padre.winfo_toplevel())
        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text=f"Puestos asignados de {software}", style="Titulo.TLabel").pack(anchor="w",
                                                                                           pady=(0, 10))
        self.tabla = Tabla(marco, [
            Columna("DESTINO", "Destino", 90), Columna("ASIGNADA_A", "Asignada a", 330),
            Columna("FECHA_ASIGNACION", "Desde", 110), Columna("FECHA_VENCIMIENTO", "Vence", 110),
        ])
        self.tabla.pack(fill="both", expand=True)
        botones = ttk.Frame(marco)
        botones.pack(fill="x", pady=(10, 0))
        ttk.Button(botones, text="Revocar puesto", style="Peligro.TButton", command=self.revocar).pack(side="left")
        ttk.Button(botones, text="Cerrar", command=self.destroy).pack(side="right")
        self.cargar()
        centrar(self, 720, 420)
        self.wait_window()

    def cargar(self) -> None:
        r = ejecutar(self, lambda: AsignacionLicencias.listar(self.id_licencia))
        if r is not None and r is not True:
            self.tabla.cargar(r, "La licencia no tiene puestos asignados.")

    def revocar(self) -> None:
        fila = self.tabla.seleccionado()
        if not requiere_seleccion(self, fila, "un puesto"):
            return
        if messagebox.askyesno("Revocar", f"¿Revocar el puesto asignado a {fila['ASIGNADA_A']}?", parent=self):
            if ejecutar(self, lambda: AsignacionLicencias.revocar(fila["ID_ASIG_LICENCIA"]),
                        "Puesto revocado.") is not None:
                self.cargar()
