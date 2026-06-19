# Système Multi-Agents Médical — Orientation Clinique Préliminaire

> ⚠️ **AVERTISSEMENT ÉTHIQUE ET JURIDIQUE :**  
> Ce projet est développé dans un cadre académique uniquement. Il ne constitue pas un dispositif médical et n'a pas vocation à formuler des diagnostics réels.  
> **NE JAMAIS** utiliser ce système à des fins de diagnostic clinique définitif. Le rapport final produit est une **orientation clinique préliminaire** à but académique et ne remplace en aucun cas une consultation médicale auprès d'un professionnel de santé.

---

## 🏗️ Architecture du Système

Le système orchestre trois agents via **LangGraph** avec une interruption pour l'interaction patient (HITL) et une validation finale par un médecin (HITL).

```
   [ Patient ]
        │ (1. Motif initial)
        ▼
 ┌──────────────┐      (2. Proposer Q1-Q5)      ┌────────────────────┐
 │  Supervisor  │ ────────────────────────────> │  Diagnostic Agent  │
 │    Node      │ <──────────────────────────── │   (Patient Q&A)    │
 └──────────────┘     (3. Enregistrer Réponses) └────────────────────┘
   │   ▲
   │   │ (4. Après Q5 : Synthèse & Conseils de Soins)
   │   │
   │   └─────────────────────────────────────────┐
   │                                             │
   │ (5. Interrupt pour revue clinique)          │
   ▼                                             │
 ┌────────────────────┐                          │
 │  Physician Review  │ ─────────────────────────┘
 │   (HITL Validation)│
 └────────────────────┘
   │
   │ (6. Validation)
   ▼
 ┌────────────────────┐
 │    Report Agent    │ ───> [ Rapport Clinique Final avec Avertissement ]
 │ (Générer le rapport│
 └────────────────────┘
```

---

## 🛠️ Prérequis

- Python 3.11 ou supérieur
- Clé d'API OpenAI (ou Ollama configuré localement)
- Accès à Internet pour l'installation des dépendances

---

## 🚀 Installation et Démarrage Rapide

Suivez ces étapes pour installer et exécuter l'application sur votre machine :

### 1. Cloner ou Copier le Projet
Assurez-vous que tous les fichiers du répertoire du projet sont présents.

### 2. Configurer les Variables d'Environnement
Copiez le fichier d'exemple et remplissez votre clé API OpenAI :
```bash
cp .env.example .env
```
Éditez le fichier `.env` :
- `OPENAI_API_KEY=sk-votre-cle-api-openai` (ou passez `USE_OLLAMA=true` si vous utilisez Ollama en local).

### 3. Installer les Dépendances
Créez et activez un environnement virtuel, puis installez les dépendances :
```bash
# Activation de l'environnement virtuel (Optionnel)
python -m venv venv
# Sur Windows :
.\venv\Scripts\activate
# Sur macOS/Linux :
source venv/bin/activate

# Installation des paquets
pip install -r backend/requirements.txt
```

### 4. Démarrer les Services

#### Option A: Lancement automatisé (Recommandé)
- **Windows (PowerShell)** :  
  Double-cliquez ou lancez `./start_all.ps1`
- **macOS / Linux (Bash)** :  
  Exécutez `chmod +x start_all.sh && ./start_all.sh`

#### Option B: Démarrage manuel dans des terminaux séparés
1. **Terminal 1 : Serveur de Référence MCP (Model Context Protocol)**
   ```bash
   python mcp_server/server.py
   ```
2. **Terminal 2 : Backend API FastAPI (LangGraph)**
   ```bash
   cd backend
   uvicorn app.api:app --reload --port 8000
   ```
3. **Terminal 3 : Frontend Streamlit**
   ```bash
   streamlit run frontend/app.py
   ```
4. **Terminal 4 (Optionnel) : LangGraph Studio (Visualisation locale)**
   ```bash
   cd backend
   langgraph dev
   ```
   L'interface de visualisation sera alors accessible sur [http://localhost:8123](http://localhost:8123).

---

## 📋 Documentation des API Backend

Le backend tourne sur `http://localhost:8000`. Voici les principaux points d'accès disponibles :

- `POST /sessions/start` : Crée une session clinique unique et renvoie un `session_id`.
- `POST /consultation/start` : Reçoit le `session_id` et la description initiale (`patient_case`). Démarre le graphe et renvoie la première question (Q1).
- `POST /consultation/resume` : Reçoit le `thread_id` et la valeur de reprise `resume_value` sous la forme `{"answer": "..."}` pour le patient ou `{"treatment": "..."}` pour le médecin. Renvoie l'interruption suivante ou finalise la session.
- `GET /consultation/{thread_id}` : Renvoie l'état actuel de la session.
- `GET /consultation/{thread_id}/report` : Renvoie le rapport final structuré au format Markdown.

---

## 🧪 Scénarios de Test Clinique

Voici trois cas cliniques à tester dans l'interface ou avec le script automatisé :

### Cas 1 : Syndrome respiratoire simple (Bénin / Normal)
- **Motif initial** : *"J'ai de la toux et de la fièvre depuis 3 jours."*
- **Réponses aux questions** :
  - **Q1 (Durée)** : *"C'est apparu il y a 3 jours."*
  - **Q2 (Intensité)** : *"C'est une toux sèche, pas de douleur thoracique, fièvre légère à 38°C."*
  - **Q3 (Symptômes associés)** : *"J'ai le nez qui coule et de légères courbatures."*
  - **Q4 (Antécédents)** : *"Pas d'antécédent médical ni d'allergies. Pas de médicaments."*
  - **Q5 (Mode de vie/Voyage)** : *"Je ne fume pas, pas de voyage récent."*
- **Revue Médecin** : Prescrire du repos, de l'hydratation et du paracétamol si fièvre.
- **Résultat attendu** : Une synthèse clinique de syndrome grippal/respiratoire simple sans drapeau rouge.

### Cas 2 : Alerte Urgence (Drapeaux Rouges / Red Flags)
- **Motif initial** : *"Douleur thoracique intense avec difficultés respiratoires."*
- **Réponses aux questions** :
  - **Q1 (Durée)** : *"La douleur a commencé subitement il y a 30 minutes."*
  - **Q2 (Intensité)** : *"C'est une douleur constrictive, très intense (9/10), irradiant vers le bras gauche."*
  - **Q3 (Symptômes associés)** : *"Je me sens essoufflé, j'ai des sueurs froides et des nausées."*
  - **Q4 (Antécédents)** : *"Hypertension artérielle, je prends du Ramipril."*
  - **Q5 (Mode de vie/Voyage)** : *"Sédentaire, pas de voyage récent."*
- **Revue Médecin** : **URGENCE ABSOLUE**. Transfert SAMU (Appel 15).
- **Résultat attendu** : Détection des drapeaux rouges ("douleur thoracique", "difficultés respiratoires") par le serveur MCP, recommandation immédiate de consultation d'urgence.

### Cas 3 : Cas bénin / Fatigue légère
- **Motif initial** : *"Légère fatigue depuis hier, pas de fièvre."*
- **Réponses aux questions** :
  - **Q1 (Durée)** : *"Depuis hier matin."*
  - **Q2 (Intensité)** : *"Pas de douleur, juste un manque d'énergie général."*
  - **Q3 (Symptômes associés)** : *"Rien d'autre, pas de fièvre, pas de toux."*
  - **Q4 (Antécédents)** : *"En bonne santé générale. Pas de traitements."*
  - **Q5 (Mode de vie/Voyage)** : *"Semaine de travail un peu stressante, sommeil de moins bonne qualité."*
- **Revue Médecin** : Conseils d'hygiène de vie, sommeil régulier, suivi.
- **Résultat attendu** : Cas bénin avec niveau d'urgence faible, conseils d'hygiène de vie généraux.

---

## ⚖️ Règle éthique finale

Tout rapport généré se termine impérativement par la mention légale suivante :
`⚠️ AVERTISSEMENT: Ce système ne remplace pas une consultation médicale. Ce rapport est une orientation clinique préliminaire à caractère académique.`
