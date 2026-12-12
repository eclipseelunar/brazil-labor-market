# Escolaridade, renda e desemprego no Brasil

Análise da **PNAD Contínua** do IBGE com **Python (pandas e matplotlib)**. O projeto responde a cinco perguntas:

1. Quanto a mais ganha quem tem **ensino superior completo**?
2. Essa vantagem do diploma cresceu ou diminuiu desde 2012?
3. Ela é igual em todos os estados?
4. Como o **desemprego** se comportou antes, durante e depois da pandemia, e quanto ele varia entre os estados?
5. Estados com renda maior têm menos desemprego?

Os dados vêm direto da API do SIDRA (IBGE) e são atualizados sozinhos: todo dia 20, o GitHub Actions busca as tabelas novas, refaz a análise e reescreve a seção de resultados abaixo.

## Principais resultados

<!-- resultados -->
_Dados até 3º trimestre 2026 (desemprego) e 2025 (renda). Esta seção é escrita pelo `src/analise.py` a cada atualização._

- **Diploma e renda:** em 2025, quem tem superior completo ganhava em média **R$ 6.947** por mês, contra R$ 2.640 de quem parou no ensino médio: **2,63 vezes mais**. Contra quem não tem instrução (R$ 1.518), a diferença é de 4,58 vezes.
- **A vantagem mudou com o tempo:** era 2,84x em 2012 e está em 2,63x. O maior valor foi 2,94x (2016) e o menor, 2,62x (2024).
- **Ganho real desde 2012** (já descontada a inflação): superior completo -10,5%, médio completo -3,6%, sem instrução 23,9%, média geral 15,5%.
- **Paradoxo de Simpson:** a média geral subiu 15,5%, mas a renda de quem tem superior completo (-10,5%) e médio completo (-3,6%) não acompanhou. Não é erro: mais gente passou a ter diploma, e essa mudança na composição puxa a média geral para cima.
- **Por estado:** o diploma rende mais em **PI** (3,32x) e menos em **MT** (1,90x). A maior renda de quem tem superior completo está em DF (R$ 10.356).
- **Desemprego:** **5,2%** no 3º trimestre 2026. O pico foi 14,9% (3º trimestre 2020), na pandemia; em 2019, a média tinha sido 12,0%. O menor valor da série é 5,1% (4º trimestre 2025).
- **Diferença entre estados:** em 2025, PE teve 10,2% de desemprego e SC, 2,4%: 4,2 vezes mais.
- **Renda x desemprego:** a correlação entre os estados é **-0,34** (2025).
<!-- /resultados -->

## Gráficos

![Renda por nível de instrução](figuras/1_renda_por_instrucao.png)

![Vantagem do diploma ao longo dos anos](figuras/2_premio_do_diploma.png)

![Vantagem do diploma por estado](figuras/3_premio_por_estado.png)

![Desemprego no Brasil desde 2012](figuras/4_desemprego_brasil.png)

![Desemprego por estado e ano](figuras/5_desemprego_por_estado.png)

![Renda e desemprego por estado](figuras/6_renda_x_desemprego.png)

## Os dados

| Tabela (SIDRA) | O que tem | Frequência |
|---|---|---|
| [7443](https://sidra.ibge.gov.br/tabela/7443) | Rendimento médio mensal real de todos os trabalhos, por nível de instrução | anual, desde 2012 |
| [4099](https://sidra.ibge.gov.br/tabela/4099) | Taxa de desocupação das pessoas de 14 anos ou mais | trimestral, desde 2012 |

As duas vêm para o Brasil, as 5 regiões e as 27 unidades da federação.

- **Rendimento real** quer dizer que o IBGE já corrigiu os valores pela inflação: todos os anos estão a preços do ano mais recente, então dá para comparar 2012 com hoje.
- **Taxa de desocupação** é a parte das pessoas que querem trabalhar e procuraram emprego, mas não acharam.
- A **vantagem do diploma** usada aqui é uma razão simples: rendimento médio de quem tem superior completo ÷ rendimento médio de quem tem médio completo.

## Como foi feito

| Etapa | Arquivo | O que acontece |
|---|---|---|
| Coleta | [`src/coleta.py`](src/coleta.py) | Busca as duas tabelas na API do SIDRA, com novas tentativas se ela falhar. Se não responder, a análise usa os dados que já estão no repositório. |
| Tratamento | [`src/analise.py`](src/analise.py) | Converte os vazios do IBGE ("...", "-") em nulos, encurta os nomes dos níveis de instrução, transforma o código do trimestre (202603) em data e liga cada estado à sua sigla e região. |
| Análise | [`src/analise.py`](src/analise.py) | `pivot` para comparar níveis e anos, `groupby` para a média anual do desemprego por estado (só anos com os 4 trimestres), correlação e reta de tendência entre renda e desemprego. |
| Saída | [`resultados/`](resultados) e [`figuras/`](figuras) | Tabelas tratadas em CSV, resumo em JSON e 6 gráficos. |

**Cuidados na leitura:** a vantagem do diploma é uma média simples. Ela não separa o efeito do curso de outras diferenças entre as pessoas (idade, área, cidade, experiência). E correlação entre estados não prova causa.

## Como rodar

```bash
pip install -r requirements.txt
python src/coleta.py     # baixa as tabelas para data/raw/
python src/analise.py    # gera resultados/, figuras/ e atualiza este README
```

## Estrutura

```
src/coleta.py                    coleta na API do SIDRA (só biblioteca padrão)
src/analise.py                   tratamento, análise e gráficos (pandas, NumPy, matplotlib)
data/raw/                        tabelas como vieram da API
resultados/                      tabelas tratadas e resumo.json
figuras/                         os gráficos
.github/workflows/atualizar.yml  atualização automática todo dia 20
```

**Tecnologias:** Python, pandas (`pivot`, `groupby`, `unstack`, `PeriodIndex`, `corr`), NumPy (`polyfit`), matplotlib, API REST do IBGE, GitHub Actions.

<sub>Dados públicos do IBGE (PNAD Contínua). Feito com o Claude Code como apoio na escrita e na revisão do código.</sub>
