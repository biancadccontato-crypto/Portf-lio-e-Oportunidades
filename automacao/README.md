# Automação de oportunidades

Todo dia a automação pesquisa na web eventos, cursos, workshops, bootcamps, editais, bolsas e
hackathons abertos em **tecnologia, empreendedorismo, pesquisa científica, soft skills e inovação**,
e abre uma **Issue** no GitHub com o relatório. Você marca o que aprova, fecha a Issue, e os itens
aprovados vão para `public/data/oportunidades.json`, que o site lê por categoria.

```
Todo dia  Tarefa agendada do Claude Code (usa o seu plano, sem API)
   │      segue automacao/INSTRUCOES_PESQUISA.md: busca na web e abre a Issue
   ▼
Issue "Oportunidades para aprovar: dd/mm/aaaa"   ← você recebe por e-mail
   │      marque [x] o que aprova e clique em "Close as completed"
   ▼
GitHub Actions (grátis) → public/data/oportunidades.json → site (abas por categoria)
```

## Configuração

1. **Settings → Actions → General → Workflow permissions**: marque **Read and write permissions**
   (para a publicação gravar o JSON).
2. Estes arquivos precisam estar no branch principal (`main`): a tarefa agendada começa de um clone
   do `main`, e o gatilho de publicação do GitHub Actions só roda a partir dele.
3. A tarefa agendada fica na sua conta do Claude (claude.ai/code → tarefas agendadas), onde dá para
   pausar, mudar o horário ou rodar na hora. Cada execução consome parte dos limites de uso do seu
   plano; acompanhe em claude.ai → Settings → Usage.
4. Para receber o relatório por e-mail, deixe o repositório como **Watch** (o padrão para o dono).

## Como aprovar

- Abra a Issue do dia, marque a caixinha `[x]` de cada oportunidade que quer no site.
- Feche com **Close as completed**: os marcados são publicados, os demais descartados.
- **Close as not planned** descarta tudo.
- Itens descartados ou já publicados não voltam a ser sugeridos (`automacao/historico.json`).
- Oportunidades encerradas há mais de 30 dias saem do site automaticamente na próxima publicação.

## Ajustes

- `automacao/config.json`: categorias (a chave é usada no JSON), tipos aceitos, foco geográfico,
  preferências, `max_itens_por_dia` e `buscas_por_dia` (mais buscas = mais uso do plano).
- `automacao/INSTRUCOES_PESQUISA.md`: o passo a passo que a tarefa agendada segue.

## Arquivos

- `automacao/INSTRUCOES_PESQUISA.md`: instruções da pesquisa diária.
- `automacao/gerar_relatorio.py`: valida e deduplica os candidatos e monta a Issue (com os dados
  completos embutidos num comentário oculto).
- `automacao/publicar.py` + `.github/workflows/publicar-aprovados.yml`: quando a Issue é fechada,
  publica os itens marcados.
- `automacao/historico.json`: o que já foi publicado ou descartado (evita repetição).
- `public/data/oportunidades.json`: dados que o site consome. Veja `docs/INTEGRACAO-SITE.md`.
