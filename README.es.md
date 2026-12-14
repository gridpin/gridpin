# GridPin — geocodificación sin conexión

*Traducción automática; ante cualquier duda, vale el [README en inglés](README.md).*

GridPin convierte direcciones en coordenadas y coordenadas en direcciones **en tu propio ordenador o servidor**. Cada país es
un solo archivo de datos («hoja»): lo descargas una vez y, a partir de ahí, ninguna consulta sale de tu máquina. Sin clave de
API, sin límite de peticiones, sin importar una base de datos. El motor está escrito en Rust y es Apache-2.0.

## Inicio rápido

```console
$ pip install gridpin gridpin-mcp
$ gridpin-fetch es    # hoja de España; se comprueba contra la versión firmada e imprime su ruta
```

```python
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("es")))
g.geocode("Calle de Alcalá 42, Madrid", 1)    # dirección → coordenadas
g.reverse(40.4184, -3.6966, 1)                # coordenadas → dirección más cercana, con distance_m
```

En la línea de comandos:

```console
$ gridpin query "$(gridpin-fetch es)" "Calle de Alcalá 42, Madrid" -k 1
```

Cada respuesta indica hasta dónde llega (`precision`: casa, calle, ciudad…), su `confidence` y un indicador `weak`, que vale
verdadero cuando conviene comprobar la respuesta antes de usarla.

## Más

- Servidor local compatible con Nominatim: [gridpin serve](https://gridpin.dev/from/github/geocoding-server)
- Archivos CSV: [geocodificar una hoja de cálculo sin clave de API](https://gridpin.dev/from/github/geocode-csv)
- Esta página de España: <https://gridpin.dev/from/github/geocoding-spain>; la lista de países: <https://gridpin.dev/from/github/countries>
- Documentación completa (en inglés): <https://gridpin.dev/from/github/docs>

Otros idiomas: [Português](README.pt.md) · [Deutsch](README.de.md) · [English](README.md)

Licencia: Apache-2.0, véase [LICENSE](LICENSE). Datos y atribuciones: [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
