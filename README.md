# Suivi des Initiatives & Impact — Chambre de commerce

Application Streamlit locale pour le suivi des initiatives et la mesure de l'impact selon 3 capacités :
**Idéation → Développement → Concrétisation**

---

## Installation en 3 étapes

### 1. Cloner le projet
```bash
git clone https://github.com/EE-TI/suivi-initiatives.git
cd suivi-initiatives
```

### 2. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 3. Lancer l'application
```bash
streamlit run app.py
```

Application disponible sur **http://localhost:8501**

---

## Structure
```
suivi-initiatives/
├── app.py
├── requirements.txt
├── data/
│   └── initiatives.xlsx     ← données (modifiable dans l'app)
├── modules/
│   ├── __init__.py          ← utilitaires, KPIs, filtres
│   ├── dashboard.py         ← tableau de bord
│   ├── detail.py            ← pages détail par phase
│   └── data_entry.py        ← formulaire + import
└── assets/
    └── style.css
```

---

## KPIs & définitions

| Catégorie | KPI | Définition | Champ source |
|---|---|---|---|
| **Idéation** | Initiatives créées | Nouvelles opportunités identifiées | Statut = *Nouvelle opportunité* |
| **Développement** | Opportunités activées | En dév. avec prise de contact | Statut = *En développement* + Prise de contact = Oui |
| **Développement** | Propositions déposées | Propositions structurées envoyées | Proposition envoyée = Oui |
| **Concrétisation** | Projets acceptés | Confirmation reçue | Statut = *Accepté / En lancement* |
| **Suivi** | Projets archivés | Mis en pause ou abandonnés | Statut = *Archivé* |

---

## Utilisation

### Saisie manuelle
Cliquez **📝 Ajuster les données** dans la sidebar pour ajouter ou modifier une initiative directement dans l'app. Les données sont sauvegardées dans `data/initiatives.xlsx`.

### Import depuis Microsoft List
1. Dans Microsoft List, exportez en Excel ou CSV
2. Cliquez **📂 Importer un fichier** dans la sidebar
3. Sélectionnez votre fichier — les colonnes reconnues sont alignées automatiquement
4. Choisissez : remplacer ou fusionner avec les données existantes

### Filtres
- **Période** : 1 mois / 3 mois / 6 mois / 1 an — applicable sur 1 à 4 dates au choix
- **Thématique** : multi-sélection, flexible (les valeurs viennent des données)
- **Équipe (Lead)** : filtre par responsable de l'initiative
- **Phase** : filtre par statut

### Export
- Bouton **⬇️ Exporter tout** dans la sidebar — télécharge toutes les données en Excel
- Bouton d'export disponible aussi dans chaque page Détail (données filtrées)
