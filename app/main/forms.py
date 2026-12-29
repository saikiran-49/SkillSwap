
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional


class ProfileForm(FlaskForm):

    name = StringField(
        "Full name",
        validators=[
            DataRequired(message="Please enter your name."),
            Length(min=2, max=100)
        ]
    )

    bio = TextAreaField(
        "About me",
        validators=[
            Optional(),
            Length(
                max=500,
                message="Bio cannot exceed 500 characters."
            )
        ]
    )

    location = StringField(
        "Location",
        validators=[
            Optional(),
            Length(max=120)
        ]
    )

    profile_image = FileField(
        "Profile picture",
        validators=[
            Optional(),
            FileAllowed(
                ["jpg", "jpeg", "png", "webp"],
                "Only JPG, JPEG, PNG and WEBP images are allowed."
            )
        ]
    )

    submit = SubmitField("Save changes")
