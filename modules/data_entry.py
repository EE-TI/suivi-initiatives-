"""
Saisie manuelle et import de données.
"""
import datetime
import streamlit as st
import pandas as pd
from modules import (
    ALL_COLUMNS, PHASES, BOOL_FIELDS, DATE_FIELDS, MONEY_FIELDS,
    save_data, import_file, load_data, parse_multi, get_all_themes
)

PALIERS = ["", "Fédéral", "Provincial", "Municipal", "Privé"]
TYPES_PROP = [
    "Service aux entreprises",
    "Programmation",
    "Intervention (Voix des affaires)",
]


def _empty_row() -> dict:
    return {col: None for col in ALL_COLUMNS}


def _form(prefill: dict | None = None, edit_idx: int | None = None) -> None:
    """Formulaire de saisie / modification d'une initiative."""
    p = prefill or _empty_row()
    is_edit = edit_idx is not None
    title = "✏️ Modifier l'initiative" if is_edit else "➕ Nouvelle initiative"

    with st.form(key="form_initiative", clear_on_submit=not is_edit):
        st.subheader(title)

        col1, col2 = st.columns(2)

        with col1:
            titre = st.text_input("Titre *", value=str(p.get("Titre") or ""))
            statut = st.selectbox(
                "Statut (phase) *", PHASES,
                index=PHASES.index(p["Statut (phase)"])
                if p.get("Statut (phase)") in PHASES else 0,
            )
            existing_themes = get_all_themes(st.session_state.df)
            themes_input = st.text_input(
                "Thématiques / Sujets",
                value=str(p.get("Thématiques / Sujets") or ""),
                help="Séparez par ; (ex: IA;Main-d'œuvre;Exportation)",
            )
            types_val = parse_multi(p.get("Type de proposition", ""))
            types_sel = st.multiselect(
                "Type de proposition", TYPES_PROP,
                default=[t for t in types_val if t in TYPES_PROP],
            )
            partenaire = st.text_input(
                "Partenaire financier", value=str(p.get("Partenaire financier") or "")
            )
            lead = st.text_input(
                "Lead actuel", value=str(p.get("Lead actuel") or "")
            )
            collabs = st.text_input(
                "Collaborateurs internes",
                value=str(p.get("Collaborateurs internes") or ""),
                help="Séparez par ;",
            )

        with col2:
            palier = st.selectbox(
                "Palier gouvernemental", PALIERS,
                index=PALIERS.index(p.get("Palier gouvernemental", ""))
                if p.get("Palier gouvernemental") in PALIERS else 0,
            )
            programme = st.text_input(
                "Nom du programme de financement",
                value=str(p.get("Nom du programme de financement") or ""),
            )
            contact = st.text_input(
                "Contact bailleur", value=str(p.get("Contact bailleur") or "")
            )
            montant_v = st.number_input(
                "Montant envisagé ($)", min_value=0.0, step=1000.0,
                value=float(p["Montant envisagé"]) if p.get("Montant envisagé") else 0.0,
            )
            montant_c = st.number_input(
                "Montant confirmé ($)", min_value=0.0, step=1000.0,
                value=float(p["Montant confirmé"]) if p.get("Montant confirmé") else 0.0,
            )

        st.markdown("**Suivi**")
        bc1, bc2, bc3 = st.columns(3)
        pc = bc1.checkbox(
            "Prise de contact effectué",
            value=bool(p.get("Prise de contact effectué", False)),
        )
        pe = bc2.checkbox(
            "Proposition envoyée",
            value=bool(p.get("Proposition envoyée", False)),
        )
        pa = bc3.checkbox(
            "Proposition accepté",
            value=bool(p.get("Proposition accepté", False)),
        )

        st.markdown("**Dates**")
        d1, d2, d3, d4 = st.columns(4)

        def _to_date(val):
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return None
            if hasattr(val, "date"):
                return val.date()
            return val

        date_id  = d1.date_input("Date d'identification",
                                  value=_to_date(p.get("Identification de l'opportunité")))
        date_deb = d2.date_input("Début financement",
                                  value=_to_date(p.get("Date de début du financement")))
        date_fin = d3.date_input("Fin financement",
                                  value=_to_date(p.get("Date de fin du financement")))
        date_lim = d4.date_input("Limite dépôt",
                                  value=_to_date(p.get("Date limite de dépôt")))

        notes = st.text_area(
            "Commentaires / Notes",
            value=str(p.get("Commentaires / Notes") or ""),
            height=80,
        )

        submitted = st.form_submit_button(
            "💾 Enregistrer" if is_edit else "➕ Ajouter",
            type="primary",
        )

        if submitted:
            if not titre.strip():
                st.error("Le titre est obligatoire.")
                return

            new_row = {
                "Titre":                            titre.strip(),
                "Statut (phase)":                   statut,
                "Thématiques / Sujets":             themes_input.strip(),
                "Type de proposition":              ";".join(types_sel),
                "Partenaire financier":             partenaire.strip(),
                "Lead actuel":                      lead.strip(),
                "Collaborateurs internes":          collabs.strip(),
                "Identification de l'opportunité":  pd.Timestamp(date_id) if date_id else None,
                "Palier gouvernemental":            palier,
                "Nom du programme de financement":  programme.strip(),
                "Contact bailleur":                 contact.strip(),
                "Montant envisagé":                 montant_v if montant_v > 0 else None,
                "Prise de contact effectué":        pc,
                "Proposition envoyée":              pe,
                "Proposition accepté":              pa,
                "Montant confirmé":                 montant_c if montant_c > 0 else None,
                "Commentaires / Notes":             notes.strip(),
                "Date de début du financement":     pd.Timestamp(date_deb) if date_deb else None,
                "Date de fin du financement":       pd.Timestamp(date_fin) if date_fin else None,
                "Date limite de dépôt":             pd.Timestamp(date_lim) if date_lim else None,
            }

            df = st.session_state.df.copy()
            if is_edit and edit_idx is not None:
                for k, v in new_row.items():
                    df.at[edit_idx, k] = v
            else:
                new_df = pd.DataFrame([new_row])
                df = pd.concat([df, new_df], ignore_index=True)

            st.session_state.df = df
            save_data(df)
            st.session_state.show_form = False
            st.session_state.edit_idx = None
            st.success("✅ Initiative enregistrée.")
            st.rerun()


def render_form() -> None:
    """Affiche le formulaire d'ajout/modification."""
    edit_idx = st.session_state.get("edit_idx")
    prefill = None
    if edit_idx is not None:
        prefill = st.session_state.df.iloc[edit_idx].to_dict()

    _form(prefill=prefill, edit_idx=edit_idx)

    if st.button("✖ Annuler", key="cancel_form"):
        st.session_state.show_form = False
        st.session_state.edit_idx = None
        st.rerun()


def render_import() -> None:
    """Section import de fichier Excel/CSV."""
    st.subheader("📂 Importer depuis un fichier")
    st.caption(
        "Importez un export Excel ou CSV depuis Microsoft List ou un autre outil. "
        "Les colonnes reconnues seront alignées automatiquement."
    )

    uploaded = st.file_uploader(
        "Sélectionner un fichier", type=["xlsx", "xls", "csv"],
        key="file_importer"
    )
    if uploaded is None:
        return

    mode = st.radio(
        "Mode d'import",
        ["Remplacer toutes les données", "Fusionner (ajouter les nouvelles lignes)"],
        key="import_mode",
    )

    if st.button("📥 Importer", type="primary", key="btn_import"):
        df_new = import_file(uploaded)
        if df_new is None:
            return

        if mode == "Remplacer toutes les données":
            st.session_state.df = df_new
        else:
            existing = st.session_state.df
            titres_existing = set(existing["Titre"].dropna().str.strip().tolist())
            if "Titre" in df_new.columns:
                df_new = df_new[~df_new["Titre"].str.strip().isin(titres_existing)]
            st.session_state.df = pd.concat([existing, df_new], ignore_index=True)

        save_data(st.session_state.df)
        st.success(f"✅ Import réussi — {len(df_new)} ligne(s) importée(s).")
        st.rerun()
