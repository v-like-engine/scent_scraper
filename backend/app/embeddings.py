"""
Embedding generation for fragrances using sentence transformers.
"""
import logging
from typing import List, Optional
import numpy as np
import pickle

from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.database import Fragrance, Embedding, get_db_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FragranceEmbedder:
    """Generate and manage vector embeddings for fragrances."""

    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize sentence transformer model.

        Args:
            model_name: Name of the sentence transformer model to use
                       Default: 'all-MiniLM-L6-v2' (fast and efficient)
                       Alternatives: 'all-mpnet-base-v2' (higher quality)
        """
        self.model_name = model_name
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        logger.info("Embedding model loaded successfully")

    def _fragrance_to_text(self, fragrance: Fragrance) -> str:
        """
        Convert fragrance data to text representation for embedding.

        Combines name, brand, notes, and accords into a descriptive text.

        Args:
            fragrance: Fragrance object

        Returns:
            Text representation of the fragrance
        """
        parts = []

        # Add name and brand
        parts.append(f"{fragrance.name} by {fragrance.brand}")

        # Add gender
        if fragrance.gender:
            parts.append(f"A {fragrance.gender} fragrance")

        # Add year
        if fragrance.year:
            parts.append(f"from {fragrance.year}")

        # Add perfumer
        if fragrance.perfumer:
            parts.append(f"Created by {fragrance.perfumer}")

        # Add notes from pyramid
        top_notes = fragrance.get_notes_by_position('top')
        if top_notes:
            notes_str = ', '.join([n.name for n in top_notes])
            parts.append(f"Top notes: {notes_str}")

        heart_notes = fragrance.get_notes_by_position('heart')
        if heart_notes:
            notes_str = ', '.join([n.name for n in heart_notes])
            parts.append(f"Heart notes: {notes_str}")

        base_notes = fragrance.get_notes_by_position('base')
        if base_notes:
            notes_str = ', '.join([n.name for n in base_notes])
            parts.append(f"Base notes: {notes_str}")

        # Add main accords
        accords = fragrance.get_main_accords()
        if accords:
            # Sort by intensity and take top 5
            sorted_accords = sorted(accords, key=lambda x: x['intensity'], reverse=True)[:5]
            accord_names = [a['name'] for a in sorted_accords]
            parts.append(f"Main accords: {', '.join(accord_names)}")

        # Add description if available
        if fragrance.description:
            # Limit description length
            desc = fragrance.description[:200]
            parts.append(desc)

        # Join all parts with period separator
        text = ". ".join(parts)
        return text

    def generate_embedding(self, fragrance: Fragrance) -> np.ndarray:
        """
        Generate embedding vector for a single fragrance.

        Args:
            fragrance: Fragrance object

        Returns:
            numpy array of embedding vector
        """
        text = self._fragrance_to_text(fragrance)
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding

    def batch_generate(self, fragrances: List[Fragrance]) -> np.ndarray:
        """
        Generate embeddings for multiple fragrances efficiently.

        Args:
            fragrances: List of Fragrance objects

        Returns:
            numpy array of shape (n_fragrances, embedding_dim)
        """
        texts = [self._fragrance_to_text(f) for f in fragrances]
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
        return embeddings

    def save_embedding(self, db: Session, fragrance_id: int, embedding_vector: np.ndarray):
        """
        Save embedding to database.

        Args:
            db: Database session
            fragrance_id: ID of the fragrance
            embedding_vector: Numpy array of embedding
        """
        # Serialize the numpy array
        embedding_blob = pickle.dumps(embedding_vector)

        # Check if embedding already exists
        existing = db.query(Embedding).filter(Embedding.fragrance_id == fragrance_id).first()

        if existing:
            # Update existing embedding
            existing.embedding = embedding_blob
            existing.model_version = self.model_name
        else:
            # Create new embedding
            new_embedding = Embedding(
                fragrance_id=fragrance_id,
                embedding=embedding_blob,
                model_version=self.model_name
            )
            db.add(new_embedding)

        db.commit()

    def load_embedding(self, db: Session, fragrance_id: int) -> Optional[np.ndarray]:
        """
        Load embedding from database.

        Args:
            db: Database session
            fragrance_id: ID of the fragrance

        Returns:
            Numpy array of embedding or None if not found
        """
        embedding_obj = db.query(Embedding).filter(Embedding.fragrance_id == fragrance_id).first()

        if embedding_obj:
            return pickle.loads(embedding_obj.embedding)
        return None

    def get_all_embeddings(self, db: Session) -> tuple[List[int], np.ndarray]:
        """
        Load all embeddings from database.

        Args:
            db: Database session

        Returns:
            Tuple of (fragrance_ids, embeddings_matrix)
        """
        embeddings = db.query(Embedding).all()

        if not embeddings:
            return [], np.array([])

        fragrance_ids = []
        embedding_vectors = []

        for emb in embeddings:
            fragrance_ids.append(emb.fragrance_id)
            embedding_vectors.append(pickle.loads(emb.embedding))

        embeddings_matrix = np.vstack(embedding_vectors)
        return fragrance_ids, embeddings_matrix

    def update_all_embeddings(self, db: Session, batch_size: int = 32):
        """
        Regenerate all embeddings in database.

        Args:
            db: Database session
            batch_size: Number of fragrances to process at once
        """
        # Get all fragrances
        fragrances = db.query(Fragrance).all()
        total = len(fragrances)

        logger.info(f"Generating embeddings for {total} fragrances...")

        # Process in batches for efficiency
        for i in range(0, total, batch_size):
            batch = fragrances[i:i + batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}/{(total + batch_size - 1)//batch_size}")

            # Generate embeddings for batch
            embeddings = self.batch_generate(batch)

            # Save to database
            for fragrance, embedding in zip(batch, embeddings):
                self.save_embedding(db, fragrance.id, embedding)

        logger.info("All embeddings updated successfully")

    def update_fragrance_embedding(self, db: Session, fragrance_id: int):
        """
        Update embedding for a single fragrance.

        Args:
            db: Database session
            fragrance_id: ID of the fragrance to update
        """
        fragrance = db.query(Fragrance).filter(Fragrance.id == fragrance_id).first()

        if not fragrance:
            logger.error(f"Fragrance {fragrance_id} not found")
            return

        embedding = self.generate_embedding(fragrance)
        self.save_embedding(db, fragrance_id, embedding)
        logger.info(f"Updated embedding for fragrance {fragrance_id}: {fragrance.name}")


def compute_cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """
    Compute cosine similarity between two vectors.

    Args:
        vec1: First vector
        vec2: Second vector

    Returns:
        Cosine similarity score (0-1)
    """
    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    similarity = dot_product / (norm1 * norm2)
    return float(similarity)


def compute_cosine_similarity_matrix(query_vector: np.ndarray, embeddings_matrix: np.ndarray) -> np.ndarray:
    """
    Compute cosine similarity between a query vector and a matrix of embeddings.

    Args:
        query_vector: Query embedding vector (1D)
        embeddings_matrix: Matrix of embeddings (2D, shape: n_samples x embedding_dim)

    Returns:
        Array of similarity scores (1D, shape: n_samples)
    """
    # Normalize query vector
    query_norm = query_vector / np.linalg.norm(query_vector)

    # Normalize embedding matrix
    norms = np.linalg.norm(embeddings_matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1  # Avoid division by zero
    embeddings_norm = embeddings_matrix / norms

    # Compute dot product (cosine similarity)
    similarities = np.dot(embeddings_norm, query_norm)

    return similarities


# Global embedder instance (singleton pattern)
_embedder = None


def get_embedder(model_name: str = 'all-MiniLM-L6-v2') -> FragranceEmbedder:
    """
    Get the global embedder instance (singleton).

    Args:
        model_name: Name of the sentence transformer model

    Returns:
        FragranceEmbedder instance
    """
    global _embedder
    if _embedder is None:
        _embedder = FragranceEmbedder(model_name)
    return _embedder


# Test function
def test_embeddings():
    """Test embedding generation."""
    from app.database import init_db

    # Initialize database
    db_manager = init_db()
    db = db_manager.get_session()

    # Get a fragrance
    fragrance = db.query(Fragrance).first()

    if not fragrance:
        print("No fragrances in database")
        return

    # Create embedder
    embedder = get_embedder()

    # Generate embedding
    embedding = embedder.generate_embedding(fragrance)
    print(f"Generated embedding for: {fragrance.name}")
    print(f"Embedding shape: {embedding.shape}")
    print(f"Embedding (first 10 dims): {embedding[:10]}")

    # Save to database
    embedder.save_embedding(db, fragrance.id, embedding)
    print("Saved to database")

    # Load from database
    loaded = embedder.load_embedding(db, fragrance.id)
    print(f"Loaded from database, matches: {np.array_equal(embedding, loaded)}")

    db.close()


if __name__ == "__main__":
    test_embeddings()
