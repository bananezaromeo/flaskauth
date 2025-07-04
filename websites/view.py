from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
from . import db
from .model import Post, User, Message ,Notification, ProfileLike
from sqlalchemy import or_, and_
from sqlalchemy import func


view = Blueprint('view', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@view.route('/')
def index():
    return render_template("index.html", user=current_user)

@view.route('/home', methods=['GET', 'POST'])
@login_required
def home():
    if request.method == 'POST':
        if 'content' in request.form:
            content = request.form.get('content')
            if content:
                new_post = Post(content=content, user_id=current_user.id)
                db.session.add(new_post)
                db.session.commit()
                flash('Post added!', category='success')
            else:
                flash('Post cannot be empty.', category='error')
        elif 'profile_pic' in request.files:
            pic = request.files['profile_pic']
            if pic.filename:
                filename = secure_filename(pic.filename)
                pic_path = os.path.join(current_app.root_path, 'static/profile_pics', filename)
                pic.save(pic_path)
                current_user.profile_pic = filename
                db.session.commit()
                flash('Profile picture updated!', 'success')

    posts = Post.query.filter_by(user_id=current_user.id).order_by(Post.id.desc()).all()
    all_users = User.query.filter(User.id != current_user.id).all()
    trending_posts = Post.query.order_by(Post.id.desc()).limit(5).all()
    suggested_devs = User.query.filter(User.id != current_user.id).limit(5).all()

    return render_template("home.html", user=current_user, posts=posts,
                           all_users=all_users, trending_posts=trending_posts,
                           suggested_devs=suggested_devs)

@view.route('/delete-profile-pic')
@login_required
def delete_profile_pic():
    if current_user.profile_pic and current_user.profile_pic != 'default.png':
        try:
            os.remove(os.path.join(current_app.root_path, 'static/profile_pics', current_user.profile_pic))
        except:
            pass
        current_user.profile_pic = 'default.png'
        db.session.commit()
        flash("Profile picture deleted.", "success")
    return redirect(url_for('view.home'))

@view.route('/edit-post/<int:post_id>', methods=['GET', 'POST'])
@login_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        flash("Unauthorized", "error")
        return redirect(url_for('view.home'))

    if request.method == 'POST':
        new_content = request.form.get('content')
        if new_content:
            post.content = new_content
            db.session.commit()
            flash("Post updated", "success")
            return redirect(url_for('view.home'))
        else:
            flash("Content cannot be empty", "error")

    return render_template("edit_post.html", post=post)

@view.route('/delete-post/<int:post_id>')
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        flash("Unauthorized", "error")
        return redirect(url_for('view.home'))

    db.session.delete(post)
    db.session.commit()
    flash("Post deleted", "success")
    return redirect(url_for('view.home'))

@view.route('/messages')
@login_required
def get_users():
    users = User.query.filter(User.id != current_user.id).all()
    return jsonify(users=[{
        'id': u.id,
        'first_name': u.first_name,
        'profile_pic': u.profile_pic
    } for u in users])

from flask import current_app
from cryptography.fernet import Fernet


from config import fernet 
@view.route('/send-message', methods=['POST'])
@login_required
def send_message():
    data = request.get_json()
    receiver_id = data['receiver_id']
    plain_text = data['content']

    
    encrypted_content = fernet.encrypt(plain_text.encode()).decode()

   
    msg = Message(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        content=encrypted_content
    )
    db.session.add(msg)
    db.session.commit()

    return chat_with_user(receiver_id)



@view.route('/messages/<int:user_id>')
@login_required
def chat_with_user(user_id):
    user = User.query.get_or_404(user_id)

    messages = Message.query.filter(
        or_(
            and_(Message.sender_id == current_user.id, Message.receiver_id == user_id),
            and_(Message.sender_id == user_id, Message.receiver_id == current_user.id)
        )
    ).order_by(Message.timestamp.asc()).all()

    
    for msg in messages:
        try:
            msg.content = fernet.decrypt(msg.content.encode()).decode()
        except Exception:
            msg.content = "[Decryption Failed]"

    return render_template("partials/chat_box.html", user=user, messages=messages)






@view.route('/chat-sessions')
@login_required
def chat_sessions():
    from sqlalchemy import select
    from sqlalchemy.sql import func

    sent = db.session.query(Message.receiver_id.label('user_id')).filter_by(sender_id=current_user.id)
    received = db.session.query(Message.sender_id.label('user_id')).filter_by(receiver_id=current_user.id)
    all_user_ids = sent.union(received).subquery()

    users = db.session.query(
        User.id,
        User.first_name,
        User.profile_pic,
        func.max(Message.timestamp).label('last_time'),
        func.max(Message.content).label('last_message')
    ).join(Message, or_(
        and_(Message.sender_id == current_user.id, Message.receiver_id == User.id),
        and_(Message.sender_id == User.id, Message.receiver_id == current_user.id)
    )).filter(User.id.in_(select(all_user_ids))).group_by(User.id).order_by(func.max(Message.timestamp).desc()).all()

    return jsonify(sessions=[
        {
            'id': u.id,
            'first_name': u.first_name,
            'profile_pic': u.profile_pic,
            'last_message': u.last_message,
            'last_time': u.last_time.strftime('%Y-%m-%d %H:%M')
        } for u in users
    ])





@view.route('/like-profile/<int:user_id>', methods=['POST'])
@login_required
def like_profile(user_id):
    
    already_liked = ProfileLike.query.filter_by(user_id=current_user.id, target_user_id=user_id).first()
    if already_liked:
        db.session.delete(already_liked)
        db.session.commit()
        return jsonify({'message': 'Unliked'})
    else:
        like = ProfileLike(user_id=current_user.id, target_user_id=user_id)
        db.session.add(like)

        
        if current_user.id != user_id:
            notif = Notification(
                user_id=user_id,
                from_user_id=current_user.id,
                type='like',
                content=f"{current_user.first_name} liked your profile picture."
            )
            db.session.add(notif)

        db.session.commit()
        return jsonify({'message': 'Liked'})


@view.route('/notifications')
@login_required
def get_notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.timestamp.desc()).all()
    return jsonify([{
        'content': n.content,
        'timestamp': n.timestamp.strftime('%Y-%m-%d %H:%M'),
        'from_user': User.query.get(n.from_user_id).first_name if n.from_user_id else ''
    } for n in notifs])

@view.route('/profile-likes/<int:user_id>')
@login_required
def profile_likes(user_id):
    likes = ProfileLike.query.filter_by(target_user_id=user_id).all()
    data = [{
        'first_name': User.query.get(l.user_id).first_name,
        'profile_pic': User.query.get(l.user_id).profile_pic
    } for l in likes]
    return jsonify(data)



@view.route('/get-user-info/<int:user_id>')
@login_required
def get_user_info(user_id):
    user = User.query.get_or_404(user_id)
    return jsonify({
        'first_name': user.first_name,
        'profile_pic': user.profile_pic or 'default.png'
    })
