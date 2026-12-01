---
titulo: Documentação e entrega
resumo: README, referência técnica e docs-site revisados contra o código, decisões consolidadas, todas as etapas concluídas e demo validado nos painéis.
ordem: 8
status: concluida
risco: baixo
arquivos:
  - README.md
  - docs/technical.md
  - docs/screenshots/main-window.png
  - docs/screenshots/ideal-lap.png
  - docs/screenshots/consistency.png
  - docs-site/src/infrastructure/data/tokensEstaticos.ts
  - docs-site/src/content/etapas/01-tokens-e-tema.md
  - docs-site/src/content/etapas/05-tabelas.md
  - docs-site/src/content/etapas/06-estados-e-acessibilidade.md
  - docs-site/src/content/etapas/07-testes-e-validacao.md
  - docs-site/src/content/etapas/08-entrega.md
---

## Escopo

Fechamento da remodelagem: revisar toda a documentação contra o código atual após as etapas 0 a 7, consolidar as decisões tomadas e garantir que o repositório (código, screenshots, testes, CI e `docs-site`) conta a mesma história.

## Tarefas

1. ~~Atualizar a seção 9 (UI) de `docs/technical.md` com o novo layout e estado.~~ **Feito (01/12/2026).** A seção 9 já vinha sendo atualizada a cada etapa e foi revisada por completo contra os 27 módulos de `presentation/`. Além disso, foram alinhados no restante de `docs/technical.md`:
   - contagem real de linhas (~16,6 k no pacote, ~2,0 k em scripts, ~9,2 k em testes) e de `shared/strings.py` (~1000 linhas);
   - tabela de scripts (inclusão de `capture_screenshots.py` e `make_icon.py`, e nota sobre quais scripts usam Qt);
   - mapa do repositório com `qt_translation` na inicialização e os cinco módulos novos da etapa 6 (`session_opener`, `qt_translation`, `panel_state`, `focus_ring`, `table_filling`);
   - superfície pública de `pipeline.py` (`costliest_corner`), comportamento do `_fit_chrome()` em `ChartStack`, tipagem real de `ReportContext` via `TYPE_CHECKING` e seção `[ui.consistency]` em `config/defaults.toml`;
   - contagem e matriz da CI (1211 testes em 35 módulos; `ubuntu-latest` e `windows-latest`, Python 3.13 e 3.14) nas seções 2, 12 e 13.
2. ~~Trocar as capturas de tela do README.~~ **Feito (etapa 7 e revisão aqui).** As três capturas (`main-window.png`, `ideal-lap.png`, `consistency.png`) foram regeneradas em 1900 × 1061 via `scripts/capture_screenshots.py` sobre o demo embarcado (`data/demo/`, Fuji Speedway), e o `README.md` foi revisado contra o código (atualizada a posição do banner para "above the traces" e o número de curvas oficiais de Fuji no demo de 7 para 16).
3. ~~Registrar as decisões tomadas (tema, docks, tecnologia) neste site ou em `docs/`.~~ **Feito.** Cada etapa (0 a 7) registra as suas decisões na própria página, e o resumo consolidado fica na tabela abaixo. Os tokens de `docs-site/src/infrastructure/data/tokensEstaticos.ts` foram alinhados com `theme.py` (inclusão de `FOCUS`) e o item pendente da etapa 1 sobre o mapa em modo perda/ganho foi marcado como resolvido na etapa 4.
4. ~~Marcar cada etapa como concluída aqui.~~ **Feito.** Todas as 9 páginas em `docs-site/src/content/etapas/` (etapas 0 a 8) estão com `status: concluida`. Durante a verificação do build estático do Astro (`npm --prefix docs-site run build`), os campos `resumo` das etapas 5 a 8 ultrapassavam o limite de 160 caracteres do schema (`docs-site/src/content.config.ts`); foram encurtados e o build do site voltou a passar sem erros.

## Decisões da remodelagem (consolidado)

| Área | Decisão | Onde está detalhada |
| --- | --- | --- |
| Tecnologia | Mantida desktop em PySide6 + pyqtgraph (sem migração web; portas em `application/` preservadas). | Etapa 0 |
| Tema e identidade | Tema escuro único na direção **Violeta** (`Palette` + papéis semânticos + `TypeScale` em px + `Tone`); **o acento nunca é cor de dado**; zero literais de cor e zero `setStyleSheet` fora de `theme.py`. | Etapa 1, `docs/technical.md` §9 |
| Layout e janela | `MainWindow` só compõe e liga sinais (sem importar `pipeline`); 7 `QDockWidget` + `SessionHeader` fixo no topo + barra de ferramentas; persistência em `QSettings` versionada (`LAYOUT_STATE_VERSION = 2`). | Etapa 2 |
| Navegador de sessões | Lista agrupada por *pista · carro* (mais recente primeiro), busca acento-insensível (Ctrl+F), filtros em chip e dock `Voltas` separado. | Etapa 3 |
| Gráficos e mapa | Fundação única `plotting.make_plot`, readout em widgets (`LineKey`, `ReadoutCell`, zero HTML), chips de canal sincronizados com o menu, `DeviceCoordinateCache` (cursor 86 → 4 ms), comparação sempre tracejada e mapa com espessura/traço além de cor. | Etapa 4 |
| Tabelas e formatação | Regra única `pipeline.costliest_corner` na tabela e no cartão, cabeçalho agrupado (`GroupedHeader`), formatação centralizada em `shared/formatting.py` e chips de stint/medida na consistência. | Etapa 5 |
| Estados, fluidez e acessibilidade | `EmptyState` compartilhado, abertura de sessão fora do thread da UI (`SessionOpener`, pausa máxima < 0,15 s), importação com progresso/Cancelar, fluxo completo por teclado com `FocusRing` (757 × 666 px), nomes acessíveis conferidos via UIA 3 e tradução `qtbase_pt_BR`. | Etapa 6 |
| Testes visuais e CI | Sem comparação pixel a pixel contra PNGs dourados na CI; rede em três camadas (testes pontuais de pixel/geometria + `scripts/capture_screenshots.py` no demo com fontes reais + CI em Ubuntu e Windows, Python 3.13 e 3.14). | Etapa 7 |

## Critério de pronto

- **Documentação reflete o código.** Verificado em `README.md`, `docs/technical.md`, `docs/methodology.md` e `docs-site/` (build do Astro sem erros).
- **CI verde e demo (`data/demo/`) abrindo em todos os painéis.**
  - Verificado localmente via `tests/test_window_layout.py` (`test_every_panel_renders_on_the_demo_without_clipping_the_readout`), `tests/test_packaging.py` (smoke test) e `scripts/capture_screenshots.py` com fontes reais (`QT_QPA_PLATFORM=windows`, 757 × 666 px de tamanho mínimo).
  - CI no PR #5 validada no commit `5bd23f3` (já incluindo a correção do `readout` e os dois testes novos da etapa 7): `ubuntu-latest` 3.13 (6m44s) e 3.14 (5m33s), `windows-latest` 3.13 (8m43s) e 3.14 (7m42s), 4/4 verdes.
