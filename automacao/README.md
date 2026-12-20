# Automação de oportunidades

Todo dia a automação pesquisa na web eventos, cursos, workshops, bootcamps, editais, bolsas e
hackathons abertos em **tecnologia, empreendedorismo, pesquisa científica, soft skills e inovação**,
e abre uma **Issue** no GitHub com o relatório. Você marca o que aprova, fecha a Issue, e os itens
aprovados vão para `public/data/oportunidades.json`, que o site lê por categoria.

```
07:17 (Brasília)  Pesquisa (Claude + busca na web)
       │
       ▼
Issue "Oportunidades para aprovar: dd/mm/aaaa"   ← você recebe por e-mail
       │  marque [x] o que aprova e clique em "Close as completed"
       ▼
public/data/oportunidades.json  →  site (abas por categoria)
```

## Configuração (uma vez só)

1. **Chave da API do Claude**: crie uma chave em <https://platform.claude.com/settings/keys>
   (é uma conta da Claude Console, separada do claude.ai, cobrada por uso).
2. No GitHub, abra o repositório → **Settings → Secrets and variables → Actions → New repository
   secret**. Nome: `ANTHROPIC_API_KEY`, valor: a chave.
3. **Settings → Actions → General → Workflow permissions**: marque **Read and write permissions**.
4. Garanta que estes arquivos estejam no branch principal (`main`): agendamentos e gatilhos de
   Issue do GitHub Actions só rodam a partir do branch principal.
5. Para testar sem esperar o dia seguinte: aba **Actions → Pesquisa diária de oportunidades →
   Run workflow**.
6. Para receber o relatório por e-mail, deixe o repositório como **Watch** (o padrão para o dono).

## Como aprovar

- Abra a Issue do dia, marque a caixinha `[x]` de cada oportunidade que quer no site.
- Feche com **Close as completed**: os marcados são publicados, os demais descartados.
- **Close as not planned** descarta tudo.
- Itens descartados ou já publicados não voltam a ser sugeridos (`automacao/historico.json`).
- Oportunidades encerradas há mais de 30 dias saem do site automaticamente na próxima publicação.

## Ajustes

Edite `automacao/config.json`:

| Campo | Para que serve |
|---|---|
| `categorias` | Categorias do site e o que cada uma abrange (a chave é usada no JSON) |
| `tipos` | Tipos de oportunidade aceitos |
| `foco_geografico` / `preferencias` | Orientação da pesquisa |
| `max_itens_por_dia` | Limite de itens por relatório |
| `modelo` / `esforco` / `max_buscas_web` | Modelo do Claude, profundidade e nº de buscas (afetam custo) |

O horário fica em `.github/workflows/pesquisa-diaria.yml` (`cron`, em UTC: `17 10 * * *` = 07:17 em Brasília).

## Rodar localmente

```bash
pip install -r automacao/requirements.txt
```

```bash
ANTHROPIC_API_KEY=... python automacao/pesquisar.py
```

Gera `automacao/pendentes/AAAA-MM-DD.json` e `relatorio.md` (o texto que vira a Issue).

## Arquivos

- `automacao/pesquisar.py`: pesquisa com Claude (busca e leitura de páginas) e monta o relatório.
- `automacao/publicar.py`: lê a Issue fechada e publica os itens marcados.
- `.github/workflows/pesquisa-diaria.yml` e `publicar-aprovados.yml`: agendamento e publicação.
- `public/data/oportunidades.json`: dados que o site consome. Veja `docs/INTEGRACAO-SITE.md`.
