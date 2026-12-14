// Cliente de linha de comando para a API intermediária.
// Usa só a biblioteca padrão do Node (fetch e streams).
//   AURORA_CHAVE=aur_... node cliente/perguntar.mjs "pergunta"

const URL_API = process.env.AURORA_API ?? "http://127.0.0.1:8009";
const chave = process.env.AURORA_CHAVE;
const pergunta = process.argv[2];

const resposta = await fetch(`${URL_API}/v1/respostas/fluxo`, {
  method: "POST",
  headers: {
    Authorization: `Bearer ${chave}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({ texto: pergunta }),
  signal: AbortSignal.timeout(60_000),
});
if (!resposta.ok) {
  const { detail } = await resposta.json();
  console.error(`erro ${resposta.status}: ${detail}`);
  process.exit(1);
}

// Eventos SSE são blocos separados por linha em branco.
let pendente = "";
const texto = resposta.body.pipeThrough(new TextDecoderStream());
for await (const pedaco of texto) {
  pendente += pedaco;
  const blocos = pendente.split("\n\n");
  pendente = blocos.pop();
  for (const bloco of blocos) tratar(bloco);
}

function tratar(bloco) {
  const campos = {};
  for (const linha of bloco.split("\n")) {
    if (linha.startsWith(":")) continue; // comentário (ping)
    const i = linha.indexOf(": ");
    campos[linha.slice(0, i)] = linha.slice(i + 2);
  }
  const dados = JSON.parse(campos.data ?? "null");
  if (campos.event === "trecho") process.stdout.write(dados);
  if (campos.event === "fim") {
    console.log(`\n[custo US$ ${dados.custo_usd}]`);
  }
  if (campos.event === "erro") {
    console.log(`\n[${dados.mensagem}]`);
  }
}
