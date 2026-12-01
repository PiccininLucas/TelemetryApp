---
titulo: Estados, feedback e acessibilidade
resumo: Todo painel diz por que está vazio e o que fazer, a sessão que abre avisa antes de bloquear, a importação mostra n de N com cancelar, o fluxo inteiro anda só com teclado, com foco sempre visível, e cada erro traz causa e próximo passo.
ordem: 6
status: concluida
risco: baixo
arquivos:
  - main.py
  - lmu_telemetry/presentation/session_opener.py
  - lmu_telemetry/presentation/qt_translation.py
  - lmu_telemetry/presentation/plotting.py
  - lmu_telemetry/presentation/panel_state.py
  - lmu_telemetry/presentation/focus_ring.py
  - lmu_telemetry/presentation/table_filling.py
  - lmu_telemetry/presentation/main_window.py
  - lmu_telemetry/presentation/import_worker.py
  - lmu_telemetry/presentation/status_line.py
  - lmu_telemetry/presentation/notice_banner.py
  - lmu_telemetry/presentation/window_actions.py
  - lmu_telemetry/presentation/session_browser.py
  - lmu_telemetry/presentation/session_header.py
  - lmu_telemetry/presentation/lap_list.py
  - lmu_telemetry/presentation/lap_view.py
  - lmu_telemetry/presentation/session_state.py
  - lmu_telemetry/presentation/chart_panel.py
  - lmu_telemetry/presentation/corner_table.py
  - lmu_telemetry/presentation/corner_detail.py
  - lmu_telemetry/presentation/consistency_panel.py
  - lmu_telemetry/presentation/chip_group.py
  - lmu_telemetry/presentation/track_map.py
  - lmu_telemetry/presentation/gg_panel.py
  - lmu_telemetry/presentation/exporting.py
  - lmu_telemetry/presentation/theme.py
  - lmu_telemetry/infrastructure/ingest/duckdb_reader.py
  - lmu_telemetry/infrastructure/ingest/session_loader.py
  - lmu_telemetry/shared/errors.py
  - lmu_telemetry/shared/strings.py
  - scripts/make_long_session.py
  - scripts/bench_open_lap.py
  - scripts/build_exe.ps1
  - tests/test_keyboard.py
  - tests/test_states.py
  - tests/test_theme.py
  - tests/test_packaging.py
  - tests/conftest.py
---

## Escopo

Hoje há placeholders em alguns painéis e um banner âmbar para avisos. A importação roda em `QThread`, mas o feedback de progresso é mínimo.

## Tarefas

1. ~~Estado vazio, de carregamento e de erro em cada painel~~ **Feito (26/11/2026).** Um componente só, `panel_state.EmptyState`: um **título** que diz por que não há nada ("Nenhuma volta aberta"), uma **dica** que diz o que fazer ("Escolha uma sessão em Sessões (Ctrl+1)…") e, quando cabe, **botões** empilhados (nunca lado a lado, para não alargar o painel). Os textos usam a cor do texto e a cor esmaecida (7,2:1), não o cinza desabilitado (3:1), e viram o nome e a descrição acessíveis do componente. Ele não ocupa espaço próprio (política de tamanho ignorada): uma dica longa num dock baixo é cortada, nunca aumenta a janela. Todos os painéis e o navegador usam o mesmo componente, e `MainWindow._show_everywhere` dá a cada painel as suas palavras nas situações "nada aberto", "abrindo", "falhou" e "volta sem dados". O inventário está abaixo.
2. ~~Indicador de progresso da importação~~ **Feito.** Uma faixa na barra de status enquanto importa: "Importando 2 de 5: Fuji Speedway_R_…49Z.duckdb", com uma barra determinada (arquivos feitos de N) e um botão **Cancelar** (`ImportRunner.cancel()`, que não bloqueia: o arquivo em mãos termina e o resto é pulado). O nome mostrado é o do arquivo **sendo** importado (sinal novo `file_started`), não o do último que terminou. No fim, um resumo na linha de status ("Importação concluída: 2 importada(s), 1 já no catálogo, 1 com falha.", ou "Importação cancelada: … 3 não importada(s).") e, se algo falhou, uma caixa com **uma linha por arquivo e a causa**, e as exceções atrás de "Mostrar detalhes". Uma pasta sem `.duckdb` agora diz o que esperava encontrar, em vez de não fazer nada. A segunda importação continua recusada, com a mensagem dizendo como sair disso ("Espere ela terminar, ou cancele-a na barra de status").
3. ~~Ordem de tabulação, atalhos de teclado e foco visível~~ **Feito.** Ver "Teclado" abaixo. O fluxo principal anda só com teclado, e um teste o percorre com `QTest.keyClick`.
4. ~~Nomes acessíveis~~ **Feito.** Docks, tabelas, lista de sessões, gráficos (a área e cada linha), mapa, g-g, gráfico volta a volta, cartão da curva, cabeçalho, botão de dispensar, campos, filtros e chips têm nome, e a descrição diz como usar onde o nome não basta (as teclas dos gráficos e da tabela de curvas). O cabeçalho e o cartão falam o que mostram: a descrição acessível deles é refeita a cada volta e a cada curva. Textos em `strings.py` (`A11Y_*`). Um teste percorre todos os widgets da janela alcançáveis por Tab e falha se algum não tiver nome; a lista de exceções existe e está vazia.
5. ~~Mensagens de erro com causa e próximo passo~~ **Feito.** Ver "Mensagens de erro" abaixo.

Trazidos da etapa 5:

6. ~~Recuperar a altura mínima~~ **Feito.** De **757 × 682** para **757 × 666** px com o demo, ou seja, 16 px a menos, 3 abaixo dos 669 de antes da etapa 5, sem mudar a largura. Ver "Altura mínima".
7. ~~O cartão da curva no modo "Volta ideal"~~ **Feito.** Ver "Decisões".

## Inventário de estados por painel

Antes, cada painel tinha uma linha cinza própria, e várias diziam algo falso. Com nada aberto, o mapa dizia que "esta sessão não gravou GPS", o g-g que ela "não gravou acelerações", a tabela de curvas que "nenhuma curva" foi "detectada nesta volta", e a consistência pedia "três voltas comparáveis". Ao abrir uma sessão, os painéis ficavam congelados nos números da volta anterior, só com o cursor de espera: o "Carregando…" na barra de status só era pintado depois do trabalho. Uma sessão que não abria deixava a lista de voltas dizendo "Abra uma sessão", e um catálogo ilegível aparecia como "Nenhuma sessão importada".

| Painel | Sem sessão | Abrindo | Falha ao abrir | Próprio do painel |
| --- | --- | --- | --- | --- |
| Centro (gráficos) | Catálogo vazio: "Nenhuma sessão importada", com o botão **Importar sessão…**. Com catálogo: "Nenhuma volta aberta · Escolha uma sessão em Sessões (Ctrl+1): a melhor volta dela abre aqui." | "Abrindo a sessão… · Analisando 5 voltas de Fuji Speedway. Só a primeira volta de cada sessão espera por isso; as outras abrem direto." | "A sessão não abriu · O motivo está no aviso em vermelho acima. Escolha outra sessão em Sessões (Ctrl+1)." O banner vermelho traz a causa e o próximo passo. | Volta sem dados: "Esta volta não pode ser desenhada · … Escolha outra volta em Voltas (Ctrl+2)." |
| Cabeçalho | "Nenhuma volta aberta. Escolha uma sessão em Sessões (Ctrl+1) ou importe uma (Ctrl+O)." (alinhado à esquerda; antes ficava na borda direita) | "Abrindo Fuji Speedway…" | "A sessão não abriu. O motivo está no aviso acima dos gráficos." | "Volta 6: dados de menos para desenhar…" |
| `dock_sessions` | Catálogo vazio: **Importar sessão…** e **Importar pasta…**. Busca sem resultado: **Limpar filtros**. Catálogo ilegível (novo): "O catálogo não pôde ser lido", com **Tentar de novo**. | A lista fica como está, com a sessão escolhida marcada. | A lista fica; a sessão continua listada. Se o arquivo foi apagado, ela sai da lista. | — |
| `dock_laps` | "Nenhuma sessão aberta · As voltas da sessão escolhida em Sessões aparecem aqui, com os setores." | "Abrindo a sessão…" | "A sessão não abriu · O motivo está no aviso acima dos gráficos." | Volta sem dados: a lista **fica**, porque é o caminho para outra volta. |
| `dock_corners` | "Nenhuma volta aberta · Cada curva da volta aberta aparece aqui, com o que ela custou." | "Abrindo a sessão…" | Igual à falha acima. | "Nenhuma curva detectada nesta volta · … Escolha outra volta em Voltas (Ctrl+2)." |
| `dock_detail` | "Nenhuma curva escolhida · Abra uma volta para ver aqui a curva sob o cursor." | "Abrindo a sessão…" | Igual à falha acima. | Sem curvas: igual à tabela. |
| `dock_consistency` | "Nenhuma sessão aberta · A repetibilidade de cada curva ao longo do stint aparece aqui." | "Abrindo a sessão…" | Igual à falha acima. | "Voltas de menos neste stint", e "Escolha outro stint acima" quando há outros. |
| `dock_map` | "Nenhuma volta aberta · O traçado da volta aparece aqui, colorido por pedal ou por ganho e perda." | "Abrindo a sessão…" | Igual à falha acima. | "Sem traçado nesta sessão · O jogo não gravou GPS… Os gráficos e as tabelas não dependem dele." |
| `dock_gg` | "Nenhuma volta aberta · O uso da aderência ao longo da volta aparece aqui." | "Abrindo a sessão…" | Igual à falha acima. | "Sem diagrama g-g nesta volta · …" |

Com nada aberto, a exportação fica desabilitada: o menu mostra antes do clique que não há o que exportar.

## Carregando

**Revisão em 01/12/2026: a abertura de uma sessão saiu do thread da interface.** A decisão de 26/11, logo abaixo, era manter tudo síncrono. Ela foi revista ao fechar o que tinha ficado para depois. O arquivo é lido e a sessão analisada em `session_opener.SessionOpener`, num thread próprio. Enquanto isso a janela responde: o laço de eventos continua rodando, dá para escolher outra sessão e fechar ou mover painéis (os testes fazem as duas primeiras coisas). Quando termina, a volta é desenhada como uma volta de sessão já aberta. Medianas na plataforma `windows`, com `scripts/bench_open_lap.py`:

| | Demo (5 comparáveis) | 35 voltas (25 comparáveis) | 105 voltas (75 comparáveis) |
| --- | --- | --- | --- |
| Primeira volta, do pedido à volta desenhada | 442 → 395 ms | 548 → 582 ms | 1429 → 1515 ms |
| **Maior tempo com a janela parada** | **442 → 145 ms** | **548 → 86 ms** | **1429 → 96 ms** |
| Outra volta da mesma sessão (desenhada na hora) | 238 → 233 ms | 228 → 234 ms | 234 → 229 ms |

O total sobe um pouco: os dois threads disputam o GIL. Em troca, a janela nunca fica parada mais que 0,15 s, nem com 105 voltas.

Como foi feito, sem nada compartilhado entre threads:

- **O catálogo continua no thread da interface.** A distância da pista, os nomes das curvas e a tolerância são lidos ali (`SessionPool.source_for`) e viajam como valores (`SessionSource`).
- **O worker abre o próprio `Session`.** A conexão DuckDB é dele (`session_state.open_source`). Ele analisa a volta e a sessão inteira e entrega o `OpenSession` por um sinal enfileirado. Depois disso não toca mais nele, e o `SessionPool` da janela passa a ser o único usuário (`adopt`).
- **Uma abertura por vez.** Se o usuário escolhe outra sessão no meio, a janela não enfileira nada. Ao fim da que está rodando, ela olha o que é pedido agora (`_on_session_opened`) e pede de novo, se ainda faltar abrir. A sessão que terminou fica no pool.
- **A referência fixada de outra sessão** é aberta na mesma corrida, para a comparação não a abrir depois no thread da interface.
- **Fechar a janela no meio** espera o arquivo em mãos terminar e fecha o que ele abriu.
- **Cursor de "ocupado, mas usável"** (`BusyCursor`) só na janela, durante a abertura.

Os testes que olham a janela logo depois de abrir uma sessão passaram a esperar por ela (`tests/conftest.settle`). Os novos pegam a abertura no meio, com um carregador que espera um sinal: a janela responde, um painel pode ser fechado e a volta chega depois; a última volta pedida é a que aparece; fechar no meio fecha o arquivo. Nesta revisão, `tests/test_states.py` passou de 54 para 56 testes: o de "pintado antes da análise" deu lugar a esses três. `tests/test_packaging.py` ganhou 2 (tradução do Qt e diálogo de configuração), e `tests/test_layout_panels.py` ganhou 1 (os valores do cabeçalho com nome).

### A decisão de 26/11 (mantida aqui como registro)

`show_lap` foi medido com `scripts/bench_open_lap.py`, que importa o demo e uma sessão sintética longa numa pasta temporária. A sessão longa sai de `scripts/make_long_session.py`, que repete o demo N vezes e desloca o `GPS Time` e os eventos para o relógio continuar contínuo. Medianas na plataforma `windows`:

| | Demo (7 voltas, 5 comparáveis) | 35 voltas (25 comparáveis) | 105 voltas (75 comparáveis) |
| --- | --- | --- | --- |
| Abrir o arquivo | 151 → 133 ms | 190 → 157 ms | 234 ms |
| Analisar a volta | 18 ms | 76 → 67 ms | 191 ms |
| Analisar a sessão (as outras voltas, volta ideal, consistência) | 24 → 20 ms | 202 → 161 ms | 840 ms |
| Desenhar (entregar aos painéis e pintar) | **690 → 237 ms** | **843 → 162 ms** | 171 ms |
| Pintar o estado "Abrindo a sessão…" | — | — | 19 ms (32 no demo) |
| **Primeira volta da sessão, total** | **834 → 442 ms** | **1386 → 548 ms** | 1429 ms |
| **Outra volta da mesma sessão** | **842 → 238 ms** | **988 → 228 ms** | 234 ms |

(A coluna das 105 voltas foi medida só depois das mudanças.)

A medição mudou a pergunta. O que um worker poderia tirar do thread da interface é abrir e analisar: 0,17 s no demo e 0,39 s em 35 voltas. O que **não** pode sair de lá é desenhar, e desenhar era a maior parte: 0,7 a 0,85 s, pagos também em toda troca de volta dentro da sessão, onde não há nada para analisar. Duas causas, as duas consertadas aqui:

- **`QTableWidget.setItem` com colunas `ResizeToContents`** mede a coluna de novo a cada célula. A tabela de curvas (11 × 16) chamava o `sizeHint` do delegate cerca de 3000 vezes, e o preenchimento levava ~200 ms. `table_filling.filling(table)` fixa as larguras enquanto as células entram e volta ao modo anterior no fim: ~3 ms, com as mesmas larguras (há teste). Vale para a lista de voltas, a tabela de curvas e a consistência.
- **Marcadores de curva redesenhados em todas as seis linhas**, inclusive as ocultas, e três vezes por volta (288 `InfiniteLine` no demo). Agora só nas linhas visíveis (o `_relayout` redesenha quando uma linha aparece), e as emendas da volta ideal não são refeitas quando não mudaram.

**Decisão: manter síncrono.** Com o desenho consertado, a primeira volta de uma sessão abre em 0,44 s (demo) e 0,55 s (35 voltas, uma hora de treino em Fuji), uma vez por sessão; as outras voltas, em 0,23 s. Tirar a análise do thread pediria um segundo `Session` por arquivo (uma conexão DuckDB não se divide entre threads), um protocolo para descartar resultados de pedidos já trocados, e tornaria assíncronos todos os chamadores de `show_lap` e uns cem testes. Isso para ganhar no máximo 0,4 s, uma vez por sessão. O limite está medido: com 105 voltas a primeira abertura chega a 1,4 s, quase toda análise, e voltas de Le Mans custam cerca de três vezes as de Fuji. É aí que um worker passa a compensar, e o item continua em "Still open" de `docs/technical.md`.

Mantido síncrono, sem `processEvents()` no meio da análise: quando a sessão **não está aberta** (`lap_view.is_ready`), `_show_opening` põe todos os painéis no estado "Abrindo a sessão…", com o número de voltas comparáveis (lido do catálogo, sem abrir o arquivo), escreve a linha de status e chama `repaint()`, que pinta na hora. Um teste confere que o estado já foi **pintado** (`EmptyState.paint_count`) quando `lap_view.compose` começa. Abrir outra volta da mesma sessão não mostra o estado: seria um piscar de 0,2 s.

## Teclado

**Ordem de Tab** (`MainWindow.tab_stops`, que sobrescreve `focusNextPrevChild`): segue a leitura do layout padrão. Coluna da esquerda (busca, pista, carro, tipo, lista de sessões, lista de voltas), centro (botão de dispensar o banner, chips de canal, gráficos), linha de baixo (tabela de curvas, cartão, chips de stint, chips de medida, tabela de consistência) e, durante uma importação, o **Cancelar**. A ordem do Qt seguia a ordem de criação: os gráficos ficavam por último, e o Tab parava em seis gráficos e três áreas de rolagem que não respondiam a tecla nenhuma. As tabelas não prendem mais o Tab célula a célula (`setTabKeyNavigation(False)`): Tab sai e as setas andam dentro. Uma fileira de chips é uma parada só, no chip escolhido.

**Atalhos novos**, todos no menu **Exibir ▸ Ir para o painel**:

| Atalho | Leva o foco para | Já existiam |
| --- | --- | --- |
| Ctrl+1 | Sessões (a lista; a busca se a lista está vazia) | Ctrl+O importar |
| Ctrl+2 | Voltas | F5 atualizar catálogo |
| Ctrl+3 | Gráficos | Ctrl+F buscar sessão |
| Ctrl+4 | Curvas | Ctrl+R fixar referência |
| Ctrl+5 | Curva selecionada | Sair (no Windows, Alt+F4) |
| Ctrl+6 | Consistência | |

Um painel fechado reabre, e um painel em aba atrás de outro sobe. Dentro dos painéis:

- **Gráficos:** setas movem o cursor 10 m (Shift: 100 m), Page Up/Page Down vão de curva em curva, Home/End vão ao início e ao fim da volta. O cursor anda pelo mesmo sinal do mouse, então mapa, g-g, tabela e cartão seguem.
- **Tabela de curvas:** setas escolhem a curva (e levam o cursor), **F2** renomeia a curva da linha, seja qual for a célula com foco, e **Enter** amplia o trecho nos gráficos (o equivalente do clique duplo). Depois de renomear, o teclado continua na mesma curva.
- **Chips:** setas escolhem o próximo ou o anterior **na ordem**, mesmo quando a fileira quebra linha. A navegação do Qt vai pela posição na tela, então, com seis stints quebrando em duas linhas, a seta para a direita no fim de uma linha não achava nada.

**Mnemônicos:** "&Canais" e "&Comparação" dividiam o C no menu Exibir, "volta &fixada" e "&Fixar volta atual" o F, e "&Restaurar layout" e "Sobrepor traçado &reconstruído" o R. Com letra repetida, o teclado só alterna entre os itens. Agora são "Co&mparação", "fi&xada" e "re&construído", e um teste garante uma letra por item em cada menu.

**Foco visível:** um anel de 2 px na cor do texto (`theme.FOCUS`, 15:1 sobre o painel e 11,7:1 sobre o fundo de um chip escolhido) em botões, chips, campos, combos, abas, tabelas, listas, gráficos e cartão. Escolhido é o acento, com contorno de 1 px e fundo tingido; foco é o anel claro de 2 px. Os dois diferem em cor e largura e aparecem juntos num chip escolhido e focado. Botões, chips e campos trocam 1 px de preenchimento por 1 px de borda e não mudam de tamanho. Tabelas, listas, gráficos e cartão recebem um `focus_ring.FocusRing`: um quadro desenhado **por cima** da borda, filho do widget, fora de qualquer layout. A primeira versão, com uma borda transparente de 2 px reservada em cada tabela, custava 19 px de altura mínima.

Ao abrir, o foco começa na lista de sessões ou, com o catálogo vazio, no **Importar sessão…**.

## Mensagens de erro

Toda mensagem diz o que aconteceu, a causa provável e o que fazer, nessa ordem. O detalhe técnico (caminho completo, palavras da biblioteca) foi para `TelemetryError.detail`: vai para o log, para a dica do banner e para a descrição acessível, nunca para a frase. Um teste confere que nenhuma frase de erro tem `{path}` ou `{detail}` e que todas têm pelo menos duas frases.

| Situação | Antes | Agora |
| --- | --- | --- |
| Arquivo em uso (o jogo gravando) | "Não foi possível abrir o arquivo de sessão: C:\…\x.duckdb / Detalhe técnico: IO Error: Cannot open file…" | "Não foi possível abrir a sessão: o arquivo está em uso por outro programa. Feche o Le Mans Ultimate e tente de novo." |
| Não é um banco DuckDB | A mesma frase genérica, com o erro da biblioteca | "…o arquivo não é uma gravação de telemetria do Le Mans Ultimate. Importe um arquivo .duckdb da pasta Telemetry do jogo." |
| Gravação interrompida (arquivo truncado) | Idem, e às vezes um `duckdb.Error` cru que escapava de `show_lap` | "…o arquivo está incompleto, o que acontece quando a gravação é interrompida no meio. Ele não pode ser lido; escolha outra sessão." |
| Pasta inacessível (disco desconectado) | "Arquivo de sessão não encontrado: {caminho}" | "…o arquivo não está mais onde foi importado. Se ele fica num disco externo ou de rede, conecte o disco e tente de novo; se foi movido, importe-o do novo local." |
| Arquivo apagado | "…foi removida da lista: {caminho}" | "Esta sessão foi removida da lista: o arquivo dela foi apagado. Se ele foi só movido, importe-o do novo local." (o caminho fica na dica) |
| Tabela de catálogo faltando | Causa sem próximo passo | Mais "Escolha outra sessão; se todas falharem assim, atualize o aplicativo." |
| Exportação | "Não foi possível salvar: [Errno 13] Permission denied: '…'" | "Não foi possível salvar volta.png: a pasta não permite gravação, ou o arquivo está aberto em outro programa. Feche o arquivo (no Excel ou no leitor de PDF) ou escolha outra pasta, e exporte de novo." Também disco cheio, pasta que sumiu e erro inesperado. A exceção fica atrás de "Mostrar detalhes". |
| Importação | "{arquivo}: {exceção}" | Uma linha por arquivo com a frase acima; erro inesperado: "erro inesperado ao ler o arquivo. Tente importá-lo de novo; se repetir, o detalhe técnico fica no log do aplicativo."; catálogo que não abre: "…Feche outras janelas do LMU Telemetry Analyzer e tente de novo." |
| Configuração inválida | "O arquivo de configuração tem um problema e o aplicativo não pode abrir: {detalhe}" | Diz o que fazer: corrigir o item indicado ou apagar o arquivo. O detalhe vai no texto informativo do diálogo, porque nele está a chave errada. (No commit de 26/11 o `{detalhe}` tinha saído da frase, mas `main.py` ainda o passava para o `format` e ele não aparecia em lugar nenhum. Corrigido em 01/12, com teste.) |
| Falha inesperada ao abrir uma volta | `show_lap` deixava a exceção escapar, com os painéis no estado anterior | Banner "erro inesperado no aplicativo…" e todos os painéis no estado de falha; a exceção continua subindo para o log. |

A causa é lida das palavras do DuckDB (`duckdb_reader.open_failure_message`), conferidas em cada caso: "being used by another process" no Windows e "Could not set lock" nos outros sistemas, "not a valid DuckDB database" e "Reached the end of the file". `ERR_CHANNEL_NOT_FOUND` e `ERR_INVALID_FREQUENCY` não eram usadas em lugar nenhum e saíram.

## Altura mínima (da etapa 5)

Medido como na etapa 5, `MainWindow.minimumSizeHint()` com o demo e fontes reais (`QT_QPA_PLATFORM=windows`):

| | Largura | Altura |
| --- | --- | --- |
| Antes (`HEAD`) | 757 | 682 |
| Agora | 757 | **666** |

Observação de medida: no `HEAD`, a primeira leitura dá 751 de largura, mas basta esconder e mostrar qualquer dock para ela virar 757, o valor que a etapa 5 registrou. É um resíduo do primeiro layout, não uma largura real. A versão nova dá 757 desde a primeira leitura.

De onde vieram os 16 px:

- **−19 px na linha de baixo.** O painel de consistência é o que define a altura mínima da linha. A linha "Fora da medição: …" entrou no parágrafo do resumo ("… · fora da medição: volta 1 (+2.220 s da mediana)"): um rótulo que quebra, no lugar de dois.
- **+3 px na barra de status** (22 → 25). O `QStatusBar` mede a altura pelos widgets permanentes **mesmo ocultos**, e a faixa de importação tem um botão de verdade, que recebe foco com anel. O menor tamanho que cabe isso é 20 px. Os 3 px ficam sempre, e em troca a janela não pula quando uma importação começa (há teste).
- **0 px dos anéis de foco**, desenhados por cima (`FocusRing`). A primeira versão, com bordas reservadas, custava +19.

## Decisões (26/11/2026)

| Pergunta | Decisão |
| --- | --- |
| Análise síncrona ou em worker? | **Síncrona, com o estado pintado antes** (26/11). O que bloqueava era o desenho, e ele foi consertado. **Revista em 01/12:** a abertura de uma sessão foi para um worker, e a janela não para mais que 0,15 s. Ver "Carregando". |
| O que o cartão da curva mostra no modo "Volta ideal"? | **Nada na seção "Contra a referência"; a seção some, como a tabela esconde esse grupo de colunas.** "Sem comparação ativa" era falso: a volta está sendo comparada, com a volta ideal, e o que cada curva perde para ela é o "A ganhar" da seção "Contra a volta ideal", logo abaixo. Sem comparação nenhuma, a seção continua e diz "Sem comparação ativa". |
| O estado "Abrindo…" aparece em toda abertura de volta? | **Só quando falta abrir um arquivo.** Renomear uma curva refaz só a costura e a consistência, porque as voltas ficam em cache: ~20 ms, e 0,23 s com o redesenho, medidos em 35 voltas. Por isso não mostra o estado. Mostrar esconderia as tabelas e tiraria o teclado da curva recém-renomeada. |
| Redesenhar a mesma volta (outra comparação, curva renomeada)? | **O cursor fica onde estava.** A tabela mantinha a linha antiga marcada enquanto o cartão voltava para a primeira curva; agora os dois seguem o cursor, e numa volta nova a seleção antiga sai. |
| Cor do foco | **A cor do texto, não o acento.** O acento já quer dizer "escolhido". |
| Anel em tabelas e gráficos | **Por cima (`FocusRing`), não uma borda.** Borda reservada custava 19 px de altura. |
| Onde fica o progresso da importação? | **Na barra de status, à direita**, com largura fixa e o nome do arquivo cortado no meio (mantém pista e extensão), para nunca alargar a janela. O cancelar tem o tamanho de um chip: um botão comum é mais alto que a linha. |
| Mapa e g-g recebem foco? | **Não.** Seguem o cursor e não respondem a tecla nenhuma; o teclado anda nos gráficos e o mapa acompanha. Por isso não têm atalho em "Ir para o painel". |
| A ordem do Tab segue docks movidos? | **Não; segue o layout padrão.** Um dock flutuante mantém a ordem do Qt dentro dele. Os atalhos Ctrl+1 a Ctrl+6 chegam a qualquer painel onde quer que ele esteja. |

## O que mudou na tela de propósito

| Antes | Agora | Por quê |
| --- | --- | --- |
| Textos de painel vazio em cinza desabilitado (3:1) | Título na cor do texto e dica esmaecida (7,2:1) | Painel vazio parecia quebrado, e o texto tinha instrução sem atingir o AA. O papel `placeholder` (legenda do mapa, linha do g-g) também passou a 7,2:1. |
| Painéis congelados na volta anterior ao abrir outra sessão | "Abrindo a sessão…" em todos, pintado antes | O usuário via números de uma volta que já não era a pedida. |
| "Carregando {arquivo}…" na barra de status | "Abrindo {arquivo}: analisando N voltas…" | Diz quanto trabalho há. |
| Progresso da importação como texto na barra de status | Faixa com "n de N: arquivo", barra e Cancelar | Pedido da tarefa. |
| Falhas de importação como uma lista "arquivo: exceção" | Uma linha por arquivo com causa e próximo passo; exceções em "Mostrar detalhes" | Pedido da tarefa. |
| Exportar habilitado sem volta aberta | Desabilitado até haver uma volta | O menu já diz antes do clique. |
| Linha "Fora da medição" própria na consistência | No mesmo parágrafo do resumo, em minúscula | Devolve a altura mínima (etapa 5). |
| Barra de status 22 px | 25 px | Cabe o botão Cancelar sem a janela pular. |
| Mensagem do cabeçalho vazio na borda direita | À esquerda | Lia-se a partir do lugar errado. |
| Cartão: "Sem comparação ativa" no modo "Volta ideal" | Seção "Contra a referência" escondida nesse modo | Etapa 5. |

## Critério de pronto

- **Fluxo principal só com teclado.** **Feito e testado** (`test_the_main_flow_by_keyboard_only`): importar (Ctrl+O, diálogo respondido pelo teste), escolher sessão e volta (Ctrl+1, Ctrl+2, setas), trocar a comparação (Alt+E ▸ M ▸ I e ▸ M), fixar referência (Ctrl+R), andar pela tabela de curvas e renomear (Ctrl+4, setas, F2, texto, Enter), ampliar (Enter), trocar a medida (Ctrl+6, setas), andar pelos gráficos (Ctrl+3, Home, Page Down) e exportar (Alt+A ▸ E ▸ P). O demo tem um stint só, então a troca de stint pelo teclado é testada no painel com três stints (`test_stint_chips_by_keyboard`).
- **Foco sempre visível, contraste mínimo de 3:1 para o indicador e 4,5:1 para o texto.** **Feito e testado.** O anel tem 15:1 sobre o painel e 11,7:1 sobre o fundo de um chip escolhido. Em dez tipos de widget, um teste confere em pixel que o anel aparece com o foco e some sem ele, e outro que foco e escolha não ficam iguais num chip.
- **Nada aumenta a largura mínima.** **Medido:** continua 757 px.

Verificado à mão, com capturas na plataforma `windows`, porque o offscreen não tem fontes: cada estado de verdade (vazio, abrindo, arquivo corrompido, arquivo travado por outro processo, importando, resumo e caixa de falhas) e o anel em sessões, voltas, gráficos, curvas, cartão, consistência, chip, busca e combo. O arquivo travado foi simulado com uma conexão DuckDB de escrita aberta por outro processo, não com o jogo.

**Leitor de tela (01/12/2026).** Não houve um NVDA tocando. O que foi feito é o que o NVDA e o Narrador leem: a janela real foi aberta e a árvore de UI Automation do Windows foi percorrida pelo cliente nativo (UIA 3). O cliente .NET do PowerShell não lê a `FullDescription`, onde o Qt põe a descrição acessível. A árvore confirma que chegam ao Windows:

- os nomes dos docks, tabelas, gráficos, campos, filtros e chips;
- as descrições com as teclas dos gráficos e o F2/Enter da tabela de curvas;
- o resumo falado do cabeçalho e o do cartão.

Ela também achou dois problemas, os dois corrigidos:

- **Seis elementos focáveis sem nome:** os viewports dos gráficos. Eles agora não recebem foco; o clique continua focando o gráfico. O teste de nomes passou a cobrir qualquer widget com política de foco, não só os alcançáveis por Tab.
- **Valores do cabeçalho lidos sem legenda:** "-0.310" passou a "Diferença: -0.310".

Ficaram 115 elementos focáveis, todos com nome. Os chips de escolha única aparecem como "caixa de seleção", não como "botão de opção": é o papel que o Qt dá a um `QToolButton` checável, e trocar exige uma interface de acessibilidade própria.

Medido: `scripts/bench_charts.py` antes e depois deu load 86,9 / 88,0 ms, paint 3,3 / 3,4, cursor 4,0 / 3,9 e pan 39,8 / 38,4: sem diferença. O bench não usa marcadores de curva, que é onde os gráficos mudaram; o ganho deles aparece em `bench_open_lap.py`.

Testes: `tests/test_keyboard.py` (41): o fluxo inteiro, a ordem do Tab, Tab saindo das tabelas, cada atalho de painel, painel fechado que reabre, atalhos sem colisão, mnemônicos sem repetição, o anel em pixel em dez widgets, foco ≠ escolha, o anel sem ocupar espaço, nomes acessíveis de todo widget alcançável e dos principais, `step_cursor` e as teclas nos gráficos. `tests/test_states.py` (54): todo painel em cada situação, nenhum painel culpando a sessão quando nada está aberto, o estado pintado antes da análise e ausente numa volta da mesma sessão, o cursor mantido ao redesenhar, arquivo corrompido e arquivo travado de ponta a ponta, a leitura das palavras do DuckDB, o detalhe fora da frase, todas as frases de erro com causa e próximo passo, causas de exportação, a ordem `file_started`/`progress`, cancelar sem bloquear, o resumo e a caixa de falhas na janela, pasta vazia, o cartão no modo ideal, a altura da consistência, `filling` e os marcadores. Mais 15 em `tests/test_theme.py`: o anel contra cada superfície e contra o chip escolhido, foco ≠ acento, uma regra `:focus` por tipo de widget, foco sem mudar tamanho e o papel `placeholder` no AA. As guardas de "nenhuma cor e nenhum `setStyleSheet` fora do tema" passam a varrer também os três módulos novos. Mudanças intencionais em testes existentes: `test_session_browser.py`, onde o catálogo ilegível deixou de ser "vazio" e os botões vêm do componente comum, e `test_ui.py`, onde as voltas fora da medição estão no resumo.

## Ficou para depois

- ~~**Textos do próprio Qt em inglês**~~ **Feito (01/12/2026).** `qt_translation.install_qt_translation` carrega o `qtbase_pt_BR` que vem com o PySide6, sempre em pt-BR, porque a interface é em português qualquer que seja o idioma do sistema. É o primeiro passo depois de criar a `QApplication`, para o diálogo de configuração inválida também sair traduzido. Agora aparecem "Mostrar detalhes...", "Cancelar", "Fechar" e "Flutuante" (nos docks) e "Copiar" e "Selecionar tudo" (nos campos). Os diálogos de arquivo são os nativos do Windows e seguem o idioma do sistema. O build confere no log que a tradução carregou: o PyInstaller coleta os `.qm` pelo hook do Qt, não pelo spec.
- ~~**Análise fora do thread da interface**~~ **Feito (01/12/2026).** Ver "Carregando".
- ~~**Leitor de tela**~~ **Verificado pela árvore de UI Automation (01/12/2026)**, não por um NVDA real. Ver "Critério de pronto".
- **Chips de escolha única anunciados como caixa de seleção.** Pede uma `QAccessibleInterface` própria.
- A **ordem do Tab segue o layout padrão**; com docks rearranjados ela não muda. As **abas de docks agrupados** não entram no Tab (os atalhos chegam a eles).
- **Mapa e g-g** não recebem foco; o teclado move o cursor pelos gráficos.
- A **barra de status ficou 3 px mais alta** pelo botão Cancelar.
