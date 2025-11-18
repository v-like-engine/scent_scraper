"""
Recommendation routes for finding similar fragrances.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session

from app.database import get_db
from app.recommender import FragranceRecommender
from app.schemas import (
    FragranceResponse,
    FragranceWithSimilarity,
    RecommendationResponse,
    PyramidInput,
    RecommendByPreferencesRequest,
    HybridRecommendRequest,
    ErrorResponse
)

router = APIRouter(tags=["recommendations"])


@router.post(
    "/by-pyramid",
    response_model=RecommendationResponse,
    summary="Recommend by scent pyramid",
    description="Find similar fragrances based on custom note pyramid"
)
async def recommend_by_pyramid(
    request: PyramidInput,
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results"),
    min_similarity: float = Query(0.0, ge=0.0, le=1.0, description="Minimum similarity threshold"),
    db: Session = Depends(get_db)
):
    """
    Recommend fragrances based on a custom scent pyramid.

    Args:
        request: PyramidInput with top, heart, and base notes
        limit: Maximum number of recommendations
        min_similarity: Minimum similarity score
        db: Database session

    Returns:
        RecommendationResponse with similar fragrances
    """
    try:
        recommender = FragranceRecommender(db)

        # Get recommendations
        results = recommender.find_similar_by_pyramid(
            top_notes=request.top_notes,
            heart_notes=request.heart_notes,
            base_notes=request.base_notes,
            limit=limit,
            min_similarity=min_similarity
        )

        # Convert to response schema
        recommendations = []
        for fragrance, similarity in results:
            fragrance_response = FragranceResponse(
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

            recommendations.append(
                FragranceWithSimilarity(
                    fragrance=fragrance_response,
                    similarity=similarity
                )
            )

        return RecommendationResponse(
            recommendations=recommendations,
            total=len(recommendations)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")


@router.get(
    "/similar/{fragrance_id}",
    response_model=RecommendationResponse,
    summary="Get similar fragrances",
    description="Find fragrances similar to a given fragrance using embeddings"
)
async def get_similar_fragrances(
    fragrance_id: int,
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results"),
    min_similarity: float = Query(0.0, ge=0.0, le=1.0, description="Minimum similarity threshold"),
    db: Session = Depends(get_db)
):
    """
    Get fragrances similar to a specific fragrance.

    Args:
        fragrance_id: ID of the reference fragrance
        limit: Maximum number of recommendations
        min_similarity: Minimum similarity score
        db: Database session

    Returns:
        RecommendationResponse with similar fragrances
    """
    try:
        recommender = FragranceRecommender(db)

        # Check if fragrance exists
        fragrance = recommender.get_fragrance_by_id(fragrance_id)
        if not fragrance:
            raise HTTPException(status_code=404, detail=f"Fragrance {fragrance_id} not found")

        # Get recommendations
        results = recommender.find_similar_by_fragrance(
            fragrance_id=fragrance_id,
            limit=limit,
            min_similarity=min_similarity
        )

        # Convert to response schema
        recommendations = []
        for frag, similarity in results:
            fragrance_response = FragranceResponse(
                id=frag.id,
                name=frag.name,
                brand=frag.brand,
                year=frag.year,
                perfumer=frag.perfumer,
                gender=frag.gender,
                longevity=frag.longevity,
                sillage=frag.sillage,
                rating=frag.rating,
                votes=frag.votes,
                url=frag.url,
                image_url=frag.image_url,
                description=frag.description,
                main_accords=frag.get_main_accords(),
                created_at=frag.created_at,
                updated_at=frag.updated_at
            )

            recommendations.append(
                FragranceWithSimilarity(
                    fragrance=fragrance_response,
                    similarity=similarity
                )
            )

        return RecommendationResponse(
            recommendations=recommendations,
            total=len(recommendations)
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")


@router.post(
    "/by-preferences",
    response_model=RecommendationResponse,
    summary="Recommend by user preferences",
    description="Find fragrances based on liked and disliked fragrances"
)
async def recommend_by_preferences(
    request: RecommendByPreferencesRequest,
    db: Session = Depends(get_db)
):
    """
    Recommend fragrances based on user preferences.

    Args:
        request: RecommendByPreferencesRequest with liked/disliked fragrance IDs
        db: Database session

    Returns:
        RecommendationResponse with recommended fragrances
    """
    try:
        recommender = FragranceRecommender(db)

        # Get recommendations
        results = recommender.recommend_by_preferences(
            liked_fragrance_ids=request.liked_fragrance_ids,
            disliked_fragrance_ids=request.disliked_fragrance_ids,
            limit=request.limit,
            min_similarity=request.min_similarity
        )

        # Convert to response schema
        recommendations = []
        for fragrance, similarity in results:
            fragrance_response = FragranceResponse(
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

            recommendations.append(
                FragranceWithSimilarity(
                    fragrance=fragrance_response,
                    similarity=similarity
                )
            )

        return RecommendationResponse(
            recommendations=recommendations,
            total=len(recommendations)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")


@router.post(
    "/hybrid",
    response_model=RecommendationResponse,
    summary="Hybrid recommendations",
    description="Combine content-based and collaborative filtering"
)
async def hybrid_recommend(
    request: HybridRecommendRequest,
    db: Session = Depends(get_db)
):
    """
    Get hybrid recommendations combining multiple signals.

    Args:
        request: HybridRecommendRequest with fragrance ID and user preferences
        db: Database session

    Returns:
        RecommendationResponse with recommended fragrances
    """
    try:
        recommender = FragranceRecommender(db)

        # Check if fragrance exists
        fragrance = recommender.get_fragrance_by_id(request.fragrance_id)
        if not fragrance:
            raise HTTPException(
                status_code=404,
                detail=f"Fragrance {request.fragrance_id} not found"
            )

        # Get recommendations
        results = recommender.hybrid_recommend(
            fragrance_id=request.fragrance_id,
            user_preferences=request.user_preferences,
            limit=request.limit,
            alpha=request.alpha
        )

        # Convert to response schema
        recommendations = []
        for frag, similarity in results:
            fragrance_response = FragranceResponse(
                id=frag.id,
                name=frag.name,
                brand=frag.brand,
                year=frag.year,
                perfumer=frag.perfumer,
                gender=frag.gender,
                longevity=frag.longevity,
                sillage=frag.sillage,
                rating=frag.rating,
                votes=frag.votes,
                url=frag.url,
                image_url=frag.image_url,
                description=frag.description,
                main_accords=frag.get_main_accords(),
                created_at=frag.created_at,
                updated_at=frag.updated_at
            )

            recommendations.append(
                FragranceWithSimilarity(
                    fragrance=fragrance_response,
                    similarity=similarity
                )
            )

        return RecommendationResponse(
            recommendations=recommendations,
            total=len(recommendations)
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")
