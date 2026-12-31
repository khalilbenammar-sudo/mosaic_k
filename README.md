# MOSAIC-K

*English | [Français](README.fr.md)*

**M**odèle **O**uvert, **S**tock-flux cohérent, **A**vec **I**nformel et **C**ontraintes physiques — **K**een-Minsky dynamics. (Open, stock-flow consistent model, with the informal sector and physical constraints.)

A prototype of a non-general-equilibrium macroeconomic model for a middle-income country such as Tunisia. It brings the following elements together in a single framework:

| Element | Where in the model |
|---|---|
| Keen-Minsky core: Phillips curve (Goodwin cycle), non-linear investment driven by the profit share, endogenous private debt, "Ponzi" speculation | blocks 2, 6c, 6e, 11 |
| Open economy: balance of payments, reserves, managed exchange rate, risk premium, foreign-currency debt, sudden stops | blocks 3, 14 |
| 5 market industries in input-output form + non-market general government | blocks 7, 8, 9 |
| Informality across all industries (informal share of each industry), smuggling, parallel foreign-exchange market | blocks 7a, 9, 10 |
| Migrant remittances through two channels, diaspora deposits, endogenous emigration | blocks 6a, 14 |
| Water (dams, desalination, aquifers, salinisation), irrigated and rain-fed land | block 5 |
| Installed power capacity (gas / renewables), load shedding, capped subsidy, public energy company | blocks 5, 6d, 9 |
| Banks, non-performing loans, credit rationing, public recapitalisation | blocks 11, 12 |
| Investment functions and Phillips curve **estimated** over 1990-2024 | `estimation.py`, § 9 |
| Public and private sectors: output, investment, saving | block 15a, § 10 |

> **Calibrated on Tunisian data for 2024.** Stocks and flows are expressed in **billions of current dinars** (2024 GDP = TND 159.8 bn) and come from the INS (national statistics institute), the BCT (central bank), the Ministry of Finance, the ONEM and the Ministry of Agriculture. They are checked against international sources (World Bank, IMF, FAO, ILO, IRENA, BloombergNEF): see § 7 and `validation_donnees.csv`. The model reproduces the main 2024 aggregates exactly. The Phillips curve and the investment function are estimated econometrically (§ 9); the other behavioural parameters remain plausible values. The projections illustrate **mechanisms**; they are not forecasts.

> **Language note.** The code, the simulator interface and the output files are in French. Names of tabs, sliders and indicators are given below in English, with the French label in quotation marks where it helps to find them.

---

## 1. Quick start

```bash
pip install numpy scipy matplotlib
python estimation.py     # optional: re-estimates investment and the Phillips curve -> estimations.json
python scenarios.py
```

Outputs:
- `resultats_scenarios.csv`: 45 annual indicators for 5 scenarios (amounts in TND bn, current prices; exchange rate in TND/USD);
- `validation_donnees.csv`: each calibration datum, its national source, the value from an international source and the gap;
- `tableau_de_bord.png` and `tableau_de_bord_complement.png`: comparative charts;
- `termes_echange.png`: prices, volumes, terms of trade, real GDP and real income;
- `public_prive.png`: value added, investment and saving of the public and private sectors;
- `choc_monetaire.png`: external monetary shock of late 2026 and its variants;
- `double_choc.png`: double monetary and energy shock;
- `app/simulateur.html`: the real-time simulator, to be opened in a browser (§ 14);
- `marche_parallele.png`: the parallel foreign-exchange market as an adjustment variable (§ 18);
- `crises.py`, `crises_diagnostic.png`, `crises_prevention.png`, `resultats_crises.csv`, `resultats_crises.json` and `app/crises_mc.js`: crises, vulnerabilities, random shocks and prevention rules (§ 21);
- `bourse.py`, `bourse.png` and `resultats_bourse.csv`: the Tunis Stock Exchange, TUNINDEX projections by scenario and contribution to the economy (§ 20);
- `paradigme.png`: diagram of the model's feedback loops (§ 19), drawn by `app/paradigme.py`;
- `test_moore.py`, `test_moore.json` and `test_moore.png`: Basil Moore's causality test (§ 17);
- `keen.py`, `resultats_keen.csv` and `keen.png`: Steve Keen's ideas and their effects (§ 16);
- `modele_2031.py`, `resultats_2031.csv`, `loi_cheque_2031.png` and `app/simulateur_2031.html`: the "strict cheque law" variant, horizon 2031 (§ 15);
- detailed reporting (§ 11): `restitution_pib_secteurs.csv`, `restitution_emploi.csv`, `restitution_solde_courant.csv` (separator ";", decimal comma, open directly in Excel) and the charts `pib_secteurs.png`, `emploi_categories.png`, `solde_courant.png`.

The script also prints the accounting consistency checks.

In Python:

```python
import modele as m                        # reads donnees_tunisie.py
M = m.MosaicK(exo=m.scenario("choc"))   # "reference", "choc", "adaptation", "minsky", "tdech",
                                         # "monetaire", "monetaire_severe", "monetaire_fmi",
                                         # "energie", "double", "double_fmi"
H = M.simuler()                          # list of quarterly dictionaries
P = m.parametres(); P["phi1"] = 0.01     # change a parameter
M2 = m.MosaicK(P=P)
```

To create a scenario, write a function `year -> dict` that modifies `exo_reference(an)`, then pass it as `exo=`.

---

## 2. Architecture

- **Horizon.** From 2024 (base year) to 2036. The parameter `an1` changes it: `an1 = 2037` makes 2036 the last full year.
- **Time.** Continuous, discretised by quarter (`dt = 0.25`). All flows are annual rates; stocks change by flow × dt.
- **Solution.** Recursive: spending decisions depend on the previous period's values, and output is solved each period by a constrained Leontief system. No equilibrium is imposed: the goods, labour and foreign-exchange markets are in disequilibrium and adjust through inventories, imports, prices and unemployment.
- **Industries.** Agriculture (A), Industry (I), Energy (E), Construction and real estate (C), Market services (S). General government is non-market.
- **Institutional sectors.** Formal households (H1), low-income, informal and remittance-receiving households (H2), firms (one per industry, including the public energy company), banks, government, central bank, rest of the world.

### 2.1 Balance-sheet matrix (simplified)

| | H1 | H2 | Firms | Banks | Government | Central bank | Rest of world | Σ |
|---|---|---|---|---|---|---|---|---|
| Dinar deposits | +Dep1 | +Dep2 | +DepF | −Dep | | | +DepRoW (diaspora) | 0 |
| Dinar loans | −Mort | | −L | +L +Mort | | | | 0 |
| Foreign-currency loans (× e) | | | −LFX | | | | +LFX | 0 |
| Government bonds | +B1 | | | +Bb | −B | +Bcb | | 0 |
| Foreign-currency public debt (× e) | | | | | −FXG −FXC −FXI | | +FXG +FXC +FXI | 0 |
| Required reserves | | | | +Rb | | −Rb | | 0 |
| Central-bank advances | | | | −Adv | | +Adv | | 0 |
| Foreign-exchange reserves (× e) | | | | | | +Res | −Res | 0 |
| Informal foreign currency (× e) | | +FX2 | | | | | −FX2 | 0 |
| Foreign equity (FDI) | | | −EqRoW | | | | +EqRoW | 0 |
| Land | +p·Land_H | | +p·Land_F | | | | | p·Land |
| Capital | | | +K | | | | | K |

### 2.2 Main flows (transactions matrix, key rows)

| Flow | Households | Firms | Banks | Government | CB | RoW |
|---|---|---|---|---|---|---|
| Consumption, housing | −C −Hs | +sales | | | | |
| Formal wages, informal mixed income | +WB, +VAinf | −WB | | | | |
| Public wages, transfers, pensions | +WG +SB +SS | | | −WG −SB −SS | | |
| Taxes (VAT, income tax, corporate tax, contributions, duties) | −IR | −IS −CS | −IS | +T | | |
| Energy subsidy | | +sub (E) | | −sub | | |
| Dinar interest | ±iD·Dep, +iB·B1, −iM·Mort | −iL·L, +iD·DepF | ± | −iB·B | +iB·Bcb | −iD·DepRoW |
| Foreign-currency interest | | −iFX·e·LFX | | −iFX·e·FXG… | +r_w·e·Res | ± |
| Dividends | +Div | −Div | −Divb | | | +Div_RoW |
| Exports, imports | | +X, −M | | | | −X +M |
| Migrant remittances | +e·Rem | | | | | −e·Rem |
| Loan losses (capital transfer) | +wo_m | +wo | −wo | | | |
| Bank recapitalisation | | | +RECAP | −RECAP | | |
| Σ = net lending | NL_H | NL_F | NL_B | NL_G | 0 | −Current account |

---

## 3. Equations, block by block

The numbers refer to the commented blocks in `modele.py` (method `_flux`).

### Block 2: wages, the Keen-Goodwin Phillips curve

ŵ = θ_a·g_a + Φ(λ) + γ·π₋₁ + (1−γ)·π_target, with Φ(λ) = φ₁·[1/(1−λ)² − 1/(1−λ₀)²]

Estimated values (§ 9): productivity pass-through θ_a = 0.69, indexation γ = 0.32, slope φ₁ = 0.0033 (very low: the curve is almost flat in Tunisia).

λ = (formal employment + public employment + ψ·informal employment) / labour force, with ψ = 0.3.

The informal sector counts only partly in wage pressure: it is the "reserve army" that dampens the Goodwin cycle.

### Block 3: exchange rate, parallel premium, interest rates

- **Official exchange rate:** ê = k₁·max(0, −ΔRes/M) − 0.1·max(0, cover − 6)/6 + k₂·(π − π_world) + k₃·max(0, 1 − cover/3). This is a purchasing-power-parity crawl; the central bank lets the dinar slide when it loses reserves.
- **Parallel premium:** target = p₀ + p₁·max(0, 1 − cover/4) + p₂·shortage of informal foreign currency, with gradual adjustment.
- **Policy rate:** exogenous, set by BCT decisions (8% in 2024, 7.5% from 26 March 2025, 7% since 31 December 2025, held thereafter); a scenario can depart from it through the assumption `i_cb_add`. It is not an adjustment variable: it reacts neither to inflation nor to the exchange rate (November 2026 update, which replaces the Taylor rule). Loans carry floating rates (policy rate + margin). The margin rises with firms' debt-to-operating-surplus ratio.
- **Country risk:** r₀ + r₁·max(0, external debt/GDP − 0.65)² + r₂·max(0, 1 − cover/3).
- **Access to external financing:** avail = 1/(1 + exp(25·(risk − 12%))). When risk exceeds ≈ 12%, markets close (sudden stop).

### Block 4: prices

An industry's target price is a mark-up on unit cost. Unit cost includes intermediate inputs at user prices, imported inputs at e·p*·(1+duties), labour cost and, for energy, imported gas.

The mark-up rises with capacity utilisation; for agriculture, it rises with scarcity. For agriculture and industry, the target is partly aligned on import parity, which passes through the exchange rate and world prices. Prices adjust gradually towards the target.

### Block 5: physical constraints

**Water**
- Resources: conventional inflows smoothed by dams + desalination + wastewater reuse.
- Priorities: households and non-agricultural activities first; agriculture gets the remainder.
- Aquifer over-pumping: capped and proportional to the aquifer stock; it causes salinisation of irrigated land.

**Land and agricultural capacity**
- Agricultural capacity = min(irrigated land × yield, available water / unit requirement) + rain-fed land × yield × rain^1.2.

**Electricity**
- Capacity = 8.76 × (gas GW × load factor + renewable GW × load factor), in TWh.
- Renewables are dispatched first; gas fills the rest and its cost enters the balance of payments.

### Block 6: spending decisions

**6a. Migrant remittances**
- Amount (in foreign currency) = r × number of emigrants × European wage × propensity.
- The propensity rises with unemployment and with drought.
- Informal share = s₀ + s₁·(parallel premium).
- Allocation: 30% of the formal channel goes to H1; the rest and all of the informal channel go to H2.

**6b. Households**
- Consumption: the target is α₁·DI₋₁ + α₂·wealth, with gradual adjustment. α₁ falls when the real deposit rate rises.
- Housing: H2 spends a larger share of the remittances it receives on housing.

**6c. Business investment (Keen)**
- **Private firms** (share 1 − θ_j of each industry): desired investment I*/private VA = κ̄·(1 + euphoria) + (slope/k₂)·[exp(k₂·(π − π₀)) − 1], multiplied by (u/u₀)^ζ. Here π is the share of profits net of interest and depreciation in formal value added. Actual investment moves gradually towards I*: ΔI = β_I·(I* − I). Estimated values (§ 9): slope 0.97, ζ = 1, β_I = 0.22 per year.
- **Public enterprises** (share θ_j: 6% of industry, 2% of construction, 6% of services): investment = k_pub·public VA, curbed when public debt exceeds its threshold.
- External financing is rationed when bank capital is insufficient, and according to access to foreign currency.
- FDI finances additional investment in industry.

**6d. Electricity**
- Gas investment to keep a 15% reserve margin, plus an exogenous renewables programme.
- The public energy company cuts investment when its interest exceeds 60% of its operating surplus.

**6e. Land speculation (Ponzi)**
- During a euphoric phase, developers buy land on credit, all the more as land prices rise faster than the interest rate.
- Then they gradually sell, which drives prices down (debt deflation).

**6f. Government**
- Public wages and public purchases.
- Basic public investment, desalination and irrigation.
- Social transfers (partly counter-cyclical) and pensions.

**6g. Exports**
- A function of world demand and the real exchange rate, with gradual adjustment.
- Agricultural exports are proportional to the harvest.

### Blocks 7 and 8: demand allocation and output

- **Allocation.** Each demand component is split between domestic output and imports, with a propensity that depends on the real exchange rate. These propensities are squeezed when reserves fall below 3 months.
- **Smuggling.** Part of purchases of industrial goods goes through smuggling, paid with informal-channel foreign currency. The unserved part returns to the formal circuit.
- **Output:** Y = min(effective capacity, A_d·Y + final demand), solved by iteration.
  - Demand not met by domestic output is imported (residual imports, including food shortages).
  - Load shedding reduces the capacity of other industries according to their dependence on electricity.
  - Load shedding falls first on final electricity consumption.

### Blocks 9 and 10: income, employment, informality

- **Value-added split:** a share σ_j is informal and goes to H2 as mixed income, with no VAT remitted and no social contributions; the rest is formal.
- **Employment:** formal = (1−σ)·Y/a, informal = σ·Y/(ρ·a), with ρ = 0.45.
- **Agriculture:** agricultural employment adjusts gradually, as family farms retain labour during droughts.
- **Informality:** the share σ_j rises when formal employment falls.
- **Energy subsidy:** it covers the gap between cost and tariff, up to 2.5% of GDP. Beyond that, the public energy company borrows and tariffs are partly raised.

### Block 11: business financing, defaults

- **Financing need:** investment + land purchases + working capital − internal funds − FDI.
- **Borrowing split:** a share in foreign currency, depending on the industry and market access.
- **Sudden stop:** forced repayment of part of foreign-currency loans when markets close.
- **Non-performing loans:** write-off rate = w₀ + w₁·(rise in the interest/surplus ratio) + w₂·(rise in unemployment). The public energy company's debt is guaranteed by the State and is not written off.

### Blocks 12 and 13: banks and government

- **Banks:**
  - Profit = interest margin − operating costs − loan losses.
  - Central-bank advances balance the balance sheet. When households withdraw banknotes, their deposits fall and bank refinancing rises by the same amount (§ 12).
  - If the capital-to-loans ratio falls below 6%, the State recapitalises the banks up to 10%.
- **Government:**
  - Deficit = spending − revenue. Automatic consolidation kicks in above 85% debt.
  - Foreign-currency borrowing: a share of the trade deficit + refinancing + reserve rebuilding, all limited by market access.
  - The rest is financed by bonds; the central bank buys 10% of them.

### Block 14: balance of payments

- **Current account:** X − M (including smuggling) − income paid (foreign-currency interest, FDI dividends, diaspora interest) + interest on reserves + transfers.
- **Financial account:** net public and private foreign-currency borrowing, concessional loans, FDI, diaspora deposits, minus H2's accumulation of informal foreign currency.
- ΔReserves = current account + financial account.
- **Reserve floor:** if reserves fall below 1.5 months, the State obtains IMF-type exceptional financing.

### Block 15b: prices, volumes and terms of trade

Prices and quantities of foreign trade are tracked separately.

- **World prices.** Two sets of foreign-currency prices coexist: `pw` for imported goods (with a possible food premium) and `pwx` for exported goods (with industry-specific premiums, `xprem`). Gas has its own price, `pw_gas`.
- **Export prices in dinars:** px_j = ψx_j·e·pwx_j + (1 − ψx_j)·p_j. Agriculture is almost a price taker (ψx = 0.85, olive oil); industry half (0.5); tourism less so (0.4). The difference (px − p)·X enters exporters' value added, hence their profits, hence their investment (Keen channel).
- **Competitiveness:** export volume depends on e·pwx/px.
- **Volumes:** X_vol = Σ X_j; M_vol = sum of all imports, each deflated by its own world price and revalued at 2024 prices. This covers consumption, public purchases, investment, inputs, gas, residual imports and smuggling.
- **Unit prices and terms of trade:** Px = (X/e)/X_vol, Pm = (M/e)/M_vol, ToT = (Px/Pm), with 2024 = 1.
- **Real income:** the terms-of-trade gain (or loss) equals X_vol·Px₀·(ToT − 1). Real gross domestic income equals real GDP plus this gain. Real GDP measures what the economy produces; real GDI measures what that output can buy.

---

## 4. Consistency checks (at every step)

1. **Net lending sums to zero:** households + firms + banks + government + central bank + rest of the world = 0.
2. **Redundant central-bank equation:** its net worth computed from stocks must equal the one computed from flows (only reserve revaluation makes it change). Household deposits, loans, bonds, advances and foreign-exchange reserves are all residual balances. A single flow error anywhere would therefore make this test fail.
3. **GDP by expenditure = GDP by income.**
4. **Saving − investment = current account**, adding up the accounts of the public and private sectors (§ 10).

Maximum gap over 2024-2036 and across all scenarios: about 10⁻⁹, i.e. machine rounding.

---

## 5. Scenarios provided

> **November 2026 update: exogenous policy rate.** The policy rate is no longer set by a Taylor rule: it follows BCT decisions (7% since end-2025) in all scenarios. Figures in this README that predate the update were obtained with the Taylor rule; `resultats_scenarios.csv` and the charts have been recomputed. In the monetary shocks, the rule pushed the rate to 12-15% around 2030; with the rate fixed, 2036 inflation and public debt are a little lower (severe shock: inflation 9.5% instead of 10.2%, debt 89% of GDP instead of 99%), because the model does not link the exchange rate to the interest rate. The slider "BCT policy rate: gap to 7%" ("Taux directeur de la BCT : écart à 7 %") lets the user simulate a different decision.

| Scenario | Assumptions |
|---|---|
| **Baseline** | World growth 2.8%, rainfall −0.4%/yr, 0.15 GW of renewables/yr, +15 Mm³ of desalination/yr, energy tariffs +4%/yr (below inflation) |
| **Climate and gas shock** | Rainfall −0.8%/yr, 2026-2027 drought (−20%), gas price ×1.7 then ×1.4, world food inflation +2.5 pts (2026-2035) |
| **Shock + adaptation and transition** | Same shock, plus 0.7 GW/yr of solar and wind, +60 Mm³/yr of desalination, irrigation efficiency (−2%/yr of water per unit), concessional loans of 1.2% of GDP/yr from 2026 to 2035, tariffs +7%/yr |
| **Credit boom (Minsky)** | 2025-2030: credit margins −2 pts, desired investment +50%, growing land speculation, mortgage boom, prudential rules suspended; back to normal in 2031 |
| **External monetary shock (late 2026)** | From Q4 2026: world rates +350 bp for 18 months then easing, country risk premium +800 bp for a year absorbed over two years, FDI −60% in 2027-2028, withdrawal of 30% of diaspora deposits, world growth 0.8% then 1.8% |
| **Severe monetary shock (sudden stop)** | Same shock, with country premium +1,500 bp for 18 months, FDI −80%, withdrawal of 60% of diaspora deposits |
| **Monetary shock + IMF programme** | Central shock, plus 1.5% of GDP per year of official financing in 2027-2029 and energy tariffs up 7%/yr |
| **Energy shock (late 2026)** | From Q4 2026: gas ×1.7 for a year then ×1.4; oil products +50% in a year, then down to ≈ +30% |
| **Double monetary and energy shock** | Central monetary shock + energy shock, simultaneously |
| **Double shock + IMF programme** | Double shock, plus official financing (1.5% of GDP/yr, 2027-2029) and energy tariffs +7%/yr |
| **Favourable terms of trade** | 2026-2035: world export prices above world inflation (agriculture +4%/yr, industry +1.2%/yr, tourism +1%/yr); gas 25% cheaper from 2026 |

> **Update of 29 October 2026.** Since the external-debt repayment schedule was added (§ 14), reserves are lower (3.5 months at the low point in the baseline) and external shocks pass more strongly to the dinar and inflation. In the severe monetary shock, for instance, reserves fall to 1.6 months, the dinar reaches 7.2 TND/USD in 2036 and inflation 10%. The tables below predate this addition: up-to-date values are in `resultats_scenarios.csv` and in the simulator.
>
> **October 2026 update.** The tables in this section were drawn up before cash was added (§ 12). It changes 2036 results by at most 2 points of public debt, 0.8 point of inflation and 0.5 month of reserves, without changing the conclusions. Up-to-date values are in `resultats_scenarios.csv`.

### What the simulations show (mechanisms, not forecasts)

Horizon: 2025-2036. The table gives 2036 levels; extremes reached during the period are in brackets.

| | Baseline | Climate and gas shock | Shock + adaptation | Credit boom | Favourable terms of trade |
|---|---|---|---|---|---|
| Real growth (%) | 1.4 | 1.4 (min −1.9) | 1.1 (min −1.3) | 1.2 (max 2.2, min 0.1) | 2.2 |
| Real GDP (2024 = 100) | 115 | 112 | 115 | 114 | 126 |
| Real domestic income (2024 = 100) | 116 | 107 | 113 | 115 | 134 |
| Unemployment (%) | 16.7 | 17.9 (max 19.8) | 16.6 (max 19.0) | 17.7 (min 15.0) | 12.6 |
| Inflation (%) | 7.0 | 8.7 | 6.1 | 6.8 | 7.0 |
| Public debt (% GDP) | 108 | 117 | 106 | 111 | 89 |
| Reserves (months of imports) | 5.8 | 5.6 | 7.1 | 5.1 | 5.5 |
| Exchange rate (TND/USD) | 3.9 | 4.4 | 4.0 | 3.8 | 3.9 |
| Terms of trade (2024 = 100) | 101 | 94 | 97 | 101 | 111 |
| Agricultural capacity (2024 = 100) | 94 | 89 (min 80) | 95 (min 81) | 94 | 93 |
| Power reserve margin (%) | 11 | 6 | 32 | 15 | 14 |
| Public / private investment (% GDP) | 4.3 / 9.5 | 4.2 / 8.8 | 5.4 / 9.1 | 4.4 / 8.9 | 5.1 / 11.5 |

- **Baseline.**
  - Growth of 1.0 to 1.4% a year, unemployment almost stable around 17%, inflation rising from 4 to 7%.
  - The dinar slides to 3.9 TND/USD. Public debt rises from 84.5% to 108% of GDP.
  - Private investment falls from 10.7 to 9.5% of GDP: the profit share stagnates, and with a flat Phillips curve, high unemployment does not lower wages enough to revive investment.
- **Climate and gas shock.**
  - The 2026-2027 drought cuts GDP by 1.9% and pushes unemployment to nearly 20%.
  - The gas price spike worsens the terms of trade by 6%: real income grows 5 points less than output.
  - The energy subsidy hits its cap and the public energy company cuts investment. The power reserve margin shrinks to 6% in 2036, which signals load shedding just after the horizon.
- **Shock + adaptation.**
  - Initial foreign-currency cost: current deficit of −7.5% at the peak, because of imported equipment.
  - Compared with the shock alone, in 2036: power margin of 32%, agricultural capacity almost restored, 11 points less public debt and 1.3 points less unemployment.
- **Credit boom (Minsky).**
  - With the estimated inertia of investment (β_I = 0.22), the boom is slower and less violent than in the non-estimated version: growth of 2.2% in 2025, unemployment down to 15%, current deficit at 3.7%.
  - The crisis still comes: in 2031 growth falls to 0.1%, bank capital to 5.7% of loans, and the State recapitalises the banks.
  - In 2036, the economy has not finished deleveraging.
- **Favourable terms of trade.**
  - Real income gain of 5.6% of GDP, unemployment down to 12.6%, public debt at 89%.
  - It is the only scenario in which private investment recovers (11.5% of GDP in 2036), because export profits rise.

### External monetary shock of late 2026 (`choc_monetaire.png`)

| Gap to baseline | Central shock | Severe shock | Shock + IMF programme |
|---|---|---|---|
| Real GDP, 2028 | −1.3% | −1.3% | −1.4% |
| Real GDP, 2036 | −2.0% | −1.1% | −1.9% |
| Unemployment, 2028-2029 peak (pts) | +1.1 | +1.1 | +1.1 |
| Reserves, trough (months of imports) | 4.0 in 2027 (base 4.4) | 3.3 in 2028 (base 4.6) | 4.3 in 2027 |
| Dinar (TND/USD), 2028 / 2036 | 3.3 / 3.9 (as baseline) | 3.5 / 4.3 | 3.3 / 3.9 |
| Inflation, 2028 (pts) | +0.1 | +1.5 | +0.2 |
| Parallel-market premium, peak | unchanged | 8.8% | unchanged |
| Private investment, trough (% GDP) | 5.9 (base 6.8) | 5.5 | 5.9 |
| Public debt 2036 (pts of GDP) | +3.3 | +2.9 | +1.0 |

- **Main channel: investment.** The fall in FDI and dearer foreign-currency credit cost one point of GDP of private investment. With the estimated inertia, recovery takes three years.
- **External adjustment comes through import compression**, not the exchange rate: the current deficit narrows by one to two points because the economy imports less equipment. In the central shock, reserves do not fall far enough for the central bank to let the dinar slide.
- **The severe shock crosses the threshold**: reserves below 3.5 months, 9% depreciation in two years, a doubling of the parallel premium, inflation +1.5 points. The depreciation is never reversed (the exchange-rate rule does not let the dinar appreciate below 6 months of reserves), hence a dinar at 4.3 in 2036. It then supports exports, which explains a smaller long-run GDP loss than in the central shock.
- **The IMF programme protects reserves and limits the rise in debt, but not growth**: official financing replaces lost market financing without reviving demand.
- **Why the impact stays moderate**: Tunisia already finances itself mostly on the domestic market (banks, BCT), so the closing of international markets affects few flows. The shock passes mainly through FDI, the diaspora and Europe.
- **Not modelled**: the model has a single currency, so there is no effect of a stronger dollar against the euro on dollar-denominated debt. The central bank follows an inflation rule and does not raise its rate to defend the dinar.

### Double monetary and energy shock (`double_choc.png`)

| Gap to baseline | Monetary shock alone | Energy shock alone | Double shock | Double shock + IMF |
|---|---|---|---|---|
| Real GDP, 2028 / 2036 | −1.3% / −2.0% | −1.2% / −2.2% | −2.2% / −3.4% | −2.3% / −4.1% |
| Real domestic income, 2028 | −1.4% | −3.3% | −4.7% | −4.5% |
| Growth 2027 | 0.3% | 0.3% | −0.2% | −0.2% |
| Unemployment, peak | 18.1% | 18.1% | 18.8% | 18.9% |
| Inflation 2028 (pts) | +0.1 | +1.2 | +2.2 | +1.6 |
| Reserves, trough (months) | 4.0 | 3.9 | 3.5 | 3.8 |
| Dinar 2030 (gap) | +1% | +3% | +7% | +4% |
| Parallel premium, peak | 4% | 4% | 7.5% | 5.8% |
| Public debt 2036 (pts of GDP) | +3.3 | +5.8 | +8.2 | +8.8 |

- **The two shocks reinforce each other.** For output, losses roughly add up. But for inflation, the exchange rate and the parallel premium, the combined effect exceeds the sum of the separate effects. The energy shock widens the current deficit just as the monetary shock cuts financing. Reserves then fall below the threshold at which the central bank lets the dinar slide, which rekindles inflation.
- **The energy subsidy is already at its cap (3% of GDP).** The rise in world prices therefore passes into tariffs, and from there into inflation, or into the losses of STEG (the power utility), which invests less: power margin of 8% in 2036.
- **IMF programme**: it limits the currency crisis (parallel premium, dinar, inflation), but higher tariffs weigh on demand. GDP is slightly lower and public debt slightly higher in 2036.

---

## 6. Key parameters to explore

| Parameter | Role |
|---|---|
| `phi1`, `gamma`, `theta_a`, `psi_inf` | Phillips-curve slope, indexation, productivity pass-through, weight of the informal sector in wage pressure |
| `k2`, `kslope`, `zeta_u`, `beta_I` | Non-linearity and sensitivity of Keen's investment function, accelerator effect, adjustment speed |
| `theta_pub`, `theta_bank_pub` | Public share of each industry and of banks |
| `risk_add`, `fdi_mult`, `wd_add`, `r_w` (exogenous assumptions) | Risk premium, FDI, diaspora withdrawals, world rates: levers of the external monetary shock |
| `psi1`, `eps_land` | Intensity of land speculation and its effect on prices |
| `wo0`, `wo1`, `wo2`, `CAR_T`, `eta_c` | Non-performing loans and credit rationing |
| `ke1`, `ke2`, `ke3`, `cov_hi` | Exchange-rate regime |
| `rk0`, `rk1`, `rk2`, `av0`, `av1` | Country risk and market closure |
| `s_inf0`, `s_inf1`, `nu_cb`, `pr0`-`pr2` | Informal remittance channel, smuggling, parallel market |
| `sig0`, `sig1`, `rho_inf` | Initial informality, elasticity, relative productivity |
| `Wconv0`, `OD_max`, `sal1`, `tau_dam`, `eta_rain` | Water, aquifers, salinisation, dams |
| `Kg0`, `Kr0`, `lfg`, `lfr`, `rm`, `cap_sub`, `k_tarif` | Power fleet, reserve margin, subsidy, tariffs |
| `psi_x`, `eps_x`, `eps_s`, `xprem`, `food_prem`, `gas_idx` | Export price formation, price elasticities, world price shocks |

A scenario can also switch on formalisation (`form` < 1) or compensating transfers (`sb_extra`).

---

## 7. Calibration on Tunisian data for 2024

### 7.1 Principle

- **Data.** All starting data are in `donnees_tunisie.py`, each with its national source, the value published by an international source and a note.
- **Assumptions.** Breakdowns that are not published anywhere in this form are isolated in the `HYPOTHESES` dictionary: breakdown of gross fixed capital formation by investor, of exports by industry, of holders of domestic debt, etc.
- **Unit.** Billions of current 2024 dinars. The reference exchange rate is normalised to 1 (1 unit of foreign currency = 1 dinar at 2024 prices); outputs convert it to TND/USD (3.107 in 2024).
- **Automatic calibration.** The method `_etalonner` adjusts three elements to reproduce the 2024 accounts exactly:
  - the scale of import propensities, to match imports of 56.3% of GDP;
  - the cost of gas for energy, to match the STEG subsidy of TND 4.0 bn;
  - miscellaneous revenue, to match a deficit of TND 10.0 bn.
- **Behavioural parameters.** α₁, κ̄, dividends and capital coefficients are set on this starting point.

### 7.2 Main data and external validation

| Datum (2024) | Value used | National source | International source | Gap |
|---|---|---|---|---|
| Nominal GDP | TND 159.8 bn | INS | World Bank: 159.8 | 0 |
| Real growth | 1.6% | INS | World Bank 1.6%; IMF 1.6% | 0 |
| Inflation | 7.0% | INS | World Bank 7.2%; IMF 7.1% | −0.2 pt |
| Exports / imports | 50.0 / 56.3% GDP | INS | World Bank (same series) | 0 |
| GFCF | 15.2% GDP | INS | World Bank | 0 |
| Population | 11.97 M | INS, 2024 census | World Bank (UN) 12.28 M | −2.5% |
| Unemployment | 16.2% (Q1) | INS | ILO 15.3% | +0.9 pt |
| Informal employment | 43.9% | INS | World Bank 43.9% | 0 |
| Public debt | TND 135.0 bn (84.5%) | Ministry of Finance | IMF 83.7% | +0.8 pt |
| Budget deficit | TND 10.0 bn (6.3%) | Ministry of Finance | IMF −5.9% | +0.4 pt |
| Current account | −1.5% | BCT | World Bank −1.6% | +0.1 pt |
| Reserves | TND 27.0 bn | BCT (net assets) | IMF USD 9.34 bn = TND 29.0 bn (gross) | −7% |
| Migrant remittances | TND 8.13 bn (labour income) | BCT | World Bank 6.3% GDP = 10.1 bn | −20% (definitions) |
| FDI | TND 2.35 bn | FIPA: 2.91 bn | World Bank 1.47% GDP | 0 (BoP) |
| Bank credit | TND 118.6 bn | BCT | World Bank: private sector 60.6% GDP = 96.8 bn | coverage |
| Policy rate | 8% | BCT | DG Trésor (France) 8% | 0 |
| Power capacity | 5.65 GW gas + 1.08 GW renewables | STEG | BloombergNEF; IRENA | 0 |
| Water | 4,800 Mm³ mobilisable; 77% agriculture | Ministry of Agriculture | FAO: 4,615 Mm³; 77.4% | +4% |
| Irrigated area | 435,000 ha | Ministry of Agriculture | FAO | 0 |

**Notable gaps to be aware of**
- **GDP.** The current INS series gives TND 159.8 bn for 2024. The debt ratio of 81.2% published by the Ministry of Finance rests on a projected GDP of TND 166 bn; on revised GDP, debt is 84.5%.
- **Change in inventories.** It is exceptionally negative (−7.4% of GDP) in the 2023-2024 accounts. It is not modelled and has been imputed to consumption (72.1% of GDP instead of 79.5%).
- **Remittances.** The BCT publishes "labour income" (TND 8.13 bn). The model uses the broader balance-of-payments definition (TND 10.1 bn), consistent with the current account.
- **Data not independently validated:** bank ratios (solvency 14.4%, classified loans 14.5%), public wage bill, energy subsidy. For these, only national sources were available.
- **Most fragile datum:** desalination capacity (≈110 Mm³/yr), estimated from the plants announced by SONEDE (the water utility).

### 7.3 Out-of-sample test: 2025

The model starts in 2024. Its 2025 results (baseline) can be compared with data published since by the World Bank and the INS:

| 2025 | Model | Observed | Comment |
|---|---|---|---|
| Nominal GDP (TND bn) | 167.8 | 172.3 | −3% |
| Real growth | 0.55% (1.1% without the cheque reform or the 2025 cases) | 2.5% | underestimated |
| Inflation | 4.0% | 5.2% | disinflation too fast |
| Unemployment | 17.2% | 15.2% (INS, Q4) | too high |
| Current account | −0.8% | −2.3% | deficit too small |
| Remittances (% GDP) | 6.6% | 6.7% | close |

The model reproduces the external balances well, but underestimates the strength of demand and prices in 2025. Estimating the Phillips curve and investment (§ 9) does not close this gap: it comes mainly from consumption and price formation, which are still to be estimated. Since the cheque reform was added (§ 12.4), the gap on 2025 growth has widened: either the effect of the reform is overestimated, or other factors absent from the model supported activity in 2025 (record olive harvest, cash-financed consumption).

### 7.4 Updating the data

1. Change the values in `donnees_tunisie.py`, whether for new releases or another base year.
2. Rerun `python scenarios.py`. Calibration is redone automatically and `validation_donnees.csv` is regenerated.

The breakdowns in `HYPOTHESES` are the first to replace with detailed data: INS supply and use tables, BCT credit by sector, holders of public debt published by the Ministry of Finance.

---

## 8. Known limits and extensions

- **Partial estimation**: only the Phillips curve and the investment function are estimated, on short series (§ 9). Consumption, prices, exports and imports remain to be estimated, ideally jointly on INS and BCT quarterly series (for example by CMA-ES, as in GEMMES-Tunisia).
- **Stylised public sector**: the public shares θ_j are orders of magnitude; they should be replaced by the accounts of public enterprises (annual report of the Ministry of Finance).
- **Aggregated industries.** Rain-fed and irrigated agriculture, offshore and onshore industry, tourism or phosphates should be separated.
- **Residual imports.** Any demand not met by output is imported, including for services. A finer version would ration non-tradable goods.
- **Households.** Only two groups. A rural/urban split, income deciles and emigration by skill level could be added.
- **Missing for now:** the food subsidy (Caisse générale de compensation), the stock market and share prices, funded pensions.
- **Simplified parallel exchange rate.** The premium affects the split of remittances and the price of smuggled goods, but not balance-sheet valuations.

---

*Inspirations: Keen (1995, 2013); Grasselli and Costa Lima (2012); Godley and Lavoie (2007); Yilmaz and Godin (2020); Yilmaz et al. (2023), GEMMES-Tunisia (AFD/ITCEQ); Charpe, Chiarella, Flaschel and Semmler (2011).*

---

## 9. Econometric estimation (`estimation.py`)

### 9.1 Data and method

Annual series 1990-2024 from the World Bank (WDI: GFCF, private GFCF, GDP, growth, unemployment, inflation, credit to the private sector, labour force) and the labour share from the Penn World Table 11.0 (via FRED, series LABSHPTNA156NRUG, 1993-2021). Profit share = 100 − labour share.

Ordinary least squares with Newey-West standard errors (robust to autocorrelation and heteroscedasticity), dummies for 2011 (revolution) and 2020 (Covid). Keen's exponential form is estimated by non-linear least squares (profiling over k₂). `python estimation.py` redoes everything and writes `estimations.json`.

### 9.2 Investment function

Dependent variable: GFCF in % of GDP.

| Equation | Sample | Profit share (t-1) | Growth (t-1) | Other | R² |
|---|---|---|---|---|---|
| (a) Linear, total GFCF | 1994-2021 | 0.32 (t = 1.2) | 0.32 (t = 2.1) | | 0.54 |
| (b) With private credit | 1994-2021 | 0.12 (t = 0.5) | 0.05 (t = 0.3) | credit −0.25 (t = −4.0) | 0.67 |
| (c) **Private** GFCF | 1994-2007 | **0.98 (t = 2.8)** | **1.02 (t = 2.0)** | | 0.46 |
| (c′) Private, partial adjustment | 1994-2007 | 0.20; long run 0.54 | 0.81 (t = 2.0) | I₋₁: 0.63 (t = 3.7) | 0.79 |
| (c″) Total, partial adjustment | 1994-2021 | 0.19; long run 0.95 | 0.05 | I₋₁: 0.80 (t = 10.2) | 0.90 |
| (d) Keen exponential | 1994-2021 | k₂ not identified (bound) | 0.32 (t = 2.2) | | 0.54 |

Reading:
- **Private investment responds to profits**: 1 point of profit share adds about 1 point of GDP of investment in the long run (estimates (c) and (c″)). This is the core of Keen's mechanism, and it is confirmed.
- **Total investment responds less**: it includes public investment and that of public enterprises, which follow other rules. This justifies the public/private split of § 10.
- **Strong inertia**: 63% to 80% of one year's investment carries over to the next. The model uses an adjustment speed β_I = 0.22 per year.
- **The negative credit coefficient** (b) reflects the trend: credit rose while investment fell after 2011. It is a Minskyan symptom (debt financing less and less investment), not a causal effect.
- **Keen's non-linearity is not identified**: the profit share varied too little. The model keeps k₂ = 8 (value from the literature) and calibrates the slope on the private estimate (0.97).

### 9.3 Phillips curve

Dependent variable: growth of the nominal wage per employed person (%), 1995-2021.

| Equation | Unemployment | Inflation (t-1) | Productivity | R² |
|---|---|---|---|---|
| (a) Linear | +0.33 (t = 0.7) | 0.32 (t = 0.7) | **0.69 (t = 2.2)** | 0.49 |
| (b) Keen form 1/(1−λ)² | −0.05 (t = −0.8), wrong sign | 0.32 | 0.70 (t = 2.2) | 0.49 |
| (c) Check: price Phillips curve, 1992-2024 | +0.10 (t = 1.1) | **0.71 (t = 5.4)** | | 0.58 |

Reading:
- **The Tunisian Phillips curve is flat**: no estimate finds a significant effect of unemployment on wages. This is consistent with institutional wage setting (three-yearly UGTT-UTICA negotiations, administered minimum wage, the SMIG) and with an informal sector that absorbs unemployment.
- **Wages mainly follow productivity** (0.69, significant) and, partly, past inflation.
- **Parameter used**: slope β_u = −0.10 wage point per point of unemployment. This lies within the confidence interval [−0.61; +1.27] and keeps the Goodwin cycle, though very damped. Converted to Keen's form, this gives φ₁ = 0.0033.
- **Consequence for the simulations**: high unemployment barely lowers wages. Adjustment goes through the informal sector, emigration and the exchange rate, not through the formal labour market.

### 9.4 Limits

- Short samples: 28 observations for total GFCF, only 14 for private GFCF (the World Bank no longer publishes the series after 2007).
- The PWT labour share is itself partly imputed for Tunisia.
- These are reduced-form equations, estimated one at a time. A joint estimation of the system (simulated method of moments or CMA-ES) would be more rigorous.

---

## 10. Public sector and private sector (block 15a)

### 10.1 Definition

| | Public sector | Private sector |
|---|---|---|
| **Output** | General government (public wages) + share θ_j of formal industries (public enterprises: STEG 100%, 6% of industry with CPG, GCT and STIR, 2% of construction, 6% of services with Tunisair, Tunisie Télécom, SNCFT and Transtu) + 38% of banks (STB, BNA, BH) | The rest of formal industries + **all of the informal sector** + private banks |
| **Investment** | General government (including desalination and irrigation) + public enterprises (including STEG) | Private firms (including FDI) + household housing |
| **Saving** | General government (revenue − current spending) + retained earnings of public enterprises and banks | Households + private firms + private banks |

Dividends of public enterprises and banks are paid to the State.

The accounting identity is checked at every step (gap of the order of 10⁻¹⁰):

(S_public − I_public) + (S_private − I_private) = current account

### 10.2 The 2024 position and validation

| 2024 (% of GDP) | Model | External source |
|---|---|---|
| General-government investment | 3.6 | 3.6 (World Bank, autumn 2025) |
| General-government saving | −3.4 | −3.3 (revenue 29.0 − current spending 32.3, World Bank) |
| General-government share of GFCF | 23% | 22% (INS 2025) |
| Investment of public enterprises (including STEG) | 1.2 | not published on a consolidated basis |
| Public-sector value added | 22.5% of VA | ≈ 1/5 of employment (EBRD 2019) |
| National saving | ≈ 13.8 | 5.5 (World Bank, % of GNI) |

**Why national saving differs:** the official figure includes a negative change in inventories of −7.4% of GDP. The model has no inventories and imputes this amount to consumption. Saving in the model is therefore higher, but the S − I gap, which gives the current account, is the same.

**Households:** the INS assigns 33% of GFCF to households against 22% in the model, because the INS includes sole proprietors, which the model classifies among (informal) firms.

### 10.3 What the simulations show (`public_prive.png`)

- **The public sector is structurally a net borrower, the private sector a net lender.** The public sector's saving − investment gap is −7% of GDP, and the private sector's +6%. Private saving therefore finances the State, via the banks. This is the crowding-out through bank balance sheets often described in Tunisia.
- **In the baseline, public-enterprise investment falls** from 1.2 to 0.7% of GDP. Two causes: public debt above its threshold curbs their allocations, and STEG's interest charges constrain its investment.
- **The climate shock widens the public deficit by 2 points**, through the energy subsidy and social transfers. The private sector, which invests less, sees its saving surplus rise to 8%. This is the "secular stagnation" pattern at country scale.
- **Adaptation raises public investment to 5.4-6.5% of GDP** without crowding out private investment more than the shock alone, thanks to concessional loans.
- **The credit boom is a private boom**: private-firm investment rises from 7 to 8.5% of GDP, then collapses to 5.7%.

---

## 11. Detailed reporting (`restitution.py`)

`python scenarios.py` also produces the detailed reporting. It can be run alone with `python restitution.py`. The three CSV files cover all scenarios and all years; the charts compare the baseline and the double shock in 2024, 2030 and 2036.

### 11.1 GDP by sector

GDP by production breaks down as follows:

GDP = VA agriculture + VA industry + VA energy and mining + VA construction + VA market services (including banks and informal trade) + VA general government (public wages) + taxes net of subsidies

The identity is checked every year (gap of the order of 10⁻¹⁰). The share of the informal economy is given as well.

| 2024 (% of GDP) | Model | INS via World Bank |
|---|---|---|
| Agriculture and fishing | 11.3 | 9.7 |
| Manufacturing | 13.5 | 14.8 |
| Energy, mining and construction | 7.7 | 7.8 |
| Services (market and government) and net taxes | 67.5 | 67.7 |

### 11.2 Employment and unemployment by category: satellite module

The model computes employment by industry, distinguishing formal employment, informal employment and the civil service. The satellite module allocates these jobs using fixed keys. It does not feed back into the model.

- **Sex**: share of women in each segment (17% in agriculture, 49% in manufacturing, 2% in construction, 28% in market services, 41% in the civil service). These shares come from the ILO (2019) and the INS (2024), adjusted to reproduce women's unemployment in 2024 (21.3%). Women make up 31.1% of the labour force. **Unemployment by sex therefore moves with the sectoral structure of employment**: growth in services and government favours women's employment, while the decline of agriculture weighs on men's.
- **Age**: unemployment of 15-24 year-olds starts at 41% (INS 2024) and moves twice as much as total unemployment. Young people make up about 9% of the labour force (estimate).
- **University graduates**: each segment employs a given share of graduates (50% in the civil service, 35% in formal services, 10% in informal services, etc.). The graduate labour force is assumed to grow 0.8 point a year faster than the total labour force, a pace consistent with 2019-2024. **This assumption matters a lot**: graduate unemployment rises to 30% in 2036 in the baseline, because skilled jobs (civil service, formal services) grow more slowly than the inflow of graduates. With 0.4 point, it would be 26%.
- **Socio-professional categories**: civil service; managers and intermediate occupations in the formal private sector (15% of formal industrial employment, 25% of services, 35% of energy, 8% of construction); clerks and manual workers in the formal private sector; farmers and farm workers; self-employed and undeclared employees outside agriculture. An unemployment rate by occupation is meaningless (an unemployed person has no occupation). The module therefore gives headcounts for each category.
- **Employment and participation rates**: they are expressed relative to the population aged 15 and over, with a constant participation rate of 46% (INS 2024) and 50.7% women (2024 census, RGPH).

| 2024 | Model | INS |
|---|---|---|
| Unemployment, men / women | 14.5% / 21.3% | 13.6% / 21.3% (Q2) |
| Unemployment, 15-24 | 41.2% | 41.0% (Q2) |
| Unemployment, university graduates | 23.4% | 23.0% (Q2) |
| Employment rate, men / women | 54.9% / 22.2% | 55.1% / 25.3% (RGPH 2024) |

Men's unemployment is a little too high, because the model's total unemployment (16.7%) exceeds the survey's (16.0%).

**Undeclared women's work (December 2026).** The labour force survey sees only part of women's work. In addition to measured employment, and without touching official unemployment, the module adds two categories of undeclared women workers. *Agriculture*: women's actual share of farm work is set at 50% ("nearly half", "more than half" according to La Presse, 2026; family helpers, seasonal workers, women reporting themselves as "homemakers"), against 17% in the survey. This represents about 340,000 women in 2025, declining with agricultural employment. *Services*: 45,000 domestic workers (40,000 to 50,000 according to L'Économiste maghrébin); home-based work (sewing, hairdressing, pastry, online sales) is not counted for lack of a source. Result, baseline 2025: women's employment rate of 30.6% instead of 22.2%, participation rate of 36.6% instead of 28.2%, women's unemployment of 16.5% instead of 21.4% if these workers are counted as employed. Sensitivity (2024): with an actual share of 40%, about 200,000 undeclared farm workers and an employment rate of 27.5%; with 60%, about 560,000 and 35.4%. These women mostly work without a contract or social protection. Parameters: `part_femmes_agri_reelle` and `travailleuses_services_non_declarees` in `restitution.py`; results in `restitution_emploi.csv`.

**Limits**: the keys are fixed within each segment. A targeted policy (employment of women, young people or graduates) can therefore only be represented by changing these keys by hand.

### 11.3 Composition of the current account

Current account = goods (raw agricultural products + energy + industrial products) + services + primary income (interest on external debt + FDI dividends + income on reserves) + transfers from Tunisians abroad

The identity is exact by construction.

**Presentation of goods and services.** The model follows the INS customs presentation. The BCT, which applies the 6th Balance of Payments Manual, classifies the processing work of exporting firms as services: it shows TND −30.4 bn for goods and +22.7 bn for services in 2024. The goods + services balance is the same in both cases.

**Calibration.** Part of imported inputs is reclassified as energy (4.6%) and services (13.6%) to reproduce the 2024 goods balance (TND −18.9 bn) and the energy deficit (−10.8 bn). This reclassification does not change total imports.

| 2024 | Model | Source |
|---|---|---|
| Goods balance | TND −19.2 bn (−11.8% of GDP) | −18.9 bn (INS) |
| of which energy | −11.3 bn | −10.8 bn (INS) |
| Services | +9.2 bn | ≈ +8.9 bn (derived from national accounts) |
| Primary income and transfers | +7.2 bn | +5.1 bn (BCT) |
| Current account | −1.7% of GDP | −1.6% (BCT) |

**Note.** In all scenarios, the balance of raw agricultural products worsens sharply: −1.1% of GDP in 2024, −5.3% in 2036 in the baseline. Agricultural capacity declines under the water constraint while food demand rises, and the gap is imported. This is a result of the model's physical constraint. It is probably exaggerated, because the model has neither substitution towards less water-intensive crops nor a response of agricultural investment.

---

## 12. Cash and the cheque law

### 12.1 Data

| | Banknotes and coins in circulation | Source |
|---|---|---|
| End-2024 | TND 22.6 bn (14.1% of GDP) | BCT |
| End-2025 | 26.9 bn (+19%) | BCT |
| 21 August 2026 | 30.0 bn (+16% year on year) | BCT |

The new cheque law, in force since February 2025, caused cheque payments to collapse: between the first half of 2024 and that of 2026, −70% in number and −61% in value. Some transactions shifted to cash.

### 12.2 In the model

- **Balance sheets**: banknotes are an asset of households (60% for H1, 40% for H2, more present in the informal sector) and a liability of the central bank. They count in the wealth that enters the consumption function.
- **Demand for banknotes**: households target a given banknotes/GDP ratio and converge to it in about six months (`beta_cash` = 2). This ratio is set at 14.1% in 2024, 15.9% in 2025 and 16.7% from 2026 (`K_CASH` in `modele.py`). The model thus reproduces TND 26.8 bn at end-2025 and 28.8 bn on average in 2026. The ratio is assumed to stay at that level afterwards; to simulate a return to electronic payments, simply lower it.
- **Mechanism**: a withdrawal of banknotes reduces deposits. Banks make up for it by borrowing more from the central bank, at the policy rate. Households lose the interest on these deposits. The central bank earns the interest on refinancing (seigniorage) and pays it to the State.
- **Effect on the central bank's balance sheet**: without banknotes, its net worth came out at TND 47 bn, an unrealistic figure. It falls to 24 bn, closer to its actual balance sheet, which also shows other liabilities (Treasury account, foreign-currency deposits).

### 12.3 Simulated effects of the cheque law

Comparison with a scenario in which the banknotes/GDP ratio had stayed at its 2024 level:

| | 2026 | 2030 | 2036 |
|---|---|---|---|
| Banknotes in circulation (TND bn) | 28.8 instead of 24.7 | 35.6 instead of 30.2 | 51.7 instead of 43.8 |
| BCT refinancing of banks (TND bn) | +4.0 | +5.0 | +7.0 |
| BCT profits paid to the State (TND bn) | +0.2 | +0.3 | +0.5 |
| Interest received by households on deposits (TND bn) | −0.2 | −0.3 | −0.5 |
| Consumption | −0.1% | −0.1% | −0.1% |
| Real GDP | −0.04% | −0.03% | −0.01% |

In the model, the macroeconomic effect is minimal. The rise in cash mainly shifts interest income from households to the State, and increases banks' dependence on BCT refinancing: without it, banks would become net lenders to the BCT at end-2028; with it, in 2030.

**What the model does not capture** (the law's real effects probably run through these):
- **Trade credit**: the post-dated cheque served as supplier credit and consumer credit. Its disappearance deprives small firms and low-income households of a source of financing.
- **Informality**: more cash transactions make under-reporting easier (VAT, income tax).
- **Bank liquidity**: in the model, banks get all the refinancing they need at the policy rate, without a ceiling. In reality, tight liquidity can make credit dearer or ration it.

The first channel is now included (§ 12.4).

### 12.4 The end of the post-dated cheque as a credit instrument

**Before the reform**, the post-dated cheque served as credit: consumer credit granted by shopkeepers to low-income households, and supplier credit between firms. No official statistic measures the outstanding amount. Two indications exist:
- the ALERT association estimates that 70% of cheques served as credit;
- Ilboursa (Sept. 2026) estimates that TND 18.5 bn of annual cheque flows disappeared without being replaced by bills of exchange, transfers or direct debits. With an average term of two months, this represents about 3.1 bn of outstanding supplier credit (range 2.6 to 3.5 bn).

**In the model (central assumption)**:
- **Credit to low-income households (H2)**: outstanding TND 1.5 bn at end-2024. Spending financed by this credit adds to H2's consumption: when the stock rises, consumption is supported; when it unwinds, consumption falls. From February 2025, 60% of the stock disappears, a quarter of which is replaced by microfinance and bank credit. The unwinding takes about a year. Shopkeepers, who carry this credit, finance it by bank borrowing.
- **Supplier credit**: of the 3.1 bn destroyed, half is offset neither by cash payments nor by bills of exchange. Banks replace a quarter of it, judging by the rise in overdrafts (+0.8 bn) and microfinance (+0.4 bn) between 2024 and 2025. The rest, 1.2 bn, is a cash-flow loss for SMEs. They offset it by cutting investment and inventory spending in 2025 (60% in trade and services, 25% in industry, 15% in construction).

**Simulated effects** (gap to a situation without the reform):

| | 2025 | 2026 | 2027 |
|---|---|---|---|
| Real GDP growth | 0.6% instead of 1.1% | 1.5% instead of 1.1% | 1.0% instead of 0.9% |
| Real GDP level | −0.6% | −0.2% | −0.1% |
| Unemployment | +0.6 point | +0.0 | −0.0 |
| Consumption of low-income households | −1.5% | −0.2% | ≈ 0 |
| Private-firm investment | −10% | −0.3% | ≈ 0 |
| Value added of construction / services | −3.5% / −0.6% | −0.5% / −0.3% | ≈ 0 |

**High assumption** (household credit of TND 3 bn, supplier credit entirely lost): 2025 growth falls to 0% and GDP is 1.1% lower than without the reform. Since observed 2025 growth is 2.5%, the high assumption seems hardly compatible with the data. This is why the central assumption was chosen.

**A transitory shock**: in the model, the reform reduces the stock of credit once and for all. Once this unwinding is over, demand returns to its level. Lasting losses, such as failures of small firms or a rise in informality, are not represented.

**To test other assumptions**: change `credit_cheque_menages` and `credit_cheque_entreprises` in `donnees_tunisie.py`, or `tc_cut`, `tc_repl` and `tc_F_net` in `parametres()`. To simulate a situation without the reform, set `reforme_cheque` to 0 in the assumptions.

---

## 13. The 2025 cases: the olive-oil group and the brokerage firm TSI

### 13.1 What is established and what is alleged

No one has been tried in these two cases; the executives implicated are abroad and investigations are ongoing. The "Ponzi scheme" labels come from the press and the ALERT association. For the olive-oil group, the press mainly describes concentrated lending and sales at cut prices rather than a Ponzi scheme in the strict sense.

| | Olive-oil exporting group | Brokerage firm TSI |
|---|---|---|
| Disclosure | Report of BH Bank's statutory auditors, April 2025 | CMF (market regulator) press releases, April 2025 |
| Established amounts | TND 450.7 m of exposures at BH Bank (≈ 33% of its capital, above the 25% limit per group); TND 70 m at Banque Zitouna | Executive's licence withdrawn; court-appointed administrator named in May 2025 |
| Estimated amounts | Total liabilities above €180 m, including unpaid cheques to suppliers (Italia Oggi) | TND 250 to 400 m of losses for savers (press) |
| Reported mechanism | Concentrated loans, export sales below reference prices, departure of the executive | Unsecured commercial paper, promised returns above 10% a month, funds diverted to related companies |

**What is known of the aftermath**: BH Bank cut its 2024 profit from TND 108 m to 70.4 m. In 2025, it booked TND 326 m of provisions (olive oil and property development) for a profit of 39.8 m. Its solvency ratio nevertheless rose from 14.4% to 15.8%, above the 10% minimum. Its classified-loan ratio reached 20.6%. No public recapitalisation was needed.

### 13.2 In the model

Both cases are included in the baseline (central assumption), like the cheque reform. Two variants allow comparison: `sans_scandales` (counterfactual) and `scandales_severe`.

| Channel | Central assumption | Severe assumption |
|---|---|---|
| Bank losses on agri-food (2025) | TND 0.33 bn: 60% loss at BH Bank, 80% at Zitouna | 0.72 bn: total losses, plus 0.2 bn of other hidden exposures |
| Knock-on defaults of suppliers and farmers | 0.1 bn | 0.3 bn |
| Losses of TSI savers (wealth of well-off households) | 0.3 bn | 0.4 bn |
| Unpaid cheques to farmers (wealth of low-income households) | 0.16 bn | 0.16 bn |
| Greater bank caution (capital required before lending) | +1 point in 2025-2026 | +2.5 points in 2025-2027 |

Bank losses reduce bank capital and the debt of defaulting borrowers. Savers' losses durably reduce the wealth that enters the consumption function. Greater bank caution tightens credit rationing.

### 13.3 Results

| Gap to the counterfactual without the cases | Central assumption | Severe assumption |
|---|---|---|
| Real GDP 2025 / 2027 | −0.02% / −0.02% | −0.03% / −0.08% |
| Banking-system capital-to-loans ratio, end-2026 | −0.2 point (11.3% instead of 11.5%) | −0.6 point (10.9%) |
| Outstanding credit 2027 | −0.4% | −1.1% |
| Private-firm investment 2027 | ≈ 0 | −1.6% |
| Unemployment, maximum gap | +0.02 point | +0.07 point |
| Public recapitalisation | none | none |

Even combined with the double monetary and energy shock, the severe assumption does not push the system's capital ratio below 10.5%. The model's recapitalisation threshold (6%) is never reached.

### 13.4 Reading

- **No systemic risk at the macroeconomic level.** Bank losses represent 3 to 8% of the system's capital (TND 13 bn) and savers' losses 0.2% of GDP. BH Bank's path in 2025 confirms this.
- **The real risk is concentrated**, in three areas the aggregate model does not see:
  - the concentration of public banks' lending on a few groups;
  - the supervision of market intermediaries;
  - the financing of the olive-oil collection chain, which relied on cheques and on a few large exporters.
- **Future olive-oil output** depends first on rain (the model projects a record harvest for 2025/26) and on world prices. These fell by 46% between September 2024 and September 2025, for global reasons unrelated to the cases. The cases mainly weigh on the cash flow of farmers and collectors and on export marketing. In the model, agricultural capacity depends on water and land, not on financing: this effect therefore does not appear. To represent it, an olive-oil chain with its own financing constraints would have to be singled out.

---

## 14. External-debt repayment schedule and real-time simulator

### 14.1 The State's external debt line by line (`dette_exterieure.py`)

The State's external debt at end-2024 (TND 62.4 bn) is no longer repaid according to a smoothed rule, but according to its contractual schedule:

| Line | Outstanding end-2024 | Rate | Repayment |
|---|---|---|---|
| Bonds: USD 1 bn (Jan. 2025), EUR 700 m (July 2026), USD 150 m (2027); samurai JPY 30, 15, 20 and 30 bn (2027, 2030, 2031, 2033) | TND 7.9 bn | 1% to 8.25% | bullet at maturity |
| IMF | TND 5.3 bn | ≈ 5.5% | 2025-2029 |
| Afreximbank 2022, 2023, 2024 | TND 4.8 bn | 5.51% to 10.28% | 2025-2029 |
| Other multilaterals (WB, AfDB, EIB, EU…) | TND 31.9 bn | 3.3%, of which 44% floating | 15 years |
| Bilateral | TND 12.4 bn | 1.5% | 20 years |

The floating-rate share follows the scenario's world rates. New borrowing is endogenous. The State refinances abroad 55% of contractual repayments, as in 2024 (TND 6.5 bn disbursed for 11.8 bn of principal repaid), within the limit of market access. Their rate equals the world rate plus half the country risk premium. The rest is financed on the domestic market and from reserves.

Assumptions and sources are detailed in the document "Dette extérieure de la Tunisie : maturités, coûts et échéancier 2026-2036" (Tunisia's external debt: maturities, costs and repayment schedule 2026-2036).

### 14.2 The simulator (`app/simulateur.html`)

The simulator runs the model in the browser and recomputes all results at every setting change (about 25 ms per scenario). Just open the file, with no installation or connection. It includes:

- **an assumptions panel**: a starting scenario, a start year and some twenty sliders (world rates, risk premium, gas and oil prices, tourism, FDI, rain, renewables, desalination, concessional financing, energy tariffs, subsidy cap, external refinancing, banknotes in circulation, and four behavioural parameters);
- **a Ravel-style pivot table**: the Scenario, Indicator and Year dimensions are dragged between rows, columns and the filter. A year placed in the filter can be reduced (mean, sum, minimum, maximum). The table shows levels, gaps or gaps in %, coloured according to whether the gap is favourable or not, and can be copied into Excel. "Add to table" ("Ajouter au tableau") freezes the current scenario to compare it with others;
- **charts** for some fifty indicators, to choose from;
- **the external-debt repayment schedule** of the current scenario;
- **the equations and parameters**: the model's 138 equations in mathematical notation, in 20 blocks (from world prices to stock-flow consistency), with under each block its parameters, their meaning and their value. Parameters changed by the sliders appear in green. An index lists the 237 parameters, a search filters everything, and each equation can be copied as LaTeX.

**How it is built.** The 2024 calibration is done in Python (`exporter_etat.py` writes `app/etat_initial.json`). The quarterly dynamics are translated into JavaScript (`app/moteur.js`). `node app/verifier_moteur.js` checks that both versions give the same results on the thirteen scenarios: the maximum relative gap is 10⁻¹². After any change to `modele.py` or to the data, rerun `python exporter_etat.py`, then `python app/construire.py`, then the check. Any change to the dynamics must be carried over to `moteur.js`. The equations displayed are written in LaTeX in `app/equations.py` and converted to MathML by pandoc at build time; a subset of the Latin Modern Math font (`app/lmmath.woff`, 48 KB) is embedded for identical rendering on all machines. Any change to the dynamics must also be carried over there.

**Limit.** Behavioural parameters changed in the simulator do not rerun the calibration. Their effect starts in 2024, so the starting year may depart slightly from the data.

---

## 15. MOSAIC-K 2031 variant: the cheque law strictly enforced (`modele_2031.py`)

### 15.1 What changes

In the main model, the 2024 cheque law removes only 60% of post-dated-cheque credit to households, and a quarter of that loss is replaced: the target stock stays at 55% of its pre-law level. The post-dated cheque therefore implicitly continues to finance consumption. The law forbids this use. The variant corrects this point:

- **cheque credit to households dies out** in 2025 (`tc_cut = 1`, `tc_repl = 0`);
- **cheque-based supplier credit between firms disappears** without implicit compensation: SMEs cut investment in 2025 to rebuild their cash (TND 1.55 bn instead of 1.16 bn);
- **the credit need left open is covered only by formal credit**, booked on bank balance sheets: microfinance, bank consumer credit and instalment payment for low-income households (new stock `CS`, with a rate equal to the loan rate + 7 points, losses of 3% a year that rise with unemployment, and use of bank capital); overdrafts and discounting for firms (bank credit that pays suppliers earlier). For lack of data, microfinance is grouped with the banks;
- **the horizon is cut to 2024-2031**.

Three substitution regimes are compared:

| Regime | Households: share of former need covered by formal credit | Firms | Measures |
|---|---|---|---|
| No substitute (lower bound) | 0% | 0% | none |
| Observed substitution (variant's baseline) | 25% | 25% of the lost supplier credit refinanced by banks | observed rise in overdrafts (+0.8 bn) and microfinance (+0.4 bn) between 2024 and 2025 |
| Remedies, from 2027 | 70% | 25%, then catch-up in 2027 of half the deferred investment | guarantee fund covering 50% of losses, margin cut by 2 points, regulated bank instalment payment, factoring and electronic bills of exchange for SMEs |

All scenarios of the main model are rerun under the strict law (observed substitution), plus `loi_sans_substitut`, `loi_remedes` and `double_remedes` (double monetary and energy shock with the remedies). The main model is not modified: the new mechanisms are inactive in it.

### 15.2 Results (`loi_cheque_2031.png`, `resultats_2031.csv`)

| | Main model | Strict law, no substitute | Strict law, observed substitution | Strict law + remedies |
|---|---|---|---|---|
| Growth 2025 | 0.59% | 0.15% | 0.38% | 0.38% |
| Growth 2027 | 1.11% | 1.18% | 1.14% | 1.49% |
| Cumulative growth 2025-2031 | 7.9% | 7.8% | 7.9% | 7.9% |
| Unemployment 2025 | 17.1% | 17.5% | 17.2% | 17.2% |
| Consumption of low-income households 2025 (gap to main model) | – | −0.9 bn | −0.6 bn | −0.6 bn |
| Unmet credit need end-2031 | 1.0 bn | 2.2 bn | 1.7 bn | 0.8 bn |
| Cumulative cost of the public guarantee 2027-2031 | – | – | – | 0.08 bn |

What the simulations show:

1. **The shock is concentrated in 2025.** Strictly enforced, the law costs 0.2 point of growth in 2025 compared with the main model, and 0.4 point if no formal credit had taken over. Unemployment rises by 0.1 to 0.3 point.
2. **It does not change the trend.** The disappearance of a stock of credit is a level shock: credit-financed spending falls once, then growth resumes (2026 is even a little stronger, through a base effect). Cumulative growth over 2025-2031 is the same in all cases.
3. **The lasting effect is social.** At end-2031, TND 1.7 bn of low-income households' credit need remains unmet in the observed regime (2.2 bn without a substitute). The formal credit that replaces it costs about 15% a year.
4. **The remedies act on timing and access, not on the trend.** They add 0.4 point of growth in 2027, then take away 0.2 in 2028, when households start repaying. They bring the unmet need down to 0.8 bn at a small public cost (0.08 bn of guarantee over five years) and a barely reduced bank solvency ratio (−0.1 point). They matter more in a crisis: with the double shock of late 2026, they raise 2027 growth from −0.2% to 0.2% and cumulative growth from 8.0% to 8.5%.

**Limits.** The pre-law need is measured by the estimated stock of TND 1.5 bn at end-2024, indexed on GDP: this is a central assumption, the high one being 3 bn (§ 12). Firms are treated by a one-off shock to investment in 2025, not by a permanent stock of trade credit. Households that lose access to credit do not cut consumption further out of precaution. These three choices tend to underestimate the cost of the law.

### 15.3 Usage

```
py modele_2031.py                       (writes resultats_2031.csv and loi_cheque_2031.png)
py exporter_etat.py --2031              (then py app\construire.py to rebuild app\simulateur_2031.html)
node app\verifier_moteur.js --2031      (checks the JavaScript engine against Python)
```

`app/simulateur_2031.html` is the same simulator, cut to 2031, with an indicator theme "Credit and post-dated cheques" ("Crédit et chèque post-daté": consumption of low-income households, cheque credit, formal credit, unmet need, rates, guarantee, investment) and three "Cheque substitutes" sliders ("Substituts au chèque"): share of need covered, public guarantee, margin cut.

---

## 16. Steve Keen's ideas (`keen.py`, November 2026)

Seven ideas drawn from Steve Keen's courses (Money, Macroeconomics, Finance, the Cobb-Douglas error) and from *Money from First Principles* have been included. The main model, the 2031 variant and both simulators contain them; the JavaScript engine reproduces Python to within 1e-12 and accounting consistency is still checked to 1e-9. `python keen.py` writes `resultats_keen.csv` and `keen.png`.

| # | Keen's idea | What changes in MOSAIC-K |
|---|---|---|
| 1 | New credit is part of demand: banks create money by lending (Moore tables, BOMD versus loanable funds) | New stock of **consumer credit to wage earners** (TND 15.8 bn at end-2024; housing credit becomes 13.6 bn): it follows income, falls with unemployment and when banks lack capital, and its change adds to spending. New indicators: new bank credit (% GDP) and the **credit impulse** (its change). The "credit boom" scenario also loosens consumer credit. |
| 2 | A deficit financed by the central bank creates ("fiat") money without crowding out private credit | The fixed rule (10% of new debt bought by the BCT) is replaced by the **direct financing voted in budget laws**: 7 bn in 2024 and 2025, 11 bn in 2026, 9.8 bn in 2027 (draft budget law), then 9.8 bn a year. Scenario `sans_financement_bct`: the Treasury finances itself on the market from 2027. |
| 3 | Energy is not one factor among others: without it, neither labour nor capital produces (critique of Cobb-Douglas) | Imported gas and fuels are paid in foreign currency: when reserve cover falls below 2.5 months, they are **rationed** (up to 20% at the 1.5-month floor) and the production capacity that depends on them falls accordingly. |
| 4 | Asset prices follow the **acceleration** of credit | The property price grows with inflation and the acceleration of mortgage credit (in points of GDP per year); wage earners' housing investment in turn follows the real price increase. |
| 5 | Phillips's (1958) curve has three factors: the level of employment, its change, the cost of living | Term added: the change in the employment rate accelerates wages. On Tunisian data (1995-2021), the coefficient has the wrong sign and is not significant (t = 0.58); as for the level, the model uses −0.1 wage point per point of annual rise in unemployment, within the 95% confidence interval (`estimation.py`). |
| 6 | Inflation has three causes (Kalecki): mark-ups, nominal wages, productivity; plus imported energy | **Inflation decomposition**: wages, productivity, mark-ups, import prices and other (administered tariffs, VAT, informality). In the baseline, wages contribute 4 to 5 points, productivity subtracts 0.7 to 0.9, mark-ups fall (−0.7 to −1 point), import prices add 0.8 to 1 point. |
| 7 | Austerity can trigger a crisis; a counter-cyclical State prevents the economy from being trapped in a debt crisis (Keen; Costa Lima et al. 2014) | Scenarios `austerite` and `contracyclique` (from 2027), alone or after the double shock. Austerity: real public purchases −3% a year down to −15%, public investment −1 point of GDP, hiring freeze, doubled consolidation, end of BCT financing. Counter-cyclical: transfers that grow exponentially with unemployment, financed by the BCT. |

**Results (2025-2036, after recalibrating credit and adding firms' foreign-currency purchases on the parallel market, December 2026, §§ 18-19)**

| Scenario | Average growth | Unemployment 2031 | Inflation 2036 | Public debt 2036 | Dinar 2036 (TND/USD) |
|---|---|---|---|---|---|
| Baseline | 1.2% | 17.0% | 7.1% | 102% | 4.0 |
| No BCT financing | 1.2% | 17.0% | 7.1% | 103% | 4.0 |
| Austerity | 1.0% | 18.2% | 6.4% | 94% | 3.9 |
| Counter-cyclical State | 1.4% | 15.8% | 7.3% | 120% | 4.1 |
| Double shock | 1.0% | 17.3% | 8.0% | 105% | 5.1 |
| Double shock + austerity | 0.8% | 19.0% | 7.7% | 95% | 4.5 |
| Double shock + counter-cyclical State | 1.4% | 15.3% | 10.4% | 113% | 7.2 |

What the simulations show:

1. **How the deficit is financed changes little.** Without BCT facilities, the Treasury borrows from the banks and growth is identical; debt is a little heavier (103% against 102%) because Treasury bills bear interest. This is Keen's thesis: there is no crowding out through "loanable funds".
2. **Austerity reduces debt at the cost of growth.** Debt falls by 8 points of GDP in 2036, but growth loses 0.2 point a year, and unemployment rises by 1.2 points in 2031. After the double shock, it turns a slowdown into a recession (−2.5% in 2027).
3. **The counter-cyclical State reduces unemployment, but Tunisia runs into the foreign-exchange constraint.** It lowers unemployment by one to two points. In a closed economy, Keen shows that it avoids the crisis; here, after a double shock, BCT-financed transfers raise imports, reserves melt (1.9 months of imports at the low point), imported energy is rationed, firms turn to the parallel market and the dinar falls to 7.2 TND/USD in 2036, against 5.1 without this policy (inflation of 10%). The limit is not financing, but foreign currency.
4. **The credit boom ends in crisis.** In the Minsky scenario, new credit exceeds 8% of GDP, property prices are 20% higher in 2036, then credit collapses in 2031 (−9.9% of GDP) and growth falls to −4%.
5. **Energy rationing slows recovery after an exchange-rate shock.** In the severe monetary shock, 13% of imported energy is missing in 2028-2029 and growth falls to 0.4% two years in a row. Since capacity is not fully used at that point, output does not collapse; the constraint bites harder when demand stays strong, as with the counter-cyclical State after the double shock.

**Limits.** The new parameters (consumer credit, effect of credit acceleration on prices, energy rationing, response of transfers to unemployment) are calibrated, not estimated, for lack of suitable Tunisian series. 2025 credit remains underestimated (see § 18).

**Not included**: the critique of the capital asset pricing model (the model has no stock market), the critique of aggregate demand (no maximising consumer) and Keynes's Bancor (reform of the international system, beyond Tunisian levers).

---

## 17. Basil Moore's test: is money endogenous in Tunisia? (`test_moore.py`)

Basil Moore (*Horizontalists and Verticalists*, 1988) argues that loans make deposits, that the central bank sets the interest rate but not the quantity of money, and that causality runs from credit and costs to money, not from money to inflation. `python test_moore.py` tests these claims with Granger tests on Tunisian annual series 1990-2024 (IMF broad money, credit to the private sector, inflation, nominal wage per employed person), with 1 and 2 lags and dummies for 2011 and 2020. It writes `test_moore.json` and `test_moore.png`.

| Relation tested | Moore predicts | Result (p-value, 1 / 2 lags) |
|---|---|---|
| Money → inflation | no | **no** (0.80 / 0.80; 0.73 / 0.85 controlling for credit; same with inflation in differences) |
| Credit → money | yes | not detected (0.26 / 0.62) |
| Money → credit | no | no at 5%, borderline at 2 lags (0.13 / 0.05) |
| Inflation → credit | yes, positive | **yes, but negative** (0.07 / 0.03); not significant with inflation in differences |
| Wages → money, credit, inflation | yes | no (short sample, 1995-2022) |

**Reading.**

1. **The monetarist thesis is rejected**: money growth never helps predict inflation. Tunisian inflation comes from costs (wages, import prices, tariffs), as the model assumes (§ 16, Kalecki decomposition).
2. **The credit → money link does not show in annual data**, for two reasons. It is simultaneous (a loan creates its deposit the same day) and Granger tests only see lagged effects. Above all, Tunisian money has sources other than private credit: the correlation between the two growth rates is only 0.11. Between 2019 and 2024, private credit explains only 47% of the rise in broad money (72% in 2000-2010, 88% in 2010-2019): the rest comes from claims on the State and foreign assets.
3. **Credit slows after an inflation surge**, which pure horizontalism does not predict: this is the BCT's reaction (rate rises of 2018-2023, restrictions on consumer credit) and rationing by banks, which "structuralist" post-Keynesians add to Moore. The result is not robust to differencing inflation.

**What is included in the model.** The **counterparts of broad money**, an exact identity of the consolidated balance sheet of the banks and the BCT: M2 = credit to the private sector + claims on the State + foreign assets − capital and other items. They are computed in Python and in both simulators (theme "Credit, money and budget (Keen)", "Crédit, monnaie et budget (Keen)": M2 in % of GDP, share of each counterpart in the year's money creation), and appear in the Equations tab.

**Impact.** The test validates the model's three structural choices: cost-determined prices with no monetary channel, endogenous money, exogenous policy rate. No behavioural equation is changed. It did, however, reveal a calibration gap: private credit supplied only 8% of money creation in 2025-2031 in the baseline, and fell from 73% to 54% of GDP by 2031. The recalibration of § 18 corrects this.

**Limits.** About thirty annual observations give the tests little power; inflation is at the edge of non-stationarity (ADF −2.2). Monthly BCT series (M3, loans, net claims on the State, money-market rates) would allow causality to be tested at the horizon where Moore places it.

---

## 18. Recalibration of private credit and the role of the parallel market (December 2026)

### 18.1 The recalibration

**The diagnosis.** In the model, outstanding loans to firms stagnated around TND 88-90 bn: industry self-financed its investment and repaid every year, and new loans only offset write-offs. Private credit grew only 1% a year. BCT data show +2.8% in 2024 and +3.1% in 2025, driven by **short-term** credit: +5.8% for short-term business loans in 2025, including +13.2% for trade bill discounting, against +0.7% for medium and long term.

**What was missing is Moore's mechanism**: production costs drive the demand for credit. Two changes:

- **Working-capital credit.** Half of loans to firms (discounting, cash facilities, pre-financing) follows each industry's nominal turnover. New credit adds to the financing need and ends up as deposits of suppliers and employees: loans make deposits. Its real cost for firms is the gap between the loan rate and the deposit rate.
- **Housing credit.** Its amortisation is calibrated on initial growth of 1% (no longer on nominal GDP growth), since housing loans fell in 2025.

| Baseline | Before | After | Data |
|---|---|---|---|
| Annual private credit growth, 2026-2031 | 1.0 to 1.4% | 2.5 to 3.4% | 2.8% (2024), 3.1% (2025) |
| Private credit / GDP in 2031 | 54% | 60% | 73% in 2024, falling |
| Share of private credit in money creation, 2025-2031 | 8% | 17% | 19% (2023), 23% (2024); 47% on average 2019-2024 |

**Impact on the real economy: small.** Working-capital credit inflates both sides of balance sheets (loans and deposits) without financing new spending. Growth, unemployment and inflation change by at most 0.1 point in the baseline; only the cost of credit weighs a little on profits. 2025 credit remains underestimated (+0.1% against +3.1%): the model writes off in 2025 the claims of the 2025 cases and the supplier-credit loss linked to the cheque law, which banks in reality keep on their balance sheets as classified loans.

### 18.2 Is the parallel foreign-exchange market affected?

**Little.** Working-capital credit stays in dinars, inside the banking system; it creates no extra demand for foreign currency. In the baseline, the premium, the share of remittances diverted and foreign currency held outside banks are unchanged to within 0.1 point. In the shocks, the recalibration slightly improves the current account from 2031, and the 2036 parallel premium is lower (severe monetary shock: 4.5% instead of 6.2%; double shock: 6.7% instead of 8.5%).

### 18.3 Does it act as an adjustment variable?

**Yes, on the foreign-exchange market.** The official exchange rate is managed by the BCT: it adjusts only slowly to reserve losses. When official foreign currency is scarce, the parallel market adjusts, through prices and quantities:

1. **the premium rises** with the fall in reserve cover and with unmet parallel demand;
2. **it diverts migrants' remittances** away from the banking circuit (the diverted share follows the premium);
3. **this foreign currency finances suitcase trade and hoarding** by informal households; the surplus is sold back to the banks;
4. demand that finds no parallel foreign currency **shifts to formal imports**.

| Scenario | Maximum premium | Share of remittances diverted (max.) | Foreign currency captured outside banks in 2029 (TND bn) |
|---|---|---|---|
| Baseline | 8.1% (2027) | 24% | 3.1 |
| Double shock | 22.5% (2028) | 39% | 5.1 |
| Severe monetary shock | 36.0% (2029) | 52% | 8.8 |
| Double shock + counter-cyclical State | 34.8% (2029) | 51% | 8.6 |

(Figures after adding the firm channel, § 19.)

This role has a cost: by capturing remittances, the parallel market **deprives official reserves** of the foreign currency they most lack at the time of the shock, which worsens the fall in cover and the rationing of imported energy (§ 16). With the counter-cyclical State, which supports demand, the premium stays the highest and most persistent (still 11% in 2036): foreign currency outside banks stays the most abundant. Informal households also accumulate foreign currency during the crisis: up to TND 16 bn in 2036 in the severe shock, a hoard that returns only slowly to the banks.

**It now appears explicitly** in `modele.py` (outputs `PAR`), in both simulators (theme "Parallel foreign-exchange market", "Marché parallèle des devises": premium, share of remittances diverted, remittances diverted, foreign currency captured outside the banking system, foreign currency held outside banks, suitcase trade, unmet demand), in the Equations tab (parallel-market balance) and in `marche_parallele.png` (`python keen.py`).

Informal employment plays a comparable role on the labour market: its share rises when formal employment falls (§ 3, employment block).

**Limit removed (§ 19).** In the first version, only suitcase trade went through the parallel market. Firms rationed on the official market now also buy foreign currency there for their imports.

## 19. Rationed firms, dashboard by theme and diagram of the paradigm (December 2026)

### 19.1 Rationed firms buy their foreign currency on the parallel market

When reserve cover falls below 3 months of imports (`cov_rat`), the BCT and the banks ration firms' access to official foreign currency. The rationed share of their imported inputs rises linearly up to 30% (`k_rat`) at the cover floor. These firms buy the missing foreign currency on the parallel market, within the limit of the currency available there (diverted remittances minus suitcase trade); the rest is not served.

- **Cost**: the premium paid adds to industries' unit cost in proportion to their imported inputs, and passes into prices through the Kalecki mark-up.
- **Income**: this premium is income for informal money changers (informal households), which keeps the accounts consistent.
- **Reserves**: foreign currency bought by firms is no longer sold back to banks; in return, demand for official foreign currency falls by the same amount.

| Scenario | Maximum premium | Foreign currency bought by firms (max., TND bn/yr) | Extra cost (max., TND bn/yr) | Share of imported inputs rationed (max.) |
|---|---|---|---|---|
| Baseline | 8.1% | 0 | 0 | 0% |
| Double shock | 22.5% | 3.4 | 0.8 | 10% |
| Severe monetary shock | 36.0% | 6.5 | 2.3 | 23% |
| Double shock + counter-cyclical State | 34.8% | 6.1 | 2.1 | 21% |

**The parallel market acts as a safety valve for official reserves.** In the severe monetary shock, reserves no longer fall to the floor (1.8 months at the low point instead of 1.5) and emergency financing disappears. The official dinar depreciates less (6.6 TND/USD in 2036 instead of 7.7), and so does inflation (8.9% in 2036 instead of 10.2%). On the other hand, the extra cost weighs on margins and employment: 2031 unemployment is 0.6 point higher and average growth loses 0.2 point. The baseline is not affected, because cover there stays above 3 months.

The channel is reproduced in the simulator (indicators "Foreign currency bought on the parallel market by firms", "Extra cost", "Rationed share") and described in the Equations tab.

### 19.2 Dashboard by theme

The "Dashboard" tab ("Tableau de bord") of both simulators now groups the charts by mechanism, each under a header that sums up its logic: activity and employment, prices and inflation (Kalecki), money and credit (Moore), external constraint, parallel foreign-exchange market, public finances, physical constraints (energy, water), and the cheque law in the 2031 variant. Themes can be collapsed; a "Your selection" section ("Votre sélection") still lets the user pick indicators freely.

### 19.3 The model's paradigm (`paradigme.png`, "Paradigm" tab)

The diagram reduces the 124 equations to their feedback loops, in nine blocks:

- **Goodwin-Keen real cycle (green)**: demand → output → employment → wages (Phillips) → profit share → investment (κ(π)) → demand. Rising employment erodes profits, which slows investment: the cycle is endogenous.
- **Minsky debt (blue)**: investment not covered by profits is financed by credit; debt adds to its burden, which eats into profits. The loop amplifies the real cycle.
- **Moore's endogenous money**: credit creates deposits, at the policy rate set by the BCT plus a margin; money has no causal effect on inflation (§ 17).
- **Kalecki prices**: mark-up on wage and import costs; inflation feeds back into wages through indexation.
- **External constraint and parallel market (red)**: demand raises imports and lowers reserves; rationing raises the premium, which diverts migrants' remittances and further reduces reserves. Rationed firms pay the extra cost, which passes into prices.
- **State and BCT** (stabilisers, direct financing), **physical resources** (water, energy, capacity) and the **informal economy** complete the diagram.

The diagram is described in `app/paradigme.py` (nodes, signed links, positions) and drawn by Graphviz: `python app/paradigme.py` writes `paradigme.png` and `app/paradigme.svg`, which `app/construire.py` inserts into the "Paradigm" tab ("Paradigme"; light or dark theme colours, "Enlarge" button).

## 20. The Tunis Stock Exchange (BVMT) and the TUNINDEX (`bourse.py`, December 2026)

### 20.1 Data

| | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| TUNINDEX at year end | 8,751 | 9,954 (+13.75%) | 13,450 (+35.1%) | 19,751 on 2 December (+46.8%) |
| Market capitalisation (TND bn) | 24.5 | 26.5 | 34.7 | 39.5 end-February |
| Earnings of listed companies (TND bn) | 2.7 | 3.1 | 3.3 (+7.2%) | 3.6 estimated (H1: +7.7%) |
| Dividends paid the following year (TND bn) | 1.38 | 1.57 | 1.73 | |
| P/E (price / earnings) | 8.9 | 8.5 | 10.5 | 12.7 end-February; 13.4 estimated end-2026 |

The TUNINDEX hit its record (21,691 points) in July 2026. Foreigners hold about 19% of market capitalisation, and the financial sector accounts for more than half of it. The stock exchange finances firms very little: TND 1.45 bn raised by 41 IPOs from 2008 to 2025, or 80 million a year, and no IPO in 2023 or 2024. Corporate bonds (about TND 1.25 bn in 2025) are mainly issued by banks and leasing companies.

### 20.2 The stock-market block

- **Fundamental value.** Earnings of listed companies are a fixed share of the net earnings of the model's private firms and banks, calibrated on 2024. They are observed up to 2026, then move like the model's.
- **Fundamental P/E.** The equilibrium P/E (12 at 2024 rates and risks, an adjustable assumption) falls when the required return rises, with a semi-elasticity of 20 (Gordon formula). The required return follows:
  - the Treasury-bill rate, which rises with public debt;
  - unemployment;
  - the parallel-market premium (exchange-rate risk);
  - in the opposite direction, excess liquidity, i.e. growth of M2 beyond nominal GDP. This is Keen's idea: created money inflates asset prices. It is consistent with Moore's test (§ 17), which shows that money does not cause goods-price inflation.
- **Prices.** The observed TUNINDEX is imposed up to end-2026. The gap to fundamental value that it reveals (a 26% discount at end-2023 and 35% at end-2024, a 17% premium at end-2026) then closes with a half-life of 3 years. Prices reach their target in about six months.
- **TUNINDEX.** It is a total-return index: it grows like prices plus the dividend yield, which explains why it rises faster than capitalisation (+13.75% against +8.2% in 2024).
- **Contribution to the economy**, while staying stock-flow consistent:
  - equity raised, subscribed by households out of their deposits, replaces bank credit and follows valuation (IPO window);
  - Tunisian savers' portfolios support their consumption (2 millimes per dinar per year);
  - dividends, already counted in the income of households, the State and the rest of the world, are singled out for listed companies.

### 20.3 TUNINDEX projections

| Scenario | End-2027 | End-2028 | End-2030 | End-2036 | End-2036, at 2024 prices | P/E end-2036 |
|---|---|---|---|---|---|---|
| Baseline | 20,100 | 20,500 | 22,400 | 39,700 | 19,200 | 8.0 |
| Double shock | 15,000 | 13,600 | 19,400 | 44,600 | 17,800 | 7.7 |
| Severe monetary shock | 17,700 | 15,000 | 23,000 | 72,000 | 24,300 | 8.9 |
| Austerity | 18,100 | 17,700 | 20,600 | 44,200 | 21,900 | 8.1 |
| Double shock + counter-cyclical State | 16,400 | 14,200 | 20,100 | 68,500 | 21,300 | 7.3 |
| Credit boom (Minsky) | 19,800 | 20,200 | 22,200 | 37,200 | 16,900 | 7.7 |

**Sensitivity of the baseline** (end-2028 / end-2036):
- equilibrium P/E of 10: 19,400 / 35,900;
- equilibrium P/E of 14: 21,500 / 43,400;
- gap closed in 1 year: 19,400 / 39,800; in 6 years: 21,000 / 40,300;
- equity risk premium one point higher: 19,200 / 35,600.

What the simulations show:

1. **The 2025-2026 rise is largely explained.** It combines three elements: a catch-up from the 2023 discount, the cut in the policy rate (8% to 7%) and excess liquidity, with BCT financing of the State and money growing faster than GDP. A 17% premium remains at end-2026.
2. **In the baseline, the index marks time in 2027-2028 (20,000 to 20,500 points), then rises about 10% a year**: earnings grow 6 to 7% a year in nominal terms, and reinvested dividends add to this. In real terms, the index stagnates until 2030.
3. **The P/E falls from 13.4 to 8 in 2036.** The Treasury-bill rate rises with public debt (102% of GDP in 2036), excess liquidity dries up and the premium disappears. Public debt thus weighs on stock-market valuation.
4. **External shocks make the index fall 25 to 30% in 2027-2028.** Unemployment and the parallel-market premium raise the risk premium. After an exchange-rate shock, the nominal index rebounds strongly: equities protect against inflation and depreciation, and depreciation raises exporters' earnings. In real terms, the rebound is more modest.
5. **The stock exchange's contribution to the economy remains small**, compared with a model with no wealth effect or equity raising:
   - equity raised covers 0.6 to 1.4% of private investment;
   - bank credit to firms is lower by TND 0.35 bn in 2027 and 1.1 bn in 2036;
   - the wealth effect adds at most 0.5 bn of consumption a year and 0.13 point to real GDP (2027);
   - dividends paid by listed companies rise from 1.5 bn in 2024 to 3.6 bn in 2036, and Tunisian savers' capital gains reached about TND 10 bn in 2026.

The stock exchange appears in both simulators:
- "Tunis Stock Exchange (BVMT)" theme of the dashboard;
- 2036 TUNINDEX among the key indicators;
- three sliders: equilibrium P/E, half-life of the gap, equity risk premium;
- Equations tab ("Tunis Stock Exchange" block);
- diagram of the paradigm (asset prices fed by liquidity);
- `bourse.png` and `resultats_bourse.csv` (`python bourse.py`).

The wealth effect barely changes the other results: at most 0.2 point on 2036 inflation or the exchange rate. The tables of §§ 16 to 19 take it into account.

**Limits.**
- **Assumptions not estimated.** The equilibrium P/E and the speed at which the gap closes are assumptions, and the sensitivity above shows their reach. Sensitivity to liquidity is calibrated, for lack of a series long enough to estimate it.
- **Earnings.** Earnings of listed companies follow the model's, which does not distinguish listed from unlisted firms.
- **What is not modelled.** Foreigners make no portfolio flows; they only benefit from the revaluation of their shares. Listed government and corporate bonds are not singled out. Investment does not react to share prices (no Tobin's q), in line with Keen and because the stock exchange finances Tunisian firms very little.

## 21. Visualising, characterising and preventing crises (MOSAIC-K 2031, December 2026)

The simulator of the 2031 variant has a "Crises" tab. The indicators, rules and random shocks are in the common engine (`modele.py`, `app/moteur.js`, checked against each other, shocks and rules included); `crises.py` and `app/crises_mc.js` produce the README's figures and simulations.

### 21.1 Visualising: phase diagrams

Four diagrams plot one variable against another, quarter by quarter (`crises_diagnostic.png` and "Crises" tab):
- **Goodwin cycle**: employment rate and wage share in formal value added;
- **Keen diagram**: credit to the private sector (% of GDP) and profit share;
- **external constraint**: months of reserves and parallel-market premium, with the danger zone (under 3 months, premium above 25%);
- **public debt** and Treasury-bill rate.

### 21.2 Characterising: indicators, thresholds and Minsky profiles

- **Minsky profiles.** In each private industry, firms' cash-flow / debt ratio follows a log-normal distribution around the industry mean. A firm is Ponzi if its cash flow does not cover its interest, speculative if it covers interest but not principal (repaid over 5 years), hedge otherwise. Dispersion is calibrated so that Ponzi debt equals private firms' classified-loan ratio at end-2024: 19.9% (BCT, 2024 banking supervision report). In the baseline, this share falls to 10% in 2032, as firms deleverage.
- **Vulnerability map.** Six families, each with its warning and critical thresholds:

| Family | Indicators | Thresholds (warning / critical) |
|---|---|---|
| Private debt (Minsky) | Credit gap to trend; Ponzi debt; bank capital | 2 / 10 points of GDP; 20 / 30%; 10 / 8% of loans |
| Exchange rate and reserves | Reserves; parallel premium | 4 / 3 months; 15 / 25% |
| Sovereign debt | Public debt | 90 / 100% of GDP |
| Asset bubbles | Stock-market premium; real rise in property prices | 15 / 30%; 3 / 6% a year |
| Prices and wages | Inflation | 8 / 12% |
| Physical resources | Energy served; water deficit | 99 / 95%; 10 / 20% |

A vulnerability index (0 to 100) averages the six families. In the baseline, it peaks at 45 in 2026 (reserves, public debt, stock-market premium), then public debt becomes critical from 2028.

- **Crises.** A simulation counts a crisis as soon as one quarter of the period meets one of these conditions:
  - currency crisis: under 2 months of reserves, parallel premium above 30%, energy rationed by more than 5%, or emergency financing;
  - banking crisis: public recapitalisation of banks, or more than 30% of firms' debt in a Ponzi profile;
  - recession: real GDP over the last four quarters down more than 1% year on year;
  - price surge: inflation above 15%;
  - sovereign stress: public debt above 110% of GDP.

### 21.3 Integrating: random shocks and prevention rules

**Random shocks (from 2027).** Each quarter, the model draws at random:
- the harvest (annual factor, 8% standard deviation);
- tourism (persistent deviation, and a 4% annual risk of a 35% collapse, as in 2015 or 2020);
- energy prices (about 30% a year);
- world rates and growth;
- sudden stops of capital (3% risk a year, +6 points of country premium).

Simulated annual growth then varies with a standard deviation of about 1.5 points and falls by more than 1% one year in twelve, the order of magnitude observed outside 2011 and 2020. The same pseudo-random generator is programmed in Python and JavaScript: a seed gives the same path in both.

**Prevention rules.** Switched off by default, they apply from 2027 and read the previous quarter's indicators:
- **counter-cyclical buffer**: up to 2.5 extra points of capital when credit exceeds its trend by 2 to 10 points of GDP, released at the first signs of crisis; prudential rules are enforced;
- **mortgage credit limits**: mortgage credit (down to −50%) and consumer credit curbed when real property prices rise more than 3% a year;
- **stronger reserves**: 5 months of imports targeted instead of 4, financed by external borrowing in good years;
- **counter-cyclical fiscal rule**: transfers that rise with unemployment, financed by borrowing and not by the BCT; consolidation when debt exceeds 90% of GDP, suspended when unemployment rises;
- **debt relief** (Keen): in a banking crisis, 10% of loans to private firms cancelled for one year, banks being compensated by the State with BCT financing.

### 21.4 Results (500 draws per configuration, same shocks for all rules)

| Scenario and rule | Crisis 2027-2029 | Crisis 2027-2031 | Currency | Recession | Sovereign | Growth 2027-2031 | Unemployment 2031 | Debt 2031 |
|---|---|---|---|---|---|---|---|---|
| Baseline, no rule | 25% | 39% | 0% | 39% | 5% | 1.10% | 17.1% | 103% |
| Baseline, fiscal rule | 15% | 34% | 0% | 24% | 18% | 1.26% | 16.7% | 105% |
| Double shock, no rule | 53% | 63% | 11% | 59% | 9% | 0.93% | 17.4% | 103% |
| Double shock, stronger reserves | 55% | 66% | 2% | 65% | 19% | 0.69% | 18.0% | 106% |
| Double shock, fiscal rule | 74% | 79% | 68% | 31% | 37% | 1.22% | 16.8% | 105% |
| Double shock, reserves + fiscal | 45% | 72% | 18% | 31% | 58% | 0.98% | 17.4% | 109% |
| Credit boom, no rule | 100% | 100% | 0% | 99% | 22% | 0.17% | 19.3% | 107% |
| Credit boom, counter-cyclical buffer | 100% | 100% | 0% | 69% | 7% | 0.56% | 17.5% | 105% |
| Credit boom, all rules | 100% | 100% | 0% | 52% | 74% | 0.75% | 17.1% | 112% |
| Credit boom, buffer from 2025 | 83% | 100% | 0% | 57% | 8% | 0.77% | 17.7% | 105% |

In the credit boom, the banking crisis occurs in every draw, with or without a rule.

What the simulations show:

1. **Tunisia's risks are first of all external.** In the baseline, there is a crisis in 39% of draws by 2031, almost always a recession caused by a shock (harvest, tourism). Banking and currency crises do not appear.
2. **Each rule shifts risk more than it removes it.** After a double shock:
   - stronger reserves cut the probability of a currency crisis from 11% to 2%, but the extra external borrowing weighs on growth (0.69% instead of 0.93%);
   - the fiscal rule cuts that of a recession from 59% to 31%, but its transfers raise imports, and a currency crisis becomes likely (68%);
   - combined, the two rules offset each other: recession at 31%, currency crisis at 18%, at the cost of heavier public debt (109% of GDP in 2031).

   This is the foreign-exchange constraint of § 16: in Tunisia, counter-cyclical policy must go hand in hand with reserves.
3. **Against a credit boom, the decisive lever is prudential, and it must act early.** Enforcing prudential rules with a counter-cyclical buffer brings the probability of recession down from 99% to 69% and 2031 unemployment from 19.3% to 17.5%. But since the boom began in 2025, the banking crisis still happens. With the buffer in place from 2025, the probability of a crisis in 2027-2029 falls to 83%, and to 68% with all rules. This is Minsky's lesson: stability is prepared during the euphoria, not during the crisis.
4. **Keen's debt relief is costly for the State in this model.** It cancels about TND 12 bn of loans over a year, offset by the BCT. It reduces bank losses, but it pushes public debt above 110% of GDP in 70% of draws, without reviving growth (0.05% a year in 2027-2031 instead of 0.17%).

**Limits.**
- **Hand-calibrated shocks.** The shocks are orders of magnitude, and their correlations are not estimated (a drought and an energy price spike may coincide).
- **Conventional thresholds.** Warning thresholds follow conventions (Basel III for the credit gap) or reasoned choices for Tunisia.
- **Dispersion of firms.** The log-normal distribution represents the diversity of firms within an industry; it is calibrated on only one point, 2024.
- **Rules with fixed parameters.** Their parameters could be optimised, for example by searching for the rule that minimises a loss combining crises, unemployment and debt.

The simulator lets the user tick rules (they apply to the user's scenario throughout the simulator), run 100 to 500 draws on that scenario and compare the rules.

---

## 22. Inflation by household category, inequality and poverty by region (`distribution.py`, December 2026)

The INS consumer price index (CPI) is a Laspeyres index weighted by total spending: it is "plutocratic", with well-off households weighing more. Yet each household category has its own basket. The `distribution.py` block, built into the model (section 20 of `modele.py`, reproduced identically in `app/moteur.js`), measures the inflation specific to 15 categories (5 spending quintiles, urban and rural, 7 regions, all households), and derives purchasing power, the Gini index and poverty by region. It is a **satellite**: it reads the model's prices and consumption without feeding back into them.

**Baskets.** Each category's food share comes from the 2021 household budget survey (EBCNV, INS; UNICEF on the microdata: 35.0% for the first quintile, 26.0% for the last), brought back to the CPI weight (26.2%). Food is split into **administered-price** products (bread, semolina, pasta, oil, sugar, milk: 4.4% of consumption on average, 8.3% for the first quintile according to the World Bank) and free-price products. The other groups follow Engel curves (spending elasticities from 0.85 for housing to 1.4 for leisure and restaurants), recalibrated so that the average of the quintiles gives back the CPI weights.

**Past.** The baskets are applied to the indices of the 12 groups published by the INS (December 2021 to August 2026; they give back the overall index to within 0.2 point). Between December 2021 and December 2023, prices rose by **18.6% for the first quintile and 19.1% for the last** (CPI: 19.0%); the North-West, more food-dependent, saw 19.6%. The freeze of administered prices protected the bottom of the scale while free food prices soared. UNICEF (2024) finds the same range across deciles (18.6% to 19.5%), but 2.3 points more for households whose food exceeds 40% of the budget: a quintile's average hides these households.

**Future.** Group prices follow a fixed combination of the consumer prices of the 5 industries; the "all households" category is recalibrated on the model's CPI, the others keep their gap. Administered prices rise 2% a year; the slider "Annual rise in administered food prices" simulates a lifting of subsidies. With +15% a year in 2027-2029, first-quintile inflation exceeds that of the last by 0.3 to 0.5 point in 2028-2030, and poverty measured at the poorest households' basket gains about 0.5 point in 2030 (18.7% against 17.9%); the reform's budgetary gain is not represented.

**Shortages and the parallel market: official and experienced inflation.** Since mid-2022, subsidised products (sugar, flour, semolina, rice, vegetable oil, milk, coffee) have often been missing from official channels; households then buy unsubsidised substitutes, imported or resold outside official channels, at much higher prices. The CPI records the official price and does not see this extra cost. The block therefore also computes an **experienced** inflation, in which the effective price of administered products equals p_adm × [(1 − s) + s × m]:

- *s*, the share of purchases of subsidised products made outside official channels. No statistic measures it; the model uses 5% at end-2021, 30% at end-2022, 40% at end-2023 (peak of shortages and subsidy rationing), 30% at end-2024, 25% at end-2025 (assumptions, see `PENURIE_HIST`). After 2026, *s* rises one point per point of parallel-market premium and when reserves fall below 4 months of imports (lack of foreign currency to import); "Shortages" slider;
- *m*, the price of the substitute relative to the official price: 2.0 at end-2023 (sugar: TND 1.4 for households, 2.9 for professionals). In the past it follows free food prices; in projection, the world food price converted at the **parallel exchange rate** e × (1 + premium), which links shortages directly to the model's external constraint.

Result over December 2021 – December 2023: experienced inflation reaches **20.9% for the poorest 20% against 19.8% for the richest** (official: 18.6% against 19.1%), and **22.4%** for a household spending 45% of its budget on food, against 19.0% for the CPI. The gap is reversed: the freeze of official prices no longer protects when products are missing. In projection, the gap stays small as long as the parallel premium falls (baseline: shortages recede from 27% to 18% in 2031). With the double shock, the premium rises to 20-22%, shortages to 45%, and experienced inflation of the poorest exceeds the CPI by 1.4 points in 2028 (9.5% against 8.1%); experienced poverty reaches 21.6% in 2029 against 20.5% at the official line. A new slider also raises world food prices.

**Gini.** Quintile spending is a fixed combination of per-capita consumption of the model's formal (H1) and low-income (H2) households, calibrated on 2021 shares; the Gini between quintiles (32.4) is multiplied by 1.088 to match the INS Gini (35.3). In all scenarios, it falls towards 32-33 in 2031, because the income of low-income households (remittances, informal sector) grows faster in the model: this is a consequence of its structure, to be treated with caution.

**Regions.** In each region spending per person is log-normal, with the same mean and Gini as in the survey; the effective line is calibrated on the 2021 poverty rate. The start (early 2024) is calibrated on UNICEF's single national 2023 rate (18.4%). **Validation**: the resulting regional rates match UNICEF's to within 0.5 point (Greater Tunis 5.6 against 5.5%; Centre-West 39.8 against 40.1%; North-West 24.7 against 25.2%). In the baseline, national poverty reaches 18.0% at end-2031; with the shock, 20.8%; the Centre-West stays above 37% in all cases.

| Year end | Gini | Poverty | Poverty (line at Q1 basket) | Inflation Q1 | Inflation Q5 |
|---|---|---|---|---|---|
| Baseline 2027 | 34.5 | 18.4% | 18.2% | 4.8% | 4.9% |
| Baseline 2031 | 32.9 | 18.0% | 17.7% | 5.9% | 6.0% |
| Shock 2031 | 32.5 | 20.8% | 20.5% | 7.7% | 7.8% |
| Double shock 2031 | 32.6 | 20.2% | 19.8% | 9.3% | 9.4% |
| Subsidy reform 2030 | 33.2 | 18.5% | 18.7% | 6.5% | 6.0% |

**Comparing sources** (full table in the Inequality tab and in `validation_donnees.csv`): the INS and the World Bank disagree on the Gini (35.3 against 33.7 in 2021) and even on its direction since 2015 (down for the INS, up for the World Bank), because of different welfare aggregates; national poverty (16.6%) and poverty at the international USD 3 line (0.7%) do not measure the same thing; the INS has not published a poverty rate since 2021, and UNICEF's 2023 estimate is a microsimulation, not a survey. For inflation, there is no independent external measure: the IMF uses the INS CPI.

Files: `distribution.py` (data, baskets, shortages, calibration, no computation), `resultats_inegalites.csv` (quarterly paths of five scenarios, official and experienced inflation), `inflation_categories_historique.csv`, `inegalites.png` (four-panel figure).

## 23. Backtest, 2015-2024 (`retro_2015.py`, December 2026)

**Principle.** The model starts from the end-2014 position and simulates 2015-2024 quarter by quarter with the observed shocks and decisions: world inflation, growth and rates, Brent, FAO index, tourism receipts (2015 attacks, Covid), cereal and olive harvests, FDI, BCT rate decisions, direct BCT financing of the Treasury (TND 2.8 bn in 2020, 7 bn in 2024), the 2020 lockdown, and the **observed official exchange rate** (basket of 65% euro, 35% dollar). The 2024 model is not changed: for the duration of a simulation, the module replaces the 2024 calibration data with those of 2014; two hooks, inactive by default, have been added to the model (imposed exchange rate, lockdown), with no effect on 2024 results or on the Python-JavaScript match.

**Data.** 13 starting data come from published sources (World Bank, IMF, BCT); the others are reconstructed (2024 proportions scaled to 2014 GDP) and marked "approx." in the module. The series to be reproduced come from the World Bank (growth, inflation, unemployment), the IMF (debt, current account), the BCT (reserves) and the ECB (exchange rate). Eight key data were checked against a second source (`retro_2015_sources.csv`): gaps under 1 point, except 2020 debt (87.6% for the IMF in February 2021, central-government debt on the old GDP, against 77.7% in the current WEO). Public spending was not imposed, for lack of a reliable series: it remains computed by the model. No official series of the parallel-market premium exists.

**Criteria** (set with the user before computing): exchange rate (a run in which the model computes it, gap < 15%); turning points correctly dated (2015, 2016-2018 depreciation, Covid 2020, 2021 recovery, 2022-2023 inflation); inflation within 2 points every year; public debt within 5 points at end-2024 with a path that is followed.

**Raw test** (2024 parameters): all four criteria fail. Diagnosis: (1) official external financing in 2015-2021 (IMF, World Bank, AfDB, EU) is missing, reserves fall to 70 days instead of 106-133 and the parallel premium rises to 25-30%; (2) depreciation passes almost entirely into industrial prices (13% a year in 2017-2018), hence inflation 3 to 4.6 points too high in 2017-2019.

**Recalibration** on 2015-2019 only (weighted least squares on inflation, debt, current account, growth and reserves; Nelder-Mead, three starting points): official financing 3.1% of GDP a year in 2015-2021 (assumed to dry up afterwards), price adjustment speed 0.73 (1.2 in the 2024 model), wage anchor 2% (6%), consumption adjustment speed 3.0 (2.0), share of the trade deficit financed externally 0.10 (0.25). The loss is divided by 2.3. Three parameters hit the bounds of their range: other mechanisms are missing.

| Series | Recalibrated 2015-2019 (in sample): bias / RMSE | Recalibrated 2020-2024 (out of sample) | Raw 2020-2024 |
|---|---|---|---|
| Inflation (pt) | +0.4 / 1.5 | −0.7 / 0.9 | +1.0 / 1.4 |
| Public debt (pt of GDP) | +2.5 / 3.2 | +2.7 / 4.7 | +1.5 / 4.8 |
| Current account (pt of GDP) | +1.5 / 1.8 | −2.7 / 5.0 | −2.4 / 4.5 |
| Growth (pt) | −0.2 / 2.1 | +0.2 / 5.1 | 0.0 / 5.1 |
| Reserves (days) | −10 / 18 | −50 / 52 | −67 / 68 |

**Verdict.** Inflation criterion **passed** after recalibration, including out of sample (maximum gap 1.7 points, RMSE 0.9 point in 2020-2024). Public debt: gap of 2.1 points at end-2024, but intermediate path too high in 2022-2023 (correlation of changes 0.42: **fail**). Turning points: 2015 correctly dated, but the 2020 recession too weak (−1.8% against −9%), the 2021 recovery missing, 2022 inflation at 7.6% instead of 8.3% (**fail**). Exchange rate computed by the model: depreciation too strong with 2024 parameters (+28% at end-2024), too weak after recalibration (−28% in 2019 and 2022) (**fail**): the model's exchange-rate rule does not reproduce the 2016-2019 slide.

**Estimated exchange-rate rule (second step, December 2026).** An annual regression over 2015-2024 finds no link between the dinar's depreciation and the inflation gap with partners (coefficient −0.2, R² zero); the previous year's current account explains it a little (−1.1 point per point of deficit, R² 0.29 over 10 years). The 2016-2019 slide was a policy choice: the "greater flexibility of the dinar" in the IMF programme, then stabilisation from 2020. Two terms have therefore been added to the model's exchange-rate rule (Python and JavaScript), inactive by default: a **crawl decided by the BCT** (exogenous key `glissement`) and a **reaction to the trade deficit** beyond 10% of GDP (`ke4`). Recalibrated with a free exchange rate on 2015-2019: crawl of 11.1% a year during the programme, inflation term (`ke2`) zero, reaction to the deficit not identifiable (set to 0). The computed exchange rate stays within 2.4% of the observed one up to 2019 (against −35% without the rule); after 2020 it depreciates too much (+19% at end-2024), because the model's reserves fall to 46 days instead of 97-121. Exchange-rate criterion: **fail** (21%), but the gap is now attributable to reserves and not to the rule. Inflation (maximum gap 1.7 points) **passed**; debt: 1.1 points at end-2024, correlation of changes 0.43 (**narrow fail**).

**Reserves 2022-2024.** Neither official financing nor existing import compression explains the gap. Two causes: (1) the model's nominal GDP is about 25% too low in 2022-2024 (its domestic prices follow inflation less than in reality), which inflates all ratios; (2) the model does not reproduce the 2023 improvement in the current account (−10% of GDP against −2.1%), obtained by rationing imports of energy and administered products, i.e. shortages. Reduced pass-through of energy prices was tested and rejected (it worsens 2022).

**Carried over to the 2024 model: nothing.** Only two recalibrated parameters lie inside their range: the price adjustment speed (0.73 instead of 1.2) and the inflation term of the exchange-rate rule (0 instead of 0.85). Carried over, they cut projected 2025 inflation from 4.1% to 3.1-3.3%, further from observed inflation; the others are at their bounds. They are therefore not carried over; the new exchange-rate terms remain available, inactive.

**What the test allows us to claim.** With the observed exchange rate, the model reproduces inflation and the order of magnitude of debt over ten years; its projections of inflation and debt conditional on an exchange-rate path are therefore defensible. The exchange rate depends on a BCT decision more than on a market rule: it should be treated as a policy scenario. Projections of reserves and growth during major shocks are not yet reliable. Leads: import rationing when cover falls below about 4 months (shortages of energy and administered products), and the formation of domestic prices that sets nominal GDP.

Files: `retro_2015.py` (module), `retro_2015.csv` (model and observed by series and year, four runs), `retro_2015_scores.csv`, `retro_2015_parametres.json`, `retro_2015_sources.csv`, `retro_2015_resultats.json` (used by the simulator's "Validation" tab), `retro_2015.png`.

## 24. Shortages, foreign-exchange reserves and what the display in days hides (December 2026)

**Link from shortages to reserves (new feedback).** Shortages of administered products (cereals, sugar, oil, coffee, bought by the OCT and ODC state offices) are now linked to the core of the model. The share of purchases households cannot find, computed by the distribution block (observed path up to 2026, then reaction to the parallel-market premium and to falling reserves), is not spent: forced household saving and fewer imports, hence foreign currency saved. The share of administered products in food spending (15%, INS 2015) is that of the distribution block; the 2024 shortage level (35%) is already contained in the calibration data, so that only the gap to that level changes the flows. Effect on projections: small (1 to 4 fewer days of reserves by 2033, as shortages recede). Food subsidies are not modelled: the public spending saved by shortages does not appear.

**Three readings of reserves** ("External constraint" tab, "Contrainte extérieure"):
- *BCT display*: reserves in days of the year's imports, as the BCT publishes them;
- *without shortages*: the reserves that would remain if imports rationed since 2022 (administered products and energy) had been made, relative to the corresponding imports. Avoided imports are estimated at 1.5 dinars per dinar of spending not made (import cost about 1.85 times the subsidised price, 80% imported: an estimate to be confirmed); 2022-2024 shortages add up to 0.87 year of administered consumption;
- *net of debt service*: reserves minus the year's public external debt service (contractual principal and interest).

| Baseline | 2025 | 2026 | 2027 | 2030 | 2034 |
|---|---|---|---|---|---|
| BCT display (days) | 120 | 112 | 106 | 112 | 118 |
| Without shortages (days) | 101 | 90 | 82 | 81 | 82 |
| Net of debt service (days) | 110 | 65 | 70 | 93 | 101 |

(values at the start of the year, after the corrections of sections 25 and 26.) Shortages "buy" about 20 to 35 days of reserves; 2025-2027 debt service absorbs 35 to 45.

**Hypothesis of falsified reserves: not retained.** The figure of 46 days in the backtest is not a calculation: it is the model's floor (1.5 months, `cov_min`), at which exceptional financing is triggered. It results from the test's known errors (nominal GDP about 25% too low, 2023 current account of −9% of GDP instead of −2%). Actual reserves of 46 days would be incompatible with the repayments that were honoured (2024 and 2025 Eurobonds, IMF) without market access. On the other hand, the display in days flatters the situation: it is partly paid for by shortages (compressed denominator) and by borrowing (Afreximbank).

**Backtest with the shortage link.** 2023 current account: −9.3% of GDP instead of −9.9%; rationing of administered products explains only a small part of the 2023 improvement. Stronger rationing of energy and imports (thresholds raised to 4-5 months, faster compression) was tested: it barely improves the current account and worsens growth and inflation, so it was not retained. The 2023 improvement is mainly due to prices (energy and cereals down, olive oil up) and to the level of nominal GDP, which the model underestimates: this is the next correction to make.

## 25. 2025-2026 inflation and firms' margins: calibration correction (December 2026)

**Finding.** The model gave inflation of 3.3% in 2025 and 3.8% in 2026 (annual averages), against 5.3% observed in 2025 (INS) and 5.4 to 5.6% year on year in September-November 2026. The Kalecki decomposition attributed the gap to a continuous fall in firms' margins (−1.7 points in 2025, −1.0 in 2026, about −4 points cumulated over 2025-2028), while nominal wages grew 6%: the real wage rose 2.5% a year, which does not match what households experience.

**Cause: an initialisation flaw.** Prices adjust with a lag towards their target (unit cost × (1 + mark-up), speed `beta_p`). When there is inflation, the current price therefore stays persistently below its target, by about cost inflation divided by `beta_p`. Yet the target mark-up was calibrated on the observed 2024 mark-up, i.e. on a realised mark-up: in the first quarter, prices were assumed to be at their target already. The lag then rebuilt itself within a year, squeezing margins, and inflation fell from 7% to under 3% in four quarters, for no economic reason.

**Correction.** The target mark-up is raised by `pi_lag / beta_p` (divided by 1 − the share of import parity in the target price for agriculture and industry), so that the realised mark-up stays equal to the observed one in steady state. `pi_lag` = 4%, calibrated on average 2025 inflation (5.3%); the backtest uses 1% (minimum loss over 2015-2019, the recalibrated adjustment speed of 0.73 already absorbing part of the effect).

| Baseline | 2025 | 2026 | 2027 | 2030 |
|---|---|---|---|---|
| Inflation, before / after (%) | 3.3 / 5.3 | 3.8 / 5.4 | 4.1 / 5.3 | 4.7 / 5.2 |
| Contribution of margins, after (pt) | −0.4 | −0.2 | −0.3 | −0.4 |
| Formal-sector real wage, after (%/yr) | +1.6 | +1.2 | +1.3 | +1.3 |
| Public debt, before / after (% of GDP) | 94.3 / 91.8 | 96.3 / 93.3 | 98.4 / 94.9 | 102.2 / 98.2 |

Growth and unemployment change little (+0.1 to +0.4 point of growth in 2026-2027). Debt falls as a share of GDP because nominal GDP is higher. The backtest still passes on inflation (maximum gap 1.9 points).

**Remaining limit at this stage: the composition** (food underestimated) — dealt with in section 26, which recalibrates `pi_lag` to 3.13%.

## 26. Domestic food supply shock 2025-2026 (December 2026)

**Finding.** Food prices are rising much faster than others: +6.2% from December 2024 to December 2025 and +9.0% year on year in November 2026 (INS; meat, poultry, fruit), against core inflation of 4.8%. Without a shock, the model gave about 5% a year for food.

**Mechanism added (Python and JavaScript).** A premium on the target price of agricultural products (`ALIM_DOM`, as a level relative to 2024: 4.5% in 2025, 15.1% from 2026, held thereafter, with no reversal of prices), together with a fall in agricultural volumes (`vol_alim` = 0.3: 0.3% less capacity per point of premium, about 4.5% in 2026; livestock, 35 to 40% of agricultural output, declines). Without the fall in volumes, the price rise became a gain for producers: it raised growth and lowered poverty, which contradicts households' experience. The premium is calibrated so that the "Food" index of the distribution block (administered and free products) reproduces the two INS figures; `pi_lag` is recalibrated to 3.13% to keep 2025 inflation at 5.3%.

| Baseline | 2025 | 2026 | 2027 | 2030 |
|---|---|---|---|---|
| Average inflation (%) | 5.3 | 6.6 | 6.8 | 6.0 |
| Growth (%), without / with shock | 0.6 / 0.4 | 1.9 / 1.6 | 1.4 / 1.8 | 1.2 / 1.3 |
| Experienced poverty (%), without / with shock | 18.9 / 19.0 | 18.3 / 18.7 | 18.1 / 18.3 | 17.8 / 17.7 |
| Formal-sector real wage (%/yr) | +1.5 | +0.1 | +0.6 | +0.9 |

**Accepted gap.** Total 2026 inflation (6.6% on average) exceeds the observed figure (5.4 to 5.6% year on year in September-November): in the model, the rise in agricultural prices passes to agri-food industries and other costs more strongly than in the INS CPI. The choice was made to reproduce food, at the cost of a total that is slightly too high; nominal GDP and debt in % of GDP reflect this.

**Inflation gap between quintiles: checked, it is small in official prices (December 2026).** Inflation is almost the same for the first and last quintile, in the model (8.8% and 8.7% in 2026) as with observed prices: applying the baskets of the 2021 EBCNV survey (food: 35% of the first quintile's budget, 26% of the last's) to the INS group indices gives 4.8% and 5.0% from December 2024 to December 2025, then 3.7% and 3.6% from December 2025 to August 2026. Budgets are therefore not the issue. Three reasons: (1) administered products, which weigh 8% of the first quintile's budget against 3% of the last's, are almost frozen (+0.2% year on year in November 2026, against +9.7% for free food); (2) within free food, the products most consumed by well-off households rise most (fruit +18.1%, poultry +14.4%, beef +12.9%, lamb +11.9%, against vegetables +10.8% and oils −0.8%); (3) well-off households bear the rise in accommodation (+15.8%), clothing (+9.1%), restaurants and education. The gap felt by low-income households does not come from the prices the INS records but from availability: when the administered product is missing, it is paid at the substitute's price. This is what "experienced" inflation measures; it depends entirely on the path of shortages (`PENURIE_HIST`, an assumption for lack of a statistic), which recede from 40% at end-2023 to 25-30% in 2025-2026: a shortage that did not recede would widen the gap.

## 27. Women's employment in the simulator, and nominal GDP in the backtest (December 2026)

**Women and men in the simulator.** The theme "Employment of women and men" ("Emploi des femmes et des hommes") reproduces the computation of `restitution.py` (identical results): unemployment of women and men, women's employment and participation rates as measured by the survey and including undeclared work, undeclared women farm and domestic workers. The slider "Women's actual share of farm work" (17 to 60%, 50% by default) applies to the custom scenario. Baseline 2026: women's unemployment 21.0%, men's 15.0%; women's employment rate 22.3% (survey), 30.5% including undeclared work.

**Nominal GDP in the backtest: diagnosis.** The model's nominal GDP was 15% too low from 2019 and 24% too low in 2022. Volume explains only about 1.5 points of this over 2015-2019; the rest comes from the GDP deflator, which rose 22% in the model over 2015-2019 against 33% in the data, while consumer prices rose more in the model (38% against 30%). Three causes: (1) nominal wages grew 2 to 5% a year against 6 to 7% observed, the wage inflation target having been pushed to 2% by the first recalibration; (2) half of the price of industrial exports followed domestic prices, so that depreciation did little to raise receipts in dinars, whereas Tunisia's exporting industry, mostly "offshore", invoices in euros; (3) in 2022, the surge in imported energy prices, not passed on (subsidies), lowered the GDP deflator.

**Corrections.** Observed nominal GDP (World Bank) enters the recalibration's error function. The share of the export price set in foreign currency rises from 0.50 to 0.85 for industry and from 0.40 to 0.60 for services, in the test and in the 2024 model (negligible effect on projections: less than 0.5% on nominal GDP, reserves and debt, because the dinar moves little there). Six parameters are recalibrated on 2015-2019 (indexation of wages on past inflation is added); four remain at their bounds (price adjustment speed 0.3, wage target 8%, consumption 3.0, indexation 0.9): they compensate for missing mechanisms and are not carried over to the 2024 model. Loss: 112 before, 68 after.

| Backtest | Before | After |
|---|---|---|
| Nominal GDP 2019, model / observed (TND bn) | 105 / 123 | 113 / 123 |
| Nominal GDP 2024, model / observed | 137 / 160 | 154 / 160 |
| Average nominal GDP gap, 2020-2024 | −17% | −12% |
| Public debt end-2024, gap | −2.1 pt | −0.1 pt |
| Inflation, maximum gap | 1.9 pt (passed) | 2.2 pt in 2017 (narrow fail) |

**What remains.** The gap between consumer prices and the GDP deflator is only reduced; the 2021 recovery is still missing (2021-2022 nominal GDP 11 to 15% too low). The next lead is exchange-rate pass-through to consumer prices, complete in the model whereas studies on Tunisia put it well below that.

## 28. Administered supply chains, shortages and smuggling (December 2026)

**Mechanism (Python and JavaScript, identical results).** It extends to all administered agriculture and agri-food (milk, cereals, sugar, oil, coffee, products imported under quota) the observed pattern: an approved price below production cost shrinks production capacity and pushes part of output outside official channels; the state offices make up with imports that foreign currency limits; the gap is the shortage, which makes free food dearer. It replaces the two assumptions previously set by hand (path of shortages after 2024, 2025-2026 food shock `ALIM_DOM`, now zero).
- *Producers' margin*: administered producer price (`fe_padm`) against production cost (labour 35%, feed and imported inputs 35% at the official rate and the parallel premium, domestic inputs 30%); 2024 margin −15% (milk: TND 1.340/l for a cost of about 1.7).
- *Capacity* (`fe_K`, 33% of agricultural capacity): falls when the margin drops below its 2024 level beyond a 5-point tolerance (1% of capacity per point per year), rebuilds twice as slowly, and falls 1% a year as a trend.
- *Sales outside official channels* (`fe_d`, 20% in 2024): rise with the gap between the free price and the administered consumer price.
- *Shortage* = (1 − official domestic supply) × (1 − import capacity of the offices); this capacity falls when reserve cover falls. 35% in 2024.
- *Price premium on free food*: 4% per point of shortage beyond 2024 (calibrated on INS food).
- *Policy*: producer prices frozen until 2026 (milk unchanged since February 2023), then raised when the margin deteriorates (rule `fe_kpol`, behaviour of 2020-2023); in the backtest, the rule applies from 2015.
- *Fuel smuggling*: share of 25% in 2024 (World Bank estimate for Algeria; 40% according to a Libyan official in 2018), which varies with the ratio between the pump price and the price of smuggled fuel converted at the parallel rate. Changes relative to 2024 pass through the parallel foreign-exchange market (30% of the price paid to suppliers, 70% network margin) and reduce official energy sales, hence imports and subsidies. Only households' fuel is tracked: the displayed value (TND 0.5 bn in 2025) underestimates the total, including transport and firms.
- *Sliders*: administered producer prices, import capacity of the offices, fight against sales outside official channels, fight against fuel smuggling. New theme "Administered supply chains, shortages and smuggling" ("Filières encadrées, pénuries et contrebande").

**Calibration.** Speed of capacity decline and price premium calibrated on INS food (+6.2% over 2025, +9.0% year on year at end-2026; the model gives 5.2 and 9.3%); `pi_lag` recalibrated to 4.99% to keep 2025 inflation at 5.3%. Only two years: beyond 2027, the results are a scenario.

| Baseline | 2025 | 2026 | 2027 | 2028 | 2030 |
|---|---|---|---|---|---|
| Official inflation, before / after (%) | 5.3 / 5.3 | 6.6 / 6.6 | 6.7 / 8.3 | 6.4 / 9.0 | 6.0 / 8.0 |
| Food (CPI), before / after (%) | 6.2 / 5.2 | 8.9 / 9.3 | 6.7 / 11.5 | 6.0 / 10.3 | 5.5 / 7.5 |
| Experienced inflation, first quintile (%) | 6.8 / 6.9 | 8.7 / 9.2 | 8.4 / 11.2 | 7.9 / 11.5 | 7.4 / 9.9 |
| Real GDP, gap | −0.5% | −0.3% | −0.5% | −0.1% | +0.4% |
| Nominal GDP, gap | +0.4% | +0.6% | +1.4% | +3.5% | +7.8% |
| Public debt, before / after (% of GDP) | 91.9 / 91.9 | 92.9 / 92.6 | 93.7 / 92.6 | 94.6 / 92.3 | 96.0 / 92.3 |

Capacity of administered chains: 96 in 2025, 88 in 2026, 77 in 2030 (2024 = 100); shortage: 35% in 2025, 39% in 2026, 43% in 2030. The effect on inflation is stronger than expected (1.6 to 2.6 extra points in 2027-2030): the shortage makes free food dearer, the gap with administered prices pushes more output outside official channels, which worsens the shortage; only increases in producer prices slow the loop.

**Backtest.** 2024 nominal GDP matched (TND 162 bn against 160; 154 without the mechanism), 2023 current account less bad (−9.7% of GDP against −11.3%), the 2022-2023 surge above 8% now dated, computed exchange rate within 17% at most (21% before). On the other hand, inflation leaves the band in 2017, 2018 and 2024 and 2024 debt moves 4.6 points away (0.1 before); total error 78 against 69. Mixed result.

## 29. Partial exchange-rate pass-through to consumer prices (December 2026)

**Mechanism (Python and JavaScript).** The selling price of imported products is no longer equal to the import cost (exchange rate × world price × duties): it targets a geometric mean of the import cost (weight `erpt_lr`) and of a price following the domestic market, and moves towards it at speed `erpt_v`. The gap between selling price and cost is the margin of importers and distributors, counted in formal value added (hence in GDP); import shares react to the selling price. With `erpt_lr` = 1 and a high `erpt_v`, the old model is recovered (checked).

**Recalibration (2015-2019, seven parameters, nominal GDP in the loss).** Long-run pass-through 0.87, immediate (pass-through spread over a year worsens the test). Most of the other parameters remain at their bounds (price speed 0.3, wage target 8%, consumption 3.0, indexation 0.9; official financing at 0): they are not carried over.

| Backtest | Full pass-through | Pass-through 0.87, recalibrated |
|---|---|---|
| Total error | 77.7 | 69.4 |
| Computed exchange rate, maximum gap | 17% (fail) | 7% (pass) |
| Inflation, years outside the band | 2017, 2018, 2024 | 2017 (2.3 points) |
| Public debt end-2024, gap | −4.6 points | −0.1 point |
| Nominal GDP 2024 (observed TND 160 bn) | 162 | 160 |
| Reserves 2022-2024 (observed 97-121 days) | 47-59 | 72-75 |

**2024 model.** `erpt_lr` = 0.87 is carried over: negligible effect on projections (less than 0.1 point of inflation, 0.4% of nominal GDP in 2033), because the dinar moves little there; it matters in depreciation scenarios. `pi_lag` stays at 5%.

## 30. Rents and the cost of housing (December 2026)

**Mechanism (Python and JavaScript, identical results).** A market rent index (new lettings) targets the property price (stable rental yield) plus rental demand pressure: when outstanding housing credit falls relative to GDP, households that can no longer buy rent (`loy_kc` = 0.3 per point of decline). It gets there in about a year. Rents on existing leases, recorded by the INS, catch up with the market slowly (renegotiation about every three years). The model's inflation includes these recorded rents with a weight of 7.5% of the CPI (assumption: 6 to 9% of the 19% of the "Housing" group; exact share not published); experienced inflation in the distribution block uses market rents. Buying a home is not consumption, so it stays outside the CPI, tracked by two indicators: the price of a home in years of wages, and the monthly payment on a 15-year loan relative to the wage. New theme "Housing: prices, rents and credit" ("Logement : prix, loyers et crédit"); the inflation decomposition (Kalecki) isolates the contribution of rents.

**Benchmark data.** 2025: homes +7%, rents +7.5% (Moboueb) or +5.25%; INS index of building prices +5.6% year on year in Q4; outstanding housing loans TND 13.325 bn at end-2025 against 13.523 bn at end-2024 (first fall since 2011), a further −129 m over the first nine months of 2026.

| Baseline | 2025 | 2026 | 2027 | 2028 | 2030 |
|---|---|---|---|---|---|
| Market rents (%/yr) | 6.5 | 8.2 | 9.7 | 11.6 | 12.7 |
| Rents on existing leases (%/yr) | 1.6 | 3.4 | 5.2 | 7.1 | 10.3 |
| Official inflation (%) | 5.3 | 6.5 | 8.2 | 8.9 | 8.2 |
| Experienced inflation, first quintile (%) | 7.2 | 9.3 | 11.3 | 11.7 | 10.4 |
| Housing credit / GDP (2024 = 100) | 96 | 93 | 88 | 82 | 74 |

Effect on official inflation: small in the short run (existing leases catch up slowly; `pi_lag` recalibrated to 6.02% to keep 2025 at 5.3%), +0.6 point around 2033. 2025 market rents (6.5%) lie between the two published estimates. The model does not yet distinguish tenants and owners by household category: the gap in experienced inflation between categories stays small; for a tenant household, with rent weighing 25 to 35% of the budget, experienced inflation would exceed that in the table by 1.5 to 2.5 points.

**Backtest.** With rents, the inflation criterion passes for the first time: maximum gap 1.8 points, no year outside the band (2017 was). Total error 66.7 (69.4 before). Criteria passed: exchange rate and inflation; failed: turning points (2020 recession, 2021 recovery) and debt (2024 gap of 0.1 point, but correlation of changes 0.49 for a threshold of 0.5). See section 31: with the start in mid-2014, debt passes.

## 31. Nominal GDP in the backtest (December 2026)

**Diagnosis.** Compared with World Bank accounts (WDI, current prices), the test's nominal GDP gap came almost entirely from household consumption: TND −5 bn in 2015, −13 bn in 2019, −21 bn in 2022, while investment and public spending together were at the right level. Observed real household consumption grows 2.8% a year from 2014 to 2019 (World Bank, constant prices) and its share of GDP rises from 69% (2014) to 76% (2022) and 79.5% (2024); in the model it stagnates in volume and its share stays around 67%. In 2023-2024, observed gross capital formation collapses (12.3 bn against 23.3 in 2022), mainly through destocking, which the model does not represent: it then exceeds observed GDP.

**Corrections retained.**
- **Start in mid-2014.** Starting flows are 2014 averages, hence the position in the middle of 2014; the simulation started on 1 January 2015, which removed half a year of nominal growth (−3% on all levels). It now starts in mid-2014, with 2014 external data (HICP 0.4%, euro-area growth 1.4%, Brent 2013-2014, FAO index).
- **Harvest effect recalibrated.** The elasticity of agricultural output to the harvest index (0.35, assumption) is recalibrated with the other parameters: it falls to 0. The index (cereals and oil from the season just ending, base 2014, a year of very poor olive harvest) dates shocks badly: it gave +29% of agricultural output in 2020 and a fall in 2021, the opposite of what was observed. It remains to be rebuilt on INS agricultural value added.
- **Dinar crawl** capped at 12% a year: beyond that, the exchange rate computed by the model departs from the observed one by more than 15%.

**Results (nine parameters recalibrated on 2015-2019).**

| Nominal GDP, TND bn | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| Observed (WDI) | 89.8 | 102.0 | 123.0 | 131.5 | 139.4 | 149.7 | 159.8 |
| Model before | 87.1 | 95.3 | 112.3 | 117.3 | 119.7 | 137.2 | 159.7 |
| Model after | 90.8 | 101.8 | 115.7 | 121.8 | 123.1 | 142.8 | 164.7 |

RMSE of nominal GDP: 10.1 bn → 7.2 bn; real growth: 4.0 → 2.8 points (correlation of changes 0.11 → 0.70). Criteria: exchange rate (9%), inflation (maximum gap 1.0 point) and debt (2024 gap −4.8 points, correlation 0.56) passed; turning points still failing (2020: −4.0% against −9.0%; 2021: −0.4% against +4.7%; 2022 inflation: 7.5% against a threshold of 8%); see section 32 for 2020-2021. The recalibrated exchange-rate pass-through falls to 0.5 (lower bound) against 0.87 before: the 2024 model keeps 0.87, this parameter being poorly identified.

**What is missing.** The fall in household saving observed since 2014 (credit, remittances, public wages): the model instead makes it rise (consumption/disposable income from 0.94 to 0.90). A trial indexing planned consumption on inflation changes almost nothing (+0.4% of GDP); it is not retained.

## 32. The 2020 lockdown: temporary halt of exports (December 2026)

The pandemic is an exogenous shock: the test does not ask the model to predict it, but to derive the right effect once the shock is given. The lockdown was represented only by a fall in consumption (forced saving) and postponed investment; yet it also stopped factories and suspended European orders. The model's exports fell only 1% in 2020 (observed industrial exports: −11.7% in value, INS).

**Mechanism (Python and JavaScript, identical results).** A share `arret_x` of industrial exports is lost during the halt; the export trend is not affected and resumes as soon as it is lifted. In the test: 40% in Q2 2020, 12% in Q3, 4% in Q4, which gives back the observed fall in industrial exports over the year (−11%). The value is set on exports, not fitted on GDP. The lever can be used for a future crisis of the same kind (border closure, halt of European demand); it is 0 in the 2024 model.

| | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|
| Observed growth (%) | 1.6 | −9.0 | 4.7 | 2.8 |
| Model without the halt | 2.3 | −4.0 | −0.4 | 3.0 |
| Model with the halt | 2.3 | −7.5 | 2.8 | 3.5 |

**Effect on the test.** The 2020 recession and the 2021 recovery are recovered. Growth over 2015-2024: RMSE 2.8 → 1.9 points, correlation of changes 0.70 → 0.94. Debt: 2024 gap −4.8 → −3.3 points, correlation 0.56 → 0.71. Exchange rate (10%), inflation (1.1 points) and debt passed. Of the five turning points, only one is still missing: 2022 inflation (7.6% against 8.3% observed) stays below the 8% threshold used for 2022-2023.

## 33. "Reforms" scenario: public enterprises and investment (December 2026)

The programmes retained in the workbook "Entreprises publiques : programmes retenus" (Public enterprises: programmes retained) are brought together in one scenario, `reformes`, with two variants: `reformes_prudente` (effects halved and delayed by 2 years) and `reformes_succes` (effects increased by 50%). The "Staffing and budget" block is not scaled (same posts, same savings), only delayed in the cautious variant. The values, year by year, are in the `REFORMES` table of `modele.py` and in the workbook's "Scénario chiffré" (costed scenario) tab.

The model has 5 industries: each programme is translated into industry levers.

| Programme | Levers |
|---|---|
| Phosphate, GCT and STIR | industrial exports +5% (≈ TND 3 bn of phosphate towards 8 Mt, aviation fuel); FDI in the joint venture (25% capital increase) |
| Energy and water (STEG) | +0.55 GW of solar and wind a year until 2031; +45 Mm³ a year of desalination; debt of BOT project companies (0.5% of GDP a year) |
| Nuclear and data centres | 2 reactors of 300 MW (2035, 2036); construction and data-centre FDI; exports of digital services; 2.4 TWh sold to data centres in 2036 |
| Tourism: Open Sky and beaches | tourism receipts +8%; public investment by ONAS (sanitation office) |
| Cereals and land | agricultural capacity +2% (200 to 375 kt of cereals) |
| Infrastructure and logistics | public investment of 0.4% of GDP (rail, western corridors); FDI in BOT ports and zones; industrial and service exports +4%; productivity +0.1 point a year |
| Staffing and budget | budget savings of 0.45% of GDP a year (staffing, Tunisair, Cereals Office) after a one-off cost of departures in 2027-2028; 8,300 early retirements |

Equity openings take the form of capital increases: the money goes to the enterprises to invest, so it enters as FDI and not as State revenue. Data-centre electricity is sold at cost, without subsidy; it is counted as an electricity export, because these firms are paid in foreign currency.

2027-2036 results (`resultats_reformes.csv`, `resultats_reformes_contributions.csv`, figure `reformes.png`):

| | Baseline | Cautious | Central | Success |
|---|---|---|---|---|
| Average growth (%) | 1.52 | 1.91 | 2.27 | 2.55 |
| Unemployment 2036 (%) | 15.9 | 14.1 | 13.9 | 13.7 |
| Average inflation (%) | 10.0 | 9.3 | 8.1 | 7.5 |
| Average current account (% of GDP) | −1.4 | −2.1 | −3.1 | −3.8 |

In the central variant, 2036 real GDP exceeds the baseline by 7.6% and public debt is 5.8 points of GDP lower. The largest contributions to 2036 GDP come from infrastructure (+2.4%), the energy-water programme (+2.0%), tourism (+1.6%), phosphate (+1.1%) and nuclear with data centres (+1.0%); the staffing reform costs 0.5% of GDP and 0.07 point of unemployment. The current deficit widens, because the programmes' equipment is imported: this is the price of investment, financed by FDI and the debt of project companies. Unemployment rises again in 2035-2036 when construction (nuclear, phosphate) ends.

Limits: the amounts are assumptions taken from the workbooks, not commitments; phosphate, ports and data centres are not singled out in the model; nuclear investment is carried by the FDI channel.

## 34. Seven industries, export-oriented foreign investment, logistics, Libya and ETAP (December 2026)

**Two new industries.** Crude oil (O) and mining (M, phosphate from CPG) are separated from industry. Their output follows an exogenous volume and their price is the world price converted into dinars. Crude is exported in full: 28,800 b/d in 2024, or TND 2.6 bn; decline of 6% a year in the baseline, since output fell from 28,800 b/d to 25,400 b/d between 2024 and mid-2026 (ONEM). Phosphate is sold to GCT (industry, coefficient 0.0103) and the rest is exported (0.4 bn in 2024). ETAP's share in concessions: 50%; CPG: 100% public. Industry's exports and investment are reduced accordingly; 2024 is unchanged (GDP 161.4 bn, unemployment 17.2%). In the baseline, the decline of oil lowers the path a little: unemployment of 16.5% in 2036 instead of 16.0%.

**Backtest.** 2015-2023 crude output comes from the INS (2,547 kt in 2015, 1,662 kt in 2023); phosphate output is approximated. The test's parameters were recalibrated on 2015-2019 (loss 56.9 against 54.1 with 5 industries): three criteria out of four passed (exchange rate, turning points, debt: gap of −1.0 point at end-2024); inflation exceeds the 2-point band in 2017 only (2.1). Nominal GDP falls further behind from 2018 to 2023, because the fall in oil price and volume now weighs directly on GDP.

**Four new mechanisms, inactive in the baseline**, switched on by the "Reforms" scenario and adjustable in the simulator (slider group "Reforms: foreign investment, logistics, resources", "Réformes : investissement étranger, logistique, ressources"):

1. *Export-oriented foreign investment.* FDI depends on attractiveness: relative production cost in foreign currency (price competitiveness of industry, elasticity 1.5: a weaker dinar attracts), parallel-market premium and country premium (which deter), logistics index (up to +60%). The 60% share of additional FDI going to export industry forms new factories, in service after 2.5 years, which export 1.5 times their capital. Their locally produced share rises from 44% to 55% in ten years: fully exporting firms make 70% of exports and import the equivalent of 56% of their exports (French Treasury, 2024). Industry's productivity grows with their weight.
2. *Logistics index* (rail freight, east-west corridors, Bizerte, Enfidha), from 0 to 1 between 2029 and 2035. It lowers the cost of bringing all exports to market, by up to 6%, and all regions benefit since distances to the port are short.
3. *Libyan market via Zarzis*: additional exports, from TND 0.1 bn in 2027 to 1.7 bn in 2036, on a base of 2.47 bn in 2025 (CEPEX). 70% are goods, 30% services.
4. *Revival of ETAP*: crude decline cut from 6% to 2% a year, +3,000 b/d from onshore fields from 2031, imported share of gas cut by 12%.

Exports of ports and corridors are no longer set by hand: they come from these mechanisms. Phosphate acts on CPG output, which rises from 3.4 Mt towards 8 Mt in 2031.

2027-2036 results (they replace those of section 33):

| | Baseline | Cautious | Central | Success |
|---|---|---|---|---|
| Average growth (%) | 1.35 | 1.90 | 2.40 | 2.85 |
| Unemployment 2036 (%) | 16.3 | 13.8 | 13.0 | 11.7 |
| Public debt 2036 (% of GDP) | 93.6 | 88.9 | 84.2 | 79.4 |
| Average current account (% of GDP) | −1.6 | −2.4 | −3.4 | −4.3 |
| Average FDI (% of GDP) | 1.4 | 2.2 | 3.5 | 4.5 |

In the central variant, 2036 real GDP exceeds the baseline by 10.9%. Contributions to 2036 GDP are as follows: infrastructure and foreign investment +3.5%, energy-water +1.4%, tourism +0.9%, nuclear and data centres +0.7%, ETAP +0.6%, Libya +0.4%, phosphate +0.3%, cereals +0.2%, staffing −0.5%. The new foreign factories export TND 3.4 bn in 2036 (5 bn in the success variant). This is far from Moroccan car manufacturing (from 54 to 158 bn dirhams of exports between 2015 and 2024): with the elasticities used, attractiveness only rises to 1.6 times the baseline. The attractiveness slider and the logistics index allow a more ambitious path to be tested.

## 35. Overall programme, reduced list of scenarios and tax sliders (December 2026)

**All measures together.** The scenarios `reformes`, `reformes_prudente` and `reformes_succes` now carry the overall programme: the 9 programmes of section 33, plus 6 blocks for the measures decided afterwards (`REFORMES` table in `modele.py`) and taxation (`FISCALITE_PROGRAMME`):

| Block | Measures | Levers in the model |
|---|---|---|
| `industrie` | dry ports, clusters, industrial land company, national car maker, El Fouladh | industrial exports (+8% of trend in 2036), FDI, public investment (0.2% of GDP, 2027-2032) |
| `agriculture` | water (networks, effluents), Chaâl, Southern plan, cattle breed, dates, fishing | agricultural capacity (+3%), agricultural productivity, public investment (0.4% of GDP), concessional loans |
| `finance` | exchange rate, STB-BH, BNA, hotel holding company, sovereign fund | risk premium (−150 bp), FDI, tourism (+4%) |
| `social` | CNRPS, CNSS, CNAM (pension and health funds) | transfers: clearing of CNAM arrears in 2027 (+0.65% of GDP), then savings (−0.4% of GDP in 2036) |
| `etat` | six regions, digital administration, −35% of purely administrative staff | public employment (−0.9%/yr), productivity of services |
| `capital_humain` | education, research fund | public investment (up to 0.5% of GDP), long-run productivity |
| taxation | standard VAT 15%, top income-tax rate 30%, top corporate-tax rate 25%, contributions at 15% for new jobs | effective rates (below) |

The blocks `effectifs`, `social` and `etat` are not scaled in the variants (only delayed in the cautious variant); taxation applies from 2027 in all three variants. Exit from informality is not forced: in the model, lowering the informal share exogenously makes labour dearer instead of reflecting the lower cost of formality (trial: +3.9 points of unemployment in 2036).

**Statutory and effective rates.** The calibrated rates (`tau_v`, `tau_w`, `tau_c`, `tau_sc`) are effective rates. The sliders and the programme act on statutory rates, converted as follows (share of the revenue concerned, Taxation tab of the workbook): effective VAT = `tau_v` × (1 + 0.75 × (standard rate / 19% − 1)); income tax = `tau_w` × (1 + 0.35 × (top rate / 36% − 1)); corporate tax = `tau_c` × (1 + 0.45 × (top rate / 37% − 1)); contributions = (`tau_sc` + gap) × (1 − share) + reduced rate × share, the share of the wage bill at the reduced rate rising 3 points a year up to 15%. Benefits are still computed on contributions at 2026 rates: a reduced rate does not reduce pensions. With 2026 rates, the effective rates are exactly those of the calibration (baseline unchanged).

**Scenarios.** The list goes from 21 to 6: baseline, overall programme (central, cautious, success), double monetary and energy shock, end of direct BCT financing. The others can still be computed with `scenario(name)`. In the simulator, the slider group "Taxation (overall programme)" ("Fiscalité (programme d'ensemble)") sets the gaps for VAT, income tax, corporate tax, the overall contribution rate and the reduced rate for new jobs.

**Audit and corrections (12 December 2026).** Nuclear power was counted in electricity capacity but its output was not deducted from the gas burned: it therefore did not lighten the energy bill. Corrected (Python and JavaScript): nuclear output replaces that of gas plants. Other corrections: Bizerte port (LNG terminal: imported gas 5% cheaper from 2030, `gas_disc`; bunkering exported), STIR refining margin from 2030 (industrial exports +0.6%), 12% price premium on packaged agricultural exports (`pxA_add`), local share of foreign factories' purchases +10 points by 2036 (`lam_add`), public employment −0.5% a year instead of −0.9% (redeployment of staff), administrative simplification treated as an efficiency gain for firms, a lower risk premium and more FDI, and effects that continue after 2032 (tourism, human capital). The audit table (workbook, "Audit" tab) shows side by side, for each block, the expected figure, its translation in the model and the computed contribution.

2027-2036 results (`python programme.py`: `resultats_reformes.csv`, `resultats_reformes_contributions.csv`, `reformes.png`):

| | Baseline | Cautious | Central | Success |
|---|---|---|---|---|
| Average growth (%) | 1.35 | 2.16 | 3.09 | 3.71 |
| Unemployment 2036 (%) | 16.3 | 12.8 | 10.6 | 10.3 |
| Public debt 2036 (% of GDP) | 93.6 | 91.7 | 81.6 | 74.1 |
| Average current account (% of GDP) | −1.6 | −3.4 | −5.0 | −6.2 |
| Average inflation (%) | 10.3 | 10.0 | 8.7 | 8.0 |

The current account widens mainly because equipment (nuclear plant, factories) is imported and financed by FDI: current account plus FDI −0.8% of GDP on average (baseline −0.2%). In 2036, the nuclear plant cuts gas imports by about TND 5 bn. Contribution of themes to average growth (central variant): logistics, transport and industry +0.74 point; energy and mining +0.52; social protection and taxation +0.34; finance, investment and tourism +0.19; agriculture, water and fishing +0.11; human capital and research +0.11; State, administration and justice −0.22. Checks: maximum accounting gap 1.1e-9; Python-JavaScript parity 1.5e-13 (2026) and 5e-14 (2031); baseline and backtest unchanged.

**Recycled public investment and the exchange rate (12 December 2026).** New block `investissement_public`: savings in the administration, public enterprises and interest finance public investment raised by 2 points of GDP in 2034. Its return goes through productivity (A, I, C, S): elasticity of output to public capital 0.12 (Bom and Ligthart, 2014), public capital of 60% of GDP, depreciation 4% (`RENDEMENT_IG`, computed in `reformes()`). The programme's exchange-rate policy (`app_change`): above 4 months of reserves, the BCT lets the dinar appreciate. Results (central variant): average growth 3.55%, 2036 unemployment 8.6%, 2036 debt 81.8% of GDP, average current account −5.9%, average inflation 9.9%.

**Known limits.** Baseline inflation (8% in 2026, then 10-11%) is too high compared with observed values (5.3% in 2025, 5.6% in November 2026): the wage-price-exchange-rate loop (wage indexation, crawl of the dinar on the inflation gap `ke2`, pass-through to import prices) sustains it. The dinar therefore slides 50 to 60% in ten years, which inflates foreign-currency debt. 2026 unemployment (17.1% against 15%) and debt (92.6% against about 82%) are also higher than official figures, owing to broader definitions.

## 36. Recalibration of the price-exchange-rate block (December 2026)

**Why.** Simulated inflation for 2025-2026 (6.9% and 8.1%) clearly exceeded observed values (5.3% and 5.6%), the dinar almost never appreciated, even with abundant reserves, and the policy rate stayed stuck near 7% whatever happened.

**Changes (Python and JavaScript, parity checked in 2026 and 2031).**
- *Inflation measurement corrected.* Year-on-year inflation compared the index with its value five quarters earlier (`hist[0]`), instead of four (`hist[1]`). It overestimated inflation by about a quarter. This measure enters wages, land prices and distribution: the correction therefore also changes the real dynamics.
- *Wage anchor* `pi_T`: 6% → 4.5% (the recalibrated backtest gives about 5%).
- *BCT rate rule* (from Q2 2026): target rate = neutral real rate 2% + target 5% + 0.5 × (inflation − 5%), with a 3% floor; the rate closes half the gap each year. The reaction is partial, as observed (8% for 9.3% inflation in 2023). Before 2026, historical rates remain imposed. The gap set by the "policy rate" slider adds to the target rate.
- *Exchange rate*: the dinar appreciates above 4.5 months of imports of reserves (instead of 6), with a coefficient of 0.15 (instead of 0.10).
- *Programme*: the administered appreciation added to the "public investment" block is removed; it now comes from the exchange-rate rule.

**2015-2024 test (recalibrated parameters, `retro_2015_parametres.json`).** The exchange-rate crawl is fixed at its previous value (0.1169), because left free it worsened the exchange-rate criterion. Result: loss 47.2 (against 56.9 before), 3 criteria out of 4 (exchange rate, inflation, debt). The "turning points" criterion narrowly fails: 2022 inflation of 7.9% for a threshold of 8%. Error on 2015-2024 inflation: bias −0.26 point and standard deviation 1.12 points. Before recalibration, the bias was +3.35 points and the standard deviation 4.23 points (raw model).

**Effects (2027-2036 averages; unemployment and debt in 2036).**

| | Growth | Unemployment | Debt | Current account | Inflation |
|---|---|---|---|---|---|
| Baseline before | 1.35 | 16.3 | 93.6 | −1.6 | 10.3 |
| Baseline after | 1.22 | 16.8 | 98.9 | −1.4 | 6.3 |
| Central programme before | 3.55 | 8.6 | 81.8 | −5.9 | 9.9 |
| Central programme after | 3.56 | 8.4 | 86.4 | −5.9 | 6.4 |
| Cautious / success after | 2.34 / 4.25 | 11.4 / 7.3 | 96.5 / 77.8 | −3.7 / −7.1 | 6.7 / 5.3 |

Growth and employment change little; inflation falls by about 4 points. Debt rises by 4 to 5 points, because lower inflation erodes it less. The policy rate is 8% in 2028 and falls towards 7% (baseline) or 6.8% (programme) in 2036. The dinar still depreciates (2036/2026 index ≈ 1.38), but more slowly than the inflation gap with Europe would imply.

**Limits.** The 2026 debt level and unemployment still need to be realigned on official figures. The programme's current account remains in deficit: investment imports equipment faster than new capacity exports, and real appreciation limits the surplus.

## 37. Tourism recalibrated: receipts × 3 and effect on the current account (December 2026)

**Objective.** Tourism receipts in foreign currency multiplied by 3 from 2025 to 2036: from TND 8.1 to 24.4 bn at 2024 exchange rates, about +10.5% a year. This is more than Morocco after Open Sky (41 bn dirhams in 2005, 59 bn in 2007), because the weaker dinar makes Tunisia cheaper. Starting points: TND 8.1 bn of receipts in 2025 (BCT), 178,000 beds in operation, occupancy rate 43.6%.

**Mechanism.** New lever `tour_prog`: it multiplies only the tourism share of service exports (`theta_tour` = 0.42, i.e. 7.6 bn out of 18.2 bn in 2024). The old lever `tour_add` multiplied all services; it is now used only for shocks. The intensity (`_T_TOUR` = 0.486, i.e. +49% compared with the baseline in 2036) is calibrated to reach ×3 in the central variant. 30% of the gain (`tour_infra`, from 2030) depends on the "infrastructure" block (public transport, water): without this block, this gain disappears, which attributes contributions correctly. Hotels reopened by the holding company have been moved from the "finance" block to the "tourism" block, with about TND 15 bn of hotel investment from 2027 to 2035 (public investment for the holding, foreign investment for new beds). New output `BDP["tourisme"]` and two indicators in the simulators (receipts in current dinars and in foreign currency).

**Effect of the tourism block in 2036 (central programme, with and without this block).** Receipts +TND 12.0 bn, real GDP +4.3%, unemployment −1.5 points. Services balance +10.2 bn, but goods imports +11.9 bn (industrial products −8.0 bn, energy −1.9 bn): current account −1.9 bn, −0.1 point of GDP; −0.2 point on average over 2027-2036. Without hotel investment, the effect of receipts alone is +0.1 point.

**Why.** In the model, households spend all the extra income: consumption +16.8 bn for disposable income +16.7 bn. Firms invest more, financed by credit (+14.9 bn outstanding). About 55% of final demand for industrial products is imported. The State collects 9.5 bn more in taxes and spends 5.0 bn more: its balance improves by 4.5 bn. This is the logic of Keen and Minsky: a rise in external receipts feeds a cycle of credit and imports, not saving. A marginal propensity to consume close to 1 is probably high for tourism income, and this is a known limit of the model.

**Programme results.** Growth 3.65% (central), 2.35% (cautious), 4.39% (success); 2036 unemployment 7.9%, 11.2%, 6.5%; 2036 debt 86.0%, 96.6%, 77.3%; average current account −6.1%, −3.8%, −7.5%. The baseline is unchanged.

## 38. Regional module, equalisation fund and Crises tab up to 2036 (December 2026)

**Why.** Until now, each region kept its 2021 spending level and followed national growth. No reform could narrow the gap between regions.

**Regional module** (`distribution.regions`, `regionsModele` in JavaScript; a satellite with no effect on the national accounts):
- *Location of industries* (`REG_W`): regional shares of each industry's value added (agriculture in the North-West and Centre-West, industry in the Sahel, Tunis and the North-East, oil in the South-East, phosphate in Gafsa, services in Tunis). These are assumptions based on employment by governorate, because the INS does not publish regional GDP by industry. Only real growth is allocated, not inflation.
- *Local share of income* (`REG_LAMBDA`): 0.8 in agriculture, 0.7 in construction, 0.6 in services, 0.5 in industry, 0.3 in energy and mining, 0.1 in oil (rents of ETAP, CPG and the State).
- *Location of the programme's projects* (`REG_K`, block `regions`, `reg_loc` from 0.1 in 2027 to 1 in 2034): new activities go to the project sites (dry ports of Kairouan and Sidi Bouzid, clusters, Enfidha, Bizerte, Zarzis and Libya, Chaâl, Southern Plan, Centre pastures, tourism in the Sahel and Djerba, renewables in the South).
- *Deconcentration* (`reg_deconc`, up to 0.3): the regional share of the public wage bill (40% in Tunis) closes 30% of its gap to population.
- *Equalisation fund* (`pereq`, `PEREQ_PROGRAMME` = 1% of GDP, 0.5% in 2027): levied on each region in proportion to its income, paid out in proportion to poverty (population × 2021 rate). Transfers sum to zero. Net flows are therefore smaller than the fund: in 2036, TND 0.9 bn for the Centre-West and 0.2 bn for the North-West; Greater Tunis pays 1.1 bn net.
- "Regions" slider in the simulators (gap to the fund, from −1 to +4 points of GDP, from 2027). The regions table (Inequality tab) shows spending per person (Greater Tunis = 100) and net equalisation.

**2036 results (poverty, %)**: Centre-West 39.8 in 2024 → 33.9 in the baseline, 17.8 with the programme (19.0 without equalisation, 22.9 without the regional module); South-East 25.6 → 25.8 / 11.1; North-West 24.7 → 21.7 / 11.8; South-West 20.2 → 19.0 / 8.0; Greater Tunis 5.6 → 7.1 / 4.8. Spending per person in the Centre-West: 53% of that of Greater Tunis in 2024, 62% in the baseline in 2036, 77% with the programme. Each extra point of GDP of equalisation lowers Centre-West poverty by about 1 point (slider at +3: 14.7%). National growth does not change. In the baseline, the rise in agricultural prices and the decline of oil already change the map: the Centre-West improves, the South-East stagnates.

**Limits.** Fixed regional populations (no internal migration); estimated regional shares; computation on the INS's 7 statistical regions (Bizerte stays in the North-East) and not on the programme's 6 regions.

**Crises tab.** It existed only in the 2031 variant; it is now also in the main simulator, up to 2036: vulnerability map, phase diagrams, Minsky profiles, random simulations (crisis probabilities 2027-2029 and 2027-2036) and prevention rules. In the baseline, 200 draws give a 57% probability of at least one recession over 2027-2036, and no currency, banking or sovereign crisis.

## 39. Internal migration, urban pressure, productivity and prices (December 2026)

**Rule linking attractiveness and population** (`distribution.regions`, `regionsModele`): each quarter, each region's population share changes by `MIG_MU` × share × (attractiveness − average). Attractiveness is the log of relative living standards (spending per inhabitant), minus `MIG_THETA` × log of population relative to 2024 (congestion). Migration sums to zero. `MIG_MU` = 0.018 a year is calibrated on the growth of Greater Tunis (about +0.1 point of share a year). A region's income follows only half of its new inhabitants (`MIG_ETA` = 0.5): the arrival of migrants dilutes income per inhabitant, and their departure raises it. National poverty rates are aggregated with the populations of the moment.

**Urban pressure**: weighted average of relative log-populations (`REG_CONG`: Greater Tunis 1; Centre-East 0.7; North-East 0.5; South-East 0.3; others 0.2), minus the capacity added by the programme's transport network (`cong_cap` = 0.03 × logistics index). It feeds back into the core model in the next period:
- productivity of industry, construction and services × (1 − 0.3 × change in pressure) (`cong_ka`);
- market rents × (1 + pressure) (`cong_kl`).

These are assumptions: 10% more population in congested regions lowers productivity by 3% and raises rents by 10%.

**2036 results.**

| | Baseline | Programme |
|---|---|---|
| Share of Greater Tunis (24.4% in 2024) | 25.4% | 25.1% |
| Share of the Centre-West (12.9% in 2024) | 12.1% | 12.2% |
| Gross urban pressure | +1.8% | +1.3% |
| Urban pressure net of the transport network | +1.8% | −1.7% |
| Rents, compared with a model without this effect | +2.2% | −1.8% |
| Price index | +0.6% | −0.2% |
| GDP | 0 | +0.1% |

The programme slows concentration on Tunis without reversing it: that would require living standards in the interior to catch up with those of Tunis. Even equalisation of 4% of GDP only brings the share of Greater Tunis back to 24.9%. The productivity gain (about +0.5% in industry, construction and services) translates little into GDP, because the model's output follows demand. It mainly reduces costs and rents.

**2015-2024 test**: unchanged (loss close to 47, 3 criteria out of 4; 2022 inflation simulated at 8.0%).

## 40. Regional development funds: public enterprises' capital given to the regions (December 2026)

**Measure.** The State's share in the productive hubs (CPG, GCT, STIR, El Fouladh, ETAP's share) is transferred to regional development funds. Allocation is in proportion to where value added is produced (`REG_EP`): CPG 100% to the South-West; GCT, STIR and El Fouladh 35% to the North-East, 35% to the South-East, 15% to the Centre-East, 15% to the South-West; ETAP 70% to the South-East, 20% to the South-West, 10% to the Centre-East. The funds receive these enterprises' public dividends (previous period) and invest them in their region. The State loses this revenue: public investment rises by the same amount and so does the deficit (`FUND`, `fonds_reg`, `fonds_br`).

**Network enterprises stay with the State** (ports, Tunisair, Tunisie Télécom, SNCFT, STEG). In proportion to their value added, they would go mainly to Greater Tunis, since 60% of their value is produced there. A first trial showed that the rule extended to all public enterprises gave TND +0.8 bn net to Greater Tunis in 2036 and −0.5 bn to the Centre-West.

**Programme**: 100% from 2027 (`FONDS_REG_PROGRAMME`). Slider "Public capital of productive hubs transferred to regional funds" in the "Regions" group (gap from −100 to +100 points).

**Effects in 2036 (programme with and without the funds).**
- Investment by the funds: TND 0.8 bn in 2028, 1.3 bn in 2032, 1.6 bn in 2036.
- Net investment received beyond the national share: South-West +0.40 bn, South-East +0.30 bn; the other regions receive a little less than with national public investment.
- Poverty: South-West 7.7 → 7.0%; South-East 10.6 → 10.4%; Centre-West 16.5 → 16.2% (effect of national growth).
- Growth +0.06 point a year, unemployment −0.2 point, public debt unchanged (growth offsets the loss of dividends), inflation +0.4 point.

The Centre-West and the North-West have no large productive public enterprise. They benefit from the measure only through national growth. A solidarity share, allocated according to poverty like equalisation, is a possible variant.

**Overall programme**: growth 3.72% (central), 2.38% (cautious), 4.50% (success); 2036 unemployment 7.7%, 11.2%, 5.9%; 2036 debt 86.2%, 96.8%, 79.3%. The productivity of the funds' public capital is not counted (cautious assumption).

## 41. North-West cereal agri-food hub (December 2026)

**Measure** (block `pole_agro_no`, theme 3). A hub centred on North-West cereals: durum wheat, barley, triticale, maize and irrigated fodder. It makes pasta and couscous, animal feed and dairy products. Cereal imports amounted to 2.62 Mt and TND 2.28 bn in 2024 (Cereals Office), and maize makes up about 65% of compound feed.

**Levers:**
- agricultural capacity +1.5% in 2035 and agricultural productivity +0.1 point a year (yields, dairy herd);
- industrial exports +0.4% (pasta, couscous, dairy products to Libya and Africa);
- public investment of 0.05 to 0.1% of GDP a year from 2027 to 2033 (silos, collection centres, feed mills, dairies; capital held by the North-West regional fund) and foreign partners (`fdi_add` up to 0.1);
- location: up to 15% of new agricultural growth and 8% of new industrial growth fixed in the North-West (`pole_no_A`, `pole_no_I`, applied to the regional key).

**Effects in 2036 (programme with and without the hub).**
- North-West poverty: 11.1% → 10.3%; spending per person: 91% → 94% of that of Greater Tunis.
- North-West population: 9.91% → 9.94% (fewer departures).
- Growth: +0.04 point a year (3.72% → 3.76%); debt: −0.2 point; inflation unchanged.
- Unemployment: roughly neutral (−0.2 point on average in 2036, +0.1 point at year end). Agricultural productivity gains save labour.
- Food balance: TND +0.2 bn, but the goods balance worsens (−0.9 bn): the extra income buys imports.
- The other regions lose a little of their share of agricultural and industrial growth (zero sum).

**Overall programme**: growth 3.76% (central), 2.40% (cautious), 4.56% (success); 2036 unemployment 7.8%, 11.1%, 5.8%; 2036 debt 86.0%, 96.7%, 77.9%.

## 42. Libyan reconstruction: intensity slider, four channels, location in the South-East (December 2026)

**Before**: the "Zarzis and the Libyan market" block only added exports of goods and services (TND 0.1 to 1.7 bn at 2024 prices, from 2027 to 2036), i.e. +0.07 point of growth.

**Now**: an intensity (`libye_int`, 1 in the programme; function `libye`, `libyeModele` in JavaScript) multiplies four paths (`lib_x`, `lib_btp`, `lib_rem`, `lib_fdi`):
- exports of goods and services: TND 0.1 to 1.7 bn (Zarzis, formal channel; 2.47 bn exported in 2025);
- Tunisian construction and engineering work in Libya (construction, studies, supervision), counted as service exports: up to 0.8 bn in 2036;
- remittances from Tunisian workers back in Libya: up to 0.5 bn a year;
- Libyan investment in Tunisia: up to +0.1 on the FDI multiplier.

Intensity 1 corresponds to about TND 3 bn a year in 2036, a little over 1% of reconstruction needs estimated at 135 billion dollars over ten years (low assumption). Estimates go up to 570 billion (CEPEX), and Tunisian firms have been kept out of the reconstruction of the East in favour of Turkish and Egyptian firms. Hence a slider from 0 to 4 (gap −1 to +3).

**Regional location**: exports and construction 50% in the South-East (Medenine, Zarzis, Ben Guerdane), 20% in the Centre-East (Sfax), 15% in Greater Tunis; remittances according to the workers' origin (South-East 40%, Centre-East 20%, Centre-West 15%).

**Effects (central programme, 2036).**

| Intensity | Growth | Debt | South-East poverty | South-East spending (Tunis = 100) |
|---|---|---|---|---|
| 0 (no Libya) | 3.69% | 87.2% | 10.5% | 96 |
| 1 (programme) | 3.84% | 85.8% | 8.1% | 101 |
| 2 | 3.95% | 82.7% | 6.9% | 106 |
| 3 | 4.04% | 80.5% | 6.0% | 111 |

The current account does not improve: the extra income buys imports.

## 43. Slider for imposed private investment (December 2026)

**Mechanism** (`inv_priv`, share of GDP; 0 = Keen function). When it is active, desired private investment in industry, construction and services is no longer computed by the Keen function (profitability, capacity utilisation, credit rationing). It is set at the chosen share of GDP, split between the three industries like desired investment, and reached in about a year (`inv_priv_b` = 1, instead of 0.22). Bank credit finances what exceeds internal funds, without rationing. The scope covers neither FDI, nor agriculture, energy, mining or housing: about 4.7% of GDP in 2026, for total private investment of about 10.8%. New indicator `INV_priv`.

**Effects (2036; growth and current account averaged over 2027-2036).**

| Scenario | Imposed | Growth | Total investment | Unemployment | Public debt | Private debt | Current account | Inflation |
|---|---|---|---|---|---|---|---|---|
| Baseline | model (≈ 5%) | 1.22 | 9.1 | 16.9 | 98.6 | 62 | −1.4 | 6.3 |
| Baseline | 12% | 2.05 | 16.4 | 13.7 | 90.8 | 90 | −5.4 | 10.1 |
| Programme | model (≈ 6%) | 3.83 | 15.8 | 7.1 | 86.2 | 70 | −6.5 | 6.5 |
| Programme | 12% | 4.23 | 21.6 | 9.3 | 71.9 | 98 | −9.0 | 9.5 |
| Programme | 16% | 4.44 | 25.5 | 11.2 | 68.1 | 108 | −10.5 | 12.5 |

**Reading.** More private investment raises growth and reduces public debt, but it is financed by credit and imports equipment. Above about 10% of GDP, the economy overheats: inflation rises, the BCT raises its rates, the current deficit widens and corporate debt exceeds 100% of GDP, which exposes the economy to a Minsky-type crisis (Crises tab). Unemployment even rises again, because inflation cuts real wages and consumption. This is the external financing constraint described above: investing more is not enough without exports and saving to match.

## 44. Permanent-income consumption and structural transformation (13 December 2026)

**1. Household consumption.** Previously, households consumed a fixed share of their current income (0.88 for wage earners, 0.77 for others); with the wealth effect, all new income ended up spent, and no external gain could improve the current account. Now (Friedman): target consumption = average propensity × permanent income + marginal propensity × (current income − permanent income) + wealth effect.
- Marginal propensity out of transitory income: 0.6 for wage earners, 0.4 for other households (`cons_mt`).
- Permanent income follows inflation and trend growth of 1.2% a year (`cons_g`). It absorbs the remaining gap at 15% a year (`cons_lp`), i.e. about 6 to 7 years. Only growth above trend is saved at first.
- 2015-2024 test: 4 criteria out of 4 (against 3); 2022 inflation rises to 8.3%; loss unchanged (47.2).
- Baseline: growth 1.35% (against 1.22), current account −1.7%.

**2. Structural transformation** (block `transformation`, theme 8). An index from 0 to 1: nothing before 2029, then an S-shaped rise up to 2036 (lags of research, training and large equipment). It is multiplied by the conditions in place: transport network 30%, energy (nuclear 15%, energy and Bizerte 15%), skills and research 40%. At full strength (intensity 1):
- industrial exports +30% (range, quality, new industries) (`tr_x`);
- service exports +15% (`tr_xs`);
- import shares of industrial goods bought by households, firms (equipment) and the State −15% (local integration) (`tr_m`).

Calibration: intensity 1 lies between Morocco (≈ 0.5) and Malaysia (≈ 2), on the judgement that Tunisia's potential exceeds Morocco's without reaching Malaysia's, for lack of a neighbouring hub such as Singapore. Slider "Structural transformation: intensity" (0 to 2.5). New indicator: goods balance excluding energy.

**Effects (central programme).**

| Intensity | Growth | Unemployment 2036 | Debt 2036 | Current account 2031 → 2036 | Non-energy goods 2036 |
|---|---|---|---|---|---|
| 0 | 3.64% | 7.4% | 89.2% | −6.5 → −5.0% | −8.6% |
| 0.5 (Morocco) | 4.13% | 5.9% | 81.6% | −6.3 → −3.9% | −6.6% |
| 1 (programme) | 4.60% | 4.4% | 73.5% | −6.1 → −3.1% | −5.1% |
| 2 (Malaysia) | 5.37% | 3.7% | 59.6% | −5.6 → −1.0% | −2.1% |

The J-curve appears: the current deficit widens until the early 2030s (imported equipment), then narrows as new activities export and the local share rises.

**External effect of the blocks with the new consumption** (2036, in points of GDP): tourism +0.13; Libya +0.03; North-West hub −0.11. These blocks remain mainly engines of growth and employment; external balance comes from structural transformation.

**Overall programme**: growth 4.60% (central), 2.72% (cautious), 5.69% (success); 2036 unemployment 4.4%, 8.8%, 4.0%; 2036 debt 73.5%, 92.6%, 61.4%; average current account −5.1%, −3.6%, −6.0%.

**Limits.** The model has no labour ceiling: unemployment of 4% assumes a sufficient supply of skilled labour, which requires retaining graduates and training quickly. The transformation parameters are judgements calibrated on foreign experience, to be tested by a sensitivity analysis.

## 45. Reconciliation tab (December 2026)

A new tab in the simulators, which makes the model's stock-flow consistency visible (computed in `moteur.js`, fields `BIL`, `NLS`, `VER` for each quarter):

1. **Balance-sheet matrix** at the end of the chosen year, in TND bn, current prices: fourteen financial instruments in rows, seven sectors in columns (wage-earner households, other households, firms, banks, State, BCT, rest of the world), assets +, liabilities −.
   - Each financial row satisfies assets − liabilities = 0.
   - Each column gives the sector's net financial wealth, then its net worth including productive capital and land.
   - Banks' net worth equals their capital, and the BCT's equals its net worth tracked through flows.
   - Net financial wealth sums to zero, and the country's net wealth equals its capital and land minus its net debt to the rest of the world.
2. **Net lending and borrowing** by sector and year; they sum to zero.
3. **Identity checks** by year (maximum gap over the four quarters): net lending sums to zero, GDP by expenditure = GDP by income, BCT net worth (stock = flow), saving = investment. Gaps are of the order of 10⁻¹¹ to 10⁻⁹ TND bn, i.e. computing round-off.

A useful reading: the row "Net BCT refinancing of banks" becomes negative for the BCT in several scenarios, because BCT financing of the Treasury leaves excess liquidity that banks place with it.

## 46. Government tab (December 2026)

A new tab in the simulators, which presents the State's accounts for the composite scenario (field `GOV` for each quarter in `moteur.js`; annual flows = average of the four quarters).

**Three stacked bar charts, in the format of the Kalecki inflation decomposition** (in % of GDP): one block per item, positives above zero, negatives below, and a black dot for the year's total.
1. *Revenue* (9 items): VAT, customs duties, income tax, social contributions, tax on companies and banks, BCT profits, dividends of public enterprises and banks, surplus on energy prices, other revenue.
2. *Spending* (8 items): civil-service wages, purchases of goods and services, transfers and social assistance, benefits of the social funds, subsidies, interest on debt, public investment (including water), recapitalisations and guarantees.
3. *Deficit financing* (6 sources): BCT, households and non-banks, banks, net external market borrowing, concessional loans, exceptional financing; the black dot is the deficit.

**Reconciliation table** (TND bn), year by year:
- revenue item by item, total, gap (= 0);
- spending item by item, total, gap (= 0);
- budget balance, financing by source, gap between balance and financing (= 0);
- debt at the start of the year + financing + exchange-rate effect and other (residual) = debt at the end of the year, then in % of GDP.

The debt residual, about TND 2 to 4 bn a year in the baseline, is mainly the revaluation of foreign-currency debt when the dinar depreciates. The table's debt ratio relates end-of-year debt to the year's average GDP, hence a gap of 1 to 2 points with the debt indicator of the pivot table.

## 47. Shock scenarios reactivated: double climate and energy shock, with or without the IMF (December 2026)

- `choc`: "Double climate and energy shock": two-year drought (rainfall −20% in 2026-2027, then −0.8% a year), gas price ×1.7 in 2026-2027 then ×1.4, world food inflation +2.5 points a year from 2026 to 2035.
- `choc_fmi` (new): the same shock, plus a programme with the IMF and donors: concessional loans of 1.5% of GDP a year from 2027 to 2029 and reform of energy tariffs (+7% a year from 2027).
- `double` (monetary and energy) remains available.

Both scenarios appear in the menus of both simulators, with Python-JavaScript parity.

**Effects compared with the baseline.**

| | Double shock 2027 | Double shock 2036 | Shock + IMF 2028 | Shock + IMF 2036 |
|---|---|---|---|---|
| Real GDP | −3.9% | −1.2% | −2.1% | −1.9% |
| Inflation | 11.6% (base 7.9) | 8.9% (base 6.5) | 11.2% (base 8.4; 12.4 without IMF) | 9.3% |
| Unemployment | 18.9% (base 16.7) | 16.9% | 18.3% | 17.0% |
| Current account | −4.8% of GDP (−6.2% in 2026) | | | −2.1% (−3.3% without IMF) |
| Reserves | | | 3.7 months (3.4 without IMF) | |
| Public debt | 98.1% (base 92.7) | | | 97.0% (95.3% without IMF) |
| Poverty | | 19.6% (base 16.3) | | |

The IMF programme stabilises the external side (reserves, current account) and slows inflation in 2028-2030. In return, the continuing rise in energy tariffs weighs on activity (GDP −1.9% in 2036 against −1.2% without the IMF) and rekindles inflation at the end of the period; the loans add 1.7 points of debt. Average 2027-2036 growth looks higher than in the baseline (1.53% against 1.35%) only because it starts from a low point.

## Sources for the estimates and the public/private accounts

- World Bank, World Development Indicators (API): NE.GDI.FTOT.ZS, NE.GDI.FPRV.ZS, NY.GDP.MKTP.CN, NY.GDP.MKTP.KD.ZG, SL.UEM.TOTL.ZS, FP.CPI.TOTL.ZG, FS.AST.PRVT.GD.ZS, SL.TLF.TOTL.IN, NY.GNS.ICTR.ZS.
- Penn World Table 11.0, labour share (FRED, LABSHPTNA156NRUG).
- IMF, Tunisia, 2021 Article IV consultation (country report 21/44): public enterprises.
- World Bank, Tunisia Economic Monitor, autumn 2025.
- INS, institutional sector accounts (reported by Managers.tn, "Qui investit en Tunisie ?").
- EBRD, Tunisia country strategy 2026-2031.
- INS, notes on the labour force survey (ENPE) Q1 and Q2 2024; RGPH 2024 (participation and employment rates by sex).
- ILO, modelled estimates 2019 (female employment by sector, status in employment).
- INS, foreign trade 2024; BCT, annual report 2024 (balance of payments).
- BCT, banknotes and coins in circulation (end-2024, end-2025, August 2026), reported by La Presse/AllAfrica and Business News; cheque clearing statistics (H1 2026).
- Ilboursa, "La réforme du chèque en Tunisie a-t-elle détruit le crédit fournisseur ?" (Sept. 2026); Mondafrique (Feb. 2025, estimate by the ALERT association); Ecotous (Oct. 2025).
- Ilboursa (April 2025 and 2025 review of the two scandals); Universnews; Olive Oil Times (Oct. 2025); Entreprises Magazine and WMC (TSI case); Managers (BH Bank financial statements 2024 and 2025); Kapitalis/ONAGRI (olive-oil exports 2024/25).
- BVMT, annual reviews 2024 and 2025 and 2026 indicators (Webmanagercenter, La Presse, L'Économiste maghrébin, Business News, Tunisie Numérique, AllAfrica); Trading Economics (TUNINDEX on 2 December 2026); CEIC (P/E 2007-2024); Sika Finance (primary market 2021-2025).
- Libya: 2025 trade (Webmanagercenter, August 2026); reconstruction needs (African Manager; CEPEX via African Manager); exclusion from the reconstruction of the East (L'Économiste maghrébin, July 2024).
- Cereals Office (via L'Économiste maghrébin, 2026): 2024 cereal imports; Diwan FM via AllAfrica (August 2025): share of maize in compound feed.
- BCT, tourism receipts 2024-2025 (Webdo, L'Économiste maghrébin, January 2026); Ministry of Tourism, capacity in operation and 2025 occupancy rate (Tunisie Numérique); Morocco, tourism receipts 2005-2007 (L'Écho touristique, TourMaG).
- BCT, annual banking supervision report 2024 (classified loans: 14.5% overall, 19.9% for private firms), reported by La Presse, L'Économiste maghrébin and Webmanagercenter (November 2025).

## 48. Other State revenue, broken down on the 2025 budget

The former "Other revenue" item (about TND 11 bn in 2027) was a lump sum calibrated on the 2024 deficit. It is now broken down according to the execution of the 2025 budget (Ministry of Finance):

| Item | Base | Rate | 2025 model | 2025 budget |
|---|---|---|---|---|
| Excise duties (excluding customs) | household consumption | 1.8% | 2.2 bn | 4.24 bn, of which ≈ 2.04 collected on imports and counted in the model's duties |
| Other indirect taxes (registration, stamp duty, petroleum products, miscellaneous taxes) | GDP | 4.06% | 7.0 bn | 7.08 bn |
| Other direct taxes | GDP | 0.79% | 1.4 bn | ≈ 1.38 bn |
| Calibration gap | GDP | −0.55% (computed) | −1.0 bn | — |
| Consolidation measures | GDP × (debt − 90%) × 0.30 | — | 0.1 bn | — |

The "Customs duties" item becomes "Import duties and taxes" (5% of imports: customs duties 2.28 bn and excise duties on imports). The calibration gap is the residual that reproduces the 2024 deficit: −0.55% of GDP, the small balance the model cannot attribute. All these items are still levied on households; the accounts, Python-JavaScript parity and the 2015-2024 test are unchanged (loss 47.2; accounting gap 1e-9).

## 49. Corrections to the reconciliation table (December 2026)

An audit of the balance sheets revealed four inconsistencies, corrected in both engines (parity checked):

1. **Consumption of low-income and informal households (H2).** Their consumption was fixed at 43.7% of total consumption while their income represents about half: they saved 22% of their income (7.5% of GDP a year) and their deposits rose from 14 to 260 bn in 2036, while those of wage earners fell. Now H2 consumes 95% of its disposable income in 2024 (`c_h2`), and wage earners the rest of observed consumption; H2's share of consumption becomes 53%. Net lending in 2024: wage earners +4.5% of GDP, H2 +1.3%.
2. **Housing.** Housing stock of both household groups, accumulated from their housing investment (depreciation 2%/yr, initial stock 1.5 × 2024 GDP at replacement cost, allocated like 2024 investment).
3. **Public infrastructure.** Stock accumulated from public investment, desalination and irrigation (depreciation 3%/yr, initial stock 0.8 × GDP). These two stocks enter no behaviour: they complete the balance sheets.
4. **Bank capital.** Banks' net profit is calibrated on 2024 (TND 1,576 m, BCT) through fees paid by wage-earner households (`fee_b`, 0.76% of loans, calibrated on a simulation of 2024); payout ratio 48.4% (2024); dividends are cut to zero as the capital-to-loans ratio falls from its 2024 level (11%) towards the 9.5% target. The 2015-2024 test does not use this calibration (`benef_b0=None`).

Effects (baseline / central variant): growth 1.56% / 4.54%; 2036 unemployment 15.1% / 6.7%; 2036 debt 91.3% / 67.9%; average inflation 7.5% / 6.4%. 2015-2024 test: 4 criteria out of 4, loss 44.8.

Still to be dealt with: in the central variant, banks' interest margin is squeezed after 2032 (rate gap linked to debt service, deposits growing faster than loans) and the capital-to-loans ratio falls to 6% in 2036; the excess liquidity banks place at the BCT (85 bn in 2036 in the baseline) comes from direct BCT financing of the State (it disappears in the scenario without that financing).

## 50. Bank fragility when rates fall: a warning, with no corrective rule (December 2026)

A rule by which banks would raise their margins when their capital falls was tried and then rejected: it worsened the 2015-2024 test (two criteria exceeded), and under-capitalised Tunisian banks keep operating without raising their margins. The model therefore lets the margin shrink and makes the risk visible:

- Crises tab: new warning family "Bank profitability (falling rates)": margin between loan and deposit rates (orange below 2 points, red below 1 point) and return on equity (orange below 5%, red below 0); it enters the vulnerability index;
- "Money and banks" indicators: margin, net profit, return on equity, public recapitalisation.

In the central variant, the margin falls from 2.8 points (2024) to 1.2 points in 2036, profitability turns negative after 2035 and the capital-to-loans ratio falls from 11.6% to 5.9%: the fall in rates and the abundance of deposits that come with the programme create a systemic banking risk, which calls for measures (capital buffers, margin floor, scheduled recapitalisation). The success variant is even more exposed (return of −60% in 2036). Results and 2015-2024 test: those of section 49 (4 criteria out of 4, loss 44.8).

## 51. Banks and the financing of the State: three measures of the programme (December 2026)

Ninth theme of the programme, from 2027, in all three variants (`BANQUES_PROGRAMME`, removable with `sans=("banques_div",)`, `("banques_recap",)`, `("banques_bct",)`):

2. **Dividends capped** at 35% of profit (BCT rule for the 2024 financial year), in addition to automatic retention when the ratio falls (section 49). Slider "Bank dividends: cap".
3. **Scheduled recapitalisation of public banks** (STB, BNA, BH: 38% of the sector): each year the State contributes half of their share of the gap to a capital-to-loans ratio of 10%; public spending counted with guarantees to banks. Slider "Scheduled recapitalisation". Central variant: 3.9 bn from 2032 to 2036.
4. **End of direct BCT financing of the Treasury**: half in 2027, nothing thereafter; the Treasury borrows from banks and the market, which absorbs excess liquidity and pays banks the rate on securities. Existing slider "Direct financing by the BCT".

Effects (central variant, each measure alone / all three): growth 4.54% → 4.55 / 4.66 / 4.69 / **4.78%**; 2036 unemployment 6.7% → **5.8%**; 2036 debt 67.9% → **65.0%**; average inflation 6.4% → 6.9%; 2036 capital-to-loans ratio 5.9% → **8.0%**; return on equity −5% → +5%. The dividend cap alone adds almost nothing: automatic retention already cuts dividends when the ratio falls.

Limit: these measures do not act on the cause, the squeeze of the margin between loan and deposit rates (1.4 points in 2036). The ratio stays below the 9.5% target after 2033 and the success variant remains exposed (return of −42% in 2036, ratio 6.3%): the warning in the Crises tab stays on. 2015-2024 test unchanged (measures after 2027): 4 criteria out of 4, loss 44.8.

## 52. Output and income: two readings of GDP (Reconciliation tab)

Two stacked bar charts (TND bn, current prices, annual average) and a table:

- **Output (P)**: value added of each industry at market prices, including trade margins (agriculture and fishing, industry, energy, construction, market services with banks, crude oil and mining), general government (wage bill), smuggling and parallel exchange, net taxes on products (VAT collected and evaded, duties, minus the energy subsidy).
- **Income (Y)**: wages and contributions in the formal private sector (including banks), public wages, informal mixed income (informal value added, evaded VAT, smuggling margin, parallel exchange premium), gross operating surplus of formal firms (before interest, taxes and depreciation), net taxes on products (VAT collected and duties minus the subsidy).

The table checks P − Y = 0 and P − GDP (expenditure) = 0 and gives the shares of wages, the informal sector and corporate surplus. Baseline: wages 39.8% of GDP in 2024 and 36.0% in 2036, informal sector 29.0% then 30.0%, corporate surplus 25.0% then 27.7%. Output `PY` of the JavaScript engine (display only: no effect on results).

## 53. Capped agricultural price and agriculture at producer prices (December 2026)

Finding: in the double climate and energy shock, agricultural value added was multiplied by 6 from 2026 to 2036 while volume falls by 21%. Causes: the shortage premium of the administered chains (up to +78%) applied to the price of all agriculture and fed on itself; the margins of importers of agricultural products were counted in agriculture.

Corrections:
1. **Cap on the agricultural price** at 1.5 times import parity including duties (`pA_plaf`): beyond that, imports take over. The 2015-2024 test stays at 4 criteria out of 4 (loss 44.8; 2024 debt −3.9 points).
2. **Agriculture at producer prices** (Reconciliation tab): the shortage premium (price above the no-shortage target price) and margins on agricultural imports move to the row "Trade: shortages, smuggling, parallel exchange, agricultural imports".

Agricultural value added 2026 → 2036: baseline 20.3 → 33.2 bn (×1.6, prices ×2.1); double shock 20.2 → 43.9 bn (×2.2, prices ×2.8: a real fall); central programme ×2.0. The shortage and trade rent reaches 33 bn in 2036 in the baseline and 58 bn in the double shock.

Results: baseline growth 1.47%, 2036 unemployment 15.6%, debt 93.3%, inflation 7.0%; central programme 4.75%, 5.4%, 68.2%, 6.3%; cautious 2.89%; success 5.78%.

## 54. Labour market: frictional unemployment and speed of formalisation (December 2026)

Finding: in the success variant, unemployment fell to 0% in 2035 then rose back to 8.2% in 2036, while informal employment fell from 26% to 7% in a year. Employment was limited only by demand, and formalisation had no maximum speed.

Corrections (Python and JavaScript):
1. **Frictional unemployment** `u_min = 4%`: when labour demand exceeds the available labour force, the excess is taken from informal employment (informal workers are drawn to formal jobs; informal output is produced with fewer, better-paid workers).
2. **Speed of formalisation** `sig_vmax`: an industry's informal share falls by at most 2.5 points a year. Labour scarcity can add a fall in the informal share of total employment (3 to 4 points a year at most in the success variant).

Unemployment / informal employment in 2036: baseline 15.6% / 42.2%; central 4.0% / 26.5%; success 4.0% / 21.2%; cautious 7.8% / 37.5%. Results: central growth 4.74%, debt 72.0%, inflation 6.1%; success 5.89%, debt 61.5%; cautious 2.89%. 2015-2024 test unchanged: 4 criteria out of 4, loss 44.8.

## 55. Housing data updated (December 2026)

Sources: INS (RGPH 2024, Flash Logements, September 2025; property price index, Q4 2025), BCT (loans to individuals, end-2024, end-2025 and September 2026), Mubawab (2025 review).

| Datum | Value | Use in the model |
|---|---|---|
| Housing stock 2024 | 4.27 million (80.7% occupied, 0.38 million secondary or owned by Tunisians abroad, 0.42 million vacant); 3.29 million in 2014 | check on the stock: 1.5 × GDP ≈ TND 60,000 per dwelling (replacement cost excluding land); 97,600 new dwellings a year for 5.1 bn of investment ≈ TND 52,000 per new dwelling |
| Owners / tenants | 75% / 17.9% (620,000 households) | documentation |
| Loans for home purchase | 13.523 bn at end-2024; 13.325 bn at end-2025 (−1.5%, first fall since 2011); 13.2 bn at end-September 2026 | initial stock `Mort` (instead of the balance 13.57); initial growth `mort_g0` = −1.5% (instead of +1%) |
| Loans for home improvement | 10.95 bn at end-2024; 11.27 bn at end-2025 | counted with consumer credit (it often finances current spending) |
| Price of built property | +5.6% year on year in Q4 2025 (land +3.9%); Mubawab: prices +7%, rents +7.5% | check: the model gives +5.4% for land and +6% for market rents in 2025 |

The model's housing credit now falls in 2025 (13.52 → 13.29 bn; observed: 13.33 bn), whereas it used to rise (13.85 bn at end-2025). The 2015-2024 test scales housing credit back to 2014: 4 criteria out of 4, loss 44.7. Results: baseline growth 1.48%, 2036 debt 93.1%; central programme 4.74%, unemployment 4.0%, debt 71.9%.

## 56. Value of the housing stock at market prices (December 2026)

User's remark: actual prices of new homes are at least two or three times the orders of magnitude used (TND 52,000 to 60,000 per dwelling, which were average construction costs derived from housing investment in the national accounts, not prices).

Prices collected (computed on the user's computer):
- **New social housing** (SNIT, Sidi Hassine and Ezzahrouni, 2025-2026; SPROLS, Mourouj 3, 2026): TND 1,940 to 2,740/m², median 2,270; median price TND 176,000 (two-room flat of 44 m² at 117,000, four-room flat of 97 m² at 221,000).
- **Existing homes, Tecnocasa listings** (issue no. 53, July 2024; 206 flats in Greater Tunis, Cap Bon, the Sahel and Sfax): median TND 2,800/m² (quartiles 2,100 and 3,500); flats of 60 to 110 m²: median price TND 230,000; working-class and middle-income neighbourhoods: TND 1,840/m², median price 215,000.

Value of the stock: 4.27 million dwellings × 100 m² (assumption) × TND 1,840/m² in towns and 800/m² in rural areas (assumption) ≈ 666 bn, i.e. 3.9 times 2024 GDP (range 3.35 to 4.86 depending on the prices used), of which buildings 65% and land 35%.

Retained: `kh0` = 2.55 (buildings, instead of 1.5); the housing stock enters no behaviour, and the 2015-2024 test is unchanged (loss 44.7, 4 criteria out of 4). Not retained: also raising the value of land (`valeur_fonciere` from 0.8 to 1.53); it enters the wealth effect on consumption and slightly worsens the test (loss 45.4, 4 criteria out of 4). Still to be dealt with: housing investment in the national accounts (about 5 bn a year, 18% of GFCF according to the OECD) looks low in view of these prices and of the 97,600 new dwellings a year between 2014 and 2024.

## 57. Land titling reform (programme, December 2026)

New block `fonciere` of the programme (theme 10), from 2027, in all three variants; slider "Land reform: share of titled dwellings"; indicator "Titled dwellings (share of the stock)".

Finding: about 480,000 titled dwellings out of 4.27 million (11%, Africa Housing Finance Yearbook 2024 and RGPH 2024, a figure confirmed by the user); 38% of the dwellings built each year are built without a permit; the administration does not know about unregistered sales; credit finances only about 6,400 dwellings a year.

Programme: regularisation of buildings without permits and of private deeds, registration of public housing estates, digital land registry; titled share raised to 53% in 2036; cost 0.05% of GDP a year from 2027 to 2032.

Effects per extra point of titled share (`tit_add`, assumptions): new mortgage loans × (1 + 2·tit_add); household housing investment × (1 + 0.3·tit_add); loan losses (firms and housing) × (1 − 0.6·tit_add), as collateral becomes enforceable; credit margin − 1.2 points × tit_add; other indirect taxes (registration, stamp duty) × (1 + 0.2·tit_add).

Central variant, with / without the block: housing credit 44.9 / 26.6 bn in 2036; housing investment 22.7 / 20.3 bn; loan losses 3.0 / 3.8 bn; 2036 public debt −1.3 points; growth +0.01 point. Whole programme: central 4.75%, debt 70.6%; cautious 2.91%; success 5.94%, debt 58.8%. Baseline and 2015-2024 test unchanged (loss 44.7). The reform does not solve the squeeze of the bank margin: capital-to-loans ratio 8.4% in 2036.

## 58. "Argentine-style shock therapy" scenarios (December 2026)

Two quarterly scenarios, to compare with Argentina's 2024-2026 experience (recession, credit-led recovery, new recession):

- `therapie_choc`: from 2027, a 50% devaluation in Q1 (new variable `deval`), public spending −3% a year (floor −15%), public investment −1 point of GDP, public employment −1% a year, doubled consolidation, end of direct BCT financing, administered prices +15% in 2027 then +7% a year.
- `therapie_choc_credit`: the same, plus credit loosening in 2028-2029 (margins −2 points, consumer credit +50%, mortgage credit +30%, prudential rules lifted) and a rate rise of 8 points in 2030-2031.

Results (growth 2027 to 2032): shock alone 0.7 / 3.3 / 2.0 / −0.4 / −0.1 / 1.2%; with the credit cycle 0.7 / 6.3 / 1.0 / −3.1 / 1.3 / −0.3%. Inflation 30% in 2027; real wages −12% in the first year and still 15 to 18% below the baseline in 2034; share of "Ponzi" firms from 10% to 21-24% after the rate rise; bank capital towards 5%. Differences from Argentina: devaluation quickly revives Tunisian exports (no fall in GDP in 2027); without extra reserves, the dinar keeps depreciating. The credit boom and the rate rise are imposed, not produced by the model. Baseline and 2015-2024 test unchanged.

## 59. GitHub repository and automatic validation

The folder is ready to be published as a private GitHub repository (see `GUIDE_GITHUB.md`). The workflow `.github/workflows/validation.yml` runs `pytest` on every push and on the 1st of each month: rules on the data (`tests/test_donnees.py`), accounting identities of the 10 scenarios (`tests/test_identites.py`), Python/JavaScript parity for 2036 and 2031 (`tests/test_parite.py`), 2015-2024 backtest with the 4 criteria and a loss capped at 44.7 (`tests/test_retro.py`). Local run: `pip install -r requirements.txt` then `pytest -v`. Citation: `CITATION.cff` (Khalil Ben Ammar; code under the GNU AGPL v3 or later, texts, compiled data and figures under CC BY 4.0).

## 60. Youth unemployment (15-24)

A satellite indicator, with no feedback on the model (which does not distinguish ages). The odds ratio between youth unemployment and total unemployment, u_y/(1−u_y) ÷ u/(1−u), is assumed constant; it equals 3.45 (geometric mean of 9 INS quarters, 2022Q3-2025Q4, `CHOMAGE_JEUNES_OBS` in `donnees_tunisie.py`). Over these quarters, the rule reproduces the observed rate to within ±1.6 points. Benchmarks: total unemployment 16% → youth 40%; 8% → 23%; floor of 4% → 12.6%. The simulator shows it in "Activity and employment" (pivot table) and in the dashboard's "Growth and employment" theme. Python function: `donnees_tunisie.chomage_jeunes(u)`.

## 61. Separate income tax (OpenFisca): tested and rejected

OpenFisca Tunisia (2026 schedule) gives a statutory effective rate of income tax + social solidarity contribution of 13 to 15.5% on the model's wage bill (average wage 2.4 times the minimum wage in the private sector, 5.4 times in the public sector), against 20% applied today to the whole wage bill. Variant tested: 14.2% on wages and a rate of 14.8% on H1 households' capital income, calibrated to keep total 2024 income tax (TND 11.2 bn). Backtest result: loss 43.7 (against 44.7), 2024 debt gap of −3.0 pt (against −3.9), but the 2024 exchange-rate gap rises from 14.96% to 15.91% and the exchange-rate criterion (threshold 15%) fails: 3/4. In line with the project's rule, the variant is not retained. Files: `openfisca_salaries_types_2026.csv`, `openfisca_taux_moyen_masse_salariale.csv`.

## 62. "Private debt" tab (2036 and 2031 simulators)

A dedicated tab brings together what the model says about the debt of firms and households:

- outstanding amounts by borrower (firms in dinars and in foreign currency, housing credit, consumer credit, substitute credit to low-income households), in % of GDP;
- breakdown of private firms' debt by Minsky profile (hedge, speculative, Ponzi);
- interest burden of private firms (in % of their cash flow) and of households (in % of wage earners' disposable income);
- net new credit, Keen's credit impulse, credit gap to trend, bank losses, bank capital, foreign-currency debt;
- an annual table in TND bn, current prices.

These indicators also appear in the "Private debt" group of the indicator list. The JavaScript engine exposes four extra display outputs (`dp_int_ent`, `dp_cf_ent`, `dp_int_men`, `dp_yd1`); no equation is changed: parity with Python, the 18 tests and the 2015-2024 backtest are unchanged.

Decomposition added to the tab's table: the annual change in the private debt/GDP ratio is split into net new credit in dinars, the effect of real growth, the effect of rising prices (GDP deflator) and a residual (foreign-currency debt, exchange rate, timing). In the 2025-2036 baseline, the ratio falls from 77% to 70% of GDP while real growth is only 1.4% a year: inflation removes about 49 points of GDP cumulatively, real growth about 11, and new credit adds about 50. The fall in the ratio is therefore not real deleveraging.

## 63. Code licence: GNU AGPL v3

On 19 December 2026, the code licence changes from MIT to the **GNU Affero General Public License, version 3 or any later version** (file `LICENSE`, official text of the Free Software Foundation). Anyone may use, study, modify and redistribute MOSAIC-K, including for commercial purposes; but any modified version that is distributed, or offered to remote users (online simulator, tool-based advisory service), must publish its source code under the same licence. Texts, compiled data and figures remain under CC BY 4.0 (`LICENSE-CC-BY-4.0.md`). The author, sole rights holder, may grant other licences case by case. As the repository had never been public, no copy circulated under the MIT licence. This choice also makes it possible, if needed, to reuse code from OpenFisca-Tunisia, itself under the AGPL.

## 64. Money supply recalibrated on the BCT's M3 definition

The model's deposits are the balancing item of the banks' balance sheet (loans + public securities − refinancing − capital). They include resources the BCT does not count in its monetary aggregates (deposits of public bodies, special resources, borrowing). The money-supply indicator therefore exceeded published M3: 140.8 bn at the start against 132.7 bn (BCT, end-2024), i.e. 95% of GDP at end-2024 against about 80% observed (85.3% in 2025 according to the World Bank).

Correction: a fixed share of well-off households' deposits, `part_dep1_hors_m3` = 8.2%, calibrated at the start so that M2 equals observed M3, is excluded from the monetary aggregate. It stays in the balance sheets and earns the same interest; among the counterparts, it moves to "other". The 2015-2024 backtest is recalibrated in the same way on 2014 M3 (IMF, 59.6 bn).

Effects: baseline money supply goes from 95-114% of GDP to 90-109% (2024-2036). The only channel affected is the excess liquidity that feeds the stock exchange: gaps on real GDP below 0.01 bn, on inflation and unemployment below 0.01 point. Backtest unchanged to six decimals (loss 44.7438, 4 criteria out of 4), Python/JavaScript parity and 18 tests green.

Remaining gap: about 10 points of GDP at end-2024 (90% against about 80%). It comes from the model's general convention, which places end-2024 observed stocks at the start of 2024, then adds a year of growth to them; it concerns all stocks, not only money.

## 65. Start on 1 January 2024 from end-2023 stocks

The simulation starts at the beginning of 2024 but used to start from stocks observed at end-2024, to which it added a year of growth: each stock was about a year ahead (M3 at 90% of GDP at end-2024 against 80% observed, domestic debt 80.8 bn against 72.6). Starting stocks are now those of end-2023 (`donnees_tunisie.DEPART`, `HY_DEPART`); end-2024 data remain in the table as observed check values, and 2024 calibration flows do not change.

| Starting stock | End-2023 | Source |
|---|---|---|
| Public debt | 126.5 bn, of which 47.2% domestic | Ministry of Finance |
| Bank loans / to households / housing | 115.4 / 28.75 / 13.42 bn | BCT (2024 growth: +2.8%, +2.3%, +0.8%) |
| Banknotes and coins | 20.842 bn | BCT, annual report 2023 |
| M3 | 120.6 bn (estimate) | 132.7 bn at end-2024 ÷ 1.10 |
| Reserves | 26.1 bn | BCT (26.4 bn at end-2023 against 27.3 bn at end-2024) |
| BCT refinancing | 14.6 bn (2023 average) | BCT |
| Treasury debt to the BCT | 3 bn | 10 bn at end-2024 minus the 7 bn facility of 2024 |
| State external debt | 66.8 bn, of which 9.5 bn falling due in 2024 | 66.8 − 62.4 + 5.19 bn of 2024 drawings (BCT) |

Permanent check `app/controle_2024.js` and `tests/test_controle_2024.py` (the test fails if a change moves the simulation further from the observations than the adopted version):

| | Observed | Before | After |
|---|---|---|---|
| Average gap of end-2024 stocks (6 stocks) | – | 7.5% | 3.6% |
| Inflation 2024 | 7.0% | 6.4% | 6.9% |
| Growth 2025 | 2.5% | 0.35% | 0.60% |
| Unemployment 2025 | 15.2% | 17.7% | 17.5% |
| Inflation 2025 | 5.2% | 5.2% | 6.8% |
| Loans to households end-2025 | 30.5 bn | 29.8 bn | 29.3 bn |

Adopted at the author's request despite the worsening of 2025 inflation: the repayment of 9.5 bn of external debt in 2024 is financed in the model by external borrowing and reserves, which depreciates the dinar; in reality reserves rose (26.4 → 27.3 bn) thanks to import compression, which the model does not reproduce (the same limit as for 2023). The State's external debt stays 9.7% above the observed value at end-2024 for the same reason. 2015-2024 backtest unchanged (loss 44.7438, 4 criteria out of 4: it has its own starting stocks); Python/JavaScript parity; 23 tests.

Effects in 2036 (baseline): average growth 1.36% instead of 1.41%; public debt 96% of GDP instead of 95%; M3 from 81% (2024) to 100% of GDP instead of 90% to 109%; unemployment 16.0% instead of 15.6%; inflation 5.3% instead of 5.7%. Reform programme: average growth 4.11% instead of 4.12%, public debt 72% instead of 71%. The figures in the working paper and the robustness analysis will be updated at the next revision.

## 66. Two new scenarios: "Sober growth" and "Disaster"

**Sober growth (`croissance_sobre`)** — the reform programme without its long-shot bets, under Thirlwall's external constraint: no nuclear power and no Libyan hub, export gain from structural transformation halved, an extra 0.5 GW/yr of solar and wind from 2027 (`modele.SOBRE`). Average growth 2025-2036: 3.4% (full programme 4.1%, baseline 1.4%); 2036 unemployment 5.5%; poverty 9.6%; public debt 79% of GDP; but a current deficit of 6.6% of GDP and external debt at 58% of GDP. The added renewables remove 6 points of public debt in 2036 (energy subsidy). Half implemented with a two-year delay: 2.3% growth, debt at 94%.

**Disaster (`triple`)** — from end-2026: a two-year drought and world food inflation (climate shock, applied by calendar year), a surge in gas (×1.7 then ×1.4) and oil products (+50%), severe global monetary tightening (world rates +350 bp, country premium +1,500 bp, FDI divided by 5, withdrawal of 60% of diaspora deposits). Recession in 2026-2027 (−0.9% and −0.6%), inflation around 20% from 2028 to 2031, dinar ×5.4 in 2036 (baseline ×1.6), reserves at 13-14 bn in 2027-2029, poverty at 21%, bank capital at 6.4% of loans, external debt at 84% of GDP. Public debt falls to 66% of GDP, but through inflationary erosion of domestic debt, paid for by wage earners and savers.

Both scenarios appear in both simulators (shown by default in the pivot table) and in the working paper (section 7). Python/JavaScript parity checked; 25 tests green; backtest and 2024-2025 check unchanged.

## 67. Policy responses to the disaster

Four scenarios combine the disaster (`triple`) with a response: `triple_fmi` (concessional financing of 1.5% of GDP a year in 2027-2029 and energy tariff reform), `triple_austerite` (spending −3%/yr, public investment −1 point, end of BCT financing), `triple_contracyclique` (unemployment-linked transfers financed by the BCT), `triple_sobre` ("sober growth" programme maintained).

| | No response | IMF | Austerity | Counter-cyclical | Sober growth |
|---|---|---|---|---|---|
| Growth 2026-2031 (%/yr) | 1.9 | 1.9 | 1.5 | 1.9 | 2.7 |
| Average inflation 2027-2031 (%) | 19.5 | 19.0 | 19.1 | 19.5 | 17.6 |
| Maximum unemployment (%) | 18.8 | 18.8 | 20.1 | 18.6 | 18.6 |
| Average poverty 2026-2031 (%) | 20.2 | 20.0 | 20.5 | 19.9 | 19.2 |
| Current account 2027-2031 (% GDP) | −2.2 | −2.1 | −0.5 | −2.5 | −5.9 |
| Minimum reserves (TND bn) | 12.8 | 12.9 | 12.6 | 12.9 | 13.7 |
| Public debt 2036 (% GDP) | 66 | 66 | 58 | 67 | 86 |
| External debt 2036 (% GDP) | 84 | 79 | 69 | 85 | 96 |

No demand-side response breaks the inflation-depreciation spiral (cost-push inflation: import prices and the exchange rate). Austerity restores the current account at the cost of the highest unemployment and poverty; keeping the reforms gives the best social outcomes but widens the external deficit (Thirlwall's constraint). An effective response would have to act on the external accounts and on price pass-through (rescheduling, foreign-currency financing on another scale, import priorities, smoothing of energy prices): a possible extension of the model. Parity checked; 29 tests green.

## 68. Offshore hydrocarbons

Finding (December 2026): liquids output ≈ 28 kb/d in 2025 (−5.9%), imported gas ≈ 73% of consumption; proven reserves ≈ 425 Mbbl of oil and ≈ 65-70 bcm of gas; undiscovered resources of the Pelagian basin larger but uncertain (USGS, Schenk et al., 2019, shared with Libya, Malta and Italy). The reform programme already contained a revival of ETAP (+77% crude output in 2036 compared with the trend, 12% of imported gas replaced).

Scenarios added (`modele.OFFSHORE`, function `offshore`; the higher of the ETAP revival and the offshore target is used): first production in 2029, linear ramp-up to the plateau, extra FDI during development.

| | Baseline | `offshore_prudente` (35 kb/d, 25% of imported gas, plateau 2033) | `offshore` (45 kb/d, 45%, 2032) | `offshore_haute` (80 kb/d, 80%, 2034) | `croissance_sobre` | `sobre_offshore` |
|---|---|---|---|---|---|---|
| Growth 2025-2036 (%/yr) | 1.36 | 1.56 | 1.50 | 1.20 | 3.42 | 3.35 |
| Current account 2032-2036 (% GDP) | −3.3 | −2.6 | −1.0 | −1.0 | −6.3 | −4.2 |
| Energy subsidy 2032-2036 (% GDP) | 3.0 | 2.8 | 1.1 | −1.0 | 1.9 | −0.1 |
| Public debt 2036 (% GDP) | 94 | 89 | 82 | 81 | 78 | 68 |
| Unemployment 2036 (%) | 16.0 | 15.2 | 15.6 | 18.1 | 5.5 | 6.5 |
| Average inflation 2027-2036 (%) | 6.8 | 6.5 | 5.8 | 3.9 | 5.7 | 5.1 |
| Exchange rate 2036 (2024 = 1) | 1.63 | 1.59 | 1.50 | 1.21 | 1.49 | 1.42 |

Hydrocarbons loosen the external constraint more than they drive growth; with major discoveries comes Dutch disease (appreciation of the dinar, loss of competitiveness in industry, agriculture and tourism, unemployment at 18%). `triple_offshore`: in the disaster, average 2027-2036 inflation falls from 18.3 to 14.5%, 2036 depreciation from 5.4 to 3.9 times, but too late to avoid the initial crisis. Conclusion: treat the rent as a buffer for foreign currency and public finances (sovereign fund, sterilisation). Parity checked; 34 tests green; working paper, section 7, table 10.

## 69. A Norwegian-style sovereign fund

New stock `FSW` (State foreign assets, in foreign currency), stock-flow consistent: from first production (2029), all of the State's oil rent (dividends and corporate tax of the oil industry, any surplus from energy price equalisation) is invested abroad (`x["fsw"] = 1`); the budget receives only 3% of the fund's value a year (`x["fsw_r"]`); the fund's income (world rate) is reinvested. Entries: `dB` rises by the net payment (the State borrows what the rent would have repaid), an equal capital outflow in the balance of payments (foreign currency no longer swells BCT reserves), the fund's income in the current account and in the State's net lending. Identities checked (net lending sums to zero). Government tab: row "Payments into the sovereign fund (−)". Indicators: sovereign fund and debt net of the fund (% of GDP).

| | `offshore` | `norvege` | `offshore_haute` | `norvege_haute` |
|---|---|---|---|---|
| Growth 2025-2036 (%/yr) | 1.50 | 1.54 | 1.20 | 1.35 |
| Growth 2031-2036 (%/yr) | 1.36 | 1.43 | 0.65 | 0.94 |
| Unemployment 2036 (%) | 15.6 | 15.4 | 18.1 | 17.0 |
| Exchange rate 2036 (2024 = 1) | 1.50 | 1.54 | 1.21 | 1.34 |
| Sovereign fund 2036 (% GDP) | 0 | 2.3 | 0 | 7.6 |
| Public debt 2036, gross / net (% GDP) | 82 / 82 | 83 / 80 | 81 / 81 | 83 / 76 |

The fund roughly halves Dutch disease without removing it: the smaller energy bill still swells reserves, and oil employs few people. Existing scenarios do not change (checked). Parity checked; 36 tests green; paper, section 7, table 11.

## 70. Interest on debt: interest-free BCT facilities

Comparison with Deep Tunisia (2027 citizens' budget) and the Ministry of Finance: interest on public debt 6.29 bn (2024), 6.46 bn (2025), 7.21 bn (2026 budget law), 7.97 bn (2027 budget law). The model gave 6.95 / 8.17 / 9.42 / 10.80 bn, an average gap of 26%.

Correction retained: BCT facilities to the Treasury (7 bn in 2024 and 2025, 11 bn in 2026) are interest-free (parameter `i_bcb = 0`), instead of bearing the domestic-debt rate; the BCT profit paid to the State falls by the same amount, so that the deficit, debt and all paths are unchanged. Simulated interest: 6.57 / 7.27 / 7.86 / 8.40 bn, average gap 7.9%. Backtest unchanged (loss 44.7438), 2024-2025 check unchanged, parity, 36 tests.

Trial rejected: lowering the domestic-debt premium (`sB0` from +1% to −1%) brings the gap down to 3.9%, but worsens the backtest (loss 45.57); rejected under the rule.

Remaining gap: the simulated 2025 deficit (12.7 bn) exceeds the outturn (9.25 bn), and the State's external debt (69.9 bn at end-2025) exceeds the observed value (55.5 bn): the model does not reproduce the 2025 external deleveraging, financed by the BCT and the domestic market.

## 71. Hidden debt of public enterprises and quasi-fiscal financing

Official figures (and those of Deep Tunisia, which uses them) cover only the State's direct debt. Debt of public enterprises: nearly 40% of GDP (30 large enterprises, World Bank), guaranteed debt 14.3% of GDP in mid-2023, guarantees granted 5.26 bn in 2025, bank loans to public enterprises +15% (16.6 bn), debt of 39 enterprises to the State 10.0 bn at end-2025; STEG: 7.36 bn of debt, 6.06 bn of unpaid receivables (of which 3.5 bn from public customers); many enterprises have not published accounts since 2023.

1. **Quasi-fiscal financing** (`x["qf"]`, `modele.QF_REF = {2025: 0.55}`): since 2025, 55% of the energy subsidy due is not paid by the budget; STEG carries it (lower revenue, bank and external borrowing according to its financing rule). Calibrated so that the simulated 2025 deficit (10.1 bn) matches the outturn (9.25 bn) up to the interest error. The rise in administered tariffs is still computed on the subsidy due (shifting it off budget does not avoid the cost gap). In the reform scenarios, the restructuring of STEG brings these costs back into the budget over two years (2027-2028).
2. **Indicators**: bank and external debt of public enterprises (modelled, public share of each industry); broad public debt = State debt + modelled debt of public enterprises + other liabilities (social funds, suppliers, other public enterprises, State) held at 31% of GDP (`PASSIFS_EP_HORS_MODELE`), i.e. 40% of GDP in all in 2024; costs left to STEG off budget (bn). A gross measure, without consolidation of claims within the public sector.
3. **External deleveraging 2025-2026**: lever `fx_mult` added (brake on gross external borrowing), left at 1: braking does not bring simulated external debt towards the observed value (55.5 bn at end-2025), because the gap comes mainly from the dinar's trend depreciation in the model, which revalues foreign-currency debt, whereas the dinar remained stable in 2024-2025.

| Baseline | 2024 | 2025 | 2027 | 2030 | 2036 |
|---|---|---|---|---|---|
| State debt (% GDP) | 82 | 84 | 83 | 83 | 79 |
| Modelled debt of public enterprises (% GDP) | 9.6 | 10.7 | 13.7 | 20.1 | 34.8 |
| Broad public debt (% GDP) | 123 | 125 | 128 | 134 | 145 |
| Costs left to STEG (bn) | 0 | 2.6 | 3.4 | 4.3 | 6.5 |

Reform programme, 2036: State debt 68%, public enterprises 15.6%, broad debt 115%. 2024-2025 check: 2025 deficit 10.1 bn (before 12.7; observed 9.25), 2025 debt 152.7 bn (before 155.3; observed 141.7), 2024-2027 interest within 5.7% of observed on average; 2025 growth 0.5% (before 0.6), unemployment 17.6% (before 17.5), inflation 6.7% (before 6.8): within the margins of the permanent test. Backtest unchanged (44.7438); parity; 36 tests.

## 72. Financing crisis linked to public enterprises

Four mechanisms tested; three retained.

1. **Risk premium** (`s_ep = 0.05`): the premium on domestic debt rises by 5 bp per point of GDP of public-enterprise debt above its 2024 level (`ep0`).
2. **Bank ceiling on STEG** (large exposures, 25% of capital, or its 2024 share): **rejected**, it worsened the backtest (loss 44.88 against 44.74); in 2015-2024 banks kept lending to STEG beyond the rule. Instead, half of the cost not paid by the State (`qf_ar = 0.5`) becomes STEG arrears to its gas supplier (stock `AR_E`, trade credit from the rest of the world in the balance of payments), the other half going through bank credit. When the costs return to the budget (`qf = 0`), the arrears are cleared within a year by bank credit.
3. **Gas cuts**: above 1% of GDP of arrears, gas deliveries for electricity fall (up to 50% of imported gas at 3% of GDP: `ar_lo`, `ar_hi`, `ar_cut`), hence load shedding and loss of capacity in other industries.
4. **Takeover by the State** (`ar_bail = 2%` of GDP of arrears): the State takes over STEG's bank debt (as bonds) and its arrears (as external debt), a reclassification of liabilities as in Sri Lanka in 2022.

| | Growth 2025-2036 | Unemployment 2036 | State debt 2036 | Public-enterprise debt 2036 | Broad debt 2036 | Maximum gas cut | Takeovers by the State |
|---|---|---|---|---|---|---|---|
| Baseline | 1.24% | 16.5% | 97% | 15% | 143% | 24% | 2028, 2030, 2033, 2036 |
| Reforms | 4.09% | 4.0% | 68% | 15% | 115% | 17% (2027, inherited arrears) | none |
| Sober growth | 3.41% | 5.5% | 77% | 19% | 127% | 17% | none |
| Large discoveries + fund | 1.31% | 16.9% | 90% | 9% | 130% | 24% | 2028, 2031 |
| Disaster | 1.47% | 16.1% | 87% | 25% | 142% | 22% | 2027, 2031, 2034 |

Indicators added: STEG arrears (% GDP), reduced gas deliveries (%). Backtest 44.7436 (4 criteria out of 4), 2024-2025 check within the margins (2025 inflation 6.6%), parity, 36 tests.

## 73. Observed exchange rate 2024-2025 (trial rejected) and update of the working paper

**Trial.** The model's exchange rate (basket of 65% euro, 35% dollar) was imposed on 2024 and 2025 at its observed value (index 1.003 then 0.989, base end-2023), through the variable `E_OBS_REF` in `modele.py`, passed to the JavaScript engine by `exporter_etat.py`. Results: average gap of end-2024 stocks reduced from 3.6% to 3.1%, State external debt at end-2024 from 68.4 to 66.0 bn (observed 62.4), 2025 inflation from 6.6% to 4.6% (observed 5.2%), but 2024 inflation from 6.9% to 6.2% (observed 7.0%), 2025 growth from 0.5% to 0.2% and 2025 unemployment from 17.6% to 17.9%. The permanent 2024-2025 check (`tests/test_controle_2024.py`) fails: the trial is rejected and `E_OBS_REF` stays empty. The mechanism remains available. The 2015-2024 backtest is not affected (loss 44.7436).

**Working paper.** All figures were recomputed with the current model (start from end-2023 stocks, M3, interest-free BCT facilities, quasi-fiscal financing of energy, public-enterprise financing crisis):
- baseline 2027-2036: growth 1.26%, 2036 unemployment 16.5%, debt 97.5% of GDP, inflation 5.9%;
- central programme: 4.70%, 4.0%, 69.8%, 6.0%; cautious 2.81%; success 5.91%;
- Monte Carlo (100 draws, seed 2026): bank solvency in 2036 below 10% in all draws of the programme, above 10% in all draws of the baseline;
- backtest: outputs `retro_2015.csv`, `retro_2015_resultats.json` and `retro_2015_scores.csv` regenerated (4 criteria out of 4; debt overestimated by 4.9 points in 2022).
Files regenerated: `resultats_reformes.csv`, `resultats_reformes_contributions.csv`, `reformes.png`, `robustesse_tirages.json`.

## 74. Release of version 1.0.0

Repository made public on 21 December 2026 and archived on Zenodo at each published version (metadata in `.zenodo.json` and `CITATION.cff`). The working paper's figures are in `figures_article/`; the paper's 100 robustness draws (seed 2026) in `robustesse_tirages.json` and `robustesse_tirages.csv`. The old figures `robustesse_distributions.png` and `robustesse_sensibilites.png`, produced with an earlier version of the model, have been removed.

**DOI.** Version 1.0.1 (code identical to 1.0.0) is archived on Zenodo: https://doi.org/10.5281/zenodo.25485043. Version 1.0.0 was published on GitHub before Zenodo was activated and is not archived there.

## 75. Banks and insurance in GDP; private debt in % of GDP next to the Keen diagram

**Financial value added.** Market services are now shown excluding banks and insurance. Value added of financial activities is measured as in the national accounts: the model's net banking income (interest margin and fees, i.e. bank wages + pre-tax profit + provisions) plus other financial activities (insurance, leasing, microfinance), as a share of GDP (`fin_autres` = 0.79%), calibrated so that the total is 4.11% of GDP in 2024 (INS, *Comptes de la nation 2020-2024*: financial and insurance activities, TND 6,564.8 m out of 159,760.6 m). It is removed from market services (production approach) and from the surplus of non-financial firms (income approach), because the interest paid by firms and households partly pays for a banking service (FISIM). Total GDP, the equality P = Y and all the model's computations are unchanged: this is a finer reading. The principal of new loans enters neither output nor income; it goes through balance sheets (loans and deposits) and counts in GDP only through the spending it finances.

Baseline: 4.1% of GDP in 2024, 3.6% in 2025, 3.3% in 2030, 3.2% in 2036 (the interest margin grows more slowly than nominal GDP). Variables `SECT["va_banques"]` and `SECT["va_finance"]` (Python and JavaScript, parity checked), column "Banks and insurance" ("Banques et assurances") of `restitution_pib_secteurs.csv` and `pib_secteurs.png`, new row in the dashboard (Output by sector) and in the Reconciliation tab (P and Y).

**Private debt.** In the Crises tab, the Keen diagram is kept and supplemented by two curves: private debt in % of GDP over time (the user's scenario, the comparison scenario and the baseline) and its breakdown between firms (dinars and foreign currency) and households (housing, consumption, substitute credit).

Checks: 2015-2024 backtest unchanged (loss 44.7436, 4 criteria out of 4), 2024-2025 check identical, 36 tests passed.

**Version 1.0.2** (24 December 2026): banks and insurance separated from market services, private debt in % of GDP next to the Keen diagram (section 75). DOI: https://doi.org/10.5281/zenodo.25610538 (GitHub tag `Version1-0-2`). The working paper's results were produced with version 1.0.1 (DOI 10.5281/zenodo.25485043), whose computations are identical.

## 76. Public enterprises: removed from private debt, classified in broad public debt

The debt of public enterprises (share `theta_pub` of bank and external loans to industries: energy, mining, part of transport, agriculture and services) is no longer presented as private debt. It appears in **broad public debt**, together with their other liabilities (debts to the social funds, suppliers and the State, estimated at 31% of GDP, `PASSIFS_EP_HORS_MODELE`).

- New fields: `cr_ratio_prive` (Python) and `cr_dette_prive`, `L_EP`, `LFX_EP` (JavaScript), parity checked.
- Simulator: Private debt tab (private firms only, net new credit corrected for the change in public-enterprise debt), Keen diagram and private-debt curves of the Crises tab, dashboard indicators; new indicator "Total debt of public enterprises" and stacked chart "Broad public debt" (State, public enterprises: loans, public enterprises: other liabilities) in the Public debt tab (formerly External debt).
- Baseline: credit to the private sector excluding public enterprises 63.4% of GDP at end-2024, 57.5% at end-2026, 54.9% in 2030, 54.2% in 2036 (total, including public enterprises: 72.7%, 67.5%, 64.2%, 67.5%).
- Presentation only: the total ratio (`cr_ratio`) remains the one used in the computations (credit gap to trend, crises). Backtest unchanged (loss 44.7436), 2024-2025 check identical, 36 tests passed.

## 77. Consolidated broad public debt (debts within the public sector cancelled out)

The broad public debt indicator added up the 31% of GDP of other liabilities of public enterprises, a large part of which is owed to the State, to other public enterprises and to the social funds: claims within the public sector, counted twice. According to the AfDB (*North Africa Economic Outlook 2021*), out of a debt of about 40% of GDP, about 20% is owed to banks and suppliers, the rest to the social funds, other public enterprises and the State. The 31% is therefore split into `PASSIFS_EP_TIERS` = 10.5% (suppliers: 20% minus the 9.5% of modelled bank and external loans) and `PASSIFS_EP_INTERNES` = 20.5%, which cancel out on consolidation (IMF government finance statistics rule; coverage: State, public enterprises, social funds).

Baseline, end-2024: consolidated broad public debt 102% of GDP (State 82.0, public enterprises: loans 9.5, suppliers 10.5), instead of 122.5%; about 122% in 2036. The gross total debt of public enterprises (about 40% of GDP, unconsolidated) remains a separate indicator. Not deducted for lack of data: Treasury bills held by the social funds. Display only: the model's computations, the backtest (loss 44.7436) and the paper are unchanged.

The chart of consolidated broad public debt separates domestic and external debt: State (dinar securities / foreign-currency borrowing, in proportion to the stocks `B` and `FXpub`), public enterprises (dinar bank loans / foreign-currency debt and unpaid gas bills to the foreign supplier), suppliers (domestic). Baseline: domestic debt 58.3% of GDP in 2024 and 73.0% in 2036, external debt 43.9% then 49.1%; external share of State debt 49% then 38%.

## 78. From GDP to gross national disposable income (Reconciliation tab)

Migrants' remittances do not enter GDP, which measures only domestic output: they pay for work done abroad. The Reconciliation tab now goes from GDP to gross national disposable income (GNDI): GDP + income received from abroad (interest on reserves and the sovereign fund) − income paid abroad (interest on external debt, dividends of foreign investors) + migrants' remittances, formal channel, + migrants' remittances, informal channel (field `PY.rndb` of the JavaScript engine). Baseline, 2024: GDP TND 165.9 bn, income received 1.1, income paid −5.6, formal remittances 8.2, informal 2.4; GNDI 172.0 bn, i.e. 103.7% of GDP; remittances 6.4% of GDP (6.7% in 2036). Display only: computations, parity and backtest unchanged.

## 79. Risk memory and sovereign default on external debt

Before this version, a market crisis left no trace: in the disaster scenario, the country premium rose to 20% in 2027-2028, market access closed, then everything returned to 2024 conditions from 2030, with external debt rising to 78% of GDP. Two mechanisms are added (Python and JavaScript, parity checked), active in all scenarios:

- **Risk memory**: when the premium exceeds 12% (the threshold at which markets close, `rk_crise`), the excess over the base premium fades only with a half-life of 3 years (`rk_hl`). The 2015-2024 episodes, below this threshold, leave no trace.
- **Default on external debt**: triggered when market access falls below 0.2 and reserve cover below 2 months of imports for two quarters in a row. Commercial, bilateral and Afreximbank debt (excluding multilaterals and the IMF, preferred creditors), as well as new market borrowing, are suspended for 2 years (interest capitalised, arrears), then amortised over 10 years after a 37% haircut (historical average, Cruces and Trebesch, 2013). Exclusion from markets for 3 years, gradual return over 2 years; exports cut by 6% in the first year, an effect that fades over 3 years (trade credit, credit insurance). Domestic debt is not affected.

Results: default is triggered in the disaster scenario and its variants in early 2028 (haircut of about TND 19.9 bn) and in the severe monetary shock in 2029; in no other scenario. Baseline, reforms, 2015-2024 backtest (loss 44.7436, 4 criteria out of 4, maximum exchange-rate gap 15%) and 2024-2025 check unchanged; 36 tests passed. A first trial in which any rise in the premium left a trace worsened the backtest's exchange-rate criterion (16% against 15%): it was rejected, hence the 12% threshold.

Known limits, visible in the disaster scenario: (1) real GDP grows faster there than in the baseline, because households keep fixed budget shares and buy more services, which become relatively cheap when real wages collapse; real domestic income and real consumption give the right reading; (2) no stabilisation is modelled after the default (no BCT rate rule and no automatic programme), so that inflation stays above 20%; this point is dealt with in section 80. The disaster-scenario results cited in the paper come from version 1.0.1 (DOI 10.5281/zenodo.25485043).

Dashboard, Public finances: country risk premium, access to external markets, default on external debt.

## 80. Stabilisation after a default; living-standard indicators; minimum basket trial rejected

**Stabilisation after a default** (Python and JavaScript, parity checked): one year after the default, a programme with the IMF and donors for 3 years (`stab_lag`, `stab_dur`): concessional financing of 1.5% of GDP a year (`stab_conc`), policy rate raised by 3 points (`stab_i`), end of direct BCT financing of the Treasury. Disaster scenario, with and then without stabilisation: average 2025-2036 inflation of 17.9% against 20.2% (2027-2036: 20.0% against 22.8%), real wage −56% against −62%, price of foreign currency in dinars in 2036 at 6.1 times its 2024 level against 8.1 times (`e` is an index, 2024 = 1). The other scenarios, with no default, are unchanged; backtest (loss 44.7436, 4 criteria out of 4), 2024-2025 check and 36 tests unchanged.

**Living-standard indicators**: next to real GDP growth, the simulator now shows the growth of real domestic income (GDP adjusted for the terms of trade), that of real household consumption and the average real wage in the formal sector (cards at the top and dashboard). Disaster scenario, 2025-2036: real GDP +1.72%/yr, but real income +1.14%/yr, real consumption −0.55%/yr and real wage −56%, against +1.30%, +1.30%, +0.91% and −1% in the baseline.

**Trial rejected: minimum basket (Stone-Geary).** Replacing fixed budget shares with an incompressible basket (food, energy, part of industrial products and services) would reduce the rise in the volume of services during crises, and improves the backtest loss (44.35 instead of 44.74). But it pushes the 2024 exchange-rate gap beyond the threshold (14.97% → 15.1 to 16.4% depending on the size of the basket): the exchange-rate criterion fails. Under the project's rule ("if the test performs worse, do not make the change"), the mechanism is not retained; the rise in the volume of services in the disaster scenario remains a known limit, which the living-standard indicators make it possible to read correctly.

**Version 1.0.3** (26 December 2026; DOI: https://doi.org/10.5281/zenodo.25654624, GitHub tag `Version1-0-3`): sections 78 to 80 (from GDP to GNDI, risk memory and sovereign default, stabilisation after default, living-standard indicators). These changes alter the results of the scenarios in which a default is triggered (disaster scenario and its variants, severe monetary shock); the other scenarios, the 2015-2024 backtest and the 2024-2025 check are unchanged. The working paper's results remain those of version 1.0.1 (DOI 10.5281/zenodo.25485043). This English README was added in this version; the French original is in [README.fr.md](README.fr.md).

## 81. Simulators in English (FR / EN button)

An FR / EN button, at the top right of both simulators, shows the interface in English: tabs, sliders, indicators, tables, charts, notes and tooltips. French remains the original language; English is a translation applied to the display (dictionary `app/i18n_en.json`, about 1,040 strings, inserted by `app/construire.py`), without touching the computations. Numbers follow English conventions in EN mode. The Equations and parameters tab and the diagram of the paradigm remain in French. The language choice is remembered by the browser. Fix made along the way: the charts of the Validation tab no longer displayed since `retro_2015_resultats.json` gives the series by year (object instead of list); the interface now accepts both forms. Computations, Python/JavaScript parity, backtest and 2024-2025 check unchanged; 36 tests passed.

**Version 1.0.4** (26 December 2026; DOI: https://doi.org/10.5281/zenodo.25657950, GitHub tag `Version1-0-4`): English README (`README.md`, French original in `README.fr.md`), bilingual simulators (section 81), charts of the Validation tab fixed. No change to the model's computations: results identical to version 1.0.3.

## 82. Private net new credit: State takeovers of STEG's debt are no longer counted as credit

The Private debt tab computed net new credit to private agents by removing from total credit the change in public enterprises' bank debt. When the State takes over STEG's bank debt (section 72), that debt falls at once without any repayment: it is a reclassification as public debt. The computation took this fall for new private credit, hence fictitious spikes in takeover years (double monetary and energy shock: 10.6% of GDP in 2027 instead of 3.1%, impulse of +7.9 points instead of +0.4; the same in 2030 and in the other shock scenarios). The JavaScript engine now records the amount taken over (`L_EP_rep`, display only) and the table excludes it. Total credit in the dashboard, public enterprises included, was not affected: in the double shock it rises to 7.5% of GDP in 2027 (impulse +3.5 points), mainly because STEG borrows from banks to pay for dearer gas while external markets are closed. This is distress credit, financing losses and imports, not an expansion. Computations, parity, backtest, 2024-2025 check and tests unchanged.

## 83. Saving tab (simulators)

New "Saving" tab in both simulators, for the composed scenario: saving by sector (State, public enterprises, public banks, wage-earner households, low-income and informal households, private firms, private banks), investment by sector, saving − investment gaps of the public and private sectors whose sum gives the current account, curves compared with the baseline (public, private and national saving, household saving rate) and an annual table in TND bn with the gap row, equal to zero. Four indicators are added to the pivot table (public, private and national saving, household saving rate). The JavaScript engine exposes the saving of each household group and their disposable income (display only). Baseline: national saving 13.7% of GDP in 2024 and 13.7% in 2036; public saving from −1.6% to −1.4% (growing losses of public enterprises, offset by the fall in the State's current deficit); public saving − investment gap from TND −10.5 to −21.1 bn, private from +7.6 to +10.4 bn. Computations, parity, backtest, 2024-2025 check and tests unchanged.

## 84. Saving tab: formal and informal private saving

Private saving is now split into formal and informal. In the model, the income of informal production (informal value added, evaded VAT, smuggling margin, parallel exchange premium) goes to low-income and informal households (H2), whose disposable income also includes social transfers and part of migrants' remittances; private firms only receive formal value added. Hence: formal private saving = wage-earner households + formal private firms + private banks; informal private saving = low-income and informal households, whose investment is housing, often self-built. The charts colour the three blocks (blue public, ochre formal private, green informal private), the saving − investment chart now has three gaps whose sum is the current account, and the table and pivot gain formal and informal private saving and investment rows. Baseline: formal private saving 12.5% of GDP in 2024 and 12.7% in 2036, informal 2.8% and 2.3%; formal private saving − investment gap from TND +5.0 to +6.5 bn, informal from +2.6 to +3.9 bn. The table also gives the three gaps and the current account in % of GDP, since amounts in current dinars double with nominal GDP: public gap −6.3% of GDP in 2024 and −5.7% in 2036, formal private +3.0% and +1.8%, informal private +1.6% and +1.1%, current account −1.7% and −2.9%. The widening external deficit thus comes from shrinking private surpluses (private investment rises faster than private saving), not from the public sector. The saving − investment chart and the table also split formal private into wage-earner households (saving − housing), formal private firms (saving − investment) and private banks: firms are net borrowers (−1.9% of GDP in 2024 in the baseline, −1.9% in 2026 in the climate and energy double shock), covered by wage-earner households (+4.2% and +4.1%) through the banks; the formal private total (+3.0% and +2.8%) hides this. The "public enterprises" label is now translated in the English view. Display only: computations, parity, backtest, 2024-2025 check and tests unchanged.

## 85. Imported inputs in a sovereign default: production falls, then recovers slowly

Before this change, a sovereign default produced almost no recession: in the severe monetary shock, the worst year stayed at +0.4% despite 15% inflation and a near tripling of the exchange rate. Two defects explained it. Demand that domestic branches could not serve was simply imported, even when foreign exchange was rationed; and firms that obtained foreign exchange neither officially nor on the parallel market still imported all their inputs. Domestic demand fell sharply (private investment −26%, consumption −8%), but imports absorbed the fall and real GDP barely moved.

The model now records each quarter the share of imported inputs that firms could not obtain (`gap_int`, unmet demand for foreign exchange after the parallel market). When the country is in default, supplier credit and documentary credits are cut and firms can no longer work around the shortage: production of the branches that use imported inputs (manufacturing, construction, services, oil, mining) is capped at `1 − kap_int × gap_int` of what it would otherwise be, with `kap_int` = 0.5, the share of imported inputs that cannot be substituted in the short run. Demand left unserved is not imported: it reduces household consumption, government purchases and exports pro rata (investment is spared). Production falls at once but recovers gradually, at `rho_int` = 0.5 a year (bankruptcies, lost suppliers, value chains to rebuild).

The constraint applies only in default. Applied at every episode of rationing, it failed the 2015-2024 backtest (exchange-rate and debt criteria), even with `kap_int` = 0.05: in 2022-2024 the model already sees rationing of the same order as in the severe shock, and Tunisian firms then worked around it without a collapse in output. Since there is no default in 2015-2024, the backtest (4/4 criteria, loss 44.7436), the 2024-2025 check, the scenarios without default, Python/JavaScript parity and the 36 tests are unchanged.

| Scenario | Worst year before | Worst year after | Average growth 2025-2036, before → after |
|---|---|---|---|
| Severe monetary shock | +0.4% (2033) | −5.5% (2029), unemployment 21.8% | 1.57% → 1.21% |
| Compound catastrophe + IMF | −1.0% (2026) | −4.2% (2028) | 1.52% → 1.20% |
| Compound catastrophe + austerity | −1.2% (2027) | −6.4% (2028) | 1.19% → 1.07% |
| Compound catastrophe + offshore | −1.0% (2026) | −5.9% (2028) | 1.61% → 1.16% |

Average growth over 2025-2036 stays positive in every scenario: recessions are followed by recoveries driven by depreciation, remittances and stabilisation. Both parameters are choices, not estimates, and should be varied in robustness work.

## 86. Backtest: the IMF emergency loan of April 2020

The backtest had no exceptional official financing in 2020, whereas the IMF disbursed SDR 545.2 million (US$745 million, TND 2,159 million, about 1.8% of GDP) under the Rapid Financing Instrument in April 2020 (IMF press release 20/144). It is now an observed input of the backtest (`retro_2015.py`, official financing `conc` in 2020). All four criteria still pass, and the exchange-rate criterion improves (maximum gap 13% instead of 15%, threshold 15%); the 2024 debt gap goes from −3.9 to −3.6 points; the 2015-2019 calibration loss (44.7436) is unchanged; the out-of-sample 2020-2024 error, computed with the same weights, falls from 200 to 181 (reserves and exchange rate better, inflation, debt and nominal GDP slightly worse). End-2020 reserves rise from 97 to 107 days of imports (161 observed). Two hypotheses tested and rejected on the way: closing the borders in 2020-2021 (suitcase trade, cross-border smuggling and informal remittances cut) adds only 1 to 2 days of reserves, because the model's households then buy formally what they bought through smuggling; official financing of 4% of GDP in 2020 fails the turning-points criterion. The remaining gap in reserves comes from the 2023-2024 current account (−2.3% and −1.6% of GDP observed, much larger deficits in the model), studied next.

## 87. Imported gas price error corrected, energy cost price without delay (option chosen on 28 December 2026)

**The error.** The price of imported gas was converted to current prices with `(1 + pi_w) ** t_rel`: the world inflation rate of the current year applied to the whole period since the start of the run. With constant world inflation (all projections) this equals the cumulative price level; in the backtest, where world inflation varies, it inflated the gas bill as soon as inflation rose (2022: 8.4% raised to the power of 8 years). The engines now use the cumulative level of world prices (`lpw`, sum of `dt × log(1 + pi_w)`). Imported energy bill of the backtest, TND bn, INS in brackets: 2021: 5.3 (5.2), 2022: 9.2 (10.6), 2023: 10.7 (9.7), 2024: 10.0 (10.8); before: 6.0, 15.5, 13.6, 9.5.

**Energy cost price without delay.** The cost price of energy, on which the subsidy is computed, adjusted towards its target at the speed of private prices (about two years in the backtest). STEG and STIR pay gas and fuels at the current price and the State compensates the current gap: the cost price now follows its target at once (`p[E] = p_T[E]`). Energy subsidy need in 2022: 4.9 bn instead of 2.2 (7.6 bn realised for hydrocarbons and electricity; the remaining gap and the subsidy of basic food products, 3.8 bn in 2022, are the next step).

**Backtest.** Four criteria met (exchange rate: maximum gap 10%; inflation: 1.7 points, 2022 inflation 8.0% against 8.3% observed; debt: 2024 gap −3.9 points, correlation of changes 0.78; turning points met). Out-of-sample 2020-2024 error (same weights as the calibration loss): 129 instead of 181. Current account 2022: −7.4% of GDP (−9.0% observed) instead of −13.1%. The 2015-2019 calibration loss rises from 44.74 to 46.48: the old value had been obtained with the error, which happened to help the fit of 2017-2019; re-estimating the parameters on 2015-2019 gives 45.71 but fails the turning-points criterion (2022 inflation 7.2%), so the parameters are kept. The threshold of the automatic test is set at 46.48 + 0.05. This choice departs from the rule "never keep a change that worsens the test", for a stated reason: the change corrects an error and brings the model closer to INS and BCT data on energy, the current account and reserves.

**2024-2025 check.** Almost unchanged: mean absolute gap 3.7% instead of 3.6%, 2025 inflation 6.7% instead of 6.6% (5.2% observed), reserves 25.4 bn instead of 25.6 (27.0 observed).

**Projections.** Growth of the scenarios hardly changes (reference 1.25% a year, reforms 4.07%), but the severe monetary shock no longer triggers a sovereign default: reserves fall to 1.9 months in 2029 and public debt peaks at about 91% of GDP, without crossing the default threshold, so the worst year is +0.5% instead of −5.5%. The compound catastrophe still defaults (with the IMF response: −3.6% in 2028).

## 88. Shortages of basic products: the fixed budget envelope

**The mechanism.** The subsidy for basic products (flour, semolina, pasta, sugar, oil, milk) is an envelope voted in dinars. When the world price or the exchange rate rises, the same envelope buys less: subsidised quantity per head = envelope / (world cost in dinars − administered price). The model compares this quantity with that of a reference year (2024 in projections, where the administered price covers 60% of the cost, `fe_couv`; 2020 in the backtest) and reduces supply through the official channel of the regulated chains in proportion. The rest of demand goes outside the official channel, at the free price, which feeds the premium and food inflation. The effect works with a one-year lag (`fe_lag` = 4 quarters): imports are ordered on the previous budget and stocks absorb the shock first. This lag was set before the test for that reason, not for the score.

**Data.** Realised subsidy for basic products, TND bn: 2020: 2.4; 2021: 2.2; 2022: 3.771; 2023: 3.805; 2024: 3.601 (Ministry of Finance). Before 2020 the amounts are incomplete: the block stays neutral.

**Independent test.** No parameter was fitted to the observed shortage. Share of purchases made outside the official channel, observed in December / model (annual average): 2021: 5% / 3%; 2022: 30% / 26%; 2023: 40% / 26%; 2024: 30% / 31%; before the mechanism, the model gave 3, 7, 10 and 10%. The 2023 gap comes mainly from the fact that the world food price rises gradually within each year in the model, while the FAO index changes from one year to the next. Without a lag, the out-of-sample error falls (119) but the model gives a 22% shortage in 2021, which did not happen.

**Backtest.** Four criteria met; 2015-2019 calibration loss unchanged (46.48); out-of-sample 2020-2024 error: 128.8 instead of 128.9. Inflation 2022 / 2023 / 2024: 9.5 / 9.2 / 5.8% (observed 8.3 / 9.3 / 7.2; before: 8.0 / 8.8 / 6.5).

**Projections and 2024-2025 check.** Unchanged: no scenario sets an envelope yet (`fe_enveloppe`), and the block then stays neutral.

## 89. Cash in circulation: the cheque reform computed by the model

**The mechanism.** The cheque law (law 41-2024, in force on 2 February 2025) ended the post-dated cheque used as credit. The part of that credit that is neither lost nor replaced by other credit must now be pre-financed in cash: the supplier credit that firms keep (TND 3.1 bn × (1 − `tc_F_net` = 0.5)) and household credit not replaced (TND 1.5 bn × (1 − `tc_repl` = 0.25)), about TND 2.7 bn, 1.7% of 2024 GDP (`k_cheq`). Cash demand rises from 14.14% of GDP to 14.14% + `k_cheq` as soon as the reform comes into force. Before, the ratios for 2025 (15.9%) and later years (16.7%) were fitted to BCT observations; no parameter was fitted for this mechanism.

**Test.** Notes and coins in circulation, TND bn, observed (BCT) / old fitted version / mechanism: end 2025: 26.9 / 28.3 / 28.2; end September 2026: 30.0 (21 August) / 31.5 / 30.0. The excess at end 2025, common to both versions, comes from the starting point (23.6 bn at end 2024 in the model, 22.6 observed).

**Checks.** 2024-2025 check unchanged (mean absolute gap 3.7%); backtest unchanged (the reform does not exist before 2025); parity of the two engines. The parameter `tc_F_net` remains a central assumption: 2025 growth cannot pin it down (2025 growth from 0.9% to 0.2% between 0 and 1, against 2.5% observed; the gap comes from elsewhere).

## 90. Backtest: imported energy indexed on diesel (option chosen on 30 December 2026)

**The finding.** The backtest indexed all imported energy on the average Brent price of the current and previous year. This suits Algerian gas (contracts indexed on oil with a lag) but not refined products, which are paid at the current price. Tunisia imports mostly diesel and gasoline (3.92 Mt of products imported in 2024, of which 1.07 Mt diesel and 0.90 Mt gasoline, ONEM; STIR now refines only about 1 Mt); and in 2022 diesel cost 46% more than Brent (EIA: $3.51 a gallon in New York Harbor, i.e. $147 a barrel, against $100.9 for Brent).

**The change.** Imported energy price = 35% gas (average Brent of the current and previous year) + 65% refined products (diesel of the current year, EIA annual series `EER_EPD2DXL0_PF4_RGC_DPG`), as indices with 2014 = 1 (`W_PROD = 0.65` in `retro_2015.py`). The 65% share follows from ONEM volumes (imported products against Algerian gas purchased); it was set before the test and not fitted. Projections and the 2024-2025 check do not change.

**Results.** 2015-2019 calibration loss: 41.93 instead of 46.48, with no re-estimation of parameters; four criteria met (exchange rate: maximum gap 11%; inflation: 1.8 points; debt: 2024 gap −2.6 points instead of −4.5, correlation of changes 0.75). Year 2022: current account −9.1% of GDP (−9.0% observed, −6.7% before); energy subsidy need TND 8.0 bn (7.6 bn paid, 5.1 before); energy imports 11.7 bn (INS 10.6). The threshold of the automatic test is lowered to 41.93 + 0.05.

**Limit.** The 2020-2024 out-of-sample error rises from 128.8 to 144.8. The increase comes entirely from reserves measured in days of imports (78.6 → 94.2): with the same reserves, dearer energy imports cover fewer days, and the model's reserves were already too low (75 days at end 2024, 121 observed). The other items improve or barely move (debt 9.2 → 8.0; growth 7.2 → 6.2; current account 15.4 → 15.2; inflation 7.5 → 7.8; nominal GDP 11.0 → 13.4). The 2023-2024 subsidy need (4.9 and 3.3 bn) stays below the amounts paid (7.0 and 7.1 bn), which probably include settlements of arrears.

**Backtest outputs regenerated.** The file `retro_2015_resultats.json` read by the Validation tab dated from 20 December 2026 and did not reflect sections 86 to 88. The new script `exporter_retro.py` regenerates `retro_2015_resultats.json`, `retro_2015_scores.csv` and `retro_2015.csv` (four runs: default or recalibrated parameters, imposed or free exchange rate).

## 91. Years 2025 and 2026 aligned on observations; shocks and reforms from 2027 (30 December 2026)

**Principle.** At the end of 2026, the years 2025 and 2026 are no longer projections. The model's starting point remains end-2024 (calibration balance sheets and accounts), but the reference scenario takes the published data for 2025 and 2026 (`CALAGE_2526` in `modele.py`), and all scenario shocks and reforms start in 2027: monetary tightening and energy price spike in the first quarter of 2027 (instead of the fourth quarter of 2026), 2027-2028 drought, adaptation, credit boom, favourable terms of trade. The horizon remains 2036.

**Data used for 2025 and 2026.** Euro area inflation (2.1%; ≈ 2.6%) and world demand (euro area 1.5%; ≈ 1.0%; world 3.2%; ≈ 2.9%); US 10-year rate ≈ 4.3%; imported energy (Brent $69.1 then ≈ $96 with the Strait of Hormuz crisis; diesel 2.22 then ≈ 3.74 $/gallon, EIA; same weighting, 35% gas and 65% refined products, as the backtest, section 90); world food prices (FAO 127.2 then ≈ 130); tourism (BCT); observed exchange rate (basket); unchanged energy tariffs; external deleveraging of the State (gross external borrowing cut by 40% in 2025 and 55% in 2026); harvests (rainfall aligned on INS agricultural growth). In 2027, crude oil prices return to their 2024 real level, like gas and refined products in the reference.

**Climate.** The model is calibrated on 2024, a drought year (≈ 0.5 Mt of cereals against ≈ 1.45 Mt in 2025). Option chosen on 30 December 2026: from 2027, return to the 2024 climate, with the reference climate decline. The resulting fall in agriculture makes 2027 a recession year in the reference (−1.2%). A variant where the normal climate is that of 2025 remains to be tested.

**2024-2026 check.** End-2024 stocks unchanged (mean absolute gap 3.7%). 2025: growth 2.4% (2.5% observed, 0.5% before the alignment), inflation 4.2% (5.2%; 6.7% before), unemployment 17.0% (15.2%; 17.6% before), household credit 29.4 bn (30.5; 29.3 before). 2026, partial data: growth 2.0% (≈ 2.2%), inflation 5.4% (≈ 5.4%), unemployment 15.8% (15.0%), end-year reserves 24.6 bn (≈ 23.0; 30.4 before), i.e. 2.9 months of imports (87 days observed). The check (`app/controle_2024.js`) now also shows 2026. Remaining gaps: the model's unemployment is about 1.5 points too high from 2024, and 2025 inflation somewhat low.

**Effect on the scenarios.** Starting reserves in 2027 are lower (2.9 months instead of 3.6): shocks bite harder. Average growth 2025-2036 and worst year: reference 0.88% (−1.2% in 2027); comprehensive programme 3.87% (+2.0% in 2027); energy shock alone 0.86% (−1.25%); double energy and monetary shock 1.17% (−1.9%, two years of decline); severe monetary shock 1.01% (−9.2% in 2028); catastrophe 1.24% (−8.7% in 2028).

## 92. Catastrophe: what the IMF response can and cannot do (tests of 30 December 2026)

Tests on the catastrophe scenario, with no change to the model (annual real GDP changes, 2027 / 2028 / 2029).

| Response | GDP 2027 / 2028 / 2029 | Default | Lowest reserves |
|---|---|---|---|
| None | −6.7 / −8.7 / +4.6 | Q1 2028 | 1.5 months |
| IMF programme (1.5% of GDP a year in 2027-2029, energy tariffs +7% a year) | −4.6 / −9.8 / +3.1 | Q2 2028 | 1.5 months |
| Financing only | −4.6 / −9.8 / +3.1 | Q2 2028 | 1.5 months |
| Tariff increase only | −6.7 / −8.7 / +4.5 | Q1 2028 | 1.5 months |
| IMF + 40% control of non-essential consumer goods imports | −4.0 / −9.3 / +3.4 | Q2 2028 | 1.5 months |
| IMF + freeze on withdrawals of diaspora deposits | −4.4 / −7.0 / −0.3 | Q3 2028 | 1.5 months |
| Doubled financing (3% of GDP a year) | −4.4 / −7.6 / +4.2 | Q2 2028 | 1.8 months |
| Doubled financing + withdrawal freeze | −4.3 / −2.4 / −1.9 | Q1 2029 | 1.9 months |

**Reading.** The tariff increase barely matters. Financing cushions 2027 but only delays default by one quarter: the borrowed foreign currency pays for imports (+3.3% in 2027 instead of +1.4%) instead of rebuilding reserves, and default comes with a heavier debt, hence a harsher 2028 and a slower recovery; the cumulative loss over 2027-2029 is the same (≈ −11%). In the default year consumption falls by 14 to 15% (end of BCT financing, consolidation, 14% inflation), while investment and imports follow the depreciation of the dinar (−17% in 2028) and the rise in interest rates (from 7.4% to 13%). Controlling non-essential imports helps little: these imports weigh little in the foreign-currency drain, which is dominated by diaspora withdrawals, the halt of foreign investment and the energy bill. No tested response avoids default; the best combination (doubled financing and a withdrawal freeze) reduces the 2028 recession from −9.8% to −2.4% and pushes default back to 2029. These variants are not simulator scenarios.

## 93. Imported energy: gas and refined products separated; unemployment compared at constant participation (31 December 2026)

**Gas and diesel.** The imported energy bill was a single item, whose volume followed gas-fired power generation and whose price was a blended index (35% gas, 65% diesel, section 90). It is now split in two: gas (35% of the value in 2024), whose volume follows gas-fired plants and whose price is `gas_idx` (average Brent of the year and the previous one); refined products (`w_carb = 0.65`), whose volume follows energy demand and whose price is `carb_idx` (diesel of the year). Consequence: renewables and nuclear now only reduce the gas part, and the ETAP revival no longer reduces fuel imports. 2025-2026 calibration: gas 0.925 and 1.003, refined products 0.936 and 1.545 (same weighted average as before). Energy shocks apply to both prices.

**Results.** 2015-2019 calibration loss: 41.925 (41.931 before); 2020-2024 out-of-sample error: 144.4 (144.8). Check: 2025 inflation 4.19% (4.18; observed 5.2), 2026 inflation 5.46% (5.44; ≈ 5.4), end-2026 reserves 24.56 bn (24.59; ≈ 23). Average 2027-2036 growth of the reference unchanged (0.62%).

**Unemployment.** Model unemployment does not remove from the labour force those who stop looking for work or emigrate uncounted. It is therefore better compared with unemployment at constant participation than with the INS published rate: keeping the Q3 2025 participation rate (46.1%) with Q3 2026 employment (3,569.4 thousand employed), unemployment would be 17.8% instead of 15.0%. The INS also publishes 17.2% under the new international definition (19th ICLS, September 2025 bulletin). The model gives 17.0% in 2025 and 15.8% in 2026. The check (`app/controle_2024.js`) prints these measures.

**Effects on scenarios (2027-2036 average growth; energy bill in % of GDP in 2036; end-2036 public debt; before → after).** The split matters mostly where the power mix changes: overall programme 4.21 → 4.17%, bill 5.2 → 7.4%, debt 74.9 → 81.5%, average current account −6.7 → −7.3%; sober growth 3.35 → 3.31%, bill 4.2 → 6.9%, debt 83.1 → 91.6%; offshore fields 0.90 → 0.75%, bill 3.9 → 6.1%, debt 94.9 → 102.9%; reference unchanged (0.62%, debt 106.0 → 106.1). Before, each gigawatt of solar or nuclear and each cubic metre of national gas also wrongly reduced fuel imports: the foreign-exchange gain of energy programmes was overstated by 2 to 2.7 points of GDP a year in 2036. The working paper results for the programme (debt 74.9%) need updating.

## 94. Demurrage: measuring its effect on import prices (31 December 2026)

**Mechanism.** When the Cereals Office cannot pay, ships wait offshore and the seller charges for the wait (≈ 30,000 dinars per day and per ship in August 2023, eight ships waiting; four ships blocked at Sfax at end-2021; five in May 2022). In the model, the cereal surcharge is proportional to the shortfall of the basic-products envelope (`sur_A_k × (1 − ic)`, section 88); that of refined products to the share of the energy subsidy above its ceiling (`sur_E_max × min(1, sub_gap / 0.30)`). Measured values: `sur_A_k = 0.035` (≈ 1% of the cereal bill in 2023), `sur_E_max = 0.02` (at most 2% for fuels).

**Measurement (backtest, imposed exchange rate).** 2022: cereals +0.6% (30 m TND), fuels +1.0% (85 m), total 115 m (0.09% of GDP); 2023: +0.85% and +1.16%, 134 m (0.09%); 2024: +1.0% and +0.2%, 68 m. In 2027 (most likely scenario, section 96), about 100 m, almost all on fuels. The macroeconomic effect is small: 2027 growth −0.01 point, inflation +0.04 point.

**Decision.** The mechanism slightly worsens the 2020-2024 out-of-sample error (144.4 → 145.4): it is therefore off by default (`sur_A_k = sur_E_max = 0`). The real cost of arrears runs less through demurrage than through suppliers' risk premiums and prepayment, which the model does not measure separately.

## 95. Migrants from sub-Saharan Africa (31 December 2026)

**Data.** There is no census of irregular migrants: 20,000 to 25,000 according to the IOM (April 2026), 25,000 to 30,000 according to NGOs (November 2026), about 50,000 in the Sfax region in early 2025; 10,254 repatriations from January to October 2026. Path used (millions): 0.010 until 2018 (assumption), 0.015 (2019-2020), 0.020 (2021), 0.030 (2022), 0.050 (2023-2024), 0.035 (2025), 0.027 (2026 onwards).

**Mechanism.** Half of the migrants work informally (agriculture, construction); half of these jobs are taken from Tunisian informal employment; their wage is 40% of the average formal wage; they send 30% of their earnings home with foreign currency bought on the parallel market, which informal importers then lack. The labour force survey, a household survey, does not count them in the labour force.

**Effects.** About 7,000 fewer Tunisian informal jobs (+0.14 to +0.15 point of unemployment in 2025-2027); remittances of 40 to 50 m TND a year; negligible effect on growth (−0.01 point in 2027). Including these migrants thus moves model unemployment further from the INS rate. The module slightly worsens the backtest (41.925 → 41.931; out of sample 144.4 → 144.5): off by default (`mig_k = 0`), switched on with `mig_k = 1`.

## 96. Most likely scenario for 2027 (31 December 2026)

**Assumptions.** Brent at $85 on average (EIA, December 2026), hence gas at 1.08 and refined products at 1.32 (real indices, 2024 = 1); slower external demand (1.9%); no global monetary shock; climate: the 2026-2027 season starts dry (55 mm of rain by 20 December against a 92.5 mm average; dams at 42%), the central variant takes a climate halfway between 2024 and 2025.

**2027 results (growth, inflation, unemployment, current account in % of GDP, end-year reserves).** 2024 climate: −1.2%, 7.3%, 16.2%, −3.5%, 28.6 bn. Median climate: −0.35%, 7.3%, 15.9%, −3.1%, 29.0 bn. 2025 climate: +0.4%, 7.3%, 15.6%, −2.6%, 29.6 bn. No default. Outside agriculture, branches grow by about 1 to 1.3%; the fall in harvests after two good years makes the difference.

## 97. Endogenous participation: discouraged unemployed (31 December 2026)

**Mechanism.** The model's labour force grows at a constant participation rate; a share `part_d` leaves it, discouraged, when unemployment stays high. This share tends towards `part_k × (smoothed u − part_u0)` at speed `part_beta`, unemployment being smoothed over one year. INS-type unemployment (`unemp_ins`) is computed on the labour force so measured.

**Calibration (2015-2024 backtest, INS participation rate, second-quarter surveys).** `part_k = 1.6`, `part_beta = 0.25` a year, `part_u0 = 16%`: the rule explains 81% of the deviations of participation from its 2015-2019 average (47.2%). Participation model / observed: 2021 46.8 / 47.0; 2022 46.4 / 46.0; 2023 46.3 / 46.3; 2024 46.5 / 46.0. The 2021-2022 fall is thus a discouragement effect after the 2020-2021 unemployment (18%).

**What the rule does not explain.** In 2025-2026, the model predicts a slight rise in participation (46.1 then 46.2%), whereas it falls to 44.7% in Q2 2026: the model's INS-type unemployment (17.1% in 2025, 16.1% in 2026) moves slightly further from the published figures (15.3 and 14.9%) than model unemployment (17.0 and 15.8%). The 2026 drop does not come from unemployment: uncounted emigration, or the effect of the fast growth of the population aged 15 and over (+1.7% in a year) on the denominator. Over 2015-2024, the gap between the model and the INS mostly comes from employment that is too high in the 2023-2024 backtest.

**What it adds.** When unemployment falls, the discouraged come back: in the overall programme, 4.0% unemployment in 2036 corresponds to 6.2% in the INS sense (participation back up to 47.1%); in 2030, 10.1% and 11.6%. In the reference, 18.2% and 18.0% in 2036.

**Decision.** The rule does not change the dynamics (`part_fb = 0`): calibration loss and check unchanged. The test where the measured labour force weighs on wages (`part_fb = 1`) improves the out-of-sample error (144.4 → 144.3) but worsens the calibration loss by one thousandth (41.925 → 41.926): it is not kept.

**Version 1.0.5** (26 December 2026; DOI: https://doi.org/10.5281/zenodo.25668763, GitHub tag `version1.0.5`): private credit in the Private debt tab corrected (section 82) and Saving tab (section 83). No change to the model's computations: results identical to version 1.0.4.

**Version 1.0.6** (27 December 2026; DOI: https://doi.org/10.5281/zenodo.25696929, GitHub tag `version1.0.6`): Saving tab completed (section 84): formal and informal private saving, saving − investment gaps and current account in % of GDP, formal private split into wage-earner households, firms and private banks; orphan cache file removed from the repository. No change to the model's computations: results identical to version 1.0.5.

**Version 1.0.7** (31 December 2026; DOI: https://doi.org/10.5281/zenodo.25828653, GitHub tag `Version1.0.7`): imported inputs in sovereign default (section 85); 2020 IMF emergency loan in the backtest (section 86); gas price error corrected and energy cost price without delay (section 87); shortages of basic products through the fixed budget envelope (section 88); cash in circulation computed from the cheque reform (section 89); imported energy indexed on diesel in the backtest and backtest outputs regenerated (section 90); years 2025-2026 aligned on observations, shocks and reforms from 2027, check extended to 2026 (section 91); tests of responses to the catastrophe (section 92); shared time slider on the phase diagrams of the Crises tab. These changes modify the results: 2015-2019 calibration loss 41.93 (46.48 in 1.0.6); average 2025-2036 growth of the reference 0.88% (1.25% in 1.0.6), with a recession in 2027 due to the return to the 2024 climate; the double energy and monetary shock now makes GDP fall. The working paper results remain those of version 1.0.1 (DOI 10.5281/zenodo.25485043).

**Version 1.0.8** (31 December 2026; DOI: https://doi.org/10.5281/zenodo.25829654, GitHub tag `version1.0.8`): imported energy split into gas and refined products, unemployment compared at constant participation (section 93); demurrage measured, off by default (section 94); sub-Saharan migrants, off by default (section 95); most likely scenario for 2027 (section 96); endogenous participation and INS-type unemployment (section 97). Backtest unchanged or improved (2015-2019 loss 41.925; out of sample 144.4 instead of 144.8). Reference unchanged (average 2027-2036 growth 0.62%, debt 106% in 2036). Energy programmes cost more foreign exchange than in 1.0.7: overall programme 4.17% growth (4.21), debt 81.5% of GDP in 2036 (74.9), average inflation 5.5% (5.1); unemployment of 4.0% in 2036, i.e. 6.2% in the INS sense; Monte Carlo: median debt 80.5% [74.0; 85.1].
