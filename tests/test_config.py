"""Pruebas de la configuración persistente y del archivo de tickers."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from supports_detector.config import (
    CLAVE_RUTA_TICKERS,
    CLAVE_SETTINGS,
    ConfigStore,
    Settings,
    cargar_tickers,
)


class TestSettings(unittest.TestCase):
    def test_valores_por_defecto(self) -> None:
        settings = Settings()

        self.assertEqual(settings.años, 3)
        self.assertEqual(settings.max_pct, 5.0)
        self.assertEqual(settings.ventana, 2)
        self.assertTrue(settings.visualizador)

    def test_desde_dict_ignora_valores_corruptos(self) -> None:
        settings = Settings.desde_dict(
            {"years": "muchos", "max_pct": None, "window": -1, "visualizer": "sí"}
        )

        self.assertEqual(settings.años, 3)
        self.assertEqual(settings.max_pct, 5.0)
        # ``-1`` es un entero válido: la validación de rangos vive en la CLI.
        self.assertEqual(settings.ventana, -1)
        self.assertTrue(settings.visualizador)

    def test_desde_dict_con_datos_no_dict(self) -> None:
        self.assertEqual(Settings.desde_dict(["a"]), Settings())

    def test_ida_y_vuelta(self) -> None:
        original = Settings(años=7, max_pct=2.5, ventana=3, visualizador=False)

        recuperado = Settings.desde_dict(original.a_dict())

        self.assertEqual(recuperado, original)
        self.assertEqual(
            set(original.a_dict()),
            {"years", "max_pct", "window", "visualizer"},
        )


class TestConfigStore(unittest.TestCase):
    def test_guardar_y_recargar_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "config.json"
            store = ConfigStore(ruta)
            store.guardar_settings(Settings(años=5, max_pct=3.0, ventana=4, visualizador=False))

            recargado = ConfigStore(ruta)

            self.assertEqual(
                recargado.cargar_settings(),
                Settings(años=5, max_pct=3.0, ventana=4, visualizador=False),
            )

    def test_conserva_claves_desconocidas(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "config.json"
            ruta.write_text(json.dumps({"otra_clave": 42}), encoding="utf-8")

            store = ConfigStore(ruta)
            store.guardar_ruta_tickers(Path("tickers.json"))
            store.guardar_settings(Settings(años=2))

            datos = json.loads(ruta.read_text(encoding="utf-8"))
            self.assertEqual(datos["otra_clave"], 42)
            self.assertEqual(datos[CLAVE_RUTA_TICKERS], "tickers.json")
            self.assertEqual(datos[CLAVE_SETTINGS]["years"], 2)

    def test_ruta_tickers_por_defecto_es_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            store = ConfigStore(Path(temporal) / "config.json")
            self.assertIsNone(store.ruta_tickers())

    def test_config_corrupta_no_rompe(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "config.json"
            ruta.write_text("{no es json", encoding="utf-8")

            store = ConfigStore(ruta)

            self.assertEqual(store.cargar_settings(), Settings())
            self.assertIsNone(store.ruta_tickers())


class TestCargarTickers(unittest.TestCase):
    def test_normaliza_y_elimina_duplicados(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "tickers.json"
            ruta.write_text(
                json.dumps({"tickers": ["aapl", " AAPL ", "msft", "", 7]}),
                encoding="utf-8",
            )

            self.assertEqual(cargar_tickers(ruta), ["AAPL", "MSFT"])

    def test_archivo_inexistente(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            with self.assertRaises(ValueError):
                cargar_tickers(Path(temporal) / "no_existe.json")

    def test_formato_invalido(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "tickers.json"

            ruta.write_text(json.dumps(["AAPL"]), encoding="utf-8")
            with self.assertRaises(ValueError):
                cargar_tickers(ruta)

            ruta.write_text(json.dumps({"tickers": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                cargar_tickers(ruta)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
