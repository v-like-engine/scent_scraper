"""
Script to populate database with initial fragrance data.
"""
import asyncio
import logging
import sys
from pathlib import Path

# Add app to Python path
sys.path.insert(0, str(Path(__file__).parent))

from app.database import init_db, Fragrance, Note, FragranceNote
from app.scraper import FragranticaScraper
from app.embeddings import get_embedder

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Sample popular fragrances to scrape (replace with actual URLs)
SAMPLE_FRAGRANCES = [
    "https://www.fragrantica.com/perfume/Dior/Sauvage-31861.html",
    "https://www.fragrantica.com/perfume/Chanel/Bleu-de-Chanel-9099.html",
    "https://www.fragrantica.com/perfume/Creed/Aventus-9828.html",
    "https://www.fragrantica.com/perfume/Yves-Saint-Laurent/La-Nuit-de-L-Homme-5521.html",
    "https://www.fragrantica.com/perfume/Paco-Rabanne/1-Million-3747.html",
    "https://www.fragrantica.com/perfume/Giorgio-Armani/Acqua-di-Gio-410.html",
    "https://www.fragrantica.com/perfume/Jean-Paul-Gaultier/Le-Male-430.html",
    "https://www.fragrantica.com/perfume/Viktor-Rolf/Spicebomb-13001.html",
    "https://www.fragrantica.com/perfume/Dior/Dior-Homme-Intense-5239.html",
    "https://www.fragrantica.com/perfume/Tom-Ford/Tobacco-Vanille-1825.html",
    # Women's fragrances
    "https://www.fragrantica.com/perfume/Chanel/Coco-Mademoiselle-611.html",
    "https://www.fragrantica.com/perfume/Viktor-Rolf/Flowerbomb-1354.html",
    "https://www.fragrantica.com/perfume/Yves-Saint-Laurent/Black-Opium-22651.html",
    "https://www.fragrantica.com/perfume/Lancome/La-Vie-Est-Belle-16492.html",
    "https://www.fragrantica.com/perfume/Dior/Miss-Dior-Blooming-Bouquet-12775.html",
    "https://www.fragrantica.com/perfume/Guerlain/Mon-Guerlain-44183.html",
    "https://www.fragrantica.com/perfume/Marc-Jacobs/Daisy-1021.html",
    "https://www.fragrantica.com/perfume/Giorgio-Armani/Si-16779.html",
    "https://www.fragrantica.com/perfume/Prada/Candy-12050.html",
    "https://www.fragrantica.com/perfume/Dolce-Gabbana/The-One-352.html",
    # Unisex fragrances
    "https://www.fragrantica.com/perfume/Tom-Ford/Oud-Wood-1826.html",
    "https://www.fragrantica.com/perfume/Maison-Francis-Kurkdjian/Baccarat-Rouge-540-31384.html",
    "https://www.fragrantica.com/perfume/Le-Labo/Santal-33-12201.html",
    "https://www.fragrantica.com/perfume/Byredo/Gypsy-Water-5405.html",
    "https://www.fragrantica.com/perfume/Diptyque/Tam-Dao-4146.html",
]


async def scrape_and_save_fragrance(url: str, db_session, scraper: FragranticaScraper) -> bool:
    """
    Scrape a single fragrance and save to database.

    Args:
        url: Fragrance URL
        db_session: Database session
        scraper: FragranticaScraper instance

    Returns:
        True if successful, False otherwise
    """
    try:
        # Check if already exists
        existing = db_session.query(Fragrance).filter(Fragrance.url == url).first()
        if existing:
            logger.info(f"Fragrance already exists: {existing.name}")
            return True

        # Scrape the fragrance
        logger.info(f"Scraping: {url}")
        fragrance_data = await scraper.scrape_fragrance(url)

        if not fragrance_data:
            logger.error(f"Failed to scrape: {url}")
            return False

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

        db_session.add(new_fragrance)
        db_session.flush()  # Get the ID

        # Add notes
        notes_data = fragrance_data.get('notes', {})
        for position in ['top', 'heart', 'base']:
            for note_name in notes_data.get(position, []):
                # Get or create note
                note = db_session.query(Note).filter(Note.name == note_name).first()
                if not note:
                    note = Note(name=note_name)
                    db_session.add(note)
                    db_session.flush()

                # Create fragrance-note relationship
                frag_note = FragranceNote(
                    fragrance_id=new_fragrance.id,
                    note_id=note.id,
                    position=position
                )
                db_session.add(frag_note)

        db_session.commit()
        logger.info(f"✓ Saved: {new_fragrance.name} by {new_fragrance.brand}")
        return True

    except Exception as e:
        logger.error(f"Error saving fragrance {url}: {str(e)}")
        db_session.rollback()
        return False


async def populate_database(limit: int = 50):
    """
    Populate database with initial fragrances.

    Args:
        limit: Maximum number of fragrances to scrape
    """
    logger.info("Starting database population...")

    # Initialize database
    db_manager = init_db("sqlite:///./data/fragrances.db")
    db = db_manager.get_session()

    # Create scraper with longer delay to be respectful
    scraper = FragranticaScraper(rate_limit_delay=3.0)

    # Track statistics
    success_count = 0
    fail_count = 0

    # Scrape fragrances
    urls_to_scrape = SAMPLE_FRAGRANCES[:limit]

    for i, url in enumerate(urls_to_scrape, 1):
        logger.info(f"\n=== Processing {i}/{len(urls_to_scrape)} ===")

        success = await scrape_and_save_fragrance(url, db, scraper)

        if success:
            success_count += 1
        else:
            fail_count += 1

        # Progress update
        logger.info(f"Progress: {success_count} success, {fail_count} failed")

    db.close()

    logger.info(f"\n=== Scraping Complete ===")
    logger.info(f"Successfully scraped: {success_count}")
    logger.info(f"Failed: {fail_count}")

    # Generate embeddings
    if success_count > 0:
        logger.info("\n=== Generating Embeddings ===")
        db = db_manager.get_session()

        try:
            embedder = get_embedder()
            embedder.update_all_embeddings(db, batch_size=16)
            logger.info("✓ Embeddings generated successfully")
        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
        finally:
            db.close()

    logger.info("\n=== Database Population Complete ===")


async def add_single_fragrance(url: str):
    """
    Add a single fragrance to the database.

    Args:
        url: Fragrance URL
    """
    db_manager = init_db("sqlite:///./data/fragrances.db")
    db = db_manager.get_session()

    scraper = FragranticaScraper(rate_limit_delay=2.0)

    success = await scrape_and_save_fragrance(url, db, scraper)

    if success:
        # Generate embedding
        logger.info("Generating embedding...")
        fragrances = db.query(Fragrance).filter(Fragrance.url == url).all()
        if fragrances:
            embedder = get_embedder()
            embedder.update_fragrance_embedding(db, fragrances[0].id)
            logger.info("✓ Fragrance added successfully")
        else:
            logger.error("Fragrance not found after saving")
    else:
        logger.error("Failed to add fragrance")

    db.close()


async def generate_embeddings_only():
    """
    Generate embeddings for all fragrances in database.
    """
    logger.info("Generating embeddings for all fragrances...")

    db_manager = init_db("sqlite:///./data/fragrances.db")
    db = db_manager.get_session()

    try:
        embedder = get_embedder()
        embedder.update_all_embeddings(db, batch_size=16)
        logger.info("✓ All embeddings generated successfully")
    except Exception as e:
        logger.error(f"Error generating embeddings: {str(e)}")
    finally:
        db.close()


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Populate fragrance database")
    parser.add_argument(
        "--limit",
        type=int,
        default=25,
        help="Maximum number of fragrances to scrape (default: 25)"
    )
    parser.add_argument(
        "--url",
        type=str,
        help="Add a single fragrance by URL"
    )
    parser.add_argument(
        "--embeddings-only",
        action="store_true",
        help="Only generate embeddings for existing fragrances"
    )

    args = parser.parse_args()

    if args.embeddings_only:
        asyncio.run(generate_embeddings_only())
    elif args.url:
        asyncio.run(add_single_fragrance(args.url))
    else:
        asyncio.run(populate_database(limit=args.limit))


if __name__ == "__main__":
    main()
