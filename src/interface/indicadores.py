"""O que o Painel mostra: indicadores-chave e gráficos por tema, a partir do barramento.

Cada medida é uma soma de séries do barramento vezes um fator, às vezes dividida por outra
soma. Uma medida cuja série não existe na rodada (versões anteriores, módulos isolados) não
aparece.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

Termo = tuple[str, str]  # (variável, setor), na região BR ou, sem ela, MUNDO


@dataclass(frozen=True)
class Medida:
    termos: tuple[Termo, ...]
    fator: float = 1.0
    sobre: tuple[Termo, ...] = ()


@dataclass(frozen=True)
class Indicador:
    id: str
    tema: str
    nome: str
    unidade: str
    casas: int
    medida: Medida
    nota: str = ""


@dataclass(frozen=True)
class Grafico:
    id: str
    tema: str
    titulo: str
    unidade: str
    casas: int
    partes: tuple[tuple[str, Medida], ...]  # uma parte: linha por cenário; várias: área
    nota: str = ""


def _m(variavel: str, *setores: str, fator: float = 1.0) -> Medida:
    return Medida(tuple((variavel, s) for s in (setores or ("total",))), fator)


def _partes(variavel: str, fator: float = 1.0, **setores: str) -> tuple[tuple[str, Medida], ...]:
    return tuple((nome, _m(variavel, s, fator=fator)) for s, nome in setores.items())


TEMAS = {
    "economia": "Economia",
    "petroleo": "Petróleo",
    "derivados": "Derivados",
    "gas": "Gás",
    "eletricidade": "Eletricidade",
    "transporte": "Transporte",
    "demanda": "Consumo",
    "emissoes": "Emissões",
}

_FONTES = ("hidro", "eolica", "solar", "biomassa", "gas", "nuclear", "carvao", "oleo")
_RENOVAVEIS = ("hidro", "eolica", "solar", "biomassa")
_CONSUMO_RODOVIARIO = ("biodiesel", "diesel_a", "etanol_anidro", "etanol_hidratado", "gasolina_a")
_MTEP = 1e-3

INDICADORES = [
    Indicador("brent", "economia", "Brent", "US$/barril", 1, _m("brent")),
    Indicador("pib", "economia", "PIB", "2025 = 100", 1, _m("pib_indice", fator=100)),
    Indicador(
        "producao_petroleo",
        "petroleo",
        "Produção de petróleo",
        "milhões de b/d",
        2,
        _m("producao_petroleo", fator=1e-3),
    ),
    Indicador(
        "exportacao_petroleo",
        "petroleo",
        "Exportação de petróleo",
        "milhões de b/d",
        2,
        _m("comercio_volume", "petroleo_exportacao", fator=1e-3),
    ),
    Indicador(
        "saldo_externo",
        "petroleo",
        "Saldo externo de petróleo e derivados",
        "US$ bilhões por ano",
        1,
        _m("comercio_valor", "saldo_total", fator=1e-3),
        "Dólares de 2025. Exportação menos importação.",
    ),
    Indicador(
        "carga_refino",
        "derivados",
        "Carga das refinarias",
        "milhões de b/d",
        2,
        _m("refino_carga", fator=1e-3),
    ),
    Indicador(
        "importacao_diesel",
        "derivados",
        "Importação de diesel",
        "mil b/d",
        0,
        _m("comercio_volume", "oleo_diesel_importacao"),
    ),
    Indicador(
        "importacao_gas",
        "gas",
        "Importação de gás",
        "milhões de m³/d",
        1,
        _m("gas_oferta", "gasoduto", "gnl"),
        "Bolívia e GNL.",
    ),
    Indicador(
        "carga_sin",
        "eletricidade",
        "Carga do SIN",
        "GW médios",
        1,
        _m("eletricidade_geracao", "carga", fator=1e-3),
    ),
    Indicador(
        "renovaveis",
        "eletricidade",
        "Renováveis na geração",
        "%",
        1,
        Medida(
            tuple(("eletricidade_geracao", f) for f in _RENOVAVEIS),
            100,
            tuple(("eletricidade_geracao", f) for f in _FONTES),
        ),
        "Hidrelétrica, eólica, solar e biomassa.",
    ),
    Indicador(
        "tarifa_residencial",
        "eletricidade",
        "Tarifa residencial",
        "R$/MWh",
        0,
        _m("eletricidade_tarifa", "residencial"),
        "Reais de 2025.",
    ),
    Indicador(
        "vendas_plugin",
        "transporte",
        "Elétricos e plug-in nas vendas",
        "%",
        1,
        _m("vendas_eletrificados", "plugin", fator=100),
    ),
    Indicador(
        "gasolina",
        "transporte",
        "Gasolina C",
        "R$/litro",
        2,
        _m("preco_consumidor", "gasolina_c"),
        "Preço médio ao consumidor, em reais de 2025.",
    ),
    Indicador(
        "consumo",
        "demanda",
        "Consumo de energia",
        "milhões de tep",
        1,
        Medida(
            (
                ("demanda_final_fonte", "total"),
                *(("transporte_consumo", f) for f in _CONSUMO_RODOVIARIO),
            ),
            _MTEP,
        ),
        "Setores do modelo e transporte rodoviário. Não inclui aviões e navios.",
    ),
    Indicador(
        "emissoes",
        "emissoes",
        "Emissões da energia, líquidas",
        "Mt de CO₂ equivalente",
        0,
        _m("emissoes_liquidas"),
        "Produção e uso de energia, menos o CO₂ capturado.",
    ),
]

GRAFICOS = [
    Grafico("g_brent", "economia", "Brent", "US$/barril", 1, (("Brent", _m("brent")),)),
    Grafico("g_pib", "economia", "PIB", "2025 = 100", 1, (("PIB", _m("pib_indice", fator=100)),)),
    Grafico(
        "g_cambio",
        "economia",
        "Câmbio real",
        "R$ de 2025 por US$ de 2025",
        2,
        (("Câmbio", _m("cambio")),),
    ),
    Grafico(
        "g_populacao",
        "economia",
        "População",
        "milhões",
        1,
        (("População", _m("populacao")),),
    ),
    Grafico(
        "g_ep",
        "petroleo",
        "Produção de petróleo",
        "milhões de b/d",
        2,
        _partes(
            "producao_petroleo_classe",
            1e-3,
            reserva="Reservas já existentes em 2025",
            adicoes="Reservas acrescentadas depois",
        ),
    ),
    Grafico(
        "g_export",
        "petroleo",
        "Exportação de petróleo",
        "milhões de b/d",
        2,
        (("Exportação", _m("comercio_volume", "petroleo_exportacao", fator=1e-3)),),
    ),
    Grafico(
        "g_reservas",
        "petroleo",
        "Reservas totais de petróleo (3P)",
        "bilhões de barris",
        1,
        (("Reservas", _m("reservas_petroleo", fator=1e-3)),),
    ),
    Grafico(
        "g_saldo",
        "petroleo",
        "Saldo externo de petróleo e derivados",
        "US$ bilhões de 2025 por ano",
        1,
        (("Saldo", _m("comercio_valor", "saldo_total", fator=1e-3)),),
    ),
    Grafico(
        "g_carga",
        "derivados",
        "Carga das refinarias",
        "milhões de b/d",
        2,
        _partes(
            "refino_carga",
            1e-3,
            petroleo_nacional="Petróleo nacional",
            petroleo_importado="Petróleo importado",
            outras_cargas="Outras cargas",
        ),
    ),
    Grafico(
        "g_refino",
        "derivados",
        "Produção de derivados",
        "milhões de m³ por ano",
        1,
        (
            *_partes(
                "refino_producao",
                1e-3,
                oleo_diesel="Diesel",
                gasolina_a="Gasolina A",
                oleo_combustivel="Óleo combustível",
                glp="GLP",
                nafta="Nafta",
                querosene_de_aviacao="Querosene de aviação",
            ),
            (
                "Outros",
                _m(
                    "refino_producao",
                    "asfalto",
                    "coque",
                    "lubrificante",
                    "outros",
                    "parafina",
                    "solvente",
                    fator=1e-3,
                ),
            ),
        ),
    ),
    Grafico(
        "g_import",
        "derivados",
        "Importação de derivados",
        "mil b/d",
        0,
        (
            *_partes(
                "comercio_volume",
                oleo_diesel_importacao="Diesel",
                gasolina_a_importacao="Gasolina A",
                nafta_importacao="Nafta",
                glp_importacao="GLP",
                querosene_de_aviacao_importacao="Querosene de aviação",
            ),
            (
                "Outros",
                _m(
                    "comercio_volume",
                    "asfalto_importacao",
                    "coque_importacao",
                    "lubrificante_importacao",
                    "oleo_combustivel_importacao",
                    "parafina_importacao",
                    "solvente_importacao",
                ),
            ),
        ),
    ),
    Grafico(
        "g_gas",
        "gas",
        "Oferta de gás ao mercado",
        "milhões de m³/d",
        1,
        _partes("gas_oferta", nacional="Nacional", gasoduto="Bolívia", gnl="GNL"),
    ),
    Grafico(
        "g_gas_producao",
        "gas",
        "Destino do gás produzido",
        "milhões de m³/d",
        1,
        _partes(
            "gas_destino",
            disponivel="Mercado e UPGNs",
            reinjetado="Reinjetado",
            consumo_proprio="Uso nas plataformas",
            queima="Queima",
        ),
    ),
    Grafico(
        "g_gas_preco",
        "gas",
        "Preço do gás para a indústria",
        "US$ de 2025 por milhão de BTU",
        1,
        (("Industrial", _m("gas_preco", "industrial")),),
    ),
    Grafico(
        "g_geracao",
        "eletricidade",
        "Geração por fonte",
        "GW médios",
        1,
        (
            *_partes(
                "eletricidade_geracao",
                1e-3,
                hidro="Hidrelétrica",
                eolica="Eólica",
                solar="Solar",
                biomassa="Biomassa",
                gas="Gás",
                nuclear="Nuclear",
            ),
            ("Carvão e óleo", _m("eletricidade_geracao", "carvao", "oleo", fator=1e-3)),
        ),
    ),
    Grafico(
        "g_nova",
        "eletricidade",
        "Capacidade nova escolhida pelo modelo",
        "GW acumulados desde 2026",
        1,
        _partes(
            "eletricidade_capacidade_nova",
            1e-3,
            eolica="Eólica",
            bateria="Bateria",
            solar="Solar",
            biomassa="Biomassa",
            gas="Gás",
            gas_retrofit="Gás recontratado",
            hidro="Hidrelétrica",
        ),
        "Não inclui as usinas já contratadas nem a geração distribuída.",
    ),
    Grafico(
        "g_gd",
        "eletricidade",
        "Geração distribuída",
        "GW instalados",
        1,
        (("Capacidade", _m("geracao_distribuida", "capacidade", fator=1e-3)),),
    ),
    Grafico(
        "g_tarifa",
        "eletricidade",
        "Tarifa residencial",
        "R$ de 2025 por MWh",
        0,
        (("Residencial", _m("eletricidade_tarifa", "residencial")),),
    ),
    Grafico(
        "g_cmo",
        "eletricidade",
        "Custo marginal de operação",
        "R$ de 2025 por MWh",
        0,
        (("CMO", _m("eletricidade_cmo")),),
    ),
    Grafico(
        "g_rodoviario",
        "transporte",
        "Consumo rodoviário",
        "milhões de tep",
        1,
        _partes(
            "transporte_consumo",
            _MTEP,
            diesel_a="Diesel A",
            gasolina_a="Gasolina A",
            etanol_hidratado="Etanol hidratado",
            etanol_anidro="Etanol anidro",
            biodiesel="Biodiesel",
        ),
        "A eletricidade dos carros está no consumo por setor.",
    ),
    Grafico(
        "g_frota",
        "transporte",
        "Frota de carros e comerciais leves",
        "milhões de veículos",
        1,
        _partes(
            "frota_leve",
            1e-6,
            flex="Flex",
            eletrificado="Eletrificados",
            gasolina="Gasolina",
            diesel="Diesel",
            etanol="Só etanol",
        ),
        "Eletrificados: elétricos, plug-in e híbridos.",
    ),
    Grafico(
        "g_plugin",
        "transporte",
        "Elétricos e plug-in nas vendas",
        "% das vendas",
        1,
        (("Vendas", _m("vendas_eletrificados", "plugin", fator=100)),),
    ),
    Grafico(
        "g_gasolina",
        "transporte",
        "Gasolina C ao consumidor",
        "R$ de 2025 por litro",
        2,
        (("Gasolina C", _m("preco_consumidor", "gasolina_c")),),
    ),
    Grafico(
        "g_etanol",
        "transporte",
        "Etanol hidratado ao consumidor",
        "R$ de 2025 por litro",
        2,
        (("Etanol", _m("preco_consumidor", "etanol_hidratado")),),
    ),
    Grafico(
        "g_diesel",
        "transporte",
        "Diesel B ao consumidor",
        "R$ de 2025 por litro",
        2,
        (("Diesel B", _m("preco_consumidor", "diesel_b")),),
    ),
    Grafico(
        "g_setores",
        "demanda",
        "Consumo por setor",
        "milhões de tep",
        1,
        (
            ("Indústria", _m("demanda_industrial", fator=_MTEP)),
            (
                "Transporte",
                Medida(
                    (
                        *(("transporte_consumo", f) for f in _CONSUMO_RODOVIARIO),
                        ("demanda_transportes_complemento", "total"),
                    ),
                    _MTEP,
                ),
            ),
            ("Residências", _m("demanda_residencial", fator=_MTEP)),
            ("Setor energético", _m("demanda_setor_energetico", fator=_MTEP)),
            (
                "Comércio e setor público",
                Medida((("demanda_comercial", "total"), ("demanda_publico", "total")), _MTEP),
            ),
            ("Agropecuária", _m("demanda_agropecuario", fator=_MTEP)),
            ("Não energético", _m("demanda_nao_energetico", fator=_MTEP)),
        ),
        "Não inclui aviões e navios.",
    ),
    Grafico(
        "g_fontes",
        "demanda",
        "Consumo por fonte, fora o rodoviário",
        "milhões de tep",
        1,
        (
            *_partes(
                "demanda_final_fonte",
                _MTEP,
                eletricidade="Eletricidade",
                cana="Derivados da cana",
                lenha="Lenha e carvão vegetal",
                gas_natural="Gás natural",
                carvao="Carvão mineral",
                glp="GLP",
            ),
            (
                "Outros derivados",
                _m(
                    "demanda_final_fonte",
                    "derivados_petroleo",
                    "oleo_diesel",
                    "nafta",
                    "nao_energeticos_petroleo",
                    fator=_MTEP,
                ),
            ),
            ("Outros", _m("demanda_final_fonte", "outros", fator=_MTEP)),
        ),
    ),
    Grafico(
        "g_emissoes",
        "emissoes",
        "Emissões por setor",
        "Mt de CO₂ equivalente",
        0,
        (
            *_partes(
                "emissoes",
                transportes="Transportes",
                industrial="Indústria",
                agropecuario="Agropecuária",
                setor_energetico="Setor energético",
                fugitivas="Fugitivas",
            ),
            (
                "Geração elétrica",
                _m("emissoes", "eletrico_sin", "eletrico_isolados", "autoproducao"),
            ),
            (
                "Residências, comércio e público",
                _m("emissoes", "residencial", "comercial", "publico"),
            ),
        ),
        "Uso e produção de energia. O coque da siderurgia fica fora, como na conta da EPE.",
    ),
    Grafico(
        "g_liquidas",
        "emissoes",
        "Emissões líquidas",
        "Mt de CO₂ equivalente",
        0,
        (("Líquidas", _m("emissoes_liquidas")),),
        "Descontam o CO₂ capturado.",
    ),
    Grafico(
        "g_captura",
        "emissoes",
        "CO₂ capturado",
        "Mt de CO₂",
        1,
        (("Capturado", _m("co2_capturado")),),
    ),
    Grafico(
        "g_carbono",
        "emissoes",
        "Preço de carbono",
        "US$ de 2025 por tonelada",
        0,
        (("Preço", _m("preco_carbono")),),
    ),
]


# de onde vem o observado de cada variável (scripts/montar_historico.py)
HISTORICO = "dados/base/painel/historico.parquet"
ANO_BASE = 2025
_BEN = "BEN (EPE)"
FONTES_OBSERVADO = {
    "brent": "EIA, em dólares de 2025",
    "pib_indice": "IBGE",
    "cambio": "Banco Central, descontada a inflação dos dois países",
    "populacao": "IBGE",
    "producao_petroleo": "ANP",
    "producao_petroleo_classe": "ANP",
    "reservas_petroleo": "ANP",
    "comercio_volume": "ANP",
    "comercio_valor": "ANP, em dólares de 2025",
    "refino_carga": "ANP, nas refinarias do modelo",
    "refino_producao": "ANP",
    "gas_oferta": f"ANP e {_BEN}",
    "producao_gas_liquida": "ANP",
    "gas_destino": "ANP",
    "eletricidade_geracao": "ONS. Desde maio de 2023, a carga e a solar incluem a geração "
    "distribuída, o que explica o salto",
    "geracao_distribuida": "ANEEL",
    "eletricidade_tarifa": "ANEEL, desde 2012",
    "eletricidade_cmo": "ONS, média ponderada pela carga",
    "transporte_consumo": _BEN,
    "frota_leve": "estimativa com os emplacamentos da Anfavea",
    "vendas_eletrificados": "ABVE e Anfavea, desde 2022",
    "preco_consumidor": "ANP",
    "demanda_": _BEN,
    "emissoes": f"cálculo com o {_BEN} e os fatores do modelo",
}


def fonte_observado(medidas: list[Medida]) -> str:
    """'Observado até 2025: ANP.' A fonte é a da primeira variável."""
    v = medidas[0].termos[0][0]
    fonte = FONTES_OBSERVADO.get(v) or next(
        (f for k, f in FONTES_OBSERVADO.items() if v.startswith(k)), None
    )
    return f"Observado até {ANO_BASE}: {fonte}." if fonte else ""


class Dados:
    """Acesso rápido às séries nacionais de uma rodada, ou às observadas."""

    def __init__(self, estado: pd.DataFrame, deflator: pd.Series | None = None):
        """`deflator`: por ano, leva dólares correntes aos de 2025 (só o teste retroativo usa)."""
        nac = estado[estado["regiao"].isin(["BR", "MUNDO"])]
        self._series: dict[Termo, pd.Series] = {}
        for (v, s, r), g in nac.groupby(["variavel", "setor", "regiao"], sort=False):
            if r == "BR" or (v, s) not in self._series:
                self._series[(v, s)] = g.set_index("ano")["valor"].sort_index()
        brent = self._series.get(("brent", "total"))
        if deflator is not None and brent is not None:
            self._series[("brent", "total")] = brent * deflator.reindex(brent.index)
        # o teste retroativo conta o PIB desde o ano base dele; aqui a base é sempre 2025
        pib = self._series.get(("pib_indice", "total"))
        if pib is not None and ANO_BASE in pib.index:
            self._series[("pib_indice", "total")] = pib / pib[ANO_BASE]

    def _soma(self, termos: tuple[Termo, ...]) -> pd.Series | None:
        partes = [self._series.get(t) for t in termos]
        if not partes or any(p is None for p in partes):
            return None
        return pd.concat(partes, axis=1).sum(axis=1, skipna=False)

    def medir(self, m: Medida) -> pd.Series | None:
        s = self._soma(m.termos)
        if s is None:
            return None
        if m.sobre:
            d = self._soma(m.sobre)
            if d is None:
                return None
            s = s / d.where(d != 0)
        return s * m.fator


def diferenca(valor: float, base: float, unidade: str) -> tuple[float, str]:
    """Quanto muda contra a base: pontos percentuais para %, variação relativa no resto e, com
    base zero, a diferença na própria unidade."""
    if unidade == "%":
        return valor - base, "p.p."
    if abs(base) < 1e-9 or (valor < 0) != (base < 0):
        return valor - base, "abs"
    return (valor / base - 1) * 100, "%"
