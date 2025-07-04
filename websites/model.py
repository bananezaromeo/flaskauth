from . import db
from flask_login import UserMixin
from sqlalchemy.sql import func

class Notes(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.String(100000))
    date = db.Column(db.DateTime(timezone=True), default=func.now())
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(100))
    first_name = db.Column(db.String(150))
    profile_pic = db.Column(db.String(150), default='default.png')

    posts = db.relationship('Post', backref='author', lazy=True)

    # Relationships for messaging
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy='dynamic')
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy='dynamic')

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime(timezone=True), default=func.now())
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), default=func.now())




class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # Who receives this notification
    type = db.Column(db.String(50))  # 'signup', 'like', 'message', 'profile_upload'
    content = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=func.now())
    from_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # Optional: Who caused the action

class ProfileLike(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))      # Who liked
    target_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # Whose profile picture was liked
    timestamp = db.Column(db.DateTime, default=func.now())

