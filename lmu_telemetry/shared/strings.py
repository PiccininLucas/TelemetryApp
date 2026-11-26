"""Every piece of text the user ever sees, in Portuguese, in one file.

Code, identifiers and docstrings are in English; the interface is in Portuguese.
Keeping the two apart means a translation never requires touching logic, and it
makes it obvious at review time when a string leaked into a module where it does
not belong: if a module renders text, it must import it from here.

Naming convention: <AREA>_<WHAT>. Templates use str.format placeholders, always
named, never positional, so the order can change per language.
"""

from __future__ import annotations

# --- Application ------------------------------------------------------------
APP_NAME = "LMU Telemetry Analyzer"
APP_TAGLINE = "Análise pós-sessão de telemetria do Le Mans Ultimate"

# --- Errors -----------------------------------------------------------------
# Every error says three things, in this order: what happened, the likely
# cause, and what the user can do about it. The technical detail - the
# exception, the full path - goes to the log and to the notice's tooltip
# (`TelemetryError.detail`), never into the sentence.
ERR_CONFIG_INVALID = (
    "O aplicativo não pode abrir: o arquivo de configuração tem um erro. "
    "Corrija o item indicado abaixo, ou apague o arquivo para voltar aos "
    "valores padrão, e abra o aplicativo de novo."
)
ERR_FILE_NOT_FOUND = (
    "Não foi possível abrir a sessão: o arquivo não está mais onde foi "
    "importado. Se ele fica num disco externo ou de rede, conecte o disco e "
    "tente de novo; se foi movido, importe-o do novo local."
)
ERR_FILE_LOCKED = (
    "Não foi possível abrir a sessão: o arquivo está em uso por outro "
    "programa. Feche o Le Mans Ultimate e tente de novo."
)
ERR_FILE_NOT_DUCKDB = (
    "Não foi possível abrir a sessão: o arquivo não é uma gravação de "
    "telemetria do Le Mans Ultimate. Importe um arquivo .duckdb da pasta "
    "Telemetry do jogo."
)
ERR_FILE_TRUNCATED = (
    "Não foi possível abrir a sessão: o arquivo está incompleto, o que "
    "acontece quando a gravação é interrompida no meio. Ele não pode ser "
    "lido; escolha outra sessão."
)
ERR_FILE_UNREADABLE = (
    "Não foi possível abrir a sessão: o arquivo não pôde ser lido. Confira "
    "se ele ainda está na pasta e tente de novo; o detalhe técnico fica no "
    "log do aplicativo."
)
ERR_MISSING_CATALOG_TABLE = (
    "Não foi possível abrir a sessão: falta no arquivo a tabela '{table}', o "
    "que acontece quando a gravação foi interrompida ou feita por uma versão "
    "do jogo que este aplicativo não conhece. Escolha outra sessão; se todas "
    "falharem assim, atualize o aplicativo."
)
#: The detail kept beside a friendly message: where, and what the library said.
ERR_DETAIL = "{path}\n{detail}"

# --- Session file name ------------------------------------------------------
ERR_BAD_SESSION_NAME = (
    "O nome do arquivo não segue o padrão do jogo "
    "(Pista_TipoDeSessão_AAAA-MM-DDThh_mm_ssZ.duckdb): {name}. A data e o "
    "tipo da sessão não puderam ser lidos dele; renomeie o arquivo como o "
    "jogo o grava para recuperá-los."
)

# Session type codes as they appear in the file name.
SESSION_TYPE_PRACTICE = "Treino livre"
SESSION_TYPE_QUALIFYING = "Classificação"
SESSION_TYPE_RACE = "Corrida"
SESSION_TYPE_WARMUP = "Warm-up"
SESSION_TYPE_TEST = "Teste"
SESSION_TYPE_UNKNOWN = "Desconhecido ({code})"

# --- Laps -------------------------------------------------------------------
LAP_FLAG_LABEL = {
    "valid": "válida",
    "partial": "parcial",
    "invalidated": "invalidada",
    "out_lap": "volta de saída",
    "in_lap": "volta de entrada",
    "in_pits": "nos boxes",
    "off_track": "fora da pista",
}

#: One-word forms for the narrow column in the session tree. The full list goes
#: in the tooltip; a lap can carry four flags at once and spelling them all out
#: leaves no room for the track and car names.
LAP_FLAG_SHORT = {
    "valid": "válida",
    "partial": "parcial",
    "invalidated": "invalidada",
    "out_lap": "saída",
    "in_lap": "entrada",
    "in_pits": "boxes",
    "off_track": "fora",
}

#: Which flag to show when a lap has several, most decisive first. A lap that is
#: partial cannot be used at all, so that outranks everything; being valid is
#: only worth saying when nothing else applies.
LAP_FLAG_PRIORITY = (
    "partial", "invalidated", "in_lap", "out_lap", "in_pits", "off_track", "valid",
)


def primary_lap_flag(flags: list[str] | tuple[str, ...]) -> str:
    """The single most important flag of a lap, for the narrow column."""
    for candidate in LAP_FLAG_PRIORITY:
        if candidate in flags:
            return LAP_FLAG_SHORT[candidate]
    return ""

WARN_NO_LAP_CHANNEL = (
    "O canal 'Lap' não foi gravado nesta sessão, então não é possível cortar a "
    "sessão em voltas."
)
WARN_SINGLE_LAP_MARKER = (
    "A sessão tem apenas uma marcação de volta: nenhuma volta completa foi "
    "gravada."
)
WARN_NO_PIT_CHANNEL = (
    "O canal 'In Pits' não está disponível: voltas de entrada e saída dos boxes "
    "não puderam ser identificadas."
)
INFO_PITS_NEVER_TOGGLED = (
    "O canal 'In Pits' não mudou durante a sessão inteira (nenhuma passagem "
    "pelos boxes). A sessão é tratada como um único stint."
)
WARN_NO_SURFACE_CHANNEL = (
    "O canal 'SurfaceTypes' não está disponível: saídas de pista não puderam "
    "ser detectadas."
)

# --- Session listing (scripts/list_laps.py) ---------------------------------
LAPS_TITLE = "VOLTAS DA SESSÃO"
LAPS_TRACK = "Pista"
LAPS_CAR = "Carro"
LAPS_SESSION = "Sessão"
LAPS_DATE = "Data (UTC)"
LAPS_WEATHER = "Condições"
LAPS_DURATION = "Duração da gravação"
LAPS_TIME_BASE = "Base de tempo"
LAPS_TIME_BASE_UNIFORM = "validada pelo GPS Time (deriva máx. {drift:.4f} s)"
LAPS_TIME_BASE_CORRECTED = "CORRIGIDA pelo GPS Time (deriva {drift:.4f} s)"
LAPS_TIME_BASE_UNVALIDATED = "NÃO validada (GPS Time indisponível)"
LAPS_TABLE_HEADER = "volta        tempo    medido       S1       S2       S3  situação"
LAPS_NO_LAPS = "Nenhuma volta identificada nesta sessão."
LAPS_SUMMARY = "{n_total} voltas · {n_comparable} comparáveis · melhor {best}"
LAPS_NO_COMPARABLE = "{n_total} voltas · nenhuma comparável"

# --- Main window ------------------------------------------------------------
WINDOW_TITLE = "LMU Telemetry Analyzer"
WINDOW_TITLE_WITH_SESSION = "{track} · {car} — LMU Telemetry Analyzer"

#: Menu titles and items carry a mnemonic (the letter after "&"). Within one
#: menu no two share a letter - a shared one only cycles between them on the
#: keyboard instead of choosing - which `test_keyboard` holds.
MENU_FILE = "&Arquivo"
MENU_VIEW = "&Exibir"
MENU_CHANNELS = "&Canais"
MENU_COMPARE = "Co&mparação"
MENU_GO_TO = "&Ir para o painel"
ACTION_IMPORT = "&Importar sessão..."
ACTION_IMPORT_FOLDER = "Importar &pasta..."
ACTION_REFRESH = "&Atualizar catálogo"
ACTION_QUIT = "&Sair"
ACTION_AXIS_DISTANCE = "Eixo X: &distância"
ACTION_AXIS_TIME = "Eixo X: &tempo"
ACTION_AXIS_TIME_BLOCKED = (
    "Duas voltas só podem ser comparadas no eixo de distância. Escolha "
    "\"Sem comparação\" para liberar o eixo de tempo."
)
ACTION_COMPARE_NONE = "&Sem comparação"
ACTION_COMPARE_BEST = "Comparar com a &melhor volta da sessão"
ACTION_COMPARE_PINNED = "Comparar com a volta fi&xada"
ACTION_PIN_REFERENCE = "&Fixar volta atual como referência"

#: Exibir ▸ Ir para o painel: one entry per panel, in the window's reading
#: order, each moving the keyboard focus into it (and reopening it if closed).
GO_TO_SESSIONS = "&Sessões"
GO_TO_LAPS = "&Voltas"
GO_TO_CHART = "&Gráficos"
GO_TO_CORNERS = "&Curvas"
GO_TO_DETAIL = "Curva s&elecionada"
GO_TO_CONSISTENCY = "C&onsistência"

DIALOG_IMPORT_TITLE = "Escolha uma sessão de telemetria"
DIALOG_IMPORT_FOLDER_TITLE = "Escolha a pasta Telemetry"
DIALOG_FILE_FILTER = "Sessões do LMU (*.duckdb)"
DIALOG_IMPORT_FAILED_TITLE = "Falha na importação"

STATUS_READY = "Pronto"
STATUS_OPENING = "Abrindo {name}: analisando {n} voltas..."
STATUS_IMPORT_BUSY = (
    "Uma importação já está em andamento. Espere ela terminar, ou cancele-a "
    "na barra de status, para começar outra."
)
STATUS_IMPORT_NOTHING = (
    "Nenhum arquivo .duckdb nessa pasta. Escolha a pasta Telemetry do Le Mans "
    "Ultimate, onde o jogo grava as sessões."
)

# --- Import progress and summary --------------------------------------------
IMPORT_PROGRESS = "Importando {index} de {total}: {name}"
IMPORT_CANCELLING = "Cancelando depois do arquivo atual: {name}"
IMPORT_PROGRESS_NAME = "Progresso da importação"
IMPORT_CANCEL = "Cancelar"
IMPORT_CANCEL_TOOLTIP = (
    "Para depois do arquivo que está sendo importado. Os já importados ficam "
    "no catálogo."
)
#: The end of a run, in the status bar: only the parts that are not zero.
STATUS_IMPORT_DONE = "Importação concluída: {parts}."
STATUS_IMPORT_CANCELLED = "Importação cancelada: {parts}."
IMPORT_PART_IMPORTED = "{n} importada(s)"
IMPORT_PART_CACHED = "{n} já no catálogo"
IMPORT_PART_FAILED = "{n} com falha"
IMPORT_PART_SKIPPED = "{n} não importada(s)"
IMPORT_PART_SEPARATOR = ", "
IMPORT_FAILED_SUMMARY = (
    "{n} de {total} arquivo(s) não puderam ser importados. Cada um vai abaixo "
    "com o motivo; os demais foram importados normalmente."
)
#: One line per file that failed, in the dialog.
IMPORT_FAILURE_LINE = "{name}: {cause}"
IMPORT_CAUSE_UNEXPECTED = (
    "erro inesperado ao ler o arquivo. Tente importá-lo de novo; se repetir, "
    "o detalhe técnico fica no log do aplicativo."
)
IMPORT_CAUSE_CATALOG = (
    "A importação não pôde começar: o catálogo do aplicativo não abriu. Feche "
    "outras janelas do LMU Telemetry Analyzer e tente de novo."
)
STATUS_LAP_LOADED = (
    "Volta {number} · {time} · {length:.0f} m · {n_corners} curvas"
)
STATUS_LAP_COMPARED = (
    "Volta {number} · {time} · {gap} s vs {reference} · "
    "pior perda {loss} s em {loss_at:.0f} m"
)
STATUS_TIMING = "analisada em {elapsed:.0f} ms"
STATUS_TIMING_TOOLTIP = "Tempo para abrir, analisar e desenhar a volta"
NOTICE_WARNING = "Atenção"
NOTICE_ERROR = "Erro"
NOTICE_DISMISS = "Dispensar aviso"
STATUS_REFERENCE_LAP = "volta {number}"
STATUS_REFERENCE_IDEAL = "volta ideal"
STATUS_OPEN_FAILED = (
    "Não foi possível abrir a sessão. O motivo está no aviso acima dos gráficos."
)
STATUS_SESSIONS_FORGOTTEN = (
    "{n} sessão(ões) removida(s) da lista: o arquivo foi apagado."
)
NOTICE_SESSION_FORGOTTEN = (
    "Esta sessão foi removida da lista: o arquivo dela foi apagado. Se ele foi "
    "só movido, importe-o do novo local."
)
NOTICE_DETAIL_TOOLTIP = "Detalhe técnico:\n{detail}"
STATUS_NO_SELECTION = (
    "Essa volta não está mais no catálogo. Atualize o catálogo (F5) e escolha "
    "a volta de novo."
)
STATUS_REFERENCE_PINNED = "Volta {number} fixada como referência."
STATUS_NO_REFERENCE_PINNED = (
    "Nenhuma volta fixada. Abra a volta que deve ser a referência e use "
    "Exibir ▸ Comparação ▸ Fixar (Ctrl+R)."
)

# --- Panel states -----------------------------------------------------------
# What a panel shows when it has nothing to draw: a title that says why, and a
# line that says what to do next. Three situations reach every panel - no
# session open, a session opening, a session that failed to open - and some
# panels have one of their own (a session without GPS has no map).
STATE_NO_CATALOG_TITLE = "Nenhuma sessão importada"
STATE_NO_CATALOG_HINT = (
    "Importe os arquivos .duckdb da pasta Telemetry do Le Mans Ultimate "
    "(Ctrl+O) para começar."
)
STATE_NO_LAP_TITLE = "Nenhuma volta aberta"
STATE_NO_LAP_CHART_HINT = (
    "Escolha uma sessão em Sessões (Ctrl+1): a melhor volta dela abre aqui."
)
STATE_NO_SESSION_TITLE = "Nenhuma sessão aberta"
STATE_NO_LAP_LAPS_HINT = (
    "As voltas da sessão escolhida em Sessões aparecem aqui, com os setores."
)
STATE_NO_LAP_CORNERS_HINT = (
    "Cada curva da volta aberta aparece aqui, com o que ela custou."
)
STATE_NO_LAP_DETAIL_TITLE = "Nenhuma curva escolhida"
STATE_NO_LAP_DETAIL_HINT = "Abra uma volta para ver aqui a curva sob o cursor."
STATE_NO_LAP_CONSISTENCY_HINT = (
    "A repetibilidade de cada curva ao longo do stint aparece aqui."
)
STATE_NO_LAP_MAP_HINT = (
    "O traçado da volta aparece aqui, colorido por pedal ou por ganho e perda."
)
STATE_NO_LAP_GG_HINT = "O uso da aderência ao longo da volta aparece aqui."
STATE_OPENING_TITLE = "Abrindo a sessão..."
STATE_OPENING_HINT = (
    "Analisando {n} voltas de {track}. Só a primeira volta de cada sessão "
    "espera por isso; as outras abrem direto."
)
STATE_FAILED_TITLE = "A sessão não abriu"
ERR_OPEN_UNEXPECTED = (
    "Não foi possível abrir a volta: erro inesperado no aplicativo. Escolha "
    "outra volta; se repetir, o detalhe técnico fica no log."
)
STATE_FAILED_CHART_HINT = (
    "O motivo está no aviso em vermelho acima. Escolha outra sessão em "
    "Sessões (Ctrl+1)."
)
STATE_FAILED_HINT = "O motivo está no aviso acima dos gráficos."
STATE_UNDRAWABLE_TITLE = "Esta volta não pode ser desenhada"
STATE_UNDRAWABLE_CHART_HINT = (
    "Ela tem dados de menos, como o trecho final de uma gravação. Escolha "
    "outra volta em Voltas (Ctrl+2)."
)
STATE_UNDRAWABLE_HINT = "Escolha outra volta em Voltas (Ctrl+2)."
STATE_CATALOG_UNREADABLE_TITLE = "O catálogo não pôde ser lido"
STATE_CATALOG_UNREADABLE_HINT = (
    "Outra janela do LMU Telemetry Analyzer pode estar com ele aberto. Feche-a "
    "e tente de novo."
)
STATE_RETRY = "Tentar de novo"

# --- Session browser --------------------------------------------------------
BROWSER_TITLE = "Sessões"
BROWSER_COLUMN_SESSION = "Sessão"
BROWSER_COLUMN_BEST = "Melhor"
BROWSER_COLUMN_LAPS = "Voltas"
BROWSER_EMPTY = "Catálogo vazio: importe uma sessão (Ctrl+O) para começar."
BROWSER_SESSION_LABEL = "{date} · {type}"
BROWSER_GROUP_LABEL = "{track} · {car}"
BROWSER_GROUP_COUNT = "{n} sessões"
BROWSER_MARK_REFERENCE = "ref"
BROWSER_SEARCH_PLACEHOLDER = "Buscar pista, carro, data…  (Ctrl+F)"
BROWSER_SEARCH_NAME = "Buscar sessões"
BROWSER_FILTER_ALL_TRACKS = "Pista"
BROWSER_FILTER_ALL_CARS = "Carro"
BROWSER_FILTER_ALL_TYPES = "Tipo"
BROWSER_FILTER_TRACK_NAME = "Filtrar por pista"
BROWSER_FILTER_CAR_NAME = "Filtrar por carro"
BROWSER_FILTER_TYPE_NAME = "Filtrar por tipo de sessão"
BROWSER_LIST_NAME = "Sessões importadas, agrupadas por pista e carro"
BROWSER_COUNT_ALL = "{total} sessões"
BROWSER_COUNT_FILTERED = "{shown} de {total} sessões"
BROWSER_EMPTY_TITLE = "Nenhuma sessão importada"
BROWSER_EMPTY_HINT = (
    "Importe os arquivos .duckdb da pasta Telemetry do Le Mans Ultimate "
    "para começar."
)
BROWSER_IMPORT_FILES = "Importar sessão…"
BROWSER_IMPORT_FOLDER = "Importar pasta…"
BROWSER_NO_MATCH_TITLE = "Nenhuma sessão encontrada"
BROWSER_NO_MATCH_HINT = (
    "Nada corresponde à busca e aos filtros atuais. Limpe os filtros ou "
    "busque outra palavra."
)
BROWSER_CLEAR_FILTERS = "Limpar filtros"
BROWSER_TOOLTIP_SESSION = "{track} · {car}\n{date} · {type}\n{n} voltas, {comparable} comparáveis"
BROWSER_TOOLTIP_BEST = "Melhor volta comparável da sessão"
BROWSER_TOOLTIP_NO_COMPARABLE = "Nenhuma volta comparável nesta sessão"
BROWSER_TOOLTIP_REFERENCE = "Contém a volta fixada como referência (volta {number})"
ACTION_FIND_SESSION = "&Buscar sessão"

# --- Chart ------------------------------------------------------------------
CHART_AXIS_DISTANCE = "Distância (m)"
CHART_AXIS_TIME = "Tempo (s)"

#: Left-axis label of each stacked row. The unit belongs here, never in the
#: readout, so it is stated once per screen instead of once per sample.
CHART_ROW_SPEED = "Velocidade (km/h)"
CHART_ROW_PEDALS = "Pedais (%)"
CHART_ROW_STEERING = "Volante (%)"
CHART_ROW_GEAR = "Marcha"
CHART_ROW_RPM = "Rotação (rpm)"
CHART_ROW_DELTA = "Δt (s)"

#: Short names used in the cursor readout, where space is tight.
CHART_SERIES_SPEED = "Velocidade · km/h"
CHART_SERIES_THROTTLE = "Acelerador · %"
CHART_SERIES_BRAKE = "Freio · %"
CHART_SERIES_STEERING = "Volante · %"
CHART_SERIES_GEAR = "Marcha"
CHART_SERIES_RPM = "Rotação · rpm"
CHART_SERIES_DELTA = "Δt · s"

CHART_LEGEND_PRIMARY = "Volta {number} · {time}"
CHART_LEGEND_BENCHMARK = "referência: volta {number} · {time} · {gap} s"
CHART_LEGEND_NO_BENCHMARK = "sem comparação"
CHART_KEY_PRIMARY = "Volta {number}"
CHART_KEY_BENCHMARK = "Ref. · volta {number}"
CHART_KEY_IDEAL = "Volta ideal"

CHART_READOUT_POSITION = "Posição · m"
CHART_READOUT_ELAPSED = "Tempo · s"
CHART_READOUT_SEPARATOR = " · "
CHART_READOUT_NAME = "Valores no cursor"
CHART_CHANNELS_NAME = "Canais exibidos nos gráficos"
CHART_CHIP_SPEED = "Velocidade"
CHART_CHIP_PEDALS = "Pedais"
CHART_CHIP_STEERING = "Volante"
CHART_CHIP_GEAR = "Marcha"
CHART_CHIP_RPM = "Rotação"
CHART_CHIP_DELTA = "Δt"

# --- Track map --------------------------------------------------------------
MAP_TITLE = "Traçado"
MAP_NO_GPS_TITLE = "Sem traçado nesta sessão"
MAP_NO_GPS_HINT = (
    "O jogo não gravou GPS nesta sessão, então o traçado não pode ser "
    "desenhado. Os gráficos e as tabelas não dependem dele."
)
MAP_COLOUR_PEDALS = "Cor: &pedais"
MAP_COLOUR_DELTA = "Cor: &ganho/perda"
MAP_SHOW_INTEGRATED = "Sobrepor traçado re&construído"

MAP_LEGEND_BRAKE = "freio"
MAP_LEGEND_COAST = "inércia"
MAP_LEGEND_THROTTLE = "acelerador"
MAP_LEGEND_LOSS = "perdendo"
MAP_LEGEND_NEUTRAL = "igual"
MAP_LEGEND_GAIN = "ganhando"

MAP_EXTENT = "{width:.0f} × {height:.0f} m · fechamento {closure:.1f} m"
#: Shown when the reconstructed path is overlaid. The reconstruction uses no
#: position data at all, so the disagreement is the headline number.
MAP_INTEGRATED_ERROR = (
    "traçado reconstruído de a_y/V: erro médio {mean:.0f} m, máx {max:.0f} m"
)
MAP_INTEGRATED_UNAVAILABLE = (
    "O traçado reconstruído precisa da aceleração lateral, que não está "
    "disponível nesta sessão."
)

# --- g-g diagram ------------------------------------------------------------
GG_TITLE = "Diagrama g-g"
GG_AXIS_LATERAL = "Aceleração lateral (g)"
GG_AXIS_LONGITUDINAL = "Aceleração longitudinal (g)"
GG_NO_DATA_TITLE = "Sem diagrama g-g nesta volta"
GG_NO_DATA_HINT = (
    "A sessão não gravou acelerações, ou a volta tem amostras de menos para o "
    "diagrama. Os gráficos e as tabelas não dependem dele."
)
GG_SUMMARY = (
    "lateral {lateral:.2f} g · frenagem {braking:.2f} g · "
    "tração {acceleration:.2f} g"
)
GG_FILL = "envelope preenchido {fill:.0%} · transições {transitions:.0%}"
#: The caveat that keeps the fill fraction from being read as a grade.
GG_FILL_TOOLTIP = (
    "Preenchimento: área do fecho convexo dividida pela da elipse que os "
    "próprios extremos deste piloto descrevem. Valores perto de 100% não são "
    "esperados — a elipse é um limite externo.\n\n"
    "Transições: fração do tempo em que os dois eixos estão carregados ao "
    "mesmo tempo, ou seja, o quanto a frenagem é misturada com a curva."
)
GG_CURSOR = "{lateral:+.2f} g lat · {longitudinal:+.2f} g long · {total:.2f} g total"

# --- Corner table -----------------------------------------------------------
CORNERS_EMPTY_TITLE = "Nenhuma curva detectada nesta volta"
CORNERS_EMPTY_HINT = (
    "A volta não tem uma frenagem seguida de retomada que marque uma curva. "
    "Escolha outra volta em Voltas (Ctrl+2)."
)

CORNERS_COLUMN_NAME = "Curva"
CORNERS_COLUMN_APEX = "Ápice (m)"
CORNERS_COLUMN_MIN_SPEED = "V mín (km/h)"
CORNERS_COLUMN_ENTRY_SPEED = "V entrada (km/h)"
CORNERS_COLUMN_BRAKING = "Frenagem (m)"
CORNERS_COLUMN_TRAIL = "Trail (m)"
CORNERS_COLUMN_COASTING = "Inércia (s)"
CORNERS_COLUMN_SPEED_DELTA = "ΔV mín (km/h)"
CORNERS_COLUMN_DELTA = "Δt (s)"
CORNERS_COLUMN_BEST_LAP = "Melhor volta"
CORNERS_COLUMN_GAIN = "A ganhar (s)"

#: The bands above the table's columns. The corner card's sections use the same
#: words, so a figure is filed under the same question in both.
CORNERS_GROUP_LAP = "Nesta volta"
CORNERS_GROUP_REFERENCE = "Contra a referência"
CORNERS_GROUP_IDEAL = "Contra a volta ideal"

#: Before the name of the corner that costs the lap the most, in the table and
#: on the card: a mark that is not a colour.
COSTLIEST_MARK = "▸"
COSTLIEST_IDEAL = "{seconds} s a ganhar contra a volta ideal"
COSTLIEST_COMPARISON = "{seconds} s perdidos para a referência"
CORNERS_TOOLTIP_COSTLIEST = "{mark} A curva que mais custa nesta volta: {cost}."

CORNERS_TOOLTIP_NAME = (
    "Clique duas vezes para nomear a curva. O nome fica gravado por pista e "
    "sobrevive a reimportar qualquer sessão — ele é ancorado na distância da "
    "linha de chegada, não no número da curva."
)
CORNERS_TOOLTIP_GAIN = (
    "Quanto esta volta perde neste trecho para a melhor passagem da sessão. "
    "Somado, é o ganho da volta ideal."
)
CORNERS_TOOLTIP_ROW = "Clique para levar o cursor ao ápice; duas vezes para ampliar."

# --- Ideal lap --------------------------------------------------------------
IDEAL_SUMMARY = (
    "Volta ideal {time} · {gain} s abaixo da melhor real ({best}) · "
    "{n_laps} voltas contribuem"
)
IDEAL_UNAVAILABLE = (
    "A volta ideal precisa de pelo menos duas voltas comparáveis na sessão."
)
#: Stated wherever the ideal lap appears, per the analysis module's own caveat.
IDEAL_CAVEAT = (
    "A volta ideal é costurada com o melhor trecho de cada volta. A velocidade "
    "de saída de um trecho condiciona a entrada no seguinte, então este alvo "
    "não é garantidamente possível — é um alvo, não um recorde.\n\n"
    "As emendas onde a velocidade salta estão marcadas no gráfico: elas são a "
    "evidência de que a volta é sintética."
)
IDEAL_SEAMS = "{n} emendas com salto de velocidade (máx {jump:.0f} km/h)"
ACTION_COMPARE_IDEAL = "Comparar com a volta &ideal"
CHART_LEGEND_IDEAL = "volta ideal · {time} · {gap} s"
STATUS_BUILDING_IDEAL = "Analisando todas as voltas da sessão..."

# --- Consistency ------------------------------------------------------------
CONSISTENCY_TITLE = "Consistência"
CONSISTENCY_TAB = "Consistência"
CORNERS_TAB = "Curvas"

CONSISTENCY_UNAVAILABLE_TITLE = "Voltas de menos neste stint"
CONSISTENCY_UNAVAILABLE = (
    "A consistência precisa de pelo menos três voltas comparáveis no mesmo "
    "stint. Dispersão medida em menos que isso não significa nada."
)
CONSISTENCY_UNAVAILABLE_OTHER_STINT = (
    "A consistência precisa de pelo menos três voltas comparáveis no mesmo "
    "stint. Escolha outro stint acima."
)
CONSISTENCY_SUMMARY = (
    "{n_laps} voltas · mediana {median} · σ dos tempos {std} s · "
    "{gain} s/volta disponíveis"
)
CONSISTENCY_STINT = "Stint {number} ({n_laps} voltas)"
CONSISTENCY_EXCLUDED = "fora da medição: {laps}"
CONSISTENCY_SUMMARY_WITH_EXCLUDED = "{summary} · {excluded}"
CONSISTENCY_EXCLUDED_TOO_SLOW = "volta {number} ({excess} s da mediana)"
CONSISTENCY_EXCLUDED_TOO_FEW = "volta {number} (stint curto demais)"

CONSISTENCY_COLUMN_CORNER = "Curva"
CONSISTENCY_COLUMN_LAPS = "Voltas"
CONSISTENCY_COLUMN_BRAKING_STD = "σ frenagem (m)"
CONSISTENCY_COLUMN_SPEED_STD = "σ V mín (km/h)"
CONSISTENCY_COLUMN_THROTTLE_STD = "σ acelerador (m)"
CONSISTENCY_COLUMN_TIME_LOST = "Perda (s/volta)"
CONSISTENCY_COLUMN_PATTERN = "Padrão"

CONSISTENCY_PATTERN_DRIFT = "deriva"
CONSISTENCY_PATTERN_SCATTER = "dispersão"
CONSISTENCY_PATTERN_NONE = "—"
CONSISTENCY_TOOLTIP_PATTERN = (
    "Deriva: o ponto de frenagem anda de forma constante ao longo do stint. "
    "Normalmente é estado de pneu ou de combustível mudando, não pilotagem "
    "irregular.\n\n"
    "Dispersão: o ponto varia sem direção definida — aí sim é repetibilidade."
)
CONSISTENCY_TOOLTIP_TIME_LOST = (
    "Média do tempo de passagem menos o melhor tempo do próprio piloto naquele "
    "trecho. É medido nas curvas de tempo, não estimado a partir da velocidade "
    "de ápice."
)

#: What the lap-by-lap plot shows: the full name, on its axis and for screen
#: readers, and the chip, worded like the table's columns. Both carry the unit.
CONSISTENCY_METRIC_BRAKING = "Ponto de frenagem (m)"
CONSISTENCY_METRIC_SPEED = "Velocidade mínima (km/h)"
CONSISTENCY_METRIC_THROTTLE = "Retomada do acelerador (m)"
CONSISTENCY_CHIP_BRAKING = "Frenagem (m)"
CONSISTENCY_CHIP_SPEED = "V mín (km/h)"
CONSISTENCY_CHIP_THROTTLE = "Acelerador (m)"
CONSISTENCY_UNIT_M = "m"
CONSISTENCY_UNIT_KMH = "km/h"
CONSISTENCY_METRIC_NAME = "Medida no gráfico volta a volta"
CONSISTENCY_STINT_NAME = "Stint"
CONSISTENCY_STINT_TOOLTIP = "Voltas {first} a {last}. A consistência é medida dentro de um stint."
CONSISTENCY_PLOT_AXIS_LAP = "Volta"
CONSISTENCY_PLOT_TITLE = "{corner} · média {mean} {unit} · σ {std} {unit}"
CONSISTENCY_PLOT_EMPTY = "Selecione uma curva para ver volta a volta."
CONSISTENCY_LEGEND_MEAN = "média"
CONSISTENCY_LEGEND_BAND = "±1σ"

# --- Export -----------------------------------------------------------------
MENU_EXPORT = "&Exportar"
ACTION_EXPORT_PNG = "Gráficos em &PNG..."
ACTION_EXPORT_CSV = "Dados da volta em &CSV..."
ACTION_EXPORT_CORNERS_CSV = "Tabela de c&urvas em CSV..."
ACTION_EXPORT_PDF = "&Relatório em PDF..."

DIALOG_EXPORT_PNG_TITLE = "Salvar gráficos"
DIALOG_EXPORT_CSV_TITLE = "Salvar dados da volta"
DIALOG_EXPORT_CORNERS_TITLE = "Salvar tabela de curvas"
DIALOG_EXPORT_PDF_TITLE = "Salvar relatório"
DIALOG_PNG_FILTER = "Imagem PNG (*.png)"
DIALOG_PDF_FILTER = "Documento PDF (*.pdf)"
#: Two dialects, because a CSV is opened by two very different things. The
#: first is what pandas, R and every other tool expect; the second is what a
#: Brazilian or Italian Excel opens correctly on a double click.
DIALOG_CSV_FILTER = "CSV padrão (*.csv);;CSV para Excel pt-BR (*.csv)"
DIALOG_CSV_FILTER_EXCEL = "CSV para Excel pt-BR (*.csv)"

STATUS_EXPORTING = "Exportando..."
STATUS_EXPORTED = "Salvo em {path}"
#: The dialog's sentence; the cause carries the next step.
ERR_EXPORT_FAILED = "Não foi possível salvar {name}: {cause}"
EXPORT_CAUSE_PERMISSION = (
    "a pasta não permite gravação, ou o arquivo está aberto em outro programa. "
    "Feche o arquivo (no Excel ou no leitor de PDF) ou escolha outra pasta, e "
    "exporte de novo."
)
EXPORT_CAUSE_DISK_FULL = (
    "não há espaço livre no disco. Libere espaço ou escolha outro disco, e "
    "exporte de novo."
)
EXPORT_CAUSE_NO_FOLDER = (
    "a pasta escolhida não existe mais. Escolha outra pasta e exporte de novo."
)
EXPORT_CAUSE_UNEXPECTED = (
    "erro inesperado ao gerar o arquivo. Exporte de novo; se repetir, o "
    "detalhe técnico fica no log do aplicativo."
)
#: scripts/export_session.py, when no lap of the file can be analysed.
EXPORT_NO_ANALYSABLE_LAP = (
    "Nenhuma volta desta sessão tem dados suficientes para ser analisada. "
    "Escolha outro arquivo."
)
ERR_EXPORT_NO_LAP = (
    "Nada para exportar: nenhuma volta está aberta. Escolha uma sessão em "
    "Sessões (Ctrl+1) e exporte de novo."
)

# --- CSV column headers -----------------------------------------------------
CSV_DISTANCE = "distancia_m"
CSV_ELAPSED = "tempo_s"
CSV_SPEED = "velocidade_kmh"
CSV_THROTTLE = "acelerador_pct"
CSV_BRAKE = "freio_pct"
CSV_STEERING = "volante_pct"
CSV_GEAR = "marcha"
CSV_RPM = "motor_rpm"
CSV_LATERAL_G = "aceleracao_lateral_g"
CSV_LONGITUDINAL_G = "aceleracao_longitudinal_g"
CSV_DELTA = "delta_s"

CSV_CORNER = "curva"
CSV_CORNER_APEX = "apice_m"
CSV_CORNER_MIN_SPEED = "v_min_kmh"
CSV_CORNER_ENTRY_SPEED = "v_entrada_kmh"
CSV_CORNER_BRAKING = "frenagem_m"
CSV_CORNER_TRAIL = "trail_m"
CSV_CORNER_COASTING = "inercia_s"
CSV_CORNER_DELTA = "delta_s"
CSV_CORNER_SPEED_DELTA = "delta_v_min_kmh"
CSV_CORNER_BEST_LAP = "melhor_volta"
CSV_CORNER_GAIN = "a_ganhar_s"

CSV_CONSISTENCY_CORNER = "curva"
CSV_CONSISTENCY_LAPS = "voltas"
CSV_CONSISTENCY_BRAKING_STD = "sigma_frenagem_m"
CSV_CONSISTENCY_SPEED_STD = "sigma_v_min_kmh"
CSV_CONSISTENCY_THROTTLE_STD = "sigma_acelerador_m"
CSV_CONSISTENCY_TIME_LOST = "perda_s_por_volta"
CSV_CONSISTENCY_PATTERN = "padrao"

# --- PDF report -------------------------------------------------------------
PDF_TITLE = "Relatório de sessão"
PDF_SUBTITLE = "{track} · {car} · {session} · {date}"
PDF_SECTION_LAP = "Volta analisada"
PDF_SECTION_CHARTS = "Traçados"
PDF_SECTION_CORNERS = "Curva a curva"
PDF_SECTION_CONSISTENCY = "Consistência do stint"
PDF_SECTION_NOTES = "Como estes números foram obtidos"

PDF_LAP_LINE = "Volta {number} · {time} · {length:.0f} m · {n_corners} curvas"
PDF_COMPARISON_LINE = "Referência: {reference} · diferença {gap} s"

#: Column headers for the PDF only.
#:
#: The report is set in Helvetica, whose standard encoding is WinAnsi, and
#: WinAnsi has no Greek: a "σ" comes out as "s" and a "Δ" as "D", which turns
#: "σ frenagem" into "s frenagem" and "Δt" into "D t". Embedding a Unicode font
#: to print two glyphs would add a font file to the repository for no gain, so
#: the report spells the words instead. The screen keeps the symbols.
PDF_COLUMN_DELTA = "Dif. t (s)"
PDF_COLUMN_BRAKING_STD = "Desvio frenagem (m)"
PDF_COLUMN_SPEED_STD = "Desvio V mín (km/h)"
PDF_CONSISTENCY_SUMMARY = (
    "{n_laps} voltas · mediana {median} · desvio dos tempos {std:.3f} s · "
    "{gain:.2f} s/volta disponíveis"
)
PDF_IDEAL_LINE = (
    "Volta ideal {time} ({gain} s abaixo da melhor real), com {n_laps} voltas "
    "contribuindo."
)
PDF_GG_LINE = (
    "Envelope de aderência: {lateral:.2f} g lateral, {braking:.2f} g de "
    "frenagem, {acceleration:.2f} g de tração · {fill:.0%} preenchido · "
    "{transitions:.0%} de transições com os dois eixos carregados."
)
PDF_NO_CONSISTENCY = "Voltas insuficientes no stint para medir consistência."
PDF_FOOTER = "LMU Telemetry Analyzer · gerado em {generated} · 100% offline"

#: Reproduced in every report, because a target that is not achievable must not
#: be read as one that is.
PDF_NOTE_IDEAL = (
    "A volta ideal é costurada com o melhor trecho de cada volta. A velocidade "
    "de saída de um trecho condiciona a entrada no seguinte, então o alvo não "
    "é garantidamente possível."
)
PDF_NOTE_DISTANCE = (
    "A distância é reconstruída integrando a velocidade a 100 Hz e reescalada "
    "para fechar no comprimento conhecido da pista. Toda comparação entre "
    "voltas acontece no domínio da distância, nunca no do tempo."
)
PDF_NOTE_ACCELERATION = (
    "Os canais 'G Force Lat' e 'G Force Long' do arquivo estão trocados entre "
    "si e negados; a correção é aplicada na ingestão e foi verificada contra "
    "dV/dt e contra a assimetria das rodas."
)

# --- Anonymisation ----------------------------------------------------------
ANON_TITLE = "ANONIMIZAÇÃO DE SESSÃO"
ANON_SOURCE = "Origem"
ANON_DESTINATION = "Destino"
ANON_FIELD_REPLACED = "{key}: {before} → {after}"
ANON_CELLS_SCRUBBED = "{n} outras células continham o nome e foram substituídas"
ANON_NOTHING_FOUND = "Nenhuma ocorrência residual do nome no restante do arquivo."
ANON_DONE = "Arquivo anonimizado gravado. O original não foi tocado."
ANON_REFUSE_OVERWRITE = (
    "O destino já existe: {path}. Use --force para substituí-lo. O arquivo de "
    "origem nunca é modificado."
)
ANON_SAME_PATH = (
    "Origem e destino são o mesmo arquivo. A anonimização sempre grava um "
    "arquivo novo."
)

# --- Panels -----------------------------------------------------------------
MENU_PANELS = "&Painéis"
DOCK_CORNERS = "Curvas"
DOCK_CONSISTENCY = "Consistência"
DOCK_LAPS = "Voltas"
DOCK_DETAIL = "Curva selecionada"
TOOLBAR_MAIN = "Barra de ferramentas"
TOOLBAR_HEADER = "Resumo da sessão"
#: Short forms for the toolbar, where the menu's full wording would push the
#: last buttons into the overflow menu. The menu keeps the full text.
TOOLBAR_COMPARE_BEST = "Melhor da sessão"
TOOLBAR_COMPARE_PINNED = "Volta fixada"
TOOLBAR_COMPARE_IDEAL = "Volta ideal"
TOOLBAR_PIN = "Fixar referência"
TOOLBAR_AXIS_DISTANCE = "Eixo: distância"
TOOLBAR_AXIS_TIME = "Eixo: tempo"
TOOLBAR_EXPORT_PNG = "Exportar PNG"
TOOLBAR_EXPORT_PDF = "Exportar PDF"
ACTION_RESET_LAYOUT = "&Restaurar layout padrão"
STATUS_LAYOUT_RESET = "Layout padrão restaurado"

WARN_COMPARE_DIFFERENT_TRACK = (
    "As duas voltas são de pistas diferentes ({track_a} e {track_b}). "
    "Comparar em distância exigiria que percorressem o mesmo traçado, então a "
    "comparação foi desativada."
)
WARN_COMPARE_DIFFERENT_CAR = (
    "As voltas comparadas são de carros diferentes ({car_a} e {car_b}). "
    "O delta-t continua válido, mas a diferença vem do carro tanto quanto da "
    "pilotagem."
)

# --- Import and catalog (scripts/import_session.py) -------------------------
IMPORT_TITLE = "IMPORTAÇÃO DE SESSÕES"
IMPORT_DONE = "{n_imported} importadas, {n_cached} já em cache, {n_failed} com falha"
IMPORT_FAILED = "FALHA em {name}: {detail}"
IMPORT_NOTHING_FOUND = "Nenhum arquivo .duckdb encontrado em {folder}"

CATALOG_TITLE = "CATÁLOGO HISTÓRICO"
CATALOG_LOCATION = "Banco"
CATALOG_CACHE = "Cache"
CATALOG_EMPTY = "O catálogo está vazio. Importe uma sessão primeiro."
CATALOG_STATS = (
    "{tracks} pistas · {sessions} sessões · {laps} voltas "
    "({comparable_laps} comparáveis) · {corners} curvas nomeadas"
)
CATALOG_SECTION_SESSIONS = "SESSÕES IMPORTADAS"
CATALOG_SECTION_BEST = "MELHOR VOLTA POR PISTA E CARRO"
CATALOG_SECTION_TRACKS = "PISTAS"
CATALOG_TRACK_LENGTH_UNKNOWN = "comprimento desconhecido"

# --- Channels ---------------------------------------------------------------
WARN_UNKNOWN_CHANNEL_FORMAT = (
    "A tabela '{table}' tem um formato de colunas desconhecido ({columns}) "
    "e será ignorada."
)
WARN_CHANNEL_WITHOUT_TABLE = (
    "O canal '{channel}' aparece no catálogo mas não tem tabela de dados."
)
WARN_TABLE_WITHOUT_CATALOG = (
    "A tabela '{table}' tem dados mas não aparece no catálogo de canais. "
    "Frequência e unidade são desconhecidas."
)

# --- Units ------------------------------------------------------------------
WARN_UNKNOWN_UNIT = (
    "Unidade '{unit}' (canal '{channel}') não reconhecida. "
    "Os valores serão usados como estão, sem conversão."
)

# --- Time base --------------------------------------------------------------
# Shown as a banner at the top of the main window, per section 7 of the spec.
WARN_TIME_BASE_DRIFT = (
    "A base de tempo desta sessão apresentou desvio de {drift:.3f} s em relação "
    "ao relógio GPS e foi corrigida. Comparações entre voltas continuam válidas, "
    "mas verifique se houve pausa ou travamento durante a gravação."
)
WARN_TIME_BASE_NO_GPS = (
    "O canal 'GPS Time' não está disponível nesta sessão, então a base de tempo "
    "não pôde ser validada. Os tempos podem estar deslocados se o jogo travou "
    "durante a gravação."
)

# --- Schema inspection report (scripts/inspect_schema.py) -------------------
INSPECT_TITLE = "INSPEÇÃO DE SCHEMA"
INSPECT_FILE = "Arquivo"
INSPECT_SIZE = "Tamanho"
INSPECT_TABLE_COUNT = "Tabelas encontradas"
INSPECT_SECTION_TABLES = "1. TABELAS E COLUNAS"
INSPECT_SECTION_CATALOG = "2. TABELAS DE CATÁLOGO"
INSPECT_SECTION_FORMATS = "3. CLASSIFICAÇÃO DE FORMATO"
INSPECT_SECTION_DIVERGENCE = "4. DIVERGÊNCIAS EM RELAÇÃO AO SCHEMA ESPERADO"
INSPECT_SECTION_COHERENCE = "5. COERÊNCIA DO CATÁLOGO"
INSPECT_SECTION_TIMEBASE = "6. SANIDADE DA BASE DE TEMPO"
INSPECT_NO_DIVERGENCE = "Nenhuma divergência: o schema bate com o esperado."
INSPECT_MISSING_TABLES = "Esperadas mas AUSENTES ({count})"
INSPECT_EXTRA_TABLES = "Presentes mas NÃO esperadas ({count})"
INSPECT_WRONG_FORMAT = "Formato diferente do esperado ({count})"
INSPECT_UNKNOWN_FORMAT = "Formato NÃO RECONHECIDO ({count})"
INSPECT_ALL_CHANNELS_HAVE_TABLE = "Todo canal do catálogo tem tabela de dados."
INSPECT_ALL_TABLES_IN_CATALOG = "Toda tabela de dados aparece no catálogo."
INSPECT_DISTINCT_UNITS = "Unidades distintas encontradas"
INSPECT_DISTINCT_FREQUENCIES = "Frequências distintas encontradas"
INSPECT_DURATION_CONSISTENT = (
    "Durações implícitas coerentes: t[i] = i / frequency se sustenta."
)
INSPECT_DURATION_INCONSISTENT = (
    "As durações implícitas dos canais contínuos não batem entre si. "
    "Verifique abaixo se a causa é a frequência declarada (coluna INTEGER, "
    "truncada) ou uma falha real na gravação."
)
INSPECT_GPS_TIME_RANGE = "Intervalo de GPS Time"
INSPECT_GPS_TIME_MISSING = "Canal 'GPS Time' ausente: sem referência de relógio."
INSPECT_SECTION_FREQUENCY = "7. FREQUÊNCIA DECLARADA vs EMPÍRICA"
INSPECT_FREQ_ALL_EXACT = (
    "Toda frequência declarada bate com a empírica dentro da tolerância."
)
INSPECT_FREQ_TRUNCATED = (
    "Canais cuja frequência declarada está truncada ({count}). "
    "A coluna 'frequency' é INTEGER, então uma taxa real não inteira é gravada "
    "arredondada para baixo. Usar o valor declarado desloca estes canais ao "
    "longo da sessão."
)
INSPECT_DISCRETE_CHANNELS = (
    "Canais de valor discreto ({count}) - reamostragem por degrau, nunca "
    "interpolação linear"
)

# --- Format names shown in reports ------------------------------------------
FORMAT_LABEL = {
    "A": "A - contínuo simples (value)",
    "B": "B - contínuo por roda (value1..value4)",
    "C": "C - evento (ts, value)",
    "D": "D - evento por roda (ts, value1..value4)",
    "UNKNOWN": "DESCONHECIDO",
}


def session_type_label(code: str) -> str:
    """Return the Portuguese label for a session type code from the file name."""
    labels = {
        "P": SESSION_TYPE_PRACTICE,
        "Q": SESSION_TYPE_QUALIFYING,
        "R": SESSION_TYPE_RACE,
        "W": SESSION_TYPE_WARMUP,
        "T": SESSION_TYPE_TEST,
    }
    return labels.get(code.upper(), SESSION_TYPE_UNKNOWN.format(code=code))

# --- Session header ---------------------------------------------------------
HEADER_EMPTY = (
    "Nenhuma volta aberta. Escolha uma sessão em Sessões (Ctrl+1) ou importe "
    "uma (Ctrl+O)."
)
HEADER_OPENING = "Abrindo {track}..."
HEADER_FAILED = "A sessão não abriu. O motivo está no aviso acima dos gráficos."
HEADER_UNDRAWABLE = (
    "Volta {number}: dados de menos para desenhar. Escolha outra volta em "
    "Voltas (Ctrl+2)."
)
HEADER_LAP = "Volta {number}"
HEADER_REFERENCE = "Referência"
HEADER_REFERENCE_NONE = "sem comparação"
HEADER_REFERENCE_LAP = "volta {number} · {time}"
HEADER_REFERENCE_IDEAL = "volta ideal · {time}"
HEADER_DELTA = "Diferença"
HEADER_BEST = "Melhor da sessão"
HEADER_BEST_VALUE = "{time} · volta {number}"
HEADER_IDEAL = "Volta ideal"
HEADER_IDEAL_VALUE = "{time} ({gain} s)"
HEADER_SECTOR = "S{n}"
HEADER_SECTOR_TOOLTIP = "Setor {n}: {time} · melhor da sessão {best} ({gap} s)"
HEADER_SECTOR_BEST_TOOLTIP = "Setor {n}: {time} · melhor setor da sessão"
HEADER_DELTA_TOOLTIP = (
    "Tempo da volta aberta menos o da referência. Negativo: a volta aberta é "
    "mais rápida."
)

# --- Lap list ---------------------------------------------------------------
LAPS_COLUMN_LAP = "Volta"
LAPS_COLUMN_TIME = "Tempo"
LAPS_COLUMN_SECTOR = "S{n}"
LAPS_COLUMN_GAP = "Δ melhor"
LAPS_COLUMN_STATUS = "Situação"
LAPS_SUMMARY = "{n} voltas · {comparable} comparáveis · melhor {best}"
LAPS_MARK_BEST = "melhor"
LAPS_MARK_REFERENCE = "ref"
LAPS_TOOLTIP_BEST = "Melhor volta comparável da sessão"
LAPS_TOOLTIP_REFERENCE = "Volta de referência da comparação atual"
LAPS_TOOLTIP_SECTOR_BEST = "Melhor setor da sessão"
LAPS_TOOLTIP_ROW = "Clique para abrir a volta."

# --- Corner detail ----------------------------------------------------------
DETAIL_APEX = "Ápice em {distance} m · janela {start}–{end} m"
DETAIL_SECTION_LAP = CORNERS_GROUP_LAP
DETAIL_SECTION_REFERENCE = CORNERS_GROUP_REFERENCE
DETAIL_SECTION_IDEAL = CORNERS_GROUP_IDEAL
#: The card's flag on the corner the table marks: the same rule, the same mark.
DETAIL_COSTLIEST = "{mark} A curva que mais custa · {cost}"
DETAIL_MIN_SPEED = "V mín"
DETAIL_ENTRY_SPEED = "V entrada"
DETAIL_BRAKING = "Frenagem"
DETAIL_BRAKING_POINT = "Ponto de frenagem"
DETAIL_THROTTLE = "Retomada"
DETAIL_TRAIL = "Trail braking"
DETAIL_COASTING = "Inércia"
DETAIL_SPEED_DELTA = "ΔV mín"
DETAIL_TIME_DELTA = "Δt na curva"
DETAIL_GAIN = "A ganhar"
DETAIL_BEST_LAP = "Melhor volta nesta curva"
DETAIL_FLAT = "sem frenagem"
DETAIL_NOT_COMPARING = "Sem comparação ativa."
DETAIL_KMH = "{value} km/h"
DETAIL_M = "{value} m"
DETAIL_AT_M = "em {value} m"
DETAIL_S = "{value} s"
DETAIL_LAP = "volta {value}"

# --- Accessible names -------------------------------------------------------
# What a screen reader says for each main widget. The name says what it is;
# the description, where the name is not enough, says how to use it.
A11Y_LAPS_TABLE = "Voltas da sessão aberta"
A11Y_LAPS_TABLE_DESC = (
    "Uma linha por volta, na ordem pilotada. As setas escolhem a volta, que "
    "abre na hora."
)
A11Y_CORNERS_TABLE = "Curvas da volta aberta"
A11Y_CORNERS_TABLE_DESC = (
    "Uma linha por curva, na ordem da volta. As setas levam o cursor à curva; "
    "F2 renomeia a curva; Enter amplia o trecho dela nos gráficos."
)
A11Y_CONSISTENCY_TABLE = "Consistência de cada curva no stint"
A11Y_CONSISTENCY_TABLE_DESC = (
    "Da curva menos repetível para a mais. As setas escolhem a curva do "
    "gráfico volta a volta."
)
A11Y_CONSISTENCY_PLOT = "Gráfico volta a volta da curva escolhida"
A11Y_CHART = "Gráficos da volta"
A11Y_CHART_DESC = (
    "As setas movem o cursor 10 m, ou 100 m com Shift; Page Up e Page Down "
    "pulam de curva em curva; Home e End vão ao início e ao fim da volta."
)
A11Y_CHART_ROW = "Gráfico: {row}"
A11Y_MAP = "Traçado da volta"
A11Y_GG = "Diagrama g-g da volta"
A11Y_DETAIL = "Cartão da curva selecionada"
A11Y_DETAIL_DESC = "{title}. {subtitle}"
A11Y_HEADER = "Resumo da volta aberta"
A11Y_HEADER_ITEM = "{caption}: {value}"
