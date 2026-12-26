"""Transportes do WEPS: passageiros e carga (WTR-1 a WTR-12), para a W3.

Tradução vetorizada do módulo em Fortran da EIA (WEPSTran2.f90, IEO2023): carros por tecnologia,
duas e três rodas, ônibus, trem de passageiros, caminhões, trem de carga e navegação doméstica. As
16 regiões andam juntas e cada chamada resolve um ano; a conta de um ano só olha para trás, então
refazer um ano com outro preço não mexe nos anteriores. Aviação e navegação internacional ficam de
fora e seguem prontas do IEO2023.

O que parece estranho aqui está no original, e ficou para o resultado bater com o dele: as notas
"no original" marcam esses pontos.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from . import REGIOES

INICIO, HISTORICO, FIM = 1980, 2021, 2050
ANOS = FIM - INICIO + 1
REG, DONOS, TEC, IDADES = 16, 2, 8, 25
GASOLINA, DIESEL, GNV, GLP, OUTRO, ELETRICO, HIDROGENIO, PLUGIN = range(TEC)
# combustíveis da saída, com o nome do restart; a ordem das tecnologias aponta para eles
COMBUSTIVEIS = ["mg", "ds", "rs", "lg", "el", "ng", "rn", "hy"]
COMB_DA_TEC = [0, 1, 5, 3, 6, 4, 7, 4]
MODOS = [
    "carros",
    "duas_rodas",
    "onibus",
    "trem_passageiros",
    "caminhoes",
    "trem_carga",
    "navegacao_domestica",
]
KM_POR_MILHA = 1.609344
L_POR_GALAO = 3.78541178
MMBTU_POR_BARRIL = 5.253  # gasolina
TBTU = MMBTU_POR_BARRIL * 1000 / 42  # bilhões de milhas ÷ milhas por galão → trilhões de Btu
MPG = 100 * L_POR_GALAO / KM_POR_MILHA  # l/100 km ↔ milhas por galão

# séries que mudam com o caso: macro (região × ano) e preços ao consumidor (US$ de 2015/MMBtu)
MACRO = ["gdp_ppp", "pop", "disinc_ppp", "employment"]
PRECOS = ["mg", "ds", "ng", "lg", "el", "hy"]
TOMADA = [ELETRICO, PLUGIN]
PRECO_DA_TEC = [0, 1, 2, 3, None, 4, 5, 0]
GRUPOS_CARGA = [
    ("CHEM_BASIC", "CHEM_OTHER"),
    ("IRON_AND_STEEL",),
    ("FOOD",),
    ("PAPER",),
    ("REFINERY",),
    ("NON_METALLIC",),
    ("INDUSTRIAL_OTHER", "MOTOR_VEHICLES", "OMBD"),
    ("AGR",),
    ("EXTRACT",),
]


@dataclass
class Condutores:
    """O que o módulo recebe de fora. Matrizes (região × ano, 2001–2050), salvo onde indicado."""

    pib: np.ndarray
    pop: np.ndarray
    renda: np.ndarray
    emprego: np.ndarray
    producao: np.ndarray  # grupo de carga × região × ano
    precos: np.ndarray  # combustível (PRECOS) × região × ano, US$ de 2012/MMBtu
    brent: np.ndarray  # ano; US$ de 2015/b
    preco_alto: np.ndarray  # ano; peso do caso HP, que muda a escolha do carro no original

    ANO0 = 2001

    def copia(self) -> Condutores:
        return Condutores(**{k: v.copy() for k, v in self.__dict__.items()})

    def interpolar(self, ano: int, r: Condutores, outro: Condutores, w: float) -> None:
        """Põe no ano a mistura (1 − w)·r + w·outro."""
        i = ano - self.ANO0
        for k, v in self.__dict__.items():
            v[..., i] = (1 - w) * getattr(r, k)[..., i] + w * getattr(outro, k)[..., i]


def _reta(x: np.ndarray) -> np.ndarray:
    """Valores de 5 em 5 anos (2000–2050) ligados por retas; de um zero não sai reta (original)."""
    out = np.zeros((ANOS, REG))
    for k in range(11):
        out[20 + 5 * k] = x[:, k]
    for k in range(10):
        a = out[20 + 5 * k]
        passo = np.where(a == 0, 0.0, (out[25 + 5 * k] - a) / 5)
        for i in range(1, 5):
            out[20 + 5 * k + i] = a + i * passo
    return out


def _sobrevivencia(idade: np.ndarray, t: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.exp(-(((idade[:, None] + b) / t) ** b))


def _blocos(x: np.ndarray, n: int) -> np.ndarray:
    """Empilhado (bloco · linha) × coluna → bloco × linha × coluna."""
    return x.reshape(n, -1, x.shape[1])


class Transportes:
    def __init__(
        self, p: Mapping[str, np.ndarray], c: Condutores, segue: Transportes | None = None
    ):
        """`segue`: outra conta, já resolvida no ano, de onde vêm a eficiência e a escolha dos
        carros novos. `salto` soma ao logito da parcela dos carros de tomada nas vendas dela."""
        self.c = c
        self.segue = segue
        self.salto = np.zeros((ANOS, REG))
        self.p = {k: np.asarray(v, dtype=float) for k, v in p.items()}
        with np.errstate(all="ignore"):
            self._historico()

    # --- leitura ---------------------------------------------------------------------------

    def _de(self, x: np.ndarray, ano: int) -> np.ndarray:
        return x[..., ano - Condutores.ANO0]

    def _historico(self) -> None:
        p, c = self.p, self.c
        nh = HISTORICO - INICIO + 1
        rt, st, lt, tt = (p[k].ravel().astype(int) - 1 for k in ("rt", "st", "lt", "tt"))
        ficam = np.isin(st, (0, 1, 2))
        est, ven, km, efi, efi_nova = (np.zeros((ANOS, REG, 3, 3, TEC)) for _ in range(5))
        for alvo, nome in (
            (est, "stock"),
            (ven, "sales"),
            (km, "mileage"),
            (efi, "fuelecon"),
            (efi_nova, "fuelecon_new"),
        ):
            x = p[nome][:, :nh]
            if nome == "sales":
                x = x / 1000
            elif nome.startswith("fuel"):
                x = np.where(x > 0, MPG / np.where(x > 0, x, 1), 0.0)
            for i in np.flatnonzero(ficam):
                alvo[:nh, rt[i], st[i], lt[i], tt[i]] = x[i]
        tem = est > 0
        km = np.where(tem & (km == 0), km[..., :1], km)
        europa = REGIOES.index("EUR")
        efi = np.where(tem & (efi == 0), efi[:, europa : europa + 1], efi)
        efi_nova = np.where(tem & (efi_nova == 0), efi_nova[:, europa : europa + 1], efi_nova)

        fator = p["cdf"].ravel()  # eficiência na rua ÷ no teste, 1995–2050
        self.cdf = np.concatenate([np.full(15, fator[0]), fator])
        ult = nh - 1
        ph = efi_nova[:, :, 0, 0, PLUGIN]
        ok = (ph > 0) & (ph[ult] > 0)
        ph[:] = np.where(
            ok,
            ph / np.where(ph[ult] > 0, ph[ult], 1) * p["mpgbase"][PLUGIN] * self.cdf[:, None],
            ph,
        )

        # eficiência média de duas rodas e ônibus
        self.efi_2r, self.efi_bus = np.zeros((ANOS, REG, TEC)), np.zeros((ANOS, REG, TEC))
        for alvo, x, ganho in (
            (self.efi_2r, efi[:, :, 1, 0], p["eff_23whl"]),
            (self.efi_bus, efi[:, :, 2, 2], p["eff_bus"]),
        ):
            alvo[:nh] = np.where(x > 0, x, x[..., :1])[:nh]
            g = _blocos(ganho, TEC).transpose(2, 1, 0)  # ano (2019–2050) × região × tecnologia
            for i in range(nh, ANOS):
                antes = alvo[i - 1]
                alvo[i] = np.where(antes > 0, antes / (1 + g[i + INICIO - 2019]), antes[:, :1])

        # frota e vendas de carros por dono (particular, comercial)
        self.frota_h, vendas_h = est[:, :, 0, :DONOS], ven[:, :, 0, :DONOS]
        ft, vt = self.frota_h.sum((2, 3)), vendas_h.sum((2, 3))
        self.parte_frota = np.where(ft > 0, self.frota_h[:, :, 0].sum(-1) / ft, 0.0)
        self.parte_vendas = np.where(vt > 0, vendas_h[:, :, 0].sum(-1) / vt, 0.0)
        self.parte_frota[nh:] = self.parte_frota[ult]
        self.parte_vendas[nh:] = self.parte_vendas[ult]
        frota_dono = self.frota_h.sum(-1)
        venda_dono = vendas_h.sum(-1)

        # sobrevivência por idade: cumulativa e anual
        idade = np.arange(1, IDADES + 1.0)
        b, t = p["bcoef"].ravel(), p["tcoef"].ravel()
        ix = {k: p[k].ravel().astype(int) - 1 for k in ("bf", "bm", "bl", "tf", "tm", "tl")}
        fixa = np.all([ix[k] == ix["bf"] for k in ix], axis=0)
        cum = np.zeros((ANOS, IDADES, REG, DONOS))
        for i in range(ANOS):
            a = INICIO + i
            if a <= 2010:
                bi, ti = b[ix["bf"]], t[ix["bf"]]
            elif a <= 2020:
                w = (a - 2010) / 10
                bi = b[ix["bf"]] + w * (b[ix["bm"]] - b[ix["bf"]])
                ti = t[ix["tf"]] + w * (t[ix["tm"]] - t[ix["tf"]])
            else:
                w = (a - 2020) / 30
                bi = b[ix["bm"]] + w * (b[ix["bl"]] - b[ix["bm"]])
                ti = t[ix["tm"]] + w * (t[ix["tl"]] - t[ix["tm"]])
            bi, ti = np.where(fixa, b[ix["bf"]], bi), np.where(fixa, t[ix["bf"]], ti)
            cum[i, :, :, 0] = _sobrevivencia(idade, ti, bi)
        cum[..., 1] = _sobrevivencia(idade, p["coef_comt"].ravel(), p["coef_comb"].ravel())
        self.anual = cum.copy()
        self.anual[:, 1:] = cum[:, 1:] / cum[:, :-1]
        self.surv25 = p["surv_ann25"].ravel()

        # percurso por passageiro: carros, duas rodas, ônibus e trem
        self.lot = np.zeros((ANOS, REG, 4))
        lot = _blocos(p["lf_pass"], 4).transpose(2, 1, 0)  # 2000–2021
        self.lot[20 : 20 + len(lot)] = lot
        self.lot[nh:] = self.lot[ult]
        vkt = np.stack(
            [
                (km[:, :, 0, 0] * est[:, :, 0, 0]).sum(-1),
                (km[:, :, 1, 0] * est[:, :, 1, 0]).sum(-1),
                (km[:, :, 2, 2] * est[:, :, 2, 2]).sum(-1),
            ],
            -1,
        )
        self.pkt_pc = np.zeros((ANOS, REG, 4))
        i0 = Condutores.ANO0 - INICIO
        pop_h = c.pop[:, : HISTORICO - Condutores.ANO0 + 1].T
        self.pkt_pc[i0:nh, :, :3] = (vkt * self.lot[..., :3])[i0:nh] / pop_h[..., None] / 1000
        self.pkt_pc[2005 - INICIO : nh, :, 3] = p["pkt_hist_rail"].T
        self.coef_pkt = _blocos(p["pkt_coefs"], REG)[:, [2, 1, 0, 3]]
        self.parte_2r = (km[ult, :, 1, 0] * est[ult, :, 1, 0]) / vkt[ult, :, 1:2]
        self.parte_bus = np.zeros((ANOS, REG, TEC))
        self.parte_bus[ult] = (km[ult, :, 2, 2] * est[ult, :, 2, 2]) / vkt[ult, :, 2:3]

        # frota por habitante, importados usados e frota por idade em 2021
        self.frota_pc = np.zeros((ANOS, REG))
        self.frota_pc[i0:nh] = ft[i0:nh] / pop_h
        self.frota_pc[ult] = self._frota_por_habitante(HISTORICO)
        self.ajuste_frota = frota_dono[ult] - self._frota(HISTORICO)
        self.frota = np.zeros((ANOS, REG, DONOS))
        self.frota[:nh] = frota_dono[:nh]
        self.idade_usados = p["qusedimports"].T  # idade × região
        self.usados = np.zeros((ANOS, REG))
        self.usados[:nh] = p["used_imports"].T[:nh]
        soma_idade = self.idade_usados.sum(0)
        i22 = HISTORICO + 1 - INICIO
        self.usados[i22] = (
            0.5 * (self.usados[i22 - 3] * soma_idade - self.usados[i22 - 1] * soma_idade)
            + self.usados[i22 - 1] * soma_idade
        )
        self.usados_2022 = self.usados[i22] * soma_idade
        sobra = np.zeros((IDADES, REG))
        for i in range(nh):
            novo = self.usados[i] * self.idade_usados
            if i:
                novo[1:] += sobra[:-1] * self.anual[i, :-1, :, 0]
                novo[-1] += self.surv25 * sobra[-1]
            novo[0] = 0.0
            sobra = novo
        self.vendas = np.zeros((ANOS, REG, DONOS))
        self.vendas[:nh] = venda_dono[:nh]
        por_idade = np.zeros((IDADES, REG, DONOS))
        por_idade[0] = venda_dono[ult]
        for i in range(1, IDADES):
            por_idade[i] = venda_dono[ult - i] * cum[ult, i - 1]
        por_idade[..., 0] += sobra
        for a in range(INICIO, HISTORICO - 24):
            velhos = self.surv25[:, None] ** (HISTORICO - 25 - a + 1)
            por_idade[-1] += venda_dono[a - INICIO] * cum[ult, -1] * velhos
        soma = por_idade.sum(0)
        por_idade *= np.where(frota_dono[ult] / soma > 0, frota_dono[ult] / soma, 1.0)
        self.por_idade = np.zeros((ANOS, IDADES, REG, DONOS))
        self.por_idade[ult] = por_idade

        # quilometragem por carro
        kmc = km[:, :, 0, :DONOS]
        self.km_2021 = np.where(kmc <= 0, kmc[..., :1], kmc)[ult]

        # tecnologia, idade e eficiência dos carros
        self.parte_venda_tec = np.zeros((ANOS, REG, DONOS, TEC))
        self.venda_tec = np.zeros((ANOS, REG, DONOS, TEC))
        vd = venda_dono[..., None]
        self.parte_venda_tec[:nh] = np.where(vd > 0, vendas_h / np.where(vd > 0, vd, 1), 0.0)[:nh]
        self.venda_tec[:nh] = vendas_h[:nh]
        self.mpg = np.zeros((ANOS, REG, DONOS, TEC))
        self.mpg[:nh] = (efi_nova[:, :, 0, :DONOS] / self.cdf[:, None, None, None])[:nh]
        self.frota_tec_idade = np.zeros((ANOS, IDADES, REG, DONOS, TEC))
        self.mpg_idade = np.zeros((ANOS, IDADES, REG, DONOS, TEC))
        self.frota_tec = np.zeros((ANOS, REG, DONOS, TEC))
        self.efi_carro = np.zeros((ANOS, REG, DONOS, TEC))
        razao = p["vktratio"].reshape(REG, IDADES, -1)[..., :DONOS]
        self.rodagem_idade = razao.transpose(1, 0, 2)[..., None]
        for i in range(nh):
            self._envelhecer(i, i <= ult)

        # postos, subsídios e escolha do carro
        self.postos = np.zeros((ANOS, REG, TEC))
        self.postos[ult] = p["numstats"].T
        self.disponivel = np.zeros((ANOS, REG, TEC))
        self.razao_posto = p["sta_rat"].T.copy()
        self.curva = p["switch_rat"].T.astype(int)
        lim = {k: np.stack([p[f"{k}_rat_{n}"].T for n in "lmh"]) for k in ("max", "slp", "lvl")}
        pos = np.clip(self.curva - 1, 0, 2)[None]
        self.curva_posto = {k: np.take_along_axis(v, pos, 0)[0] for k, v in lim.items()}
        self.subsidio = np.zeros((ANOS, REG, DONOS, TEC))
        self.subsidio[ult] = np.stack([p["prisub6"].T, p["comsub6"].T], 1)
        self.familiar = np.zeros((ANOS, REG, DONOS, TEC))
        const = np.zeros((ANOS, REG, TEC))
        const[ult] = p["ldv_constant"].T
        for i in range(nh, ANOS):
            queda = p["atv_coef"].T.copy()
            queda[:, ELETRICO] = p["atv_coef_bev"][:, i - nh]
            const[i] = const[i - 1] * queda
        self.constante = const
        self._postos(ult)
        self._subsidios(ult)

        self.padrao = _reta(np.where(p["eff_standard"] > 0, MPG / p["eff_standard"], 0.0))
        self.absorve = _reta(p["qallocate"])
        self.trem_diesel = _reta(p["share_rl_p"])
        self.efi_trem_ds, self.efi_trem_el = _reta(p["eff_passrailds"]), _reta(p["eff_passrailel"])
        plug = np.tile(p["phevsplit"].ravel(), (ANOS, 1))
        ganho = np.zeros(REG)
        ganho[europa] = 0.0068
        ganho[[REGIOES.index(r) for r in ("JPN", "SKO", "CHI", "IND")]] = 0.0108
        for a in range(2025, FIM + 1):
            plug[a - INICIO] = plug[a - 1 - INICIO] + ganho
        self.plug_eletrico = plug
        self._carga_historica()

    # --- carros ----------------------------------------------------------------------------

    def _renda_pc(self, ano: int) -> np.ndarray:
        return self._de(self.c.renda, ano) / self._de(self.c.pop, ano)

    def _frota_por_habitante(self, ano: int) -> np.ndarray:
        """WTR-1: curva de Gompertz da renda com ajuste parcial (Dargay, Gately e Sommer, 2007)."""
        p, y = self.p, self._renda_pc(ano)
        th = np.where(y > self._renda_pc(ano - 1), p["theta_1"].ravel(), p["theta_2"].ravel())
        alvo = p["darg_2"].ravel() * np.exp(p["darg_3"].ravel() * np.exp(p["darg_4"].ravel() * y))
        return th * alvo + (1 - th) * self.frota_pc[ano - INICIO - 1]

    def _frota(self, ano: int) -> np.ndarray:
        i = ano - INICIO
        pf = self.parte_frota[i]
        return (self.frota_pc[i] * self._de(self.c.pop, ano))[:, None] * np.stack([pf, 1 - pf], 1)

    def _usados(self, ano: int) -> np.ndarray:
        p = self.p

        def curva(a: int) -> np.ndarray:
            x = np.log(self._renda_pc(a) * 1000)
            return np.exp(p["intercept_imp"].ravel() + p["beta_imp"].ravel() * x) / 1000

        if ano == HISTORICO + 1:
            return self.usados[ano - INICIO]
        return curva(ano) + self.usados_2022 - curva(HISTORICO + 1)

    def _vender(self, ano: int) -> None:
        """WTR-2 e WTR-3: frota projetada menos a que sobrevive = vendas."""
        i = ano - INICIO
        self.frota_pc[i] = self._frota_por_habitante(ano)
        self.frota[i] = self._frota(ano) + self.ajuste_frota
        self.usados[i] = self._usados(ano)
        novo = np.zeros((IDADES, REG, DONOS))
        novo[1:] = self.por_idade[i - 1, :-1] * self.anual[i, :-1]
        novo[1:, :, 0] += (self.usados[i] * self.idade_usados)[1:]
        novo[-1] += self.por_idade[i - 1, -1] * self.surv25[:, None]
        novo[0] = np.maximum(self.frota[i] - novo[1:].sum(0), 0.25 * self.vendas[i - 1])
        self.por_idade[i], self.vendas[i] = novo, novo[0]

    def _envelhecer(self, i: int, historico: bool) -> None:
        """WTR-7: frota e eficiência por tecnologia e idade."""
        vende = self.venda_tec[i] > 0
        f, m = np.zeros((IDADES, REG, DONOS, TEC)), np.zeros((IDADES, REG, DONOS, TEC))
        f[0], m[0] = self.venda_tec[i], self.mpg[i]
        if i == 0:
            f[:], m[:] = f[0], m[0]
        else:
            f[1:-1] = self.frota_tec_idade[i - 1, :-2] * self.anual[i - 1, :-2][..., None]
            origem = np.maximum(i - np.arange(2, IDADES), 0)
            usados = (self.usados[i] * self.idade_usados)[1:-1]
            f[1:-1, :, 0] += usados[..., None] * self.parte_venda_tec[origem, :, 0]
            m[1:] = self.mpg_idade[i - 1, :-1]
        f = np.where(vende, f, 0.0)
        f[0] = self.venda_tec[i]
        if historico:
            alvo, soma = self.frota_h[i], f.sum(0)
            f[0] = np.where((soma == 0) & (alvo > 0) & vende, alvo, f[0])
            soma = f.sum(0)
            f *= np.where(vende, np.where(soma > 0, alvo / np.where(soma > 0, soma, 1), 0.0), 1.0)
        # no original, a memória da eficiência por idade não é zerada entre regiões: onde não houve
        # venda, vale o que ficou da região anterior
        for r in range(REG):
            antes = m[:, r - 1] if r else np.zeros((IDADES, DONOS, TEC))
            m[:, r] = np.where(vende[r], m[:, r], antes)
        self.frota_tec_idade[i], self.mpg_idade[i] = f, m
        peso = np.where(m > 0, f * self.rodagem_idade, 0.0)
        den = (peso / np.where(m > 0, m * self.cdf[i], 1.0)).sum(0)
        media = np.where(vende & (den > 0), peso.sum(0) / np.where(den > 0, den, 1), 0.0)
        self.frota_tec[i] = self.frota_h[i] if historico else f.sum(0)
        tem = self.frota_tec[i] > 0
        na_rua = self.mpg[i] * self.cdf[i]
        gas = np.where(media[..., :1] > 0, media[..., :1], na_rua[..., :1])
        media = np.where(tem & (media <= 0), gas, media)
        self.efi_carro[i] = np.where(media <= 0, na_rua, media)

    def _postos(self, i: int) -> None:
        """WTR-8: postos por tecnologia e disponibilidade em relação à gasolina."""
        c = self.curva_posto
        fr = self.frota_tec[i, :, 0]
        soma = self.frota[i, :, :1]
        x = c["max"] / (1 + np.exp(-c["slp"] * (fr / soma * 100 - c["lvl"])))
        razao = np.where(self.curva > 0, np.floor(x + 0.5), self.razao_posto)
        if i > HISTORICO - INICIO:
            antes = self.frota_tec[i - 1, :, 0]
            if i == HISTORICO + 1 - INICIO:
                antes = np.where(antes == 0, fr, antes)
            novos = np.maximum(fr - antes, 0) * 1e6 / np.where(razao > 0, razao, 1)
            self.postos[i] = np.where(razao > 0, self.postos[i - 1] + novos, 0.0)
        g = self.postos[i, :, :1]
        d = np.where(g > 0, self.postos[i] / np.where(g > 0, g, 1), 0.0)
        d = np.maximum(d, self.disponivel[i - 1])
        self.disponivel[i] = np.minimum(d, d[:, :1])

    def _subsidios(self, i: int) -> None:
        """O subsídio do ano seguinte cai quando as vendas passam dos gatilhos."""
        s = self.subsidio[i].copy()
        v = self.venda_tec[i - 1].sum(1)
        t1, t2 = (self.p[k].T * v.sum(1, keepdims=True) for k in ("trig1", "trig2"))
        for k in range(DONOS):
            vale = (v > 0) & (s[:, 0] > 0)
            meio, fim = vale & (v >= t1) & (v < t2), vale & (v >= t2)
            s[:, k] = np.where(fim, 0.0, np.where(meio, 0.75 * s[:, k], s[:, k]))
        if i + 1 < ANOS:
            self.subsidio[i + 1] = s

    def _logit(self, i: int, preco: np.ndarray, extra: np.ndarray, mpg: np.ndarray) -> np.ndarray:
        """WTR-5: parcela de cada tecnologia nas vendas."""
        p, a = self.p, i + INICIO - 1995
        custo = p["vehcost"].T[:, None] + (mpg - p["mpgbase"].T[:, None]) * p["ccoef"].T[:, None]
        custo = custo - self.subsidio[i] + extra
        custo[..., ELETRICO] += p["adder_ev"].ravel()[a]
        custo[..., PLUGIN] += p["adder_phev"].ravel()[a]
        por_milha = np.where(mpg > 0, preco[:, None] * 100 / np.where(mpg > 0, mpg, 1), 0.0)
        d = np.repeat(self.disponivel[i - 1][:, None], DONOS, 1)
        w = float(self.c.preco_alto[i + INICIO - Condutores.ANO0])
        if w:
            d = d * (1 + w * (self._freio_preco_alto(i) - 1))
        u = (
            p["coef_veh"].ravel()[:, None, None] * custo
            + p["coef_ful"].ravel()[:, None, None] * por_milha
            + p["coef_mma"].ravel() * np.log(self.familiar[i])
            + p["coef_fa1"].ravel() * np.exp(p["coef_fa2"].ravel() * d)
            + self.constante[i][:, None]
        )
        e = np.exp(u)
        return e / e.sum(-1, keepdims=True)

    def _freio_preco_alto(self, i: int) -> np.ndarray:
        """Ajuste que o original só faz no caso de preço alto (HP): o efeito dos postos perde
        força conforme a tecnologia ganha mercado."""
        cresceu = self.parte_venda_tec[i - 1] - self.parte_venda_tec[HISTORICO - INICIO]
        base = np.ones((REG, TEC))
        livre = [REGIOES.index(r) for r in ("EUR", "CHI", "SKO")]
        pobres = [
            REGIOES.index(r) for r in ("AFR", "MXC", "MID", "OAS", "URA", "RUS", "BRZ", "CSA")
        ]
        base[pobres, ELETRICO] = 0.75
        f = np.ones((REG, DONOS, TEC))
        f[..., ELETRICO] = base[:, None, ELETRICO] - cresceu[..., ELETRICO]
        f[livre, :, ELETRICO] = 1.0
        if i > HISTORICO + 1 - INICIO:
            for nivel, regs in ((0.9, ("CHI", "BRZ", "CSA")), (0.85, ("URA",))):
                r = [REGIOES.index(x) for x in regs]
                f[r, :, GNV] = nivel - cresceu[r][..., GNV]
        return f

    def _limitar(self, i: int, s: np.ndarray) -> np.ndarray:
        """WTR-6: a parcela não muda mais que o limite por ano; o resto se reparte."""
        if i <= HISTORICO + 2 - INICIO:
            return s
        lim, a = self.p["limit3"].ravel(), self.parte_venda_tec[i - 1]
        t = np.where((s > 0) & (a - s > lim), a - lim, s)
        t = np.where((s > 0) & (a - s < -lim), a + lim, t)
        falta = 1 - t.sum(-1, keepdims=True)
        pode = (s > 0) & np.where(falta < 0, t - s <= 0, s - t <= 0)
        base = np.where(pode, t, 0.0).sum(-1, keepdims=True)
        return np.where(pode, np.maximum(t + t * falta / np.where(base > 0, base, 1), 0.0), t)

    def _media(self, i: int, parte: np.ndarray, mpg: np.ndarray, quem=slice(None)) -> np.ndarray:
        m = 1 / np.where(mpg > 0, parte / np.where(mpg > 0, mpg, 1), 0.0).sum(-1)
        w = self.parte_vendas[i][quem]
        return m[:, 0] * w + m[:, 1] * (1 - w)

    def _escolher(self, ano: int) -> None:
        """WTR-4: eficiência de cada tecnologia pelo custo, escolha do comprador e norma da frota
        nova. A norma sobe a eficiência pelo menor custo marginal até a média chegar nela."""
        p, i = self.p, ano - INICIO
        preco = np.zeros((REG, TEC))
        j = ano - Condutores.ANO0
        medio = self.c.precos[:, :, j - 3 : j + 1].mean(-1) * MMBTU_POR_BARRIL / 42
        for t, k in enumerate(PRECO_DA_TEC):
            if k is not None:
                preco[:, t] = medio[k]
        preco = np.where(p["ldv_date"].T > ano, 999.0, preco)
        ant = self.parte_venda_tec[i - 8 : i - 6].sum(0) / 2
        self.familiar[i] = np.maximum(np.maximum(self.familiar[i - 1], ant), 1e-6)
        self.familiar[i, ..., 0] = 1.0
        juros, prazo = p["discrte"].ravel(), p["pbackyrs"].ravel()
        milhas = self.km_carro(ano)[..., 0] / KM_POR_MILHA
        vida = (milhas * ((1 - (1 + juros) ** -prazo) / juros)[:, None])[..., None]
        vida = np.repeat(vida, TEC, -1)
        longo = (1 - (1 + 0.2 * juros) ** -(prazo + 4)) / (0.2 * juros)
        vida[..., :2] = (milhas * longo[:, None])[..., None]
        c1, c2 = p["ccoef"].T[:, None], p["ccoef_2"].T[:, None]
        b1, b2, teto = p["mpgbase"].T[:, None], p["mpgbase_2"].T[:, None], p["mpgmax"].T[:, None]
        x = float(p["pctchg"].ravel()[0])
        ontem = self.mpg[i - 1]
        alvo = np.maximum(np.sqrt(preco[:, None] * vida / c1), b1)
        sobe, desce = np.full(TEC, 1 + x), np.full(TEC, 1 - 0.1 * x)
        sobe[PLUGIN], desce[PLUGIN] = 1.0, 1 - x
        livre = np.where(ontem > 0, np.maximum(np.minimum(alvo, ontem * sobe), ontem * desce), alvo)
        mpg = np.ones((REG, DONOS, TEC))
        for t in range(TEC):
            mpg[..., t] = livre[..., t]
            # no original, gás e GLP seguem a gasolina dentro do laço, uma vez por tecnologia
            for g in (GNV, GLP):
                junto = mpg[..., g] * mpg[..., 0] / ontem[..., 0]
                mpg[..., g] = np.maximum(junto, ontem[..., g] * (1 - x))
            mpg[..., t] = np.minimum(mpg[..., t], teto[..., t])
        zero = np.zeros((REG, DONOS, TEC))
        s = self._limitar(i, self._logit(i, preco, zero, mpg))
        self.mpg[i] = mpg

        norma, tol = self.padrao[i], float(p["tol"].ravel()[0])
        for _ in range(int(p["limit2"].ravel()[0])):
            q = np.flatnonzero(self._media(i, s, mpg) < norma + tol)
            if not len(q):
                break
            cx = tuple(np.broadcast_to(v, mpg.shape)[q] for v in (c1, c2, b1, b2))
            achou, custo, nova = self._norma(i, q, s[q], mpg[q], cx, norma[q], tol)
            r = q[achou]
            if len(r):
                extra = zero.copy()
                galao = 1 / nova[achou] - (1 / norma[r])[:, None, None]
                extra[r] = galao * (custo[achou] * p["vehadj"].ravel()[r])[:, None, None]
                extra[..., TOMADA] = 0.0
                mpg = mpg.copy()
                mpg[r] = nova[achou]
                self.mpg[i, r] = mpg[r]
                s = s.copy()
                s[r] = self._logit(i, preco, extra, mpg)[r]
            s = s.copy()
            s[q] = self._limitar(i, s)[q]
        self.parte_venda_tec[i] = s
        self.venda_tec[i] = s * self.vendas[i][..., None]

    def _norma(self, i, q, s, mpg, cx, norma, tol):
        """Custo marginal (US$ por galão/milha) em que a média das vendas chega à norma."""
        c1, c2, b1, b2 = cx
        n = len(q)
        cm = (c1 * mpg**2).transpose(0, 2, 1).reshape(n, -1)
        degrau = c2 * b2**2
        # no original, só as 8 primeiras das 16 posições são ordenadas
        ordem = np.concatenate([np.sort(cm[:, :TEC], 1), cm[:, TEC:]], 1)

        def eficiencia(x: np.ndarray, dois: bool = True) -> np.ndarray:
            x = x[:, None, None]
            um = np.maximum(np.sqrt(x / c1), b1)
            return np.where(x < degrau, um, np.maximum(np.sqrt(x / c2), b2)) if dois else um

        def erro(x: np.ndarray, dois: bool = True) -> np.ndarray:
            return self._media(i, s, eficiencia(x, dois), q) - norma

        f = np.stack([erro(ordem[:, k], False) for k in range(ordem.shape[1])], 1)
        troca = (f[:, 1:] > 0) & (f[:, :-1] < 0)
        inicio = np.where(troca.any(1), troca.shape[1] - 1 - np.argmax(troca[:, ::-1], 1), 0)
        achou, custo = np.zeros(n, bool), np.zeros(n)
        for k in range(ordem.shape[1] - 1):
            vez = ~achou & (inicio <= k)
            if not vez.any():
                if achou.all():
                    break
                continue
            x1, x2 = ordem[:, k].copy(), ordem[:, k + 1].copy()
            f1 = erro(x1)
            for _ in range(int(self.p["limit"].ravel()[0])):
                x = (x1 + x2) / 2
                fx = erro(x)
                igual = fx * f1 > 0
                x1, f1, x2 = np.where(igual, x, x1), np.where(igual, fx, f1), np.where(igual, x2, x)
                ok = vez & ~achou & (np.abs(fx) <= tol)
                custo = np.where(ok, x, custo)
                achou |= ok
                if achou[vez].all():
                    break
        return achou, custo, eficiencia(custo)

    def _seguir(self, i: int) -> None:
        """WTR-12: as vendas da outra conta, com o logito dos carros de tomada deslocado."""
        e = self.segue.parte_venda_tec[i].copy()
        e[..., TOMADA] *= np.exp(self.salto[i])[:, None, None]
        self.parte_venda_tec[i] = e / e.sum(-1, keepdims=True)
        self.venda_tec[i] = self.parte_venda_tec[i] * self.vendas[i][..., None]
        self.mpg[i] = self.segue.mpg[i]

    def km_carro(self, ano: int) -> np.ndarray:
        """Quilômetros por carro e ano: cresce com a frota por habitante nos particulares."""
        p, km = self.p, self.km_2021.copy()
        a, b = self.frota_pc[ano - INICIO], self.frota_pc[HISTORICO - INICIO]
        razao = (a / b) ** p["vktexp"].ravel()
        km[:, 0] = km[:, 0] * razao[:, None] + p["vktcon"].ravel()[:, None]
        return km

    # --- ano -------------------------------------------------------------------------------

    def resolver(self, ano: int) -> np.ndarray:
        """Consumo do ano: região × modo (MODOS) × combustível (COMBUSTIVEIS), trilhões de Btu."""
        with np.errstate(all="ignore"):
            i = ano - INICIO
            self._vender(ano)
            if self.segue is None:
                self._escolher(ano)
            else:
                self._seguir(i)
            self._envelhecer(i, False)
            self._postos(i)
            self._subsidios(i)
            out = np.zeros((REG, len(MODOS), len(COMBUSTIVEIS)))
            self._passageiros(ano, out)
            self._carga(ano, out)
            return out

    def _onibus(self, ano: int) -> None:
        """WTR-9: gás e eletricidade nos ônibus, por difusão de Bass."""
        p, i = self.p, ano - INICIO
        ontem, base = self.parte_bus[i - 1], self.parte_bus[HISTORICO - INICIO]
        novo = base.copy()  # no original, diesel e os demais partem sempre da parcela de 2021
        pr = self._soma_precos(ano)
        pib = self._pib_pc(ano) / self._pib_pc(ano - 1) - 1
        teto = _blocos(p["initmaxp"], 3)  # política × tipo × região
        for tipo, t, k, fim, piso in ((2, GNV, 2, 1, 0.03), (1, ELETRICO, 4, 3, 0.97)):
            ativo = ano < p["pyearp"][tipo]
            pol = np.where(ativo, p["polp"][tipo], fim).astype(int)
            inov = pol**2 / 100 + pib / 2
            lam, meio = p["lamdap"][tipo], p["fiftyptp"][tipo]
            r = (pr[k] / pr[1]) ** lam
            m = r / (r + meio**lam) * teto[pol - 1, tipo, np.arange(REG)]
            ini = np.maximum(p["minpp"][tipo], base[:, t] * p["pmultp"][tipo])
            dif = (ini + inov / m * ontem[:, t]) * (m - ontem[:, t])
            novo[:, t] = np.minimum(
                ontem[:, t] + 0.03, np.maximum(ontem[:, t] + dif, ontem[:, t] - piso)
            )
        self.parte_bus[i] = novo / novo.sum(-1, keepdims=True)

    def _soma_precos(self, ano: int) -> np.ndarray:
        j = ano - Condutores.ANO0
        return self.c.precos[:, :, j - 2 : j + 1].sum(-1)

    def _pib_pc(self, ano: int) -> np.ndarray:
        return self._de(self.c.pib, ano) / self._de(self.c.pop, ano)

    def _percurso(self, ano: int, k) -> np.ndarray:
        """WTR-10: percurso por habitante de cada modo."""
        i, c = ano - INICIO, self.c
        x = np.stack(
            [
                np.ones(REG),
                np.log(self._renda_pc(ano)),
                np.full(REG, np.log(self._de(c.brent, ano))),
                np.log(self._de(c.emprego, ano)),
            ],
            1,
        )
        cf = self.coef_pkt[:, k]
        u = (cf[:, :4] * x).sum(1)
        return np.exp(
            u
            + cf[:, 4] * np.log(self.pkt_pc[i - 1, :, k])
            + cf[:, 5] * np.log(self.pkt_pc[i - 2, :, k])
        )

    def _passageiros(self, ano: int, out: np.ndarray) -> None:
        p, i = self.p, ano - INICIO
        if ano == HISTORICO + 1:
            self.pkt_pc[i - 1, :, 3] = self._percurso(ano - 1, 3)
        for k in range(4):
            self.pkt_pc[i, :, k] = self._percurso(ano, k)
        lot = self.lot[i].copy()
        # no original, o ajuste do ônibus ao histórico não acha a base e vira −10% na lotação
        lot[:, 2] = 0.9 * self.lot[HISTORICO - INICIO, :, 2]
        pkt = self.pkt_pc[i] * self._de(self.c.pop, ano)[:, None]
        vkt = np.where(lot > 0, pkt / np.where(lot > 0, lot, 1), 0.0)
        carros = self.km_carro(ano)[:, 0] / 1000 * self.frota_tec[i, :, 0]

        # WTR-11: o que a frota não atende vai para ônibus e trem, até um limite
        falta = vkt[:, 0] - carros.sum(-1)
        onde = falta > 0
        bus, trem, sob = pkt[:, 2], pkt[:, 3], falta * lot[:, 0]
        vai = np.minimum(bus / (bus + trem) * sob, bus * self.absorve[i])
        cheio = 1.1 * self.lot[HISTORICO - INICIO, :, 2]
        cabe = (vai / bus + 1) * lot[:, 2] <= cheio
        lot3 = np.where(cabe, lot[:, 2] * (vai / bus + 1), cheio)
        vkt3 = np.where(cabe, vkt[:, 2], vkt[:, 2] + vai / lot[:, 0])
        bus3 = vkt3 * lot3
        t = np.minimum(trem / (bus3 + trem) * sob, trem * self.absorve[i]) - vai
        lot3 = np.where(onde, lot3, lot[:, 2])
        bus = np.where(onde, bus3, bus)
        trem = np.where(onde, trem + np.maximum(t, 0.0), trem)

        # efeito da covid, que some ao longo dos anos
        carros = carros * p["covid_ldv"][:, ano - 2020][:, None]
        cov = p["covid_transit"][:, ano - 2020]
        vkt3 = bus * np.minimum(1.0, 1.08 * cov) / lot3
        trem = trem * cov

        def consumo(km: np.ndarray, mpg: np.ndarray) -> np.ndarray:
            tem = mpg > 0
            return np.where(tem, km / KM_POR_MILHA * TBTU / np.where(tem, mpg, 1), 0.0)

        self._onibus(ano)
        efi = self.efi_carro[i, :, 0]
        q = consumo(carros, efi)
        tomada = self.plug_eletrico[i]
        q_tomada = consumo(carros[:, PLUGIN], efi[:, ELETRICO]) * tomada
        q[:, PLUGIN] *= 1 - tomada
        for t in range(TEC):
            f = 0 if t == PLUGIN else COMB_DA_TEC[t]
            out[:, 0, f] += q[:, t]
        out[:, 0, COMB_DA_TEC[ELETRICO]] += q_tomada
        for modo, km, parte, mpg in (
            (1, vkt[:, 1], self.parte_2r, self.efi_2r[i]),
            (2, vkt3, self.parte_bus[i], self.efi_bus[i]),
        ):
            x = consumo(km[:, None] * parte, mpg)
            for t in range(TEC):
                out[:, modo, COMB_DA_TEC[t]] += x[:, t]
        out[:, 3, 1] = trem * self.trem_diesel[i] * self.efi_trem_ds[i]
        out[:, 3, 4] = trem * (1 - self.trem_diesel[i]) * self.efi_trem_el[i]

    # --- carga -----------------------------------------------------------------------------

    def _carga_historica(self) -> None:
        p = self.p
        ult = HISTORICO - 1995
        self.ton_hist = np.stack(
            [
                p[f"q{k}_tonmiles"][:, None] * p[f"mshare_{k}"][None]  # ano × grupo × região
                for k in ("t", "r", "dm")
            ]
        )
        self.parte_porte = np.stack([p[f"qshare_t_{k}"][ult] for k in "lmh"], 1)
        n = 1995 - INICIO
        self.parte_cam = np.zeros((ANOS, REG, 3, 4))  # diesel, gasolina, GLP, gás
        self.parte_trem, self.parte_nav = np.zeros((ANOS, REG, 3)), np.zeros((ANOS, REG, 3))
        for v, k in enumerate("lmh"):
            self.parte_cam[n + ult, :, v] = p[f"qshare_t{k}_f"][ult].reshape(REG, 4)
        self.parte_trem[n + ult] = p["qshare_r_f"][ult].reshape(REG, 3)
        self.parte_nav[n + ult] = p["qshare_dm_f"][ult].reshape(REG, 3)
        carga = np.stack([p[f"loadfactor_{k}t"][ult] for k in "lmh"], 1)
        mpg = np.stack(
            [[p[f"mpg_{k}_{f}"] for f in ("d", "mg", "lpg", "cng")] for k in "lmh"]
        )  # porte × combustível × ano × região
        self.gasto = MMBTU_POR_BARRIL * 1e6 / 42 / (mpg.transpose(2, 3, 0, 1) * carga[..., None])
        self.ajuste_pesado = self._pesado(HISTORICO) - self.parte_porte[:, 2]

    def _pesado(self, ano: int) -> np.ndarray:
        p = self.p
        return np.exp(p["coef_b"].ravel()) * (1000 * self._pib_pc(ano)) ** p["coef_a"].ravel()

    def _toneladas(self, ano: int) -> np.ndarray:
        """Toneladas-milhas por meio de transporte: seguem a produção de cada grupo."""
        j, h = ano - Condutores.ANO0, HISTORICO - Condutores.ANO0
        pr = self.c.producao
        base = self.ton_hist[:, HISTORICO - 1995]
        ton = np.where(
            pr[..., h] > 0, base * pr[..., j] / np.where(pr[..., h] > 0, pr[..., h], 1), 0
        )
        # em 2022, onde a produção voltou ao nível de 2019, a carga dos caminhões volta também
        t19 = self.ton_hist[0, 2019 - 1995]
        t22 = np.where(pr[..., h] > 0, base[0] * pr[..., h + 1] / pr[..., h], 0)
        volta = (pr[..., h + 1] > pr[..., h - 2]) & (t22 < t19)
        ton[0] = np.where(volta, t19 * pr[..., j] / pr[..., h + 1], ton[0])
        return ton.sum(1)

    def _carga(self, ano: int, out: np.ndarray) -> None:
        p, i = self.p, ano - INICIO
        cam, trem, nav = self._toneladas(ano)
        pesado = np.minimum(0.90, self._pesado(ano) - self.ajuste_pesado)
        lev = self.parte_porte[:, 0] / (self.parte_porte[:, 0] + self.parte_porte[:, 1])
        porte = np.stack([(1 - pesado) * lev, (1 - pesado) * (1 - lev), pesado], 1)

        soma = self._soma_precos(ano)
        pib = self._pib_pc(ano) / self._pib_pc(ano - 1) - 1
        estimulo = (soma[1] - soma[2]) / soma[1] * pib
        fase = "a" if ano < 2030 else "b"
        base = HISTORICO - INICIO
        for v, k in enumerate(("tl", "tm", "th")):
            a, b = self.parte_cam[i - 1, :, v], self.parte_cam[base, :, v]
            gas = np.maximum(
                a[:, 3] + (a[:, 0] + a[:, 1]) * estimulo * p[f"coef_{k}_{fase}"].ravel(), b[:, 3]
            )
            gasolina = np.maximum(b[:, 1] - gas, 0.0)
            novo = np.stack([1 - gasolina - a[:, 2] - gas, gasolina, a[:, 2], gas], 1)
            self.parte_cam[i, :, v] = novo / novo.sum(1, keepdims=True)
        t = self.parte_trem[i - 1]
        cresce = t[:, 0] * estimulo * p[f"coef_r_{fase}"].ravel()
        eletrico = np.isin(REGIOES, ("CHI", "IND"))
        el = np.where(eletrico, np.clip(t[:, 1] + cresce, 0.0, 1.0), t[:, 1])
        gas = np.where(eletrico, t[:, 2], np.maximum(t[:, 2] + cresce, 0.0))
        self.parte_trem[i] = np.stack([1 - el - gas, el, gas], 1)
        t, b = self.parte_nav[i - 1], self.parte_nav[base]
        gas = np.maximum(
            t[:, 2] + (t[:, 0] + t[:, 1]) * estimulo * p[f"coef_dm_{fase}"].ravel(), b[:, 2]
        )
        oleo = np.maximum(b[:, 1] - gas, 0.0)
        self.parte_nav[i] = np.stack([1 - oleo - gas, oleo, gas], 1)

        # variação média do preço em três anos, contada só a partir de 2021 (original)
        pr = self.c.precos
        var = np.zeros((2, REG))
        for a in range(max(ano - 2, HISTORICO), ano + 1):
            ja = a - Condutores.ANO0
            for n, f in enumerate((1, 2)):
                ant = pr[f, :, ja - 1]
                var[n] += np.where(ant > 0, (pr[f, :, ja] - ant) / np.where(ant > 0, ant, 1), 0) / 3
        e = "a" if ano <= 2023 else "b"
        for v, k in enumerate("lmh"):
            elas = p[f"fpelas{e}_{k}"].ravel()
            freio = 1 - elas * np.stack([var[0], var[0], var[1], var[1]], 1)
            parte = self.parte_cam[i, :, v]
            g = np.where(parte > 0, parte * self.gasto[ano - 1995, :, v], 0.0) * freio
            q = np.maximum((cam * porte[:, v])[:, None] * g / 1000, 0.0)
            for n, f in enumerate((1, 0, 3, 5)):
                out[:, 4, f] += q[:, n]
        for modo, ton, parte, ef, fs in (
            (5, trem, self.parte_trem[i], p["eff_r"], (1, 4, 5)),
            (6, nav, self.parte_nav[i], p["eff_dm"], (1, 2, 5)),
        ):
            for n, f in enumerate(fs):
                out[:, modo, f] += ton * parte[:, n] * ef[ano - 1995] / 1000
