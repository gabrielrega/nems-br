"""As entradas das rodadas em linguagem de usuário: tema, rótulo, opções e nome curto.

A tela Novo cenário é montada daqui e da configuração escolhida: só aparece o que a
configuração aceita (chave `entradas` do YAML), com o padrão dela. Uma entrada que não está
aqui aparece mesmo assim, como campo de texto (tests/test_interface.py cobra o cadastro das da
rodada principal).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from nemsbr.entradas import brent

CONFIG_PADRAO = "config/rodadas/fase5.yaml"

TEMAS = {
    "economia": "Preços e economia",
    "petroleo_gas": "Petróleo e gás",
    "eletricidade": "Eletricidade",
    "transporte": "Transporte",
    "carbono": "Carbono e hidrogênio",
    "mundo": "Resto do mundo",
    "outras": "Outras opções do modelo",
}


@dataclass(frozen=True)
class Entrada:
    chave: str
    tema: str
    rotulo: str
    curto: str  # como aparece no nome automático do cenário
    opcoes: dict[str, tuple[str, str]] = field(default_factory=dict)  # valor -> (texto, curto)
    numero: str | None = None  # unidade, quando a entrada é um número ou também aceita um
    passo: float = 1.0
    ajuda: str = ""


_LISTA = [
    Entrada("cenario_brent", "economia", "Preço do Brent", "Brent"),
    Entrada(
        "gas_mundial",
        "economia",
        "Preço mundial do gás em relação ao do petróleo (2025 = 1)",
        "gás mundial",
        numero="vez(es) o de 2025",
        passo=0.1,
        ajuda="Muda o GNL importado e, com a oferta mundial, o gás fora dos EUA e do México. "
        "De 2009 a 2025, foi de 0,5 a 1,9 na Ásia.",
    ),
    Entrada(
        "carvao_mundial",
        "economia",
        "Preço mundial do carvão (2025 = 1)",
        "carvão mundial",
        numero="vez(es) o de 2025",
        passo=0.1,
        ajuda="Muda o custo das usinas a carvão importado, no Norte e no Nordeste. De 2009 a 2025, "
        "foi de 0,7 a 3,8.",
    ),
    Entrada(
        "capacidade_opep",
        "economia",
        "Capacidade da Opep do Oriente Médio",
        "Opep",
        {"constante": ("A de 2025", "de 2025")},
        numero="milhões de b/d",
    ),
    Entrada(
        "crescimento_capacidade_opep",
        "economia",
        "Crescimento da capacidade da Opep",
        "Opep cresce",
        numero="% ao ano",
        passo=0.5,
    ),
    Entrada(
        "cenario_pib",
        "economia",
        "Crescimento do PIB",
        "PIB",
        {
            "tendencia": ("Tendência histórica", "tendência"),
            "alto": ("Alto: trajetória do PDE 2035", "alto"),
            "baixo": ("Baixo: produtividade desde 2010", "baixo"),
        },
    ),
    Entrada(
        "pib_delta",
        "economia",
        "Ajuste no crescimento do PIB",
        "PIB",
        numero="p.p. ao ano",
        passo=0.5,
        ajuda="Soma ao cenário acima. Zero não muda nada.",
    ),
    Entrada(
        "cenario_cambio",
        "economia",
        "Câmbio real",
        "câmbio",
        {
            "referencia": ("Constante no nível de 2025", "de 2025"),
            "valorizado": ("Volta até 2030 à média desde 1999", "valorizado"),
            "desvalorizado": ("Vai até 2030 ao nível de 2002", "desvalorizado"),
        },
        numero="R$/US$",
    ),
    Entrada(
        "volta_ao_pib",
        "economia",
        "Petróleo muda o PIB",
        "petróleo no PIB",
        {
            "ligada": ("Sim, quando sai da referência", "ligado"),
            "desligada": ("Não", "desligado"),
        },
    ),
    Entrada(
        "cenario_recursos",
        "petroleo_gas",
        "Entrada nas reservas de petróleo",
        "reservas",
        {
            "tendencia": ("Média desde 2001", "médias"),
            "alto": ("Alta: 2,2 bilhões de barris por ano", "altas"),
            "baixo": ("Baixa: 0,8 bilhão de barris por ano", "baixas"),
        },
    ),
    Entrada(
        "cenario_reinjecao",
        "petroleo_gas",
        "Reinjeção de gás",
        "reinjeção",
        {
            "empresas": ("Sobe até 2029, como as empresas preveem", "das empresas"),
            "parada": ("Mesma parcela de 2026", "parada"),
        },
    ),
    Entrada(
        "cenario_projetos_gas",
        "petroleo_gas",
        "Projetos novos de gás",
        "projetos de gás",
        {
            "todos": ("Raia e Sergipe Águas Profundas", "todos"),
            "raia": ("Só Raia", "só Raia"),
            "nenhum": ("Nenhum", "nenhum"),
        },
    ),
    Entrada(
        "cenario_bolivia",
        "petroleo_gas",
        "Gás da Bolívia",
        "Bolívia",
        {
            "declinio": ("Acaba em 2032", "acaba em 2032"),
            "mantida": ("Fica no nível de 2026", "mantida"),
        },
    ),
    Entrada(
        "unidades_refino",
        "petroleo_gas",
        "Unidades novas no refino",
        "refino",
        {
            "plano": ("Boaventura e Trem 2 da Rnest em 2030", "com unidades novas"),
            "nenhuma": ("Nenhuma: só a destilação nova", "sem unidades novas"),
        },
    ),
    Entrada(
        "hidrologia",
        "eletricidade",
        "Hidrologia",
        "hidrologia",
        {
            "recente": ("Média desde 2013", "recente"),
            "mlt": ("Média de longo termo (MLT)", "MLT"),
            "2025": ("Observada em 2025", "de 2025"),
            "0.8": ("Seca: 80% da MLT", "seca"),
            "1.2": ("Úmida: 120% da MLT", "úmida"),
            "realizada": ("Realizada em cada ano", "realizada"),
        },
        numero="fração da MLT",
    ),
    Entrada(
        "cenario_hidraulica",
        "eletricidade",
        "Hidrelétricas na hora crítica",
        "hora crítica",
        {
            "seca": ("Pior ano de 2023 a 2026", "seca"),
            "media": ("Média de 2023 a 2026", "média"),
            "crise": ("Como em 2021", "de 2021"),
        },
    ),
    Entrada(
        "custo_renovaveis",
        "eletricidade",
        "Custo das renováveis e baterias",
        "custo das renováveis",
        {
            "conservador": ("Queda conservadora", "conservador"),
            "moderado": ("Queda moderada", "moderado"),
            "constante": ("Constante", "constante"),
        },
    ),
    Entrada(
        "mercado_gd",
        "eletricidade",
        "Mercado da geração distribuída",
        "GD",
        {
            "referencia": ("Telhado próprio", "de telhado"),
            "amplo": ("Amplo, com a geração remota", "ampla"),
        },
    ),
    Entrada(
        "eletrificados",
        "transporte",
        "Ritmo dos carros elétricos e plug-in",
        "eletrificação",
        {
            "referencia": ("Ritmo médio de 32 países", "média"),
            "lento": ("Lento", "lenta"),
            "rapido": ("Rápido", "rápida"),
            "parado": ("Parado no nível atual", "parada"),
        },
    ),
    Entrada(
        "ganho_eficiencia",
        "transporte",
        "Ganho de eficiência dos carros novos",
        "eficiência dos carros",
        numero="% ao ano",
        passo=0.5,
    ),
    Entrada(
        "ganho_caminhoes",
        "transporte",
        "Ganho extra de eficiência no diesel",
        "eficiência no diesel",
        numero="% ao ano",
        passo=0.5,
        ajuda="Além do ritmo histórico.",
    ),
    Entrada(
        "ferrovia",
        "transporte",
        "Parcela das rodovias na carga",
        "rodovias",
        {"constante": ("Constante", "constantes"), "pde": ("A do PDE 2035", "do PDE")},
    ),
    Entrada(
        "elasticidade_diesel",
        "transporte",
        "Resposta do diesel ao preço",
        "elasticidade do diesel",
        numero="elasticidade de longo prazo",
        passo=0.1,
        ajuda="Zero desliga a resposta.",
    ),
    Entrada(
        "cenario_carbono",
        "carbono",
        "Preço de carbono",
        "carbono",
        {
            "zero": ("Sem preço", "zero"),
            "sbce": ("Mercado regulado: US$ 30 em 2040 e 60 em 2050", "SBCE"),
            "aie_nze": (
                "AIE, emissões líquidas zero: US$ 128 em 2035 e 205 em 2050",
                "AIE NZE",
            ),
        },
        numero="US$/t",
    ),
    Entrada(
        "cobertura_carbono",
        "carbono",
        "Quem paga o carbono",
        "carbono em",
        {
            "todos": ("Todos os combustíveis com preço", "todos"),
            "industria_e_eletricidade": (
                "Só indústria e eletricidade",
                "indústria e eletricidade",
            ),
        },
        ajuda="Só tem efeito com preço de carbono.",
    ),
    Entrada(
        "cenario_amonia",
        "carbono",
        "Fábricas de amônia a gás",
        "amônia",
        {
            "atuais": ("Bahia e Sergipe", "atual"),
            "planos": ("Mais Três Lagoas", "com Três Lagoas"),
            "parada": ("Paradas", "parada"),
        },
    ),
    Entrada(
        "projeto_fs",
        "carbono",
        "Captura em Lucas do Rio Verde",
        "captura em Lucas",
        {"sim": ("Entra em 2027", "sim"), "nao": ("Não entra", "não")},
    ),
    Entrada(
        "retro_ano_base",
        "outras",
        "Ano base do teste",
        "ano base",
        {"2010": ("2010", "2010"), "2012": ("2012", "2012")},
    ),
    Entrada(
        "tendencia",
        "outras",
        "Tendência das demandas no teste",
        "tendência",
        {
            "nenhuma": ("Nenhuma", "nenhuma"),
            "pre_amostra": ("A de antes do ano base", "pré-amostra"),
        },
    ),
    Entrada(
        "armazenamento",
        "outras",
        "Reservatórios no teste",
        "reservatórios",
        {"modelo": ("Do modelo", "do modelo"), "realizado": ("Observados", "observados")},
    ),
    Entrada(
        "renovaveis",
        "outras",
        "Eólica e solar no teste",
        "renováveis pela",
        {
            "geracao": ("Pela geração observada", "geração"),
            "capacidade": ("Pela capacidade", "capacidade"),
        },
    ),
    Entrada(
        "utilizacao",
        "outras",
        "Utilização das refinarias no teste",
        "utilização",
        {"fixa": ("A do ano base", "fixa"), "realizada": ("Observada", "observada")},
    ),
    Entrada(
        "vendas_leves",
        "outras",
        "Vendas de carros no teste",
        "vendas de carros",
        {
            "realizadas": ("Observadas", "observadas"),
            "equacao": ("Pela equação do modelo", "do modelo"),
        },
    ),
    Entrada(
        "partida_wham",
        "outras",
        "Cálculo da oferta mundial",
        "cálculo",
        {
            "fria": ("Padrão, igual às rodadas de referência", "padrão"),
            "quente": ("Rápido, para explorar", "rápido"),
        },
        ajuda="O rápido leva de um terço à metade do tempo. O custo do WHAM é o mesmo, mas, quando "
        "há empate, ele pode escolher outra solução.",
    ),
    Entrada(
        "w3",
        "mundo",
        "Demanda do resto do mundo",
        "demanda mundial",
        {
            "desligada": ("Pronta, da EIA (padrão)", "da EIA"),
            "ligada": ("Calculada por setor, com os EUA do AEO2026", "calculada"),
        },
        ajuda="Ligada, vale por inteiro: edifícios, indústria, transportes, eletricidade, carvão e "
        "emissões. As três opções seguintes só funcionam com ela.",
    ),
    Entrada(
        "eletricos_mundo",
        "mundo",
        "Carros elétricos no resto do mundo",
        "elétricos no mundo",
        {
            "eia": ("Projeção da EIA (padrão)", "EIA"),
            "politicas_atuais": ("AIE, só as políticas em vigor", "AIE, políticas atuais"),
            "politicas_declaradas": (
                "AIE, com as políticas anunciadas",
                "AIE, políticas declaradas",
            ),
        },
        ajuda="Precisa da demanda mundial calculada. O Brasil tem entrada própria, e os EUA seguem "
        "o AEO2026.",
    ),
    Entrada(
        "pib_mundo",
        "mundo",
        "Ajuste no PIB do resto do mundo",
        "PIB mundial",
        numero="p.p. ao ano",
        passo=0.5,
        ajuda="Precisa da demanda mundial calculada.",
    ),
    Entrada(
        "eua_mundo",
        "mundo",
        "Estados Unidos no AEO2026",
        "caso dos EUA",
        {
            "central": ("Central, com os limites de emissão de 2024 (padrão)", "central"),
            "sem_regras": ("Sem esses limites para veículos e usinas", "sem limites de emissão"),
        },
        ajuda="Precisa da demanda mundial calculada.",
    ),
    Entrada("fator_brent", "outras", "Fator sobre o Brent", "fator do Brent", numero="fator"),
]
ENTRADAS = {e.chave: e for e in _LISTA}

# nome e grupo de cada configuração; as que não estão aqui aparecem pelo nome do arquivo
CONFIGS = {
    "fase5": ("Modelo completo", "Projeção até 2050"),
    "nems_weps": ("Modelo completo com a oferta mundial", "Projeção até 2050"),
    "nems_weps_brent": ("Oferta mundial, com o Brent calculado", "Projeção até 2050"),
    "retro2010": ("Demandas", "Teste contra o passado"),
    "retro2010_precos": ("Demandas e preços", "Teste contra o passado"),
    "retro2010_refino": ("Refino", "Teste contra o passado"),
    "retro2010_ep": ("Produção de petróleo", "Teste contra o passado"),
    "retro2010_gas": ("Balanço de gás", "Teste contra o passado"),
    "retro2010_eletricidade": ("Eletricidade", "Teste contra o passado"),
    "retro2010_oferta": ("Demandas, preços e refino", "Teste contra o passado"),
    "retro2010_oferta_ep": ("Demandas, preços, refino e petróleo", "Teste contra o passado"),
    "retro2010_completa": ("Completo", "Teste contra o passado"),
    "retro2010_completa_ep": ("Completo, com petróleo", "Teste contra o passado"),
    "weps_w1": ("Demandas dos edifícios", "Só o mundo (WEPS)"),
    "weps_w2": ("Oferta de petróleo e gás", "Só o mundo (WEPS)"),
    "weps_w2_brasil": ("Oferta, com o Brasil do NEMS-BR", "Só o mundo (WEPS)"),
    "fase4": ("Fase 4: reproduz o PDE 2035", "Versões anteriores"),
    "fase3": ("Fase 3: petróleo e gás", "Versões anteriores"),
    "fase2": ("Fase 2: transporte e etanol", "Versões anteriores"),
    "mvp_fase1": ("Fase 1: comércio exterior", "Versões anteriores"),
    "fase0_ben": ("Fase 0: balanço energético", "Versões anteriores"),
}
# o que cada modelo principal faz, para quem vai escolher; nos outros vale a do YAML
DESCRICOES = {
    "fase5": "Energia do Brasil: petróleo, refino, gás, eletricidade, transporte, indústria e "
    "emissões. O modelo decide a expansão elétrica, e a referência não usa números do PDE.",
    "nems_weps": "O modelo completo do Brasil ligado à oferta mundial de petróleo e gás, nos dois "
    "sentidos.",
    "nems_weps_brent": "Como o anterior, mas o Brent sobe quando a demanda pela Opep passa da "
    "capacidade dela.",
}
ORDEM_GRUPOS = [
    "Projeção até 2050",
    "Teste contra o passado",
    "Só o mundo (WEPS)",
    "Versões anteriores",
    "Outras",
]


@dataclass(frozen=True)
class Comparacao:
    """Um conjunto pronto de cenários que varia uma entrada só."""

    chave: str
    titulo: str
    entrada: str
    valores: tuple[str, ...]


COMPARACOES = [
    Comparacao("brent", "Brent baixo e alto", "cenario_brent", ("referencia", "baixo", "alto")),
    Comparacao("pib", "PIB baixo e alto", "cenario_pib", ("tendencia", "baixo", "alto")),
    Comparacao(
        "reservas", "Reservas baixas e altas", "cenario_recursos", ("tendencia", "baixo", "alto")
    ),
    Comparacao("carbono", "Dois preços de carbono", "cenario_carbono", ("zero", "sbce", "aie_nze")),
    Comparacao(
        "eletrificacao",
        "Eletrificação lenta e rápida",
        "eletrificados",
        ("referencia", "lento", "rapido"),
    ),
    Comparacao("hidrologia", "Anos secos e úmidos", "hidrologia", ("recente", "0.8", "1.2")),
]


def normalizar(v: Any) -> str:
    """O valor como texto comparável: 0, 0.0 e '0' são o mesmo."""
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return str(v)


def _numero(v: str) -> str:
    return normalizar(v).replace(".", ",").replace("-", "−")


def rotulo_brent(nome: str) -> str:
    return {"referencia": "Referência"}.get(nome, nome.replace("_", " ").capitalize())


def texto_valor(chave: str, valor: Any, curto: bool = False) -> str:
    v = normalizar(valor)
    e = ENTRADAS.get(chave)
    if chave == "cenario_brent":
        return rotulo_brent(v).lower() if curto else rotulo_brent(v)
    if e is None:
        return v
    if v in e.opcoes:
        return e.opcoes[v][1 if curto else 0]
    try:
        float(v)
    except ValueError:
        return v
    moeda, barra, por = (e.numero or "").partition("/")
    if barra and moeda.endswith("$"):
        return f"{moeda} {_numero(v)}/{por}"
    return f"{_numero(v)} {e.numero}" if e.numero else _numero(v)


def texto_mudanca(chave: str, valor: Any) -> str:
    """'carbono AIE NZE', 'Brent alto', 'PIB +1 p.p. ao ano'."""
    e = ENTRADAS.get(chave)
    txt = texto_valor(chave, valor, curto=True)
    if chave == "pib_delta" and not txt.startswith("−"):
        txt = "+" + txt
    return f"{e.curto if e else chave} {txt}"


def ler_config(raiz: Path, config: str) -> dict:
    return yaml.safe_load((raiz / config).read_text(encoding="utf-8"))


def padroes(raiz: Path, config: str) -> dict[str, str]:
    return {k: normalizar(v) for k, v in (ler_config(raiz, config).get("entradas") or {}).items()}


def mudancas(entradas: dict, base: dict) -> dict[str, str]:
    """As entradas que diferem de `base` (só as que existem nela ou são novas)."""
    return {
        k: normalizar(v) for k, v in entradas.items() if normalizar(v) != normalizar(base.get(k))
    }


def nome_automatico(raiz: Path, config: str, entradas: dict) -> str:
    try:
        base = padroes(raiz, config)
    except (OSError, yaml.YAMLError):
        base = dict(entradas)
    partes = [texto_mudanca(k, v) for k, v in mudancas(entradas, base).items()]
    nome = ", ".join(partes)
    nome = nome[:1].upper() + nome[1:] if nome else "Referência"
    stem = Path(config).stem
    return nome if stem == "fase5" else f"{nome_config(config)}, {nome[:1].lower() + nome[1:]}"


def nome_config(config: str) -> str:
    stem = Path(config).stem
    nome, grupo = CONFIGS.get(stem, (stem, "Outras"))
    return f"Teste, {nome.lower()}" if grupo == "Teste contra o passado" else nome


def configs_por_grupo(raiz: Path) -> dict[str, dict[str, str]]:
    """As que usam o WEPS só aparecem com o pacote do IEO2023 importado (build/weps)."""
    tem_weps = (raiz / "build" / "weps" / "barramento_ieo2023_r.parquet").exists()
    ordem = list(CONFIGS)
    arqs = sorted(
        (raiz / "config" / "rodadas").glob("*.yaml"),
        key=lambda p: (ordem.index(p.stem) if p.stem in ordem else 99, p.stem),
    )
    out: dict[str, dict[str, str]] = {g: {} for g in ORDEM_GRUPOS}
    for p in arqs:
        if "weps" in p.stem and not tem_weps:
            continue
        nome, grupo = CONFIGS.get(p.stem, (p.stem, "Outras"))
        out[grupo][p.relative_to(raiz).as_posix()] = nome
    return {g: c for g, c in out.items() if c}


def opcoes(raiz: Path, chave: str, padrao: str) -> dict[str, str]:
    """Valores e textos da lista de uma entrada. O padrão da configuração sempre está nela."""
    if chave == "cenario_brent":
        ops = {n: rotulo_brent(n) for n in brent.listar(raiz)}
        ops = {k: ops[k] for k in sorted(ops, key=lambda n: (n != "referencia", n))}
    else:
        e = ENTRADAS.get(chave)
        ops = {k: t for k, (t, _) in e.opcoes.items()} if e else {}
        if chave == "hidrologia" and padrao != "realizada":
            ops.pop("realizada", None)  # só existe no período observado
    if ops and padrao not in ops:
        ops = {padrao: texto_valor(chave, padrao), **ops}
    return ops
