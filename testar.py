"""
Executa todos os testes e confere se o resultado é o esperado.

Uso:
    python testar.py

Regra: arquivos cujo nome começa com "ok_", "corrigido" ou "exemplo_aceito"
devem ser aceitos; todos os demais devem ser rejeitados (erro léxico ou
sintático).
"""

import sys
from pathlib import Path

from lexico import AnalisadorLexico
from sintatico import ErroSintatico, analisar_tokens

BASE = Path(__file__).parent
PASTAS = [BASE, BASE / "testes_sintaticos", BASE / "testes_requisitos"]
ACEITOS = ("ok_", "corrigido", "exemplo_aceito")


def analisar(caminho: Path):
    """Retorna None se o programa é aceito, ou a mensagem do primeiro erro."""
    lexico = AnalisadorLexico(caminho.read_text(encoding="utf-8-sig"))
    tokens = lexico.tokens()
    if lexico.erros:
        return str(lexico.erros[0])
    try:
        analisar_tokens(tokens)
    except ErroSintatico as e:
        return str(e)
    return None


def main():
    falhas = 0
    total = 0
    for pasta in PASTAS:
        arquivos = sorted(pasta.glob("*.txt"))
        if not arquivos:
            continue
        print(f"\n[{pasta.relative_to(BASE.parent)}]")
        for arq in arquivos:
            total += 1
            esperado_ok = arq.name.startswith(ACEITOS)
            erro = analisar(arq)
            passou = (erro is None) == esperado_ok
            falhas += not passou
            marca = "PASSOU" if passou else "FALHOU"
            resultado = "aceito" if erro is None else f"rejeitado -> {erro}"
            print(f"  {marca}  {arq.name}: {resultado}")

    print(f"\n{total - falhas}/{total} testes passaram.")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
