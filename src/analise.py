"""Escolaridade, renda e desemprego no Brasil (PNAD Contínua), com pandas e matplotlib.

Lê data/raw/*.csv (gerados por coleta.py) e produz:
  resultados/*.csv       tabelas tratadas
  resultados/resumo.json os números principais
  figuras/*.png          os gráficos
  README.md              a seção de resultados, entre os marcadores
"""
import json
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
FIG = os.path.join(BASE, "figuras")
RES = os.path.join(BASE, "resultados")

AZUL, LARANJA = "#257de0", "#f47230"
TEXTO, TEXTO2, CINZA, CINZA_BARRA = "#191919", "#666666", "#9a9a9a", "#c9c9c9"
FONTE = "Fonte: IBGE, PNAD Contínua (tabelas 7443 e 4099 do SIDRA). Cálculos próprios."

UF = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI", 23: "CE",
      24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP",
      41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
REGIAO = {1: "Norte", 2: "Nordeste", 3: "Sudeste", 4: "Sul", 5: "Centro-Oeste"}
NIVEIS = {  # nome no IBGE -> nome curto, na ordem
    "Sem instrução": "Sem instrução",
    "Ensino fundamental incompleto ou equivalente": "Fundamental incompleto",
    "Ensino fundamental completo ou equivalente": "Fundamental completo",
    "Ensino médio incompleto ou equivalente": "Médio incompleto",
    "Ensino médio completo ou equivalente": "Médio completo",
    "Ensino superior incompleto ou equivalente": "Superior incompleto",
    "Superior completo": "Superior completo",
}

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#b0b0b0",
    "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
    "axes.grid": True, "grid.color": "#e8e8e8", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "lines.linewidth": 2, "figure.facecolor": "white", "axes.facecolor": "white",
})


# ------------------------------------------------------------------ utilidades
def br(x, casas=1):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def reais(x):
    return "R$ " + br(x, 0)


def cabecalho(fig, titulo, subtitulo):
    fig.text(0.012, 0.975, titulo, fontsize=13.5, weight="bold", color=TEXTO, va="top")
    fig.text(0.012, 0.915, subtitulo, fontsize=10, color=TEXTO2, va="top")
    fig.text(0.012, 0.012, FONTE, fontsize=8, color=CINZA)


def salvar(fig, nome):
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, nome), bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


# -------------------------------------------------------------------- dados
def carregar():
    renda = pd.read_csv(os.path.join(RAW, "renda_por_instrucao.csv"))
    renda["valor"] = pd.to_numeric(renda["valor"], errors="coerce")       # o IBGE usa "..." e "-" para vazio
    renda["instrucao"] = renda["instrucao"].map(NIVEIS).fillna(renda["instrucao"])

    deso = pd.read_csv(os.path.join(RAW, "desocupacao.csv"))
    deso["valor"] = pd.to_numeric(deso["valor"], errors="coerce")
    deso["ano"] = deso["trimestre"] // 100
    deso["tri"] = deso["trimestre"] % 100
    deso["data"] = pd.PeriodIndex.from_fields(year=deso["ano"], quarter=deso["tri"], freq="Q").to_timestamp()

    for df in (renda, deso):
        df["uf"] = df["codigo"].map(UF)
        df["regiao"] = np.where(df["nivel"] == "Unidade da Federação", (df["codigo"] // 10).map(REGIAO), None)
    return renda, deso


# ------------------------------------------------------------------ análise
def analisar(renda, deso):
    r = {}
    ano = int(renda.dropna(subset=["valor"])["ano"].max())
    r["ano_renda"], r["ano_inicial_renda"] = ano, int(renda["ano"].min())

    # 1. renda por nível de instrução no Brasil
    brasil = renda[renda["nivel"] == "Brasil"].pivot(index="ano", columns="instrucao", values="valor")
    ultimo = brasil.loc[ano]
    r["renda_brasil"] = {n: float(ultimo[n]) for n in [*NIVEIS.values(), "Total"]}
    r["premio_superior_vs_medio"] = float(ultimo["Superior completo"] / ultimo["Médio completo"])
    r["premio_superior_vs_sem_instrucao"] = float(ultimo["Superior completo"] / ultimo["Sem instrução"])
    premio = (brasil["Superior completo"] / brasil["Médio completo"]).rename("superior_sobre_medio")
    r["premio_inicio"], r["premio_fim"] = float(premio.iloc[0]), float(premio.iloc[-1])
    r["premio_max"], r["premio_max_ano"] = float(premio.max()), int(premio.idxmax())
    r["premio_min"], r["premio_min_ano"] = float(premio.min()), int(premio.idxmin())
    var = brasil.loc[ano] / brasil.loc[r["ano_inicial_renda"]] - 1
    r["variacao_real_desde_inicio"] = {n: float(var[n]) * 100 for n in [*NIVEIS.values(), "Total"]}

    # 2. o prêmio do diploma em cada estado
    ufs = renda[(renda["nivel"] == "Unidade da Federação") & (renda["ano"] == ano)]
    por_uf = ufs.pivot(index="uf", columns="instrucao", values="valor")
    por_uf["premio"] = por_uf["Superior completo"] / por_uf["Médio completo"]
    por_uf = por_uf.sort_values("premio")
    r["premio_uf_max"] = (por_uf.index[-1], float(por_uf["premio"].iloc[-1]))
    r["premio_uf_min"] = (por_uf.index[0], float(por_uf["premio"].iloc[0]))
    r["renda_superior_uf_max"] = (por_uf["Superior completo"].idxmax(), float(por_uf["Superior completo"].max()))

    # 3. desemprego no Brasil
    bra = deso[deso["nivel"] == "Brasil"].set_index("data")["valor"].dropna()
    r["deso_atual"], r["deso_atual_tri"] = float(bra.iloc[-1]), deso.loc[deso["data"] == bra.index[-1], "trimestre_nome"].iloc[0]
    pico = bra.idxmax()
    r["deso_pico"], r["deso_pico_tri"] = float(bra.max()), deso.loc[deso["data"] == pico, "trimestre_nome"].iloc[0]
    r["deso_min"] = float(bra.min())
    r["deso_min_tri"] = deso.loc[deso["data"] == bra.idxmin(), "trimestre_nome"].iloc[0]
    r["deso_media_2019"] = float(bra[bra.index.year == 2019].mean())

    # 4. desemprego por estado: média do ano mais recente completo (4 trimestres)
    est = deso[deso["nivel"] == "Unidade da Federação"].dropna(subset=["valor"])
    completos = est.groupby("ano")["tri"].nunique()
    ano_deso = int(completos[completos == 4].index.max())
    media_ano = est.groupby(["uf", "ano"])["valor"].mean().unstack("ano")
    r["ano_deso_uf"] = ano_deso
    atual = media_ano[ano_deso].sort_values()
    r["deso_uf_menor"] = (atual.index[0], float(atual.iloc[0]))
    r["deso_uf_maior"] = (atual.index[-1], float(atual.iloc[-1]))
    r["deso_uf_razao"] = float(atual.iloc[-1] / atual.iloc[0])

    # 5. renda x desemprego por estado, no mesmo ano
    ano_cruz = min(ano, ano_deso)
    renda_total = renda[(renda["nivel"] == "Unidade da Federação") & (renda["ano"] == ano_cruz)
                        & (renda["instrucao"] == "Total")].set_index("uf")["valor"]
    cruz = pd.DataFrame({"renda": renda_total, "desocupacao": media_ano[ano_cruz]}).dropna()
    r["ano_cruzamento"] = ano_cruz
    r["correlacao_renda_desocupacao"] = float(cruz["renda"].corr(cruz["desocupacao"]))
    return r, brasil, premio, por_uf, bra, est, media_ano, cruz


# ---------------------------------------------------------------- gráficos
def grafico_niveis(r):
    niveis = list(NIVEIS.values())
    valores = [r["renda_brasil"][n] for n in niveis]
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.subplots_adjust(top=0.80, bottom=0.10, left=0.2)
    cores = [AZUL if n == "Superior completo" else CINZA_BARRA for n in niveis]
    ax.barh(niveis, valores, color=cores, height=0.62)
    for i, v in enumerate(valores):
        ax.annotate(reais(v), (v, i), xytext=(5, 0), textcoords="offset points", va="center", fontsize=9, color=TEXTO)
    ax.axvline(r["renda_brasil"]["Total"], color=TEXTO2, linewidth=1, linestyle="--")
    ax.annotate(f"média geral: {reais(r['renda_brasil']['Total'])}", (r["renda_brasil"]["Total"], len(niveis) - 0.5),
                xytext=(4, 0), textcoords="offset points", fontsize=8.5, color=TEXTO2)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("rendimento médio mensal real (R$)")
    ax.set_xlim(0, max(valores) * 1.18)
    cabecalho(fig, f"Quem tem superior completo ganha {br(r['premio_superior_vs_medio'])} vezes mais do que quem parou no ensino médio",
              f"Rendimento médio mensal de todos os trabalhos, por nível de instrução, Brasil, {r['ano_renda']}")
    salvar(fig, "1_renda_por_instrucao.png")


def grafico_premio(premio, r):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    fig.subplots_adjust(top=0.78, bottom=0.12)
    ax.plot(premio.index, premio.values, color=AZUL, marker="o", markersize=5)
    for ano in (premio.index[0], r["premio_max_ano"], premio.index[-1]):
        ax.annotate(f"{br(premio.loc[ano], 2)}x", (ano, premio.loc[ano]), xytext=(0, 9), textcoords="offset points",
                    ha="center", fontsize=9, color=TEXTO)
    ax.set_xticks(list(premio.index))
    ax.set_ylabel("superior completo ÷ médio completo")
    ax.set_ylim(min(premio.min() * 0.9, 2), premio.max() * 1.12)
    tendencia = "diminuiu" if r["premio_fim"] < r["premio_inicio"] else "aumentou"
    cabecalho(fig, f"A vantagem do diploma {tendencia}: de {br(r['premio_inicio'], 2)}x em {premio.index[0]} para {br(r['premio_fim'], 2)}x em {premio.index[-1]}",
              "Quantas vezes o rendimento médio de quem tem superior completo é maior que o de quem tem médio completo")
    salvar(fig, "2_premio_do_diploma.png")


def grafico_premio_uf(por_uf, r):
    fig, ax = plt.subplots(figsize=(10, 8.2))
    fig.subplots_adjust(top=0.88, bottom=0.10)
    media = r["premio_superior_vs_medio"]
    cores = [AZUL if uf in (por_uf.index[0], por_uf.index[-1]) else CINZA_BARRA for uf in por_uf.index]
    ax.barh(por_uf.index, por_uf["premio"], color=cores, height=0.66)
    for i, (uf, v) in enumerate(por_uf["premio"].items()):
        ax.annotate(f"{br(v, 2)}x", (v, i), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8.5, color=TEXTO)
    ax.axvline(media, color=TEXTO2, linewidth=1, linestyle="--")
    ax.annotate(f"Brasil: {br(media, 2)}x", (media, -0.9), xytext=(4, 0), textcoords="offset points", fontsize=8.5, color=TEXTO2)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("superior completo ÷ médio completo")
    ax.set_xlim(0, por_uf["premio"].max() * 1.12)
    ax.set_ylim(-1.4, len(por_uf) - 0.4)
    cabecalho(fig, f"O diploma vale mais em {r['premio_uf_max'][0]} ({br(r['premio_uf_max'][1], 2)}x) e menos em {r['premio_uf_min'][0]} ({br(r['premio_uf_min'][1], 2)}x)",
              f"Vantagem de renda do superior completo sobre o médio completo, por estado, {r['ano_renda']}")
    salvar(fig, "3_premio_por_estado.png")


def grafico_desemprego(bra, est, r):
    faixa = est.groupby("data")["valor"].agg(["min", "max"])
    fig, ax = plt.subplots(figsize=(10, 4.8))
    fig.subplots_adjust(top=0.80, bottom=0.12)
    ax.fill_between(faixa.index, faixa["min"], faixa["max"], color=AZUL, alpha=0.12, linewidth=0)
    ax.plot(bra.index, bra.values, color=AZUL)
    pico = bra.idxmax()
    ax.annotate(f"pico: {br(r['deso_pico'])}% ({r['deso_pico_tri']})", (pico, bra.max()), xytext=(8, 4),
                textcoords="offset points", fontsize=9, color=TEXTO)
    ax.annotate(f"{br(r['deso_atual'])}%", (bra.index[-1], bra.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=9, color=TEXTO)
    ax.text(0.015, 0.95, "área: do estado com menos ao estado com mais desemprego", transform=ax.transAxes,
            fontsize=8.5, color=TEXTO2, va="top")
    ax.set_ylabel("taxa de desocupação (%)")
    ax.set_ylim(0, faixa["max"].max() * 1.12)
    ax.set_xlim(bra.index[0], bra.index[-1] + pd.DateOffset(months=15))
    anos = list(range(bra.index[0].year, bra.index[-1].year + 1, 2))
    ax.set_xticks([pd.Timestamp(year=a, month=1, day=1) for a in anos], [str(a) for a in anos])
    cabecalho(fig, f"O desemprego caiu de {br(r['deso_pico'])}% no pico da pandemia para {br(r['deso_atual'])}%",
              "Taxa de desocupação trimestral no Brasil (linha) e a faixa entre os estados (área)")
    salvar(fig, "4_desemprego_brasil.png")


def grafico_calor(media_ano, r):
    tabela = media_ano.sort_values(r["ano_deso_uf"], ascending=False)
    tabela = tabela[[c for c in tabela.columns if c <= r["ano_deso_uf"]]]
    fig, ax = plt.subplots(figsize=(10, 8.4))
    fig.subplots_adjust(top=0.89, bottom=0.06)
    img = ax.imshow(tabela.values, cmap="Blues", aspect="auto")
    ax.set_xticks(range(len(tabela.columns)), tabela.columns, rotation=0, fontsize=8.5)
    ax.set_yticks(range(len(tabela.index)), tabela.index, fontsize=8.5)
    ax.tick_params(length=0)
    ax.grid(False)
    for lado in ax.spines.values():
        lado.set_visible(False)
    barra = fig.colorbar(img, ax=ax, shrink=0.6, pad=0.02)
    barra.set_label("taxa de desocupação média no ano (%)", color=TEXTO2)
    barra.outline.set_visible(False)
    cabecalho(fig, f"Em {r['ano_deso_uf']}, o desemprego em {r['deso_uf_maior'][0]} foi {br(r['deso_uf_razao'])} vezes o de {r['deso_uf_menor'][0]}",
              "Média anual da taxa de desocupação por estado (ordem: do maior para o menor no último ano)")
    salvar(fig, "5_desemprego_por_estado.png")


def grafico_dispersao(cruz, r):
    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.subplots_adjust(top=0.82, bottom=0.11)
    ax.scatter(cruz["renda"], cruz["desocupacao"], s=48, color=AZUL, edgecolor="white", linewidth=1.5, zorder=3)
    destaques = set(cruz["renda"].nlargest(3).index) | set(cruz["renda"].nsmallest(3).index) \
        | set(cruz["desocupacao"].nlargest(2).index) | set(cruz["desocupacao"].nsmallest(2).index)
    for uf, linha in cruz.loc[sorted(destaques)].iterrows():
        ax.annotate(uf, (linha["renda"], linha["desocupacao"]), xytext=(6, 3), textcoords="offset points",
                    fontsize=9, color=TEXTO)
    a, b = np.polyfit(cruz["renda"], cruz["desocupacao"], 1)
    xs = np.linspace(cruz["renda"].min(), cruz["renda"].max(), 50)
    ax.plot(xs, a * xs + b, color=TEXTO2, linewidth=1, linestyle="--")
    ax.set_xlabel("rendimento médio mensal real (R$)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: br(x, 0)))
    ax.set_ylabel("taxa de desocupação média no ano (%)")
    forca = "forte" if abs(r["correlacao_renda_desocupacao"]) >= 0.6 else "moderada" if abs(r["correlacao_renda_desocupacao"]) >= 0.3 else "fraca"
    sentido = "mais renda, menos desemprego" if r["correlacao_renda_desocupacao"] < 0 else "mais renda, mais desemprego"
    cabecalho(fig, f"Entre os estados, a relação é {forca}: {sentido} (r = {br(r['correlacao_renda_desocupacao'], 2)})",
              f"Cada ponto é um estado: rendimento médio de todos os trabalhos e desemprego médio, {r['ano_cruzamento']}")
    salvar(fig, "6_renda_x_desemprego.png")


# ------------------------------------------------------------------- saída
def escrever_readme(r):
    rb = r["renda_brasil"]
    vr = r["variacao_real_desde_inicio"]
    simpson = ""
    if vr["Total"] > max(vr["Superior completo"], vr["Médio completo"]):
        simpson = (f"\n- **Paradoxo de Simpson:** a média geral subiu {br(vr['Total'], 1)}%, mas a renda de quem tem superior "
                   f"completo ({br(vr['Superior completo'], 1)}%) e médio completo ({br(vr['Médio completo'], 1)}%) não acompanhou. "
                   "Não é erro: mais gente passou a ter diploma, e essa mudança na composição puxa a média geral para cima.")
    texto = f"""<!-- resultados -->
_Dados até {r['deso_atual_tri']} (desemprego) e {r['ano_renda']} (renda). Esta seção é escrita pelo `src/analise.py` a cada atualização._

- **Diploma e renda:** em {r['ano_renda']}, quem tem superior completo ganhava em média **{reais(rb['Superior completo'])}** por mês, contra {reais(rb['Médio completo'])} de quem parou no ensino médio: **{br(r['premio_superior_vs_medio'], 2)} vezes mais**. Contra quem não tem instrução ({reais(rb['Sem instrução'])}), a diferença é de {br(r['premio_superior_vs_sem_instrucao'], 2)} vezes.
- **A vantagem mudou com o tempo:** era {br(r['premio_inicio'], 2)}x em {r['ano_inicial_renda']} e está em {br(r['premio_fim'], 2)}x. O maior valor foi {br(r['premio_max'], 2)}x ({r['premio_max_ano']}) e o menor, {br(r['premio_min'], 2)}x ({r['premio_min_ano']}).
- **Ganho real desde {r['ano_inicial_renda']}** (já descontada a inflação): superior completo {br(r['variacao_real_desde_inicio']['Superior completo'], 1)}%, médio completo {br(r['variacao_real_desde_inicio']['Médio completo'], 1)}%, sem instrução {br(r['variacao_real_desde_inicio']['Sem instrução'], 1)}%, média geral {br(r['variacao_real_desde_inicio']['Total'], 1)}%.{simpson}
- **Por estado:** o diploma rende mais em **{r['premio_uf_max'][0]}** ({br(r['premio_uf_max'][1], 2)}x) e menos em **{r['premio_uf_min'][0]}** ({br(r['premio_uf_min'][1], 2)}x). A maior renda de quem tem superior completo está em {r['renda_superior_uf_max'][0]} ({reais(r['renda_superior_uf_max'][1])}).
- **Desemprego:** **{br(r['deso_atual'])}%** no {r['deso_atual_tri']}. O pico foi {br(r['deso_pico'])}% ({r['deso_pico_tri']}), na pandemia; em 2019, a média tinha sido {br(r['deso_media_2019'])}%. O menor valor da série é {br(r['deso_min'])}% ({r['deso_min_tri']}).
- **Diferença entre estados:** em {r['ano_deso_uf']}, {r['deso_uf_maior'][0]} teve {br(r['deso_uf_maior'][1])}% de desemprego e {r['deso_uf_menor'][0]}, {br(r['deso_uf_menor'][1])}%: {br(r['deso_uf_razao'])} vezes mais.
- **Renda x desemprego:** a correlação entre os estados é **{br(r['correlacao_renda_desocupacao'], 2)}** ({r['ano_cruzamento']}).
<!-- /resultados -->"""
    caminho = os.path.join(BASE, "README.md")
    with open(caminho, encoding="utf-8") as f:
        readme = f.read()
    readme = re.sub(r"<!-- resultados -->.*?<!-- /resultados -->", lambda _: texto, readme, flags=re.S)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)


def main():
    renda, deso = carregar()
    r, brasil, premio, por_uf, bra, est, media_ano, cruz = analisar(renda, deso)
    os.makedirs(RES, exist_ok=True)
    brasil[[*NIVEIS.values(), "Total"]].to_csv(os.path.join(RES, "renda_brasil_por_instrucao.csv"))
    premio.round(3).to_csv(os.path.join(RES, "premio_do_diploma_brasil.csv"))
    por_uf.round(3).to_csv(os.path.join(RES, "renda_por_estado.csv"))
    media_ano.round(2).to_csv(os.path.join(RES, "desemprego_medio_por_estado.csv"))
    cruz.round(2).to_csv(os.path.join(RES, "renda_x_desemprego_por_estado.csv"), index_label="uf")
    with open(os.path.join(RES, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    grafico_niveis(r)
    grafico_premio(premio, r)
    grafico_premio_uf(por_uf, r)
    grafico_desemprego(bra, est, r)
    grafico_calor(media_ano, r)
    grafico_dispersao(cruz, r)
    escrever_readme(r)
    print(json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
