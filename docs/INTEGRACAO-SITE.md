# Como mostrar as oportunidades no site (AI Studio)

As oportunidades aprovadas ficam em **`public/data/oportunidades.json`**.
Num app do AI Studio (Vite + React), tudo dentro de `public/` é servido na raiz do site,
então o arquivo fica disponível em **`/data/oportunidades.json`**.

Quando você subir o código do site para este repositório, mantenha a pasta `public/data/`.

> Se o site estiver hospedado em outro lugar e não neste repositório, use a URL “raw”:
> `https://raw.githubusercontent.com/biancadccontato-crypto/Portf-lio-e-Oportunidades/main/public/data/oportunidades.json`
> (só funciona com o repositório público).

## Formato de cada oportunidade

```ts
export type Categoria =
  | "tecnologia"
  | "empreendedorismo"
  | "pesquisa-cientifica"
  | "soft-skills"
  | "inovacao";

export interface Oportunidade {
  id: string;
  titulo: string;
  organizacao: string;
  tipo: "evento" | "curso" | "workshop" | "bootcamp" | "edital" | "bolsa" | "hackathon" | "premio" | "outro";
  categorias: Categoria[];          // a primeira é a principal
  descricao: string;
  modalidade: "online" | "presencial" | "hibrido";
  local: string | null;
  data_inicio: string | null;       // AAAA-MM-DD
  data_fim: string | null;
  prazo_inscricao: string | null;
  gratuito: boolean | null;
  custo: string | null;
  publico_alvo: string | null;
  link: string;
  encontrado_em: string;
  publicado_em: string;
}
```

## Prompt pronto para o AI Studio

Cole isto no AI Studio para ele criar a página no seu site:

> Crie uma página "Oportunidades" que carrega `fetch("/data/oportunidades.json")` (lista de objetos
> no formato do tipo `Oportunidade` acima). Mostre abas por categoria: Tecnologia, Empreendedorismo,
> Pesquisa científica, Soft skills e Inovação (um item aparece em todas as categorias da sua lista
> `categorias`). Cada card mostra título, organização, tipo, modalidade/local, prazo de inscrição
> (formato dd/mm/aaaa), selo "Gratuito" quando `gratuito` for true, descrição e botão "Inscrever-se"
> que abre `link` em nova aba. Esconda itens cujo `prazo_inscricao` (ou `data_fim`) já passou.
> Adicione filtros por tipo e modalidade e uma busca por texto.

## Exemplo mínimo em React

```tsx
import { useEffect, useMemo, useState } from "react";
import type { Oportunidade, Categoria } from "./types";

const CATEGORIAS: Record<Categoria, string> = {
  tecnologia: "Tecnologia",
  empreendedorismo: "Empreendedorismo",
  "pesquisa-cientifica": "Pesquisa científica",
  "soft-skills": "Soft skills",
  inovacao: "Inovação",
};

const br = (d: string | null) => (d ? d.split("-").reverse().join("/") : "");

export function Oportunidades() {
  const [itens, setItens] = useState<Oportunidade[]>([]);
  const [aba, setAba] = useState<Categoria>("tecnologia");

  useEffect(() => {
    fetch("/data/oportunidades.json").then((r) => r.json()).then(setItens);
  }, []);

  const hoje = new Date().toISOString().slice(0, 10);
  const visiveis = useMemo(
    () =>
      itens.filter(
        (o) => o.categorias.includes(aba) && (o.prazo_inscricao ?? o.data_fim ?? "9999") >= hoje
      ),
    [itens, aba, hoje]
  );

  return (
    <section>
      <nav>
        {Object.entries(CATEGORIAS).map(([chave, nome]) => (
          <button key={chave} onClick={() => setAba(chave as Categoria)} aria-pressed={aba === chave}>
            {nome}
          </button>
        ))}
      </nav>
      {visiveis.map((o) => (
        <article key={o.id}>
          <h3>{o.titulo}</h3>
          <p>{o.organizacao} · {o.tipo} · {o.modalidade}{o.local ? ` · ${o.local}` : ""}</p>
          {o.prazo_inscricao && <p>Inscrições até {br(o.prazo_inscricao)}</p>}
          {o.gratuito && <span>Gratuito</span>}
          <p>{o.descricao}</p>
          <a href={o.link} target="_blank" rel="noopener noreferrer">Inscrever-se</a>
        </article>
      ))}
    </section>
  );
}
```
