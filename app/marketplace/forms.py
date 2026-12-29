
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    SelectField,
    TextAreaField,
    SubmitField
)
from wtforms.validators import (
    DataRequired,
    InputRequired,
    Length,
    Optional
)


class ExchangeListingForm(FlaskForm):

    title = StringField(
        "Listing title",
        validators=[
            DataRequired(message="Please enter a listing title."),
            Length(min=5, max=150)
        ]
    )

    teach_skill_id = SelectField(
        "I can teach",
        coerce=int,
        validators=[
            InputRequired(message="Please select a skill you can teach.")
        ]
    )

    learn_skill_id = SelectField(
        "I want to learn",
        coerce=int,
        validators=[
            InputRequired(message="Please select a skill you want to learn.")
        ]
    )

    description = TextAreaField(
        "Description",
        validators=[
            DataRequired(message="Please describe your exchange."),
            Length(min=10, max=2000)
        ]
    )

    availability = StringField(
        "Availability",
        validators=[
            Optional(),
            Length(max=150)
        ]
    )

    submit = SubmitField("Publish exchange")


class ExchangeRequestForm(FlaskForm):

    message = TextAreaField(
        "Your message",
        validators=[
            DataRequired(message="Please write a message."),
            Length(
                min=10,
                max=1000,
                message="Your message must be between 10 and 1000 characters."
            )
        ]
    )

    submit = SubmitField("Send exchange request")
