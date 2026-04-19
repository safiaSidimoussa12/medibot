from datetime import datetime
from app import db


# models.py (ajoutez cette classe)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<User {self.username}>'

class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(100), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    messages = db.relationship('Message', backref='conversation', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        preview = "Medical Chat"  # Default preview
        
        # Look for a better preview from non-empty user messages
        if self.messages:


            for message in self.messages:
                if message.user_message.strip():
                    preview = message.user_message[:50]
                    if len(message.user_message) > 50:
                        preview += "..."
           

           # If no user message found and this is a welcome message,
            # use that as the preview
            if preview == "Medical Chat" and self.messages:
                # Check if the first message is the welcome message
                first_bot_message = self.messages[0].bot_message if self.messages else ""
                if "Welcome to MediBOT" in first_bot_message:
                    preview = "Welcome to MediBOT"



        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'timestamp': self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            'messages': [message.to_dict() for message in self.messages],
            'preview': preview
        }

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversation.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_message = db.Column(db.Text, nullable=False)
    bot_message = db.Column(db.Text, nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            'user_message': self.user_message,
            'bot_message': self.bot_message
        }

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    time = db.Column(db.String(10), nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'phone': self.phone,
            'date': self.date,
            'time': self.time,
            'reason': self.reason,
            'created_at': self.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }