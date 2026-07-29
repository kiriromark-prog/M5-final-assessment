from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import Column, Integer, String, Text, Boolean, Date, ForeignKey
from sqlalchemy.orm import relationship, validates
from database import Base

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    badge_number = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default='Investigator')  # e.g., Investigator, Admin

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Evidence(Base):
    __tablename__ = 'evidences'

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    evidence_type = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    image_filename = Column(String, nullable=True)  # Store image filename
    secured = Column(Boolean, default=False, nullable=False)

    # Relationships
    case_evidences = relationship('CaseEvidence', back_populates='evidence', cascade='all, delete-orphan')

    @validates('name')
    def validate_name(self, key, value):
        if not value or not value.strip():
            raise ValueError("Evidence name cannot be empty.")
        return value.strip()


class Case(Base):
    __tablename__ = 'cases'

    id = Column(Integer, primary_key=True)
    case_number = Column(String, unique=True, nullable=False)
    title = Column(String, nullable=False)
    crime_type = Column(String, nullable=False)
    status = Column(String, nullable=False, default='Open')
    opened_date = Column(Date, nullable=False, default=date.today)
    lead_investigator = Column(String, nullable=False)

    # Relationships
    case_evidences = relationship('CaseEvidence', back_populates='case', cascade='all, delete-orphan')


class CaseEvidence(Base):
    __tablename__ = 'case_evidences'

    id = Column(Integer, primary_key=True)
    case_id = Column(Integer, ForeignKey('cases.id'), nullable=False)
    evidence_id = Column(Integer, ForeignKey('evidences.id'), nullable=False)
    importance = Column(String, nullable=False)
    found_location = Column(String, nullable=False)
    confidence_score = Column(Integer, nullable=False)
    collected_date = Column(Date, nullable=False, default=date.today)

    case = relationship('Case', back_populates='case_evidences')
    evidence = relationship('Evidence', back_populates='case_evidences')