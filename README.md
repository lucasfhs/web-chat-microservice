# Chat Distribuído

### Demonstração visual

<p align="center">
  <img src="./preview/bytetalk-demo.gif" alt="Tour animado do ByteTalk: cadastro, criação de conversa privada, mensagens entregues em tempo real entre duas sessões, confirmação de leitura, criação de grupo, administração de membros, mensagens no grupo e tema escuro" width="960">
  <br>
  <sub>Visão geral · 51 segundos · 25 fps · Reprodução em loop</sub>
</p>

[![CI](https://github.com/lucasfhs/web-chat-microservice/actions/workflows/ci.yml/badge.svg)](https://github.com/lucasfhs/web-chat-microservice/actions/workflows/ci.yml)

[Português (Brasil)](#pt-br) · [English](#english)

---

<a id="pt-br"></a>

## Português (Brasil)

**ByteTalk · Chat em tempo real com microsserviços · React + NestJS + PostgreSQL + Redis + RabbitMQ**

[Read in English ↓](#english)

### Executar o Projeto

Crie o arquivo de ambiente e altere os segredos:

```bash
cp .env.example .env
docker compose up --build
```

Aplicação: `http://localhost:8080`


Projeto desenvolvido para a disciplina de Sistemas Distribuídos.

#### Objetivo

Desenvolver uma plataforma de comunicação em tempo real baseada em microsserviços, capaz de suportar:

* Autenticação de usuários
* Conversas privadas (1:1)
* Conversas em grupo (1:N)
* Comunicação em tempo real via WebSocket
* Persistência de mensagens
* Escalabilidade horizontal
* Arquitetura distribuída baseada em eventos

---

### Funcionalidades

#### Conversas em tempo real

Conversa privada, entrega instantânea entre duas sessões e confirmação de leitura,
com cada mensagem persistida pelo Chat Service e distribuída pelo RabbitMQ.

<p align="center">
  <img src="./preview/bytetalk-tempo-real.gif" alt="Demonstração animada: Ana cria uma conversa com Bruno, envia uma mensagem que aparece na hora na sessão dele, vê o duplo check ficar azul quando ele lê e recebe a resposta" width="960" loading="lazy">
  <br>
  <sub>Conversas · Presença, entrega em tempo real e leitura</sub>
</p>

#### Grupos e administração

Criação de grupo com aviso instantâneo aos membros, inclusão e remoção de
participantes pelo administrador e mensagens do grupo chegando a todos.

<p align="center">
  <img src="./preview/bytetalk-grupos.gif" alt="Demonstração animada: Ana cria o grupo Projeto Sistemas Distribuídos, Bruno é avisado na hora, Ana adiciona Diego e remove Carla, e Bruno e Ana trocam mensagens no grupo" width="960" loading="lazy">
  <br>
  <sub>Grupos · Criação, membros e mensagens</sub>
</p>

O processo de gravação e as instruções para recriar os GIFs estão em
[`preview/README.md`](./preview/README.md). Todas as telas são capturas reais da
stack do Docker Compose em execução local.

---

### Arquitetura do Projeto

```text
chat-distribuido/

├── frontend/
│
├── api-gateway/
│
├── auth-service/
│
├── chat-service/
│
├── websocket-service/
│
├── docker-compose.yml
│
└── README.md
```

---

### Diagrama da Arquitetura

```mermaid
flowchart LR

    Front[Frontend]

    AG[API Gateway]

    AUTH[Auth Service]
    CHAT[Chat Service]
    WS[WebSocket Service]

    MQ[(RabbitMQ)]

    PG[(PostgreSQL)]
    REDIS[(Redis)]

    Front --> AG

    AG --> AUTH
    AG --> CHAT

    AUTH --> PG
    AUTH --> REDIS

    CHAT --> PG

    CHAT --> MQ

    MQ --> WS

    WS <-->|WebSocket| Front
```

---

### Tecnologias

| Camada | Tecnologias |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind CSS 4, shadcn/ui (Radix UI), React Hook Form + Zod 4, Socket.IO Client 4, Axios, Sonner |
| Backend | Node.js 24, NestJS 12, TypeScript 6, Sequelize 6, Socket.IO 4, amqplib 2, ioredis 6, JWT, bcrypt |
| Banco de dados | PostgreSQL 17 |
| Cache | Redis 7 |
| Mensageria | RabbitMQ 4 |
| Infraestrutura | Docker, Docker Compose, Nginx e Kubernetes |
| Qualidade | Jest 30, ESLint 10, testes E2E e de carga, GitHub Actions |

---

### Responsabilidades dos Serviços

#### Frontend

Responsável por:

* Login
* Cadastro
* Lista de conversas
* Envio de mensagens
* Recebimento de mensagens em tempo real

Não possui regra de negócio.

Toda comunicação deve ocorrer através do API Gateway.

---

#### API Gateway

Responsável por:

* Receber requisições HTTP
* Validar JWT
* Encaminhar requisições para os microsserviços
* Centralizar autenticação

Não deve conter regra de negócio.

---

#### Auth Service

Responsável por:

* Cadastro de usuários
* Login
* Refresh Token
* Validação de JWT
* Logout
* Revogação de Tokens

Recursos utilizados:

* PostgreSQL
* Redis

---

#### Chat Service

Responsável por:

* Criar conversas
* Criar grupos
* Persistir mensagens
* Buscar histórico
* Gerenciar participantes

Após persistir uma mensagem deve publicar um evento no RabbitMQ.

Exemplo:

```json
{
  "event": "message.created",
  "chatId": "123",
  "senderId": "456",
  "content": "Olá mundo"
}
```

---

#### WebSocket Service

Responsável por:

* Gerenciar conexões WebSocket
* Gerenciar salas
* Gerenciar usuários online
* Consumir eventos do RabbitMQ
* Entregar mensagens em tempo real

Não deve salvar dados diretamente no banco.

---

### Fluxo de Login

```text
Frontend
    ↓
API Gateway
    ↓
Auth Service
    ↓
PostgreSQL
```

Resposta:

```json
{
  "accessToken": "...",
  "refreshToken": "..."
}
```

---

### Fluxo de Mensagens

```text
Frontend
    ↓
API Gateway
    ↓
Chat Service
    ↓
PostgreSQL

Mensagem Persistida

Chat Service
    ↓
RabbitMQ
    ↓
WebSocket Service
    ↓
Frontend Destinatário
```

---

### Estrutura Inicial do Banco

#### Users

```sql
id UUID PRIMARY KEY
username VARCHAR(50)
email VARCHAR(255)
password_hash TEXT
created_at TIMESTAMP
```

#### Chats

```sql
id UUID PRIMARY KEY
name VARCHAR(255)
type VARCHAR(20)
created_at TIMESTAMP
```

#### Chat Participants

```sql
chat_id UUID
user_id UUID
```

#### Messages

```sql
id UUID PRIMARY KEY
chat_id UUID
sender_id UUID
content TEXT
created_at TIMESTAMP
```

---

### Eventos RabbitMQ

#### message.created

Emitido quando uma mensagem é salva.

#### user.online

Emitido quando usuário conecta.

#### user.offline

Emitido quando usuário desconecta.

---

### Requisitos Funcionais

#### Usuários

* Criar conta
* Fazer login
* Fazer logout

#### Chat

* Conversa privada
* Conversa em grupo
* Histórico de mensagens

#### Tempo Real

* Entrega instantânea
* Indicador de usuário online

---

### Testes

O projeto tem três níveis principais de teste:

* **Unitário**: valida uma classe ou serviço isolado, com dependências mockadas.
* **Integração/E2E**: valida o fluxo real entre frontend, API Gateway, serviços,
  banco, RabbitMQ, Redis e WebSocket.
* **Carga**: executa vários usuários e mensagens simultâneas para observar
  latência, entrega em tempo real e persistência.

#### Pré-requisitos

Os serviços usam Node.js 24.9 ou superior. O Jest 30 carrega os pacotes ESM do
NestJS 12 por `require(esm)`, recurso que exige essa versão do Node.js.

Instale as dependências dos serviços que possuem testes e scripts:

```bash
cd auth-service
npm install

cd ../chat-service
npm install

cd ../frontend
npm install
```

Para os testes que usam a aplicação completa, suba a stack como normalmente:

```bash
cd ..
cp .env.example .env
docker compose up --build
```

Aguarde o frontend responder em `http://localhost:8080` antes de rodar os
testes de integração ou carga.

#### Teste unitário

Os testes unitários ficam nos arquivos `*.spec.ts`. Atualmente existem testes
para:

* `auth-service/src/auth/auth.service.spec.ts`
* `chat-service/src/chat/chat.service.spec.ts`

Eles não precisam do Docker Compose ativo, porque usam mocks para banco, Redis,
RabbitMQ e outros serviços externos.

Execute cada serviço separadamente:

```bash
cd auth-service
npm test
```

```bash
cd chat-service
npm test
```

Para gerar cobertura no Auth Service:

```bash
cd auth-service
npm run test:cov
```

Para gerar cobertura no Chat Service:

```bash
cd chat-service
npm run test:cov
```

Como escrever novos testes unitários:

* Crie arquivos `*.spec.ts` ao lado da classe testada.
* Use mocks para dependências externas, como Sequelize, Redis, RabbitMQ e HTTP.
* Teste regras de negócio isoladas, por exemplo credenciais inválidas, criação
  de grupo sem nome, usuário sem permissão e publicação correta de evento.

#### Teste de integração/E2E

O teste de integração disponível valida o fluxo completo de grupo em tempo real:

* cadastro e login de usuários;
* validação do token pelo Gateway/Auth;
* criação de grupo pelo Chat Service;
* eventos em tempo real via WebSocket;
* publicação/consumo de eventos pelo RabbitMQ;
* recibos de leitura;
* remoção de participante;
* persistência e consulta de histórico.

Com o Docker Compose ativo, rode:

```bash
cd frontend
npm run test:e2e:realtime
```

Por padrão esse script usa:

* `E2E_API_URL=http://localhost:8080/api`
* `E2E_WS_URL=http://localhost:8080/realtime`

Caso precise apontar para outro ambiente:

```bash
E2E_API_URL=http://localhost:8080/api E2E_WS_URL=http://localhost:8080/realtime npm run test:e2e:realtime
```

No PowerShell:

```powershell
$env:E2E_API_URL="http://localhost:8080/api"
$env:E2E_WS_URL="http://localhost:8080/realtime"
npm run test:e2e:realtime
```

O teste passa quando o terminal mostra:

```text
Realtime group E2E passed
```

#### Teste de carga

O teste de carga cria usuários, faz logins simultâneos, abre conexões WebSocket,
cria um grupo e envia mensagens em paralelo. Ao final, ele mostra métricas de
latência HTTP, taxa de requisições, entregas em tempo real e mensagens
persistidas.

Com o Docker Compose ativo, rode:

```bash
cd frontend
LOAD_API_URL=http://localhost:8080/api LOAD_WS_URL=http://localhost:8080/realtime npm run test:load
```

No PowerShell:

```powershell
cd frontend
$env:LOAD_API_URL="http://localhost:8080/api"
$env:LOAD_WS_URL="http://localhost:8080/realtime"
npm run test:load
```

Por padrão o script simula 10 usuários e 5 mensagens por usuário. Para alterar
a carga:

```bash
LOAD_API_URL=http://localhost:8080/api LOAD_WS_URL=http://localhost:8080/realtime LOAD_USERS=25 LOAD_MESSAGES=10 npm run test:load
```

No PowerShell:

```powershell
$env:LOAD_API_URL="http://localhost:8080/api"
$env:LOAD_WS_URL="http://localhost:8080/realtime"
$env:LOAD_USERS="25"
$env:LOAD_MESSAGES="10"
npm run test:load
```

O teste passa quando o terminal mostra:

```text
RESULT: PASS
```

#### Integração contínua

O workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) roda em todo
push e pull request:

* **Serviços**: para cada serviço e para o frontend, `npm ci` e build com
  Node.js 24; lint no Auth Service e no frontend; testes unitários com cobertura
  no Auth Service e no Chat Service.
* **Integração**: valida o `docker-compose.yml`, sobe a stack completa e executa
  o teste E2E de grupos em tempo real e o teste de carga.

Se um passo falhar, os logs dos serviços são exibidos no próprio job.

#### Solução de problemas

Se o teste falhar por timeout, confirme se todos os containers estão saudáveis:

```bash
docker compose ps
```

E acompanhe os logs:

```bash
docker compose logs -f api-gateway auth-service chat-service websocket-service rabbitmq
```

---

### Acesso e roteamento

RabbitMQ Management: `http://localhost:15672`

O Nginx do frontend encaminha `/api` ao API Gateway e `/socket.io` ao
WebSocket Service. Auth, Chat, PostgreSQL, Redis e RabbitMQ não precisam ser
expostos publicamente.

#### API pública

* `POST /api/auth/register`
* `POST /api/auth/login`
* `POST /api/auth/logout`
* `GET /api/auth/validate`
* `GET /api/auth/users`
* `GET /api/chats`
* `POST /api/chats`
* `GET /api/chats/:chatId/messages`
* `POST /api/chats/:chatId/messages`
* `POST /api/chats/:chatId/participants`
* `DELETE /api/chats/:chatId/participants/:participantId`
* `POST /api/chats/:chatId/read`

As rotas de chat são autenticadas pelo Gateway. O Gateway valida o token no
Auth Service e injeta a identidade do usuário nas chamadas internas.

O criador de um grupo é seu administrador. Apenas ele pode adicionar e
remover membros. Leituras são persistidas por mensagem e distribuídas em
tempo real.

#### Eventos em tempo real

* `message.created`
* `message.read`
* `chat.created`
* `participant.added`
* `participant.removed`

Com a stack Docker ativa, o fluxo completo de grupos pode ser validado com:

```bash
cd frontend
npm run test:e2e:realtime
```

#### Kubernetes

Os manifests iniciais estão em `k8s/`. Eles incluem Services internos,
probes, ConfigMap, Secret, persistência do PostgreSQL e duas réplicas para o
Gateway, WebSocket Service e frontend.

Para instalar e executar o ambiente Kubernetes localmente no Windows com
Docker Desktop, incluindo escala manual e HPA, consulte
[`KUBERNETES_LOCAL.md`](KUBERNETES_LOCAL.md).

Para uma visão resumida dos manifests, consulte `k8s/README.md`.

Para publicar as imagens no ECR e fazer o deploy no Amazon EKS, consulte
`DEPLOY_AWS_EKS.md`.

[Voltar ao início](#chat-distribuído) · [Read in English ↓](#english)

---

<a id="english"></a>

## English

**ByteTalk · Real-time chat built with microservices · React + NestJS + PostgreSQL + Redis + RabbitMQ**

[Ler em português ↑](#pt-br)

### Run the project

Create the environment file and change the secrets:

```bash
cp .env.example .env
docker compose up --build
```

Application: `http://localhost:8080`

Project developed for the Distributed Systems course.

#### Goal

Build a real-time communication platform based on microservices, supporting:

* User authentication
* Private conversations (1:1)
* Group conversations (1:N)
* Real-time communication over WebSocket
* Message persistence
* Horizontal scalability
* Event-driven distributed architecture

---

### Features

#### Real-time conversations

A private conversation, instant delivery between two sessions, and read receipts,
with every message persisted by the Chat Service and distributed through RabbitMQ.

<p align="center">
  <img src="./preview/bytetalk-tempo-real.gif" alt="Animated demonstration: Ana starts a conversation with Bruno, sends a message that appears instantly in his session, sees the double check turn blue when he reads it, and receives his reply" width="960" loading="lazy">
  <br>
  <sub>Conversations · Presence, real-time delivery, and read receipts</sub>
</p>

#### Groups and administration

Group creation with instant notification to members, participants added and
removed by the administrator, and group messages reaching everyone.

<p align="center">
  <img src="./preview/bytetalk-grupos.gif" alt="Animated demonstration: Ana creates the group Projeto Sistemas Distribuídos, Bruno is notified instantly, Ana adds Diego and removes Carla, and Bruno and Ana exchange messages in the group" width="960" loading="lazy">
  <br>
  <sub>Groups · Creation, members, and messages</sub>
</p>

See [`preview/README.md`](./preview/README.md) for the recording process and
instructions to regenerate the GIFs. Every screen is a real capture of the
Docker Compose stack running locally; the captions inside the GIFs are in
Portuguese, like the application.

---

### Project structure

```text
chat-distribuido/

├── frontend/
│
├── api-gateway/
│
├── auth-service/
│
├── chat-service/
│
├── websocket-service/
│
├── docker-compose.yml
│
└── README.md
```

---

### Architecture diagram

```mermaid
flowchart LR

    Front[Frontend]

    AG[API Gateway]

    AUTH[Auth Service]
    CHAT[Chat Service]
    WS[WebSocket Service]

    MQ[(RabbitMQ)]

    PG[(PostgreSQL)]
    REDIS[(Redis)]

    Front --> AG

    AG --> AUTH
    AG --> CHAT

    AUTH --> PG
    AUTH --> REDIS

    CHAT --> PG

    CHAT --> MQ

    MQ --> WS

    WS <-->|WebSocket| Front
```

---

### Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind CSS 4, shadcn/ui (Radix UI), React Hook Form + Zod 4, Socket.IO Client 4, Axios, Sonner |
| Backend | Node.js 24, NestJS 12, TypeScript 6, Sequelize 6, Socket.IO 4, amqplib 2, ioredis 6, JWT, bcrypt |
| Database | PostgreSQL 17 |
| Cache | Redis 7 |
| Messaging | RabbitMQ 4 |
| Infrastructure | Docker, Docker Compose, Nginx, and Kubernetes |
| Quality | Jest 30, ESLint 10, E2E and load tests, GitHub Actions |

---

### Service responsibilities

#### Frontend

Responsible for:

* Login
* Sign-up
* Conversation list
* Sending messages
* Receiving messages in real time

It holds no business rules.

All communication goes through the API Gateway.

---

#### API Gateway

Responsible for:

* Receiving HTTP requests
* Validating JWTs
* Forwarding requests to the microservices
* Centralizing authentication

It must not contain business rules.

---

#### Auth Service

Responsible for:

* User sign-up
* Login
* Refresh tokens
* JWT validation
* Logout
* Token revocation

Resources used:

* PostgreSQL
* Redis

---

#### Chat Service

Responsible for:

* Creating conversations
* Creating groups
* Persisting messages
* Fetching history
* Managing participants

After persisting a message, it publishes an event to RabbitMQ.

Example:

```json
{
  "event": "message.created",
  "chatId": "123",
  "senderId": "456",
  "content": "Hello world"
}
```

---

#### WebSocket Service

Responsible for:

* Managing WebSocket connections
* Managing rooms
* Tracking online users
* Consuming RabbitMQ events
* Delivering messages in real time

It never writes to the database directly.

---

### Login flow

```text
Frontend
    ↓
API Gateway
    ↓
Auth Service
    ↓
PostgreSQL
```

Response:

```json
{
  "accessToken": "...",
  "refreshToken": "..."
}
```

---

### Message flow

```text
Frontend
    ↓
API Gateway
    ↓
Chat Service
    ↓
PostgreSQL

Message persisted

Chat Service
    ↓
RabbitMQ
    ↓
WebSocket Service
    ↓
Recipient frontend
```

---

### Initial database structure

#### Users

```sql
id UUID PRIMARY KEY
username VARCHAR(50)
email VARCHAR(255)
password_hash TEXT
created_at TIMESTAMP
```

#### Chats

```sql
id UUID PRIMARY KEY
name VARCHAR(255)
type VARCHAR(20)
created_at TIMESTAMP
```

#### Chat Participants

```sql
chat_id UUID
user_id UUID
```

#### Messages

```sql
id UUID PRIMARY KEY
chat_id UUID
sender_id UUID
content TEXT
created_at TIMESTAMP
```

---

### RabbitMQ events

#### message.created

Emitted when a message is saved.

#### user.online

Emitted when a user connects.

#### user.offline

Emitted when a user disconnects.

---

### Functional requirements

#### Users

* Create an account
* Log in
* Log out

#### Chat

* Private conversation
* Group conversation
* Message history

#### Real time

* Instant delivery
* Online user indicator

---

### Tests

The project has three main levels of testing:

* **Unit**: checks a single class or service, with mocked dependencies.
* **Integration/E2E**: checks the real flow across the frontend, API Gateway,
  services, database, RabbitMQ, Redis, and WebSocket.
* **Load**: runs many simultaneous users and messages to observe latency,
  real-time delivery, and persistence.

#### Prerequisites

The services require Node.js 24.9 or later. Jest 30 loads the NestJS 12 ESM
packages through `require(esm)`, which needs that Node.js version.

Install the dependencies of the services that have tests and scripts:

```bash
cd auth-service
npm install

cd ../chat-service
npm install

cd ../frontend
npm install
```

For the tests that use the full application, start the stack as usual:

```bash
cd ..
cp .env.example .env
docker compose up --build
```

Wait until the frontend answers at `http://localhost:8080` before running the
integration or load tests.

#### Unit tests

Unit tests live in `*.spec.ts` files. There are currently tests for:

* `auth-service/src/auth/auth.service.spec.ts`
* `chat-service/src/chat/chat.service.spec.ts`

They do not need Docker Compose running, because they mock the database, Redis,
RabbitMQ, and other external services.

Run each service separately:

```bash
cd auth-service
npm test
```

```bash
cd chat-service
npm test
```

Coverage for the Auth Service:

```bash
cd auth-service
npm run test:cov
```

Coverage for the Chat Service:

```bash
cd chat-service
npm run test:cov
```

Writing new unit tests:

* Create `*.spec.ts` files next to the class under test.
* Mock external dependencies such as Sequelize, Redis, RabbitMQ, and HTTP.
* Test isolated business rules, for example invalid credentials, creating a
  group without a name, a user without permission, and correct event publishing.

#### Integration/E2E test

The available integration test checks the complete real-time group flow:

* user sign-up and login;
* token validation by the Gateway/Auth;
* group creation by the Chat Service;
* real-time events over WebSocket;
* event publishing/consumption through RabbitMQ;
* read receipts;
* participant removal;
* persistence and history lookup.

With Docker Compose running:

```bash
cd frontend
npm run test:e2e:realtime
```

By default the script uses:

* `E2E_API_URL=http://localhost:8080/api`
* `E2E_WS_URL=http://localhost:8080/realtime`

To point it at another environment:

```bash
E2E_API_URL=http://localhost:8080/api E2E_WS_URL=http://localhost:8080/realtime npm run test:e2e:realtime
```

In PowerShell:

```powershell
$env:E2E_API_URL="http://localhost:8080/api"
$env:E2E_WS_URL="http://localhost:8080/realtime"
npm run test:e2e:realtime
```

The test passes when the terminal shows:

```text
Realtime group E2E passed
```

#### Load test

The load test creates users, logs them in simultaneously, opens WebSocket
connections, creates a group, and sends messages in parallel. At the end it
reports HTTP latency, request rate, real-time deliveries, and persisted
messages.

With Docker Compose running:

```bash
cd frontend
LOAD_API_URL=http://localhost:8080/api LOAD_WS_URL=http://localhost:8080/realtime npm run test:load
```

In PowerShell:

```powershell
cd frontend
$env:LOAD_API_URL="http://localhost:8080/api"
$env:LOAD_WS_URL="http://localhost:8080/realtime"
npm run test:load
```

By default the script simulates 10 users and 5 messages per user. To change
the load:

```bash
LOAD_API_URL=http://localhost:8080/api LOAD_WS_URL=http://localhost:8080/realtime LOAD_USERS=25 LOAD_MESSAGES=10 npm run test:load
```

In PowerShell:

```powershell
$env:LOAD_API_URL="http://localhost:8080/api"
$env:LOAD_WS_URL="http://localhost:8080/realtime"
$env:LOAD_USERS="25"
$env:LOAD_MESSAGES="10"
npm run test:load
```

The test passes when the terminal shows:

```text
RESULT: PASS
```

#### Continuous integration

The [`.github/workflows/ci.yml`](.github/workflows/ci.yml) workflow runs on
every push and pull request:

* **Services**: for each service and the frontend, `npm ci` and a build on
  Node.js 24; lint for the Auth Service and the frontend; unit tests with
  coverage for the Auth Service and the Chat Service.
* **Integration**: validates `docker-compose.yml`, starts the full stack, and
  runs the real-time group E2E test and the load test.

If a step fails, the service logs are printed in the job itself.

#### Troubleshooting

If a test times out, check that every container is healthy:

```bash
docker compose ps
```

And follow the logs:

```bash
docker compose logs -f api-gateway auth-service chat-service websocket-service rabbitmq
```

---

### Access and routing

RabbitMQ Management: `http://localhost:15672`

The frontend's Nginx forwards `/api` to the API Gateway and `/socket.io` to the
WebSocket Service. Auth, Chat, PostgreSQL, Redis, and RabbitMQ do not need to be
publicly exposed.

#### Public API

* `POST /api/auth/register`
* `POST /api/auth/login`
* `POST /api/auth/logout`
* `GET /api/auth/validate`
* `GET /api/auth/users`
* `GET /api/chats`
* `POST /api/chats`
* `GET /api/chats/:chatId/messages`
* `POST /api/chats/:chatId/messages`
* `POST /api/chats/:chatId/participants`
* `DELETE /api/chats/:chatId/participants/:participantId`
* `POST /api/chats/:chatId/read`

Chat routes are authenticated by the Gateway. It validates the token with the
Auth Service and injects the user's identity into the internal calls.

The creator of a group is its administrator, and only they can add and remove
members. Reads are persisted per message and distributed in real time.

#### Real-time events

* `message.created`
* `message.read`
* `chat.created`
* `participant.added`
* `participant.removed`

With the Docker stack running, the complete group flow can be validated with:

```bash
cd frontend
npm run test:e2e:realtime
```

#### Kubernetes

The initial manifests are in `k8s/`. They include internal Services, probes, a
ConfigMap, a Secret, PostgreSQL persistence, and two replicas for the Gateway,
the WebSocket Service, and the frontend.

To install and run the Kubernetes environment locally on Windows with Docker
Desktop, including manual scaling and HPA, see
[`KUBERNETES_LOCAL.md`](KUBERNETES_LOCAL.md) (in Portuguese).

For a short overview of the manifests, see `k8s/README.md`.

To push the images to ECR and deploy to Amazon EKS, see `DEPLOY_AWS_EKS.md`.

[Back to top](#chat-distribuído) · [Ler em português](#pt-br)
