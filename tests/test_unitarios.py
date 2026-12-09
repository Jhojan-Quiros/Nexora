"""Pruebas unitarias que NO necesitan Oracle.

Ejecutar desde la carpeta del proyecto, con el entorno virtual activo:
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import csv
import os
import re
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

import oracledb

from app.db.conexion import ErrorBaseDatos, ErrorNegocio, Resultado, _traducir_error
from app.servicios import soporte
from app.servicios.soporte import Reportes, Seguridad, Sesion
from app.ui.utilidades import _formatear

RAIZ = Path(__file__).resolve().parent.parent


class _ErrorFalso:
    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message


class PruebasConexion(unittest.TestCase):
    def test_resultado(self):
        r = Resultado(["ID", "NOMBRE"], [(1, "Ana"), (2, "Luis")])
        self.assertEqual(len(r), 2)
        self.assertEqual(r.primero(), {"ID": 1, "NOMBRE": "Ana"})
        self.assertEqual(r.como_diccionarios()[1]["NOMBRE"], "Luis")
        self.assertIsNone(Resultado([], []).primero())

    def test_error_de_negocio(self):
        exc = oracledb.DatabaseError(_ErrorFalso(20003, "ORA-20003: El equipo está asignado.\nORA-06512: línea 4"))
        traducido = _traducir_error(exc)
        self.assertIsInstance(traducido, ErrorNegocio)
        self.assertEqual(str(traducido), "El equipo está asignado.")

    def test_error_tecnico_con_mensaje_amigable(self):
        traducido = _traducir_error(oracledb.DatabaseError(_ErrorFalso(2292, "ORA-02292: integrity constraint")))
        self.assertIsInstance(traducido, ErrorBaseDatos)
        self.assertIn("No se puede eliminar", str(traducido))

    def test_error_tecnico_desconocido(self):
        traducido = _traducir_error(oracledb.DatabaseError(_ErrorFalso(904, "ORA-00904: invalid identifier")))
        self.assertIsInstance(traducido, ErrorBaseDatos)
        self.assertIn("ORA-00904", str(traducido))


class PruebasServicios(unittest.TestCase):
    def test_sesion_roles(self):
        admin = Sesion(1, "Ana", "ana", "ADMIN", "TI", None)
        tecnico = Sesion(2, "Luis", "lmora", "TECNICO", "TI", 7)
        self.assertTrue(admin.es_admin)
        self.assertFalse(admin.es_tecnico)
        self.assertTrue(tecnico.es_tecnico)

    def test_cambiar_contrasena_exige_la_actual(self):
        with self.assertRaises(ErrorNegocio):
            Seguridad.cambiar_contrasena(1, "", "NuevaClave2026")

    def test_exportar_csv(self):
        datos = Resultado(["TECNICO", "PROMEDIO_HORAS", "FECHA"],
                          [("Luis Mora", 24.0, datetime(2026, 12, 8)), ("Ana", None, date(2026, 1, 5))])
        with tempfile.TemporaryDirectory() as carpeta, \
                mock.patch.object(soporte.Reportes, "generar", return_value=datos):
            ruta = os.path.join(carpeta, "reporte.csv")
            filas = Reportes.exportar_csv("TECNICOS", ruta)
            with open(ruta, encoding="utf-8-sig", newline="") as archivo:
                contenido = list(csv.reader(archivo, delimiter=";"))
        self.assertEqual(filas, 2)
        self.assertEqual(contenido[0], ["TECNICO", "PROMEDIO_HORAS", "FECHA"])
        self.assertEqual(contenido[1], ["Luis Mora", "24,00", "08/12/2026"])
        self.assertEqual(contenido[2], ["Ana", "", "05/01/2026"])


class PruebasConsola(unittest.TestCase):
    def test_formatear(self):
        self.assertEqual(_formatear(None), "-")
        self.assertEqual(_formatear(datetime(2026, 12, 8, 14, 30)), "08/12/2026 14:30")
        self.assertEqual(_formatear(date(2026, 12, 8)), "08/12/2026")
        self.assertEqual(_formatear(3.14159), "3.14")
        self.assertTrue(_formatear("x" * 50).endswith("…"))


class PruebasScriptsSQL(unittest.TestCase):
    """Revisa que los scripts declaren los objetos que pide el proyecto."""

    @staticmethod
    def _leer(*nombres: str) -> str:
        return "\n".join((RAIZ / "database" / n).read_text(encoding="utf-8") for n in nombres)

    def _especificaciones(self) -> str:
        texto = self._leer("03_paquetes_base.sql", "04_paquetes_catalogos.sql",
                           "05_paquetes_operacion.sql", "06_paquete_reportes.sql")
        specs = re.findall(r"CREATE OR REPLACE PACKAGE (?!BODY)\w+ AS(.*?)END \w+;", texto, re.S | re.I)
        self.assertEqual(len(specs), 12, "deben existir 12 paquetes")
        return "\n".join(specs)

    def test_procedimientos_y_funciones(self):
        specs = re.sub(r"--.*", "", self._especificaciones())
        self.assertEqual(len(re.findall(r"^\s*PROCEDURE\s", specs, re.M)), 27)
        self.assertEqual(len(re.findall(r"^\s*FUNCTION\s", specs, re.M)), 20)

    def test_tablas_vistas_y_triggers(self):
        self.assertEqual(len(re.findall(r"^CREATE TABLE", self._leer("01_tablas.sql"), re.M)), 9)
        self.assertEqual(len(re.findall(r"^CREATE OR REPLACE VIEW", self._leer("02_vistas.sql"), re.M)), 12)
        self.assertEqual(len(re.findall(r"^CREATE OR REPLACE TRIGGER", self._leer("07_triggers.sql"), re.M)), 7)

    def test_instalador_incluye_todos_los_scripts(self):
        instalador = self._leer("instalar.sql")
        for numero in range(1, 9):
            self.assertRegex(instalador, rf"@@0{numero}_\w+\.sql")


if __name__ == "__main__":
    unittest.main()
