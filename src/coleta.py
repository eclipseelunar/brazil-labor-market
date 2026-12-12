"""Baixa duas tabelas da PNAD Contínua (IBGE) pela API do SIDRA e grava em data/raw/.

  7443  Rendimento médio mensal real de todos os trabalhos, por nível de instrução (anual, desde 2012)
  4099  Taxa de desocupação (trimestral, desde 2012)

As duas vêm para o Brasil, as 5 regiões e as 27 unidades da federação.
Se a API não responder, os CSVs que já estão no repositório continuam valendo.
"""
import csv
import json
import os
import time
import urllib.request

PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
TABELAS = {
    "renda_por_instrucao": ("https://apisidra.ibge.gov.br/values/t/7443/n1/all/n2/all/n3/all"
                            "/v/10774/p/all/c1568/all",
                            {"NN": "nivel", "D1C": "codigo", "D1N": "local", "D3C": "ano",
                             "D4N": "instrucao", "V": "valor"}),
    "desocupacao": ("https://apisidra.ibge.gov.br/values/t/4099/n1/all/n2/all/n3/all/v/4099/p/all",
                    {"NN": "nivel", "D1C": "codigo", "D1N": "local", "D3C": "trimestre",
                     "D3N": "trimestre_nome", "V": "valor"}),
}


def baixar(url, tentativas=4):
    for n in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "brazil-labor-market"})
            with urllib.request.urlopen(req, timeout=120) as r:
                dados = json.load(r)
            if len(dados) < 2:
                raise ValueError("resposta vazia")
            return dados[1:]                 # a primeira linha é o cabeçalho
        except Exception as erro:  # noqa: BLE001 - qualquer falha de rede vira nova tentativa
            print(f"  tentativa {n} falhou ({erro})")
            time.sleep(5 * n)
    return None


def main():
    os.makedirs(PASTA, exist_ok=True)
    for nome, (url, colunas) in TABELAS.items():
        linhas = baixar(url)
        if linhas is None:
            print(f"AVISO: {nome} não foi atualizada; fica o arquivo anterior")
            continue
        with open(os.path.join(PASTA, f"{nome}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(colunas.values())
            for linha in linhas:
                w.writerow([linha[k] for k in colunas])
        print(f"{nome}: {len(linhas)} linhas")


if __name__ == "__main__":
    main()
