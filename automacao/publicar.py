"""Publica no site as oportunidades marcadas na Issue de aprovação.

Lê o evento do GitHub (issue fechada), encontra os itens marcados com [x],
adiciona ao public/data/oportunidades.json e marca os demais como rejeitados.

Uso: python automacao/publicar.py <arquivo_evento.json>
     (no GitHub Actions: $GITHUB_EVENT_PATH)
"""

from __future__ import annotations

import json
import re
import sys
from datetime import timedelta
from pathlib import Path

from comum import ARQ_HISTORICO, ARQ_PUBLICADAS, RAIZ, data_valida, hoje, ler_json, salvar_json

RE_MARCADO = re.compile(r"^\s*[-*]\s*\[[xX]\].*<!--\s*id:([0-9a-f]+)\s*-->", re.M)
RE_PENDENTES = re.compile(r"<!--\s*pendentes:([\w./-]+\.json)\s*-->")
DIAS_APOS_PRAZO = 30  # remove do site oportunidades encerradas há mais que isso


def limpar_encerradas(publicadas: list[dict]) -> list[dict]:
    limite = hoje() - timedelta(days=DIAS_APOS_PRAZO)
    mantidas = []
    for item in publicadas:
        fim = data_valida(item.get("data_fim")) or data_valida(item.get("prazo_inscricao"))
        if fim is None or fim >= limite:
            mantidas.append(item)
    return mantidas


def main(caminho_evento: str) -> int:
    evento = json.loads(Path(caminho_evento).read_text(encoding="utf-8"))
    issue = evento["issue"]
    corpo = issue.get("body") or ""
    descartar_tudo = issue.get("state_reason") == "not_planned"

    achado = RE_PENDENTES.search(corpo)
    if not achado:
        print("Issue sem referência ao arquivo de pendentes; nada a fazer.")
        return 0
    arq_pendentes = (RAIZ / achado.group(1)).resolve()
    if not arq_pendentes.is_relative_to(RAIZ / "automacao" / "pendentes") or not arq_pendentes.exists():
        print(f"Arquivo de pendentes inválido ou já processado: {achado.group(1)}")
        return 0

    pendentes = ler_json(arq_pendentes, [])
    aprovados_ids = set() if descartar_tudo else set(RE_MARCADO.findall(corpo))

    publicadas = ler_json(ARQ_PUBLICADAS, [])
    historico = ler_json(ARQ_HISTORICO, {})
    ids_publicados = {p["id"] for p in publicadas}
    numero = issue.get("number")

    novos = 0
    for item in pendentes:
        aprovado = item["id"] in aprovados_ids
        registro = historico.setdefault(item["id"], {"titulo": item["titulo"]})
        registro["status"] = "publicado" if aprovado else "rejeitado"
        registro["issue"] = numero
        if aprovado and item["id"] not in ids_publicados:
            item["publicado_em"] = hoje().isoformat()
            publicadas.append(item)
            novos += 1

    publicadas = limpar_encerradas(publicadas)
    publicadas.sort(key=lambda i: i.get("prazo_inscricao") or i.get("data_inicio") or "9999")

    salvar_json(ARQ_PUBLICADAS, publicadas)
    salvar_json(ARQ_HISTORICO, historico)
    arq_pendentes.unlink()

    print(f"{novos} publicadas, {len(pendentes) - novos} descartadas.")
    resumo = RAIZ / "resumo-publicacao.txt"
    resumo.write_text(
        f"Publiquei **{novos}** oportunidade(s) no site e descartei {len(pendentes) - novos}.",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
