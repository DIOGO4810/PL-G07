# Análise Léxica

## Objetivo
A análise léxica é a primeira etapa do compilador. O seu objetivo é converter o código
fonte Fortran 77 numa sequência de tokens que serão posteriormente processados pelo
analisador sintático.

## Decisões de Implementação

### Formato suportado
Foi decidido suportar o formato free-form em vez do formato de colunas fixas do
Fortran 77 clássico. Esta decisão foi tomada porque os exemplos fornecidos no enunciado
não respeitam a estrutura rígida de colunas fixas, tornando o free-form a escolha mais
adequada. O lexer suporta free-form básico, sem continuação de linha com `&`.

### Case-insensitive
O Fortran 77 é uma linguagem case-insensitive, ou seja, `INTEGER`, `integer` e `Integer`
são equivalentes. Para suportar isto, todos os identificadores são convertidos para
maiúsculas antes de serem comparados com a tabela de palavras-chave:
```python
t.type = reserved.get(t.value.upper(), 'ID')
```

### Separação entre palavras-chave e identificadores
As palavras-chave são tratadas como um caso especial dos identificadores. O lexer possui
uma regra geral para identificadores que, antes de emitir o token, verifica se o valor
lido existe na tabela de palavras-chave `reserved`. Se existir, o tipo do token é
alterado para a palavra-chave correspondente.

### Distinção entre tipos declarados e literais
Para evitar conflitos entre a palavra-chave `INTEGER` (usada em declarações de variáveis)
e valores inteiros literais como `42`, foram usados nomes distintos para cada token:
- `INTEGER_DECL` — para a palavra-chave `INTEGER` em declarações de tipo
- `INTEGER` — para valores numéricos inteiros

O mesmo critério foi aplicado a `REAL_DECL` e `LOGICAL_DECL`.

### Prioridade das regras
O PLY determina a prioridade das regras da seguinte forma: funções têm prioridade sobre
strings, e entre funções ganha a que aparecer primeiro no ficheiro. Isto levou a duas
decisões importantes:

- `POWER` (`**`) é definido antes de `TIMES` (`*`), para evitar que `**` seja lido
como dois tokens `*`
- `REAL` é definido antes de `INTEGER`, para evitar que `3.14` seja lido como `3`
seguido de `.14`
- Os operadores com pontos (`.EQ.`, `.AND.`, `.TRUE.`, etc.) são definidos antes de
qualquer outra regra que contenha pontos

### Newlines como tokens
Ao contrário de muitas linguagens, em Fortran 77 a quebra de linha termina uma instrução.
Por isso o lexer emite um token `NEWLINE` em vez de ignorar as quebras de linha, permitindo
que o parser identifique onde cada instrução termina.

### Labels numéricos
Os labels numéricos usados nos ciclos `DO` e no `CONTINUE` (por exemplo, `10 CONTINUE`)
são emitidos pelo lexer como tokens `INTEGER`. A distinção entre um label e um valor
numérico é feita pelo parser com base no contexto.

### Comentários
Os comentários em free-form começam com `!` e estendem-se até ao fim da linha. O lexer
ignora-os completamente, não emitindo nenhum token.

### Strings
O lexer suporta strings delimitadas tanto por plicas (`'texto'`) como por aspas duplas
(`"texto"`), removendo os delimitadores do valor do token.

## Tokens Reconhecidos

### Palavras-chave
`PROGRAM`, `END`, `IF`, `THEN`, `ELSE`, `ENDIF`, `DO`, `CONTINUE`, `GOTO`, `PRINT`,
`READ`, `RETURN`, `FUNCTION`, `SUBROUTINE`, `MOD`

### Declarações de tipo
`INTEGER_DECL`, `REAL_DECL`, `LOGICAL_DECL`

### Literais
`INTEGER`, `REAL`, `STRING`, `TRUE`, `FALSE`

### Operadores aritméticos
`PLUS` (`+`), `MINUS` (`-`), `TIMES` (`*`), `DIVIDE` (`/`), `POWER` (`**`)

### Operadores relacionais
`EQ` (`.EQ.`), `NE` (`.NE.`), `LT` (`.LT.`), `LE` (`.LE.`), `GT` (`.GT.`), `GE` (`.GE.`)

### Operadores lógicos
`AND` (`.AND.`), `OR` (`.OR.`), `NOT` (`.NOT.`)

### Símbolos
`EQUALS` (`=`), `LPAREN` (`(`), `RPAREN` (`)`), `COMMA` (`,`)

### Estrutura
`NEWLINE`, `ID`

## Ferramentas utilizadas
A análise léxica foi implementada em Python usando a ferramenta `ply.lex`, conforme
indicado no enunciado. O módulo está organizado em dois ficheiros:

- `tokens.py` — contém a lista de tokens e o dicionário de palavras-chave
- `lexer.py` — contém as regras do PLY e a construção do lexer

## Testes
Foram criados testes para todos os exemplos do enunciado, bem como testes para casos
limite, nomeadamente:
- Código em minúsculas e maiúsculas
- Strings com plicas e aspas duplas
- Números reais sem dígitos após o ponto decimal (`3.`)
- Identificadores que começam com nomes de palavras-chave (`DOING`, `ENDIF2`)
- Operadores relacionais sem espaços (`A.EQ.B`)
- Comentários a meio do programa
- Linhas vazias e múltiplos newlines
- Potência (`**`) vs multiplicação (`*`)

Todos os testes foram executados com sucesso.