"""
Tableau de bord principal — KPI cards + pipeline + archivés.
"""
import streamlit as st
import pandas as pd
from modules import calc_kpis, fmt_money


def _kpi_item(icon: str, label: str, sublabel: str, value: int | str) -> str:
    return f"""
<div class="kpi-item">
  <div class="kpi-item-icon">{icon}</div>
  <div class="kpi-item-label">
    <strong>{label}</strong>
    <small>{sublabel}</small>
  </div>
  <div class="kpi-item-value">{value}</div>
</div>"""


def render(df: pd.DataFrame) -> None:
    st.title("🏠 Tableau de bord — KPIs & Capacités")

    if df.empty:
        st.warning(
            "Aucune donnée. Utilisez **Ajuster les données** pour ajouter des initiatives "
            "ou **Importer** un fichier Excel/CSV."
        )

    k = calc_kpis(df)

    # ── 3 colonnes de KPI cards ──────────────────────────────────────────
    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:
        st.markdown(f"""
<div class="kpi-section">
  <div class="kpi-section-title">💡 Idéation</div>
  <div class="kpi-section-sub">Capacité à générer et identifier des opportunités</div>
  {_kpi_item("💡", "Initiatives créées", "Nouvelle opportunité", k["initiatives"])}
</div>
""", unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
<div class="kpi-section">
  <div class="kpi-section-title">🎯 Développement</div>
  <div class="kpi-section-sub">Capacité à structurer et formuler des propositions crédibles</div>
  {_kpi_item("🎯", "Opportunités activées", "En dév. + prise de contact", k["opportunites"])}
  {_kpi_item("📨", "Propositions déposées", "Proposition envoyée = Oui", k["propositions"])}
</div>
""", unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
<div class="kpi-section">
  <div class="kpi-section-title">✅ Concrétisation</div>
  <div class="kpi-section-sub">Capacité à faire accepter et lancer des projets</div>
  {_kpi_item("✅", "Projets acceptés", "Accepté / En lancement", k["acceptes"])}
</div>
""", unsafe_allow_html=True)

    # ── Pipeline ─────────────────────────────────────────────────────────
    st.markdown(f"""
<div class="pipeline-wrap" style="margin-top:20px">
  <div class="pipeline-labels">
    <div class="pipeline-label" style="background:#546e7a">Entrées</div>
    <div class="pipeline-label" style="background:#1565c0">Développement</div>
    <div class="pipeline-label" style="background:#2e7d32">Acceptés</div>
  </div>
  <div style="display:grid;grid-template-columns:1fr auto 1fr auto 1fr;
              align-items:center;padding:18px 32px;background:white">
    <div style="text-align:center;font-size:2em;font-weight:700;color:#1a2744">
      {k["initiatives"]}
    </div>
    <div style="color:#b0b8c8;font-size:1.6em;padding:0 16px">⟶</div>
    <div style="text-align:center;font-size:2em;font-weight:700;color:#1565c0">
      {k["opportunites"]}
    </div>
    <div style="color:#b0b8c8;font-size:1.6em;padding:0 16px">⟶</div>
    <div style="text-align:center;font-size:2em;font-weight:700;color:#2e7d32">
      {k["acceptes"]}
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Montants ─────────────────────────────────────────────────────────
    if k["montant_vise"] or k["montant_confirme"]:
        ma, mb = st.columns(2)
        ma.metric("💰 Montant total visé", fmt_money(k["montant_vise"]))
        mb.metric("🏆 Montant total confirmé", fmt_money(k["montant_confirme"]))

    # ── Projets archivés ─────────────────────────────────────────────────
    st.markdown(f"""
<div class="archive-card" style="margin-top:8px">
  <div style="font-size:1.05em;font-weight:700;color:#546e7a">
    📦 Projets Archivés
  </div>
  <div class="archive-item">
    <span>📦</span>
    <strong style="margin-right:6px">{k["archives"]}</strong> projets archivés
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Tableau de synthèse ───────────────────────────────────────────────
    if not df.empty:
        st.markdown("---")
        st.subheader("Synthèse par Lead")
        if "Lead actuel" in df.columns and "Statut (phase)" in df.columns:
            pivot = (
                df.groupby(["Lead actuel", "Statut (phase)"])
                .size()
                .unstack(fill_value=0)
                .reset_index()
            )
            st.dataframe(pivot, use_container_width=True, hide_index=True)
