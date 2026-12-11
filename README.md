# Coleta de citações

Dois programas Python leem e publicam as frases de [quotes.toscrape.com](https://quotes.toscrape.com).

O serviço em `scraping` entra no site, guarda a sessão, percorre as páginas e grava as citações. O serviço em `web` expõe esses dados numa API REST e dispara uma nova coleta.

```text
POST /scraping
    |
    v
web inicia job.py (scraping)
    |
    +--> WebSocket ws://127.0.0.1:8765  -->  status da execução
    |
    +--> banco compartilhado  -->  GET /quotes e GET /scraping/:id
```

Se o WebSocket não estiver disponível, o job grava o status direto no banco. A consulta em `GET /scraping/:id` continua funcionando.

## O que precisa

- Python 3.11 ou superior
- Acesso à internet para o site de teste
- MongoDB local apenas se `STORAGE=mongodb`

Na raiz do repositório:

```bash
pip install -r requirements.txt
```

## Como executar

1. Copie os exemplos de ambiente e preencha o login do scraping:

```bash
copy scraping/.env.example scraping/.env
copy web/.env.example web/.env
```

2. Em um terminal, suba a API a partir da pasta `web`:

```bash
cd web
python index.py
```

A API fica em `http://127.0.0.1:5000`. A documentação interativa fica em `http://127.0.0.1:5000/docs`.

3. Dispare uma coleta:

```bash
curl -X POST http://127.0.0.1:5000/scraping
```

A resposta traz o `id`. Consulte o andamento em `http://127.0.0.1:5000/scraping/<id>`.

Para rodar a coleta sem a API, em outro terminal:

```bash
cd scraping
python index.py
```

Os comandos precisam ser executados de dentro de cada pasta. Os imports são locais ao diretório.

## Testes

```bash
cd scraping
python -m unittest

cd ../web
python -m unittest
```

Os testes não dependem do site externo.

## Consultas rápidas

```http
GET /quotes?page=1&per_page=5&author=Albert Einstein&tag=life&q=world&sort=author&order=asc
GET /quotes/<hash>
GET /health
```
Cada pasta tem o próprio guia: [scraping/README.md](scraping/README.md) e [web/README.md](web/README.md).
