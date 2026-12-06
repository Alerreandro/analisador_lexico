"""
Analisador Léxico — Gramática LL(1) de uma linguagem simplificada
BCC | Compiladores — UFAPE
Dupla: José Alerreandro Abreu Costa e Yasmin da Silva Muniz

Uso:
    python lexico.py arquivo_fonte.txt

Regras léxicas implementadas (seções 5.4 e 5.5 da gramática):
  * ID  = [A-Za-z][A-Za-z0-9_]*   (diferencia maiúsculas de minúsculas)
  * NUM = [0-9]+                   (sem sinal; o sinal é tratado por <unario>)
  * Palavras reservadas (minúsculas) têm prioridade sobre ID quando o
    lexema completo coincide com uma delas.
  * Maior casamento: := == != >= <= são tokens únicos.
  * Comentários entre { e }, não aninhados, descartados.
  * Espaços, tabulações e quebras de linha são ignorados.
  * Comentário sem } ou caractere fora dos padrões válidos -> erro léxico.
"""

import sys
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Tabela de palavras reservadas: lexema -> tipo do token
# --------------------------------------------------------------------------
PALAVRAS_RESERVADAS = {
    "programa": "PROGRAMA",
    "var": "VAR",
    "inteiro": "INTEIRO",
    "booleano": "BOOLEANO",
    "procedimento": "PROCEDIMENTO",
    "funcao": "FUNCAO",
    "inicio": "INICIO",
    "fim": "FIM",
    "se": "SE",
    "entao": "ENTAO",
    "senao": "SENAO",
    "enquanto": "ENQUANTO",
    "faca": "FACA",
    "retorne": "RETORNE",
    "break": "BREAK",
    "continue": "CONTINUE",
    "escreva": "ESCREVA",
    "verdadeiro": "VERDADEIRO",
    "falso": "FALSO",
}

# Símbolos de dois caracteres (testados antes dos de um caractere:
# maior casamento).
SIMBOLOS_DUPLOS = {
    ":=": "ATRIBUICAO",
    "==": "IGUAL",
    "!=": "DIFERENTE",
    ">=": "MAIOR_IGUAL",
    "<=": "MENOR_IGUAL",
}

SIMBOLOS_SIMPLES = {
    ">": "MAIOR",
    "<": "MENOR",
    "+": "MAIS",
    "-": "MENOS",
    "*": "VEZES",
    "/": "DIVIDIDO",
    "(": "ABRE_PAR",
    ")": "FECHA_PAR",
    ",": "VIRGULA",
    ";": "PONTO_VIRGULA",
    ":": "DOIS_PONTOS",
    ".": "PONTO",
}

ESPACOS = " \t\r\n"


@dataclass
class Token:
    tipo: str
    lexema: str
    linha: int
    coluna: int

    def __str__(self):
        return f"{self.linha:>4}:{self.coluna:<4} {self.tipo:<15} {self.lexema!r}"


class ErroLexico(Exception):
    def __init__(self, mensagem, linha, coluna):
        super().__init__(f"Erro léxico na linha {linha}, coluna {coluna}: {mensagem}")
        self.linha = linha
        self.coluna = coluna


def eh_letra(c):
    return ("a" <= c <= "z") or ("A" <= c <= "Z")


def eh_digito(c):
    return "0" <= c <= "9"


class AnalisadorLexico:
    def __init__(self, fonte: str):
        self.fonte = fonte
        self.pos = 0
        self.linha = 1
        self.coluna = 1
        self.erros: list[ErroLexico] = []

    # ---------------- utilidades de leitura ----------------
    def _atual(self):
        return self.fonte[self.pos] if self.pos < len(self.fonte) else ""

    def _proximo(self):
        p = self.pos + 1
        return self.fonte[p] if p < len(self.fonte) else ""

    def _avancar(self):
        c = self._atual()
        self.pos += 1
        if c == "\n":
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1
        return c

    # ---------------- espaços e comentários ----------------
    def _ignorar_espacos_e_comentarios(self):
        while True:
            c = self._atual()
            if c and c in ESPACOS:
                self._avancar()
            elif c == "{":
                lin, col = self.linha, self.coluna
                self._avancar()
                while self._atual() and self._atual() != "}":
                    self._avancar()
                if not self._atual():
                    raise ErroLexico("comentário iniciado com '{' não foi fechado com '}'", lin, col)
                self._avancar()  # consome '}'
            elif c == "}":
                raise ErroLexico("'}' sem '{' correspondente", self.linha, self.coluna)
            else:
                return

    # ---------------- reconhecimento de um token ----------------
    def proximo_token(self) -> Token:
        self._ignorar_espacos_e_comentarios()
        lin, col = self.linha, self.coluna
        c = self._atual()

        if c == "":
            return Token("EOF", "", lin, col)

        # ID ou palavra reservada
        if eh_letra(c):
            inicio = self.pos
            while eh_letra(self._atual()) or eh_digito(self._atual()) or self._atual() == "_":
                self._avancar()
            lexema = self.fonte[inicio:self.pos]
            return Token(PALAVRAS_RESERVADAS.get(lexema, "ID"), lexema, lin, col)

        # NUM
        if eh_digito(c):
            inicio = self.pos
            while eh_digito(self._atual()):
                self._avancar()
            return Token("NUM", self.fonte[inicio:self.pos], lin, col)

        # Símbolos de dois caracteres (maior casamento)
        par = c + self._proximo()
        if par in SIMBOLOS_DUPLOS:
            self._avancar()
            self._avancar()
            return Token(SIMBOLOS_DUPLOS[par], par, lin, col)

        # Símbolos de um caractere
        if c in SIMBOLOS_SIMPLES:
            self._avancar()
            return Token(SIMBOLOS_SIMPLES[c], c, lin, col)

        # Caractere inválido (inclui '!' e '=' isolados, '_' inicial etc.)
        self._avancar()
        if c == "!":
            raise ErroLexico("'!' isolado; o único operador válido é '!='", lin, col)
        if c == "=":
            raise ErroLexico("'=' isolado; use ':=' (atribuição) ou '==' (comparação)", lin, col)
        raise ErroLexico(f"caractere inválido {c!r}", lin, col)

    # ---------------- análise completa ----------------
    def tokens(self) -> list[Token]:
        """Retorna todos os tokens. Em caso de erro, registra-o, descarta o
        caractere problemático e continua (recuperação em modo pânico),
        para que todos os erros léxicos do arquivo sejam reportados."""
        lista = []
        while True:
            try:
                tok = self.proximo_token()
            except ErroLexico as e:
                self.erros.append(e)
                if "não foi fechado" in str(e):
                    lista.append(Token("EOF", "", self.linha, self.coluna))
                    return lista
                continue
            lista.append(tok)
            if tok.tipo == "EOF":
                return lista


def main():
    if len(sys.argv) != 2:
        print("Uso: python lexico.py <arquivo_fonte>")
        sys.exit(2)

    # utf-8-sig: aceita arquivos com ou sem BOM (o Bloco de Notas do Windows grava BOM)
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        fonte = f.read()

    lexico = AnalisadorLexico(fonte)
    tokens = lexico.tokens()

    print(f"{'LIN':>4}:{'COL':<4} {'TOKEN':<15} LEXEMA")
    print("-" * 40)
    for t in tokens:
        print(t)

    if lexico.erros:
        print(f"\n{len(lexico.erros)} erro(s) léxico(s):")
        for e in lexico.erros:
            print(f"  {e}")
        sys.exit(1)
    print(f"\nAnálise léxica concluída sem erros ({len(tokens) - 1} tokens).")


if __name__ == "__main__":
    main()
