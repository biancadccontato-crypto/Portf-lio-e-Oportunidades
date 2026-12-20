"""Valida os candidatos encontrados pela pesquisa e monta o corpo da Issue de aprovação.

A pesquisa em si é feita pela tarefa agendada do Claude Code (veja
automacao/INSTRUCOES_PESQUISA.md), que salva o que encontrou em um JSON.

Uso: python automacao/gerar_relatorio.py candidatos.json
Gera: relatorio.md  (com os dados completos embutidos num comentário oculto)
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

from comum import (
    ARQ_CONFIG,
    ARQ_HISTORICO,
    ARQ_PUBLICADAS,
    RAIZ,
    data_br,
    data_valida,
    gerar_id,
    hoje,
    ler_json,
)

CAMPOS_TEXTO = ["titulo", "organizacao", "descricao", "link"]
CAMPOS_OPCIONAIS = ["local", "data_inicio", "data_fim", "prazo_inscricao", "custo", "publico_alvo"]


def ids_em_issues_abertas() -> set[str]:
    """IDs já sugeridos em relatórios que ainda aguardam aprovação."""
    try:
        saida = subprocess.run(
            ["gh", "api", "repos/{owner}/{repo}/issues?labels=relatorio-diario&state=open&per_page=100"],
            capture_output=True, text=True, check=True, cwd=RAIZ,
        ).stdout
        corpos = " ".join(i.get("body") or "" for i in json.loads(saida))
        return set(re.findall(r"<!--\s*id:([0-9a-f]+)\s*-->", corpos))
    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as erro:
        print(f"Aviso: não consegui ler as issues abertas ({erro}).", file=sys.stderr)
        return set()


def validar(item: dict, config: dict) -> dict | None:
    if not all(isinstance(item.get(c), str) and item[c].strip() for c in CAMPOS_TEXTO):
        return None
    if not item["link"].startswith("http"):
        return None
    limpo = {c: item[c].strip() for c in CAMPOS_TEXTO}
    limpo["tipo"] = item.get("tipo") if item.get("tipo") in config["tipos"] else "outro"
    categorias = [c for c in item.get("categorias") or [] if c in config["categorias"]]
    if not categorias:
        return None
    limpo["categorias"] = list(dict.fromkeys(categorias))
    modalidade = item.get("modalidade")
    limpo["modalidade"] = modalidade if modalidade in ("online", "presencial", "hibrido") else "online"
    for campo in CAMPOS_OPCIONAIS:
        valor = item.get(campo)
        limpo[campo] = valor.strip() if isinstance(valor, str) and valor.strip() else None
    for campo in ("data_inicio", "data_fim", "prazo_inscricao"):
        d = data_valida(limpo[campo])
        limpo[campo] = d.isoformat() if d else None
    limpo["gratuito"] = item.get("gratuito") if isinstance(item.get("gratuito"), bool) else None
    return limpo


def filtrar(itens: list[dict], config: dict, excluir: set[str]) -> list[dict]:
    hoje_ = hoje()
    filtrados, vistos = [], set(excluir)
    for bruto in itens:
        item = validar(bruto, config)
        if not item:
            print(f"Descartado (dados incompletos): {bruto.get('titulo')}", file=sys.stderr)
            continue
        item["id"] = gerar_id(item["link"])
        if item["id"] in vistos:
            continue
        prazo = data_valida(item["prazo_inscricao"]) or data_valida(item["data_fim"])
        if prazo and prazo < hoje_:
            print(f"Descartado (encerrado): {item['titulo']}", file=sys.stderr)
            continue
        item["encontrado_em"] = hoje_.isoformat()
        vistos.add(item["id"])
        filtrados.append(item)
    filtrados.sort(key=lambda i: i["prazo_inscricao"] or "9999")
    return filtrados[: config["max_itens_por_dia"]]


def nome_categoria(config: dict, chave: str) -> str:
    return config["categorias"].get(chave, chave).split(" (")[0]


def linha_item(item: dict, config: dict) -> str:
    detalhes = [item["organizacao"], item["tipo"].capitalize(), item["modalidade"].capitalize()]
    if item["local"] and item["modalidade"] != "online":
        detalhes.append(item["local"])
    if item["prazo_inscricao"]:
        detalhes.append(f"inscrições até **{data_br(item['prazo_inscricao'])}**")
    elif item["data_inicio"]:
        detalhes.append(f"início {data_br(item['data_inicio'])}")
    if item["gratuito"] is True:
        detalhes.append("gratuito")
    elif item["custo"]:
        detalhes.append(item["custo"])
    outras = ", ".join(nome_categoria(config, c) for c in item["categorias"][1:])
    if outras:
        detalhes.append(f"também em: {outras}")
    return (
        f"- [ ] **{item['titulo']}** <!-- id:{item['id']} -->\n"
        f"  {' · '.join(detalhes)}\n"
        f"  {item['descricao']} [Abrir link]({item['link']})"
    )


def montar_relatorio(itens: list[dict], config: dict) -> str:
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
    for chave in config["categorias"]:
        do_grupo = [i for i in itens if i["categorias"][0] == chave]
        if do_grupo:
            partes.append(f"### {nome_categoria(config, chave)}")
            partes.extend(linha_item(i, config) for i in do_grupo)
            partes.append("")
    dados = base64.b64encode(json.dumps(itens, ensure_ascii=False).encode("utf-8")).decode()
    partes.append(f"<!-- dados:{dados} -->")
    return "\n".join(partes)


def main(caminho: str) -> int:
    config = ler_json(ARQ_CONFIG, {})
    candidatos = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if isinstance(candidatos, dict):
        candidatos = candidatos.get("oportunidades", [])

    excluir = set(ler_json(ARQ_HISTORICO, {}))
    excluir |= {p["id"] for p in ler_json(ARQ_PUBLICADAS, [])}
    excluir |= ids_em_issues_abertas()

    itens = filtrar(candidatos, config, excluir)
    print(f"{len(itens)} oportunidades novas (de {len(candidatos)} candidatas).")
    destino = RAIZ / "relatorio.md"
    if itens:
        destino.write_text(montar_relatorio(itens, config), encoding="utf-8")
    elif destino.exists():
        destino.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
