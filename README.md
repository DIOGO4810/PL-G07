# Compilador Fortran 77 Standard

Trabalho Prático · **Processamento de Linguagens (PL)** · 2025/2026 · **Grupo 07**

Compilador educacional, escrito em Python com PLY, para um subconjunto da norma **Fortran 77 Standard**. O compilador segue a arquitetura clássica multi-fase — análise léxica, análise sintática, análise semântica, otimização e geração de código — e produz código para a máquina virtual **EWVM**.

---

## Autores

| Número  | Nome                         |
|---------|------------------------------|
| A106906 | Diogo José Ribeiro e Ribeiro |
| A107285 | Carolina Silva Martins       |
| A107329 | Filipa Cangueiro Gonçalves   |

**Nota final:** 19/20

---

## Visão Geral

O objetivo do projeto foi consolidar os conhecimentos de construção de compiladores implementando, de raiz, todas as fases de compilação de uma linguagem imperativa real:

```text
Código fonte (.f77)
      │
      ▼
Análise léxica      (PLY lex)   → fluxo de tokens
      │
      ▼
Análise sintática   (PLY yacc)  → AST
      │
      ▼
Análise semântica               → AST validada (tipos, escopos, labels)
      │
      ▼
Otimização                      → eliminação de código morto (DCE)
      │
      ▼
Geração de código               → instruções EWVM (.vm)
```

Erros de qualquer fase são reportados no terminal com o tipo de erro e a linha onde ocorrem, e a compilação é interrompida antes da geração de código.

---

## Subconjunto Suportado

- **Unidades de programa:** `PROGRAM` e `FUNCTION` (com retorno de valor); `SUBROUTINE` é reconhecida nas fases léxica/sintática/semântica, mas a geração de código correspondente não está concluída (ver [Limitações](#limitações))
- **Tipos:** `INTEGER`, `REAL` e `LOGICAL`, em variáveis escalares e arrays unidimensionais
- **Operadores:**
  - Aritméticos: `+`, `-`, `*`, `/`, `**` (potência, associativa à direita)
  - Relacionais: `.EQ.`, `.NE.`, `.LT.`, `.LE.`, `.GT.`, `.GE.`
  - Lógicos: `.AND.`, `.OR.`, `.NOT.`, com literais `.TRUE.` / `.FALSE.`
- **Controlo de fluxo:** `IF` lógico, `IF-THEN-ELSE-ENDIF`, ciclos `DO` com `CONTINUE`, `GOTO` para labels numéricos e `RETURN`
- **Entrada/saída:** `READ *` e `PRINT *`
- **Funções:** chamadas com argumentos e a função intrínseca `MOD`
- **Formato:** free-form (sem a estrutura rígida de colunas do Fortran 77 clássico), case-insensitive, comentários com `!` e strings com plicas (`'texto'`) ou aspas (`"texto"`)

---

## Arquitetura

### Análise Léxica (`src/lexer/`)

Implementada com `ply.lex`, separada em `tokens.py` (lista de tokens e palavras-chave) e `lexer.py` (regras de reconhecimento). Decisões principais:

- As palavras-chave são um caso especial dos identificadores: o valor lido é convertido para maiúsculas e comparado com a tabela `reserved`, o que torna a linguagem case-insensitive
- Tokens distintos para declarações e literais (`INTEGER_DECL` vs `INTEGER`, e analogamente `REAL_DECL`/`LOGICAL_DECL`), evitando conflitos entre a palavra-chave e valores como `42`
- As quebras de linha emitem um token `NEWLINE`, porque em Fortran terminam instruções; os labels numéricos são emitidos como `INTEGER` e distinguidos pelo parser conforme o contexto
- A ordem das regras respeita as prioridades do PLY: `**` antes de `*`, `REAL` antes de `INTEGER` e os operadores com pontos (`.EQ.`, `.AND.`, `.TRUE.`, …) antes de qualquer regra com pontos

### Análise Sintática (`src/parser/`)

Parser `ply.yacc` construído a partir da gramática em `GRAMATICA.txt`. A gramática das expressões é hierárquica, refletindo a precedência dos operadores (da maior para a menor): `NOT`/menos unário, `**`, `*`/`/`, `+`/`-`, relacionais, `.AND.` e `.OR.`. O resultado é uma AST em dicionários, que pode ser inspecionada com `--print-ast` (formatação em `src/ast_pretty.py`).

### Análise Semântica (`src/semantic/`)

Percorre a AST com tabelas de símbolos por escopo e valida, entre outros:

- Declaração prévia de variáveis, arrays, funções e subrotinas, sem redeclarações
- Compatibilidade de tipos em atribuições, operações aritméticas/lógicas e comparações
- Condições de `IF` do tipo `LOGICAL` e variável de controlo/expressões de `DO` do tipo `INTEGER`
- Índices de arrays `INTEGER`, dimensões de arrays válidas e distinção escalar/array
- Labels únicos e `GOTO` apenas para labels existentes
- Número de argumentos em chamadas a `FUNCTION`/`SUBROUTINE`

### Otimização (`src/optimizer/`)

Eliminação de código morto (DCE) por análise de vivência: atribuições a variáveis nunca lidas posteriormente são marcadas como mortas e omitidas na geração de código. Por segurança, a DCE é desativada em unidades com `GOTO` retrocedentes, onde a remoção agressiva provocava comportamentos incorretos na VM.

### Geração de Código (`src/codegen/`)

Traduz a AST validada (e otimizada) em instruções EWVM, gerindo:

- Alocação de variáveis globais e locais (`PUSHG`/`STOREG`, `PUSHL`/`STOREL`) e de arrays no heap (`ALLOCN`, `LOADN`/`STOREN`)
- Conversão automática de tipos (`ITOF`, `FTOI`, `ATOI`, `ATOF`)
- A convenção de chamadas EWVM: slot de retorno (`PUSHI 0`), argumentos empilhados da esquerda para a direita, `CALL` e limpeza da pilha com `POP`
- A conversão de indexação Fortran (base 1) para a indexação da VM (base 0), emitindo `PUSHI 1`/`SUB` nos acessos a arrays

---

## Estrutura do Projeto

```text
PL-G07/
├── src/
│   ├── main.py                    # Ponto de entrada (CLI)
│   ├── ast_pretty.py              # Impressão formatada da AST
│   ├── lexer/
│   │   ├── tokens.py              # Tokens e palavras-chave
│   │   └── lexer.py               # Regras de análise léxica (PLY lex)
│   ├── parser/
│   │   ├── GRAMATICA.txt          # Gramática da linguagem
│   │   └── parser.py              # Análise sintática (PLY yacc)
│   ├── semantic/
│   │   └── analyzer.py            # Análise semântica e tabelas de símbolos
│   ├── optimizer/
│   │   └── dead_code_elimination.py
│   └── codegen/
│       └── generator.py           # Geração de código EWVM
├── tests/
│   ├── programs/                  # Programas Fortran de exemplo (teste1–teste5)
│   ├── test_lexer.py
│   ├── test_syntactic.py
│   ├── test_semantic.py
│   ├── test_codegen.py
│   ├── test_optimizations.py
│   └── run_all_tests.sh
├── report/
│   ├── Relatorio.md
│   └── Relatorio.pdf
└── README.md
```

---

## Como Correr

**Requisitos:** Python 3 e PLY.

```bash
pip install ply
```

Validar um programa (sem gerar código):

```bash
python3 src/main.py tests/programs/teste1.f77
```

Compilar e gerar código EWVM:

```bash
python3 src/main.py tests/programs/teste2.f77 --vm-output teste2.vm
```

Inspecionar a AST durante a compilação:

```bash
python3 src/main.py tests/programs/teste1.f77 --print-ast
```

Sem `--vm-output`, o compilador apenas valida o programa. Com `--vm-output`, aplica a otimização e escreve as instruções EWVM no ficheiro indicado. Em caso de erro, as mensagens indicam a fase e a linha do problema.

---

## Exemplo

Programa `tests/programs/teste2.f77` (fatorial com ciclo `DO`):

```fortran
PROGRAM FATORIAL
INTEGER N, I, FAT
PRINT *, 'Introduza um numero inteiro positivo:'
READ *, N
FAT = 1
DO 10 I = 1, N
FAT = FAT * I
10 CONTINUE
PRINT *, 'Fatorial de ', N, ': ', FAT
END
```

Início do código EWVM gerado:

```text
START
PUSHS "Introduza um numero inteiro positivo:"
WRITES
WRITELN
READ
ATOI
STOREG 0
PUSHI 1
STOREG 2
...
```

---

## Testes

Cinco suites de testes unitários cobrem cada fase de compilação:

| Suite                  | Cobertura                                                              |
|------------------------|------------------------------------------------------------------------|
| `test_lexer.py`        | Tokenização: palavras-chave, identificadores, operadores e literais    |
| `test_syntactic.py`    | Construções válidas/inválidas, expressões e controlo de fluxo          |
| `test_semantic.py`     | Variáveis não declaradas, tipos incompatíveis e escopos                |
| `test_codegen.py`      | Instruções EWVM emitidas para cada tipo de programa                    |
| `test_optimizations.py`| Identificação e marcação de atribuições mortas (DCE)                   |

```bash
cd tests
./run_all_tests.sh
```

Os programas em `tests/programs/` servem de exemplos completos: `teste1` (Hello World), `teste2` (fatorial), `teste3` (primalidade com `MOD` e `GOTO`), `teste4` (soma de array) e `teste5` (conversão de base com `FUNCTION`).

---

## Limitações

- A geração de código para `SUBROUTINE` não está implementada; subrotinas definidas pelo utilizador não são compiladas na versão atual
- Arrays como parâmetros de funções e arrays locais declarados dentro de funções não são suportados
- Arrays multidimensionais e alocação dinâmica (`ALLOCATE`/`DEALLOCATE`) não são suportados
- Continuação de linha com `&` não é suportada pelo lexer
- Tipos `CHARACTER` e `COMPLEX` não estão incluídos; das funções intrínsecas, apenas `MOD` está implementada
- A DCE é desativada em unidades com `GOTO` retrocedentes (abordagem conservadora)

---

## Trabalho Futuro

- Concluir a geração de código para `SUBROUTINE` e o suporte a arrays em funções
- Arrays multidimensionais e tipos `CHARACTER`/`COMPLEX`
- Mais funções intrínsecas (`SQRT`, `ABS`, `SIN`, `COS`, `LOG`, `EXP`, …)
- Especificadores de formato em `READ`/`PRINT` e entrada/saída para ficheiros
- Continuação de linha com `&`
- Análise de fluxo de controlo para aplicar DCE seletivamente mesmo com ciclos, deteção de variáveis usadas antes de inicialização e de código inalcançável

---

## Relatório

O relatório completo do projeto, com as decisões de implementação de cada fase, está em [`report/Relatorio.pdf`](report/Relatorio.pdf) (fonte em [`report/Relatorio.md`](report/Relatorio.md)).
