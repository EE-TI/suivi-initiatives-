"""
Utilitaires partagés : chargement, sauvegarde, calcul KPIs, filtres.
"""
import datetime
import re
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
DATA_FILE = Path(__file__).parent.parent / "data" / "initiatives.xlsx"
SHEET = "Initiatives"

PHASES = [
    "Nouvelle opportunité",
    "En développement",
    "Accepté / En lancement",
    "Archivé",
]

DATE_COLS_OPTIONS = {
    "Date d'identification": "Identification de l'opportunité",
    "Date début financement": "Date de début du financement",
    "Date fin financement":   "Date de fin du financement",
    "Date limite de dépôt":   "Date limite de dépôt",
}

PERIOD_OPTIONS = {
    "1 mois":  1,
    "3 mois":  3,
    "6 mois":  6,
    "1 an":    12,
    "Tout":    None,
}

ALL_COLUMNS = [
    "Titre",
    "Statut (phase)",
    "Thématiques / Sujets",
    "Type de proposition",
    "Partenaire financier",
    "Lead actuel",
    "Collaborateurs internes",
    "Identification de l'opportunité",
    "Palier gouvernemental",
    "Nom du programme de financement",
    "Contact bailleur",
    "Montant envisagé",
    "Prise de contact effectué",
    "Proposition envoyée",
    "Proposition accepté",
    "Montant confirmé",
    "Commentaires / Notes",
    "Date de début du financement",
    "Date de fin du financement",
    "Date limite de dépôt",
]

DATE_FIELDS = [
    "Identification de l'opportunité",
    "Date de début du financement",
    "Date de fin du financement",
    "Date limite de dépôt",
]

BOOL_FIELDS = [
    "Prise de contact effectué",
    "Proposition envoyée",
    "Proposition accepté",
]

MONEY_FIELDS = ["Montant envisagé", "Montant confirmé"]


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def parse_multi(val) -> list[str]:
    """Parse 'A;#B;#C' ou 'A;B;C' → ['A','B','C'] en nettoyant les IDs."""
    if pd.isna(val) or str(val).strip() == "":
        return []
    s = str(val)
    parts = re.split(r";#?", s)
    cleaned = []
    for p in parts:
        p = p.strip()
        p = re.sub(r"^#?\d+$", "", p)
        if p:
            cleaned.append(p)
    return cleaned


def parse_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().upper() in ("VRAI", "TRUE", "OUI", "1", "YES")
    try:
        return bool(val)
    except Exception:
        return False


def parse_money(val) -> float | None:
    if pd.isna(val) or str(val).strip() in ("", "nan"):
        return None
    s = re.sub(r"[^\d.,]", "", str(val)).replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def fmt_money(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return "—"
    try:
        return f"{float(val):,.0f} $".replace(",", " ")
    except Exception:
        return "—"


def fmt_date(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return "—"
    if isinstance(val, pd.Timestamp):
        val = val.date()
    if isinstance(val, (datetime.date, datetime.datetime)):
        mois = ["jan","fév","mar","avr","mai","jun",
                "jul","aoû","sep","oct","nov","déc"]
        return f"{val.day} {mois[val.month-1]}. {val.year}"
    return str(val)


# ---------------------------------------------------------------------------
# Chargement / Sauvegarde
# ---------------------------------------------------------------------------

def _clean_df(df: pd.DataFrame) -> pd.DataFrame:
    for col in DATE_FIELDS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in BOOL_FIELDS:
        if col in df.columns:
            df[col] = df[col].apply(parse_bool)
    for col in MONEY_FIELDS:
        if col in df.columns:
            df[col] = df[col].apply(parse_money)
    for col in ALL_COLUMNS:
        if col not in df.columns:
            df[col] = None
    return df[ALL_COLUMNS]


def load_data() -> pd.DataFrame:
    if not DATA_FILE.exists():
        return pd.DataFrame(columns=ALL_COLUMNS)
    try:
        df = pd.read_excel(DATA_FILE, sheet_name=SHEET)
        return _clean_df(df)
    except Exception as e:
        st.error(f"Erreur chargement données : {e}")
        return pd.DataFrame(columns=ALL_COLUMNS)


def save_data(df: pd.DataFrame) -> bool:
    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        with pd.ExcelWriter(DATA_FILE, engine="openpyxl") as w:
            df.to_excel(w, sheet_name=SHEET, index=False)
        return True
    except Exception as e:
        st.error(f"Erreur sauvegarde : {e}")
        return False


def import_file(uploaded) -> pd.DataFrame | None:
    """Lit un fichier uploadé (Excel ou CSV) et retourne un DataFrame nettoyé."""
    try:
        name = uploaded.name.lower()
        if name.endswith(".csv"):
            df = pd.read_csv(uploaded, sep=None, engine="python")
        else:
            df = pd.read_excel(uploaded)
        return _clean_df(df)
    except Exception as e:
        st.error(f"Erreur import : {e}")
        return None


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, sheet_name=SHEET, index=False)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Calcul KPIs
# ---------------------------------------------------------------------------

def calc_kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"initiatives": 0, "opportunites": 0,
                "propositions": 0, "acceptes": 0, "archives": 0,
                "montant_vise": 0, "montant_confirme": 0}

    s = df.get("Statut (phase)", pd.Series(dtype=str))
    pc = df.get("Prise de contact effectué", pd.Series(dtype=bool))
    pe = df.get("Proposition envoyée", pd.Series(dtype=bool))

    initiatives  = int((s == "Nouvelle opportunité").sum())
    opportunites = int(((s == "En développement") & pc.astype(bool)).sum())
    propositions = int(pe.astype(bool).sum())
    acceptes     = int((s == "Accepté / En lancement").sum())
    archives     = int((s == "Archivé").sum())

    mv = df["Montant envisagé"].dropna().sum() if "Montant envisagé" in df.columns else 0
    mc = df["Montant confirmé"].dropna().sum() if "Montant confirmé" in df.columns else 0

    return {
        "initiatives":  initiatives,
        "opportunites": opportunites,
        "propositions": propositions,
        "acceptes":     acceptes,
        "archives":     archives,
        "montant_vise": mv,
        "montant_confirme": mc,
    }


# ---------------------------------------------------------------------------
# Filtres
# ---------------------------------------------------------------------------

def apply_filters(
    df: pd.DataFrame,
    period_label: str,
    date_cols_selected: list[str],
    thematiques: list[str],
    phases: list[str],
    leads: list[str],
) -> pd.DataFrame:
    if df.empty:
        return df

    nb_mois = PERIOD_OPTIONS.get(period_label)
    if nb_mois and date_cols_selected:
        cutoff = pd.Timestamp.today() - pd.DateOffset(months=nb_mois)
        mask = pd.Series(False, index=df.index)
        for label, col in DATE_COLS_OPTIONS.items():
            if label in date_cols_selected and col in df.columns:
                mask |= df[col].notna() & (df[col] >= cutoff)
        df = df[mask]

    if thematiques:
        def has_theme(val):
            tags = parse_multi(val)
            return any(t in thematiques for t in tags)
        if "Thématiques / Sujets" in df.columns:
            df = df[df["Thématiques / Sujets"].apply(has_theme)]

    if phases and "Statut (phase)" in df.columns:
        df = df[df["Statut (phase)"].isin(phases)]

    if leads and "Lead actuel" in df.columns:
        df = df[df["Lead actuel"].isin(leads)]

    return df


def get_all_themes(df: pd.DataFrame) -> list[str]:
    themes = set()
    if "Thématiques / Sujets" in df.columns:
        for val in df["Thématiques / Sujets"].dropna():
            themes.update(parse_multi(val))
    return sorted(themes)


def get_all_leads(df: pd.DataFrame) -> list[str]:
    if "Lead actuel" not in df.columns:
        return []
    return sorted(df["Lead actuel"].dropna().unique().tolist())


# ---------------------------------------------------------------------------
# Badge HTML
# ---------------------------------------------------------------------------

def badge_phase(phase: str) -> str:
    styles = {
        "Nouvelle opportunité":    ("#e3f2fd", "#1565c0"),
        "En développement":        ("#fff8e1", "#f57f17"),
        "Accepté / En lancement":  ("#e8f5e9", "#2e7d32"),
        "Archivé":                 ("#eceff1", "#546e7a"),
    }
    bg, fg = styles.get(phase, ("#f5f5f5", "#333"))
    return (
        f'<span style="background:{bg};color:{fg};padding:3px 10px;'
        f'border-radius:12px;font-size:0.76em;font-weight:700">{phase}</span>'
    )
