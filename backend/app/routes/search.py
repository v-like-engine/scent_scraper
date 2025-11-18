"""
Search routes for fragrance discovery.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.recommender import FragranceRecommender
from app.schemas import (
    FragranceResponse,
    SearchResponse,
    ErrorResponse
)

router = APIRouter(tags=["search"])


@router.get(
    "/fragrances",
    response_model=SearchResponse,
    summary="Search fragrances",
    description="Search fragrances by name or brand"
)
async def search_fragrances(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    db: Session = Depends(get_db)
):
    """
    Search for fragrances by name or brand.

    Args:
        q: Search query string
        limit: Maximum number of results (1-100)
        db: Database session

    Returns:
        SearchResponse with matching fragrances
    """
    try:
        recommender = FragranceRecommender(db)
        results = recommender.search_fragrances(q, limit=limit)

        # Convert to response schema
        fragrance_responses = []
        for fragrance in results:
            fragrance_responses.append(
                FragranceResponse(
                    id=fragrance.id,
                    name=fragrance.name,
                    brand=fragrance.brand,
                    year=fragrance.year,
                    perfumer=fragrance.perfumer,
                    gender=fragrance.gender,
                    longevity=fragrance.longevity,
                    sillage=fragrance.sillage,
                    rating=fragrance.rating,
                    votes=fragrance.votes,
                    url=fragrance.url,
                    image_url=fragrance.image_url,
                    description=fragrance.description,
                    main_accords=fragrance.get_main_accords(),
                    created_at=fragrance.created_at,
                    updated_at=fragrance.updated_at
                )
            )

        return SearchResponse(
            results=fragrance_responses,
            total=len(fragrance_responses),
            query=q
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get(
    "/autocomplete",
    response_model=List[str],
    summary="Autocomplete suggestions",
    description="Get autocomplete suggestions for fragrance search"
)
async def autocomplete(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of suggestions"),
    db: Session = Depends(get_db)
):
    """
    Get autocomplete suggestions for fragrance names.

    Args:
        q: Query string
        limit: Maximum number of suggestions
        db: Database session

    Returns:
        List of fragrance name suggestions
    """
    try:
        recommender = FragranceRecommender(db)
        results = recommender.search_fragrances(q, limit=limit)

        # Return list of fragrance names
        suggestions = [f"{f.name} - {f.brand}" for f in results]

        return suggestions

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Autocomplete failed: {str(e)}")


@router.post(
    "/advanced",
    response_model=SearchResponse,
    summary="Advanced fragrance search",
    description="Search fragrances with advanced filters"
)
async def advanced_search(
    filters: 'AdvancedFilterRequest',
    db: Session = Depends(get_db)
):
    """
    Advanced search with multiple filters.

    Args:
        filters: AdvancedFilterRequest with filter criteria
        db: Database session

    Returns:
        SearchResponse with matching fragrances
    """
    try:
        from app.schemas import AdvancedFilterRequest
        from app.note_families import get_note_family
        from sqlalchemy import func

        query = db.query(Fragrance)

        # Text search
        if filters.query:
            search_term = f"%{filters.query}%"
            query = query.filter(
                or_(
                    Fragrance.name.ilike(search_term),
                    Fragrance.brand.ilike(search_term),
                    Fragrance.perfumer.ilike(search_term)
                )
            )

        # Brand filter
        if filters.brands:
            query = query.filter(Fragrance.brand.in_(filters.brands))

        # Perfumer filter
        if filters.perfumers:
            query = query.filter(Fragrance.perfumer.in_(filters.perfumers))

        # Gender filter
        if filters.gender:
            query = query.filter(
                or_(
                    Fragrance.gender == filters.gender,
                    Fragrance.gender == 'unisex'
                )
            )

        # Year range
        if filters.year_min:
            query = query.filter(Fragrance.year >= filters.year_min)
        if filters.year_max:
            query = query.filter(Fragrance.year <= filters.year_max)

        # Rating range
        if filters.rating_min:
            query = query.filter(Fragrance.rating >= filters.rating_min)
        if filters.rating_max:
            query = query.filter(Fragrance.rating <= filters.rating_max)

        # Longevity filter
        if filters.longevity_min:
            query = query.filter(Fragrance.longevity >= filters.longevity_min)

        # Sillage filter
        if filters.sillage_min:
            query = query.filter(Fragrance.sillage >= filters.sillage_min)

        # Get results so far
        fragrances = query.all()

        # Note filters (requires checking relationships)
        if filters.required_notes or filters.excluded_notes or filters.note_families:
            filtered_fragrances = []

            for fragrance in fragrances:
                # Get all notes for this fragrance
                all_notes = []
                for position in ['top', 'heart', 'base']:
                    notes = fragrance.get_notes_by_position(position)
                    all_notes.extend([n.name.lower() for n in notes])

                # Check required notes
                if filters.required_notes:
                    required_lower = [n.lower() for n in filters.required_notes]
                    if not all(req in all_notes for req in required_lower):
                        continue

                # Check excluded notes
                if filters.excluded_notes:
                    excluded_lower = [n.lower() for n in filters.excluded_notes]
                    if any(exc in all_notes for exc in excluded_lower):
                        continue

                # Check note families
                if filters.note_families:
                    frag_families = set()
                    for note in all_notes:
                        family = get_note_family(note)
                        if family != 'unknown':
                            frag_families.add(family)

                    required_families = set(f.lower() for f in filters.note_families)
                    if not required_families.intersection(frag_families):
                        continue

                filtered_fragrances.append(fragrance)

            fragrances = filtered_fragrances

        # Limit results
        fragrances = fragrances[:filters.limit]

        # Convert to response schema
        fragrance_responses = []
        for fragrance in fragrances:
            fragrance_responses.append(
                FragranceResponse(
                    id=fragrance.id,
                    name=fragrance.name,
                    brand=fragrance.brand,
                    year=fragrance.year,
                    perfumer=fragrance.perfumer,
                    gender=fragrance.gender,
                    longevity=fragrance.longevity,
                    sillage=fragrance.sillage,
                    rating=fragrance.rating,
                    votes=fragrance.votes,
                    url=fragrance.url,
                    image_url=fragrance.image_url,
                    description=fragrance.description,
                    main_accords=fragrance.get_main_accords(),
                    created_at=fragrance.created_at,
                    updated_at=fragrance.updated_at
                )
            )

        return SearchResponse(
            results=fragrance_responses,
            total=len(fragrance_responses),
            query=filters.query or "advanced search"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Advanced search failed: {str(e)}")


@router.get(
    "/brands",
    response_model=List[str],
    summary="Get all brands",
    description="Get list of all fragrance brands"
)
async def get_brands(db: Session = Depends(get_db)):
    """Get list of all brands in the database."""
    try:
        from sqlalchemy import func, distinct

        brands = db.query(distinct(Fragrance.brand)).filter(
            Fragrance.brand.isnot(None)
        ).order_by(Fragrance.brand).all()

        return [b[0] for b in brands if b[0]]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get brands: {str(e)}")


@router.get(
    "/perfumers",
    response_model=List[str],
    summary="Get all perfumers",
    description="Get list of all perfumers"
)
async def get_perfumers(db: Session = Depends(get_db)):
    """Get list of all perfumers in the database."""
    try:
        from sqlalchemy import distinct

        perfumers = db.query(distinct(Fragrance.perfumer)).filter(
            Fragrance.perfumer.isnot(None)
        ).order_by(Fragrance.perfumer).all()

        return [p[0] for p in perfumers if p[0]]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get perfumers: {str(e)}")


@router.get(
    "/notes",
    response_model=List[str],
    summary="Get all notes",
    description="Get list of all fragrance notes"
)
async def get_all_notes(db: Session = Depends(get_db)):
    """Get list of all notes in the database."""
    try:
        from app.database import Note

        notes = db.query(Note.name).order_by(Note.name).all()

        return [n[0] for n in notes]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get notes: {str(e)}")
