# Fragrance Recommender

A comprehensive fragrance recommendation system that scrapes fragrance data from Fragrantica, analyzes scent pyramids, and provides intelligent recommendations based on user preferences, liked fragrances, and olfactory similarity.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![React](https://img.shields.io/badge/react-18.2+-blue.svg)

## Features

### 🔍 Advanced Search & Discovery
- **Simple Search**: Search fragrances by name or brand
- **Advanced Filtering**: Multi-criteria search with filters for:
  - Brand, perfumer, gender
  - Year range, rating range
  - Longevity and sillage levels
  - Required/excluded notes
  - Note families
- **Browse**: Explore popular fragrances
- **Detailed Views**: Complete fragrance information with pyramids and accords
- **Auto-complete**: Quick note, brand, and perfumer suggestions

### 🎯 Advanced Recommendation Engine
- **Content-Based Filtering**: Find similar fragrances using note similarity
- **Embedding-Based Similarity**: Semantic similarity using sentence transformers
- **Custom Pyramid Search**: Build your own scent pyramid to find matches
- **Preference-Based**: Get recommendations based on liked/disliked fragrances
- **Hybrid Recommendations**: Combine multiple signals for better results
- **Contextual Recommendations**: Get suggestions based on season, occasion, or time of day
- **Note Family Analysis**: 13 note families (citrus, floral, woody, oriental, etc.)
- **Complementary Fragrances**: Find fragrances perfect for layering or collection diversity
- **User Profile Analysis**: Understand your fragrance preferences and patterns

### 🌐 Web Scraping
- Ethical scraping from Fragrantica with rate limiting
- Extracts fragrance metadata (name, brand, notes, accords, ratings)
- Parses scent pyramids (top/heart/base notes)
- Caches scraped data locally

### 📊 Technical Features
- SQLite database with full-text search
- Vector embeddings for semantic similarity
- RESTful API with FastAPI
- React frontend with Tailwind CSS
- Docker support for easy deployment

## Tech Stack

### Backend
- **Python 3.10+**
- **FastAPI** - Modern web framework
- **SQLAlchemy** - ORM and database management
- **BeautifulSoup4** - Web scraping
- **sentence-transformers** - Text embeddings
- **scikit-learn** - Machine learning utilities
- **Pydantic** - Data validation

### Frontend
- **React 18** with TypeScript
- **Tailwind CSS** - Styling
- **Axios** - API communication

### DevOps
- **Docker** & **Docker Compose**
- **Poetry** - Python dependency management
- **Nginx** - Frontend serving

## Quick Start

### Prerequisites
- Python 3.10 or higher
- Node.js 18 or higher
- Poetry (Python package manager)
- Docker & Docker Compose (optional)

### Option 1: Docker (Recommended)

1. **Clone the repository**
   ```bash
   cd scent_scraper
   ```

2. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

3. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Option 2: Manual Setup

#### Backend Setup

1. **Navigate to backend directory**
   ```bash
   cd backend
   ```

2. **Install dependencies with Poetry**
   ```bash
   poetry install
   ```

3. **Activate virtual environment**
   ```bash
   poetry shell
   ```

4. **Initialize database and populate with sample data**
   ```bash
   python populate_db.py --limit 25
   ```

5. **Run the backend server**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

#### Frontend Setup

1. **Navigate to frontend directory**
   ```bash
   cd frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Create environment file**
   ```bash
   cp .env.example .env
   ```

4. **Run the development server**
   ```bash
   npm start
   ```

5. **Access the application**
   - Frontend: http://localhost:3000

## Database Population

The `populate_db.py` script scrapes fragrances from Fragrantica and populates the database.

### Basic Usage

```bash
# Scrape 25 fragrances (default)
python populate_db.py

# Scrape specific number of fragrances
python populate_db.py --limit 50

# Add a single fragrance by URL
python populate_db.py --url "https://www.fragrantica.com/perfume/Dior/Sauvage-31861.html"

# Generate embeddings for existing fragrances
python populate_db.py --embeddings-only
```

### Important Notes

- The scraper respects rate limits (2-3 seconds between requests)
- Scraping is done responsibly and ethically
- Initial population of 25 fragrances takes ~2-3 minutes
- Embeddings are generated automatically after scraping

## API Documentation

Once the backend is running, visit http://localhost:8000/docs for interactive API documentation.

### Key Endpoints

#### Search
- `GET /api/search/fragrances?q=query` - Simple search by name/brand
- `GET /api/search/autocomplete?q=query` - Get autocomplete suggestions
- `POST /api/search/advanced` - Advanced multi-criteria search
- `GET /api/search/brands` - List all brands
- `GET /api/search/perfumers` - List all perfumers
- `GET /api/search/notes` - List all fragrance notes

#### Recommendations
- `GET /api/recommend/similar/{id}` - Get similar fragrances by embedding
- `POST /api/recommend/by-pyramid` - Recommend by custom note pyramid
- `POST /api/recommend/by-preferences` - Recommend based on liked fragrances
- `POST /api/recommend/hybrid` - Hybrid content + collaborative filtering
- `POST /api/recommend/by-context` - **NEW** Contextual recommendations (season/occasion/time)
- `GET /api/recommend/complementary/{id}` - **NEW** Get complementary fragrances for layering
- `GET /api/recommend/profile/{session_id}` - **NEW** Analyze user preference patterns

#### Fragrances
- `GET /api/fragrances/{id}` - Get fragrance details
- `POST /api/fragrances/scrape` - Scrape and add new fragrance
- `POST /api/fragrances/preferences` - Add user preference (like/dislike)
- `GET /api/fragrances/preferences/{session_id}` - Get user preferences
- `GET /api/fragrances/stats/database` - Get database statistics

## Project Structure

```
scent_scraper/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application
│   │   ├── database.py          # SQLAlchemy models
│   │   ├── scraper.py           # Fragrantica scraper
│   │   ├── recommender.py       # Recommendation engine
│   │   ├── embeddings.py        # Vector embeddings
│   │   ├── schemas.py           # Pydantic models
│   │   └── routes/
│   │       ├── search.py        # Search endpoints
│   │       ├── recommend.py     # Recommendation endpoints
│   │       └── fragrances.py    # Fragrance management
│   ├── data/
│   │   └── fragrances.db        # SQLite database
│   ├── tests/
│   ├── populate_db.py           # Database population script
│   ├── pyproject.toml           # Poetry dependencies
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SearchBar.tsx
│   │   │   ├── FragranceCard.tsx
│   │   │   ├── PyramidInput.tsx
│   │   │   ├── RecommendationList.tsx
│   │   │   └── FragranceDetails.tsx
│   │   ├── services/
│   │   │   └── api.ts           # API client
│   │   ├── App.tsx              # Main application
│   │   └── index.tsx
│   ├── public/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## How It Works

### 1. Web Scraping
- The scraper extracts fragrance data from Fragrantica
- Parses scent pyramids (top/heart/base notes)
- Extracts main accords with intensity levels
- Stores metadata (ratings, perfumer, year, etc.)

### 2. Embedding Generation
- Converts fragrance data to text descriptions
- Uses sentence-transformers to generate semantic embeddings
- Embeddings capture the "essence" of each fragrance
- Enables similarity search using cosine similarity

### 3. Recommendation Algorithms

#### Note-Based Similarity (Jaccard)
- Compares note overlap between fragrances
- Weighted by position: top (30%), heart (40%), base (30%)
- Fast and interpretable

#### Embedding-Based Similarity
- Uses cosine similarity on vector embeddings
- Captures semantic relationships
- Better for nuanced recommendations

#### Preference-Based
- Averages embeddings of liked fragrances
- Finds nearest neighbors to the "ideal" profile
- Filters out disliked fragrances

#### Hybrid
- Combines content-based and collaborative filtering
- Configurable weighting (alpha parameter)
- Best overall performance

#### Contextual Recommendations (NEW)
- Analyzes note families (13 categories: citrus, floral, woody, etc.)
- Seasonal profiles (spring/summer/fall/winter)
- Occasion matching (office, date, evening, sport, formal)
- Time of day optimization (morning, afternoon, evening, night)
- Returns recommendations with contextual explanations

#### Complementary Fragrances (NEW)
- Identifies fragrances that complement a given fragrance
- Perfect for layering or building a diverse collection
- Balances familiar notes with new olfactory elements
- Explains what makes each fragrance complementary

#### User Profile Analysis (NEW)
- Analyzes preference patterns from liked fragrances
- Identifies favorite note families, brands, and individual notes
- Provides insights into olfactory preferences
- Enables personalized recommendations

## Ethical Considerations

- Respects robots.txt
- Rate limiting (2-3 seconds between requests)
- User-Agent rotation
- No aggressive scraping
- Caches data to minimize requests
- Proper attribution to Fragrantica

## Troubleshooting

### Backend Issues

**Database errors:**
```bash
# Reset database
rm backend/data/fragrances.db
python backend/populate_db.py
```

**Import errors:**
```bash
# Reinstall dependencies
cd backend
poetry install
```

### Frontend Issues

**API connection errors:**
- Verify backend is running on port 8000
- Check REACT_APP_API_URL in .env
- Check CORS settings in backend

**Build errors:**
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

## License

This project is licensed under the MIT License.

## Acknowledgments

- Fragrance data sourced from [Fragrantica](https://www.fragrantica.com)
- Embeddings powered by [sentence-transformers](https://www.sbert.net/)
- Built with [FastAPI](https://fastapi.tiangolo.com/) and [React](https://reactjs.org/)

---

**Note**: This project is for educational purposes. Always respect website terms of service when scraping.