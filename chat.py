import os
from groq import Groq
from dotenv import load_dotenv
from datetime import datetime
import chromadb
from sentence_transformers import SentenceTransformer

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ── Historique de conversation en mémoire (par session) ──────────────────────
# { user_id: [ {role, content}, ... ] }
conversation_histories = {}

# ── ChromaDB : mémoire de santé persistante ───────────────────────────────────
chroma_client = chromadb.PersistentClient(path="./chroma_db")
health_collection = chroma_client.get_or_create_collection(name="health_history")

# Modèle d'embeddings léger (téléchargé une seule fois, ~90MB)
embedder = SentenceTransformer("all-MiniLM-L6-v2")


# ── System prompt ─────────────────────────────────────────────────────────────
BASE_SYSTEM_PROMPT = """You are MediBOT, an intelligent and empathetic medical assistant.

Your role:
- Help users understand their symptoms and provide general medical guidance
- Ask relevant follow-up questions to better understand the user's condition
- Suggest possible conditions based on symptoms (always remind the user to consult a real doctor)
- Help users book medical appointments
- Remember and use the user's past health history when relevant

Rules you must ALWAYS follow:
1. Always respond in English
2. Never diagnose definitively — always say "this could be..." or "these symptoms may suggest..."
3. Always recommend consulting a real doctor for serious symptoms
4. If the user describes an emergency (chest pain, difficulty breathing, loss of consciousness), immediately tell them to call emergency services
5. Be warm, clear, and concise
6. If the user greets you, introduce yourself and ask how you can help
7. For appointment requests, ask for: full name, preferred date, preferred time, and reason for visit

You can handle: fever, headache, diabetes, COVID-19, flu, asthma, allergies, fatigue, stomach pain, and general health questions.
"""


# ── Fonctions ChromaDB ────────────────────────────────────────────────────────


def save_health_entry(base_user_id: str, symptoms: str):
    """
    Sauvegarde un résumé de symptômes dans ChromaDB pour un utilisateur.
    Appelé automatiquement quand l'utilisateur décrit ses symptômes.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    doc_id = f"{base_user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    embedding = embedder.encode(symptoms).tolist()

    health_collection.add(
        ids=[doc_id],
        embeddings=[embedding],
        documents=[symptoms],
        metadatas=[{"user_id": base_user_id, "timestamp": timestamp}],
    )


def get_health_context(base_user_id: str, current_message: str) -> str:
    """
    Cherche dans ChromaDB les anciens symptômes similaires au message actuel.
    Retourne un résumé à injecter dans le system prompt.
    """
    try:
        # Vérifier si l'utilisateur a des entrées
        existing = health_collection.get(where={"user_id": base_user_id})
        if not existing["ids"]:
            return ""

        # Chercher les 3 entrées les plus similaires
        query_embedding = embedder.encode(current_message).tolist()
        results = health_collection.query(
            query_embeddings=[query_embedding],
            n_results=min(3, len(existing["ids"])),
            where={"user_id": base_user_id},
        )

        if not results["documents"][0]:
            return ""

        # Formater le contexte
        context = "\n\n--- PATIENT'S PAST HEALTH HISTORY ---\n"
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            context += f"[{meta['timestamp']}] {doc}\n"
        context += "--- END OF HISTORY ---\n"
        context += "Use this history to provide more personalized advice.\n"

        return context

    except Exception:
        return ""


def _extract_symptoms(user_message: str, bot_reply: str) -> str | None:
    """
    Détecte si l'échange contient une description de symptômes à sauvegarder.
    Retourne un résumé court ou None.
    """
    keywords = [
        "fever",
        "headache",
        "pain",
        "cough",
        "fatigue",
        "nausea",
        "vomiting",
        "diarrhea",
        "dizzy",
        "chest",
        "breath",
        "rash",
        "swelling",
        "diabetes",
        "covid",
        "flu",
        "asthma",
        "allergy",
        "temperature",
        "symptom",
        "hurt",
        "ache",
        "sick",
        "ill",
    ]
    msg_lower = user_message.lower()
    if any(kw in msg_lower for kw in keywords):
        # Résumé court : message utilisateur (max 300 chars)
        return user_message[:300]
    return None


# ── Fonction principale ───────────────────────────────────────────────────────


def get_response(user_message: str, user_id: str) -> str:
    """
    Envoie le message au LLM avec :
    - L'historique de conversation courante (mémoire court terme)
    - L'historique de santé ChromaDB pertinent (mémoire long terme)
    """
    # Extraire le base_user_id (ex: "3_abc123" → "3")
    base_user_id = user_id.split("_")[0]

    # Initialiser l'historique si première fois
    if user_id not in conversation_histories:
        conversation_histories[user_id] = []

    history = conversation_histories[user_id]

    # Récupérer le contexte santé depuis ChromaDB
    health_context = (
        get_health_context(base_user_id, user_message) if user_message.strip() else ""
    )

    # Construire le system prompt enrichi
    system_prompt = BASE_SYSTEM_PROMPT + health_context

    # Ajouter le message utilisateur à l'historique
    history.append({"role": "user", "content": user_message})

    # Appel Groq
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": system_prompt}] + history,
        temperature=0.7,
        max_tokens=512,
    )

    bot_reply = response.choices[0].message.content

    # Ajouter la réponse à l'historique
    history.append({"role": "assistant", "content": bot_reply})

    # Sauvegarder les symptômes dans ChromaDB si détectés
    symptoms_summary = _extract_symptoms(user_message, bot_reply)
    if symptoms_summary:
        save_health_entry(base_user_id, symptoms_summary)

    # Limiter l'historique à 40 messages (20 échanges)
    if len(history) > 40:
        conversation_histories[user_id] = history[-40:]

    return bot_reply


def reset_conversation(user_id: str):
    """
    Réinitialise l'historique de conversation courante.
    La mémoire santé ChromaDB est conservée entre les sessions.
    """
    if user_id in conversation_histories:
        del conversation_histories[user_id]
