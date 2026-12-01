---
titulo: Testes e validação
resumo: CI verde em Ubuntu e Windows (Python 3.13 e 3.14), decisão sobre testes visuais com rede em três camadas, captura reproduzível de screenshots no demo e correção do recorte do readout.
ordem: 7
status: concluida
risco: medio
arquivos:
  - lmu_telemetry/presentation/chart_panel.py
  - scripts/capture_screenshots.py
  - tests/test_charts.py
  - tests/test_window_layout.py
  - docs/screenshots/main-window.png
  - docs/screenshots/ideal-lap.png
  - docs/screenshots/consistency.png
  - README.md
  - docs/technical.md
  - .github/workflows/tests.yml
---

## Escopo

No início da remodelagem, `tests/test_ui.py` tinha 70 testes de comportamento (offscreen) e não havia verificação visual. Ao longo das etapas 1 a 6, a suíte cresceu para 1209 testes cobrindo tema, contraste, daltonismo, arquitetura em camadas, docks, persistência de layout, navegador de sessões, gráficos, tabelas, estados de painel, teclado, foco, nomes acessíveis e empacotamento. Faltava validar as etapas 6 e 6b na CI (Ubuntu e Windows, Python 3.13 e 3.14), fechar a decisão sobre capturas de referência e atualizar os screenshots do projeto.

## Tarefas

1. ~~Manter `pytest -q` verde a cada etapa.~~ **Feito (01/12/2026).** Suíte em **1211 testes** (1198 independentes de instalação do jogo + 13 contra sessão real quando há gravação local). Todos os 1198 testes rodaram verdes em `pytest -q` após as alterações desta etapa; os 2 novos testes passam tanto em `offscreen` quanto em `QT_QPA_PLATFORM=windows`.
2. ~~Acrescentar testes para o que for criado (docks, persistência de layout, estados vazio/erro).~~ **Feito ao longo das etapas 1–6 e completado aqui.** Docks e persistência de layout em `tests/test_window_layout.py`, partes da janela em `tests/test_window_parts.py`, painéis do layout padrão em `tests/test_layout_panels.py`, navegador em `tests/test_session_browser.py`, tema e contraste em `tests/test_theme.py`, gráficos em `tests/test_charts.py`, tabelas em `tests/test_tables.py`, estados vazio/abrindo/erro/importação em `tests/test_states.py` e teclado/foco/acessibilidade em `tests/test_keyboard.py`. Nesta etapa entraram mais 2 testes de regressão: ajuste da altura do `ChartStack.chrome` quando uma volta chega depois do `show()` (`test_chrome_grows_to_fit_the_readout_when_a_lap_arrives_after_show`) e fumaça ponta a ponta de renderização de todos os painéis no demo (`test_every_panel_renders_on_the_demo_without_clipping_the_readout`).
3. ~~Avaliar captura de tela de referência (`QWidget.grab`) para os painéis principais.~~ **Feito.** Ver "Decisões" abaixo.
4. ~~Atualizar os screenshots de `docs/screenshots/` e do README.~~ **Feito.** Criado `scripts/capture_screenshots.py`, que importa `data/demo/` num diretório temporário com `QSettings` isolado (sem tocar no catálogo nem no layout do usuário) e gera `docs/screenshots/main-window.png`, `docs/screenshots/ideal-lap.png` e `docs/screenshots/consistency.png` em 1900 × 1061 com fontes reais (`QT_QPA_PLATFORM=windows`). As três capturas e suas legendas no `README.md` foram atualizadas para a interface remodelada e agora são 100% reproduzíveis a partir do demo embarcado.
5. ~~Rodar a CI em Ubuntu e Windows, Python 3.13 e 3.14.~~ **Feito.** O PR #5 (`feature/identidade-visual` → `main`) rodou os 4 jobs da matriz e passou de primeira em todos. Ver "CI e medidas" abaixo.

## Defeito pego pelas capturas reais

Ao gerar e inspecionar os screenshots reais com `QT_QPA_PLATFORM=windows`, apareceu um defeito que não era visível em `offscreen` nem existia antes da revisão da etapa 6 (`24fbc7e`): **a faixa de leitura do cursor (`ChartStack.readout`) ficava cortada verticalmente dentro de `ChartStack.chrome`.**

Causa: quando a abertura de sessão passou para segundo plano (`SessionOpener`), `ChartStack.showEvent()` passou a rodar enquanto a sessão ainda estava abrindo, com `self.readout` oculto. `_fit_chrome()` travava a altura fixa de `self.chrome` usando apenas a linha de cima (legenda + chips), e `show_laps()` mostrava `self.readout` depois sem recalcular a altura. O mesmo acontecia ao abrir o app com catálogo vazio e importar uma sessão depois.

Correção (`lmu_telemetry/presentation/chart_panel.py`): `_fit_chrome()` agora ativa o layout de `_chrome` antes de ler `sizeHint()`, e `show_laps()` chama `self._fit_chrome()` após mostrar `self.readout` e atualizar a legenda.

Verificações após a correção:
- Capturas reais em `QT_QPA_PLATFORM=windows`: toda a faixa de leitura (`Posição`, `Velocidade`, `Acelerador`, `Freio`, `Δt`) aparece inteira nos três screenshots.
- Largura e altura mínimas (`MainWindow.minimumSizeHint()` com demo e fontes reais): **757 × 666 px**, inalteradas.
- Desempenho dos gráficos (`scripts/bench_charts.py`, 13 600 m, 6 linhas, mediana de 7): load 88,1 ms, paint 3,3 ms, cursor 4,5 ms, pan 36,5 ms — sem regressão frente à referência (88 / 3,8 / 4,1 / 37,5 ms).
- Dois novos testes (`tests/test_charts.py` e `tests/test_window_layout.py`) garantem a invariante geométrica `readout.geometry().bottom() < chrome.viewport().height()` e a renderização não nula de todos os painéis.

## Decisões (01/12/2026)

| Pergunta | Decisão |
| --- | --- |
| Vale o custo de testes visuais com PNGs de referência na CI, ou basta checagem manual com screenshots? | **Não usar comparação pixel a pixel contra PNGs de referência na CI; usar uma rede em três camadas.** Imagens douradas de painéis inteiros quebram entre sistemas operacionais: o `offscreen` do Windows não tem fontes, enquanto o do Ubuntu tem (`libfontconfig1`), e mesmo num único sistema o antialiasing muda entre pixmap transparente em cache (tons de cinza) e pintura direta (ClearType), como já provou o primeiro run da CI no PR #4 (`380806f`). A rede adotada combina: (1) **testes pontuais de pixel e invariantes geométricas na CI** (cache idêntico com texto aliased em `test_charts.py`, anel de foco em pixel em 10 widgets em `test_keyboard.py`, barra de destaque em `test_tables.py`, contraste e cores em `test_theme.py`, leitura sem recorte e `grab()` não nulo em todos os painéis em `test_window_layout.py`); (2) **captura reproduzível com fontes reais** (`scripts/capture_screenshots.py`) para inspeção manual em `QT_QPA_PLATFORM=windows`; (3) **matriz de CI** em Ubuntu e Windows, Python 3.13 e 3.14. |
| Qual sessão usar nos screenshots do `README.md`? | **Todas as três capturas a partir do demo embarcado (`data/demo/`, Fuji Speedway).** Antes, duas capturas usavam uma sessão local de Monza e só a terceira era reproduzível. Com o demo e os nomes oficiais de curvas de Fuji (`T1 First Corner` a `T16 Panasonic Corner`), as três imagens cobrem comparação contra melhor da sessão (`main-window.png`), volta ideal (`ideal-lap.png`) e consistência com deriva em T3 e docks customizados (`consistency.png`), todas regeneráveis com um comando sem depender do catálogo do usuário. |

## CI e medidas

Execução da matriz no PR #5 (`24fbc7e`, `.github/workflows/tests.yml`):

| Job | Resultado | Duração |
| --- | --- | --- |
| `pytest (ubuntu-latest, 3.13)` | pass | 5m37s |
| `pytest (ubuntu-latest, 3.14)` | pass | 5m34s |
| `pytest (windows-latest, 3.13)` | pass | 8m04s |
| `pytest (windows-latest, 3.14)` | pass | 8m26s |

Nenhum dos riscos levantados antes da CI se concretizou no Ubuntu: ativação de janela nos testes de teclado (`tests/test_keyboard.py`), mensagem de lock do DuckDB no Linux (`duckdb_reader.open_failure_message`), prazos de cancelamento de importação e `settle` passaram nos quatro runners.

## Critério de pronto

- **CI verde em Ubuntu e Windows, Python 3.13 e 3.14.** Verificado no PR #5 (4/4 jobs verdes); os ajustes desta etapa ficam prontos para novo push e revalidação na CI assim que autorizado.
- **Decisão sobre testes visuais registrada com evidência.** Feito acima.
- **Screenshots em `docs/screenshots/` e legendas no `README.md` atualizados e inspecionados.** Feito, com todas as três imagens conferidas visualmente após a correção do readout.
