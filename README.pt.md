# GridPin — geocodificação offline

*Tradução automática; em caso de dúvida, vale o [README em inglês](README.md).*

O GridPin transforma endereços em coordenadas e coordenadas em endereços **no seu próprio computador ou servidor**. Cada país
é um único arquivo de dados («folha»): você o baixa uma vez e, depois disso, nenhuma consulta sai da sua máquina. Sem chave de
API, sem limite de requisições, sem importar um banco de dados. O motor é escrito em Rust e é Apache-2.0.

## Início rápido

```console
$ pip install gridpin gridpin-mcp
$ gridpin-fetch br    # folha do Brasil; é conferida com a versão assinada e imprime o caminho
```

```python
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("br")))
g.geocode("Avenida Paulista 1578, São Paulo", 1)    # endereço → coordenadas
g.reverse(-23.5621, -46.6557, 1)                    # coordenadas → endereço mais próximo, com distance_m
```

Na linha de comando:

```console
$ gridpin query "$(gridpin-fetch br)" "Avenida Paulista 1578, São Paulo" -k 1
```

Cada resposta diz até onde chega (`precision`: casa, rua, cidade…), traz a `confidence` e um indicador `weak`, que é
verdadeiro quando vale conferir a resposta antes de usá-la.

## Mais

- Servidor local compatível com o Nominatim: [gridpin serve](https://gridpin.dev/from/github/geocoding-server)
- Arquivos CSV: [geocodificar uma planilha sem chave de API](https://gridpin.dev/from/github/geocode-csv)
- A página do Brasil: <https://gridpin.dev/from/github/geocoding-brazil>; a lista de países: <https://gridpin.dev/from/github/countries>
- Documentação completa (em inglês): <https://gridpin.dev/from/github/docs>

Outros idiomas: [Español](README.es.md) · [Deutsch](README.de.md) · [English](README.md)

Licença: Apache-2.0, veja [LICENSE](LICENSE). Dados e atribuições: [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
