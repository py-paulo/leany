# Desafio Técnico — Web Scraping e Processamento de Dados

## 1. Contextualização

Uma empresa precisa automatizar a coleta de informações disponibilizadas em uma plataforma web externa. Atualmente, esse processo é realizado manualmente, gerando retrabalho, inconsistências e dificuldades na atualização dos dados.

O objetivo deste desafio é desenvolver uma solução que automatize esse processo, contemplando autenticação, gerenciamento de sessão, extração de dados, navegação paginada, persistência e disponibilização das informações coletadas.

A solução deverá considerar boas práticas de desenvolvimento de software, segurança, manutenção, confiabilidade e tratamento de falhas.

## 2. Objetivo

Desenvolver uma aplicação responsável por realizar web scraping na plataforma:

**URL:** https://quotes.toscrape.com/

**URL de autenticação:** https://quotes.toscrape.com/login

A aplicação deverá realizar a autenticação automaticamente, percorrer todas as páginas disponíveis, extrair as informações, armazená-las em um banco de dados e disponibilizá-las por meio de uma API REST.

## 3. Requisitos funcionais

### RF01 — Autenticação

A aplicação deverá:

- Realizar autenticação automaticamente na plataforma.
- Identificar e tratar o CSRF Token utilizado no processo de autenticação.
- Gerenciar cookies e sessões.
- Validar se a autenticação foi realizada com sucesso.
- Manter a sessão autenticada durante todo o processo de coleta.
- Identificar possíveis falhas de autenticação.
- Utilizar credenciais configuráveis por variáveis de ambiente. É permitido utilizar credenciais fictícias aceitas pela plataforma de testes.

Não será permitido utilizar tokens ou cookies de autenticação previamente extraídos e inseridos manualmente no código. A autenticação é obrigatória mesmo que parte do conteúdo esteja publicamente acessível.

### RF02 — Extração de dados

A aplicação deverá coletar as seguintes informações:

- Texto da citação.
- Nome do autor.
- Tags associadas.
- URL da página do autor.
- URL do Goodreads, quando disponibilizada após a autenticação.
- Data e hora da coleta.

As informações deverão ser estruturadas e normalizadas antes da persistência.

### RF03 — Paginação

A aplicação deverá:

- Identificar a existência de páginas adicionais.
- Navegar automaticamente entre todas as páginas disponíveis.
- Extrair os registros de cada página.
- Identificar o término da paginação.
- Evitar processamento duplicado de páginas.

A quantidade de páginas não deverá ser definida de forma fixa no código. A solução deverá ser capaz de identificar dinamicamente o término da navegação.

### RF04 — Persistência de dados

As informações coletadas deverão ser armazenadas em um banco de dados.

A solução deverá:

- Possuir uma modelagem de dados adequada.
- Garantir a integridade das informações.
- Evitar registros duplicados.
- Permitir múltiplas execuções sem gerar inconsistências.
- Registrar a data da primeira coleta e da última atualização.

A escolha do banco de dados fica a critério do candidato.

### RF05 — API REST

A aplicação deverá disponibilizar uma API REST para gerenciamento e consulta das informações.

**Endpoints mínimos esperados:**

| Método | Endpoint | Descrição |
|---|---|---|
| POST | `/scraping` | Iniciar uma nova coleta |
| GET | `/scraping/:id` | Consultar o status de uma coleta |
| GET | `/quotes` | Listar citações coletadas |
| GET | `/quotes/:id` | Consultar uma citação |
| GET | `/health` | Verificar a disponibilidade da aplicação |

Os nomes das rotas poderão ser alterados, desde que as funcionalidades sejam preservadas.

### RF06 — Filtros e paginação da API

A listagem de citações deverá permitir:

- Paginação.
- Filtro por autor.
- Filtro por tag.
- Busca textual.
- Ordenação.

Os parâmetros recebidos deverão ser devidamente validados.

### RF07 — Controle de execução

A aplicação deverá registrar informações sobre cada execução do processo de scraping, incluindo:

- Identificador da execução.
- Data e hora de início.
- Data e hora de término.
- Status da execução.
- Quantidade de páginas processadas.
- Quantidade de registros encontrados.
- Quantidade de registros inseridos ou atualizados.
- Erros identificados durante o processamento.

## 4. Requisitos não funcionais

### RNF01 — Qualidade de código

A solução deverá apresentar:

- Código legível e organizado.
- Separação de responsabilidades.
- Componentes com responsabilidades bem definidas.
- Nomenclaturas claras e consistentes.
- Baixo acoplamento.
- Facilidade de manutenção e evolução.
- Aplicação de boas práticas de Clean Code.

A arquitetura escolhida deverá ser compatível com a complexidade da solução.

### RNF02 — Resiliência

A aplicação deverá considerar o tratamento de situações como:

- Indisponibilidade temporária da plataforma externa.
- Timeout de requisições.
- Falhas de conexão.
- Respostas HTTP inesperadas.
- Falhas de autenticação.
- Alterações inesperadas na estrutura do HTML.
- Falhas durante a paginação.
- Falhas na persistência dos dados.

Deverá existir uma estratégia de retry limitada para falhas temporárias, evitando tentativas infinitas e excesso de requisições.

### RNF03 — Segurança

A aplicação deverá:

- Utilizar variáveis de ambiente para configurações sensíveis.
- Não disponibilizar credenciais no código-fonte.
- Não expor tokens, senhas ou cookies nos logs.
- Validar os dados recebidos pela API.
- Respeitar limites razoáveis de requisições à plataforma externa.

### RNF04 — Logs

A aplicação deverá possuir logs que permitam acompanhar:

- Início e término da coleta.
- Status da autenticação.
- Processamento das páginas.
- Quantidade de registros coletados.
- Falhas e novas tentativas.
- Tempo de execução.

### RNF05 — Testes automatizados

A solução deverá possuir testes automatizados contemplando os principais fluxos da aplicação, especialmente:

- Autenticação.
- Extração e transformação de dados.
- Paginação.
- Tratamento de falhas.
- Prevenção de duplicidades.
- Consulta dos dados pela API.

Os testes deverão ser reproduzíveis e não depender exclusivamente da disponibilidade da plataforma externa.

### RNF06 — Containerização

A solução deverá ser disponibilizada utilizando Docker e Docker Compose.

Todos os serviços obrigatórios para execução da aplicação deverão ser configurados, permitindo sua inicialização de maneira simples e reproduzível.

## 5. Requisitos opcionais — Diferenciais

Os itens abaixo não são obrigatórios, mas serão considerados diferenciais técnicos durante a avaliação.

### 5.1. Observabilidade com Grafana

Implementar uma estrutura de observabilidade utilizando Grafana, integrado a ferramentas como Prometheus, Loki, Tempo ou OpenTelemetry.

O dashboard poderá apresentar indicadores como:

- Total de execuções realizadas.
- Execuções bem-sucedidas e com falha.
- Tempo médio de processamento.
- Quantidade de registros coletados.
- Quantidade de páginas processadas.
- Taxa de erros.
- Quantidade de retries.
- Latência das requisições externas.
- Consumo de CPU e memória.
- Disponibilidade da aplicação.

Também será considerado um diferencial disponibilizar os dashboards previamente configurados no ambiente Docker Compose.

### 5.2. Processamento assíncrono

Implementar o processamento das coletas em segundo plano, utilizando filas e workers, evitando o bloqueio das requisições HTTP durante a execução do scraping.

### 5.3. Controle de concorrência

Implementar mecanismos para controlar execuções simultâneas, evitar sobrecarga da plataforma externa e prevenir inconsistências nos dados.

### 5.4. Agendamento

Permitir a execução automática e periódica de novas coletas, utilizando intervalos configuráveis.

### 5.5. Recuperação de processamento

Permitir a retomada de uma coleta interrompida, evitando o reprocessamento desnecessário de informações já coletadas.

### 5.6. Documentação da API

Disponibilizar documentação interativa da API utilizando Swagger ou OpenAPI.

### 5.7. Integração contínua

Implementar um pipeline de CI contemplando:

- Validação de código.
- Análise estática.
- Execução de testes.
- Build da aplicação.

### 5.8. Arquitetura de software

Aplicar princípios e padrões arquiteturais quando pertinentes, como:

- SOLID.
- Clean Architecture.
- Design Patterns.
- Inversão de dependência.
- Arquitetura orientada a eventos.

A aplicação desses conceitos deverá ser justificada pela necessidade da solução, evitando complexidade desnecessária.

## 6. Tecnologias

A escolha das tecnologias fica a critério do candidato, incluindo:

- Linguagem de programação.
- Framework.
- Banco de dados.
- Bibliotecas de web scraping.
- Ferramentas de testes.
- Ferramentas de monitoramento.
- Estratégia de comunicação entre componentes.

As principais decisões técnicas deverão ser documentadas e justificadas.

**Não é necessário desenvolver uma interface gráfica.**

## 7. Documentação

O repositório deverá possuir um arquivo `README.md` contendo:

- Descrição da solução.
- Tecnologias utilizadas.
- Pré-requisitos.
- Instruções de instalação e execução.
- Configuração das variáveis de ambiente.
- Instruções para execução dos testes.
- Exemplos de utilização da API.
- Descrição da arquitetura.
- Justificativa das principais decisões técnicas.
- Limitações conhecidas.
- Possíveis melhorias futuras.

Caso sejam implementados requisitos opcionais, estes também deverão ser documentados.

## 8. Critérios de avaliação

| Critério | Peso |
|---|---:|
| Autenticação, sessão e tratamento de CSRF Token | 15% |
| Extração de dados e paginação | 20% |
| Arquitetura e organização do código | 15% |
| Tratamento de falhas e resiliência | 15% |
| Modelagem e persistência de dados | 10% |
| Implementação da API REST | 10% |
| Testes automatizados | 10% |
| Documentação e containerização | 5% |
| **Total** | **100%** |

Os requisitos opcionais serão avaliados separadamente como diferenciais, sem prejudicar candidatos que optarem por não implementá-los.

## 9. Entrega

O candidato deverá disponibilizar:

- Repositório Git contendo o código-fonte.
- Histórico de commits.
- `README.md`.
- `Dockerfile`.
- Docker Compose.
- Arquivo `.env.example`.
- Testes automatizados.
- Scripts de criação ou migração do banco de dados, quando aplicável.

O repositório deverá estar acessível à equipe responsável pela avaliação.

## 10. Considerações finais

Não esperamos uma solução excessivamente complexa. Buscamos uma implementação funcional, organizada, confiável e que demonstre capacidade de tomar decisões técnicas coerentes com o problema apresentado.

Durante a avaliação, serão considerados tanto o resultado entregue quanto a abordagem utilizada para resolver o problema.

O candidato deverá estar preparado para apresentar a solução, explicar suas decisões técnicas, discutir possíveis limitações e propor melhorias para cenários de maior escala.

**Boa sorte!**
