
from urllib.parse import urlsplit

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from flask_login import (
    login_user,
    logout_user,
    current_user,
    login_required
)

from app.auth import auth
from app.auth.forms import RegistrationForm, LoginForm
from app.extensions import db
from app.models import User


@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegistrationForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash(
                "An account with this email already exists.",
                "danger"
            )
            return render_template("auth/register.html", form=form)

        user = User(
            name=form.name.data.strip(),
            email=email
        )

        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.commit()

            flash(
                "Your account has been created. Please log in.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except Exception:
            db.session.rollback()

            flash(
                "We couldn't create your account. Please try again.",
                "danger"
            )

    return render_template("auth/register.html", form=form)


@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(form.password.data):

            login_user(user)

            flash(
                f"Welcome back, {user.name}!",
                "success"
            )

            next_page = request.args.get("next")

            if next_page:
                parsed_url = urlsplit(next_page)

                is_safe_url = (
                    not parsed_url.scheme
                    and not parsed_url.netloc
                    and parsed_url.path.startswith("/")
                    and not parsed_url.path.startswith("//")
                    and "\\" not in next_page
                )

                if not is_safe_url:
                    next_page = None

            return redirect(
                next_page or url_for("main.home")
            )

        flash(
            "Invalid email address or password.",
            "danger"
        )

    return render_template("auth/login.html", form=form)


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash(
        "You have successfully logged out.",
        "success"
    )

    return redirect(url_for("main.home"))
