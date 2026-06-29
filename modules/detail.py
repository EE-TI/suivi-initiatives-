"""
Pages Détail — Idéation / Développement / Acceptations.
Renderer générique paramétré par phase.
"""
import streamlit as st
import pandas as pd
from modules import (
    badge_phase, fmt_date, fmt_money, parse_multi, to_excel_bytes
)

CONFIGS = {
    "ideation": {
        "title":   "📋 Détail — Idéation",
        "phase":   "Nouvelle opportunité",
        "desc":    "Nouvelles opportunités identifiées — à explorer et qualifier.",
        "color":   "#1565c0",
        "icon":    "💡",
    },
    "developpement": {
        "title":   "📋 Détail — Développement",
        "phase":   "En développement",
        "desc":    "Appels d'offre en cours de production à partir des idéations qualifiées.",
        "color":   "#f57f17",
        "icon":    "🎯",
    },
    "acceptations": {
        "title":   "📋 Détail — Acceptations",
        "phase":   "Accepté / En lancement",
        "desc":    "Propositions remportées — projets en lancement.",
        "color":   "#2e7d32",
        "icon":    "✅",
    },
}


def _card(row: pd.Series, color: str) -> str:
    themes    = ", ".join(parse_multi(row.get("Thématiques / Sujets", ""))) or "—"
    types_p   = ", ".join(parse_multi(row.get("Type de proposition", ""))) or "—"
    collabs   = ", ".join(parse_multi(row.get("Collaborateurs internes", ""))) or "—"
    phase     = str(row.get("Statut (phase)", ""))
    titre     = str(row.get("Titre", "—"))
    lead      = str(row.get("Lead actuel", "—"))
    partenaire = str(row.get("Partenaire financier", "—"))
    programme  = str(row.get("Nom du programme de financement") or "—")
    contact    = str(row.get("Contact bailleur") or "—")
    palier     = str(row.get("Palier gouvernemental") or "—")
    montant_v  = fmt_money(row.get("Montant envisagé"))
    montant_c  = fmt_money(row.get("Montant confirmé"))
    notes      = str(row.get("Commentaires / Notes") or "")

    pc  = "✅" if row.get("Prise de contact effectué") else "☐"
    pe  = "✅" if row.get("Proposition envoyée") else "☐"
    pa  = "✅" if row.get("Proposition accepté") else "☐"

    date_id   = fmt_date(row.get("Identification de l'opportunité"))
    date_deb  = fmt_date(row.get("Date de début du financement"))
    date_fin  = fmt_date(row.get("Date de fin du financement"))
    date_lim  = fmt_date(row.get("Date limite de dépôt"))

    notes_html = (
        f"<p style='color:#6c757d;font-size:0.86em;margin-top:10px'>📝 {notes}</p>"
        if notes and notes != "nan" else ""
    )

    return f"""
<div style='border-left:4px solid {color};background:#fafbfc;
            border-radius:6px;padding:14px 18px;margin-bottom:4px'>
  <div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>
    <div>
      <p style='margin:3px 0'><strong>Lead :</strong> {lead}</p>
      <p style='margin:3px 0'><strong>Partenaire :</strong> {partenaire}</p>
      <p style='margin:3px 0'><strong>Palier :</strong> {palier}</p>
      <p style='margin:3px 0'><strong>Programme :</strong> {programme}</p>
      <p style='margin:3px 0'><strong>Contact bailleur :</strong> {contact}</p>
      <p style='margin:3px 0'><strong>Thématiques :</strong> {themes}</p>
      <p style='margin:3px 0'><strong>Type :</strong> {types_p}</p>
      <p style='margin:3px 0'><strong>Collaborateurs :</strong> {collabs}</p>
    </div>
    <div>
      <p style='margin:3px 0'><strong>Montant envisagé :</strong> {montant_v}</p>
      <p style='margin:3px 0'><strong>Montant confirmé :</strong> {montant_c}</p>
      <p style='margin:3px 0'><strong>Date identification :</strong> {date_id}</p>
      <p style='margin:3px 0'><strong>Début financement :</strong> {date_deb}</p>
      <p style='margin:3px 0'><strong>Fin financement :</strong> {date_fin}</p>
      <p style='margin:3px 0'><strong>Limite dépôt :</strong> {date_lim}</p>
      <p style='margin:6px 0'>{pc} Prise de contact &nbsp;&nbsp;
                              {pe} Proposition envoyée &nbsp;&nbsp;
                              {pa} Accepté</p>
    </div>
  </div>
  {notes_html}
</div>"""


def render(df: pd.DataFrame, page_key: str) -> None:
    cfg = CONFIGS[page_key]
    st.title(cfg["title"])
    st.caption(cfg["desc"])

    phase_df = df[df["Statut (phase)"] == cfg["phase"]] if "Statut (phase)" in df.columns else df

    total = len(phase_df)
    pc_count = int(phase_df.get("Prise de contact effectué", pd.Series(dtype=bool)).astype(bool).sum()) if not phase_df.empty else 0
    pe_count = int(phase_df.get("Proposition envoyée", pd.Series(dtype=bool)).astype(bool).sum()) if not phase_df.empty else 0

    m1, m2, m3 = st.columns(3)
    m1.metric(f"{cfg['icon']} Initiatives dans cette phase", total)
    if page_key in ("developpement", "acceptations"):
        m2.metric("📞 Prise de contact", pc_count)
        m3.metric("📨 Propositions envoyées", pe_count)

    st.markdown("---")

    kw = st.text_input("🔍 Recherche (titre, partenaire, thématique, notes)",
                       key=f"kw_{page_key}")
    if kw:
        mask = pd.Series(False, index=phase_df.index)
        for col in ["Titre", "Partenaire financier", "Thématiques / Sujets",
                    "Commentaires / Notes", "Lead actuel"]:
            if col in phase_df.columns:
                mask |= phase_df[col].astype(str).str.contains(kw, case=False, na=False)
        phase_df = phase_df[mask]

    st.caption(f"**{len(phase_df)}** initiative(s) affichée(s)")

    if phase_df.empty:
        st.info("Aucune initiative dans cette phase.")
        return

    for _, row in phase_df.iterrows():
        titre  = str(row.get("Titre", "Sans titre"))
        lead   = str(row.get("Lead actuel", ""))
        pe     = "📨" if row.get("Proposition envoyée") else ""
        pa     = "✅" if row.get("Proposition accepté") else ""

        label = f"{cfg['icon']} {titre}  —  {lead}  {pe}{pa}"
        with st.expander(label):
            st.markdown(_card(row, cfg["color"]), unsafe_allow_html=True)

    st.markdown("---")

    export_df = phase_df.copy()
    for col in ["Identification de l'opportunité", "Date de début du financement",
                "Date de fin du financement", "Date limite de dépôt"]:
        if col in export_df.columns:
            export_df[col] = export_df[col].apply(
                lambda v: v.date() if pd.notna(v) and hasattr(v, "date") else v
            )
    st.download_button(
        "📥 Exporter cette liste en Excel",
        data=to_excel_bytes(export_df),
        file_name=f"initiatives_{page_key}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"dl_{page_key}",
    )
