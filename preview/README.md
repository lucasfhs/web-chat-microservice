# Previews do ByteTalk

GIFs feitos com **capturas reais do projeto executado localmente**: a stack completa
do `docker-compose.yml` (frontend, API Gateway, Auth Service, Chat Service,
WebSocket Service, PostgreSQL, Redis e RabbitMQ) sobe isolada, e um navegador
headless usa a aplicação como um usuário faria. Não há respostas de API simuladas
nem dados embutidos na interface: tudo o que aparece foi gravado no banco ou
entregue pelo RabbitMQ e pelo Socket.IO durante a captura. Moldura, legendas,
cursor destacado e transições são elementos editoriais.

| Arquivo | Conteúdo | Duração aproximada | Tamanho |
| --- | --- | --- | --- |
| [bytetalk-demo.gif](./bytetalk-demo.gif) | Visão geral das oito etapas | 51 s | 4,1 MiB |
| [bytetalk-tempo-real.gif](./bytetalk-tempo-real.gif) | Conversa privada, entrega em tempo real e confirmação de leitura | 21 s | 0,6 MiB |
| [bytetalk-grupos.gif](./bytetalk-grupos.gif) | Criação de grupo, administração de membros e mensagens do grupo | 27 s | 1,4 MiB |

Todos têm resolução de **1280 × 1000**, **25 fps**, legendas em português e reprodução
em loop. Cada quadro de movimento dura exatamente 40 ms; telas paradas viram um único
quadro com a duração da pausa (sempre múltipla de 40 ms).
Nas cenas divididas, a metade esquerda é a sessão da Ana e a direita, a do Bruno:
são dois navegadores independentes conectados ao mesmo stack.

## O que a demonstração comprova

1. A Ana cria a conta pela tela de cadastro; o Auth Service grava o usuário e
   emite o JWT, e o WebSocket Service aceita a conexão autenticada.
2. A lista de contatos mostra a presença real: Bruno e Carla estão conectados em
   outras sessões, Diego está offline.
3. A conversa privada é criada pelo Chat Service, e o Bruno a recebe na hora pelo
   evento `chat.created`.
4. A mensagem da Ana é persistida, publicada no RabbitMQ e entregue ao Bruno pelo
   Socket.IO, sem recarregar a página.
5. Quando o Bruno abre a conversa, o recibo de leitura é gravado e o duplo check
   da Ana fica azul (`message.read`); a resposta dele segue o mesmo caminho.
6. A Ana cria o grupo "Projeto Sistemas Distribuídos" e o Bruno é avisado no
   mesmo instante.
7. Como administradora, a Ana adiciona o Diego e remove a Carla; a Carla recebe o
   aviso de remoção na própria sessão (`participant.added` e `participant.removed`).
8. As mensagens do grupo chegam aos dois lados com o nome do remetente.
9. O tema escuro é aplicado e o histórico da conversa privada é recarregado do
   PostgreSQL.

Cada etapa é conferida pelo script (`validation.json`), e a captura falha se o
navegador registrar qualquer erro de JavaScript.

### Observações

- As contas usadas são fictícias (`@example.com`) e criadas a cada captura. A senha
  é aleatória e nunca aparece nas imagens, porque os campos são mascarados.
- Respostas 4xx esperadas da API não contam como erro.
- Em 600 px de largura, a aplicação usa o layout estreito: a lista de conversas
  ou a conversa aberta ocupa a janela inteira.

## Como recriar os GIFs

### Requisitos

- Docker Engine ou Docker Desktop com Docker Compose v2.24 ou superior.
- Node.js 24, npm e Python 3.
- FFmpeg no `PATH`.
- Pillow: `python3 -m pip install -r preview/tools/requirements.txt`.
  Se o sistema restringir instalações Python, use um ambiente virtual.
- Fontes Noto Sans ou DejaVu Sans; alternativamente, configure
  `PREVIEW_FONT` e `PREVIEW_FONT_BOLD` com caminhos de arquivos TTF.
- Chromium do Playwright ou Chrome instalado.

A captura foi validada em Linux.

### 1. Instalar as dependências

Na raiz do repositório:

```bash
npm ci --prefix preview/tools
```

Para usar o navegador do Playwright:

```bash
cd preview/tools
npx playwright install chromium
cd ../..
```

### 2. Capturar o sistema

```bash
npm run capture --prefix preview/tools
```

Se preferir o Chrome já instalado no Linux:

```bash
CHROME_PATH=/usr/bin/google-chrome npm run capture --prefix preview/tools
```

O script:

- sobe a stack em um projeto Compose próprio (`bytetalk-preview-<id>`), com
  volumes novos e senhas e segredo JWT aleatórios;
- publica apenas o frontend, em uma porta livre restrita a `127.0.0.1`; o Gateway
  e o RabbitMQ ficam sem portas expostas, então a captura não conflita com uma
  stack que já esteja rodando;
- cadastra Bruno, Carla e Diego pela API pública e abre sessões reais para Ana,
  Bruno e Carla;
- percorre os fluxos de cadastro, conversa privada, leitura, grupos e tema,
  verificando cada etapa;
- remove contêineres, volumes e imagens do projeto de captura ao terminar.

Os projetos Compose e volumes existentes não são acessados. Para inspecionar a
stack depois da captura, defina `PREVIEW_KEEP_STACK=1`; o script mostra o comando
para removê-la. Para usar outro diretório temporário, defina `PREVIEW_TMP`.

### 3. Compor e otimizar

Na raiz do repositório:

```bash
python3 preview/tools/render.py
```

O renderizador recria os GIFs desta pasta em uma grade fixa de 40 ms (25 fps):

- a digitação é filmada tecla a tecla, um quadro por caractere;
- a animação Lottie da tela de login é filmada com o relógio da página pausado e
  avançado 40 ms por quadro, então cada quadro é um passo real da animação;
- os toasts são filmados com as animações CSS a 1/4 da velocidade, para que as
  capturas acompanhem a entrada deles;
- movimentos do cursor, cliques e transições entre seções são interpolados em
  quadros de 40 ms.

Os quadros são gravados em disco e o FFmpeg monta o GIF com uma paleta
compartilhada, sem dithering, guardando só os retângulos alterados.

### 4. Revisar

Os intermediários ficam em `preview/tools/.capture/`, ignorado pelo Git:

- `review.jpg`: painel com cada seção gravada para inspeção visual.
- `scenes.json`: ordem, duração, rota, legendas e posições do cursor.
- `validation.json`: verificações de cada etapa e erros do navegador.
- `render-validation.json`: tamanho, resolução e duração dos GIFs.
- `compose-up.log` e `compose-down.log`: saída do Docker Compose.

O renderizador verifica que os GIFs têm mais de um quadro, loop infinito,
resolução esperada, todas as durações múltiplas de 40 ms e tamanho inferior a
10 MiB por arquivo. Confira também
a reprodução dos GIFs e sua legibilidade no README.
