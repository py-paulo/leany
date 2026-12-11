# API

API Flask que lê as citações gravadas pelo scraping e dispara uma nova coleta.

`POST /scraping` cria um id, guarda a execução no banco e inicia o job **_scraping_**, dependendo da estratégia selecionada o job pode ser disparado na mesma instância, localmente ou remotamente. O job envia o andamento por WebSocket para `ws://<host>:8765`. A API grava cada atualização. `GET /scraping/<id>` lê esse registro.

A documentação interativa está em `/docs`.

## Executar

Crie `web/.env` a partir de `.env.example`. `SQLITE_PATH`, `PYTHON_PATH` e `PROJECT_ROOT` são obrigatórios. Rode de dentro desta pasta:

```bash
python index.py
```

A API sobe em `http://127.0.0.1:5000`.

`PYTHON_PATH` e `PROJECT_ROOT` apontam para o interpretador e para a pasta `scraping`. No exemplo, os caminhos são relativos a esta pasta.

## Rotas

| Método | Rota | Uso |
|---|---|---|
| `GET` | `/quotes` | Lista com `page`, `per_page` (máximo 5), `author`, `tag`, `q`, `sort` e `order` |
| `GET` | `/quotes/<hash>` | Uma citação pelo MD5 do texto |
| `POST` | `/scraping` | Inicia uma coleta |
| `GET` | `/scraping/<id>` | Status da coleta |
| `GET` | `/health` | Métricas Prometheus. Com `Accept: application/json`, checagem do banco |
| `GET` | `/docs` | Swagger |

`STORAGE` precisa ser o mesmo do scraping, e o SQLite ou o MongoDB precisam ser o mesmo banco. O exemplo aponta para `../scraping/data/quotes.db`.

## Variáveis

| Variável | Uso |
|---|---|
| `STORAGE` | `sqlite` ou `mongodb` |
| `SQLITE_PATH` | Arquivo do scraping |
| `MONGODB_URI`, `MONGODB_DATABASE` | Usados quando `STORAGE=mongodb` |
| `JOB_STRATEGY` | `local` inicia o job nesta máquina |
| `PYTHON_PATH` | Interpretador usado para o job |
| `PROJECT_ROOT` | Pasta `scraping` |
| `WEBSOCKET_HOST`, `WEBSOCKET_PORT` | Servidor de status |

## Testes

```bash
python -m unittest
```
