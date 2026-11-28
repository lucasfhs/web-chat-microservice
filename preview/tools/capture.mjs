// Capture the real ByteTalk stack without touching the source, existing Compose projects or volumes.
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createWriteStream } from "node:fs";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const tools = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(tools, "../..");
const output = path.join(tools, ".capture");
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });
const runtime = await mkdtemp(path.join(process.env.PREVIEW_TMP || tmpdir(), "bytetalk-preview-"));

const freePort = () =>
  new Promise((resolve, reject) => {
    const server = createServer();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
const webPort = await freePort();
const base = `http://127.0.0.1:${webPort}`;
const api = `${base}/api`;

// A dedicated Compose project: its own containers, network and volumes, removed at the end.
// Only the frontend is published, on a free loopback port; the Gateway and RabbitMQ stay internal.
const project = `bytetalk-preview-${randomBytes(3).toString("hex")}`;
const override = path.join(runtime, "compose.preview.yml");
await writeFile(
  override,
  [
    "services:",
    "  frontend:",
    "    ports: !override",
    `      - "127.0.0.1:${webPort}:80"`,
    "  api-gateway:",
    "    ports: !reset []",
    "  rabbitmq:",
    "    ports: !reset []",
    "",
  ].join("\n")
);
const composeEnv = {
  ...process.env,
  POSTGRES_PASSWORD: randomBytes(16).toString("hex"),
  RABBITMQ_PASSWORD: randomBytes(16).toString("hex"),
  JWT_SECRET: randomBytes(32).toString("hex"),
};
const composeArgs = ["compose", "-p", project, "-f", path.join(root, "docker-compose.yml"), "-f", override];
const logs = [];
function docker(name, args) {
  const log = createWriteStream(path.join(output, `${name}.log`), { flags: "a" });
  logs.push(log);
  const child = spawn("docker", [...composeArgs, ...args], { cwd: root, env: composeEnv, stdio: ["ignore", "pipe", "pipe"] });
  child.stdout.pipe(log);
  child.stderr.pipe(log);
  return new Promise((resolve, reject) => {
    child.on("error", reject);
    child.on("exit", (code) => (code === 0 ? resolve() : reject(new Error(`docker compose ${args[0]} failed. See ${output}/${name}.log`))));
  });
}
async function ready(url) {
  for (let i = 0; i < 240; i++) {
    try {
      if ((await fetch(url)).ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error(`Service not ready: ${url}`);
}

// Demonstration accounts. Ana registers on camera; the others are created through the public API.
const secret = randomBytes(12).toString("hex");
const people = {
  ana: { name: "Ana Souza", email: "ana.souza@example.com" },
  bruno: { name: "Bruno Costa", email: "bruno.costa@example.com" },
  carla: { name: "Carla Mendes", email: "carla.mendes@example.com" },
  diego: { name: "Diego Rocha", email: "diego.rocha@example.com" },
};

let browser;
let stackStarted = false;
const scenes = [];
const checks = [];
const errors = [];
const check = (name, passed = true) => {
  checks.push({ check: name, passed });
  if (!passed) throw new Error(`Check failed: ${name}`);
};
const WIDE = { width: 1200, height: 720 };
const HALF = { width: 600, height: 720 };
const NOTE = "Captura real da aplicação • stack Docker Compose completa • execução local";
const SPLIT_NOTE = "Esquerda: Ana Souza  •  Direita: Bruno Costa  •  duas sessões reais no mesmo stack";

try {
  console.log(`Starting isolated Compose project ${project} on ${base}`);
  stackStarted = true;
  await docker("compose-up", ["up", "-d", "--build", "--wait", "--wait-timeout", "300"]);
  await Promise.all([ready(`${api}/health`), ready(base)]);
  check("Docker Compose stack healthy (frontend, gateway, auth, chat, websocket, PostgreSQL, Redis, RabbitMQ)");

  for (const key of ["bruno", "carla", "diego"]) {
    const response = await fetch(`${api}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...people[key], password: secret }),
    });
    check(`Seed account ${people[key].name} registered through POST /api/auth/register`, response.ok);
  }

  browser = await chromium.launch({
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
    headless: true,
  });
  async function open(viewport) {
    const context = await browser.newContext({
      viewport,
      deviceScaleFactor: 1,
      locale: "pt-BR",
      timezoneId: "America/Sao_Paulo",
      colorScheme: "light",
      reducedMotion: "reduce",
    });
    const page = await context.newPage();
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (message) => {
      // 4xx answers are expected API outcomes; anything else is a defect.
      if (message.type() === "error" && !/status of 4\d\d/.test(message.text())) errors.push(message.text());
    });
    return page;
  }
  async function goto(page, route) {
    await page.goto(`${base}${route}`, { waitUntil: "networkidle" });
    await page.evaluate(() => document.fonts.ready);
  }
  async function signIn(page, person) {
    await goto(page, "/login");
    await page.getByLabel("Email").fill(person.email);
    await page.getByLabel("Senha", { exact: true }).fill(secret);
    await page.getByRole("button", { name: "Login", exact: true }).click();
    await page.waitForURL("**/chat");
    await online(page);
  }
  const online = (page) => page.locator("aside header").getByText("Online", { exact: true }).waitFor();
  const toast = (page, text) => page.locator("[data-sonner-toast]").filter({ hasText: text }).first();
  const settle = (page) => page.waitForTimeout(350);
  // Toasts are part of the story, but one scene's toast must not cover the next.
  // Sonner pauses while hovered, so the pointer leaves and the toasts expire on their own.
  async function clearToasts(page) {
    await page.mouse.move(2, page.viewportSize().height - 2);
    const toasts = page.locator("[data-sonner-toast]");
    for (let i = 0; i < 60 && (await toasts.count()) > 0; i++) await page.waitForTimeout(200);
  }

  // Bruno and Carla are already connected, so presence is real when Ana looks for contacts.
  const ana = await open(WIDE);
  await ana.clock.install();
  const bruno = await open(HALF);
  const carla = await open(HALF);
  await signIn(bruno, people.bruno);
  await signIn(carla, people.carla);
  await clearToasts(bruno);
  await clearToasts(carla);

  const labels = {
    acesso: ["01 / ACESSO", "Cadastro e login em segundos.", "Conta criada pelo Auth Service, com senha em bcrypt e JWT revogável no Redis."],
    conversas: ["02 / CONVERSAS", "Escolha com quem falar.", "Usuários com presença online e criação de conversa privada."],
    "tempo-real": ["03 / TEMPO REAL", "Entrega instantânea entre sessões.", "O Chat Service persiste, o RabbitMQ distribui e o WebSocket entrega."],
    leitura: ["04 / LEITURA", "Confirmação de leitura ao vivo.", "Recibos gravados por mensagem e propagados pelo Socket.IO."],
    grupos: ["05 / GRUPOS", "Grupos com um clique.", "O criador vira administrador e os membros são avisados na hora."],
    membros: ["06 / MEMBROS", "Administração do grupo.", "Somente o administrador adiciona e remove participantes."],
    "grupo-ao-vivo": ["07 / GRUPO AO VIVO", "Todos na mesma conversa.", "Mensagens do grupo chegam a cada participante conectado."],
    tema: ["08 / TEMA", "Claro ou escuro, você escolhe.", "A preferência de tema fica salva no navegador."],
    closing: ["BYTETALK", "Conheça o projeto por dentro.", "React 19 + Socket.IO  /  NestJS 12  /  PostgreSQL · Redis · RabbitMQ"],
  };
  const route = (page) => new URL(page.url()).pathname;
  async function measure(target, offset = 0) {
    // A target is a locator or a box measured earlier (modals hide what is behind them).
    if (!target) return null;
    const box = "x" in target ? target : await target.boundingBox();
    return box ? { x: box.x + offset + box.width / 2, y: box.y + box.height / 2 } : null;
  }
  async function shot(section, seconds, target = null, clicked = false) {
    const name = `${String(scenes.length).padStart(4, "0")}-${section}.png`;
    await ana.screenshot({ path: path.join(output, name) });
    const point = await measure(target);
    scenes.push({
      images: [name],
      section,
      seconds,
      route: route(ana),
      labels: labels[section],
      pointer: point ? { ...point, clicked } : null,
      note: NOTE,
    });
  }
  // Split scenes put Ana (left) and Bruno (right) side by side, each in a 600 px window.
  async function split(section, seconds, target = null, pane = "left", clicked = false) {
    const index = String(scenes.length).padStart(4, "0");
    const left = `${index}-${section}-ana.png`;
    const right = `${index}-${section}-bruno.png`;
    await Promise.all([ana.screenshot({ path: path.join(output, left) }), bruno.screenshot({ path: path.join(output, right) })]);
    const point = await measure(target, pane === "right" ? HALF.width : 0);
    scenes.push({
      images: [left, right],
      section,
      seconds,
      route: route(ana),
      labels: labels[section],
      pointer: point ? { ...point, clicked } : null,
      note: SPLIT_NOTE,
    });
  }

  // The GIFs play at 25 fps: every moving part is filmed as 40 ms frames.
  const FRAME = 0.04;
  const film = (mode, section, target, pane, clicked = false) =>
    mode === "split" ? split(section, FRAME, target, pane, clicked) : shot(section, FRAME, target, clicked);
  // Typing is filmed one keystroke per frame.
  async function type(locator, text, section, mode = "single", pane = "left") {
    for (const character of text) {
      await locator.pressSequentially(character);
      await film(mode, section, locator, pane);
    }
  }
  // The login illustration is a Lottie animation driven by requestAnimationFrame: with the
  // page clock paused, each 40 ms step renders exactly one animation frame.
  async function animate(section, frames) {
    await ana.clock.pauseAt((await ana.evaluate(() => Date.now())) + 100);
    for (let i = 0; i < frames; i++) {
      await ana.clock.runFor(40);
      await ana.waitForTimeout(25);
      await shot(section, FRAME);
    }
    await ana.clock.resume();
  }
  // Toasts slide in with CSS transitions. They run at a quarter of their speed while filmed,
  // so screenshots keep up with them; each screenshot becomes one 40 ms frame.
  const sessions = new Map();
  async function playbackRate(page, rate) {
    if (!sessions.has(page)) {
      const session = await page.context().newCDPSession(page);
      await session.send("Animation.enable");
      sessions.set(page, session);
    }
    await sessions.get(page).send("Animation.setPlaybackRate", { playbackRate: rate });
  }
  async function burst(mode, section, frames, target = null, pane = "left", clicked = false) {
    const pages = mode === "split" ? [ana, bruno] : [ana];
    for (const page of pages) await playbackRate(page, 0.25);
    for (let i = 0; i < frames; i++) await film(mode, section, target, pane, clicked);
    for (const page of pages) await playbackRate(page, 1);
  }

  // 01 Sign-up
  await goto(ana, "/login");
  await ana.waitForTimeout(800);
  await animate("acesso", 40);
  const createAccount = ana.getByRole("link", { name: "Crie uma" });
  await createAccount.hover();
  await shot("acesso", 0.7, createAccount);
  const createAccountBox = await createAccount.boundingBox();
  await createAccount.click();
  await ana.getByLabel("Nome").waitFor();
  await settle(ana);
  await shot("acesso", 0.6, createAccountBox, true);
  const nameField = ana.getByLabel("Nome");
  await type(nameField, people.ana.name, "acesso");
  await shot("acesso", 0.3, nameField);
  const emailField = ana.getByLabel("Email");
  await emailField.click();
  await type(emailField, people.ana.email, "acesso");
  await shot("acesso", 0.3, emailField);
  await ana.getByLabel("Senha", { exact: true }).fill(secret);
  const confirmField = ana.getByLabel("Confirmar Senha");
  await confirmField.fill(secret);
  await shot("acesso", 0.6, confirmField);
  const registerButton = ana.getByRole("button", { name: "Cadastrar", exact: true });
  await registerButton.hover();
  await shot("acesso", 0.6, registerButton);
  const registerResponse = ana.waitForResponse((r) => r.url().endsWith("/auth/register"));
  await registerButton.click();
  check("Ana registered through the UI (POST /api/auth/register)", (await registerResponse).ok());
  await ana.waitForURL("**/chat");
  await online(ana);
  await toast(ana, "Cadastro realizado").waitFor();
  check("Ana connected to the WebSocket Service after sign-up");

  // 02 Private conversation
  await burst("single", "conversas", 12, ana.getByText("Nenhuma conversa"));
  await shot("conversas", 1.2, ana.getByText("Nenhuma conversa"));
  await clearToasts(ana);
  const newChat = ana.locator("aside header").getByRole("button").filter({ has: ana.locator("svg.lucide-plus") });
  await newChat.hover();
  await shot("conversas", 0.6, newChat);
  const newChatBox = await newChat.boundingBox();
  await newChat.click();
  const modal = ana.locator("div.fixed").filter({ hasText: "Nova conversa" });
  const brunoRow = modal.getByRole("button", { name: /Bruno Costa/ });
  await brunoRow.getByText("Online").waitFor();
  await modal.getByRole("button", { name: /Carla Mendes/ }).getByText("Online").waitFor();
  await modal.getByRole("button", { name: /Diego Rocha/ }).getByText("Offline").waitFor();
  await settle(ana);
  await shot("conversas", 1.4, newChatBox, true);
  check("Presence: Bruno and Carla online, Diego offline");
  await brunoRow.click();
  await shot("conversas", 0.7, brunoRow, true);
  const createButton = modal.getByRole("button", { name: "Criar conversa" });
  await createButton.hover();
  await shot("conversas", 0.6, createButton);
  const chatResponse = ana.waitForResponse((r) => r.url().endsWith("/chats") && r.request().method() === "POST");
  await createButton.click();
  check("Private chat created through POST /api/chats", (await chatResponse).ok());
  await ana.locator("main main header").getByText("Bruno Costa").waitFor();
  await settle(ana);
  await shot("conversas", 1.2, ana.locator("main main header").getByText("Bruno Costa"));

  // 03 Real-time delivery, side by side
  await ana.setViewportSize(HALF);
  const brunoChat = bruno.getByRole("button", { name: /Ana Souza/ });
  await brunoChat.waitFor();
  await clearToasts(bruno);
  await settle(ana);
  await split("tempo-real", 1.4, brunoChat, "right");
  check("Bruno received chat.created in real time");
  const anaInput = ana.getByPlaceholder("Digite uma mensagem");
  const firstMessage = "Oi, Bruno! Já viu a entrega de Sistemas Distribuídos?";
  await anaInput.click();
  await type(anaInput, firstMessage, "tempo-real", "split");
  await split("tempo-real", 0.4, anaInput);
  const sendButton = ana.locator("main main footer").getByRole("button");
  await anaInput.press("Enter");
  await brunoChat.getByText(firstMessage).waitFor();
  await ana.locator("main main").getByText(firstMessage).waitFor();
  await settle(ana);
  await split("tempo-real", 1.6, brunoChat, "right");
  check("Message delivered to Bruno through RabbitMQ and Socket.IO");
  await brunoChat.click();
  await bruno.locator("main main").getByText(firstMessage).waitFor();
  await settle(bruno);
  await split("tempo-real", 1, bruno.locator("main main").getByText(firstMessage), "right", true);

  // 04 Read receipts
  const read = ana.locator('main main [aria-label="Lida"]').last();
  await read.waitFor();
  await settle(ana);
  await split("leitura", 1.6, read, "left", true);
  check("Ana sees the blue read receipt after Bruno opens the chat");
  const brunoInput = bruno.getByPlaceholder("Digite uma mensagem");
  const reply = "Vi sim! O RabbitMQ já está entregando os eventos.";
  await brunoInput.click();
  await type(brunoInput, reply, "leitura", "split", "right");
  await split("leitura", 0.4, brunoInput, "right");
  await brunoInput.press("Enter");
  await ana.locator("main main").getByText(reply).waitFor();
  await bruno.locator('main main [aria-label="Lida"]').last().waitFor();
  await settle(ana);
  await split("leitura", 2, ana.locator("main main").getByText(reply));
  check("Bruno's reply delivered and marked read by Ana");

  // 05 Group creation
  await ana.setViewportSize(WIDE);
  await bruno.reload({ waitUntil: "networkidle" });
  await online(bruno);
  await settle(ana);
  await shot("grupos", 1.2);
  await newChat.click();
  await modal.waitFor();
  const groupToggle = ana.getByLabel("Criar grupo");
  await groupToggle.check();
  await shot("grupos", 0.6, groupToggle, true);
  const groupName = "Projeto Sistemas Distribuídos";
  const groupField = ana.getByPlaceholder("Nome do grupo");
  await groupField.click();
  await type(groupField, groupName, "grupos");
  await shot("grupos", 0.4, groupField);
  await modal.getByRole("button", { name: /Bruno Costa/ }).click();
  const carlaRow = modal.getByRole("button", { name: /Carla Mendes/ });
  await carlaRow.click();
  await settle(ana);
  await shot("grupos", 1, carlaRow, true);
  await createButton.hover();
  await shot("grupos", 0.5, createButton);
  await createButton.click();
  await ana.locator("main main header").getByText("3 participantes").waitFor();
  await ana.setViewportSize(HALF);
  await toast(bruno, groupName).waitFor();
  await burst("split", "grupos", 10, toast(bruno, groupName), "right");
  await split("grupos", 1.6, toast(bruno, groupName), "right");
  check("Group created and Bruno notified through chat.created");

  // 06 Member management
  await ana.setViewportSize(WIDE);
  await clearToasts(bruno);
  await settle(ana);
  const membersButton = ana.getByRole("button", { name: "Membros" });
  await membersButton.hover();
  await shot("membros", 0.8, membersButton);
  await membersButton.click();
  const members = ana.locator("div.fixed").filter({ hasText: `Membros de ${groupName}` });
  await members.getByText("Administrador").waitFor();
  await settle(ana);
  await shot("membros", 1.6, members.getByText("Administrador"));
  const diegoRow = members.getByRole("button", { name: /Diego Rocha/ });
  await diegoRow.hover();
  await shot("membros", 0.6, diegoRow);
  const diegoBox = await diegoRow.boundingBox();
  await diegoRow.click();
  await toast(ana, "Participante adicionado").waitFor();
  await ana.locator("main main header").getByText("4 participantes").waitFor();
  await burst("single", "membros", 12, diegoBox, "left", true);
  await shot("membros", 1, diegoBox, true);
  check("Diego added by the administrator (participant.added)");
  await clearToasts(ana);
  const removeCarla = members.locator("div.rounded-lg.border").filter({ hasText: "Carla Mendes" }).getByRole("button", { name: "Remover" });
  await removeCarla.hover();
  await shot("membros", 0.7, removeCarla);
  const removeBox = await removeCarla.boundingBox();
  await removeCarla.click();
  await toast(ana, "Participante removido").waitFor();
  await ana.locator("main main header").getByText("3 participantes").waitFor();
  await toast(carla, "removido de um grupo").waitFor();
  await burst("single", "membros", 12, removeBox, "left", true);
  await shot("membros", 1.2, removeBox, true);
  check("Carla removed by the administrator and notified in real time (participant.removed)");
  await members.getByRole("button").first().click();
  await clearToasts(ana);

  // 07 Group conversation, side by side
  await ana.setViewportSize(HALF);
  const brunoGroup = bruno.getByRole("button", { name: new RegExp(groupName) });
  const brunoGroupBox = await brunoGroup.boundingBox();
  await brunoGroup.click();
  await bruno.locator("main main header").getByText("3 participantes").waitFor();
  await settle(bruno);
  await split("grupo-ao-vivo", 1.2, brunoGroupBox, "right", true);
  const groupMessage = "Bora dividir as tarefas: eu fico com o WebSocket Service.";
  await brunoInput.click();
  await type(brunoInput, groupMessage, "grupo-ao-vivo", "split", "right");
  await split("grupo-ao-vivo", 0.4, brunoInput, "right");
  await brunoInput.press("Enter");
  await ana.locator("main main").getByText(groupMessage).waitFor();
  await settle(ana);
  await split("grupo-ao-vivo", 1.6, ana.locator("main main").getByText(groupMessage));
  const answer = "Fechado! Eu cuido do Chat Service e dos testes.";
  await anaInput.click();
  await type(anaInput, answer, "grupo-ao-vivo", "split");
  await split("grupo-ao-vivo", 0.6, sendButton);
  await sendButton.click();
  await bruno.locator("main main").getByText(answer).waitFor();
  await settle(bruno);
  await split("grupo-ao-vivo", 2, bruno.locator("main main").getByText(answer), "right");
  check("Group messages delivered in both directions, with the sender's name");

  // 08 Dark theme
  await ana.setViewportSize(WIDE);
  await settle(ana);
  const themeToggle = ana.getByRole("button", { name: "Ativar tema escuro" });
  await themeToggle.hover();
  await shot("tema", 0.9, themeToggle);
  const themeBox = await themeToggle.boundingBox();
  await themeToggle.click();
  await ana.locator("html.dark").waitFor({ state: "attached" });
  await settle(ana);
  await shot("tema", 1.4, themeBox, true);
  const privateChat = ana.locator("aside").getByRole("button", { name: /Bruno Costa/ });
  await privateChat.click();
  await ana.locator("main main").getByText(reply).waitFor();
  await settle(ana);
  await shot("tema", 1.8, privateChat, true);
  check("Dark theme applied and conversation history reloaded from PostgreSQL");

  await ana.evaluate(() => localStorage.clear());
  await goto(ana, "/login");
  await ana.waitForTimeout(800);
  await animate("closing", 40);

  await writeFile(path.join(output, "scenes.json"), JSON.stringify(scenes, null, 2));
  const validation = { checks, browserErrors: errors, viewport: WIDE };
  await writeFile(path.join(output, "validation.json"), JSON.stringify(validation, null, 2));
  if (errors.length) throw new Error(`Browser errors: ${JSON.stringify(errors)}`);
  console.log(`Captured ${scenes.length} scenes. All ${checks.length} checks passed.`);
  console.log(`Assets: ${output}`);
} finally {
  await browser?.close();
  if (stackStarted) {
    if (process.env.PREVIEW_KEEP_STACK) console.log(`Stack kept running: docker compose -p ${project} down -v`);
    else await docker("compose-down", ["down", "--volumes", "--remove-orphans", "--rmi", "local"]).catch((error) => console.error(error.message));
  }
  for (const log of logs) log.end();
  await rm(runtime, { recursive: true, force: true });
}
