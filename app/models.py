
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


def current_time():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)

    bio = db.Column(db.Text)
    location = db.Column(db.String(120))

    profile_image = db.Column(db.String(255), nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time
    )

    listings = db.relationship(
        "ExchangeListing",
        back_populates="owner",
        cascade="all, delete-orphan"
    )

    sent_requests = db.relationship(
        "ExchangeRequest",
        foreign_keys="ExchangeRequest.sender_id",
        back_populates="sender"
    )

    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    sent_messages = db.relationship(
        "Message",
        foreign_keys="Message.sender_id",
        back_populates="sender"
    )

    proposed_sessions = db.relationship(
        "ExchangeSession",
        foreign_keys="ExchangeSession.proposed_by_id",
        back_populates="proposer"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"


class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text)

    teaching_listings = db.relationship(
        "ExchangeListing",
        foreign_keys="ExchangeListing.teach_skill_id",
        back_populates="teach_skill"
    )

    learning_listings = db.relationship(
        "ExchangeListing",
        foreign_keys="ExchangeListing.learn_skill_id",
        back_populates="learn_skill"
    )

    def __repr__(self):
        return f"<Skill {self.name}>"


class ExchangeListing(db.Model):
    __tablename__ = "exchange_listings"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    teach_skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id"),
        nullable=False
    )

    learn_skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id"),
        nullable=False
    )

    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    availability = db.Column(db.String(150))

    status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        onupdate=current_time
    )

    owner = db.relationship(
        "User",
        back_populates="listings"
    )

    teach_skill = db.relationship(
        "Skill",
        foreign_keys=[teach_skill_id],
        back_populates="teaching_listings"
    )

    learn_skill = db.relationship(
        "Skill",
        foreign_keys=[learn_skill_id],
        back_populates="learning_listings"
    )

    requests = db.relationship(
        "ExchangeRequest",
        back_populates="listing",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<ExchangeListing {self.title}>"


class ExchangeRequest(db.Model):
    __tablename__ = "exchange_requests"

    id = db.Column(db.Integer, primary_key=True)

    listing_id = db.Column(
        db.Integer,
        db.ForeignKey("exchange_listings.id"),
        nullable=False
    )

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    message = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    sender_confirmed = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    owner_confirmed = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        onupdate=current_time
    )

    listing = db.relationship(
        "ExchangeListing",
        back_populates="requests"
    )

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id],
        back_populates="sent_requests"
    )

    conversation = db.relationship(
        "Conversation",
        back_populates="exchange_request",
        uselist=False,
        cascade="all, delete-orphan"
    )

    sessions = db.relationship(
        "ExchangeSession",
        back_populates="exchange_request",
        cascade="all, delete-orphan",
        order_by="ExchangeSession.scheduled_at"
    )

    @property
    def is_completed(self):
        return (
            self.sender_confirmed
            and self.owner_confirmed
            and self.completed_at is not None
        )

    def __repr__(self):
        return f"<ExchangeRequest {self.id}: {self.status}>"


class ExchangeSession(db.Model):
    __tablename__ = "exchange_sessions"

    id = db.Column(db.Integer, primary_key=True)

    exchange_request_id = db.Column(
        db.Integer,
        db.ForeignKey("exchange_requests.id"),
        nullable=False,
        index=True
    )

    proposed_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    scheduled_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    meeting_type = db.Column(
        db.String(20),
        nullable=False
    )

    meeting_details = db.Column(
        db.String(500),
        nullable=True
    )

    notes = db.Column(
        db.Text,
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    responded_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=current_time
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=current_time,
        onupdate=current_time
    )

    exchange_request = db.relationship(
        "ExchangeRequest",
        back_populates="sessions"
    )

    proposer = db.relationship(
        "User",
        foreign_keys=[proposed_by_id],
        back_populates="proposed_sessions"
    )

    def __repr__(self):
        return f"<ExchangeSession {self.id}: {self.status}>"


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)

    exchange_request_id = db.Column(
        db.Integer,
        db.ForeignKey("exchange_requests.id"),
        nullable=False,
        unique=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        onupdate=current_time,
        nullable=False
    )

    exchange_request = db.relationship(
        "ExchangeRequest",
        back_populates="conversation"
    )

    messages = db.relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at"
    )

    def has_participant(self, user_id):
        exchange_request = self.exchange_request

        return user_id in (
            exchange_request.sender_id,
            exchange_request.listing.user_id
        )

    def __repr__(self):
        return f"<Conversation {self.id}>"


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)

    conversation_id = db.Column(
        db.Integer,
        db.ForeignKey("conversations.id"),
        nullable=False,
        index=True
    )

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    body = db.Column(
        db.Text,
        nullable=False
    )

    is_read = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    conversation = db.relationship(
        "Conversation",
        back_populates="messages"
    )

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id],
        back_populates="sent_messages"
    )

    def __repr__(self):
        return f"<Message {self.id}>"


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    request_id = db.Column(
        db.Integer,
        db.ForeignKey("exchange_requests.id"),
        nullable=True
    )

    message = db.Column(db.String(255), nullable=False)

    is_read = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time
    )

    user = db.relationship(
        "User",
        back_populates="notifications"
    )

    request = db.relationship("ExchangeRequest")

    def __repr__(self):
        return f"<Notification {self.id}>"
