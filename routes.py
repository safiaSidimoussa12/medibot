from flask import render_template, request, jsonify
from chat import get_response, user_states, reset_chat
from datetime import datetime, timedelta
from app import app, db
from models import Conversation, Message, Appointment,User
from flask import redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('user')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            return jsonify({"success": True, "redirect": url_for('chat')})
        else:
            return jsonify({
                "success": False,
                "message": "Invalid username or password"
            })
    
    # Si méthode GET, afficher la page de login
    return render_template('login.html')

@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('user')
    email = request.form.get('email')
    password = request.form.get('password')
    
    # Validate required fields
    if not all([username, email, password]):
        return jsonify({
            "success": False,
            "message": "All fields are required"
        })
    
    # Check if username already exists
    if User.query.filter_by(username=username).first():
        return jsonify({
            "success": False,
            "message": "Username already exists"
        })
    
    # Check if email already exists
    if User.query.filter_by(email=email).first():
        return jsonify({
            "success": False,
            "message": "Email already exists"
        })
    
    # Create new user
    new_user = User(
        username=username,
        email=email,
        password=generate_password_hash(password)
    )
    
    db.session.add(new_user)
    db.session.commit()
    
    # Ne pas connecter l'utilisateur directement
    # Juste retourner un succès avec redirection vers login
    return jsonify({
        "success": True,
        "redirect": url_for('login'),  # Redirection vers la page de login
        "message": "Registration successful! Please log in."
    })

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route("/")
def index_get():
     # Toujours rediriger vers le login, même si l'utilisateur est connecté
    return redirect(url_for('login'))




@app.route("/chat")
def chat():
    # Vérifier si l'utilisateur est connecté
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Si connecté, afficher le chat
    return render_template("base.html")

@app.route("/predict", methods=["POST"])
def predict():
    # Vérification de la session
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    user_id = str(session['user_id']) 


    data = request.get_json()
    text = data.get("message", "")
    
    # Get the conversation_id from the request or use default
    conversation_id = data.get("conversation_id", None)
    user_id = data.get("user_id", "user_id")
    
    # Check the user state to see if we're in a new conversation
    is_new_conversation = False
    if user_id in user_states and user_states[user_id].get("step") == "start":
        is_new_conversation = True
    
    # Find the specific conversation if a conversation_id is provided
    conversation = None
    if conversation_id:
        conversation = Conversation.query.get(conversation_id)
    
    # If no conversation_id or conversation not found, find the most recent one for this user
    if not conversation:
        # Check if the user_id contains an underscore (means it's a specific conversation)
        if "_" in user_id:
            conversation = Conversation.query.filter_by(user_id=user_id).first()
        else:
            # Find the latest conversation for this user
            conversation = Conversation.query.filter(
                Conversation.user_id.like(f"{user_id}_%")
            ).order_by(Conversation.id.desc()).first()
    
    has_existing_messages = False
    if conversation and conversation.messages:
        has_existing_messages = len(conversation.messages) > 0
    
    # Get response based on message and conversation state
    response = get_response(text, user_id, has_existing_messages)
    
    # Only store non-empty user messages in the database or if we're starting a new conversation
    if text.strip() or is_new_conversation:
        # Create a new conversation if needed
        if is_new_conversation or not conversation:
            # Generate a new conversation ID with UUID
            import uuid
            new_user_id = f"{user_id.split('_')[0]}_{uuid.uuid4().hex[:8]}"
            conversation = Conversation(user_id=new_user_id)
            db.session.add(conversation)
            db.session.commit()
        
        # Add message to conversation
        # If there's no user message (first welcome message), only store the bot response
        if not text.strip() and is_new_conversation:
            # For empty messages (welcome message), don't show user message at all
            message = Message(
                conversation_id=conversation.id,
                user_message="",  # Empty user message
                bot_message=response
            )
        else:
            # Normal message with user input
            message = Message(
                conversation_id=conversation.id,
                user_message=text,
                bot_message=response
            )
        db.session.add(message)
        db.session.commit()
    
    # Return conversation information with the response
    return jsonify({
        "answer": response,
        "conversation_id": conversation.id,
        "user_id": conversation.user_id
    })

@app.route("/reset-chat", methods=["POST"])
def reset_chat_route():


    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    user_id = str(session['user_id'])
    
    
    # Reset user state in chat.py
    reset_chat(user_id)
    
    # Create a new conversation immediately - this is the ChatGPT-like behavior
    # The UUID will create a unique conversation ID for each new chat
    import uuid
    new_conversation_id = f"{user_id}_{uuid.uuid4().hex[:8]}"
    
    # Create a new blank conversation with the welcome message
    new_conversation = Conversation(user_id=new_conversation_id)
    db.session.add(new_conversation)
    db.session.commit()

        # Explicitly get the welcome message and save it to this conversation
    welcome_message = get_response("", new_conversation_id, False)
    
    # Add the welcome message to the conversation
    message = Message(
        conversation_id=new_conversation.id,
        user_message="",  # Empty user message
        bot_message=welcome_message
    )
    db.session.add(message)
    db.session.commit()


    # Store the new conversation ID in the response for the frontend to use
    return jsonify({
        "success": True,
        "conversation_id": new_conversation.id,
        "user_id": new_conversation_id,
        "answer": welcome_message  # Return the welcome message directly
    })
@app.route("/get-chat-history")
def get_chat_history():
    # Vérification de la session
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    # Récupération de l'ID utilisateur
    base_user_id = str(session['user_id'])
    
    try:
        # Récupération des conversations
        conversations = Conversation.query.filter(
            Conversation.user_id.like(f"{base_user_id}%")  # Modification ici
        ).order_by(Conversation.timestamp.desc()).all()
        
        if conversations:
            conversations_dict = []
            for conv in conversations:
                conv_dict = conv.to_dict()
                
                # Extraction du preview
                preview = "Medical Chat"
                if conv.messages:
                    for msg in conv.messages:
                        if msg.user_message.strip():
                            preview = msg.user_message[:50]
                            if len(msg.user_message) > 50:
                                preview += "..."
                            break
                    else:
                        first_bot_msg = conv.messages[0].bot_message
                        if "Welcome to MediBOT" in first_bot_msg:
                            preview = "Welcome to MediBOT"
                
                # Construction de la réponse
                conversations_dict.append({
                    'id': conv.id,
                    'user_id': conv.user_id,
                    'timestamp': conv.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    'preview': preview
                })
            
            return jsonify({
                "success": True,
                "history": conversations_dict
            })
        
        return jsonify({"success": True, "history": []})
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "Error fetching chat history"
        }), 500

@app.route("/get-conversation/<int:conv_id>")
def get_conversation(conv_id):
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    base_user_id = str(session['user_id'])
    
    try:
        conversation = Conversation.query.filter(
            Conversation.id == conv_id,
            Conversation.user_id.like(f"{base_user_id}%")
        ).first()
        
        if conversation:
            messages = [{
                'id': msg.id,
                'timestamp': msg.timestamp.strftime("%Y-%m-%d %H:%M:%S"),  # Ensure timestamp is included
                'user_message': msg.user_message,
                'bot_message': msg.bot_message
            } for msg in conversation.messages]
            
            return jsonify({
                "success": True,
                "conversation": {
                    "id": conversation.id,
                    "user_id": conversation.user_id,
                    "timestamp": conversation.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "messages": messages
                }
            })
        
        return jsonify({"success": False, "error": "Conversation not found"}), 404
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "Error fetching conversation"
        }), 500


@app.route("/save-appointment", methods=["POST"])
def save_appointment():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    user_id = str(session['user_id'])


    try:
        data = request.get_json()
        print(f"DEBUG: Received appointment data: {data}")  # Debug logging
        
        if not data:
            return jsonify({"success": False, "message": "No data received"})
        
        # Validate required fields
        required_fields = ['name', 'phone', 'date', 'time', 'reason']
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            print(f"DEBUG: Missing required fields: {missing_fields}")
            return jsonify({
                "success": False,
                "message": f"Missing required fields: {', '.join(missing_fields)}"
            })
        
        # Validate date format
        try:
            requested_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            today = datetime.now().date()
            if requested_date < today:
                return jsonify({
                    "success": False,
                    "message": "Cannot book appointments in the past"
                })
        except ValueError:
            return jsonify({
                "success": False,
                "message": "Invalid date format. Please use YYYY-MM-DD"
            })
        
        # Validate time format and working hours (9am-5pm)
        try:
            hour, minute = map(int, data['time'].split(':'))
            if hour < 9 or hour >= 17:
                return jsonify({
                    "success": False,
                    "message": "Appointments only available between 9:00 AM and 5:00 PM"
                })
        except ValueError:
            return jsonify({
                "success": False,
                "message": "Invalid time format. Please use HH:MM in 24-hour format"
            })
        
        # Check if slot is already booked
        existing_appointment = Appointment.query.filter_by(
            date=data['date'],
            time=data['time']
        ).first()
        
        if existing_appointment:
            print(f"DEBUG: Slot {data['date']} {data['time']} is booked")  # Debug logging
            
            # Generate alternative slots (next 5 available slots within 30 days)
            all_time_slots = []
            for hour in range(9, 17):  # 9am to 5pm
                for minute in [0, 30]:  # On the hour and half-hour
                    all_time_slots.append(f"{hour:02d}:{minute:02d}")
            
            next_available = []
            current_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            days_checked = 0
            
            while len(next_available) < 5 and days_checked < 30:
                day_str = current_date.strftime('%Y-%m-%d')
                booked_times = {
                    appt.time for appt in 
                    Appointment.query.filter_by(date=day_str).all()
                }
                
                for slot in all_time_slots:
                    if slot not in booked_times:
                        next_available.append((day_str, slot))
                        if len(next_available) == 5:
                            break
                
                current_date += timedelta(days=1)
                days_checked += 1
            
            # Format alternative slots as HTML
            alternative_slots_html = """
            <div class='alternative-slots'>
                <p>The requested time slot is already booked. Please choose from these available slots:</p>
                <ul class='available-slots'>
            """
            
            for alt_date, slot in next_available:
                hour, minute = map(int, slot.split(':'))
                am_pm = "AM" if hour < 12 else "PM"
                hour_12 = hour if hour <= 12 else hour - 12
                hour_12 = 12 if hour_12 == 0 else hour_12
                display_time = f"{hour_12}:{minute:02d} {am_pm}"
                
                display_date = datetime.strptime(alt_date, '%Y-%m-%d').strftime('%A, %B %d')
                
                alternative_slots_html += f"""
                <li>
                    <button onclick="bookAlternativeSlot('{alt_date}', '{slot}')" 
                            class='slot-button'
                            data-date='{alt_date}'
                            data-time='{slot}'>
                        {display_date} at {display_time}
                    </button>
                </li>
                """
            
            alternative_slots_html += """
                </ul>
                <button onclick="showAppointmentForm()" class="different-time-btn">
                    I prefer a different time
                </button>
            </div>
            """
            
            return jsonify({
                "success": False,
                "message": "This time slot is already booked",
                "alternative_slots": alternative_slots_html
            })
        
        # If slot is available, create the appointment
        appointment = Appointment(
            name=data['name'],
            phone=data['phone'],
            date=data['date'],
            time=data['time'],
            reason=data['reason']
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        print(f"DEBUG: Appointment saved with ID {appointment.id}")  # Debug logging
        
        # Format confirmation message
        date_obj = datetime.strptime(data['date'], '%Y-%m-%d')
        formatted_date = date_obj.strftime('%A, %B %d, %Y')
        
        hour, minute = map(int, data['time'].split(':'))
        am_pm = "AM" if hour < 12 else "PM"
        hour_12 = hour % 12 or 12
        formatted_time = f"{hour_12}:{minute:02d} {am_pm}"
        
        confirmation_message = f"""
        <div class="appointment-confirmation">
            <h3>✓ Appointment Confirmed!</h3>
            <div class="confirmation-details">
                <p><strong>Name:</strong> {data['name']}</p>
                <p><strong>Date:</strong> {formatted_date}</p>
                <p><strong>Time:</strong> {formatted_time}</p>
                <p><strong>Reason:</strong> {data['reason']}</p>
                <p class="confirmation-note">
                    We will contact you at {data['phone']} to confirm your appointment. 
                    Thank you for choosing MediBOT!
                </p>
            </div>
        </div>
        """
        
        # Also save to conversation history
        user_id = data.get('user_id', 'user_id')  # Get user_id from request if available
        conversation = Conversation.query.filter_by(user_id=user_id).order_by(Conversation.id.desc()).first()
        if not conversation:
            conversation = Conversation(user_id=user_id)
            db.session.add(conversation)
            db.session.commit()
        
        message = Message(
            conversation_id=conversation.id,
            user_message=f"Booked appointment for {formatted_date} at {formatted_time}",
            bot_message=confirmation_message
        )
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": confirmation_message,
            "appointment_id": appointment.id
        })
        
    except Exception as e:
        print(f"ERROR in save_appointment: {str(e)}")  # Debug logging
        return jsonify({
            "success": False,
            "message": f"An error occurred: {str(e)}"
        })

@app.route("/debug-state")
def debug_state():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = str(session['user_id'])
    current_state = user_states.get(user_id, {"step": "not_initialized"})
    return jsonify({
        "user_state": current_state
    })