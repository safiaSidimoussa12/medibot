# 🏥 MediBOT — Assistant Médical Intelligent (v2)

MediBOT est une application web de chatbot médical propulsée par **Flask**, **Groq (LLaMA 3.3)** et **ChromaDB**. L'utilisateur peut décrire ses symptômes en langage naturel, recevoir des conseils médicaux générés par un vrai LLM, et bénéficier d'une **mémoire de santé persistante** entre les conversations.

---

## 📋 Table des matières

- [Fonctionnalités](#fonctionnalités)
- [Architecture](#architecture)
- [Stack technique](#stack-technique)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Configuration](#configuration)
- [Lancement](#lancement)
- [Utilisation](#utilisation)
- [Structure des fichiers](#structure-des-fichiers)
- [Base de données](#base-de-données)
- [API & Routes](#api--routes)
- [Limitations connues](#limitations-connues)

---

## ✨ Fonctionnalités

- **Authentification** : Inscription et connexion sécurisées avec hachage de mot de passe (Werkzeug)
- **Chat en langage naturel** : Propulsé par LLaMA 3.3 via Groq — le bot comprend n'importe quelle phrase
- **Mémoire court terme** : Se souvient de tout ce qui a été dit dans la conversation courante
- **Mémoire long terme (ChromaDB)** : Se souvient des anciens symptômes de l'utilisateur même après une nouvelle conversation
- **Conseils médicaux personnalisés** : Le LLM adapte ses réponses à l'historique de santé de l'utilisateur
- **Historique des conversations** : Sauvegarde et rechargement des conversations précédentes
- **Interface chat** : Boutons d'action (like, dislike, copie), indicateur de frappe, design responsive

---

## 🏗️ Architecture

```
Utilisateur
    ↓
Flask (backend)
    ↓
chat.py (orchestration)
    ├── Groq API → LLaMA 3.3 70B (génération des réponses)
    ├── ChromaDB (mémoire vectorielle persistante des symptômes)
    └── SentenceTransformers — all-MiniLM-L6-v2 (embeddings locaux)
    ↓
SQLite (conversations, messages, rendez-vous, utilisateurs)
```


---

## 🛠️ Stack technique

| Composant | Technologie | Rôle |
|---|---|---|
| Backend | Flask 2.3 | Serveur web, routes, sessions |
| LLM | LLaMA 3.3 70B via Groq | Compréhension et génération de réponses médicales |
| Mémoire long terme | ChromaDB | Base vectorielle persistante des symptômes |
| Embeddings | all-MiniLM-L6-v2 | Vectorisation locale des textes |
| Base de données | SQLite + SQLAlchemy | Utilisateurs, conversations, rendez-vous |
| Auth | Werkzeug | Hachage des mots de passe |
| Frontend | HTML/CSS/JS vanilla | Interface de chat |

---

## ⚙️ Prérequis

- Python 3.8+
- pip
- Un compte Groq gratuit → https://console.groq.com

---

## 🚀 Installation

**1. Cloner le dépôt**

```bash
git clone <url-du-repo>
cd medibot
```

**2. Créer un environnement virtuel**

```bash
python -m venv venvChat
venvChat\Scripts\activate        # Windows
source venvChat/bin/activate     # Linux/macOS
```

**3. Installer les dépendances**

```bash
pip install -r requirements.txt
```

---

## 🔑 Configuration

Créer un fichier **`.env`** à la racine du projet :

```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxx
```

Pour obtenir la clé :
1. Aller sur https://console.groq.com
2. Menu **API Keys** → **Create API Key**
3. Copier la clé (commence par `gsk_`)

---

## ▶️ Lancement

```bash
python main.py
```

L'application démarre sur **http://127.0.0.1:5000**

> ⚠️ Au **premier lancement**, le modèle `all-MiniLM-L6-v2` (~90MB) est téléchargé automatiquement. Attendre quelques secondes avant d'envoyer un message.

La base de données SQLite (`chatbot.db`) et le dossier vectoriel (`chroma_db/`) sont créés automatiquement.

---

## 🖥️ Utilisation

1. Accéder à `http://127.0.0.1:5000` → redirige vers la page de connexion
2. **S'inscrire** ou **se connecter**
3. Décrire ses symptômes librement — ex: *"I have a fever and headache since 2 days"*
4. Le bot pose des questions de suivi et fournit des conseils adaptés
5. L'icône **+** crée une nouvelle conversation (la mémoire de santé ChromaDB est conservée)
7. L'icône **historique** permet de recharger une ancienne conversation

---

## 🗃️ Structure des fichiers

```
medibot/
│
├── main.py                  # Point d'entrée
├── app.py                   # Configuration Flask + SQLAlchemy
├── routes.py                # Toutes les routes HTTP
├── chat.py                  # LLM + mémoire court/long terme
├── models.py                # Modèles SQLAlchemy
├── nltk_utils.py            # Utilitaires NLP (legacy, non utilisé)
├── create_user.py           # Script création utilisateur admin
├── intents.json             # Intentions de base (legacy, non utilisé)
├── requirements.txt         # Dépendances Python
├── .env                     # Clé API Groq (non versionné)
│
├── chroma_db/               # Mémoire vectorielle persistante (auto-créé)
│
├── templates/
│   ├── base.html            # Interface chat
│   └── login.html           # Page connexion / inscription
│
└── static/
    ├── app.js               # Logique JavaScript du chat
    ├── app2.js              # Logique JavaScript login
    ├── style.css            # Styles interface chat
    └── style2.css           # Styles page login
```

### `chat.py` — Cœur intelligent

| Fonction | Rôle |
|---|---|
| `get_response(message, user_id)` | Appel LLM avec contexte court + long terme |
| `save_health_entry(user_id, symptoms)` | Sauvegarde les symptômes dans ChromaDB |
| `get_health_context(user_id, message)` | Récupère les 3 entrées santé les plus pertinentes |
| `reset_conversation(user_id)` | Réinitialise l'historique de session |

---

## 🗄️ Base de données

Deux systèmes de stockage coexistent :

**SQLite** (via SQLAlchemy) — données structurées :
- `User` : id, username, email, password, created_at
- `Conversation` : id, user_id, timestamp
- `Message` : id, conversation_id, user_message, bot_message, timestamp
- `Appointment` : id, name, phone, date, time, reason, created_at

**ChromaDB** — mémoire vectorielle :
- Collection `health_history` : symptômes encodés par `all-MiniLM-L6-v2`
- Indexés par `user_id` et `timestamp`
- Requête par similarité sémantique avant chaque réponse LLM

---

## 🔌 API & Routes

| Route | Méthode | Description |
|---|---|---|
| `/` | GET | Redirige vers `/login` |
| `/login` | GET, POST | Authentification |
| `/register` | POST | Inscription |
| `/logout` | GET | Déconnexion |
| `/chat` | GET | Interface de chat |
| `/predict` | POST | Traitement d'un message (LLM + ChromaDB) |
| `/reset-chat` | POST | Nouvelle conversation |
| `/get-chat-history` | GET | Liste des conversations |
| `/get-conversation/<id>` | GET | Charger une conversation |
| `/save-appointment` | POST | Route existante — non accessible via l'interface actuelle |

---

## 📦 requirements.txt

```
flask==2.3.3
flask-sqlalchemy==3.1.1
groq
python-dotenv
langchain
langchain-community
chromadb
sentence-transformers
nltk==3.8.1
numpy>=1.24
```

---

## ⚠️ Limitations connues

- **Mémoire ChromaDB** : La détection automatique de symptômes est basée sur des mots-clés. Des symptômes décrits de façon très indirecte peuvent ne pas être détectés et sauvegardés.
- **Pas de GPU local requis** : Tout tourne sur le cloud Groq (gratuit) — aucun calcul LLM en local.

---

## 🔒 Sécurité

- Mots de passe hachés avec `werkzeug.security`
- Routes protégées par session Flask
- Clé API stockée dans `.env` (jamais versionné)

> ⚠️ **Production** : remplacer `app.secret_key` par une valeur aléatoire forte et configurer HTTPS.
