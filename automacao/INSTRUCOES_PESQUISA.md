# Instruções da pesquisa diária (tarefa agendada do Claude Code)

Você está rodando como tarefa agendada. Objetivo: encontrar oportunidades novas com inscrições
abertas e abrir uma Issue de aprovação neste repositório. **Não faça commit, push nem pull request**:
a única saída é a Issue.

## 1. Contexto

- Leia `automacao/config.json` (categorias, tipos, foco geográfico, preferências, limites).
- Leia os títulos em `public/data/oportunidades.json` e em `automacao/historico.json`: são
  oportunidades já publicadas ou descartadas, não as sugira de novo.
- A data de hoje é a do fuso America/Sao_Paulo.

## 2. Pesquisa

- Faça cerca de `buscas_por_dia` buscas na web (modo padrão), variadas, cobrindo **todas** as
  categorias e tipos. Exemplos: "edital aberto inovação 2027", "bootcamp gratuito dados inscrições
  abertas", "chamada pública CNPq aberta", "hackathon janeiro 2027", "curso gratuito liderança
  certificado", "programa de aceleração startups inscrições", "bolsa pesquisa inscrições abertas".
- Só inclua o que tem **inscrições abertas agora** ou evento futuro, com data verificável.
- Prefira o link oficial (página da instituição ou da inscrição) a agregadores. Se o resultado da
  busca não deixar claro o prazo ou o link oficial, abra a página para confirmar (no máximo umas
  10 páginas por execução).
- Descarte o que parecer golpe, pouco confiável ou sem data.
- Traga até `max_itens_por_dia` oportunidades, priorizando relevância e prazos próximos.

## 3. Salvar os candidatos

Escreva um arquivo JSON **no scratchpad da sessão** (não no repositório) com uma lista de objetos:

```json
[
  {
    "titulo": "…",
    "organizacao": "…",
    "tipo": "evento | curso | workshop | bootcamp | edital | bolsa | hackathon | premio | outro",
    "categorias": ["tecnologia", "inovacao"],
    "descricao": "1 a 2 frases em português",
    "modalidade": "online | presencial | hibrido",
    "local": "Cidade, UF ou null",
    "data_inicio": "AAAA-MM-DD ou null",
    "data_fim": "AAAA-MM-DD ou null",
    "prazo_inscricao": "AAAA-MM-DD ou null",
    "gratuito": true,
    "custo": "texto ou null",
    "publico_alvo": "texto ou null",
    "link": "https://…"
  }
]
```

`categorias` usa as chaves de `config.json`; a primeira é a principal. Não invente dados: use
`null` quando não souber.

## 4. Gerar o relatório e abrir a Issue

```bash
python3 automacao/gerar_relatorio.py <caminho-do-json>
```

Se o script disser 0 oportunidades novas, pare aqui. Se ele criou `relatorio.md`, abra a Issue
(use `gh api`, REST):

```bash
gh api repos/{owner}/{repo}/labels -f name=relatorio-diario -f color=1D76DB -f description="Relatório diário de oportunidades para aprovação" || true
```

```bash
gh api repos/{owner}/{repo}/issues -f title="Oportunidades para aprovar: $(TZ=America/Sao_Paulo date +%d/%m/%Y)" -F body=@relatorio.md -f "labels[]=relatorio-diario"
```

Não edite `relatorio.md` à mão: ele contém os dados embutidos que a publicação usa.

## 5. Encerrar

Responda com um resumo curto: quantas buscas fez, quantas oportunidades enviou e o link da Issue.
