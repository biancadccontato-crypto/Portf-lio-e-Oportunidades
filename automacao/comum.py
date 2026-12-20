"""Funções compartilhadas entre a pesquisa diária e a publicação."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
DIR_AUTOMACAO = RAIZ / "automacao"
DIR_PENDENTES = DIR_AUTOMACAO / "pendentes"
ARQ_CONFIG = DIR_AUTOMACAO / "config.json"
ARQ_HISTORICO = DIR_AUTOMACAO / "historico.json"
ARQ_PUBLICADAS = RAIZ / "public" / "data" / "oportunidades.json"

FUSO = ZoneInfo("America/Sao_Paulo")


def hoje() -> date:
    return datetime.now(FUSO).date()


def ler_json(caminho: Path, padrao):
    if not caminho.exists():
        return padrao
    texto = caminho.read_text(encoding="utf-8").strip()
    return json.loads(texto) if texto else padrao


def salvar_json(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def normalizar_url(url: str) -> str:
    """Remove parâmetros de rastreamento, fragmento e barra final para deduplicar."""
    partes = urlsplit(url.strip())
    query = "&".join(
        p
        for p in partes.query.split("&")
        if p and not re.match(r"(utm_|fbclid|gclid|ref=|source=)", p, re.I)
    )
    caminho = partes.path.rstrip("/")
    return urlunsplit(
        (partes.scheme.lower(), partes.netloc.lower().removeprefix("www."), caminho, query, "")
    )


def gerar_id(link: str) -> str:
    return hashlib.sha1(normalizar_url(link).encode("utf-8")).hexdigest()[:10]


def data_valida(valor) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def data_br(valor) -> str:
    d = data_valida(valor)
    return d.strftime("%d/%m/%Y") if d else ""
