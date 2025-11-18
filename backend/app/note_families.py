"""
Note families and fragrance classification system.
"""
from typing import Dict, List, Set

# Note family classifications
NOTE_FAMILIES: Dict[str, List[str]] = {
    'citrus': [
        'bergamot', 'lemon', 'lime', 'orange', 'grapefruit', 'mandarin',
        'tangerine', 'yuzu', 'neroli', 'petitgrain', 'bitter orange'
    ],
    'floral': [
        'rose', 'jasmine', 'lily', 'iris', 'violet', 'tuberose',
        'gardenia', 'ylang-ylang', 'magnolia', 'peony', 'freesia',
        'narcissus', 'carnation', 'lily of the valley', 'lavender',
        'geranium', 'orange blossom', 'mimosa', 'heliotrope'
    ],
    'fruity': [
        'apple', 'peach', 'pear', 'plum', 'apricot', 'cherry',
        'strawberry', 'raspberry', 'blackberry', 'blueberry',
        'blackcurrant', 'pineapple', 'mango', 'passion fruit',
        'coconut', 'fig', 'melon', 'pomegranate'
    ],
    'woody': [
        'cedar', 'cedarwood', 'sandalwood', 'vetiver', 'patchouli',
        'oud', 'agarwood', 'cypress', 'pine', 'guaiac wood',
        'birch', 'oakmoss', 'tree moss'
    ],
    'oriental': [
        'vanilla', 'amber', 'musk', 'incense', 'tonka bean',
        'benzoin', 'labdanum', 'myrrh', 'frankincense', 'balsam',
        'opoponax', 'styrax', 'castoreum', 'civet', 'ambergris'
    ],
    'spicy': [
        'cinnamon', 'pepper', 'black pepper', 'pink pepper',
        'white pepper', 'cardamom', 'ginger', 'clove', 'nutmeg',
        'star anise', 'coriander', 'saffron', 'paprika', 'chili'
    ],
    'fresh': [
        'mint', 'spearmint', 'peppermint', 'basil', 'sage',
        'rosemary', 'thyme', 'eucalyptus', 'tea', 'green tea',
        'white tea', 'aquatic notes', 'sea notes', 'ozone',
        'aldehydes', 'marine notes'
    ],
    'green': [
        'grass', 'green notes', 'galbanum', 'violet leaf',
        'tomato leaf', 'fig leaf', 'ivy', 'bamboo', 'cucumber',
        'stems', 'leaves', 'fern'
    ],
    'gourmand': [
        'chocolate', 'coffee', 'caramel', 'honey', 'almond',
        'hazelnut', 'praline', 'cotton candy', 'marshmallow',
        'cream', 'milk', 'butter', 'sugar', 'candy'
    ],
    'earthy': [
        'mushroom', 'truffle', 'soil', 'wet earth', 'clay',
        'stones', 'minerals', 'moss', 'lichen', 'humus'
    ],
    'leather': [
        'leather', 'suede', 'birch tar', 'smoke', 'tobacco',
        'burnt wood', 'tar', 'asphalt'
    ],
    'powdery': [
        'powder', 'iris', 'orris', 'violet', 'heliotrope',
        'rice', 'cosmetic notes', 'lipstick', 'makeup'
    ],
    'aromatic': [
        'lavender', 'rosemary', 'thyme', 'sage', 'basil',
        'oregano', 'tarragon', 'chamomile', 'clary sage'
    ]
}

# Seasonal profiles - which note families work best in each season
SEASON_PROFILES: Dict[str, Dict[str, float]] = {
    'spring': {
        'floral': 0.35,
        'fresh': 0.25,
        'citrus': 0.20,
        'green': 0.15,
        'fruity': 0.05
    },
    'summer': {
        'citrus': 0.30,
        'fresh': 0.25,
        'fruity': 0.20,
        'aromatic': 0.15,
        'green': 0.10
    },
    'fall': {
        'woody': 0.30,
        'spicy': 0.25,
        'oriental': 0.20,
        'gourmand': 0.15,
        'earthy': 0.10
    },
    'winter': {
        'oriental': 0.30,
        'woody': 0.25,
        'spicy': 0.20,
        'gourmand': 0.15,
        'leather': 0.10
    }
}

# Occasion profiles - which families suit different occasions
OCCASION_PROFILES: Dict[str, Dict[str, float]] = {
    'office': {
        'fresh': 0.35,
        'citrus': 0.25,
        'aromatic': 0.20,
        'woody': 0.15,
        'green': 0.05
    },
    'casual': {
        'fresh': 0.25,
        'citrus': 0.20,
        'fruity': 0.20,
        'aromatic': 0.20,
        'woody': 0.15
    },
    'date': {
        'oriental': 0.30,
        'floral': 0.25,
        'woody': 0.20,
        'spicy': 0.15,
        'gourmand': 0.10
    },
    'evening': {
        'oriental': 0.30,
        'woody': 0.25,
        'spicy': 0.20,
        'leather': 0.15,
        'gourmand': 0.10
    },
    'sport': {
        'fresh': 0.40,
        'citrus': 0.30,
        'aromatic': 0.20,
        'green': 0.10
    },
    'formal': {
        'woody': 0.30,
        'oriental': 0.25,
        'floral': 0.20,
        'powdery': 0.15,
        'leather': 0.10
    }
}

# Time of day profiles
TIME_PROFILES: Dict[str, Dict[str, float]] = {
    'morning': {
        'citrus': 0.35,
        'fresh': 0.30,
        'aromatic': 0.20,
        'green': 0.15
    },
    'afternoon': {
        'fresh': 0.30,
        'floral': 0.25,
        'woody': 0.25,
        'fruity': 0.20
    },
    'evening': {
        'oriental': 0.30,
        'woody': 0.25,
        'spicy': 0.20,
        'gourmand': 0.15,
        'leather': 0.10
    },
    'night': {
        'oriental': 0.35,
        'woody': 0.25,
        'spicy': 0.20,
        'leather': 0.15,
        'gourmand': 0.05
    }
}


def get_note_family(note_name: str) -> str:
    """
    Get the family for a given note.

    Args:
        note_name: Name of the note

    Returns:
        Family name or 'unknown'
    """
    note_lower = note_name.lower().strip()

    for family, notes in NOTE_FAMILIES.items():
        for family_note in notes:
            if family_note in note_lower or note_lower in family_note:
                return family

    return 'unknown'


def get_note_families_for_notes(notes: List[str]) -> Dict[str, int]:
    """
    Get family distribution for a list of notes.

    Args:
        notes: List of note names

    Returns:
        Dict mapping family names to counts
    """
    family_counts: Dict[str, int] = {}

    for note in notes:
        family = get_note_family(note)
        family_counts[family] = family_counts.get(family, 0) + 1

    return family_counts


def calculate_family_distribution(notes: List[str]) -> Dict[str, float]:
    """
    Calculate normalized family distribution for notes.

    Args:
        notes: List of note names

    Returns:
        Dict mapping family names to proportions (0-1)
    """
    if not notes:
        return {}

    family_counts = get_note_families_for_notes(notes)
    total = sum(family_counts.values())

    return {
        family: count / total
        for family, count in family_counts.items()
    }


def calculate_profile_match(
    note_families: Dict[str, float],
    profile: Dict[str, float]
) -> float:
    """
    Calculate how well note families match a profile.

    Uses cosine similarity between family distributions.

    Args:
        note_families: Dict of family -> proportion
        profile: Dict of family -> weight

    Returns:
        Similarity score (0-1)
    """
    if not note_families or not profile:
        return 0.0

    # Get all families
    all_families = set(note_families.keys()) | set(profile.keys())

    # Create vectors
    vec1 = [note_families.get(f, 0.0) for f in all_families]
    vec2 = [profile.get(f, 0.0) for f in all_families]

    # Cosine similarity
    import numpy as np

    vec1_arr = np.array(vec1)
    vec2_arr = np.array(vec2)

    norm1 = np.linalg.norm(vec1_arr)
    norm2 = np.linalg.norm(vec2_arr)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    similarity = np.dot(vec1_arr, vec2_arr) / (norm1 * norm2)
    return float(similarity)


def get_complementary_notes(notes: List[str], limit: int = 5) -> List[str]:
    """
    Suggest complementary notes based on existing notes.

    Args:
        notes: Existing notes
        limit: Max number of suggestions

    Returns:
        List of suggested note names
    """
    # Get current family distribution
    current_families = get_note_families_for_notes(notes)

    # Find underrepresented families
    suggestions = []

    # Complementary pairs
    complements = {
        'citrus': ['woody', 'spicy'],
        'floral': ['woody', 'oriental'],
        'fruity': ['woody', 'fresh'],
        'woody': ['citrus', 'spicy'],
        'oriental': ['fresh', 'citrus'],
        'spicy': ['citrus', 'woody'],
        'fresh': ['woody', 'oriental'],
        'green': ['floral', 'woody'],
        'gourmand': ['spicy', 'woody']
    }

    # Get dominant family
    if current_families:
        dominant = max(current_families, key=current_families.get)
        if dominant in complements:
            for comp_family in complements[dominant]:
                # Suggest popular notes from complementary families
                if comp_family in NOTE_FAMILIES:
                    suggestions.extend(NOTE_FAMILIES[comp_family][:2])

    return suggestions[:limit]


def get_seasonal_recommendation_boost(
    note_families: Dict[str, float],
    season: str
) -> float:
    """
    Calculate seasonal appropriateness boost.

    Args:
        note_families: Family distribution of fragrance
        season: Season name (spring/summer/fall/winter)

    Returns:
        Boost factor (0-1)
    """
    if season.lower() not in SEASON_PROFILES:
        return 0.5  # Neutral

    profile = SEASON_PROFILES[season.lower()]
    return calculate_profile_match(note_families, profile)


def get_occasion_recommendation_boost(
    note_families: Dict[str, float],
    occasion: str
) -> float:
    """
    Calculate occasion appropriateness boost.

    Args:
        note_families: Family distribution of fragrance
        occasion: Occasion name

    Returns:
        Boost factor (0-1)
    """
    if occasion.lower() not in OCCASION_PROFILES:
        return 0.5  # Neutral

    profile = OCCASION_PROFILES[occasion.lower()]
    return calculate_profile_match(note_families, profile)
