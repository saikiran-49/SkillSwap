from flask import Flask
from flask_login import current_user

from config import Config

from app.extensions import db, login_manager, migrate, csrf


def create_app():
    app = Flask(__name__, instance_relative_config=True)

    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    # Import models so Flask-Migrate can detect them
    from app.models import (
        User,
        Notification,
        Conversation,
        Message
    )

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # --------------------------------------------------
    # GLOBAL UNREAD NOTIFICATION COUNT
    # --------------------------------------------------

    @app.context_processor
    def inject_unread_notification_count():

        unread_notification_count = 0

        if current_user.is_authenticated:
            unread_notification_count = (
                Notification.query
                .filter_by(
                    user_id=current_user.id,
                    is_read=False
                )
                .count()
            )

        return {
            "unread_notification_count": unread_notification_count
        }

    # --------------------------------------------------
    # REGISTER BLUEPRINTS
    # --------------------------------------------------

    from app.auth import auth
    from app.main import main
    from app.marketplace import marketplace
    from app.messaging import messaging

    app.register_blueprint(auth)
    app.register_blueprint(main)

    app.register_blueprint(
        marketplace,
        url_prefix="/marketplace"
    )

    app.register_blueprint(
        messaging,
        url_prefix="/messages"
    )

    return app