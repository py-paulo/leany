# Scraping

Coleta as citações de `https://quotes.toscrape.com`.

O fluxo faz login, mantém a sessão, percorre as páginas e grava cada frase uma vez.

O banco pode ser SQLite ou MongoDB, escolhido em `STORAGE`.

## Executar

Crie `scraping/.env` a partir de `.env.example`. `username`, `password` e as variáveis de tempo são obrigatórias. Rode de dentro desta pasta:

```bash
pip install -r requirements.txt
python index.py
```

## Variáveis

| Variável | Uso |
|---|---|
| `username`, `password` | Login no site |
| `URL_BASE` | Endereço do site |
| `TIMEOUT_RETRIES`, `TIMEOUT_BASE_DELAY` | Novas tentativas após timeout, com espera em dobro |
| `AUTH_RETRIES`, `AUTH_INTERVAL` | Novas tentativas de login, com espera fixa |
| `REQUEST_INTERVAL` | Espera entre requisições. `0` não espera e não registra a pausa |
| `STORAGE` | `sqlite` ou `mongodb` |
| `SQLITE_PATH` | Arquivo SQLite, relativo a esta pasta |
| `MONGODB_URI`, `MONGODB_DATABASE` | Conexão usada quando `STORAGE=mongodb` |

O site de teste abre sessão para qualquer usuário preenchido. O login só falha quando a resposta não traz a sessão autenticada.

## Testes

```bash
python -m unittest
```
