
from sqlalchemy import Column, Integer, String, ForeignKey
from database.connection import Base


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, nullable=False)
    skill = Column(String, nullable=False)

    candidate_type = Column(
        String,
        nullable=False,
        default="technical"
    )

    # One registered user can have only one linked candidate profile.
    # Nullable so existing test candidates remain unchanged.
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=True,
        index=True
    )
