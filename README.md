# Coleta de citações

Projeto responsável por consultar e armazenar frases de [quotes.toscrape.com](https://quotes.toscrape.com). `/scraping` é um _job_ que faz o _scraping_ do site e armazena ele em um banco de dados. Já o `/web/` é uma _rest api_ que permite a execução remota do _job_ scraping, que se comunica com ela, devolvendo _status_ de execução, ao mesmo tempo que também disponibiliza os dados já coletados.

A função de _web scraping_ foi separada da API que disponibiliza os dados por se tratar de responsabilidades diferentes, flexibilizando o seu uso. Dessa forma a coleta pode ser executada em uma plataforma diferente da que está a API, para que também possa ser agendada. Ambas podem funcionar em conjunto e separadamente, uma não compromete o funcionamento total da outra.

```text
POST /scraping
    |
    v
web inicia scraping
    |
    +--> WebSocket ws://<host>:8765  -->  status da execução
    |
    +--> banco compartilhado  -->  GET /quotes e GET /scraping/:id
```

> Se o WebSocket não estiver disponível, o job grava o status direto no banco. A consulta em `GET /scraping/:id` continua funcionando.

![Arquitetura](./.assets/arquitetura.png)

## O que precisa

- Python 3.11 ou superior
- Acesso à internet para o site de teste
- MongoDB local apenas se `STORAGE=mongodb`

Na raiz das pastas `./scraping`e `./web`:

```bash
pip install -r requirements.txt
```

## Como executar local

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

> Os comandos precisam ser executados de dentro de cada pasta. Os imports são locais ao diretório.

## Como executar com Docker

1. Copie os exemplos de ambiente e preencha o login do scraping:

```bash
copy scraping/.env.example scraping/.env
copy web/.env.example web/.env
```

2. Usando `docker compose`:

```bash
docker compose up --build -d
```

As aplicações estaram disponíveis nas URLs _default_:

* [rest api](http://localhost:5000/health)
* [prometheus](http://localhost:9090/)
* [grafana](http://localhost:3000/)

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

## Arquitetura

A coleta e a API são processos separados que compartilham o mesmo banco. 

A sequência da coleta fica em `ScrapeWorkflow.run`: autenticar, buscar a página, extrair as citações, gravar, avançar a paginação e, no fim, fazer logout. Esse é o Template Method. Cada etapa que depende do site ou da infraestrutura é uma Strategy, trocada na montagem do fluxo:

| Abstração | Implementação atual | O que se substitui |
|---|---|---|
| `HttpClient` | `requests` | Cliente HTTP e sessão |
| `HtmlParser` | BeautifulSoup | Leitura do HTML |
| `LoginStrategy` | Login com CSRF em quotes.toscrape.com | Autenticação de outro site |
| `QuoteParser` | Frase, autor e tags | Mapeamento se o HTML mudar |
| `PaginationStrategy` | Link da próxima página | Regra de paginação |
| `QuoteStorage` | SQLite ou MongoDB, via `STORAGE` | Onde as citações são gravadas |
| `ScrapingJob` | Processo local na mesma máquina | Outra forma de disparo, como Lambda, EventBridge ou ECS |
| `QuoteRepository` | SQLite ou MongoDB, via `STORAGE` | Leitura usada pela API |

A API segue o MVC: o controller recebe a rota, o repositório acessa o banco e a view devolve JSON. O contrato de `ScrapingJob.start` é o mesmo para qualquer forma de disparo.

## Limitações conhecidas

* Não existe execução paralela ou multithreading a nível de código de aplicação.

## Possíveis melhorias futuras

* Tratamento de campos na URL da API para não ficarem vulneráveis a ataques como XSS.
* Limite de requisições na rota POST do `/scraping/`.
* Autenticação com _token_ para a API.
* Segregação de bancos, para um armazenar dados da execução e outro os dados coletados.
