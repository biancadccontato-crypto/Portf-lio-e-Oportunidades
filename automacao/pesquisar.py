"""Pesquisa diária de oportunidades com Claude + busca na web.

Gera:
  - automacao/pendentes/AAAA-MM-DD.json  (candidatos aguardando aprovação)
  - relatorio.md                          (corpo da Issue de aprovação)

Uso: ANTHROPIC_API_KEY=... python automacao/pesquisar.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import anthropic

from comum import (
    ARQ_CONFIG,
    ARQ_HISTORICO,
    ARQ_PUBLICADAS,
    DIR_PENDENTES,
    RAIZ,
    data_br,
    data_valida,
    gerar_id,
    hoje,
    ler_json,
    salvar_json,
)

BETAS = ["server-side-fallback-2026-07-01"]


def esquema_saida(config: dict) -> dict:
    texto_ou_nulo = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    item = {
        "type": "object",
        "properties": {
            "titulo": {"type": "string"},
            "organizacao": {"type": "string"},
            "tipo": {"type": "string", "enum": config["tipos"]},
            "categorias": {
                "type": "array",
                "items": {"type": "string", "enum": list(config["categorias"])},
            },
            "descricao": {"type": "string"},
            "modalidade": {"type": "string", "enum": ["online", "presencial", "hibrido"]},
            "local": texto_ou_nulo,
            "data_inicio": texto_ou_nulo,
            "data_fim": texto_ou_nulo,
            "prazo_inscricao": texto_ou_nulo,
            "gratuito": {"anyOf": [{"type": "boolean"}, {"type": "null"}]},
            "custo": texto_ou_nulo,
            "publico_alvo": texto_ou_nulo,
            "link": {"type": "string"},
        },
        "required": [
            "titulo", "organizacao", "tipo", "categorias", "descricao", "modalidade",
            "local", "data_inicio", "data_fim", "prazo_inscricao", "gratuito", "custo",
            "publico_alvo", "link",
        ],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"oportunidades": {"type": "array", "items": item}},
        "required": ["oportunidades"],
        "additionalProperties": False,
    }


def prompt_pesquisa(config: dict, ja_vistos: list[str]) -> str:
    categorias = "\n".join(f"- `{k}`: {v}" for k, v in config["categorias"].items())
    vistos = "\n".join(f"- {t}" for t in ja_vistos) or "- (nenhuma ainda)"
    return f"""Hoje é {hoje().isoformat()}. Você é pesquisadora de oportunidades para um portfólio pessoal.

Pesquise na web oportunidades **com inscrições abertas agora** (prazo de inscrição ainda não vencido, ou evento futuro) dos tipos: {", ".join(config["tipos"])}.

Categorias de interesse:
{categorias}

Foco geográfico: {config["foco_geografico"]}.
{config["preferencias"]}

Regras:
1. Faça várias buscas variadas cobrindo TODAS as categorias e tipos (ex.: "edital aberto inovação {hoje().year}", "bootcamp gratuito dados inscrições abertas", "chamada pública CNPq", "hackathon {hoje().strftime('%B %Y')}", "curso gratuito liderança certificado"...).
2. Confirme cada oportunidade na página oficial (use web_fetch quando precisar) e use o link da página oficial de inscrição ou divulgação, não de agregadores, quando possível.
3. Descarte o que já encerrou, o que não tem data/prazo verificável recente, e o que parece golpe ou pouco confiável.
4. Não repita oportunidades já vistas (lista abaixo).
5. Traga até {config["max_itens_por_dia"]} oportunidades, priorizando as mais relevantes e com prazos mais próximos.

Já vistas (não repetir):
{vistos}

Para cada oportunidade, liste: título, organização, tipo, categorias (uma ou mais das chaves acima), descrição curta em português (1 a 2 frases), modalidade (online/presencial/híbrido), local, data de início, data de fim, prazo de inscrição (AAAA-MM-DD), se é gratuito, custo, público-alvo e link oficial."""


def pesquisar(client: anthropic.Anthropic, config: dict, ja_vistos: list[str]) -> str:
    tools = [
        {
            "type": "web_search_20260318",
            "name": "web_search",
            "max_uses": config["max_buscas_web"],
            "user_location": {
                "type": "approximate",
                "country": "BR",
                "timezone": "America/Sao_Paulo",
            },
        },
        {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 20},
    ]
    messages = [{"role": "user", "content": prompt_pesquisa(config, ja_vistos)}]
    container = None

    for _ in range(8):  # retomadas de pause_turn
        extra = {"container": container} if container else {}
        with client.beta.messages.stream(
            model=config["modelo"],
            max_tokens=64000,
            betas=BETAS,
            fallbacks="default",
            thinking={"type": "adaptive"},
            output_config={"effort": config["esforco"]},
            tools=tools,
            messages=messages,
            **extra,
        ) as stream:
            resposta = stream.get_final_message()

        if getattr(resposta, "container", None):
            container = resposta.container.id
        if resposta.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": resposta.content})
    else:
        raise RuntimeError("A pesquisa não terminou após várias retomadas.")

    if resposta.stop_reason == "refusal":
        raise RuntimeError(f"Pesquisa recusada pelo modelo: {resposta.stop_details}")

    texto = "\n".join(b.text for b in resposta.content if b.type == "text").strip()
    if not texto:
        raise RuntimeError("A pesquisa não retornou texto.")
    return texto


def estruturar(client: anthropic.Anthropic, config: dict, texto: str) -> list[dict]:
    resposta = client.beta.messages.create(
        model=config["modelo"],
        max_tokens=16000,
        betas=BETAS,
        fallbacks="default",
        output_config={
            "effort": "low",
            "format": {"type": "json_schema", "schema": esquema_saida(config)},
        },
        messages=[
            {
                "role": "user",
                "content": (
                    "Converta a lista de oportunidades abaixo para o formato JSON pedido. "
                    "Datas em AAAA-MM-DD (null se desconhecida). Não invente dados: use null "
                    "quando a informação não estiver no texto. Ignore itens sem link.\n\n"
                    + texto
                ),
            }
        ],
    )
    if resposta.stop_reason == "refusal":
        raise RuntimeError(f"Estruturação recusada: {resposta.stop_details}")
    bruto = next(b.text for b in resposta.content if b.type == "text")
    return json.loads(bruto)["oportunidades"]


def filtrar(itens: list[dict], historico: dict, max_itens: int) -> list[dict]:
    hoje_ = hoje()
    vistos: set[str] = set()
    filtrados = []
    for item in itens:
        if not item.get("link", "").startswith("http"):
            continue
        item["id"] = gerar_id(item["link"])
        if item["id"] in historico or item["id"] in vistos:
            continue
        prazo = data_valida(item.get("prazo_inscricao")) or data_valida(item.get("data_fim"))
        if prazo and prazo < hoje_:
            continue
        for campo in ("data_inicio", "data_fim", "prazo_inscricao"):
            d = data_valida(item.get(campo))
            item[campo] = d.isoformat() if d else None
        item["categorias"] = item.get("categorias") or ["inovacao"]
        item["encontrado_em"] = hoje_.isoformat()
        vistos.add(item["id"])
        filtrados.append(item)
    filtrados.sort(key=lambda i: i.get("prazo_inscricao") or "9999")
    return filtrados[:max_itens]


def linha_item(item: dict, config: dict) -> str:
    detalhes = [item["organizacao"], item["tipo"].capitalize(), item["modalidade"].capitalize()]
    if item.get("local") and item["modalidade"] != "online":
        detalhes.append(item["local"])
    if item.get("prazo_inscricao"):
        detalhes.append(f"inscrições até **{data_br(item['prazo_inscricao'])}**")
    elif item.get("data_inicio"):
        detalhes.append(f"início {data_br(item['data_inicio'])}")
    if item.get("gratuito") is True:
        detalhes.append("gratuito")
    elif item.get("custo"):
        detalhes.append(item["custo"])
    outras = ", ".join(
        config["categorias"].get(c, c).split(" (")[0] for c in item["categorias"][1:]
    )
    if outras:
        detalhes.append(f"também em: {outras}")
    return (
        f"- [ ] **{item['titulo']}** <!-- id:{item['id']} -->\n"
        f"  {' · '.join(detalhes)}\n"
        f"  {item['descricao']} [Abrir link]({item['link']})"
    )


def montar_relatorio(itens: list[dict], config: dict, arq_pendentes: Path) -> str:
    partes = [
        f"## Relatório de oportunidades: {hoje().strftime('%d/%m/%Y')}",
        "",
        f"Encontrei **{len(itens)}** oportunidades novas.",
        "",
        "**Como aprovar:** marque a caixinha `[x]` das oportunidades que devem ir para o site "
        "e depois feche esta issue com **Close as completed**. Itens não marcados são descartados "
        "(e não voltam a ser sugeridos). Fechar como **Close as not planned** descarta tudo.",
        "",
    ]
    for chave, nome in config["categorias"].items():
        do_grupo = [i for i in itens if i["categorias"][0] == chave]
        if not do_grupo:
            continue
        partes.append(f"### {nome.split(' (')[0]}")
        partes.extend(linha_item(i, config) for i in do_grupo)
        partes.append("")
    caminho_rel = arq_pendentes.relative_to(RAIZ).as_posix()
    partes.append(f"<!-- pendentes:{caminho_rel} -->")
    return "\n".join(partes)


def main() -> int:
    config = ler_json(ARQ_CONFIG, {})
    historico: dict = ler_json(ARQ_HISTORICO, {})
    publicadas = ler_json(ARQ_PUBLICADAS, [])

    ja_vistos = [p["titulo"] for p in publicadas][-150:]
    ja_vistos += [v["titulo"] for v in historico.values() if v.get("titulo")][-150:]

    client = anthropic.Anthropic()
    texto = pesquisar(client, config, ja_vistos)
    itens = filtrar(estruturar(client, config, texto), historico, config["max_itens_por_dia"])

    print(f"{len(itens)} oportunidades novas encontradas.")
    if not itens:
        return 0

    arq_pendentes = DIR_PENDENTES / f"{hoje().isoformat()}.json"
    salvar_json(arq_pendentes, itens)
    for item in itens:
        historico[item["id"]] = {
            "status": "pendente",
            "titulo": item["titulo"],
            "data": hoje().isoformat(),
        }
    salvar_json(ARQ_HISTORICO, historico)
    (RAIZ / "relatorio.md").write_text(montar_relatorio(itens, config, arq_pendentes), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
