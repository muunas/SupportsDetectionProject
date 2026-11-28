# Support Detection Project

Screener personal de **soportes** sobre velas semanales. Descarga los datos
históricos de una lista de tickers, detecta los mínimos relevantes que siguen
vigentes, calcula la distancia porcentual al precio actual y muestra los que
están dentro del rango configurado. Incluye además una calculadora de niveles
DCA y un resumen de variaciones porcentuales por sesión.

## Características

- Detección de soportes mediante pivotes mínimos no perforados posteriormente.
- Distancias porcentuales al precio actual con filtro por rango máximo.
- Gráficos de velas semanales (PNG) con los soportes dibujados.
- Calculadora DCA que reparte siempre el mismo número de acciones por nivel y
  mantiene el riesgo total por debajo de la apuesta (truncado a 3 decimales).
- Consola con colores, tablas y barras de progreso (desactivables).
- Configuración persistente en `config.json` y lista de tickers en JSON.

## Estructura del proyecto

```
src/
├── main.py                     # punto de entrada fino (compatibilidad y PyInstaller)
└── supports_detector/
    ├── __main__.py             # python -m supports_detector
    ├── config.py               # rutas, Settings y ConfigStore
    ├── core/                   # lógica pura, sin consola
    │   ├── models.py           # dataclasses del dominio
    │   ├── fetcher.py          # descarga y remuestreo semanal
    │   ├── supports.py         # detección de pivotes
    │   ├── quotes.py           # precios actuales con caché
    │   ├── distance.py         # distancias porcentuales
    │   ├── filtering.py        # filtro por rango máximo
    │   ├── calculator.py       # calculadora DCA
    │   ├── percentage.py       # variaciones de la última sesión
    │   └── screener.py         # orquestación del screener
    ├── cli/                    # capa de consola
    │   ├── app.py              # Application + argparse
    │   ├── commands.py         # registro de comandos
    │   ├── prompts.py          # lectura validada de datos
    │   └── views.py            # salida con formato
    └── ui/                     # presentación reutilizable
        ├── theme.py            # paleta ANSI y símbolos
        ├── console.py          # banners, tablas, barras, prompts
        ├── logging_setup.py    # logging coloreado
        └── charts.py           # gráficos con matplotlib/mplfinance
tests/                          # pruebas con unittest (sin red)
```

## Instalación

```bash
python -m venv .venv
.\.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## Uso

```bash
python src/main.py              # menú interactivo
python src/main.py supports     # screener completo
python src/main.py pctchanges   # variaciones de la última sesión
python src/main.py dca          # calculadora DCA
python src/main.py config       # muestra la configuración
python src/main.py clean        # borra los gráficos generados
```

También se puede lanzar como módulo (desde `src`):

```bash
cd src
python -m supports_detector --help
```

### Opciones disponibles

| Opción | Descripción |
| --- | --- |
| `--tickers RUTA` | Archivo de tickers alternativo (JSON) |
| `--years N` | Años de histórico a analizar |
| `--max-pct PCT` | Distancia máxima (%) al soporte |
| `--window N` | Velas a cada lado para validar un pivote |
| `--viz` / `--no-viz` | Activa o desactiva la generación de gráficos |
| `-v` / `--verbose` | Mensajes de depuración |
| `-q` / `--quiet` | Solo errores |
| `--no-color` | Salida sin colores |
| `--version` | Versión de la aplicación |

Los cambios de `--years`, `--max-pct`, `--window` y `--viz/--no-viz` se guardan
en `config.json`, igual que los comandos `set_years`, `set_max_pct`,
`set_window`, `viz_on` y `viz_off` del menú.

### Comandos del menú interactivo

| Comando | Alias | Acción |
| --- | --- | --- |
| `supports` | `soportes`, `s` | Analiza los soportes de todos los tickers |
| `pctchanges` | `cambios`, `pct` | Variaciones porcentuales de la última sesión |
| `dca` | `calculadora` | Calculadora de niveles DCA |
| `set_years` / `set_window` / `set_max_pct` | — | Ajustan los parámetros de análisis |
| `viz_on` / `viz_off` | — | Activan o desactivan los gráficos |
| `edit_tickers` | `editar` | Abre el archivo de tickers en el editor |
| `config` | `status`, `cfg` | Muestra la configuración actual |
| `clean_supports` | `limpiar`, `clean` | Borra los PNG de `InRangeSupports` |
| `help` | `menu`, `ayuda`, `?` | Muestra la ayuda |
| `exit` | `salir`, `quit`, `q` | Sale del programa |

## Archivos de configuración

`config.json` (en la raíz del proyecto):

```json
{
  "ruta_ticker": "C:\\ruta\\a\\ticker.json",
  "settings": {
    "years": 3,
    "max_pct": 5.0,
    "window": 2,
    "visualizer": true
  }
}
```

Lista de tickers (`ticker.json`):

```json
{
  "tickers": ["AAPL", "MSFT", "GOOGL"]
}
```

Si no se indica ruta, se busca `tickers.json` en la raíz del proyecto y en el
directorio de trabajo actual.

## Variables de entorno

| Variable | Efecto |
| --- | --- |
| `NO_COLOR` | Desactiva los colores (https://no-color.org) |
| `FORCE_COLOR` / `SD_COLOR` | Fuerza los colores aunque la salida no sea una TTY |
| `SUPPORTS_DETECTOR_CONFIG` | Ruta alternativa para `config.json` |

## Pruebas

```bash
python -m unittest discover -s tests -t . -v
```

Las pruebas no acceden a la red: usan clientes simulados para las cotizaciones.

## Empaquetado

```bash
pyinstaller SupportsDetector.spec
```

El ejecutable se genera en `dist/SupportsDetector.exe` y resuelve `config.json`,
la lista de tickers y la carpeta `InRangeSupports` junto al binario.

## Tecnologías

- **Python 3.10+** (se usa sintaxis de uniones `X | None` y `slots=True`).
- **pandas** para el tratamiento de series temporales.
- **yahooquery** como fuente de datos de mercado.
- **matplotlib + mplfinance** para los gráficos de velas semanales.
- **argparse**, `dataclasses` y `logging` de la biblioteca estándar.

