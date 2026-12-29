
import sys
from pathlib import Path

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import db
from app.models import Skill


skills = [
    # Programming
    ("Python", "Programming", "Learn Python programming, problem-solving and automation."),
    ("Java", "Programming", "Explore Java programming and object-oriented concepts."),
    ("C Programming", "Programming", "Learn programming fundamentals using C."),
    ("JavaScript", "Programming", "Build interactive applications using JavaScript."),

    # Web Development
    ("HTML", "Web Development", "Learn to structure web pages using HTML."),
    ("CSS", "Web Development", "Create responsive and attractive website designs."),
    ("React", "Web Development", "Build interactive user interfaces with React."),
    ("Flask", "Web Development", "Build web applications using Python Flask."),

    # Design
    ("UI/UX Design", "Design", "Learn user interface and user experience design."),
    ("Figma", "Design", "Create wireframes, prototypes and interface designs."),
    ("Graphic Design", "Design", "Explore visual communication and graphic design."),

    # Creative Arts
    ("Video Editing", "Creative Arts", "Learn video editing and storytelling techniques."),
    ("Photography", "Creative Arts", "Improve photography and composition skills."),
    ("Animation", "Creative Arts", "Explore animation and motion graphics."),

    # Communication
    ("Public Speaking", "Communication", "Develop confidence and presentation skills."),
    ("English Communication", "Communication", "Improve spoken and written English."),

    # Business
    ("Digital Marketing", "Business", "Learn online marketing and audience growth."),
    ("Excel", "Business", "Learn spreadsheets, formulas and data analysis."),
]


def seed_skills():
    app = create_app()

    with app.app_context():
        added_count = 0
        existing_count = 0

        try:
            for name, category, description in skills:
                existing_skill = Skill.query.filter_by(name=name).first()

                if existing_skill:
                    existing_count += 1
                    continue

                db.session.add(
                    Skill(
                        name=name,
                        category=category,
                        description=description
                    )
                )

                added_count += 1

            db.session.commit()

            print("\nSkill catalogue seeding completed!")
            print(f"New skills added: {added_count}")
            print(f"Already existing: {existing_count}")
            print(f"Total skills: {Skill.query.count()}")

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    seed_skills()
