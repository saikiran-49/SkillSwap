
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import login_required, current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.messaging import messaging
from app.models import (
    Conversation,
    ExchangeRequest,
    ExchangeListing,
    Message,
    current_time
)


# --------------------------------------------------
# CONVERSATION LIST
# --------------------------------------------------

@messaging.route("/")
@login_required
def inbox():

    conversations = (
        Conversation.query
        .join(ExchangeRequest)
        .join(ExchangeListing)
        .filter(
            or_(
                ExchangeRequest.sender_id == current_user.id,
                ExchangeListing.user_id == current_user.id
            )
        )
        .order_by(Conversation.updated_at.desc())
        .all()
    )

    return render_template(
        "messaging/inbox.html",
        conversations=conversations
    )


# --------------------------------------------------
# START OR OPEN CONVERSATION
# --------------------------------------------------

@messaging.route("/start/<int:request_id>", methods=["POST"])
@login_required
def start_conversation(request_id):

    exchange_request = db.get_or_404(
        ExchangeRequest,
        request_id
    )

    listing = exchange_request.listing

    is_sender = exchange_request.sender_id == current_user.id
    is_owner = listing.user_id == current_user.id

    if not is_sender and not is_owner:
        flash(
            "You are not authorized to access this exchange.",
            "danger"
        )
        return redirect(url_for("marketplace.my_requests"))

    if exchange_request.status not in ["accepted", "completed"]:
        flash(
            "Messaging is available only for accepted exchanges.",
            "warning"
        )
        return redirect(url_for("marketplace.my_requests"))

    try:
        conversation = exchange_request.conversation

        if conversation is None:
            conversation = Conversation(
                exchange_request_id=exchange_request.id
            )

            db.session.add(conversation)
            db.session.commit()

        return redirect(
            url_for(
                "messaging.conversation_detail",
                conversation_id=conversation.id
            )
        )

    except IntegrityError:
        db.session.rollback()

        conversation = Conversation.query.filter_by(
            exchange_request_id=exchange_request.id
        ).first()

        if conversation:
            return redirect(
                url_for(
                    "messaging.conversation_detail",
                    conversation_id=conversation.id
                )
            )

        flash(
            "Unable to open the conversation. Please try again.",
            "danger"
        )

        return redirect(url_for("marketplace.my_requests"))

    except Exception:
        db.session.rollback()

        flash(
            "Unable to open the conversation. Please try again.",
            "danger"
        )

        return redirect(url_for("marketplace.my_requests"))


# --------------------------------------------------
# OPEN CONVERSATION
# --------------------------------------------------

@messaging.route("/<int:conversation_id>", methods=["GET", "POST"])
@login_required
def conversation_detail(conversation_id):

    conversation = db.get_or_404(
        Conversation,
        conversation_id
    )

    exchange_request = conversation.exchange_request
    listing = exchange_request.listing

    if not conversation.has_participant(current_user.id):
        flash(
            "You are not authorized to access this conversation.",
            "danger"
        )
        return redirect(url_for("messaging.inbox"))

    if exchange_request.status not in ["accepted", "completed"]:
        flash(
            "Messaging is unavailable for this exchange.",
            "warning"
        )
        return redirect(url_for("messaging.inbox"))

    if request.method == "POST":

        body = request.form.get("body", "").strip()

        if not body:
            flash(
                "Please enter a message.",
                "warning"
            )

        elif len(body) > 5000:
            flash(
                "Your message cannot exceed 5000 characters.",
                "warning"
            )

        else:
            try:
                message = Message(
                    conversation_id=conversation.id,
                    sender_id=current_user.id,
                    body=body
                )

                conversation.updated_at = current_time()

                db.session.add(message)
                db.session.commit()

                return redirect(
                    url_for(
                        "messaging.conversation_detail",
                        conversation_id=conversation.id
                    )
                )

            except Exception:
                db.session.rollback()

                flash(
                    "Unable to send your message. Please try again.",
                    "danger"
                )

    try:
        Message.query.filter(
            Message.conversation_id == conversation.id,
            Message.sender_id != current_user.id,
            Message.is_read.is_(False)
        ).update(
            {"is_read": True},
            synchronize_session=False
        )

        db.session.commit()

    except Exception:
        db.session.rollback()

        flash(
            "Unable to update message read status.",
            "warning"
        )

    messages = (
        Message.query
        .filter_by(conversation_id=conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )

    if exchange_request.sender_id == current_user.id:
        other_user = listing.owner
    else:
        other_user = exchange_request.sender

    return render_template(
        "messaging/conversation.html",
        conversation=conversation,
        messages=messages,
        other_user=other_user,
        listing=listing,
        exchange_request=exchange_request
    )
