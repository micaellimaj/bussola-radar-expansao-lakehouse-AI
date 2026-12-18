"""Ponto de entrada do Radar de Expansão."""

import sys
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.app.componentes import (  # noqa: E402
    LOGO,
    aplicar_estilo,
    exibir_cabecalho,
    exibir_kpis,
    exibir_rodape,
)
from src.app.dados import carregar_indicadores, carregar_macro, carregar_ranking  # noqa: E402
from src.app.filtros import exibir_filtros  # noqa: E402
from src.app.views.macroeconomia import exibir_cenario_macro  # noqa: E402
from src.app.views.matriz import exibir_matriz  # noqa: E402
from src.app.views.metodologia import exibir_metodologia  # noqa: E402
from src.app.views.perfil_municipal import exibir_perfil_municipal  # noqa: E402
from src.app.views.ranking import exibir_ranking  # noqa: E402

PAGINAS = (
    "Ranking de expansão",
    "Densidade × PIB per capita",
    "Perfil municipal",
    "Cenário econômico",
    "Como o ranking funciona",
)


def main() -> None:
    st.set_page_config(
        page_title="Bússola | Radar de Expansão",
        page_icon=str(LOGO),
        layout="wide",
        initial_sidebar_state="expanded",
    )
    # Mantém os valores dos widgets de outras páginas entre navegações.
    for chave in list(st.session_state):
        if chave in {"perfil_municipio", "macro_periodo", "metodo_municipio"} or str(
            chave
        ).startswith("metodo_peso_"):
            st.session_state[chave] = st.session_state[chave]
    aplicar_estilo()
    st.sidebar.image(str(LOGO), width=140)
    st.sidebar.title("Bússola Pública")
    st.sidebar.caption("RADAR DE EXPANSÃO • LEGODADOS")
    pagina = st.sidebar.radio("Navegação", PAGINAS, key="pagina_radar")
    st.sidebar.divider()
    exibir_cabecalho()
    try:
        with st.spinner("Carregando dados do Neon..."):
            ranking = carregar_ranking()
            indicadores = carregar_indicadores()
            macro = carregar_macro()
    except Exception:
        st.error(
            "Não foi possível carregar os dados. "
            "Verifique a conexão e as permissões de leitura no banco."
        )
        st.stop()

    indicadores_filtrados, ranking_filtrado, top_n = exibir_filtros(indicadores, ranking)
    if pagina in PAGINAS[:3]:
        exibir_kpis(indicadores_filtrados, ranking_filtrado)
    else:
        st.sidebar.caption("Esta página é nacional e não sofre efeito dos filtros territoriais.")

    if pagina == PAGINAS[0]:
        exibir_ranking(ranking_filtrado, ranking, top_n)
    elif pagina == PAGINAS[1]:
        exibir_matriz(ranking, ranking_filtrado)
    elif pagina == PAGINAS[2]:
        exibir_perfil_municipal(indicadores_filtrados, ranking)
    elif pagina == PAGINAS[3]:
        exibir_cenario_macro(macro)
    else:
        exibir_metodologia(ranking, indicadores, macro)
    exibir_rodape()


if __name__ == "__main__":
    main()
