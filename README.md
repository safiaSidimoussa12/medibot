# 🏥 MediBOT — Assistant Médical Intelligent

MediBOT est une application web de chatbot médical développée avec **Flask** (Python) et **SQLite**. Elle permet aux utilisateurs de consulter leurs symptômes, obtenir des recommandations médicales personnalisées, prendre des rendez-vous, et consulter leur historique de santé.

---

## 📋 Table des matières

- [Fonctionnalités](#fonctionnalités)
- [Architecture du projet](#architecture-du-projet)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Lancement](#lancement)
- [Utilisation](#utilisation)
- [Structure des fichiers](#structure-des-fichiers)
- [Base de données](#base-de-données)
- [API & Routes](#api--routes)

---

## ✨ Fonctionnalités

- **Authentification** : Inscription et connexion sécurisées avec hachage de mot de passe (Werkzeug)
- **Bilan médical interactif** : Questionnaires guidés pour 6 pathologies (Fièvre, Diabète, Maux de tête, Covid-19, Asthme, Grippe)
- **Recommandations personnalisées** : Conseils médicaux adaptés aux réponses de l'utilisateur avec suggestions de médecins spécialistes en Algérie
- **Prise de rendez-vous** : Formulaire de réservation avec validation des créneaux (heures ouvrables, jours de semaine, gestion des conflits)
- **Historique des conversations** : Sauvegarde et rechargement des conversations précédentes
- **Historique de santé** : Synthèse des anciens bilans médicaux regroupés par pathologie
- **Interface chat** : Boutons d'action (like, dislike, copie), indicateur de frappe, design responsive

---

## 🏗️ Architecture du projet

```
medibot/
│
├── main.py                  # Point d'entrée de l'application
├── app.py                   # Configuration Flask + SQLAlchemy
├── routes.py                # Définition de toutes les routes HTTP
├── chat.py                  # Logique du chatbot (état, flux, génération des réponses)
├── models.py                # Modèles SQLAlchemy (User, Conversation, Message, Appointment)
├── nltk_utils.py            # Utilitaires NLP (tokenisation, stemming, bag of words)
├── create_user.py           # Script pour créer un utilisateur admin initial
├── intents.json             # Intentions de base pour la reconnaissance du langage naturel
├── requirements.txt         # Dépendances Python
│
├── templates/
│   ├── base.html            # Interface principale du chatbot
│   └── login.html           # Page de connexion / inscription
│
└── static/
    ├── app.js               # Logique JavaScript du chat (envoi, affichage, formulaires)
    ├── app2.js              # Logique JavaScript de la page login (basculement sign-in/sign-up)
    ├── style.css            # Styles de l'interface chat
    └── style2.css           # Styles de la page login
```

---

## ⚙️ Prérequis

- Python 3.8+
- pip

---

## 🚀 Installation

**1. Cloner le dépôt**

```bash
git clone <url-du-repo>
cd medibot
```

**2. Créer un environnement virtuel (recommandé)**

```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

**3. Installer les dépendances**

```bash
pip install -r requirements.txt
```

Les dépendances principales sont :

| Package | Version | Rôle |
|---|---|---|
| flask | 2.3.3 | Framework web |
| flask-sqlalchemy | 3.1.1 | ORM base de données |
| nltk | 3.8.1 | Traitement du langage naturel |
| numpy | ≥1.24 | Calculs vectoriels (bag of words) |
| werkzeug | (inclus) | Hachage des mots de passe |

**4. Créer l'utilisateur administrateur initial (optionnel)**

```bash
python create_user.py
```

Cela crée un compte `admin` / `admin123` si aucun utilisateur n'existe.

---

## ▶️ Lancement

```bash
python main.py
```

L'application démarre sur **http://127.0.0.1:5000**.

La base de données SQLite (`chatbot.db`) est créée automatiquement au premier lancement.

---

## 🖥️ Utilisation

1. Accéder à `http://127.0.0.1:5000` — redirige vers la page de connexion
2. **S'inscrire** (onglet Sign up) ou **se connecter** avec un compte existant
3. Une fois connecté, l'interface de chat s'ouvre avec un message de bienvenue proposant trois actions :

| Action | Description |
|---|---|
| **Medical check-up** | Lance un questionnaire sur une pathologie (Fièvre, Diabète, Maux de tête, Covid-19, Asthme, Grippe) |
| **Take an appointment** | Affiche un formulaire de réservation de créneau |
| **Health History** | Affiche le résumé de tous les anciens bilans médicaux |

4. L'icône **+** crée une nouvelle conversation, l'icône **historique** permet de recharger une ancienne conversation.

---

## 🗃️ Structure des fichiers

### `chat.py` — Cœur du chatbot

Gère l'état de chaque utilisateur via un dictionnaire `user_states` en mémoire. Le flux de conversation suit une machine à états :

- `welcome` → affichage du message d'accueil
- `medical_questions` → questionnaire guidé (options, cases à cocher, saisie libre)
- `completed` → génération des conseils médicaux

Contient également les flux de questions pour chaque pathologie (`medical_checkup_flow`) et la logique de génération des conseils (`generate_medical_advice`).

### `routes.py` — Routes Flask

| Route | Méthode | Description |
|---|---|---|
| `/` | GET | Redirige vers `/login` |
| `/login` | GET, POST | Authentification |
| `/register` | POST | Inscription |
| `/logout` | GET | Déconnexion |
| `/chat` | GET | Interface de chat (session requise) |
| `/predict` | POST | Traitement d'un message utilisateur |
| `/reset-chat` | POST | Nouvelle conversation |
| `/get-chat-history` | GET | Historique des conversations |
| `/get-conversation/<id>` | GET | Charger une conversation |
| `/save-appointment` | POST | Enregistrer un rendez-vous |

### `models.py` — Modèles de base de données

- **User** : id, username, email, password (haché), created_at
- **Conversation** : id, user_id, timestamp
- **Message** : id, conversation_id, user_message, bot_message, timestamp
- **Appointment** : id, name, phone, date, time, reason, created_at

---

## 🗄️ Base de données

Le projet utilise **SQLite** via SQLAlchemy. Le fichier `chatbot.db` est généré automatiquement dans le répertoire de travail au démarrage.

Pour passer à PostgreSQL ou MySQL, modifier la ligne suivante dans `app.py` :

```python
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///chatbot.db"
# Exemple PostgreSQL :
# app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://user:password@localhost/medibot"
```

---

## 🔒 Sécurité

- Les mots de passe sont hachés avec `werkzeug.security.generate_password_hash`
- Les routes sensibles vérifient la session Flask (`session['user_id']`)
- La clé secrète Flask (`app.secret_key`) doit être modifiée pour la production

> ⚠️ **Pour la production** : remplacer la clé secrète par une valeur aléatoire forte et configurer HTTPS.

---

## 🩺 Pathologies supportées

| Pathologie | Nombre de questions | Type de questions |
|---|---|---|
| Fièvre | 5 | Options, cases à cocher, texte libre |
| Diabète | 5 | Options |
| Maux de tête | 5 | Options, cases à cocher |
| Covid-19 | 5 | Options |
| Asthme | 5 | Options |
| Grippe | 6 | Options |