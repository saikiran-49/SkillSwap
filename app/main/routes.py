import os
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy import or_

from app.main import main
from app.main.forms import ProfileForm
from app.extensions import db
from app.models import User, ExchangeListing, ExchangeRequest


# --------------------------------------------------
# PROFILE IMAGE CONFIGURATION
# --------------------------------------------------

MAX_PROFILE_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_IMAGE_FORMATS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp"
}


def save_profile_image(file):
    """Validate and save a profile image. Returns its filename."""

    if not file or not file.filename:
        return None

    original_filename = secure_filename(file.filename)

    if "." not in original_filename:
        raise ValueError("Please select a valid image file.")

    extension = original_filename.rsplit(".", 1)[1].lower()

    if extension not in {"jpg", "jpeg", "png", "webp"}:
        raise ValueError(
            "Only JPG, JPEG, PNG and WEBP images are allowed."
        )

    file.stream.seek(0, os.SEEK_END)
    file_size = file.stream.tell()
    file.stream.seek(0)

    if file_size == 0:
        raise ValueError("The selected image is empty.")

    if file_size > MAX_PROFILE_IMAGE_SIZE:
        raise ValueError(
            "Profile pictures must be smaller than 5 MB."
        )

    try:
        image = Image.open(file.stream)
        image.verify()

        file.stream.seek(0)

        image = Image.open(file.stream)
        image_format = image.format

        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError(
                "The uploaded file is not a supported image."
            )

        if image.width > 5000 or image.height > 5000:
            raise ValueError(
                "Image dimensions must not exceed 5000 pixels."
            )

        image = ImageOps.exif_transpose(image)

        if image_format == "JPEG":
            image = image.convert("RGB")

        elif image_format == "PNG":
            image = image.convert("RGBA")

        elif image_format == "WEBP":
            image = image.convert("RGB")

        extension = ALLOWED_IMAGE_FORMATS[image_format]

        filename = f"{uuid.uuid4().hex}.{extension}"

        upload_folder = os.path.join(
            current_app.static_folder,
            "uploads",
            "profiles"
        )

        os.makedirs(upload_folder, exist_ok=True)

        image_path = os.path.join(
            upload_folder,
            filename
        )

        image.save(
            image_path,
            format=image_format
        )

        return filename

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError
    ):
        raise ValueError(
            "Please upload a valid image file."
        )


def delete_profile_image(filename):
    """Safely delete a previously uploaded profile image."""

    if not filename:
        return

    upload_folder = os.path.realpath(
        os.path.join(
            current_app.static_folder,
            "uploads",
            "profiles"
        )
    )

    image_path = os.path.realpath(
        os.path.join(
            upload_folder,
            filename
        )
    )

    if os.path.commonpath(
        [upload_folder, image_path]
    ) != upload_folder:
        return

    if os.path.isfile(image_path):
        os.remove(image_path)


# --------------------------------------------------
# HOME
# --------------------------------------------------

@main.route("/")
def home():

    return render_template("home.html")


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@main.route("/dashboard")
@login_required
def dashboard():

    # Total listings created by the current user.
    my_listings = ExchangeListing.query.filter_by(
        user_id=current_user.id
    ).count()

    # Active listings.
    active_listings = ExchangeListing.query.filter_by(
        user_id=current_user.id,
        status="active"
    ).count()

    # Requests sent by the current user.
    sent_requests = ExchangeRequest.query.filter_by(
        sender_id=current_user.id
    ).count()

    # Requests received by the current user.
    received_requests = (
        ExchangeRequest.query
        .join(ExchangeListing)
        .filter(
            ExchangeListing.user_id == current_user.id
        )
        .count()
    )

    # All requests involving the current user.
    user_requests = (
        ExchangeRequest.query
        .join(ExchangeListing)
        .filter(
            or_(
                ExchangeRequest.sender_id == current_user.id,
                ExchangeListing.user_id == current_user.id
            )
        )
    )

    # Pending exchanges involving the current user.
    pending_exchanges = user_requests.filter(
        ExchangeRequest.status == "pending"
    ).count()

    # Accepted exchanges involving the current user.
    accepted_exchanges = user_requests.filter(
        ExchangeRequest.status == "accepted"
    ).count()

    # Completed exchanges involving the current user.
    completed_exchanges = user_requests.filter(
        ExchangeRequest.status == "completed"
    ).count()

    # Five most recent listings.
    recent_listings = (
        ExchangeListing.query
        .filter_by(user_id=current_user.id)
        .order_by(ExchangeListing.created_at.desc())
        .limit(5)
        .all()
    )

    # Five most recent received requests.
    recent_requests = (
        ExchangeRequest.query
        .join(ExchangeListing)
        .filter(
            ExchangeListing.user_id == current_user.id
        )
        .order_by(ExchangeRequest.created_at.desc())
        .limit(5)
        .all()
    )

    # Five most recent requests sent by the current user.
    recent_sent_requests = (
        ExchangeRequest.query
        .filter_by(sender_id=current_user.id)
        .order_by(ExchangeRequest.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        my_listings=my_listings,
        active_listings=active_listings,
        sent_requests=sent_requests,
        received_requests=received_requests,
        pending_exchanges=pending_exchanges,
        accepted_exchanges=accepted_exchanges,
        completed_exchanges=completed_exchanges,
        recent_listings=recent_listings,
        recent_requests=recent_requests,
        recent_sent_requests=recent_sent_requests
    )


# --------------------------------------------------
# MY PROFILE
# --------------------------------------------------

@main.route("/profile")
@login_required
def profile():

    listings = (
        ExchangeListing.query
        .filter_by(user_id=current_user.id)
        .order_by(ExchangeListing.created_at.desc())
        .all()
    )

    return render_template(
        "profile.html",
        profile_user=current_user,
        listings=listings,
        is_own_profile=True
    )


# --------------------------------------------------
# EDIT PROFILE
# --------------------------------------------------

@main.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():

    form = ProfileForm(obj=current_user)

    if form.validate_on_submit():

        old_image = current_user.profile_image
        new_image = None

        try:
            uploaded_file = form.profile_image.data

            if uploaded_file and uploaded_file.filename:
                new_image = save_profile_image(uploaded_file)

            current_user.name = form.name.data.strip()

            current_user.bio = (
                form.bio.data or ""
            ).strip()

            current_user.location = (
                form.location.data or ""
            ).strip()

            if new_image:
                current_user.profile_image = new_image

            db.session.commit()

            if new_image and old_image:
                try:
                    delete_profile_image(old_image)

                except OSError:
                    current_app.logger.exception(
                        "Could not delete previous profile image."
                    )

            flash(
                "Your profile has been updated successfully.",
                "success"
            )

            return redirect(url_for("main.profile"))

        except ValueError as error:

            db.session.rollback()

            if new_image:
                try:
                    delete_profile_image(new_image)
                except OSError:
                    current_app.logger.exception(
                        "Could not delete rejected profile image."
                    )

            flash(str(error), "danger")

        except Exception:

            db.session.rollback()

            if new_image:
                try:
                    delete_profile_image(new_image)
                except OSError:
                    current_app.logger.exception(
                        "Could not delete temporary profile image."
                    )

            current_app.logger.exception(
                "Profile update failed."
            )

            flash(
                "We couldn't update your profile. Please try again.",
                "danger"
            )

    return render_template(
        "edit_profile.html",
        form=form
    )


# --------------------------------------------------
# PUBLIC STUDENT PROFILE
# --------------------------------------------------

@main.route("/students/<int:user_id>")
def public_profile(user_id):

    profile_user = User.query.get_or_404(user_id)

    listings = (
        ExchangeListing.query
        .filter_by(user_id=profile_user.id)
        .order_by(ExchangeListing.created_at.desc())
        .all()
    )

    return render_template(
        "profile.html",
        profile_user=profile_user,
        listings=listings,
        is_own_profile=(
            current_user.is_authenticated
            and current_user.id == profile_user.id
        )
    )