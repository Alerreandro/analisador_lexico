# Analisador Léxico e Sintático — Linguagem Simplificada LL(1)

**BCC | Compiladores — UFAPE**
Dupla: **José Alerreandro Abreu Costa** e **Yasmin da Silva Muniz**


Este projeto implementa as duas primeiras fases de um compilador para a linguagem
simplificada definida no documento *Gramática LL1 de uma linguagem simplificada*
(arquivo `Gram-ticaLL1.pdf`), produzido pela dupla:

1. **Análise léxica** (`lexico.py`): lê o código-fonte e o transforma em uma sequência
   de **tokens** (palavras reservadas, identificadores, números, operadores e
   delimitadores), descartando espaços e comentários.
2. **Análise sintática** (`sintatico.py`): verifica se a sequência de tokens segue as
   regras da gramática, usando um **analisador descendente recursivo preditivo LL(1)**.
   Cada decisão consulta apenas o próximo token.

A análise semântica (tipos, escopos, uso correto de `retorne`, `break` e `continue`)
**não** faz parte deste projeto.

## Itens exigidos na atividade

O analisador sintático reconhece todos os 11 itens pedidos. A tabela mostra a regra da
gramática responsável por cada um e os testes que comprovam isso, na pasta
`testes_requisitos/`. Cada item tem um programa válido (`ok_`) e um inválido (`erro_`).

| # | Item | Regra(s) da gramática | Método(s) em `sintatico.py` | Testes |
|---|---|---|---|---|
| 1 | Declaração de variáveis `inteiro` e `booleano` | `<variaveis>`, `<declaracao>`, `<mais_ids>`, `<tipo>` | `variaveis`, `declaracao`, `mais_ids`, `tipo` | `ok_01` / `erro_01` |
| 2 | Procedimentos e funções, sem e com parâmetros | `<subrotina>`, `<parametros>`, `<parametro>`, `<mais_params>` | `subrotina`, `parametros`, `parametro` | `ok_02` / `erro_02` |
| 3 | Atribuição | `<comando> ::= ID <complemento> ;` com `<complemento> ::= := <expressao>` | `comando`, `complemento` | `ok_03` / `erro_03` |
| 4 | Chamada de procedimentos e funções | Comando: `<complemento> ::= ( <argumentos> )`; expressão: `<fator> ::= ID <sufixo>` | `complemento`, `sufixo`, `argumentos` | `ok_04` / `erro_04` |
| 5 | Desvio condicional (`se`/`senao`) | `<condicional>`, `<senao_opt>` | `condicional`, `senao_opt` | `ok_05` / `erro_05` |
| 6 | Laço (`enquanto`) | `<enquanto>` | `enquanto` | `ok_06` / `erro_06` |
| 7 | Retorno de valor | `<comando> ::= retorne <expressao> ;` | `comando` | `ok_07` / `erro_07` |
| 8 | `break` e `continue` | `<comando> ::= break ;` e `continue ;` | `comando` | `ok_08` / `erro_08` |
| 9 | Impressão de constante e variável | `<comando> ::= escreva ( <expressao> ) ;` | `comando` | `ok_09` / `erro_09` |
| 10 | Expressões aritméticas `+ - * /` | `<soma>`, `<soma_cauda>`, `<termo>`, `<termo_cauda>`, `<unario>`, `<fator>` | `soma`, `soma_cauda`, `termo`, `termo_cauda`, `unario`, `fator` | `ok_10` / `erro_10` |
| 11 | Expressões booleanas `== != > >= < <=` | `<expressao>`, `<rel_opt>`, `<relacional>` | `expressao`, `rel_opt`, `relacional` | `ok_11` / `erro_11` |

## A linguagem

Um programa tem um cabeçalho, declarações de variáveis opcionais, procedimentos e
funções opcionais e um bloco principal `inicio ... fim.`:

```
programa Exemplo;
var x, y: inteiro;
    ok: booleano;
{ comentário entre chaves }
funcao soma(a: inteiro, b: inteiro): inteiro;
inicio
  retorne a + b;
fim;
inicio
  x := soma(2, 3) * 2;
  ok := x >= 10;
  enquanto ok faca
  inicio
    x := x - 1;
    se x == 5 entao inicio break; fim
    senao inicio escreva(x); fim;
  fim;
fim.
```

Principais características:

- **Tipos:** `inteiro` e `booleano`.
- **Comandos:** atribuição (`:=`), chamada de procedimento, `se/entao/senao`,
  `enquanto/faca`, `retorne`, `break`, `continue`, `escreva(...)` e blocos
  `inicio ... fim`. Todo comando termina com `;`.
- **Corpos obrigatoriamente em bloco:** depois de `entao`, `senao` e `faca` deve vir
  `inicio ... fim`. Por isso não existe o problema do *senao pendente*.
- **Expressões**, da maior para a menor precedência: parênteses e chamadas, `+`/`-`
  unários, `*` e `/`, `+` e `-` binários, comparações (`== != > >= < <=`). Só é aceita
  uma comparação por nível, então `a < b < c` é rejeitado.
- **Comentários:** `{ ... }`, não aninhados.
- **Identificadores:** `[A-Za-z][A-Za-z0-9_]*`. **Números:** `[0-9]+`.
  Maiúsculas e minúsculas são diferentes.

### Palavras reservadas

`programa var inteiro booleano procedimento funcao inicio fim se entao senao enquanto
faca retorne break continue escreva verdadeiro falso`

## Requisitos

- **Python 3.9 ou superior.** Não há dependências externas.

Para verificar a versão instalada:

```
python --version
```

## Como executar

Todos os comandos abaixo devem ser executados **dentro da pasta `analisador_lexico`**.

### Apenas análise léxica

Mostra a tabela de tokens (linha, coluna, tipo e lexema) e os erros léxicos:

```
python lexico.py exemplo_aceito.txt
```

Saída (trecho):

```
 LIN:COL  TOKEN           LEXEMA
----------------------------------------
   1:1    PROGRAMA        'programa'
   1:10   ID              'Modelo'
   1:16   PONTO_VIRGULA   ';'
   ...
Análise léxica concluída sem erros (162 tokens).
```

### Análise léxica + sintática

```
python sintatico.py exemplo_aceito.txt
```

Saída:

```
Programa sintaticamente correto.
```

Para ver também a **árvore sintática**, acrescente `--arvore`:

```
python sintatico.py exemplo_aceito.txt --arvore
```

Se houver erro léxico, ele é mostrado e a análise sintática não é feita. Se houver erro
sintático, a análise para no primeiro erro e indica a posição e o que era esperado:

```
python sintatico.py testes_sintaticos/erro3_entao_sem_inicio.txt
Erro sintático na linha 5, coluna 18: esperado 'inicio'; encontrado 'x'
```

O programa termina com **código de saída 0** quando não há erros e **1** quando há.

> **Windows:** se os acentos aparecerem trocados no terminal, execute antes
> `$env:PYTHONIOENCODING='utf-8'` no PowerShell ou `chcp 65001` no Prompt de Comando.

## Estrutura dos arquivos

| Arquivo | Conteúdo |
|---|---|
| `lexico.py` | Analisador léxico (classe `AnalisadorLexico`) |
| `sintatico.py` | Analisador sintático LL(1) (classe `AnalisadorSintatico`) |
| `exemplo_aceito.txt` | Programa válido da seção 2 da gramática |
| `exemplo_erros_lexicos.txt` | Programa com 5 erros léxicos |
| `testes_sintaticos/` | Programas para testar o analisador sintático (veja abaixo) |
| `testes_requisitos/` | Um programa válido e um inválido para cada um dos 11 itens da atividade |
| `testar.py` | Executa todos os testes e confere os resultados |

### Testes sintáticos

| Arquivo | Resultado esperado |
|---|---|
| `corrigido.txt` | Correto |
| `erro1_nome_programa.txt` | `Modelo-Errado` não é um identificador (esperado `;`) |
| `erro2_falta_ponto_virgula.txt` | Falta `;` depois de `x := 1` |
| `erro3_entao_sem_inicio.txt` | Depois de `entao` é obrigatório `inicio` |
| `erro4_comparacao_encadeada.txt` | `a < b < c` não é permitido |
| `erro5_falta_ponto_final.txt` | Falta o `.` depois do `fim` do programa |
| `erro6_funcao_sem_tipo.txt` | Função sem o tipo de retorno |

Os testes 1, 2 e 3 são o *Exemplo de programa não aceito* da seção 3 da gramática,
corrigindo um erro por vez.

### Rodar todos os testes automaticamente

```
python testar.py
```

O script `testar.py` analisa todos os `.txt` desta pasta, de `testes_sintaticos/` e de
`testes_requisitos/`. Ele confere se cada programa teve o resultado esperado: arquivos
que começam com `ok_`, `corrigido` ou `exemplo_aceito` devem ser aceitos, e os demais
devem ser rejeitados. No fim, mostra quantos passaram (atualmente **31/31**).

## Como o código funciona

### Analisador léxico (`lexico.py`)

- Lê o fonte caractere a caractere, controlando linha e coluna.
- Um lexema que começa com letra é lido como identificador e, se coincidir com uma
  palavra reservada, recebe o tipo dela.
- Usa **maior casamento**: `:=`, `==`, `!=`, `>=` e `<=` são testados antes dos
  símbolos de um caractere.
- Comentários `{ ... }` e espaços em branco são descartados.
- **Erros léxicos:** caractere inválido, `!` ou `=` isolados, `}` sem `{` e
  comentário não fechado. Depois de um erro, o caractere é descartado e a análise
  continua, para que todos os erros sejam mostrados de uma vez.
- `12abc` é lido como `NUM(12)` seguido de `ID(abc)`. Quem rejeita esse caso é o
  analisador sintático.

### Analisador sintático (`sintatico.py`)

- Cada não terminal da BNF virou um método com o mesmo nome (`programa`, `bloco`,
  `comando`, `expressao`, `soma_cauda` etc.). O comentário acima de cada método mostra
  a produção correspondente.
- A produção é escolhida pelo **token atual**, comparando-o com os conjuntos FIRST e
  FOLLOW da seção 6 da gramática (`S`, `R`, `C`, `E`, `D` e o dicionário `FOLLOW`).
- Uma alternativa ε só é aceita quando o token atual pertence ao FOLLOW do não
  terminal. Caso contrário, o erro informa todos os tokens que eram esperados.
- Cada método devolve um nó (`No`) e o conjunto forma a árvore sintática concreta,
  mostrada com `--arvore`.
- Não há recuperação de erros sintáticos: a análise para no primeiro erro.
