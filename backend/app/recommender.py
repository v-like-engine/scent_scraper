"""
Recommendation engine for finding similar fragrances.
"""
import logging
from typing import List, Tuple, Dict, Set, Optional
import numpy as np

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.database import Fragrance, Note, FragranceNote, UserPreference
from app.embeddings import (
    get_embedder,
    compute_cosine_similarity,
    compute_cosine_similarity_matrix
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FragranceRecommender:
    """Recommendation engine for fragrances."""

    def __init__(self, db: Session):
        """
        Initialize recommender with database access.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.embedder = get_embedder()

    def _get_note_id(self, note_name: str) -> Optional[int]:
        """Get or create note ID from name."""
        note = self.db.query(Note).filter(Note.name == note_name).first()
        if note:
            return note.id
        return None

    def _calculate_jaccard_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """
        Calculate Jaccard similarity between two sets.

        Args:
            set1: First set of items
            set2: Second set of items

        Returns:
            Jaccard similarity (0-1)
        """
        if not set1 and not set2:
            return 0.0

        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))

        if union == 0:
            return 0.0

        return intersection / union

    def find_similar_by_pyramid(
        self,
        top_notes: List[str],
        heart_notes: List[str],
        base_notes: List[str],
        limit: int = 10,
        min_similarity: float = 0.0
    ) -> List[Tuple[Fragrance, float]]:
        """
        Find similar fragrances by note pyramid using weighted Jaccard similarity.

        Args:
            top_notes: List of top note names
            heart_notes: List of heart/middle note names
            base_notes: List of base note names
            limit: Maximum number of results
            min_similarity: Minimum similarity threshold

        Returns:
            List of (Fragrance, similarity_score) tuples, sorted by similarity
        """
        # Convert to sets for Jaccard similarity
        top_set = set(n.lower() for n in top_notes)
        heart_set = set(n.lower() for n in heart_notes)
        base_set = set(n.lower() for n in base_notes)

        # Get all fragrances with their notes
        fragrances = self.db.query(Fragrance).all()

        similarities = []

        for fragrance in fragrances:
            # Get notes for each position
            frag_top = set(n.name.lower() for n in fragrance.get_notes_by_position('top'))
            frag_heart = set(n.name.lower() for n in fragrance.get_notes_by_position('heart'))
            frag_base = set(n.name.lower() for n in fragrance.get_notes_by_position('base'))

            # Calculate Jaccard similarity for each position
            top_sim = self._calculate_jaccard_similarity(top_set, frag_top)
            heart_sim = self._calculate_jaccard_similarity(heart_set, frag_heart)
            base_sim = self._calculate_jaccard_similarity(base_set, frag_base)

            # Weighted average (heart notes are most important)
            # Weights: top=0.3, heart=0.4, base=0.3
            similarity = (0.3 * top_sim) + (0.4 * heart_sim) + (0.3 * base_sim)

            if similarity >= min_similarity:
                similarities.append((fragrance, similarity))

        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)

        return similarities[:limit]

    def find_similar_by_fragrance(
        self,
        fragrance_id: int,
        limit: int = 10,
        min_similarity: float = 0.0
    ) -> List[Tuple[Fragrance, float]]:
        """
        Find similar fragrances using embedding vectors.

        Args:
            fragrance_id: ID of the reference fragrance
            limit: Maximum number of results
            min_similarity: Minimum similarity threshold

        Returns:
            List of (Fragrance, similarity_score) tuples
        """
        # Get the reference fragrance
        reference = self.db.query(Fragrance).filter(Fragrance.id == fragrance_id).first()
        if not reference:
            logger.error(f"Fragrance {fragrance_id} not found")
            return []

        # Get reference embedding
        ref_embedding = self.embedder.load_embedding(self.db, fragrance_id)

        if ref_embedding is None:
            # Generate embedding if not exists
            logger.info(f"Generating embedding for fragrance {fragrance_id}")
            ref_embedding = self.embedder.generate_embedding(reference)
            self.embedder.save_embedding(self.db, fragrance_id, ref_embedding)

        # Get all embeddings
        fragrance_ids, embeddings_matrix = self.embedder.get_all_embeddings(self.db)

        if len(fragrance_ids) == 0:
            logger.warning("No embeddings found in database")
            return []

        # Compute similarities
        similarities = compute_cosine_similarity_matrix(ref_embedding, embeddings_matrix)

        # Create list of (fragrance, similarity) pairs
        results = []
        for frag_id, similarity in zip(fragrance_ids, similarities):
            # Skip the reference fragrance itself
            if frag_id == fragrance_id:
                continue

            if similarity >= min_similarity:
                fragrance = self.db.query(Fragrance).filter(Fragrance.id == frag_id).first()
                if fragrance:
                    results.append((fragrance, float(similarity)))

        # Sort by similarity (descending)
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:limit]

    def recommend_by_preferences(
        self,
        liked_fragrance_ids: List[int],
        disliked_fragrance_ids: List[int] = None,
        limit: int = 10,
        min_similarity: float = 0.0
    ) -> List[Tuple[Fragrance, float]]:
        """
        Recommend fragrances based on user preferences.

        Creates an "ideal" embedding by averaging liked fragrances,
        then finds nearest neighbors.

        Args:
            liked_fragrance_ids: List of liked fragrance IDs
            disliked_fragrance_ids: List of disliked fragrance IDs (optional)
            limit: Maximum number of results
            min_similarity: Minimum similarity threshold

        Returns:
            List of (Fragrance, similarity_score) tuples
        """
        if not liked_fragrance_ids:
            logger.warning("No liked fragrances provided")
            return []

        if disliked_fragrance_ids is None:
            disliked_fragrance_ids = []

        # Get embeddings for liked fragrances
        liked_embeddings = []
        for frag_id in liked_fragrance_ids:
            embedding = self.embedder.load_embedding(self.db, frag_id)
            if embedding is not None:
                liked_embeddings.append(embedding)
            else:
                # Generate if missing
                fragrance = self.db.query(Fragrance).filter(Fragrance.id == frag_id).first()
                if fragrance:
                    embedding = self.embedder.generate_embedding(fragrance)
                    self.embedder.save_embedding(self.db, frag_id, embedding)
                    liked_embeddings.append(embedding)

        if not liked_embeddings:
            logger.warning("No valid embeddings found for liked fragrances")
            return []

        # Average the liked embeddings to create "ideal" profile
        ideal_embedding = np.mean(liked_embeddings, axis=0)

        # Get all embeddings
        fragrance_ids, embeddings_matrix = self.embedder.get_all_embeddings(self.db)

        if len(fragrance_ids) == 0:
            return []

        # Compute similarities
        similarities = compute_cosine_similarity_matrix(ideal_embedding, embeddings_matrix)

        # Boost based on common notes/accords
        boosted_similarities = self._boost_by_common_notes(
            liked_fragrance_ids,
            fragrance_ids,
            similarities
        )

        # Create results list
        results = []
        excluded_ids = set(liked_fragrance_ids + disliked_fragrance_ids)

        for frag_id, similarity in zip(fragrance_ids, boosted_similarities):
            # Skip liked, disliked, and low similarity fragrances
            if frag_id in excluded_ids:
                continue

            if similarity >= min_similarity:
                fragrance = self.db.query(Fragrance).filter(Fragrance.id == frag_id).first()
                if fragrance:
                    results.append((fragrance, float(similarity)))

        # Sort by similarity (descending)
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:limit]

    def _boost_by_common_notes(
        self,
        reference_ids: List[int],
        candidate_ids: List[int],
        similarities: np.ndarray,
        boost_factor: float = 0.1
    ) -> np.ndarray:
        """
        Boost similarity scores based on common notes.

        Args:
            reference_ids: IDs of reference fragrances
            candidate_ids: IDs of candidate fragrances
            similarities: Array of similarity scores
            boost_factor: How much to boost for common notes

        Returns:
            Boosted similarity scores
        """
        # Get all notes from reference fragrances
        reference_notes = set()
        for frag_id in reference_ids:
            fragrance = self.db.query(Fragrance).filter(Fragrance.id == frag_id).first()
            if fragrance:
                for position in ['top', 'heart', 'base']:
                    notes = fragrance.get_notes_by_position(position)
                    reference_notes.update(n.id for n in notes)

        # Boost scores for fragrances with common notes
        boosted = similarities.copy()

        for i, cand_id in enumerate(candidate_ids):
            fragrance = self.db.query(Fragrance).filter(Fragrance.id == cand_id).first()
            if fragrance:
                # Get candidate notes
                cand_notes = set()
                for position in ['top', 'heart', 'base']:
                    notes = fragrance.get_notes_by_position(position)
                    cand_notes.update(n.id for n in notes)

                # Calculate overlap
                if reference_notes and cand_notes:
                    overlap = len(reference_notes.intersection(cand_notes))
                    total = len(reference_notes.union(cand_notes))
                    if total > 0:
                        overlap_ratio = overlap / total
                        boosted[i] += (boost_factor * overlap_ratio)

        return boosted

    def hybrid_recommend(
        self,
        fragrance_id: int,
        user_preferences: List[int] = None,
        limit: int = 10,
        alpha: float = 0.7
    ) -> List[Tuple[Fragrance, float]]:
        """
        Hybrid recommendation combining content-based and collaborative filtering.

        Args:
            fragrance_id: Reference fragrance ID
            user_preferences: List of user's liked fragrance IDs
            limit: Maximum number of results
            alpha: Weight for content-based similarity (1-alpha for collaborative)

        Returns:
            List of (Fragrance, similarity_score) tuples
        """
        if user_preferences is None:
            user_preferences = []

        # Get content-based recommendations
        content_results = self.find_similar_by_fragrance(fragrance_id, limit=limit * 2)

        if not user_preferences:
            # No user preferences, return content-based only
            return content_results[:limit]

        # Get collaborative filtering recommendations
        collab_results = self.recommend_by_preferences(user_preferences, limit=limit * 2)

        # Merge results with weighted scoring
        merged_scores = {}

        # Add content-based scores
        for fragrance, score in content_results:
            merged_scores[fragrance.id] = alpha * score

        # Add collaborative scores
        for fragrance, score in collab_results:
            if fragrance.id in merged_scores:
                merged_scores[fragrance.id] += (1 - alpha) * score
            else:
                merged_scores[fragrance.id] = (1 - alpha) * score

        # Convert back to list of tuples
        results = []
        for frag_id, score in merged_scores.items():
            fragrance = self.db.query(Fragrance).filter(Fragrance.id == frag_id).first()
            if fragrance and fragrance.id != fragrance_id:
                results.append((fragrance, score))

        # Sort by combined score
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:limit]

    def search_fragrances(
        self,
        query: str,
        limit: int = 20
    ) -> List[Fragrance]:
        """
        Search fragrances by name or brand.

        Args:
            query: Search query string
            limit: Maximum number of results

        Returns:
            List of matching fragrances
        """
        search_term = f"%{query}%"

        results = self.db.query(Fragrance).filter(
            or_(
                Fragrance.name.ilike(search_term),
                Fragrance.brand.ilike(search_term)
            )
        ).limit(limit).all()

        return results

    def get_fragrance_by_id(self, fragrance_id: int) -> Optional[Fragrance]:
        """
        Get fragrance by ID.

        Args:
            fragrance_id: Fragrance ID

        Returns:
            Fragrance object or None if not found
        """
        return self.db.query(Fragrance).filter(Fragrance.id == fragrance_id).first()

    def add_user_preference(
        self,
        session_id: str,
        fragrance_id: int,
        rating: int
    ) -> UserPreference:
        """
        Add or update user preference.

        Args:
            session_id: User session ID
            fragrance_id: Fragrance ID
            rating: Rating (1-5, where 1-2 is dislike, 4-5 is like)

        Returns:
            UserPreference object
        """
        # Check if preference already exists
        existing = self.db.query(UserPreference).filter(
            and_(
                UserPreference.session_id == session_id,
                UserPreference.fragrance_id == fragrance_id
            )
        ).first()

        if existing:
            existing.rating = rating
            preference = existing
        else:
            preference = UserPreference(
                session_id=session_id,
                fragrance_id=fragrance_id,
                rating=rating
            )
            self.db.add(preference)

        self.db.commit()
        return preference

    def get_user_preferences(
        self,
        session_id: str,
        min_rating: int = None
    ) -> List[UserPreference]:
        """
        Get user preferences.

        Args:
            session_id: User session ID
            min_rating: Minimum rating filter (optional)

        Returns:
            List of UserPreference objects
        """
        query = self.db.query(UserPreference).filter(
            UserPreference.session_id == session_id
        )

        if min_rating is not None:
            query = query.filter(UserPreference.rating >= min_rating)

        return query.all()

    def recommend_by_context(
        self,
        season: Optional[str] = None,
        occasion: Optional[str] = None,
        time_of_day: Optional[str] = None,
        gender: Optional[str] = None,
        limit: int = 10
    ) -> List[Tuple[Fragrance, float, str]]:
        """
        Recommend fragrances based on context (season, occasion, time).

        Args:
            season: Season (spring/summer/fall/winter)
            occasion: Occasion (office/casual/date/evening/sport/formal)
            time_of_day: Time (morning/afternoon/evening/night)
            gender: Gender preference (male/female/unisex)
            limit: Maximum number of results

        Returns:
            List of (Fragrance, score, explanation) tuples
        """
        from app.note_families import (
            get_note_families_for_notes,
            calculate_family_distribution,
            get_seasonal_recommendation_boost,
            get_occasion_recommendation_boost,
            SEASON_PROFILES,
            OCCASION_PROFILES,
            TIME_PROFILES,
            calculate_profile_match
        )

        # Get all fragrances
        query = self.db.query(Fragrance)

        # Filter by gender if specified
        if gender:
            query = query.filter(
                or_(
                    Fragrance.gender == gender,
                    Fragrance.gender == 'unisex'
                )
            )

        fragrances = query.all()

        if not fragrances:
            return []

        results = []

        for fragrance in fragrances:
            # Get all notes
            all_notes = []
            for position in ['top', 'heart', 'base']:
                notes = fragrance.get_notes_by_position(position)
                all_notes.extend([n.name for n in notes])

            if not all_notes:
                continue

            # Calculate family distribution
            family_dist = calculate_family_distribution(all_notes)

            # Calculate context match score
            score = 0.0
            explanation_parts = []
            weight_count = 0

            if season and season.lower() in SEASON_PROFILES:
                seasonal_score = calculate_profile_match(family_dist, SEASON_PROFILES[season.lower()])
                score += seasonal_score
                weight_count += 1
                explanation_parts.append(f"{season} ({seasonal_score:.0%} match)")

            if occasion and occasion.lower() in OCCASION_PROFILES:
                occasion_score = calculate_profile_match(family_dist, OCCASION_PROFILES[occasion.lower()])
                score += occasion_score
                weight_count += 1
                explanation_parts.append(f"{occasion} ({occasion_score:.0%} match)")

            if time_of_day and time_of_day.lower() in TIME_PROFILES:
                time_score = calculate_profile_match(family_dist, TIME_PROFILES[time_of_day.lower()])
                score += time_score
                weight_count += 1
                explanation_parts.append(f"{time_of_day} ({time_score:.0%} match)")

            if weight_count > 0:
                score = score / weight_count
                explanation = "Great for: " + ", ".join(explanation_parts)
                results.append((fragrance, score, explanation))

        # Sort by score
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:limit]

    def analyze_user_profile(self, session_id: str) -> Dict:
        """
        Analyze user's preference patterns.

        Args:
            session_id: User session ID

        Returns:
            Dict with user preference analysis
        """
        from app.note_families import get_note_families_for_notes

        # Get liked fragrances (rating >= 4)
        preferences = self.get_user_preferences(session_id, min_rating=4)

        if not preferences:
            return {
                'total_likes': 0,
                'favorite_families': {},
                'favorite_brands': {},
                'favorite_notes': {},
                'average_rating': 0
            }

        # Collect notes from liked fragrances
        all_notes = []
        brands = []
        ratings = []

        for pref in preferences:
            fragrance = self.get_fragrance_by_id(pref.fragrance_id)
            if fragrance:
                brands.append(fragrance.brand)
                ratings.append(pref.rating)

                for position in ['top', 'heart', 'base']:
                    notes = fragrance.get_notes_by_position(position)
                    all_notes.extend([n.name for n in notes])

        # Analyze note families
        family_counts = get_note_families_for_notes(all_notes)

        # Analyze brands
        brand_counts = {}
        for brand in brands:
            brand_counts[brand] = brand_counts.get(brand, 0) + 1

        # Analyze individual notes
        note_counts = {}
        for note in all_notes:
            note_counts[note] = note_counts.get(note, 0) + 1

        return {
            'total_likes': len(preferences),
            'favorite_families': dict(sorted(family_counts.items(), key=lambda x: x[1], reverse=True)[:5]),
            'favorite_brands': dict(sorted(brand_counts.items(), key=lambda x: x[1], reverse=True)[:5]),
            'favorite_notes': dict(sorted(note_counts.items(), key=lambda x: x[1], reverse=True)[:10]),
            'average_rating': sum(ratings) / len(ratings) if ratings else 0
        }

    def get_complementary_fragrances(
        self,
        fragrance_id: int,
        limit: int = 5
    ) -> List[Tuple[Fragrance, str]]:
        """
        Recommend complementary fragrances (for layering or collection diversity).

        Args:
            fragrance_id: Reference fragrance ID
            limit: Maximum number of results

        Returns:
            List of (Fragrance, explanation) tuples
        """
        from app.note_families import (
            get_note_families_for_notes,
            get_complementary_notes,
            NOTE_FAMILIES
        )

        fragrance = self.get_fragrance_by_id(fragrance_id)
        if not fragrance:
            return []

        # Get notes from reference fragrance
        all_notes = []
        for position in ['top', 'heart', 'base']:
            notes = fragrance.get_notes_by_position(position)
            all_notes.extend([n.name for n in notes])

        # Get family distribution
        current_families = get_note_families_for_notes(all_notes)

        # Find fragrances with complementary profiles
        # (different but harmonious note families)
        all_fragrances = self.db.query(Fragrance).filter(
            Fragrance.id != fragrance_id
        ).all()

        results = []

        for candidate in all_fragrances:
            cand_notes = []
            for position in ['top', 'heart', 'base']:
                notes = candidate.get_notes_by_position(position)
                cand_notes.extend([n.name for n in notes])

            if not cand_notes:
                continue

            cand_families = get_note_families_for_notes(cand_notes)

            # Check for complementary families
            # Fragrances should have SOME overlap but also bring new elements
            overlap = set(current_families.keys()) & set(cand_families.keys())
            unique_to_cand = set(cand_families.keys()) - set(current_families.keys())

            if len(overlap) > 0 and len(unique_to_cand) > 0:
                # Good candidate: shares some families but adds new ones
                unique_families = list(unique_to_cand)[:2]
                explanation = f"Complements with: {', '.join(unique_families)}"

                # Calculate complementarity score (balance of overlap and novelty)
                score = (len(overlap) * 0.4) + (len(unique_to_cand) * 0.6)

                results.append((candidate, explanation, score))

        # Sort by complementarity score
        results.sort(key=lambda x: x[2], reverse=True)

        # Return without score
        return [(frag, exp) for frag, exp, _ in results[:limit]]


def test_recommender():
    """Test recommendation engine."""
    from app.database import init_db

    # Initialize database
    db_manager = init_db()
    db = db_manager.get_session()

    # Create recommender
    recommender = FragranceRecommender(db)

    # Test search
    print("Testing search...")
    results = recommender.search_fragrances("Dior")
    for f in results[:5]:
        print(f"  - {f.name} by {f.brand}")

    # Test similarity
    if results:
        print(f"\nTesting similarity for: {results[0].name}")
        similar = recommender.find_similar_by_fragrance(results[0].id, limit=5)
        for f, score in similar:
            print(f"  - {f.name} by {f.brand}: {score:.3f}")

    db.close()


if __name__ == "__main__":
    test_recommender()
