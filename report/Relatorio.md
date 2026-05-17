# Compilador Fortran 77 Standard 
# Grupo 7:
 - Diogo José Ribeiro e Ribeiro A106906
 - Carolina Silva Martins A107285
 - Filipa Cangueiro Gonçalves A107329

## 1. Introdução

### 1.1 Contexto e Objetivos

Este projeto implementa um compilador educacional para um subconjunto da norma Fortran 77 Standard, com o objetivo de consolidar os conhecimentos de análise léxica, sintática, semântica e geração de código máquina.

### 1.2 Escopo do Projeto

O compilador implementado suporta um conjunto amplo de funcionalidades do Fortran 77. As estruturas de programa incluem PROGRAM para o programa principal e FUNCTION para definir funções que retornam valores. O suporte a SUBROUTINE está parcialmente implementado ao nível léxico e sintático, mas a geração de código correspondente não está concluída. Os tipos de dados suportados incluem INTEGER para números inteiros, REAL para números em ponto flutuante e LOGICAL para valores booleanos. O compilador suporta tanto variáveis escalares simples quanto arrays unidimensionais, permitindo que programas mantenham coleções de dados. Os operadores incluem operadores aritméticos para cálculos matemáticos, operadores relacionais para comparações e operadores lógicos para operações booleanas. As estruturas de controlo incluem IF-THEN-ELSE para execução condicional de código, DO loops para repetição de blocos de código um número específico de vezes, e GOTO para saltos incondicionais a rótulos. O compilador suporta entrada e saída através de instruções READ para ler dados do utilizador e PRINT para escrever dados. As chamadas de função com argumentos são suportadas, permitindo modularização do código. O compilador também implementa a função intrínseca MOD que calcula o resto da divisão.

### 1.3 Arquitetura Geral

O compilador segue uma arquitetura modular que implementa o paradigma clássico de compilação multi-fase. A primeira fase é a análise léxica, também designada lexer, que tem como objetivo converter o código fonte num fluxo de tokens reconhecíveis pela ferramenta. A segunda fase é a análise sintática, realizada pelo parser, que processa os tokens e constrói uma árvore sintática abstrata representando a estrutura do programa. A terceira fase é a análise semântica, que valida aspetos do programa que vão além da sintaxe, garantindo consistência de tipos e corretude semântica. Finalmente, a quarta fase é a geração de código, que traduz a representação semântica validada em instruções para execução numa máquina virtual.

---

## 2. Análise Léxica

### 2.1 Decisões de Implementação

#### Formato Suportado

Foi decidido suportar o formato free-form em vez do formato de colunas fixas do Fortran 77 clássico. Esta decisão foi tomada porque os exemplos fornecidos no enunciado não respeitam a estrutura rígida de colunas fixas (no Fortran 77 clássico, as colunas 1-5 são para labels, coluna 6 é para indicador de continuação, e colunas 7-72 contêm o código), tornando o free-form a escolha mais adequada.

O lexer suporta free-form básico, sem continuação de linha com `&`.

#### Case-Insensitive

O Fortran 77 é uma linguagem case-insensitive, ou seja, `INTEGER`, `integer` e `Integer` são equivalentes. Para suportar isto, todos os identificadores são convertidos para maiúsculas antes de serem comparados com a tabela de palavras-chave:

```python
t.type = reserved.get(t.value.upper(), 'ID')
```

#### Separação entre Palavras-chave e Identificadores

As palavras-chave são tratadas como um caso especial dos identificadores. O lexer possui uma regra geral para identificadores que, antes de emitir o token, verifica se o valor lido existe na tabela de palavras-chave `reserved`. Se existir, o tipo do token é alterado para a palavra-chave correspondente.

#### Distinção entre Tipos Declarados e Literais

Para evitar conflitos entre a palavra-chave `INTEGER` (usada em declarações de variáveis) e valores inteiros literais como `42`, foram usados nomes distintos para cada token:

- `INTEGER_DECL` — para a palavra-chave `INTEGER` em declarações de tipo
- `INTEGER` — para valores numéricos inteiros

O mesmo critério foi aplicado a `REAL_DECL` e `LOGICAL_DECL`.

#### Prioridade das Regras

O PLY determina a prioridade das regras da seguinte forma: funções têm prioridade sobre strings, e entre funções ganha a que aparecer primeiro no ficheiro. Isto levou a várias decisões importantes:

- `POWER` (`**`) é definido antes do literal `*`, para evitar que `**` seja lido como dois tokens `*`
- `REAL` é definido antes de `INTEGER`, para evitar que `3.14` seja lido como `3` seguido de `.14`
- Os operadores com pontos (`.EQ.`, `.AND.`, `.TRUE.`, etc.) são definidos antes de qualquer outra regra que contenha pontos

#### Newlines como Tokens

Ao contrário de muitas linguagens, em Fortran 77 a quebra de linha termina uma instrução. Por isso o lexer emite um token `NEWLINE` em vez de ignorar as quebras de linha, permitindo que o parser identifique onde cada instrução termina.

#### Labels Numéricos

Os labels numéricos usados nos ciclos `DO` e no `CONTINUE` (por exemplo, `10 CONTINUE`) são emitidos pelo lexer como tokens `INTEGER`. A distinção entre um label e um valor numérico é feita pelo parser com base no contexto.

#### Comentários

Os comentários em free-form começam com `!` e estendem-se até ao fim da linha. O lexer ignora-os completamente, não emitindo nenhum token.

#### Strings

O lexer suporta strings delimitadas tanto por plicas (`'texto'`) como por aspas duplas (`"texto"`), removendo os delimitadores do valor do token.

### 2.2 Tokens Reconhecidos

O lexer reconhece diversos tipos de tokens agrupados em categorias semânticas. As palavras-chave da linguagem incluem PROGRAM, END, IF, THEN, ELSE, ENDIF, DO, CONTINUE, GOTO, PRINT, READ, RETURN, FUNCTION, SUBROUTINE, CALL e MOD. Para declarações de tipo, o lexer emite tokens distintos como INTEGER_DECL, REAL_DECL e LOGICAL_DECL, diferenciando-os dos literais INTEGER, REAL, STRING, TRUE e FALSE. Os operadores aritméticos são reconhecidos como tokens individuais para adição, subtração, multiplicação e divisão, enquanto a exponenciação é representada por um token especial POWER para o operador `**`. Os operadores relacionais incluem EQ para igualdade, NE para desigualdade, LT para menor que, LE para menor ou igual, GT para maior que, e GE para maior ou igual, todos representados na notação Fortran com pontos. Os operadores lógicos AND, OR e NOT também são reconhecidos com esta notação. Para além destes, o lexer emite tokens para símbolos sintáticos como igualdade, parênteses e vírgula, bem como tokens estruturais para representar quebras de linha (NEWLINE) e identificadores (ID).

### 2.3 Implementação

A análise léxica foi implementada através da ferramenta de análise léxica padrão conforme indicado no enunciado. O módulo está organizado em dois ficheiros:

- `tokens.py` — contém a lista de tokens e o dicionário de palavras-chave
- `lexer.py` — contém as regras de reconhecimento e a construção do lexer

---

## 3. Análise Sintática

### 3.1 Estrutura e Evolução da Gramática

A gramática de uma linguagem de programação descreve as regras sintáticas que determinam como as sequências de tokens podem ser combinadas para formar construções válidas. Para o Fortran 77, a gramática foi estruturada de forma hierárquica, começando pelos conceitos mais abstratos e evoluindo para construções cada vez mais específicas.

Um programa Fortran consiste numa sequência de unidades de código. Cada unidade pode ser um programa principal (PROGRAM), uma função (FUNCTION) ou uma subroutina (SUBROUTINE). As unidades contêm blocos de instruções que incluem declarações de variáveis, atribuições, controlo de fluxo (IF, DO, GOTO), entrada e saída (READ, PRINT), e chamadas a funções.

A gramática das expressões é estruturada através de uma hierarquia de precedência que reflete a prioridade matemática dos operadores. A precedência, de menor para maior, é: OR, AND, operadores relacionais (LT, LE, GT, GE, EQ, NE), adição/subtração, multiplicação/divisão, potência, operadores unários (NOT, sinal negativo). Esta estrutura garante que expressões complexas como `A + B * C .AND. D .OR. E` são processadas na ordem correcta: primeiro multiplicação, depois adição, depois comparações lógicas. A potência tem associatividade à direita, o que significa que 2**3**2 é interpretado como 2**(3**2).


### 3.2 Tratamento de Erros Sintáticos

O parser foi configurado para reportar erros sintáticos com indicação precisa da localização, facilitando a depuração de programas Fortran malformados. O mecanismo de tratamento de erros utiliza uma função de tratamento de erro associada ao parser que é invocada quando uma sequência de tokens não pode ser reduzida de acordo com as produções da gramática.

Quando o parser encontra um erro sintático, isto é, quando os tokens em entrada não correspondem a nenhuma regra gramatical válida, a função `p_error` é chamada. Esta função verifica se há um token disponível no ponto do erro. Se houver, a mensagem de erro inclui o número da linha onde o erro foi detectado e o valor do token problemático, permitindo ao utilizador localizar exactamente onde na linha o problema ocorre. Se o parser chegar ao fim do ficheiro de forma inesperada, sem conseguir completar a análise, uma mensagem indicando "Erro sintático no fim do ficheiro" é reportada, o que geralmente indica que faltam instruções de fecho como ENDIF ou END.

O sistema de reporte de erros coleciona os erros sintáticos numa lista chamada `parser_errors` e mantém-os separados dos erros semânticos que são coleccionados em `parser.semantic_errors`. Isto permite ao compilador reportar tanto erros sintáticos (violações da estrutura gramacal) como erros semânticos (violações de regras semânticas) numa única execução. O utilizador recebe assim uma visão completa de todos os problemas encontrados no programa, facilitando a correcção de múltiplos erros de forma mais eficiente.

A função `parse_code` que envolve o parser coleciona ambas as listas de erros e retorna-as juntamente com a árvore sintática abstracta, permitindo que o programa que invoca o parser aceda aos erros e os apresente ao utilizador. Exemplos de erros sintáticos incluem parênteses não balanceados, palavras-chave fora de contexto, operadores em sequências inválidas, ou terminações de blocos em falta.

### 3.3 Estrutura da Árvore Sintática Abstracta

O resultado da análise sintática é uma árvore sintática abstracta (AST) que representa a estrutura hierárquica do programa Fortran. A AST é construída durante o parsing através da função auxiliar `node`, que padroniza a criação de nós. Cada nó é um dicionário Python com dois campos obrigatórios: `type` (tipo do nó, como `"program_unit"`, `"assignment"`, `"binary_op"`) e `line` (número da linha do código fonte). Campos adicionais específicos do tipo de nó são passados como argumentos nomeados.

A estrutura é hierárquica: no topo está o nó `"program"` contendo unidades (programas principais, funções e subroutinas); cada unidade contém uma lista de instruções (declarações, atribuições, controlo de fluxo); as instruções contêm expressões; as expressões contêm operações e literais. Por exemplo, um nó de atribuição é criado assim:

```python
node("assignment", p.lineno(2), target=target, value=value)
```

E uma operação binária como adição:

```python
node("binary_op", p.lineno(2), op="ADD", left=p[1], right=p[3])
```

Literais como números são nós folha com o seu valor armazenado. Esta estrutura é facilmente percorrida pelas fases subsequentes de compilação para análise semântica e geração de código.

---

## 4. Análise Semântica

### 4.1 Estrutura da Análise Semântica

A análise semântica valida aspetos do programa que vão muito além da sintaxe formal, garantindo que o programa é semanticamente correto. Enquanto o analisador sintático verifica se o programa respeita as regras de estrutura da linguagem, a análise semântica verifica se o programa faz sentido do ponto de vista da execução. Isto significa validar que as variáveis são declaradas antes de serem utilizadas, que os tipos de dados são usados de forma consistente, que as chamadas de função têm o número e tipo correto de argumentos, e que construções lógicas como loops e condicionais são bem formadas.

A análise semântica é implementada através de uma classe denominada `SemanticAnalyzer` que organiza o seu funcionamento em torno de dois componentes principais. O primeiro componente é a tabela de símbolos, que é uma estrutura de dados responsável por manter informações sobre todas as variáveis, funções e subroutinas que foram declaradas no programa. O segundo componente é o próprio analisador, que utiliza a tabela de símbolos para validar cada construção do programa contra as regras semânticas.

A tabela de símbolos é implementada como uma pilha de escopos. Cada escopo corresponde a um nível de aninhamento no programa, o escopo global no topo do programa, e escopos locais dentro de funções e subroutinas. Esta implementação permite que o compilador mantenha informações sobre variáveis que têm o mesmo nome mas existem em contextos diferentes. Por exemplo, uma função pode ter uma variável local chamada `x` e o programa principal pode ter uma variável global também chamada `x`. A tabela de símbolos diferencia entre as duas porque uma está no escopo local da função e a outra está no escopo global. Quando o compilador procura o significado de uma referência a `x`, começa pelo escopo mais interno (a função) e, se não encontrar, sobe até aos escopos mais externos até encontrar a declaração correspondente.

A tabela de símbolos funciona através de operações simples. Quando é feita uma declaração de variável, a sua informação é adicionada ao escopo actual. Se a mesma variável for declarada duas vezes no mesmo escopo, é reportado um erro de redeclaração. Quando uma função é chamada, um novo escopo é criado para as variáveis locais dessa função. Quando a função termina, esse escopo é removido. Quando é feita uma referência a uma variável numa expressão, a tabela de símbolos procura a variável começando pelo escopo mais interno e subindo até encontrar a declaração.

Em relação às validações de tipos, o compilador suporta três tipos principais: inteiros (`INTEGER`), reais (`REAL`) e lógicos (`LOGICAL`). Operações aritméticas como adição, subtração, multiplicação e divisão requerem que os seus operandos sejam do tipo inteiro ou real. Se alguém tentar fazer uma operação aritmética com um operando lógico, o compilador reporta um erro de tipo incompatível. Operações relacionais como igualdade, desigualdade, menor que e similares permitem comparações entre inteiros e reais, realizando conversões implícitas quando necessário. Operações lógicas como AND e OR requerem operandos lógicos ou inteiros. Quando se atribui um valor a uma variável, o tipo do valor deve ser compatível com o tipo declarado da variável.

O compilador também valida chamadas de função. Antes de começar a análise detalhada do programa, o compilador faz uma pré-análise que percorre todo o programa uma primeira vez para colecionar as assinaturas de todas as funções e subroutinas, isto é, os seus nomes, tipos de retorno e listas de parâmetros. Depois, quando durante a análise é encontrada uma chamada de função, o compilador verifica se essa função ou subroutina foi previamente registada. Isto previne erros onde o programador tenta chamar uma função que nunca foi declarada.

No que diz respeito a labels, que são números inteiros utilizados em Fortran para marcar posições específicas no código, o analisador coleciona todos os labels definidos no programa, por exemplo um label antes de uma instrução de continuação num loop DO, e valida que todos os labels referenciados em instruções de salto incondicional (GOTO) foram efectivamente definidos.

Para construções DO, que implementam loops, o compilador valida que a variável de controlo do loop foi declarada antes do loop iniciar. Também valida que os limites do loop (valor inicial, valor final e incremento) são expressões válidas que resultam em valores numéricos.

### 4.2 Fluxo de Análise

O processo de análise semântica ocorre em duas fases principais. Na primeira fase, denominada coleta de headers, o compilador percorre a árvore de sintaxe abstracta para registar as assinaturas de todas as funções e subroutinas. Isto garante que quando se encontra uma chamada de função durante a análise, o compilador já sabe se essa função foi declarada. Na segunda fase, denominada análise por unit, o compilador analisa cada unidade do programa (o programa principal, cada função e cada subroutina) de forma individual. Para cada unidade, o compilador cria uma tabela de símbolos apropriada, coleciona as declarações de variáveis locais, valida cada instrução para certeza de que é bem formada, e valida cada expressão para certeza de que os tipos são compatíveis e as operações são válidas.

---

## 5. Otimizações de Compilação

### 5.1 Eliminação de Código Morto

O compilador implementa eliminação de código morto para evitar gerar instruções para atribuições cujo resultado nunca é utilizado. Esta otimização é aplicada sobre a AST, depois da análise semântica e antes da geração de código. Em vez de remover nós da árvore, o otimizador marca-os com `"dead": True` e o gerador de código ignora-os.

O algoritmo segue uma análise backward por unidade de programa:

1. Começa com o conjunto `live_vars` vazio no fim da unidade.
2. Percorre os statements do fim para o início.
3. Em statements como `PRINT`, `READ` e chamadas, todas as variáveis usadas são adicionadas a `live_vars`.
4. Numa atribuição, verifica se a variável destino está em `live_vars`.
   - Se estiver, a atribuição é necessária e as variáveis usadas na expressão passam a viver.
   - Se não estiver, a atribuição é marcada como morta.
5. Em blocos `IF` e `DO`, a análise é feita recursivamente para manter a informação de liveness dentro das estruturas de controlo.

Exemplo:
```fortran
x = 5
y = 10
PRINT *, y
```
Neste caso, `x = 5` é eliminado porque `x` nunca é lido. O código gerado passa a conter apenas a atribuição a `y` e a instrução de escrita.

O otimizador suporta:
- **Atribuições simples** a escalares e arrays
- **IF-THEN-ELSE**, com análise separada de cada ramo
- **DO**, com análise do corpo do ciclo e preservação das variáveis do cabeçalho

Por segurança, se o otimizador detetar um `GOTO` que salta para um label anterior na mesma unidade, essa unidade não é otimizada. Esse padrão pode representar um ciclo manual e o algoritmo atual não consegue garantir, de forma simples, que uma atribuição aparentemente inútil não seja necessária numa iteração seguinte. Em vez de arriscar remover código correto, o compilador mantém a unidade intacta.

---





## 6. Geração de Código Máquina

### 6.1 Processo de Geração

O processo de geração de código ocorre em três fases principais. A primeira fase é o pré-processamento, onde o gerador percorre a árvore de sintaxe abstracta para registar as etiquetas de todas as funções e subroutinas e para contar quantas variáveis locais cada unidade de programa necessita.

A segunda fase é a emissão de código. Para o programa principal, o gerador começa por emitir a instrução START que marca o início da execução, depois aloca espaço para as variáveis globais, gera código para cada instrução do programa principal e finalmente emite a instrução STOP que marca o fim. Para funções e subroutinas, o gerador emite uma etiqueta que marca o início da função, aloca espaço para as variáveis locais utilizando a instrução PUSHN, gera código para cada instrução e finalmente emite a instrução RETURN que marca o fim e faz retornar ao ponto de chamada.

A terceira fase é a geração de instruções específicas de acordo com o tipo de construção. As declarações são transformadas em alocações de memória: variáveis simples causam um PUSHN enquanto arrays causam um ALLOCN que aloca espaço dinâmico no heap. As atribuições funcionam gerando código para a expressão do lado direito que coloca o resultado no topo da pilha, depois guardando esse resultado na variável. As operações aritméticas seguem o padrão pós-ordem: primeiro gera-se código para o operando esquerdo, depois para o operando direito, e finalmente emite-se a instrução da operação.

Os ciclos DO são gerados como uma sequência de instruções que inicializa a variável de controlo, compara com o limite, salta condicionalmente para o fim se o limite foi ultrapassado, executa o corpo do ciclo, incrementa a variável de controlo e salta incondicionalmente de volta para a comparação.

As instruções condicionais IF são geradas como uma sequência que gera código para a condição booleana, salta condicionalmente para o ramo ELSE se a condição for falsa, gera código para o ramo THEN, salta para o fim do IF, emite uma etiqueta para o ramo ELSE onde gera o código do ramo ELSE, e finalmente emite uma etiqueta de fim.

As chamadas de função geram código para cada argumento na ordem esquerda para direita, colocando cada argumento na pilha, e finalmente emitem uma instrução CALL com a etiqueta da função.

### 6.2 Convenção de Chamadas

A convenção de chamadas EWVM implementa um mecanismo coordenado entre o código que chama a função (caller) e a função propriamente dita (rotina chamada). No ponto de chamada, o compilador gera primeiro uma instrução `PUSHI 0` que aloca um slot de retorno na pilha. Os argumentos são então empilhados da esquerda para a direita, e finalmente a instrução `CALL` invoca a função. Após o retorno, uma instrução `POP` remove da pilha tanto os argumentos quanto as variáveis locais da função.

Dentro da função, o compilador gera um preâmbulo que aloca espaço para variáveis locais através da instrução `PUSHN local_count`. Os argumentos são acedidos usando offsets negativos relativos ao apontador de frame (FP): o primeiro argumento está em `fp[-(argc)]`, o segundo em `fp[-(argc-1)]`, até ao último em `fp[-1]`. O slot de retorno, alocado pelo caller, está em `fp[-(argc+1)]`. As variáveis locais são acedidas usando offsets positivos: `fp[0]`, `fp[1]`, até `fp[local_count-1]`.

Por exemplo, numa função com 2 argumentos A e B e 1 variável local resultado: o compilador aloca espaço com `PUSHN 1`, acede ao argumento A com `PUSHL -2`, ao argumento B com `PUSHL -1`, à variável local com `PUSHL 0`, e guarda o resultado de retorno com `STOREL -3` (no slot pré-alocado). A instrução `RETURN` termina a função e volta correctamente ao ponto de chamada.

### 6.3 Alocação de Memória

O compilador distingue entre variáveis escalares e arrays e realiza alocação de acordo com o escopo e capacidades da implementação.

Variáveis escalares

- Globais: recebem um offset no segmento de dados global durante a fase de colecção de variáveis, o gerador usa esse offset para ler e escrever valores.
- Locais: são alocados no início da função (pelo gerador) e acessados por offsets relativos ao frame. A convenção de chamadas reserva um slot de retorno pelo chamador e a rotina chamada escreve o valor de retorno nesse slot antes de retornar.

Arrays

- Suporte actual: apenas arrays unidimensionais com tamanho definido estáticamente são suportados de forma consistente. Para dimensões literais, o gerador emite uma alocação no início da unidade (programa) e guarda o endereço resultante. Quando a dimensão aparece como nó AST com valor literal, isso é aceite. Dimensões que dependem de cálculo em tempo de execução não são suportadas e não geram alocação automática.
- Acesso a elementos: o gerador carrega o endereço base do array, avalia o índice, ajusta a diferença entre indexação Fortran (1-based) e a indexação da VM (0-based) e utiliza as instruções de leitura/escrita apropriadas. A ordem de argumentos requerida pelas instruções de acesso é respeitada pela geração de código.

Limitações

- Arrays locais em funções não são suportados pela implementação actual.
- Arrays multidimensionais e operações dinâmicas de `ALLOCATE`/`DEALLOCATE` não são suportadas.
- O gerador assume que as dimensões podem ser resolvidas pela análise prévia, caso contrário não é gerada `ALLOCN`.

---


## 7. Testes e Validação

O compilador foi validado através de cinco suites de testes unitários que cobrem cada fase de compilação. O test_lexer valida a tokenização correcta de código fonte, incluindo palavras-chave, identificadores, operadores, literais numéricos e caracteres especiais. O test_syntactic testa o parser, validando que construções válidas são aceites e que construções inválidas geram erros apropriados, cobrindo expressões, atribuições, estruturas de controlo e declarações. O test_semantic valida a análise semântica, garantindo que o compilador detecta erros como variáveis não declaradas, tipos incompatíveis, e inconsistências de escopo. O test_codegen testa a geração de código máquina, verificando que instruções VM correctas são emitidas para cada tipo de programa. O test_optimizations valida a optimização de código morto, garantindo que atribuições nunca lidas são correctamente identificadas e marcadas. Todas as suites executam com sucesso, demonstrando que o compilador implementa correctamente cada fase.

---

## 8. Melhorias Futuras

O compilador implementado fornece uma base sólida para a compilação de um subconjunto significativo do Fortran 77, mas há diversas áreas onde pode ser expandido e aprimorado no futuro. Estas melhorias podem ser categorizadas em extensões de funcionalidade e aperfeiçoamentos de análise.

Relativamente às extensões de funcionalidade, o compilador pode ser generalizado para suportar arrays multidimensionais, permitindo estruturas de dados mais complexas. A adição de instruções de controlo como WHILE e DO-WHILE ofereceria alternativas mais flexíveis ao ciclo DO actual. Tipos de dados adicionais, nomeadamente CHARACTER para strings e COMPLEX para números complexos, expandiriam significativamente o conjunto de programas compiláveis. A gama de funções intrínsecas pode ser expandida para incluir SQRT, ABS, SIN, COS, LOG e EXP, entre outras. A entrada e saída pode ser aprimorada com especificadores de formato em READ e PRINT, permitindo controlo fino sobre a apresentação de dados. Adicionalmente, seria benéfico adicionar suporte a ficheiros para leitura e escrita em disco, e implementar continuação de linha através do símbolo & para permitir linhas lógicas mais longas.

Uma extensão importante é o suporte para arrays dentro de funções. Presentemente, o compilador não suporta arrays como parâmetros de funções nem arrays como variáveis locais declaradas dentro delas. Variáveis escalares dentro de funções funcionam correctamente, mas arrays nesse contexto não são suportados, limitação que surgiu porque assinaturas de funções com arrays não podem ser distinguidas pela análise semântica actual. De forma semelhante, a geração de código para \texttt{SUBROUTINE} não foi implementada, pelo que subrotinas definidas pelo utilizador não são suportadas na versão actual do compilador.

Em relação a optimizações, a eliminação de código morto pode ser melhorada para detectar e optimizar GOTOs retrocedentes de forma segura. Actualmente, a presença de um GOTO retrocedente causa a desactivação completa da DCE(Dead-code-Elimination) na unidade, uma abordagem conservadora que evita introduzir erros. Uma análise de fluxo de controlo mais sofisticada permitiria aplicar DCE seletivamente mesmo em presença de ciclos.

Em relação a análises mais sofisticadas, a detecção de variáveis usadas antes de inicialização através de análise de fluxo de dados ajudaria a evitar erros comuns. A verificação de alcançabilidade detectaria código inacessível protegido por condições impossíveis ou que vem após instruções de retorno. Finalmente, a cobertura de testes pode ser expandida para incluir não apenas casos normais mas também casos extremos e situações de erro.



---

## 9. Conclusão

### 9.1 Desafios Enfrentados

Durante o desenvolvimento do compilador, foram enfrentados vários desafios técnicos significativos. O primeiro grande desafio foi implementar case-insensitivity de forma consistente em todas as fases de compilação. Fortran é uma linguagem case-insensitive, o que significa que `INTEGER`, `integer` e `Integer` devem ser tratados como a mesma palavra-chave. O segundo grande desafio foi a definição precisa da precedência de operadores para evitar ambiguidades gramaticais. Diferentes interpretações da precedência podem levar o compilador a gerar código incorrecto ou rejeitar programas válidos. Este desafio foi resolvido através de cuidadosa definição da gramática e testes extensos com diversas combinações de operadores.

Um terceiro desafio foi a gestão correcta da alocação de arrays no heap e a geração de código de acesso. Arrays requerem cálculo de endereços que depende do índice, o que exigiu implementação cuidadosa de instruções específicas para acesso a elementos. Um problema fundamental foi descoberto durante a geração de código máquina: Fortran utiliza indexação baseada em 1 (arrays começam no índice 1), enquanto a máquina virtual alvo utiliza indexação baseada em 0 (arrays começam no índice 0). Esta inconsistência causaria acesso a posições incorrectas de memória. A solução implementada foi adicionar automaticamente duas instruções ao código gerado para acesso a arrays: primeiro uma instrução `PUSHI 1` que coloca o valor 1 na pilha, seguida de uma instrução `SUB` que subtrai este valor do índice do array. Desta forma, um acesso ao índice 1 em Fortran é convertido para acesso ao índice 0 na máquina virtual, mantendo semântica correcta.

Tentativas iniciais de suportar alocação de arrays com dimensões calculadas em tempo de execução revelaram complexidade e regressões nos testes. Por isso houve adiamento do suporte de alocações dinâmicas.

Outro desafio relevante surgiu na optimização: a eliminação de código morto (DCE) mostrou-se problemática em unidades com GOTOs retrocedentes (salto para rótulos anteriores). A remoção agressiva de atribuições nestes casos provocou comportamentos inesperados na VM, incluindo loops infinitos, durante a validação. Para mitigar, a análise de vivência foi reforçada e decidiu-se não aplicar DCE em unidades que contenham GOTOs retrocedentes, preservando a correção do código gerado.

Um quarto desafio foi a implementação consistente da convenção de chamadas de funções, que define como argumentos são passados para funções e como variáveis locais são acedidas. Qualquer inconsistência nesta convenção causaria corrupção de dados ou execução incorrecta de funções. Este desafio exigiu testes com funções que utilizam argumentos e variáveis locais para garantir que o acesso via offsets estava correcto.



### 9.2 Como Correr o Compilador

O compilador é invocado através da linha de comando com a seguinte sintaxe:

```
python main.py <ficheiro_fortran> [--vm-output <ficheiro_saida>] [--print-ast]
```

O argumento obrigatório `<ficheiro_fortran>` especifica o caminho para o ficheiro contendo código Fortran 77. A opção `--vm-output` indica o ficheiro onde o código gerado para a máquina virtual deve ser escrito. Sem esta opção, o compilador apenas valida o programa mas não gera código. A opção `--print-ast` exibe a árvore sintática abstracta construída durante a análise.

Por exemplo, para compilar e gerar código para um programa chamado `programa.f77`:

```
python main.py programa.f77 --vm-output programa.vm
```

O compilador processa o ficheiro e, se não houver erros de análise léxica, sintática ou semântica, gera o ficheiro `programa.vm` com as instruções compiladas. Se houver erros em qualquer fase, o compilador reporta-os no terminal indicando o tipo de erro e a linha onde ocorre.

Para visualizar a árvore sintática durante compilação:

```
python main.py programa.f77 --print-ast
```


### 9.3 Conclusão e Aprendizagens

O projeto integrou todos os componentes essenciais de um compilador: análise léxica, análise sintática, análise semântica, optimização e geração de código. As dificuldades principais envolveram validação de tipos, gestão de memória para arrays, convenção de chamadas de funções e optimização segura em presença de GOTOs retrocedentes. O compilador resultante consegue processar um subconjunto significativo de Fortran 77.



---


