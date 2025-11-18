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
