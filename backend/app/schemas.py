"""
Pydantic models for API request/response validation.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


# Note schemas
class NoteBase(BaseModel):
    """Base schema for fragrance notes."""
    name: str
    category: Optional[str] = None


class NoteCreate(NoteBase):
    """Schema for creating a note."""
    pass


class NoteResponse(NoteBase):
    """Schema for note responses."""
    id: int

    class Config:
        from_attributes = True


# Main Accord schema
class MainAccord(BaseModel):
    """Schema for main accords with intensity."""
    name: str
    intensity: float = Field(..., ge=0.0, le=1.0, description="Intensity from 0 to 1")


# Fragrance Note Position schema
class FragranceNotePosition(BaseModel):
    """Schema for notes in a specific position."""
    note: NoteResponse
    position: str = Field(..., pattern="^(top|heart|base)$")
    intensity: Optional[float] = Field(None, ge=0.0, le=1.0)

    class Config:
        from_attributes = True


# Pyramid schemas
class PyramidInput(BaseModel):
    """Schema for custom scent pyramid input."""
    top_notes: List[str] = Field(default_factory=list, description="Top notes")
    heart_notes: List[str] = Field(default_factory=list, description="Heart/middle notes")
    base_notes: List[str] = Field(default_factory=list, description="Base notes")

    @validator('top_notes', 'heart_notes', 'base_notes', pre=True)
    def remove_empty_strings(cls, v):
        """Remove empty strings from note lists."""
        if isinstance(v, list):
            return [note.strip() for note in v if note and note.strip()]
        return v


class NotePyramid(BaseModel):
    """Schema for fragrance note pyramid."""
    top: List[str] = Field(default_factory=list)
    heart: List[str] = Field(default_factory=list)
    base: List[str] = Field(default_factory=list)


# Fragrance schemas
class FragranceBase(BaseModel):
    """Base schema for fragrances."""
    name: str
    brand: str
    year: Optional[int] = None
    perfumer: Optional[str] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|unisex)$")
    longevity: Optional[float] = Field(None, ge=1.0, le=5.0)
    sillage: Optional[float] = Field(None, ge=1.0, le=5.0)
    rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    votes: int = 0
    url: str
    image_url: Optional[str] = None
    description: Optional[str] = None


class FragranceCreate(FragranceBase):
    """Schema for creating a fragrance."""
    main_accords: List[MainAccord] = Field(default_factory=list)
    notes: NotePyramid


class FragranceResponse(FragranceBase):
    """Schema for fragrance responses."""
    id: int
    main_accords: List[MainAccord] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    @validator('main_accords', pre=True)
    def parse_main_accords(cls, v):
        """Parse main_accords from JSON string if needed."""
        if isinstance(v, str):
            import json
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return []
        return v if v else []


class FragranceDetailResponse(FragranceResponse):
    """Detailed fragrance response with notes pyramid."""
    notes: NotePyramid

    @classmethod
    def from_orm_with_notes(cls, fragrance):
        """Create response from ORM object with notes."""
        # Get notes by position
        top_notes = [n.name for n in fragrance.get_notes_by_position('top')]
        heart_notes = [n.name for n in fragrance.get_notes_by_position('heart')]
        base_notes = [n.name for n in fragrance.get_notes_by_position('base')]

        # Create base response
        data = {
            'id': fragrance.id,
            'name': fragrance.name,
            'brand': fragrance.brand,
            'year': fragrance.year,
            'perfumer': fragrance.perfumer,
            'gender': fragrance.gender,
            'longevity': fragrance.longevity,
            'sillage': fragrance.sillage,
            'rating': fragrance.rating,
            'votes': fragrance.votes,
            'url': fragrance.url,
            'image_url': fragrance.image_url,
            'description': fragrance.description,
            'main_accords': fragrance.get_main_accords(),
            'created_at': fragrance.created_at,
            'updated_at': fragrance.updated_at,
            'notes': {
                'top': top_notes,
                'heart': heart_notes,
                'base': base_notes
            }
        }

        return cls(**data)


class FragranceWithSimilarity(BaseModel):
    """Schema for fragrance with similarity score."""
    fragrance: FragranceResponse
    similarity: float = Field(..., ge=0.0, le=1.0, description="Similarity score from 0 to 1")


# Search schemas
class SearchQuery(BaseModel):
    """Schema for search requests."""
    query: str = Field(..., min_length=1, description="Search query")
    limit: int = Field(20, ge=1, le=100, description="Maximum number of results")


class SearchResponse(BaseModel):
    """Schema for search results."""
    results: List[FragranceResponse]
    total: int
    query: str


# Recommendation schemas
class RecommendByPyramidRequest(PyramidInput):
    """Request schema for pyramid-based recommendations."""
    limit: int = Field(10, ge=1, le=50)
    min_similarity: float = Field(0.0, ge=0.0, le=1.0)


class RecommendBySimilarRequest(BaseModel):
    """Request schema for similarity-based recommendations."""
    fragrance_id: int
    limit: int = Field(10, ge=1, le=50)
    min_similarity: float = Field(0.0, ge=0.0, le=1.0)


class RecommendByPreferencesRequest(BaseModel):
    """Request schema for preference-based recommendations."""
    liked_fragrance_ids: List[int] = Field(..., min_items=1)
    disliked_fragrance_ids: List[int] = Field(default_factory=list)
    limit: int = Field(10, ge=1, le=50)
    min_similarity: float = Field(0.0, ge=0.0, le=1.0)


class HybridRecommendRequest(BaseModel):
    """Request schema for hybrid recommendations."""
    fragrance_id: int
    user_preferences: List[int] = Field(default_factory=list)
    limit: int = Field(10, ge=1, le=50)
    alpha: float = Field(0.7, ge=0.0, le=1.0, description="Weight for content-based (0-1)")


class RecommendationResponse(BaseModel):
    """Schema for recommendation results."""
    recommendations: List[FragranceWithSimilarity]
    total: int


# User preference schemas
class UserPreferenceCreate(BaseModel):
    """Schema for creating user preference."""
    fragrance_id: int
    rating: int = Field(..., ge=1, le=5, description="Rating from 1 (dislike) to 5 (love)")
    session_id: str = Field(..., min_length=1)


class UserPreferenceResponse(BaseModel):
    """Schema for user preference response."""
    id: int
    fragrance_id: int
    rating: int
    session_id: str
    timestamp: datetime

    class Config:
        from_attributes = True


# Scraping schemas
class ScrapeRequest(BaseModel):
    """Schema for scraping request."""
    url: str = Field(..., description="Fragrantica URL to scrape")


class ScrapeResponse(BaseModel):
    """Schema for scraping response."""
    success: bool
    fragrance: Optional[FragranceResponse] = None
    message: str


# Statistics schemas
class DatabaseStats(BaseModel):
    """Schema for database statistics."""
    total_fragrances: int
    total_notes: int
    total_preferences: int
    total_embeddings: int
    fragrances_by_gender: Dict[str, int]
    average_rating: Optional[float]


# Error schemas
class ErrorResponse(BaseModel):
    """Schema for error responses."""
    error: str
    detail: Optional[str] = None
    status_code: int


# Contextual recommendation schemas
class ContextualRecommendRequest(BaseModel):
    """Request schema for contextual recommendations."""
    season: Optional[str] = Field(None, pattern="^(spring|summer|fall|winter)$")
    occasion: Optional[str] = Field(None, pattern="^(office|casual|date|evening|sport|formal)$")
    time_of_day: Optional[str] = Field(None, pattern="^(morning|afternoon|evening|night)$")
    gender: Optional[str] = Field(None, pattern="^(male|female|unisex)$")
    limit: int = Field(10, ge=1, le=50)


class FragranceWithExplanation(BaseModel):
    """Schema for fragrance with explanation."""
    fragrance: FragranceResponse
    score: float = Field(..., ge=0.0, le=1.0)
    explanation: str


class ContextualRecommendationResponse(BaseModel):
    """Schema for contextual recommendation results."""
    recommendations: List[FragranceWithExplanation]
    total: int
    context: Dict[str, Optional[str]]


# User profile analysis schemas
class UserProfileAnalysis(BaseModel):
    """Schema for user profile analysis."""
    total_likes: int
    favorite_families: Dict[str, int]
    favorite_brands: Dict[str, int]
    favorite_notes: Dict[str, int]
    average_rating: float


# Complementary fragrance schemas
class ComplementaryFragrance(BaseModel):
    """Schema for complementary fragrance."""
    fragrance: FragranceResponse
    explanation: str


class ComplementaryFragrancesResponse(BaseModel):
    """Schema for complementary fragrances response."""
    fragrances: List[ComplementaryFragrance]
    reference: FragranceResponse


# Advanced filter schemas
class AdvancedFilterRequest(BaseModel):
    """Schema for advanced filtering."""
    query: Optional[str] = None
    brands: Optional[List[str]] = None
    perfumers: Optional[List[str]] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|unisex)$")
    year_min: Optional[int] = Field(None, ge=1900, le=2030)
    year_max: Optional[int] = Field(None, ge=1900, le=2030)
    rating_min: Optional[float] = Field(None, ge=1.0, le=5.0)
    rating_max: Optional[float] = Field(None, ge=1.0, le=5.0)
    longevity_min: Optional[float] = Field(None, ge=1.0, le=5.0)
    sillage_min: Optional[float] = Field(None, ge=1.0, le=5.0)
    required_notes: Optional[List[str]] = None
    excluded_notes: Optional[List[str]] = None
    note_families: Optional[List[str]] = None
    limit: int = Field(20, ge=1, le=100)


# Health check schema
class HealthCheck(BaseModel):
    """Schema for health check response."""
    status: str
    database: str
    embeddings_model: str
    version: str = "0.1.0"
