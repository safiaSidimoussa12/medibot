import uuid
from flask import render_template, request, jsonify, redirect, url_for, session
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

from app import app, db
from models import Conversation, Message, Appointment, User
from chat import get_response, reset_conversation

# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("user")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["username"] = user.username
            return jsonify({"success": True, "redirect": url_for("chat")})
        else:
            return jsonify(
                {"success": False, "message": "Invalid username or password"}
            )

    return render_template("login.html")


@app.route("/register", methods=["POST"])
def register():
    username = request.form.get("user")
    email = request.form.get("email")
    password = request.form.get("password")

    if not all([username, email, password]):
        return jsonify({"success": False, "message": "All fields are required"})

    if User.query.filter_by(username=username).first():
        return jsonify({"success": False, "message": "Username already exists"})

    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "Email already exists"})

    new_user = User(
        username=username, email=email, password=generate_password_hash(password)
    )
    db.session.add(new_user)
    db.session.commit()

    return jsonify(
        {
            "success": True,
            "redirect": url_for("login"),
            "message": "Registration successful! Please log in.",
        }
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ─────────────────────────────────────────────
# PAGES
# ─────────────────────────────────────────────


@app.route("/")
def index_get():
    return redirect(url_for("login"))


@app.route("/chat")
def chat():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("base.html")


# ─────────────────────────────────────────────
# CHAT — message principal
# ─────────────────────────────────────────────


@app.route("/predict", methods=["POST"])
def predict():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    base_user_id = str(session["user_id"])
    data = request.get_json()
    text = data.get("message", "").strip()
    conv_id = data.get("conversation_id", None)

    # ── Trouver ou créer la conversation ──────
    conversation = None
    if conv_id:
        conversation = Conversation.query.filter(
            Conversation.id == conv_id, Conversation.user_id.like(f"{base_user_id}%")
        ).first()

    if not conversation:
        # Chercher la plus récente conversation de cet utilisateur
        conversation = (
            Conversation.query.filter(Conversation.user_id.like(f"{base_user_id}%"))
            .order_by(Conversation.id.desc())
            .first()
        )

    if not conversation:
        # Première fois : créer une conversation
        new_uid = f"{base_user_id}_{uuid.uuid4().hex[:8]}"
        conversation = Conversation(user_id=new_uid)
        db.session.add(conversation)
        db.session.commit()

    # ── Appel au LLM ──────────────────────────
    # On utilise l'user_id de la conversation pour isoler l'historique LLM
    llm_user_id = conversation.user_id
    bot_reply = get_response(text, llm_user_id)

    # ── Sauvegarder en base ───────────────────
    message = Message(
        conversation_id=conversation.id, user_message=text, bot_message=bot_reply
    )
    db.session.add(message)
    db.session.commit()

    return jsonify(
        {
            "answer": bot_reply,
            "conversation_id": conversation.id,
            "user_id": conversation.user_id,
        }
    )


# ─────────────────────────────────────────────
# NOUVEAU CHAT
# ─────────────────────────────────────────────


@app.route("/reset-chat", methods=["POST"])
def reset_chat_route():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    base_user_id = str(session["user_id"])
    new_uid = f"{base_user_id}_{uuid.uuid4().hex[:8]}"

    # Réinitialiser l'historique LLM de l'ancienne conversation
    reset_conversation(base_user_id)

    # Créer une nouvelle conversation en base
    new_conversation = Conversation(user_id=new_uid)
    db.session.add(new_conversation)
    db.session.commit()

    # Message de bienvenue du LLM
    welcome = get_response("Hello", new_uid)

    message = Message(
        conversation_id=new_conversation.id, user_message="", bot_message=welcome
    )
    db.session.add(message)
    db.session.commit()

    return jsonify(
        {
            "success": True,
            "conversation_id": new_conversation.id,
            "user_id": new_uid,
            "answer": welcome,
        }
    )


# ─────────────────────────────────────────────
# HISTORIQUE
# ─────────────────────────────────────────────


@app.route("/get-chat-history")
def get_chat_history():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    base_user_id = str(session["user_id"])

    try:
        conversations = (
            Conversation.query.filter(Conversation.user_id.like(f"{base_user_id}%"))
            .order_by(Conversation.timestamp.desc())
            .all()
        )

        result = []
        for conv in conversations:
            preview = "Medical Chat"
            if conv.messages:
                for msg in conv.messages:
                    if msg.user_message.strip():
                        preview = msg.user_message[:50]
                        if len(msg.user_message) > 50:
                            preview += "..."
                        break

            result.append(
                {
                    "id": conv.id,
                    "user_id": conv.user_id,
                    "timestamp": conv.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "preview": preview,
                }
            )

        return jsonify({"success": True, "history": result})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/get-conversation/<int:conv_id>")
def get_conversation(conv_id):
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    base_user_id = str(session["user_id"])

    try:
        conversation = Conversation.query.filter(
            Conversation.id == conv_id, Conversation.user_id.like(f"{base_user_id}%")
        ).first()

        if not conversation:
            return jsonify({"success": False, "error": "Conversation not found"}), 404

        messages = [
            {
                "id": msg.id,
                "timestamp": msg.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "user_message": msg.user_message,
                "bot_message": msg.bot_message,
            }
            for msg in conversation.messages
        ]

        return jsonify(
            {
                "success": True,
                "conversation": {
                    "id": conversation.id,
                    "user_id": conversation.user_id,
                    "timestamp": conversation.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "messages": messages,
                },
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────────
# RENDEZ-VOUS
# ─────────────────────────────────────────────


@app.route("/save-appointment", methods=["POST"])
def save_appointment():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data received"})

        required_fields = ["name", "phone", "date", "time", "reason"]
        missing = [f for f in required_fields if f not in data]
        if missing:
            return jsonify(
                {"success": False, "message": f"Missing fields: {', '.join(missing)}"}
            )

        # Validation date
        try:
            requested_date = datetime.strptime(data["date"], "%Y-%m-%d").date()
            if requested_date < datetime.now().date():
                return jsonify(
                    {
                        "success": False,
                        "message": "Cannot book appointments in the past",
                    }
                )
        except ValueError:
            return jsonify(
                {"success": False, "message": "Invalid date format. Use YYYY-MM-DD"}
            )

        # Validation heure (9h-17h)
        try:
            hour, minute = map(int, data["time"].split(":"))
            if hour < 9 or hour >= 17:
                return jsonify(
                    {
                        "success": False,
                        "message": "Appointments only available between 9:00 AM and 5:00 PM",
                    }
                )
        except ValueError:
            return jsonify(
                {"success": False, "message": "Invalid time format. Use HH:MM"}
            )

        # Vérifier si le créneau est déjà pris
        existing = Appointment.query.filter_by(
            date=data["date"], time=data["time"]
        ).first()
        if existing:
            # Générer 5 créneaux alternatifs
            all_slots = [f"{h:02d}:{m:02d}" for h in range(9, 17) for m in [0, 30]]
            next_available = []
            current_date = datetime.strptime(data["date"], "%Y-%m-%d").date()
            days_checked = 0

            while len(next_available) < 5 and days_checked < 30:
                day_str = current_date.strftime("%Y-%m-%d")
                booked_times = {
                    a.time for a in Appointment.query.filter_by(date=day_str).all()
                }
                for slot in all_slots:
                    if slot not in booked_times:
                        next_available.append((day_str, slot))
                        if len(next_available) == 5:
                            break
                current_date += timedelta(days=1)
                days_checked += 1

            slots_html = "<div class='alternative-slots'><p>This slot is taken. Available alternatives:</p><ul class='available-slots'>"
            for alt_date, slot in next_available:
                h, m = map(int, slot.split(":"))
                ap = "AM" if h < 12 else "PM"
                h12 = h % 12 or 12
                d_disp = datetime.strptime(alt_date, "%Y-%m-%d").strftime("%A, %B %d")
                slots_html += f"<li><button onclick=\"bookAlternativeSlot('{alt_date}', '{slot}')\" class='slot-button'>{d_disp} at {h12}:{m:02d} {ap}</button></li>"
            slots_html += "</ul><button onclick=\"showAppointmentForm()\" class='different-time-btn'>Choose a different time</button></div>"

            return jsonify(
                {
                    "success": False,
                    "message": "Slot already booked",
                    "alternative_slots": slots_html,
                }
            )

        # Créer le rendez-vous
        appointment = Appointment(
            name=data["name"],
            phone=data["phone"],
            date=data["date"],
            time=data["time"],
            reason=data["reason"],
        )
        db.session.add(appointment)
        db.session.commit()

        # Formater la confirmation
        formatted_date = datetime.strptime(data["date"], "%Y-%m-%d").strftime(
            "%A, %B %d, %Y"
        )
        h, m = map(int, data["time"].split(":"))
        ap = "AM" if h < 12 else "PM"
        h12 = h % 12 or 12
        f_time = f"{h12}:{m:02d} {ap}"

        confirmation = f"""
        <div class='appointment-confirmation'>
            <h3>✓ Appointment Confirmed!</h3>
            <div class='confirmation-details'>
                <p><strong>Name:</strong> {data['name']}</p>
                <p><strong>Date:</strong> {formatted_date}</p>
                <p><strong>Time:</strong> {f_time}</p>
                <p><strong>Reason:</strong> {data['reason']}</p>
                <p class='confirmation-note'>We will contact you at {data['phone']} to confirm. Thank you for choosing MediBOT!</p>
            </div>
        </div>
        """

        return jsonify(
            {"success": True, "message": confirmation, "appointment_id": appointment.id}
        )

    except Exception as e:
        return jsonify({"success": False, "message": f"An error occurred: {str(e)}"})
