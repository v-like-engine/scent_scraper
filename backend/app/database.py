"""
Database models and setup for fragrance recommender system.
"""
from datetime import datetime
from typing import List, Optional
import json

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text,
    LargeBinary,
    Index,
    Table,
    Boolean,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, Session
from sqlalchemy.pool import StaticPool

Base = declarative_base()


class Fragrance(Base):
    """Main fragrance table storing core fragrance information."""

    __tablename__ = "fragrances"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    brand = Column(String(255), nullable=False, index=True)
    year = Column(Integer, nullable=True)
    perfumer = Column(String(500), nullable=True)
    gender = Column(String(20), nullable=True)  # male/female/unisex
    main_accords = Column(Text, nullable=True)  # JSON array
    longevity = Column(Float, nullable=True)  # 1-5 scale
    sillage = Column(Float, nullable=True)  # 1-5 scale
    rating = Column(Float, nullable=True)  # 1-5 scale
    votes = Column(Integer, default=0)
    url = Column(String(500), unique=True, nullable=False)
    image_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    notes = relationship("FragranceNote", back_populates="fragrance", cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="fragrance", cascade="all, delete-orphan")
    embedding = relationship("Embedding", back_populates="fragrance", uselist=False, cascade="all, delete-orphan")

    def get_main_accords(self) -> List[dict]:
        """Parse main_accords JSON field."""
        if self.main_accords:
            try:
                return json.loads(self.main_accords)
            except json.JSONDecodeError:
                return []
        return []

    def set_main_accords(self, accords: List[dict]):
        """Set main_accords as JSON string."""
        self.main_accords = json.dumps(accords)

    def get_notes_by_position(self, position: str) -> List["Note"]:
        """Get notes for a specific position (top/heart/base)."""
        return [fn.note for fn in self.notes if fn.position == position]

    def __repr__(self):
        return f"<Fragrance(id={self.id}, name='{self.name}', brand='{self.brand}')>"


class Note(Base):
    """Table storing unique fragrance notes."""

    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=True)  # citrus/floral/woody/spicy/etc

    # Relationships
    fragrances = relationship("FragranceNote", back_populates="note")

    def __repr__(self):
        return f"<Note(id={self.id}, name='{self.name}', category='{self.category}')>"


class FragranceNote(Base):
    """Many-to-many relationship between fragrances and notes."""

    __tablename__ = "fragrance_notes"

    id = Column(Integer, primary_key=True)
    fragrance_id = Column(Integer, ForeignKey("fragrances.id"), nullable=False)
    note_id = Column(Integer, ForeignKey("notes.id"), nullable=False)
    position = Column(String(20), nullable=False)  # top/heart/base
    intensity = Column(Float, nullable=True)  # 0-1 scale, optional

    # Relationships
    fragrance = relationship("Fragrance", back_populates="notes")
    note = relationship("Note", back_populates="fragrances")

    # Indexes for faster queries
    __table_args__ = (
        Index('ix_fragrance_notes_fragrance_id', 'fragrance_id'),
        Index('ix_fragrance_notes_note_id', 'note_id'),
        Index('ix_fragrance_notes_position', 'position'),
    )

    def __repr__(self):
        return f"<FragranceNote(fragrance_id={self.fragrance_id}, note_id={self.note_id}, position='{self.position}')>"


class UserPreference(Base):
    """Table storing user preferences (likes/dislikes)."""

    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    fragrance_id = Column(Integer, ForeignKey("fragrances.id"), nullable=False)
    rating = Column(Integer, nullable=False)  # 1-5 scale (1-2: dislike, 4-5: like)
    session_id = Column(String(255), nullable=False, index=True)  # For anonymous users
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationships
    fragrance = relationship("Fragrance", back_populates="preferences")

    __table_args__ = (
        Index('ix_user_preferences_session_id', 'session_id'),
        Index('ix_user_preferences_fragrance_id', 'fragrance_id'),
    )

    def __repr__(self):
        return f"<UserPreference(fragrance_id={self.fragrance_id}, rating={self.rating}, session='{self.session_id}')>"


class Embedding(Base):
    """Table storing vector embeddings for fragrances."""

    __tablename__ = "embeddings"

    fragrance_id = Column(Integer, ForeignKey("fragrances.id"), primary_key=True)
    embedding = Column(LargeBinary, nullable=False)  # Serialized numpy array
    model_version = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    fragrance = relationship("Fragrance", back_populates="embedding")

    def __repr__(self):
        return f"<Embedding(fragrance_id={self.fragrance_id}, model='{self.model_version}')>"


# Database setup and session management
class DatabaseManager:
    """Manages database connections and sessions."""

    def __init__(self, database_url: str = "sqlite:///./data/fragrances.db"):
        """Initialize database manager with connection URL."""
        self.database_url = database_url

        # Create engine with appropriate settings for SQLite
        if database_url.startswith("sqlite"):
            self.engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=False  # Set to True for SQL debugging
            )
        else:
            self.engine = create_engine(database_url, echo=False)

        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    def create_tables(self):
        """Create all tables in the database."""
        Base.metadata.create_all(bind=self.engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    def drop_tables(self):
        """Drop all tables (use with caution!)."""
        Base.metadata.drop_all(bind=self.engine)


# Dependency for FastAPI
def get_db():
    """FastAPI dependency for database sessions."""
    db = DatabaseManager().get_session()
    try:
        yield db
    finally:
        db.close()


# Initialize database manager (singleton pattern)
db_manager = None


def init_db(database_url: str = "sqlite:///./data/fragrances.db") -> DatabaseManager:
    """Initialize the database manager singleton."""
    global db_manager
    if db_manager is None:
        db_manager = DatabaseManager(database_url)
        db_manager.create_tables()
    return db_manager


def get_db_manager() -> DatabaseManager:
    """Get the database manager instance."""
    global db_manager
    if db_manager is None:
        return init_db()
    return db_manager


# Collection and Review models

# Association table for collections and fragrances
collection_fragrances = Table(
    'collection_fragrances',
    Base.metadata,
    Column('collection_id', Integer, ForeignKey('collections.id')),
    Column('fragrance_id', Integer, ForeignKey('fragrances.id')),
    Column('added_at', DateTime, default=datetime.utcnow)
)


class Collection(Base):
    """User fragrance collections."""

    __tablename__ = "collections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(255), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    fragrances = relationship(
        'Fragrance',
        secondary=collection_fragrances,
        backref='collections'
    )

    def __repr__(self):
        return f"<Collection(id={self.id}, name='{self.name}', user='{self.user_id}')>"


class FragranceReview(Base):
    """User reviews for fragrances."""

    __tablename__ = "fragrance_reviews"

    id = Column(Integer, primary_key=True, index=True)
    fragrance_id = Column(Integer, ForeignKey('fragrances.id'), nullable=False)
    user_id = Column(String(255), nullable=False, index=True)
    rating = Column(Float, nullable=False)  # 1-5 scale
    review_text = Column(Text, nullable=True)
    longevity_rating = Column(Integer, nullable=True)  # 1-5
    sillage_rating = Column(Integer, nullable=True)  # 1-5
    season_tags = Column(Text, nullable=True)  # JSON array
    occasion_tags = Column(Text, nullable=True)  # JSON array
    helpful_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    fragrance = relationship('Fragrance', backref='reviews')

    __table_args__ = (
        Index('ix_fragrance_reviews_fragrance_id', 'fragrance_id'),
        Index('ix_fragrance_reviews_user_id', 'user_id'),
    )

    def get_season_tags(self) -> List[str]:
        """Parse season_tags JSON field."""
        if self.season_tags:
            try:
                return json.loads(self.season_tags)
            except json.JSONDecodeError:
                return []
        return []

    def set_season_tags(self, tags: List[str]):
        """Set season_tags as JSON string."""
        self.season_tags = json.dumps(tags)

    def get_occasion_tags(self) -> List[str]:
        """Parse occasion_tags JSON field."""
        if self.occasion_tags:
            try:
                return json.loads(self.occasion_tags)
            except json.JSONDecodeError:
                return []
        return []

    def set_occasion_tags(self, tags: List[str]):
        """Set occasion_tags as JSON string."""
        self.occasion_tags = json.dumps(tags)

    def __repr__(self):
        return f"<FragranceReview(id={self.id}, fragrance_id={self.fragrance_id}, rating={self.rating})>"
