"""
Fragrance management routes.
"""
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db, Fragrance, Note, FragranceNote
from app.recommender import FragranceRecommender
from app.scraper import FragranticaScraper
from app.embeddings import get_embedder
from app.schemas import (
    FragranceResponse,
    FragranceDetailResponse,
    UserPreferenceCreate,
    UserPreferenceResponse,
    ScrapeRequest,
    ScrapeResponse,
    DatabaseStats
)

router = APIRouter(tags=["fragrances"])
logger = logging.getLogger(__name__)


@router.get(
    "/{fragrance_id}",
    response_model=FragranceDetailResponse,
    summary="Get fragrance details",
    description="Get detailed information about a specific fragrance"
)
async def get_fragrance(
    fragrance_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a fragrance.

    Args:
        fragrance_id: ID of the fragrance
        db: Database session

    Returns:
        FragranceDetailResponse with complete fragrance data
    """
    recommender = FragranceRecommender(db)
    fragrance = recommender.get_fragrance_by_id(fragrance_id)

    if not fragrance:
        raise HTTPException(status_code=404, detail=f"Fragrance {fragrance_id} not found")

    return FragranceDetailResponse.from_orm_with_notes(fragrance)


@router.post(
    "/scrape",
    response_model=ScrapeResponse,
    summary="Scrape and add fragrance",
    description="Scrape a fragrance from Fragrantica and add to database"
)
async def scrape_and_add_fragrance(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Scrape a fragrance from Fragrantica and add it to the database.

    Args:
        request: ScrapeRequest with Fragrantica URL
        background_tasks: FastAPI background tasks
        db: Database session

    Returns:
        ScrapeResponse with result status
    """
    try:
        # Validate URL
        if "fragrantica.com" not in request.url:
            raise HTTPException(
                status_code=400,
                detail="URL must be from fragrantica.com"
            )

        # Check if already exists
        existing = db.query(Fragrance).filter(Fragrance.url == request.url).first()
        if existing:
            return ScrapeResponse(
                success=True,
                fragrance=FragranceResponse(
                    id=existing.id,
                    name=existing.name,
                    brand=existing.brand,
                    year=existing.year,
                    perfumer=existing.perfumer,
                    gender=existing.gender,
                    longevity=existing.longevity,
                    sillage=existing.sillage,
                    rating=existing.rating,
                    votes=existing.votes,
                    url=existing.url,
                    image_url=existing.image_url,
                    description=existing.description,
                    main_accords=existing.get_main_accords(),
                    created_at=existing.created_at,
                    updated_at=existing.updated_at
                ),
                message="Fragrance already exists in database"
            )

        # Scrape the fragrance
        scraper = FragranticaScraper()
        fragrance_data = await scraper.scrape_fragrance(request.url)

        if not fragrance_data:
            raise HTTPException(
                status_code=500,
                detail="Failed to scrape fragrance data"
            )

        # Create fragrance in database
        new_fragrance = Fragrance(
            name=fragrance_data['name'],
            brand=fragrance_data['brand'],
            year=fragrance_data.get('year'),
            perfumer=fragrance_data.get('perfumer'),
            gender=fragrance_data.get('gender'),
            longevity=fragrance_data.get('longevity'),
            sillage=fragrance_data.get('sillage'),
            rating=fragrance_data.get('rating'),
            votes=fragrance_data.get('votes', 0),
            url=fragrance_data['url'],
            image_url=fragrance_data.get('image_url'),
            description=fragrance_data.get('description')
        )

        # Set main accords
        if fragrance_data.get('main_accords'):
            new_fragrance.set_main_accords(fragrance_data['main_accords'])

        db.add(new_fragrance)
        db.flush()  # Get the ID

        # Add notes
        notes_data = fragrance_data.get('notes', {})
        for position in ['top', 'heart', 'base']:
            for note_name in notes_data.get(position, []):
                # Get or create note
                note = db.query(Note).filter(Note.name == note_name).first()
                if not note:
                    note = Note(name=note_name)
                    db.add(note)
                    db.flush()

                # Create fragrance-note relationship
                frag_note = FragranceNote(
                    fragrance_id=new_fragrance.id,
                    note_id=note.id,
                    position=position
                )
                db.add(frag_note)

        db.commit()
        db.refresh(new_fragrance)

        # Generate embedding in background
        embedder = get_embedder()
        background_tasks.add_task(
            embedder.update_fragrance_embedding,
            db,
            new_fragrance.id
        )

        return ScrapeResponse(
            success=True,
            fragrance=FragranceResponse(
                id=new_fragrance.id,
                name=new_fragrance.name,
                brand=new_fragrance.brand,
                year=new_fragrance.year,
                perfumer=new_fragrance.perfumer,
                gender=new_fragrance.gender,
                longevity=new_fragrance.longevity,
                sillage=new_fragrance.sillage,
                rating=new_fragrance.rating,
                votes=new_fragrance.votes,
                url=new_fragrance.url,
                image_url=new_fragrance.image_url,
                description=new_fragrance.description,
                main_accords=new_fragrance.get_main_accords(),
                created_at=new_fragrance.created_at,
                updated_at=new_fragrance.updated_at
            ),
            message="Fragrance successfully scraped and added"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error scraping fragrance: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")


@router.post(
    "/preferences",
    response_model=UserPreferenceResponse,
    summary="Add user preference",
    description="Add or update user preference for a fragrance"
)
async def add_preference(
    preference: UserPreferenceCreate,
    db: Session = Depends(get_db)
):
    """
    Add or update user preference for a fragrance.

    Args:
        preference: UserPreferenceCreate with fragrance ID and rating
        db: Database session

    Returns:
        UserPreferenceResponse with saved preference
    """
    try:
        recommender = FragranceRecommender(db)

        # Check if fragrance exists
        fragrance = recommender.get_fragrance_by_id(preference.fragrance_id)
        if not fragrance:
            raise HTTPException(
                status_code=404,
                detail=f"Fragrance {preference.fragrance_id} not found"
            )

        # Add preference
        user_pref = recommender.add_user_preference(
            session_id=preference.session_id,
            fragrance_id=preference.fragrance_id,
            rating=preference.rating
        )

        return UserPreferenceResponse(
            id=user_pref.id,
            fragrance_id=user_pref.fragrance_id,
            rating=user_pref.rating,
            session_id=user_pref.session_id,
            timestamp=user_pref.timestamp
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add preference: {str(e)}")


@router.get(
    "/preferences/{session_id}",
    response_model=List[UserPreferenceResponse],
    summary="Get user preferences",
    description="Get all preferences for a user session"
)
async def get_preferences(
    session_id: str,
    min_rating: int = None,
    db: Session = Depends(get_db)
):
    """
    Get user preferences for a session.

    Args:
        session_id: User session ID
        min_rating: Minimum rating filter (optional)
        db: Database session

    Returns:
        List of UserPreferenceResponse
    """
    try:
        recommender = FragranceRecommender(db)
        preferences = recommender.get_user_preferences(session_id, min_rating=min_rating)

        return [
            UserPreferenceResponse(
                id=pref.id,
                fragrance_id=pref.fragrance_id,
                rating=pref.rating,
                session_id=pref.session_id,
                timestamp=pref.timestamp
            )
            for pref in preferences
        ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get preferences: {str(e)}")


@router.get(
    "/stats/database",
    response_model=DatabaseStats,
    summary="Get database statistics",
    description="Get statistics about the fragrance database"
)
async def get_database_stats(db: Session = Depends(get_db)):
    """
    Get database statistics.

    Args:
        db: Database session

    Returns:
        DatabaseStats with various statistics
    """
    try:
        from app.database import UserPreference, Embedding

        total_fragrances = db.query(Fragrance).count()
        total_notes = db.query(Note).count()
        total_preferences = db.query(UserPreference).count()
        total_embeddings = db.query(Embedding).count()

        # Count by gender
        fragrances_by_gender = {}
        for gender in ['male', 'female', 'unisex']:
            count = db.query(Fragrance).filter(Fragrance.gender == gender).count()
            fragrances_by_gender[gender] = count

        # Average rating
        from sqlalchemy import func
        avg_rating = db.query(func.avg(Fragrance.rating)).scalar()

        return DatabaseStats(
            total_fragrances=total_fragrances,
            total_notes=total_notes,
            total_preferences=total_preferences,
            total_embeddings=total_embeddings,
            fragrances_by_gender=fragrances_by_gender,
            average_rating=float(avg_rating) if avg_rating else None
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")
