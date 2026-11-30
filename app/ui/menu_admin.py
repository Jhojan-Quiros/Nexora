"""Menú del administrador de TI (RF-01, RF-02, RF-03, RF-05, RF-06, RF-08 a RF-11)."""
from __future__ import annotations

from app.servicios.catalogos import (AsignacionEquipos, AsignacionLicencias, Departamentos, Empleados, Equipos,
                                     Licencias, Tecnicos)
from app.servicios.soporte import Panel, Reportes, Sesion
from app.ui import menu_tickets as mt
from app.ui import utilidades as ui


# ================================================================ DEPARTAMENTOS
def _listar_departamentos() -> None:
    ui.mostrar_tabla(Departamentos.listar(),
                     ["ID_DEPARTAMENTO", "NOMBRE", "UBICACION", "ACTIVO", "EMPLEADOS_ACTIVOS"])


def _registrar_departamento() -> None:
    nombre = ui.pedir_texto("Nombre")
    ubicacion = ui.pedir_texto("Ubicación")
    nuevo = Departamentos.registrar(nombre, ubicacion)
    ui.exito(f"Departamento registrado con id {nuevo}.")


def _modificar_departamento() -> None:
    id_depto = ui.pedir_entero("ID del departamento")
    actual = Departamentos.obtener(id_depto)
    if not actual:
        ui.aviso("El departamento no existe.")
        return
    nombre = ui.pedir_texto("Nombre", actual=actual["NOMBRE"])
    ubicacion = ui.pedir_texto("Ubicación", actual=actual["UBICACION"])
    Departamentos.modificar(id_depto, nombre, ubicacion)
    ui.exito("Departamento actualizado.")


def _activar_desactivar_departamento() -> None:
    id_depto = ui.pedir_entero("ID del departamento")
    if ui.confirmar("¿Desactivar? (n = activar)"):
        Departamentos.desactivar(id_depto)
        ui.exito("Departamento desactivado.")
    else:
        Departamentos.activar(id_depto)
        ui.exito("Departamento activado.")


def _eliminar_departamento() -> None:
    id_depto = ui.pedir_entero("ID del departamento")
    if ui.confirmar("¿Eliminar definitivamente? Solo funciona si no tiene empleados"):
        Departamentos.eliminar(id_depto)
        ui.exito("Departamento eliminado.")


def menu_departamentos() -> None:
    ui.ejecutar_menu("Departamentos", [
        ("Listar", _listar_departamentos),
        ("Registrar", _registrar_departamento),
        ("Modificar", _modificar_departamento),
        ("Activar / desactivar", _activar_desactivar_departamento),
        ("Eliminar", _eliminar_departamento),
    ])


# ================================================================ EMPLEADOS
COLS_EMPLEADO = ["ID_EMPLEADO", "NOMBRE_COMPLETO", "CORREO", "USUARIO", "ROL", "DEPARTAMENTO", "ACTIVO"]


def _elegir_departamento(actual: int | None = None) -> int:
    ui.mostrar_tabla(Departamentos.listar(solo_activos=True), ["ID_DEPARTAMENTO", "NOMBRE"])
    return ui.pedir_entero("ID del departamento", actual=actual)


def _listar_empleados() -> None:
    id_depto = ui.pedir_entero("Filtrar por ID de departamento (ENTER = todos)", obligatorio=False)
    solo_activos = ui.confirmar("¿Solo activos?")
    ui.mostrar_tabla(Empleados.listar(id_depto, solo_activos), COLS_EMPLEADO)


def _buscar_empleados() -> None:
    texto = ui.pedir_texto("Nombre, correo o usuario")
    ui.mostrar_tabla(Empleados.buscar(texto), COLS_EMPLEADO)


def _ver_empleado() -> None:
    id_emp = ui.pedir_entero("ID del empleado")
    ui.mostrar_ficha(Empleados.obtener(id_emp))
    print("\n  Equipos (historial):")
    ui.mostrar_tabla(AsignacionEquipos.historial_empleado(id_emp),
                     ["ID_EQUIPO", "EQUIPO", "NUMERO_SERIE", "FECHA_INICIO", "FECHA_FIN", "SITUACION"])


def _registrar_empleado() -> None:
    id_depto = _elegir_departamento()
    nombre = ui.pedir_texto("Nombre completo")
    correo = ui.pedir_texto("Correo")
    usuario = ui.pedir_texto("Usuario")
    contrasena = ui.pedir_contrasena("Contraseña inicial (8+ caracteres, letras y números)")
    rol = ui.pedir_opcion("Rol", Empleados.ROLES)
    nuevo = Empleados.registrar(id_depto, nombre, correo, usuario, contrasena, rol)
    ui.exito(f"Empleado registrado con id {nuevo}.")
    if rol == "TECNICO":
        ui.aviso("Recuerde registrarlo también en Técnicos para que pueda recibir tickets.")


def _modificar_empleado() -> None:
    id_emp = ui.pedir_entero("ID del empleado")
    actual = Empleados.obtener(id_emp)
    if not actual:
        ui.aviso("El empleado no existe.")
        return
    print("  (ENTER conserva el valor actual)")
    id_depto = _elegir_departamento(actual["ID_DEPARTAMENTO"])
    nombre = ui.pedir_texto("Nombre completo", actual=actual["NOMBRE_COMPLETO"])
    correo = ui.pedir_texto("Correo", actual=actual["CORREO"])
    rol = ui.pedir_opcion("Rol", Empleados.ROLES, actual=actual["ROL"])
    Empleados.modificar(id_emp, id_depto, nombre, correo, rol)
    ui.exito("Empleado actualizado.")


def _desactivar_empleado(sesion: Sesion) -> None:
    id_emp = ui.pedir_entero("ID del empleado")
    if id_emp == sesion.id_empleado:
        ui.aviso("No puede desactivar su propio usuario.")
        return
    if ui.confirmar("Se devolverán sus equipos y licencias. ¿Continuar?"):
        Empleados.desactivar(id_emp)
        ui.exito("Empleado desactivado.")


def _activar_empleado() -> None:
    Empleados.activar(ui.pedir_entero("ID del empleado"))
    ui.exito("Empleado activado.")


def _restablecer_contrasena() -> None:
    id_emp = ui.pedir_entero("ID del empleado")
    nueva = ui.pedir_contrasena("Nueva contraseña")
    Empleados.restablecer_contrasena(id_emp, nueva)
    ui.exito("Contraseña restablecida.")


def _eliminar_empleado() -> None:
    id_emp = ui.pedir_entero("ID del empleado")
    if ui.confirmar("¿Eliminar definitivamente? Solo funciona sin historial"):
        Empleados.eliminar(id_emp)
        ui.exito("Empleado eliminado.")


def menu_empleados(sesion: Sesion) -> None:
    ui.ejecutar_menu("Empleados", [
        ("Listar", _listar_empleados),
        ("Buscar", _buscar_empleados),
        ("Ver ficha e historial de equipos", _ver_empleado),
        ("Registrar", _registrar_empleado),
        ("Modificar", _modificar_empleado),
        ("Desactivar", lambda: _desactivar_empleado(sesion)),
        ("Activar", _activar_empleado),
        ("Restablecer contraseña", _restablecer_contrasena),
        ("Eliminar", _eliminar_empleado),
    ])


# ================================================================ TÉCNICOS
COLS_TECNICO = ["ID_TECNICO", "ID_EMPLEADO", "NOMBRE_COMPLETO", "ESPECIALIDAD", "NIVEL",
                "ACTIVO", "TICKETS_ACTIVOS"]


def _registrar_tecnico() -> None:
    ui.mostrar_tabla(Empleados.listar(solo_activos=True), ["ID_EMPLEADO", "NOMBRE_COMPLETO", "DEPARTAMENTO", "ROL"])
    id_emp = ui.pedir_entero("ID del empleado")
    especialidad = ui.pedir_texto("Especialidad")
    nivel = ui.pedir_opcion("Nivel", Tecnicos.NIVELES)
    nuevo = Tecnicos.registrar(id_emp, especialidad, nivel)
    ui.exito(f"Técnico registrado con id {nuevo}.")


def _modificar_tecnico() -> None:
    id_tec = ui.pedir_entero("ID del técnico")
    actual = Tecnicos.obtener(id_tec)
    if not actual:
        ui.aviso("El técnico no existe.")
        return
    especialidad = ui.pedir_texto("Especialidad", actual=actual["ESPECIALIDAD"])
    nivel = ui.pedir_opcion("Nivel", Tecnicos.NIVELES, actual=actual["NIVEL"])
    Tecnicos.modificar(id_tec, especialidad, nivel)
    ui.exito("Técnico actualizado.")


def _activar_desactivar_tecnico() -> None:
    id_tec = ui.pedir_entero("ID del técnico")
    if ui.confirmar("¿Desactivar? Sus tickets pendientes volverán a la cola (n = activar)"):
        total = Tecnicos.desactivar(id_tec)
        ui.exito(f"Técnico desactivado. {total} ticket(s) devueltos a la cola.")
    else:
        Tecnicos.activar(id_tec)
        ui.exito("Técnico activado.")


def menu_tecnicos() -> None:
    ui.ejecutar_menu("Técnicos", [
        ("Listar", lambda: ui.mostrar_tabla(Tecnicos.listar(), COLS_TECNICO)),
        ("Registrar", _registrar_tecnico),
        ("Modificar", _modificar_tecnico),
        ("Activar / desactivar", _activar_desactivar_tecnico),
    ])


# ================================================================ EQUIPOS
COLS_EQUIPO = ["ID_EQUIPO", "TIPO", "MARCA", "MODELO", "NUMERO_SERIE", "ESTADO", "FECHA_COMPRA", "ASIGNADO_A"]


def _listar_equipos() -> None:
    estado = ui.pedir_opcion("Estado", Equipos.ESTADOS, obligatorio=False)
    tipo = ui.pedir_opcion("Tipo", Equipos.TIPOS, obligatorio=False)
    ui.mostrar_tabla(Equipos.listar(estado, tipo), COLS_EQUIPO)
    print(f"  Inventario: {Equipos.resumen_inventario()}")


def _registrar_equipo() -> None:
    tipo = ui.pedir_opcion("Tipo", Equipos.TIPOS)
    marca = ui.pedir_texto("Marca")
    modelo = ui.pedir_texto("Modelo")
    serie = ui.pedir_texto("Número de serie")
    fecha = ui.pedir_fecha("Fecha de compra")
    nuevo = Equipos.registrar(tipo, marca, modelo, serie, fecha)
    ui.exito(f"Equipo registrado con id {nuevo} (DISPONIBLE).")


def _modificar_equipo() -> None:
    id_eq = ui.pedir_entero("ID del equipo")
    actual = Equipos.obtener(id_eq)
    if not actual:
        ui.aviso("El equipo no existe.")
        return
    print("  (ENTER conserva el valor actual)")
    tipo = ui.pedir_opcion("Tipo", Equipos.TIPOS, actual=actual["TIPO"])
    marca = ui.pedir_texto("Marca", actual=actual["MARCA"])
    modelo = ui.pedir_texto("Modelo", actual=actual["MODELO"])
    serie = ui.pedir_texto("Número de serie", actual=actual["NUMERO_SERIE"])
    fecha = ui.pedir_fecha("Fecha de compra", actual=actual["FECHA_COMPRA"].date())
    Equipos.modificar(id_eq, tipo, marca, modelo, serie, fecha)
    ui.exito("Equipo actualizado.")


def _cambiar_estado_equipo() -> None:
    id_eq = ui.pedir_entero("ID del equipo")
    estado = ui.pedir_opcion("Nuevo estado", ("DISPONIBLE", "REPARACION"))
    Equipos.cambiar_estado(id_eq, estado)
    ui.exito(f"Equipo {id_eq} ahora está {estado}.")


def _dar_baja_equipo() -> None:
    id_eq = ui.pedir_entero("ID del equipo")
    if ui.confirmar("La baja es definitiva. ¿Continuar?"):
        Equipos.dar_baja(id_eq)
        ui.exito("Equipo dado de baja.")


def _eliminar_equipo() -> None:
    id_eq = ui.pedir_entero("ID del equipo")
    if ui.confirmar("¿Eliminar el registro? Solo funciona si nunca se asignó"):
        Equipos.eliminar(id_eq)
        ui.exito("Equipo eliminado.")


def menu_equipos() -> None:
    ui.ejecutar_menu("Equipos", [
        ("Listar / filtrar", _listar_equipos),
        ("Ver ficha", lambda: ui.mostrar_ficha(Equipos.obtener(ui.pedir_entero("ID del equipo")))),
        ("Registrar", _registrar_equipo),
        ("Modificar", _modificar_equipo),
        ("Cambiar estado (disponible / reparación)", _cambiar_estado_equipo),
        ("Dar de baja", _dar_baja_equipo),
        ("Eliminar", _eliminar_equipo),
    ])


# ================================================================ ASIGNACIÓN DE EQUIPOS (RF-03)
def _asignar_equipo() -> None:
    ui.mostrar_tabla(Equipos.listar("DISPONIBLE"), COLS_EQUIPO, vacio="No hay equipos disponibles.")
    id_eq = ui.pedir_entero("ID del equipo (también puede traspasar uno ya asignado)")
    id_emp = ui.pedir_entero("ID del empleado que lo recibe")
    AsignacionEquipos.asignar(id_eq, id_emp)
    ui.exito("Equipo asignado. El historial quedó registrado.")


def _devolver_equipo() -> None:
    id_eq = ui.pedir_entero("ID del equipo devuelto")
    AsignacionEquipos.devolver(id_eq)
    ui.exito("Devolución registrada; el equipo quedó DISPONIBLE.")


def menu_asignaciones() -> None:
    ui.ejecutar_menu("Asignación de equipos", [
        ("Asignar o traspasar equipo", _asignar_equipo),
        ("Registrar devolución", _devolver_equipo),
        ("Asignaciones vigentes", lambda: ui.mostrar_tabla(
            AsignacionEquipos.activas(),
            ["ID_EQUIPO", "TIPO", "EQUIPO", "NUMERO_SERIE", "EMPLEADO", "DEPARTAMENTO", "DIAS_ASIGNADO"])),
        ("Historial de un equipo", lambda: ui.mostrar_tabla(
            AsignacionEquipos.historial_equipo(ui.pedir_entero("ID del equipo")),
            ["EMPLEADO", "FECHA_INICIO", "FECHA_FIN", "SITUACION", "DIAS"])),
    ])


# ================================================================ LICENCIAS (RF-08, RF-09)
COLUMNAS_LICENCIA = ["ID_LICENCIA", "SOFTWARE", "PROVEEDOR", "FECHA_VENCIMIENTO", "DIAS_RESTANTES",
                     "CANTIDAD", "ASIGNADAS", "DISPONIBLES", "ESTADO_LICENCIA"]


def _listar_licencias() -> None:
    ui.mostrar_tabla(Licencias.listar(), COLUMNAS_LICENCIA)


def _licencias_por_vencer() -> None:
    dias = ui.pedir_entero("Días hacia adelante", actual=30)
    ui.mostrar_tabla(Licencias.por_vencer(dias), COLUMNAS_LICENCIA,
                     vacio=f"Ninguna licencia vence en los próximos {dias} días.")


def _pedir_cantidad(actual: int | None = None) -> int:
    while True:
        cantidad = ui.pedir_entero("Cantidad de puestos", actual=actual)
        if cantidad and cantidad > 0:
            return cantidad
        ui.aviso("La cantidad debe ser mayor que cero.")


def _registrar_licencia() -> None:
    software = ui.pedir_texto("Software")
    proveedor = ui.pedir_texto("Proveedor")
    clave = ui.pedir_texto("Clave de activación")
    vence = ui.pedir_fecha("Fecha de vencimiento")
    cantidad = _pedir_cantidad()
    nuevo = Licencias.registrar(software, proveedor, clave, vence, cantidad)
    ui.exito(f"Licencia registrada con id {nuevo}.")


def _modificar_licencia() -> None:
    id_licencia = ui.pedir_entero("ID de la licencia")
    actual = Licencias.obtener(id_licencia)
    if not actual:
        ui.aviso("La licencia no existe.")
        return
    print("  (ENTER conserva el valor actual)")
    software = ui.pedir_texto("Software", actual=actual["SOFTWARE"])
    proveedor = ui.pedir_texto("Proveedor", actual=actual["PROVEEDOR"])
    clave = ui.pedir_texto("Clave de activación", actual=actual["CLAVE"])
    vence = ui.pedir_fecha("Fecha de vencimiento", actual=actual["FECHA_VENCIMIENTO"].date())
    cantidad = _pedir_cantidad(actual["CANTIDAD"])
    Licencias.modificar(id_licencia, software, proveedor, clave, vence, cantidad)
    ui.exito("Licencia actualizada.")


def _eliminar_licencia() -> None:
    id_licencia = ui.pedir_entero("ID de la licencia")
    if ui.confirmar("¿Eliminar definitivamente? Solo funciona si no tiene puestos asignados"):
        Licencias.eliminar(id_licencia)
        ui.exito("Licencia eliminada.")


def _asignar_licencia() -> None:
    _listar_licencias()
    id_licencia = ui.pedir_entero("ID de la licencia")
    destino = ui.pedir_opcion("Asignar a", ("EMPLEADO", "EQUIPO"))
    if destino == "EMPLEADO":
        id_empleado = ui.pedir_entero("ID del empleado")
        AsignacionLicencias.asignar_a_empleado(id_licencia, id_empleado)
    else:
        id_equipo = ui.pedir_entero("ID del equipo")
        AsignacionLicencias.asignar_a_equipo(id_licencia, id_equipo)
    ui.exito("Puesto de licencia asignado.")


def _ver_puestos() -> None:
    id_licencia = ui.pedir_entero("ID de la licencia (ENTER = todas)", obligatorio=False)
    ui.mostrar_tabla(AsignacionLicencias.listar(id_licencia),
                     ["ID_ASIG_LICENCIA", "SOFTWARE", "DESTINO", "ASIGNADA_A", "FECHA_ASIGNACION",
                      "FECHA_VENCIMIENTO"], vacio="No hay puestos asignados.")


def _revocar_puesto() -> None:
    _ver_puestos()
    id_asignacion = ui.pedir_entero("ID de la asignación a revocar")
    if ui.confirmar("¿Revocar ese puesto?"):
        AsignacionLicencias.revocar(id_asignacion)
        ui.exito("Puesto revocado.")


def _revocar_vencidas() -> None:
    if ui.confirmar("¿Liberar todos los puestos de licencias vencidas?"):
        total = AsignacionLicencias.revocar_vencidas()
        ui.exito(f"Se liberaron {total} puesto(s).")


def menu_licencias() -> None:
    ui.ejecutar_menu("Licencias de software", [
        ("Listar licencias", _listar_licencias),
        ("Licencias por vencer (RF-09)", _licencias_por_vencer),
        ("Registrar licencia", _registrar_licencia),
        ("Modificar licencia", _modificar_licencia),
        ("Eliminar licencia", _eliminar_licencia),
        ("Asignar a empleado o equipo (RF-08)", _asignar_licencia),
        ("Ver puestos asignados", _ver_puestos),
        ("Revocar un puesto", _revocar_puesto),
        ("Liberar puestos de licencias vencidas", _revocar_vencidas),
    ])


# ================================================================ TICKETS
def menu_tickets(sesion: Sesion) -> None:
    opciones = [
        ("Consultar con filtros", mt.filtrar_tickets),
        ("Ver detalle", mt.ver_detalle),
        ("Sin asignar", mt.tickets_sin_asignar),
        ("Asignar técnico", mt.asignar_tecnico),
        ("Asignación automática por carga", mt.asignacion_automatica),
        ("Cambiar estado", lambda: mt.cambiar_estado(sesion)),
        ("Crear ticket a nombre de un empleado", lambda: mt.crear_ticket(sesion, para_otro=True)),
        ("Modificar ticket", lambda: mt.modificar_ticket(sesion)),
        ("Eliminar ticket creado por error", mt.eliminar_ticket),
    ]
    if sesion.es_tecnico:
        opciones.append(("Agregar comentario de seguimiento", lambda: mt.agregar_comentario(sesion)))
    ui.ejecutar_menu("Tickets", opciones)


# ================================================================ REPORTES (RF-10, RF-11)
NOMBRES_REPORTE = {
    "TECNICOS": "Tickets por técnico",
    "ESTADOS": "Tickets por estado",
    "RESOLUCION": "Tiempo promedio de resolución",
    "EQUIPOS_DEPARTAMENTO": "Equipos por departamento",
    "LICENCIAS_VENCER": "Licencias próximas a vencer",
}


def _elegir_reporte() -> tuple[str, int]:
    nombre = ui.pedir_opcion("Reporte", list(NOMBRES_REPORTE.values()))
    codigo = next(c for c, n in NOMBRES_REPORTE.items() if n == nombre)
    dias = ui.pedir_entero("Días hacia adelante", actual=30) if codigo == "LICENCIAS_VENCER" else 30
    return codigo, dias


def _ver_reporte() -> None:
    codigo, dias = _elegir_reporte()
    resultado = Reportes.generar(codigo, dias)
    columnas = [c for c in resultado.columnas if not c.startswith("ID_")]
    ui.titulo(NOMBRES_REPORTE[codigo])
    ui.mostrar_tabla(resultado, columnas, vacio="El reporte no tiene datos.")
    if resultado.filas and ui.confirmar("¿Exportar este reporte a CSV?"):
        _guardar_csv(codigo, dias)


def _guardar_csv(codigo: str, dias: int) -> None:
    from datetime import date

    sugerido = f"reporte_{codigo.lower()}_{date.today():%Y%m%d}.csv"
    ruta = ui.pedir_texto("Archivo destino", actual=sugerido)
    filas = Reportes.exportar_csv(codigo, ruta, dias)
    ui.exito(f"Se guardaron {filas} fila(s) en {ruta}")


def _exportar_reporte() -> None:
    codigo, dias = _elegir_reporte()
    _guardar_csv(codigo, dias)


def menu_reportes() -> None:
    ui.ejecutar_menu("Reportes", [
        ("Ver un reporte (RF-10)", _ver_reporte),
        ("Exportar un reporte a CSV (RF-11)", _exportar_reporte),
    ])


# ================================================================ PANEL
def panel_resumen() -> None:
    datos = Panel.resumen()
    ui.titulo("Panel de soporte TI")
    print(f"  Tickets abiertos ............ {datos['abiertos']}")
    print(f"    de ellos sin técnico ...... {datos['sin_asignar']}")
    print(f"  Tickets en proceso .......... {datos['en_proceso']}")
    print(f"  Pendientes CRÍTICOS ......... {datos['criticos']}")
    print(f"  Promedio de resolución ...... {datos['promedio_horas'] or 0:.2f} h")
    print(f"  Equipos disponibles ......... {datos['equipos_disponibles']}")
    print(f"  Licencias por vencer (30 d) . {datos['licencias_por_vencer']}")
    print("\n  Carga por técnico:")
    ui.mostrar_tabla(Panel.tickets_por_tecnico(),
                     ["TECNICO", "TOTAL", "ABIERTOS", "EN_PROCESO", "RESUELTOS", "CERRADOS", "PROMEDIO_HORAS"])


def menu_principal(sesion: Sesion, cambiar_contrasena) -> None:
    ui.ejecutar_menu(f"Administrador de TI - {sesion.nombre}", [
        ("Panel resumen", panel_resumen),
        ("Departamentos", ui.submenu(menu_departamentos)),
        ("Empleados", ui.submenu(lambda: menu_empleados(sesion))),
        ("Técnicos", ui.submenu(menu_tecnicos)),
        ("Equipos", ui.submenu(menu_equipos)),
        ("Asignación de equipos", ui.submenu(menu_asignaciones)),
        ("Licencias", ui.submenu(menu_licencias)),
        ("Reportes", ui.submenu(menu_reportes)),
        ("Tickets", ui.submenu(lambda: menu_tickets(sesion))),
        ("Cambiar mi contraseña", cambiar_contrasena),
    ])
