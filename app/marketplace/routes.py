
from datetime import datetime

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import login_required, current_user
from sqlalchemy import or_
from sqlalchemy.orm import aliased

from app.extensions import db
from app.marketplace import marketplace
from app.marketplace.forms import (
    ExchangeListingForm,
    ExchangeRequestForm
)
from app.models import (
    Skill,
    ExchangeListing,
    ExchangeRequest,
    ExchangeSession,
    Conversation,
    Notification,
    current_time
)


def populate_skill_choices(form):
    skills = Skill.query.order_by(Skill.name.asc()).all()
    choices = [(skill.id, skill.name) for skill in skills]

    form.teach_skill_id.choices = choices
    form.learn_skill_id.choices = choices

    return skills


def get_exchange_participant(exchange_request):
    return (
        exchange_request.sender_id == current_user.id
        or exchange_request.listing.user_id == current_user.id
    )


# --------------------------------------------------
# EXPLORE
# --------------------------------------------------

@marketplace.route("/")
def explore():

    search_query = request.args.get("q", "").strip()
    selected_category = request.args.get("category", "").strip()

    skills_query = Skill.query

    if search_query:
        skills_query = skills_query.filter(
            Skill.name.ilike(f"%{search_query}%")
        )

    if selected_category:
        skills_query = skills_query.filter_by(
            category=selected_category
        )

    skills = skills_query.order_by(Skill.name.asc()).all()

    categories = [
        row[0]
        for row in db.session.query(Skill.category)
        .distinct()
        .order_by(Skill.category)
        .all()
    ]

    teach_skill = aliased(Skill)
    learn_skill = aliased(Skill)

    listings_query = (
        ExchangeListing.query
        .filter_by(status="active")
        .join(teach_skill, ExchangeListing.teach_skill)
        .join(learn_skill, ExchangeListing.learn_skill)
    )

    if search_query:
        search_term = f"%{search_query}%"

        listings_query = listings_query.filter(
            or_(
                ExchangeListing.title.ilike(search_term),
                ExchangeListing.description.ilike(search_term),
                teach_skill.name.ilike(search_term),
                learn_skill.name.ilike(search_term)
            )
        )

    if selected_category:
        listings_query = listings_query.filter(
            or_(
                teach_skill.category == selected_category,
                learn_skill.category == selected_category
            )
        )

    listings = (
        listings_query
        .order_by(ExchangeListing.created_at.desc())
        .all()
    )

    return render_template(
        "marketplace/explore.html",
        skills=skills,
        categories=categories,
        listings=listings,
        search_query=search_query,
        selected_category=selected_category
    )


# --------------------------------------------------
# SKILL DETAILS
# --------------------------------------------------

@marketplace.route("/skills/<int:skill_id>")
def skill_detail(skill_id):

    skill = db.get_or_404(Skill, skill_id)

    listings = (
        ExchangeListing.query
        .filter(
            ExchangeListing.status == "active",
            or_(
                ExchangeListing.teach_skill_id == skill.id,
                ExchangeListing.learn_skill_id == skill.id
            )
        )
        .order_by(ExchangeListing.created_at.desc())
        .all()
    )

    return render_template(
        "marketplace/skill_detail.html",
        skill=skill,
        listings=listings
    )


# --------------------------------------------------
# CREATE LISTING
# --------------------------------------------------

@marketplace.route("/listings/new", methods=["GET", "POST"])
@login_required
def create_listing():

    form = ExchangeListingForm()
    available_skills = populate_skill_choices(form)

    if not available_skills:
        flash("No skills are available yet.", "warning")
        return redirect(url_for("marketplace.explore"))

    if form.validate_on_submit():

        if form.teach_skill_id.data == form.learn_skill_id.data:
            flash(
                "Choose two different skills for your exchange.",
                "danger"
            )
        else:
            listing = ExchangeListing(
                user_id=current_user.id,
                title=form.title.data.strip(),
                teach_skill_id=form.teach_skill_id.data,
                learn_skill_id=form.learn_skill_id.data,
                description=form.description.data.strip(),
                availability=(form.availability.data or "").strip(),
                status="active"
            )

            try:
                db.session.add(listing)
                db.session.commit()

                flash(
                    "Your skill exchange has been published successfully!",
                    "success"
                )

                return redirect(url_for("main.profile"))

            except Exception:
                db.session.rollback()
                flash(
                    "We couldn't publish your listing. Please try again.",
                    "danger"
                )

    return render_template(
        "marketplace/listing_form.html",
        form=form,
        page_title="Create an exchange",
        page_description="Share what you can teach and what you want to learn.",
        button_text="Publish exchange"
    )


# --------------------------------------------------
# EDIT LISTING
# --------------------------------------------------

@marketplace.route(
    "/listings/<int:listing_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_listing(listing_id):

    listing = ExchangeListing.query.filter_by(
        id=listing_id,
        user_id=current_user.id
    ).first_or_404()

    form = ExchangeListingForm(obj=listing)
    populate_skill_choices(form)

    if form.validate_on_submit():

        if form.teach_skill_id.data == form.learn_skill_id.data:
            flash(
                "Choose two different skills for your exchange.",
                "danger"
            )
        else:
            listing.title = form.title.data.strip()
            listing.teach_skill_id = form.teach_skill_id.data
            listing.learn_skill_id = form.learn_skill_id.data
            listing.description = form.description.data.strip()
            listing.availability = (
                form.availability.data or ""
            ).strip()

            try:
                db.session.commit()

                flash(
                    "Your exchange listing has been updated.",
                    "success"
                )

                return redirect(url_for("main.profile"))

            except Exception:
                db.session.rollback()
                flash(
                    "We couldn't update your listing. Please try again.",
                    "danger"
                )

    return render_template(
        "marketplace/listing_form.html",
        form=form,
        page_title="Edit your exchange",
        page_description="Update the details of your skill exchange.",
        button_text="Save changes"
    )


# --------------------------------------------------
# DELETE LISTING
# --------------------------------------------------

@marketplace.route(
    "/listings/<int:listing_id>/delete",
    methods=["POST"]
)
@login_required
def delete_listing(listing_id):

    listing = ExchangeListing.query.filter_by(
        id=listing_id,
        user_id=current_user.id
    ).first_or_404()

    try:
        db.session.delete(listing)
        db.session.commit()

        flash("Your exchange listing has been deleted.", "success")

    except Exception:
        db.session.rollback()
        flash(
            "We couldn't delete your listing. Please try again.",
            "danger"
        )

    return redirect(url_for("main.profile"))


# --------------------------------------------------
# SEND EXCHANGE REQUEST
# --------------------------------------------------

@marketplace.route(
    "/listings/<int:listing_id>/request",
    methods=["GET", "POST"]
)
@login_required
def send_request(listing_id):

    listing = ExchangeListing.query.filter_by(
        id=listing_id,
        status="active"
    ).first_or_404()

    if listing.user_id == current_user.id:
        flash(
            "You cannot send an exchange request to your own listing.",
            "warning"
        )
        return redirect(url_for("marketplace.explore"))

    existing_request = ExchangeRequest.query.filter_by(
        listing_id=listing.id,
        sender_id=current_user.id,
        status="pending"
    ).first()

    if existing_request:
        flash(
            "You already have a pending request for this listing.",
            "info"
        )
        return redirect(url_for("marketplace.explore"))

    form = ExchangeRequestForm()

    if form.validate_on_submit():

        exchange_request = ExchangeRequest(
            listing_id=listing.id,
            sender_id=current_user.id,
            message=form.message.data.strip(),
            status="pending"
        )

        try:
            db.session.add(exchange_request)
            db.session.flush()

            notification = Notification(
                user_id=listing.user_id,
                request_id=exchange_request.id,
                message=(
                    f"{current_user.name} sent you an exchange request "
                    f"for '{listing.title}'."
                )
            )

            db.session.add(notification)
            db.session.commit()

            flash(
                "Your exchange request has been sent successfully!",
                "success"
            )

            return redirect(url_for("marketplace.my_requests"))

        except Exception:
            db.session.rollback()
            flash(
                "We couldn't send your request. Please try again.",
                "danger"
            )

    return render_template(
        "marketplace/request_form.html",
        form=form,
        listing=listing
    )


# --------------------------------------------------
# VIEW SENT AND RECEIVED REQUESTS
# --------------------------------------------------

@marketplace.route("/requests")
@login_required
def my_requests():

    sent_requests = (
        ExchangeRequest.query
        .filter_by(sender_id=current_user.id)
        .order_by(ExchangeRequest.created_at.desc())
        .all()
    )

    received_requests = (
        ExchangeRequest.query
        .join(ExchangeListing)
        .filter(ExchangeListing.user_id == current_user.id)
        .order_by(ExchangeRequest.created_at.desc())
        .all()
    )

    return render_template(
        "marketplace/requests.html",
        sent_requests=sent_requests,
        received_requests=received_requests
    )


# --------------------------------------------------
# ACCEPT OR REJECT REQUEST
# --------------------------------------------------

@marketplace.route(
    "/requests/<int:request_id>/respond",
    methods=["POST"]
)
@login_required
def respond_to_request(request_id):

    exchange_request = db.get_or_404(
        ExchangeRequest,
        request_id
    )

    listing = exchange_request.listing

    if listing.user_id != current_user.id:
        flash(
            "You are not authorized to respond to this request.",
            "danger"
        )
        return redirect(url_for("marketplace.my_requests"))

    if exchange_request.status != "pending":
        flash(
            "This request has already been processed.",
            "info"
        )
        return redirect(url_for("marketplace.my_requests"))

    action = request.form.get("action", "").strip().lower()

    if action not in ["accept", "reject"]:
        flash("Invalid request action.", "danger")
        return redirect(url_for("marketplace.my_requests"))

    try:

        if action == "accept":
            exchange_request.status = "accepted"

            if exchange_request.conversation is None:
                conversation = Conversation(
                    exchange_request_id=exchange_request.id
                )
                db.session.add(conversation)

            notification_message = (
                f"{current_user.name} accepted your exchange request "
                f"for '{listing.title}'."
            )

            flash("Exchange request accepted.", "success")

        else:
            exchange_request.status = "rejected"

            notification_message = (
                f"{current_user.name} rejected your exchange request "
                f"for '{listing.title}'."
            )

            flash("Exchange request rejected.", "info")

        notification = Notification(
            user_id=exchange_request.sender_id,
            request_id=exchange_request.id,
            message=notification_message
        )

        db.session.add(notification)
        db.session.commit()

    except Exception:
        db.session.rollback()
        flash(
            "We couldn't process this request. Please try again.",
            "danger"
        )

    return redirect(url_for("marketplace.my_requests"))


# --------------------------------------------------
# PROPOSE A SESSION
# --------------------------------------------------

@marketplace.route(
    "/requests/<int:request_id>/sessions/new",
    methods=["GET", "POST"]
)
@login_required
def propose_session(request_id):

    exchange_request = db.get_or_404(
        ExchangeRequest,
        request_id
    )

    if not get_exchange_participant(exchange_request):
        flash(
            "You are not authorized to schedule a session for this exchange.",
            "danger"
        )
        return redirect(url_for("marketplace.my_requests"))

    if exchange_request.status != "accepted":
        flash(
            "Sessions can only be scheduled for accepted exchanges.",
            "warning"
        )
        return redirect(url_for("marketplace.my_requests"))

    if request.method == "POST":

        scheduled_at_value = request.form.get(
            "scheduled_at", ""
        ).strip()

        meeting_type = request.form.get(
            "meeting_type", ""
        ).strip().lower()

        meeting_details = request.form.get(
            "meeting_details", ""
        ).strip()

        notes = request.form.get(
            "notes", ""
        ).strip()

        try:
            scheduled_at = datetime.fromisoformat(
                scheduled_at_value
            )
        except (ValueError, TypeError):
            flash(
                "Please provide a valid session date and time.",
                "danger"
            )
            return render_template(
                "marketplace/session_form.html",
                exchange_request=exchange_request
            )

        if scheduled_at <= datetime.now():
            flash(
                "The session date and time must be in the future.",
                "danger"
            )
            return render_template(
                "marketplace/session_form.html",
                exchange_request=exchange_request
            )

        if meeting_type not in ["online", "offline"]:
            flash(
                "Please select a valid meeting type.",
                "danger"
            )
            return render_template(
                "marketplace/session_form.html",
                exchange_request=exchange_request
            )

        if not meeting_details:
            flash(
                "Please provide the meeting link or location.",
                "danger"
            )
            return render_template(
                "marketplace/session_form.html",
                exchange_request=exchange_request
            )

        if len(meeting_details) > 500:
            flash(
                "Meeting details cannot exceed 500 characters.",
                "danger"
            )
            return render_template(
                "marketplace/session_form.html",
                exchange_request=exchange_request
            )

        if len(notes) > 5000:
            flash(
                "Session notes cannot exceed 5000 characters.",
                "danger"
            )
            return render_template(
                "marketplace/session_form.html",
                exchange_request=exchange_request
            )

        other_user_id = (
            exchange_request.sender_id
            if exchange_request.listing.user_id == current_user.id
            else exchange_request.listing.user_id
        )

        session = ExchangeSession(
            exchange_request_id=exchange_request.id,
            proposed_by_id=current_user.id,
            scheduled_at=scheduled_at,
            meeting_type=meeting_type,
            meeting_details=meeting_details,
            notes=notes or None,
            status="pending"
        )

        notification = Notification(
            user_id=other_user_id,
            request_id=exchange_request.id,
            message=(
                f"{current_user.name} proposed a session for "
                f"'{exchange_request.listing.title}'. "
                "Please review and respond."
            )
        )

        try:
            db.session.add(session)
            db.session.add(notification)
            db.session.commit()

            flash(
                "Your session proposal has been sent successfully.",
                "success"
            )

            return redirect(url_for("marketplace.my_requests"))

        except Exception:
            db.session.rollback()
            flash(
                "We couldn't propose the session. Please try again.",
                "danger"
            )

    return render_template(
        "marketplace/session_form.html",
        exchange_request=exchange_request
    )


# --------------------------------------------------
# ACCEPT OR REJECT A SESSION PROPOSAL
# --------------------------------------------------

@marketplace.route(
    "/sessions/<int:session_id>/respond",
    methods=["POST"]
)
@login_required
def respond_to_session(session_id):

    session = db.get_or_404(
        ExchangeSession,
        session_id
    )

    exchange_request = session.exchange_request

    if not get_exchange_participant(exchange_request):
        flash(
            "You are not authorized to respond to this session.",
            "danger"
        )
        return redirect(url_for("marketplace.my_requests"))

    if session.proposed_by_id == current_user.id:
        flash(
            "You cannot respond to your own session proposal.",
            "warning"
        )
        return redirect(url_for("marketplace.my_requests"))

    if session.status != "pending":
        flash(
            "This session proposal has already been processed.",
            "info"
        )
        return redirect(url_for("marketplace.my_requests"))

    if exchange_request.status != "accepted":
        flash(
            "This exchange is no longer available for scheduling.",
            "warning"
        )
        return redirect(url_for("marketplace.my_requests"))

    action = request.form.get(
        "action", ""
    ).strip().lower()

    if action not in ["accept", "reject"]:
        flash(
            "Invalid session response.",
            "danger"
        )
        return redirect(url_for("marketplace.my_requests"))

    try:

        if action == "accept":
            session.status = "accepted"

            notification_message = (
                f"{current_user.name} accepted your session proposal "
                f"for '{exchange_request.listing.title}'."
            )

            flash(
                "Session proposal accepted.",
                "success"
            )

        else:
            session.status = "rejected"

            notification_message = (
                f"{current_user.name} rejected your session proposal "
                f"for '{exchange_request.listing.title}'."
            )

            flash(
                "Session proposal rejected.",
                "info"
            )

        session.responded_at = current_time()

        notification = Notification(
            user_id=session.proposed_by_id,
            request_id=exchange_request.id,
            message=notification_message
        )

        db.session.add(notification)
        db.session.commit()

    except Exception:
        db.session.rollback()
        flash(
            "We couldn't process the session response. Please try again.",
            "danger"
        )

    return redirect(url_for("marketplace.my_requests"))


# --------------------------------------------------
# CONFIRM EXCHANGE COMPLETION
# --------------------------------------------------

@marketplace.route(
    "/requests/<int:request_id>/confirm-completion",
    methods=["POST"]
)
@login_required
def confirm_exchange_completion(request_id):

    exchange_request = db.get_or_404(
        ExchangeRequest,
        request_id
    )

    listing = exchange_request.listing

    is_sender = exchange_request.sender_id == current_user.id
    is_owner = listing.user_id == current_user.id

    if not is_sender and not is_owner:
        flash(
            "You are not authorized to confirm this exchange.",
            "danger"
        )
        return redirect(url_for("marketplace.my_requests"))

    if exchange_request.status != "accepted":
        flash(
            "Only accepted exchanges can be marked as completed.",
            "warning"
        )
        return redirect(url_for("marketplace.my_requests"))

    if exchange_request.is_completed:
        flash(
            "This exchange has already been completed.",
            "info"
        )
        return redirect(url_for("marketplace.my_requests"))

    if is_sender and exchange_request.sender_confirmed:
        flash(
            "You have already confirmed this exchange.",
            "info"
        )
        return redirect(url_for("marketplace.my_requests"))

    if is_owner and exchange_request.owner_confirmed:
        flash(
            "You have already confirmed this exchange.",
            "info"
        )
        return redirect(url_for("marketplace.my_requests"))

    try:

        if is_sender:
            exchange_request.sender_confirmed = True
            other_user_id = listing.user_id

            notification_message = (
                f"{current_user.name} confirmed completion of the "
                f"exchange '{listing.title}'. Please confirm your side."
            )

        else:
            exchange_request.owner_confirmed = True
            other_user_id = exchange_request.sender_id

            notification_message = (
                f"{current_user.name} confirmed completion of the "
                f"exchange '{listing.title}'. Please confirm your side."
            )

        if (
            exchange_request.sender_confirmed
            and exchange_request.owner_confirmed
        ):
            exchange_request.status = "completed"
            exchange_request.completed_at = current_time()

            completion_notification = Notification(
                user_id=other_user_id,
                request_id=exchange_request.id,
                message=(
                    f"Your skill exchange '{listing.title}' has been "
                    f"completed successfully. Both participants confirmed it."
                )
            )

            db.session.add(completion_notification)

            flash(
                "Both participants confirmed. Your exchange is completed!",
                "success"
            )

        else:
            confirmation_notification = Notification(
                user_id=other_user_id,
                request_id=exchange_request.id,
                message=notification_message
            )

            db.session.add(confirmation_notification)

            flash(
                "Your completion confirmation has been recorded. "
                "Waiting for the other participant.",
                "success"
            )

        db.session.commit()

    except Exception:
        db.session.rollback()
        flash(
            "We couldn't record your confirmation. Please try again.",
            "danger"
        )

    return redirect(url_for("marketplace.my_requests"))


# --------------------------------------------------
# VIEW NOTIFICATIONS
# --------------------------------------------------

@marketplace.route("/notifications")
@login_required
def notifications():

    user_notifications = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )

    return render_template(
        "notifications.html",
        notifications=user_notifications
    )


# --------------------------------------------------
# MARK A NOTIFICATION AS READ
# --------------------------------------------------

@marketplace.route(
    "/notifications/<int:notification_id>/read",
    methods=["POST"]
)
@login_required
def mark_notification_read(notification_id):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.id
    ).first_or_404()

    try:
        notification.is_read = True
        db.session.commit()

        flash("Notification marked as read.", "success")

    except Exception:
        db.session.rollback()
        flash(
            "Unable to update the notification. Please try again.",
            "danger"
        )

    return redirect(url_for("marketplace.notifications"))


# --------------------------------------------------
# MARK ALL NOTIFICATIONS AS READ
# --------------------------------------------------

@marketplace.route(
    "/notifications/read-all",
    methods=["POST"]
)
@login_required
def mark_all_notifications_read():

    try:
        Notification.query.filter_by(
            user_id=current_user.id,
            is_read=False
        ).update(
            {"is_read": True},
            synchronize_session=False
        )

        db.session.commit()

        flash("All notifications marked as read.", "success")

    except Exception:
        db.session.rollback()
        flash(
            "Unable to update notifications. Please try again.",
            "danger"
        )

    return redirect(url_for("marketplace.notifications"))
