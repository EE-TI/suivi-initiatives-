"""
Suivi des initiatives & impact — Chambre de commerce
Application Streamlit principale
"""
import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from modules import (
    DATE_COLS_OPTIONS, PERIOD_OPTIONS, PHASES,
    apply_filters, calc_kpis, get_all_leads, get_all_themes,
    load_data, save_data, to_excel_bytes, parse_multi,
)
from modules import dashboard as dash_mod
from modules import detail as detail_mod
from modules import data_entry as entry_mod

# ---------------------------------------------------------------------------
# Configuration page
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Suivi Initiatives & Impact",
    page_icon="🏛",
    layout="wide",
    initial_sidebar_state="expanded",
)

css_path = Path(__file__).parent / "assets" / "style.css"
if css_path.exists():
    with open(css_path, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "df" not in st.session_state:
    st.session_state.df = load_data()
if "show_form" not in st.session_state:
    st.session_state.show_form = False
if "show_import" not in st.session_state:
    st.session_state.show_import = False
if "edit_idx" not in st.session_state:
    st.session_state.edit_idx = None


# ---------------------------------------------------------------------------
# Page KPIs & Capacités
# ---------------------------------------------------------------------------
def render_kpis_capacites(df: pd.DataFrame) -> None:
    st.title("📊 KPIs & Capacités")
    k = calc_kpis(df)

    taux_conv   = f"{k['opportunites']/k['initiatives']*100:.0f} %" if k["initiatives"] else "—"
    taux_depot  = f"{k['propositions']/k['opportunites']*100:.0f} %" if k["opportunites"] else "—"
    taux_succes = f"{k['acceptes']/k['propositions']*100:.0f} %"     if k["propositions"] else "—"

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("💡 Initiatives",      k["initiatives"])
    r2.metric("🎯 Opp. activées",    k["opportunites"],  delta=taux_conv)
    r3.metric("📨 Prop. déposées",   k["propositions"],  delta=taux_depot)
    r4.metric("✅ Acceptées",        k["acceptes"],      delta=taux_succes)

    st.markdown("---")
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Entonnoir de conversion")
        fig = go.Figure(go.Funnel(
            y=["Initiatives", "Opp. activées", "Prop. déposées", "Acceptées"],
            x=[k["initiatives"], k["opportunites"], k["propositions"], k["acceptes"]],
            textinfo="value+percent initial",
            marker={"color": ["#546e7a", "#1565c0", "#0288d1", "#2e7d32"]},
        ))
        fig.update_layout(height=360, margin={"l": 0, "r": 0, "t": 20, "b": 0})
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.subheader("Répartition par thématique")
        if "Thématiques / Sujets" in df.columns and not df.empty:
            rows = []
            for _, row in df.iterrows():
                for t in parse_multi(row.get("Thématiques / Sujets", "")):
                    rows.append({"Thématique": t})
            if rows:
                df_t = pd.DataFrame(rows)
                counts = df_t["Thématique"].value_counts().reset_index()
                counts.columns = ["Thématique", "Nombre"]
                fig2 = px.bar(
                    counts.head(12), x="Nombre", y="Thématique", orientation="h",
                    color_discrete_sequence=["#1565c0"],
                )
                fig2.update_layout(
                    height=360,
                    margin={"l": 0, "r": 0, "t": 20, "b": 0},
                    yaxis={"categoryorder": "total ascending"},
                )
                st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.subheader("Initiatives par Lead et phase")
    if "Lead actuel" in df.columns and "Statut (phase)" in df.columns and not df.empty:
        pivot = (
            df.groupby(["Lead actuel", "Statut (phase)"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )
        melt = pivot.melt(id_vars="Lead actuel", var_name="Phase", value_name="Nb")
        fig3 = px.bar(
            melt, x="Lead actuel", y="Nb", color="Phase", barmode="stack",
            color_discrete_map={
                "Nouvelle opportunité":   "#1565c0",
                "En développement":       "#f57f17",
                "Accepté / En lancement": "#2e7d32",
                "Archivé":                "#90a4ae",
            },
        )
        fig3.update_layout(height=380, margin={"l": 0, "r": 0, "t": 20, "b": 0})
        st.plotly_chart(fig3, use_container_width=True)

    st.markdown("---")
    st.subheader("Tableau complet")
    show_cols = [c for c in [
        "Titre", "Statut (phase)", "Lead actuel", "Partenaire financier",
        "Montant envisagé", "Montant confirmé",
        "Prise de contact effectué", "Proposition envoyée", "Proposition accepté",
    ] if c in df.columns]
    st.dataframe(df[show_cols], use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        "<div style='padding:16px 0 8px 0'>"
        "<span style='font-size:1.2em;font-weight:700'>🏛 Suivi Initiatives</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    if st.button("📝 Ajuster les données", use_container_width=True, type="primary"):
        st.session_state.show_form = not st.session_state.show_form
        st.session_state.show_import = False
        st.session_state.edit_idx = None

    if st.button("📂 Importer un fichier", use_container_width=True):
        st.session_state.show_import = not st.session_state.show_import
        st.session_state.show_form = False

    if not st.session_state.df.empty:
        export_df = st.session_state.df.copy()
        for col in ["Identification de l'opportunité", "Date de début du financement",
                    "Date de fin du financement", "Date limite de dépôt"]:
            if col in export_df.columns:
                export_df[col] = export_df[col].apply(
                    lambda v: v.date() if pd.notna(v) and hasattr(v, "date") else v
                )
        st.download_button(
            "⬇️ Exporter tout (Excel)",
            data=to_excel_bytes(export_df),
            file_name=f"initiatives_{datetime.date.today()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.markdown("---")
    st.markdown("<small>Navigation</small>", unsafe_allow_html=True)

    page = st.radio(
        "",
        [
            "🏠 Tableau de bord",
            "📊 KPIs & Capacités",
            "💡 Détail — Idéation",
            "🎯 Détail — Développement",
            "✅ Détail — Acceptations",
        ],
        label_visibility="collapsed",
    )

# ---------------------------------------------------------------------------
# Formulaire / Import
# ---------------------------------------------------------------------------
if st.session_state.show_form:
    entry_mod.render_form()
    st.markdown("---")

if st.session_state.show_import:
    entry_mod.render_import()
    st.markdown("---")

# ---------------------------------------------------------------------------
# Filtres globaux
# ---------------------------------------------------------------------------
df_raw = st.session_state.df

f1, f2, f3, f4, f5 = st.columns([1, 2, 2, 2, 2])

with f1:
    period_label = st.selectbox(
        "Période", list(PERIOD_OPTIONS.keys()), index=2, key="filter_period"
    )
with f2:
    date_cols_selected = st.multiselect(
        "Dates considérées",
        options=list(DATE_COLS_OPTIONS.keys()),
        default=["Date d'identification"],
        key="filter_dates",
        help="La période s'applique sur les dates sélectionnées (logique OU)",
    )
with f3:
    themes_dispo = get_all_themes(df_raw)
    sel_themes = st.multiselect("Thématique", themes_dispo, key="filter_themes")
with f4:
    leads_dispo = get_all_leads(df_raw)
    sel_leads = st.multiselect("Équipe (Lead)", leads_dispo, key="filter_leads")
with f5:
    sel_phases = st.multiselect("Phase", PHASES, key="filter_phases")

df_filtered = apply_filters(
    df_raw,
    period_label=period_label,
    date_cols_selected=date_cols_selected,
    thematiques=sel_themes,
    phases=sel_phases,
    leads=sel_leads,
)

st.caption(
    f"**{len(df_filtered)}** initiative(s) affichée(s) "
    f"sur **{len(df_raw)}** au total"
)

# ---------------------------------------------------------------------------
# Routage
# ---------------------------------------------------------------------------
if page == "🏠 Tableau de bord":
    dash_mod.render(df_filtered)
elif page == "📊 KPIs & Capacités":
    render_kpis_capacites(df_filtered)
elif page == "💡 Détail — Idéation":
    detail_mod.render(df_filtered, "ideation")
elif page == "🎯 Détail — Développement":
    detail_mod.render(df_filtered, "developpement")
elif page == "✅ Détail — Acceptations":
    detail_mod.render(df_filtered, "acceptations")
