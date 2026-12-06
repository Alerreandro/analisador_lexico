"""
Analisador Sintático LL(1) — descendente recursivo preditivo
BCC | Compiladores — UFAPE
Dupla: José Alerreandro Abreu Costa e Yasmin da Silva Muniz

Uso:
    python sintatico.py arquivo_fonte.txt            # só verifica
    python sintatico.py arquivo_fonte.txt --arvore   # mostra a árvore sintática

Cada não terminal da BNF (seção 5 da gramática) virou um método com o
mesmo nome. A escolha da produção consulta apenas o token atual (um token
de antecipação), usando os conjuntos FIRST/FOLLOW da seção 6. Alternativas
ε só são escolhidas quando o token está em FOLLOW; caso contrário é erro,
o que dá mensagens mais precisas.
"""

import sys
import threading
from lexico import AnalisadorLexico, Token

# --------------------------------------------------------------------------
# Conjuntos da seção 6.1 (abreviações S, R, C, E, D)
# --------------------------------------------------------------------------
S = {"PROCEDIMENTO", "FUNCAO", "INICIO"}
R = {"IGUAL", "DIFERENTE", "MAIOR", "MAIOR_IGUAL", "MENOR", "MENOR_IGUAL"}
C = {"ID", "SE", "ENQUANTO", "RETORNE", "BREAK", "CONTINUE", "ESCREVA", "INICIO"}
E = {"ID", "NUM", "VERDADEIRO", "FALSO", "ABRE_PAR", "MAIS", "MENOS"}
D = {"FECHA_PAR", "VIRGULA", "PONTO_VIRGULA", "ENTAO", "FACA"}

FOLLOW = {
    "variaveis": S,
    "mais_decls": S,
    "mais_ids": {"DOIS_PONTOS"},
    "subrotinas": {"INICIO"},
    "parametros": {"FECHA_PAR"},
    "mais_params": {"FECHA_PAR"},
    "lista": {"FIM"},
    "senao_opt": {"PONTO_VIRGULA"},
    "argumentos": {"FECHA_PAR"},
    "mais_args": {"FECHA_PAR"},
    "rel_opt": D,
    "soma_cauda": R | D,
    "termo_cauda": {"MAIS", "MENOS"} | R | D,
    "sufixo": {"VEZES", "DIVIDIDO", "MAIS", "MENOS"} | R | D,
}

# Nome legível de cada tipo de token, usado nas mensagens de erro
LEGIVEL = {
    "ATRIBUICAO": "':='", "IGUAL": "'=='", "DIFERENTE": "'!='",
    "MAIOR_IGUAL": "'>='", "MENOR_IGUAL": "'<='", "MAIOR": "'>'",
    "MENOR": "'<'", "MAIS": "'+'", "MENOS": "'-'", "VEZES": "'*'",
    "DIVIDIDO": "'/'", "ABRE_PAR": "'('", "FECHA_PAR": "')'",
    "VIRGULA": "','", "PONTO_VIRGULA": "';'", "DOIS_PONTOS": "':'",
    "PONTO": "'.'", "ID": "identificador", "NUM": "número",
    "EOF": "fim do arquivo",
}


def legivel(tipo):
    return LEGIVEL.get(tipo, f"'{tipo.lower()}'")


class ErroSintatico(Exception):
    def __init__(self, token: Token, esperados):
        esp = sorted(legivel(t) for t in esperados)
        lido = legivel(token.tipo) if token.tipo == "EOF" else repr(token.lexema)
        if len(esp) == 1:
            txt = f"esperado {esp[0]}"
        else:
            txt = "esperado um de: " + ", ".join(esp)
        super().__init__(
            f"Erro sintático na linha {token.linha}, coluna {token.coluna}: "
            f"{txt}; encontrado {lido}"
        )
        self.token = token


class No:
    """Nó da árvore sintática (concreta)."""

    def __init__(self, nome, filhos=None):
        self.nome = nome
        self.filhos = filhos or []

    def imprimir(self, prefixo="", ultimo=True, raiz=True):
        linhas = []
        if raiz:
            linhas.append(self.nome)
        else:
            linhas.append(prefixo + ("└── " if ultimo else "├── ") + self.nome)
        novo = prefixo if raiz else prefixo + ("    " if ultimo else "│   ")
        for i, f in enumerate(self.filhos):
            linhas.extend(f.imprimir(novo, i == len(self.filhos) - 1, False))
        return linhas


class AnalisadorSintatico:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    # ---------------- utilidades ----------------
    @property
    def atual(self) -> Token:
        return self.tokens[self.pos]

    def ve(self, *tipos):
        return self.atual.tipo in tipos

    def consome(self, tipo) -> No:
        tok = self.atual
        if tok.tipo != tipo:
            raise ErroSintatico(tok, {tipo})
        self.pos += 1
        folha = tok.tipo if tok.tipo == tok.lexema.upper() else f"{tok.tipo} ({tok.lexema})"
        return No(folha)

    def vazio(self, nao_terminal, primeiros) -> No:
        """Alternativa ε: só aceita se o token está em FOLLOW."""
        if self.atual.tipo not in FOLLOW[nao_terminal]:
            raise ErroSintatico(self.atual, primeiros | FOLLOW[nao_terminal])
        return No("ε")

    # ---------------- 5.1 Programa e declarações ----------------
    def analisar(self) -> No:
        arvore = self.programa()
        self.consome("EOF")
        return arvore

    # <programa> ::= programa ID ; <bloco> .
    def programa(self):
        return No("<programa>", [
            self.consome("PROGRAMA"), self.consome("ID"),
            self.consome("PONTO_VIRGULA"), self.bloco(), self.consome("PONTO"),
        ])

    # <bloco> ::= <variaveis> <subrotinas> <comandos>
    def bloco(self):
        return No("<bloco>", [self.variaveis(), self.subrotinas(), self.comandos()])

    # <variaveis> ::= var <declaracao> ; <mais_decls> | ε
    def variaveis(self):
        if self.ve("VAR"):
            return No("<variaveis>", [
                self.consome("VAR"), self.declaracao(),
                self.consome("PONTO_VIRGULA"), self.mais_decls(),
            ])
        return No("<variaveis>", [self.vazio("variaveis", {"VAR"})])

    # <mais_decls> ::= <declaracao> ; <mais_decls> | ε
    def mais_decls(self):
        if self.ve("ID"):
            return No("<mais_decls>", [
                self.declaracao(), self.consome("PONTO_VIRGULA"), self.mais_decls(),
            ])
        return No("<mais_decls>", [self.vazio("mais_decls", {"ID"})])

    # <declaracao> ::= ID <mais_ids> : <tipo>
    def declaracao(self):
        return No("<declaracao>", [
            self.consome("ID"), self.mais_ids(), self.consome("DOIS_PONTOS"), self.tipo(),
        ])

    # <mais_ids> ::= , ID <mais_ids> | ε
    def mais_ids(self):
        if self.ve("VIRGULA"):
            return No("<mais_ids>", [
                self.consome("VIRGULA"), self.consome("ID"), self.mais_ids(),
            ])
        return No("<mais_ids>", [self.vazio("mais_ids", {"VIRGULA"})])

    # <tipo> ::= inteiro | booleano
    def tipo(self):
        if self.ve("INTEIRO"):
            return No("<tipo>", [self.consome("INTEIRO")])
        if self.ve("BOOLEANO"):
            return No("<tipo>", [self.consome("BOOLEANO")])
        raise ErroSintatico(self.atual, {"INTEIRO", "BOOLEANO"})

    # <subrotinas> ::= <subrotina> ; <subrotinas> | ε
    def subrotinas(self):
        if self.ve("PROCEDIMENTO", "FUNCAO"):
            return No("<subrotinas>", [
                self.subrotina(), self.consome("PONTO_VIRGULA"), self.subrotinas(),
            ])
        return No("<subrotinas>", [self.vazio("subrotinas", {"PROCEDIMENTO", "FUNCAO"})])

    # <subrotina> ::= procedimento ID ( <parametros> ) ; <bloco>
    #              | funcao ID ( <parametros> ) : <tipo> ; <bloco>
    def subrotina(self):
        if self.ve("PROCEDIMENTO"):
            return No("<subrotina>", [
                self.consome("PROCEDIMENTO"), self.consome("ID"),
                self.consome("ABRE_PAR"), self.parametros(), self.consome("FECHA_PAR"),
                self.consome("PONTO_VIRGULA"), self.bloco(),
            ])
        if self.ve("FUNCAO"):
            return No("<subrotina>", [
                self.consome("FUNCAO"), self.consome("ID"),
                self.consome("ABRE_PAR"), self.parametros(), self.consome("FECHA_PAR"),
                self.consome("DOIS_PONTOS"), self.tipo(),
                self.consome("PONTO_VIRGULA"), self.bloco(),
            ])
        raise ErroSintatico(self.atual, {"PROCEDIMENTO", "FUNCAO"})

    # <parametros> ::= <parametro> <mais_params> | ε
    def parametros(self):
        if self.ve("ID"):
            return No("<parametros>", [self.parametro(), self.mais_params()])
        return No("<parametros>", [self.vazio("parametros", {"ID"})])

    # <parametro> ::= ID : <tipo>
    def parametro(self):
        return No("<parametro>", [
            self.consome("ID"), self.consome("DOIS_PONTOS"), self.tipo(),
        ])

    # <mais_params> ::= , <parametro> <mais_params> | ε
    def mais_params(self):
        if self.ve("VIRGULA"):
            return No("<mais_params>", [
                self.consome("VIRGULA"), self.parametro(), self.mais_params(),
            ])
        return No("<mais_params>", [self.vazio("mais_params", {"VIRGULA"})])

    # ---------------- 5.2 Comandos e chamadas ----------------
    # <comandos> ::= inicio <lista> fim
    def comandos(self):
        return No("<comandos>", [
            self.consome("INICIO"), self.lista(), self.consome("FIM"),
        ])

    # <lista> ::= <comando> <lista> | ε
    def lista(self):
        if self.atual.tipo in C:
            return No("<lista>", [self.comando(), self.lista()])
        return No("<lista>", [self.vazio("lista", C)])

    # <comando> ::= ID <complemento> ; | <condicional> ; | <enquanto> ;
    #            | retorne <expressao> ; | break ; | continue ;
    #            | escreva ( <expressao> ) ; | <comandos> ;
    def comando(self):
        t = self.atual.tipo
        if t == "ID":
            filhos = [self.consome("ID"), self.complemento()]
        elif t == "SE":
            filhos = [self.condicional()]
        elif t == "ENQUANTO":
            filhos = [self.enquanto()]
        elif t == "RETORNE":
            filhos = [self.consome("RETORNE"), self.expressao()]
        elif t == "BREAK":
            filhos = [self.consome("BREAK")]
        elif t == "CONTINUE":
            filhos = [self.consome("CONTINUE")]
        elif t == "ESCREVA":
            filhos = [self.consome("ESCREVA"), self.consome("ABRE_PAR"),
                      self.expressao(), self.consome("FECHA_PAR")]
        elif t == "INICIO":
            filhos = [self.comandos()]
        else:
            raise ErroSintatico(self.atual, C)
        filhos.append(self.consome("PONTO_VIRGULA"))
        return No("<comando>", filhos)

    # <complemento> ::= := <expressao> | ( <argumentos> )
    def complemento(self):
        if self.ve("ATRIBUICAO"):
            return No("<complemento>", [self.consome("ATRIBUICAO"), self.expressao()])
        if self.ve("ABRE_PAR"):
            return No("<complemento>", [
                self.consome("ABRE_PAR"), self.argumentos(), self.consome("FECHA_PAR"),
            ])
        raise ErroSintatico(self.atual, {"ATRIBUICAO", "ABRE_PAR"})

    # <condicional> ::= se <expressao> entao <comandos> <senao_opt>
    def condicional(self):
        return No("<condicional>", [
            self.consome("SE"), self.expressao(), self.consome("ENTAO"),
            self.comandos(), self.senao_opt(),
        ])

    # <senao_opt> ::= senao <comandos> | ε
    def senao_opt(self):
        if self.ve("SENAO"):
            return No("<senao_opt>", [self.consome("SENAO"), self.comandos()])
        return No("<senao_opt>", [self.vazio("senao_opt", {"SENAO"})])

    # <enquanto> ::= enquanto <expressao> faca <comandos>
    def enquanto(self):
        return No("<enquanto>", [
            self.consome("ENQUANTO"), self.expressao(), self.consome("FACA"), self.comandos(),
        ])

    # <argumentos> ::= <expressao> <mais_args> | ε
    def argumentos(self):
        if self.atual.tipo in E:
            return No("<argumentos>", [self.expressao(), self.mais_args()])
        return No("<argumentos>", [self.vazio("argumentos", E)])

    # <mais_args> ::= , <expressao> <mais_args> | ε
    def mais_args(self):
        if self.ve("VIRGULA"):
            return No("<mais_args>", [
                self.consome("VIRGULA"), self.expressao(), self.mais_args(),
            ])
        return No("<mais_args>", [self.vazio("mais_args", {"VIRGULA"})])

    # ---------------- 5.3 Expressões ----------------
    # <expressao> ::= <soma> <rel_opt>
    def expressao(self):
        return No("<expressao>", [self.soma(), self.rel_opt()])

    # <rel_opt> ::= <relacional> <soma> | ε
    def rel_opt(self):
        if self.atual.tipo in R:
            return No("<rel_opt>", [self.relacional(), self.soma()])
        return No("<rel_opt>", [self.vazio("rel_opt", R)])

    # <relacional> ::= == | != | > | >= | < | <=
    def relacional(self):
        if self.atual.tipo in R:
            return No("<relacional>", [self.consome(self.atual.tipo)])
        raise ErroSintatico(self.atual, R)

    # <soma> ::= <termo> <soma_cauda>
    def soma(self):
        return No("<soma>", [self.termo(), self.soma_cauda()])

    # <soma_cauda> ::= + <termo> <soma_cauda> | - <termo> <soma_cauda> | ε
    def soma_cauda(self):
        if self.ve("MAIS", "MENOS"):
            return No("<soma_cauda>", [
                self.consome(self.atual.tipo), self.termo(), self.soma_cauda(),
            ])
        return No("<soma_cauda>", [self.vazio("soma_cauda", {"MAIS", "MENOS"})])

    # <termo> ::= <unario> <termo_cauda>
    def termo(self):
        return No("<termo>", [self.unario(), self.termo_cauda()])

    # <termo_cauda> ::= * <unario> <termo_cauda> | / <unario> <termo_cauda> | ε
    def termo_cauda(self):
        if self.ve("VEZES", "DIVIDIDO"):
            return No("<termo_cauda>", [
                self.consome(self.atual.tipo), self.unario(), self.termo_cauda(),
            ])
        return No("<termo_cauda>", [self.vazio("termo_cauda", {"VEZES", "DIVIDIDO"})])

    # <unario> ::= + <unario> | - <unario> | <fator>
    def unario(self):
        if self.ve("MAIS", "MENOS"):
            return No("<unario>", [self.consome(self.atual.tipo), self.unario()])
        return No("<unario>", [self.fator()])

    # <fator> ::= ID <sufixo> | NUM | verdadeiro | falso | ( <expressao> )
    def fator(self):
        t = self.atual.tipo
        if t == "ID":
            return No("<fator>", [self.consome("ID"), self.sufixo()])
        if t in ("NUM", "VERDADEIRO", "FALSO"):
            return No("<fator>", [self.consome(t)])
        if t == "ABRE_PAR":
            return No("<fator>", [
                self.consome("ABRE_PAR"), self.expressao(), self.consome("FECHA_PAR"),
            ])
        raise ErroSintatico(self.atual, E)

    # <sufixo> ::= ( <argumentos> ) | ε
    def sufixo(self):
        if self.ve("ABRE_PAR"):
            return No("<sufixo>", [
                self.consome("ABRE_PAR"), self.argumentos(), self.consome("FECHA_PAR"),
            ])
        return No("<sufixo>", [self.vazio("sufixo", {"ABRE_PAR"})])


def com_pilha_grande(funcao, *args):
    """Executa `funcao` em uma thread com pilha ampliada.

    O analisador é recursivo (uma chamada por não terminal), e o Python limita
    a recursão a ~1000 chamadas. Sem isso, programas longos (milhares de
    comandos, expressões muito extensas ou muito aninhadas) causariam
    RecursionError mesmo sendo válidos.
    """
    sys.setrecursionlimit(1_000_000)
    resultado = {}

    def alvo():
        try:
            resultado["valor"] = funcao(*args)
        except BaseException as e:  # repassa o erro para a thread principal
            resultado["erro"] = e

    anterior = threading.stack_size(64 * 1024 * 1024)  # 64 MB (aceito no Windows)
    t = threading.Thread(target=alvo)
    t.start()
    threading.stack_size(anterior)
    t.join()
    if "erro" in resultado:
        raise resultado["erro"]
    return resultado.get("valor")


def analisar_tokens(tokens: list[Token]) -> No:
    """Analisa a lista de tokens e devolve a árvore (ou lança ErroSintatico)."""
    return com_pilha_grande(lambda: AnalisadorSintatico(tokens).analisar())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print("Uso: python sintatico.py <arquivo_fonte> [--arvore]")
        sys.exit(2)

    # utf-8-sig: aceita arquivos com ou sem BOM (o Bloco de Notas do Windows grava BOM)
    with open(args[0], encoding="utf-8-sig") as f:
        fonte = f.read()

    # Fase 1: análise léxica
    lexico = AnalisadorLexico(fonte)
    tokens = lexico.tokens()
    if lexico.erros:
        print(f"{len(lexico.erros)} erro(s) léxico(s); análise sintática não realizada:")
        for e in lexico.erros:
            print(f"  {e}")
        sys.exit(1)

    # Fase 2: análise sintática
    try:
        arvore = analisar_tokens(tokens)
    except ErroSintatico as e:
        print(e)
        sys.exit(1)

    if "--arvore" in sys.argv:
        print("\n".join(com_pilha_grande(arvore.imprimir)))
        print()
    print("Programa sintaticamente correto.")


if __name__ == "__main__":
    main()
