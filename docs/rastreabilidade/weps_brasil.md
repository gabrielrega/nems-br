# Rastreabilidade: o Brasil como região do WEPS

**Fontes:** NEMS-BR, BEN 2026 e, para as convenções, o IEO2023. Plano e decisões em `docs/weps_brasil.md`.
**Código:** `src/weps/mundo.py`, `src/weps/regiao_brasil.py`. **Parâmetros:** `scripts/calibrar_regiao_brasil.py`.

| Nº | Equação | Origem | Teste |
|---|---|---|---|
| BAL-W1 | 15 regiões: IEO2023 interpolado no Brent da rodada, ou a W3; fontes primárias sem eletricidade, calor e hidrogênio | `WEPSPostProcess`, simplificado | `test_eletricidade_e_calor_nao_contam_duas_vezes` |
| BAL-W2 | Carvão: a importação do Brasil da EIA dá lugar à do NEMS-BR, e os exportadores dividem a diferença pelo que exportam | própria, como a W3-7 | `test_comercio_de_carvao_fecha_e_responde_ao_brasil` |
| BAL-W3 | Geração = consumo × (1 + perdas) − importação + exportação; hidráulica sem a parte paraguaia de Itaipu; o que passa da geração do SIN é geração própria | própria | `test_brasil_fecha_por_fonte_e_por_setor` |
| BAL-W4 | Líquidos = produtos do WHAM + coque + gás de refinaria + etanol e biodiesel | própria | `test_o_mesmo_petroleo_e_gas_do_wham` |
| BAL-W5 | Biomassa: cana, lenha e outras da indústria, do campo e das usinas; sem a lenha das casas | definição da EIA | idem |
| BAL-W6 | Setores: prédios (com o setor público), indústria (com agropecuária, refino e uso não energético), transportes (resto dos líquidos) e usinas (resto do gás) | definição da EIA | `test_brasil_fecha_por_fonte_e_por_setor` |
| BAL-W7 | Carvão em toneladas pela energia por tonelada da EIA; parcela importada de 2025 | própria | `test_comercio_de_carvao_fecha_e_responde_ao_brasil` |
| BAL-W8 | CO2 do EPM-BR + coque da siderurgia + rotas internacionais | própria | `test_fronteira_brasil.py` |
| BAL-W9 | PIB: nível da EIA em 2025 × índice do NEMS-BR; população do NEMS-BR | própria | `test_fronteira_igual_nos_dois_modelos` |

**O gás** é o mercado do WHAM mais o que as plataformas queimam. **Fontes sem combustível** (hidráulica, eólica, solar)
e a nuclear entram pela energia por TWh do IEO2023, o que uma térmica gastaria. O AEO2026 usa outra convenção (3.412 Btu
por kWh); com a W3 ligada, os EUA são levados à do IEO2023 antes da soma.

**Constantes desde 2025:** perdas elétricas (17,3% do consumo), comércio de eletricidade, mistura de combustíveis da
geração própria, parcela importada do carvão e gás de refinaria por barril processado.
