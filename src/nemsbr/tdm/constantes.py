"""Constantes físicas e regulatórias do transporte rodoviário no NEMS-BR."""

from __future__ import annotations

# Fatores em tep/m³ = densidade (t/m³) × PCI (kcal/kg) / 10⁴, da tabela de fatores de conversão
# do Anuário Estatístico da ANP 2026.
TEP_M3 = {
    "gasolina_a": 0.742 * 10_400 / 1e4,
    "gasolina_c": 0.754 * 9_400 / 1e4,
    "etanol_anidro": 0.791 * 6_750 / 1e4,
    "etanol_hidratado": 0.809 * 6_300 / 1e4,
    "diesel_a": 0.840 * 10_100 / 1e4,
    "biodiesel": 0.880 * 9_000 / 1e4,
}
FONTE_FATORES = (
    "ANP, Anuário Estatístico 2026, fatores de conversão, densidades e poderes caloríficos "
    "inferiores"
)
LITROS_POR_BARRIL = 158.987
BBL_POR_M3 = 6.289811


def tep_por_m3_gasolina_c(mistura: float) -> float:
    """Energia de 1 m³ de gasolina C com a fração `mistura` de etanol anidro em volume."""
    return (1 - mistura) * TEP_M3["gasolina_a"] + mistura * TEP_M3["etanol_anidro"]


def tep_por_m3_diesel_b(mistura: float) -> float:
    return (1 - mistura) * TEP_M3["diesel_a"] + mistura * TEP_M3["biodiesel"]


def mistura_anidro_mensal(ano: int, mes: int) -> float:
    """Teor de etanol anidro na gasolina C, para os meses usados na estimação (2020 em diante).

    27% desde 2015 até jul/2025; 30% (E30) desde 1º/ago/2025, pela Resolução CNPE nº 9/2025.
    """
    if ano < 2020:
        raise ValueError("o teor mensal só está registrado de 2020 em diante")
    return 0.30 if (ano, mes) >= (2025, 8) else 0.27


def mistura_biodiesel_mensal(ano: int, mes: int) -> float:
    """Teor de biodiesel no diesel B em 2025: 14% até jul, 15% (B15) desde 1º/ago/2025."""
    return 0.15 if (ano, mes) >= (2025, 8) else 0.14


def media_anual(funcao, ano: int) -> float:
    return sum(funcao(ano, m) for m in range(1, 13)) / 12
