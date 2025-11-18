"""
Web scraper for Fragrantica fragrance data.
"""
import asyncio
import logging
import random
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse
import time

import aiohttp
from bs4 import BeautifulSoup
import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FragranticaScraper:
    """Scraper for Fragrantica fragrance database."""

    BASE_URL = "https://www.fragrantica.com"
    SEARCH_URL = f"{BASE_URL}/search/"

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    ]

    def __init__(self, rate_limit_delay: float = 2.0, max_retries: int = 3):
        """
        Initialize scraper with rate limiting.

        Args:
            rate_limit_delay: Minimum delay between requests in seconds
            max_retries: Maximum number of retry attempts for failed requests
        """
        self.rate_limit_delay = rate_limit_delay
        self.max_retries = max_retries
        self.last_request_time = 0
        self.session = None

    def _get_headers(self) -> Dict[str, str]:
        """Get random headers for requests."""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

    async def _rate_limit(self):
        """Implement rate limiting between requests."""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        if time_since_last_request < self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay - time_since_last_request)
        self.last_request_time = time.time()

    async def _fetch_page(self, url: str, session: aiohttp.ClientSession) -> Optional[str]:
        """
        Fetch a page with retry logic and exponential backoff.

        Args:
            url: URL to fetch
            session: aiohttp session

        Returns:
            HTML content as string or None if failed
        """
        await self._rate_limit()

        for attempt in range(self.max_retries):
            try:
                async with session.get(url, headers=self._get_headers(), timeout=30) as response:
                    if response.status == 200:
                        return await response.text()
                    elif response.status == 429:  # Too many requests
                        wait_time = (2 ** attempt) * self.rate_limit_delay
                        logger.warning(f"Rate limited, waiting {wait_time}s before retry")
                        await asyncio.sleep(wait_time)
                    else:
                        logger.warning(f"HTTP {response.status} for {url}")
                        return None
            except asyncio.TimeoutError:
                logger.warning(f"Timeout fetching {url}, attempt {attempt + 1}/{self.max_retries}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
            except Exception as e:
                logger.error(f"Error fetching {url}: {str(e)}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)

        logger.error(f"Failed to fetch {url} after {self.max_retries} attempts")
        return None

    async def search_fragrance(self, query: str) -> List[Dict[str, str]]:
        """
        Search Fragrantica and return list of fragrance URLs.

        Args:
            query: Search query string

        Returns:
            List of dicts with 'name', 'brand', and 'url' keys
        """
        search_url = f"{self.SEARCH_URL}?query={query.replace(' ', '+')}"

        async with aiohttp.ClientSession() as session:
            html = await self._fetch_page(search_url, session)

        if not html:
            return []

        soup = BeautifulSoup(html, 'lxml')
        results = []

        # Find search results - Fragrantica uses specific div structure
        search_items = soup.find_all('div', class_='cell small-12 medium-6 large-4')

        for item in search_items[:20]:  # Limit to top 20 results
            try:
                link = item.find('a', href=True)
                if link and '/perfume/' in link['href']:
                    url = urljoin(self.BASE_URL, link['href'])

                    # Extract name and brand from the link structure
                    name_elem = item.find('h3')
                    brand_elem = item.find('div', class_='brand')

                    if name_elem:
                        name = name_elem.get_text(strip=True)
                        brand = brand_elem.get_text(strip=True) if brand_elem else "Unknown"

                        results.append({
                            'name': name,
                            'brand': brand,
                            'url': url
                        })
            except Exception as e:
                logger.warning(f"Error parsing search result: {str(e)}")
                continue

        return results

    def parse_notes_pyramid(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """
        Parse the notes pyramid section.

        Args:
            soup: BeautifulSoup object of fragrance page

        Returns:
            Dict with 'top', 'heart', 'base' keys containing lists of note names
        """
        pyramid = {'top': [], 'heart': [], 'base': []}

        # Find the pyramid structure
        pyramid_section = soup.find('div', class_='pyramidIngredients')
        if not pyramid_section:
            return pyramid

        # Parse each level
        position_map = {
            'Top Notes': 'top',
            'Middle Notes': 'heart',
            'Base Notes': 'base',
            'Heart Notes': 'heart'
        }

        for position_label, position_key in position_map.items():
            # Find the section for this position
            section = pyramid_section.find('h4', string=re.compile(position_label, re.I))
            if section:
                # Get the next div which contains the notes
                notes_div = section.find_next('div', class_='cell')
                if notes_div:
                    note_links = notes_div.find_all('a', href=re.compile('/notes/'))
                    for link in note_links:
                        note_name = link.get_text(strip=True)
                        if note_name and note_name not in pyramid[position_key]:
                            pyramid[position_key].append(note_name)

        return pyramid

    def parse_main_accords(self, soup: BeautifulSoup) -> List[Dict[str, any]]:
        """
        Parse main accords bar chart with intensities.

        Args:
            soup: BeautifulSoup object of fragrance page

        Returns:
            List of dicts with 'name' and 'intensity' (0-1 scale)
        """
        accords = []

        # Find the accords section
        accords_section = soup.find('div', class_='accord-bar')
        if not accords_section:
            # Try alternative structure
            accords_section = soup.find('div', id='main-content')

        if accords_section:
            # Find all accord bars
            accord_items = accords_section.find_all('div', style=re.compile('width:'))

            for item in accord_items:
                try:
                    # Extract accord name
                    accord_name = item.get_text(strip=True)

                    # Extract intensity from style width
                    style = item.get('style', '')
                    width_match = re.search(r'width:\s*(\d+(?:\.\d+)?)%', style)

                    if width_match and accord_name:
                        intensity = float(width_match.group(1)) / 100.0
                        accords.append({
                            'name': accord_name,
                            'intensity': round(intensity, 2)
                        })
                except Exception as e:
                    logger.warning(f"Error parsing accord: {str(e)}")
                    continue

        return accords

    async def scrape_fragrance(self, url: str) -> Optional[Dict]:
        """
        Scrape single fragrance page and return structured data.

        Args:
            url: Fragrance page URL

        Returns:
            Dict with fragrance data or None if failed
        """
        async with aiohttp.ClientSession() as session:
            html = await self._fetch_page(url, session)

        if not html:
            return None

        try:
            soup = BeautifulSoup(html, 'lxml')

            # Extract basic information
            name_elem = soup.find('h1', itemprop='name')
            name = name_elem.get_text(strip=True) if name_elem else "Unknown"

            brand_elem = soup.find('span', itemprop='name')
            brand = brand_elem.get_text(strip=True) if brand_elem else "Unknown"

            # Extract year
            year = None
            year_elem = soup.find('a', href=re.compile('/designer/'))
            if year_elem:
                year_text = year_elem.find_next('b', string=re.compile(r'\d{4}'))
                if year_text:
                    year_match = re.search(r'\d{4}', year_text.get_text())
                    if year_match:
                        year = int(year_match.group())

            # Extract perfumer
            perfumer = None
            perfumer_elem = soup.find('div', class_='votes', string=re.compile('Perfumer'))
            if perfumer_elem:
                perfumer_link = perfumer_elem.find_next('a', href=re.compile('/noses/'))
                if perfumer_link:
                    perfumer = perfumer_link.get_text(strip=True)

            # Extract gender
            gender = "unisex"  # Default
            gender_elem = soup.find('p', style=re.compile('margin-top'))
            if gender_elem:
                gender_text = gender_elem.get_text().lower()
                if 'for women' in gender_text:
                    gender = 'female'
                elif 'for men' in gender_text:
                    gender = 'male'

            # Extract ratings
            rating = None
            votes = 0
            rating_elem = soup.find('span', itemprop='ratingValue')
            if rating_elem:
                try:
                    rating = float(rating_elem.get_text(strip=True))
                except ValueError:
                    pass

            votes_elem = soup.find('span', itemprop='ratingCount')
            if votes_elem:
                try:
                    votes = int(votes_elem.get_text(strip=True))
                except ValueError:
                    pass

            # Extract longevity and sillage (simplified - these are user ratings)
            longevity = None
            sillage = None

            # Try to find longevity/sillage votes
            stats_divs = soup.find_all('div', class_='cell small-6')
            for div in stats_divs:
                text = div.get_text().lower()
                if 'longevity' in text:
                    # Parse the bar chart or votes
                    pass  # This would require more complex parsing
                elif 'sillage' in text:
                    pass  # This would require more complex parsing

            # Extract image
            image_url = None
            img_elem = soup.find('img', itemprop='image')
            if img_elem:
                image_url = img_elem.get('src')

            # Extract description
            description = None
            desc_elem = soup.find('div', itemprop='description')
            if desc_elem:
                description = desc_elem.get_text(strip=True)

            # Parse notes pyramid
            pyramid = self.parse_notes_pyramid(soup)

            # Parse main accords
            accords = self.parse_main_accords(soup)

            fragrance_data = {
                'name': name,
                'brand': brand,
                'year': year,
                'perfumer': perfumer,
                'gender': gender,
                'rating': rating,
                'votes': votes,
                'longevity': longevity,
                'sillage': sillage,
                'url': url,
                'image_url': image_url,
                'description': description,
                'notes': pyramid,
                'main_accords': accords
            }

            logger.info(f"Successfully scraped: {name} by {brand}")
            return fragrance_data

        except Exception as e:
            logger.error(f"Error parsing fragrance page {url}: {str(e)}")
            return None

    async def scrape_multiple(self, urls: List[str]) -> List[Dict]:
        """
        Scrape multiple fragrances with rate limiting.

        Args:
            urls: List of fragrance URLs

        Returns:
            List of fragrance data dicts
        """
        results = []

        for i, url in enumerate(urls):
            logger.info(f"Scraping {i+1}/{len(urls)}: {url}")
            fragrance_data = await self.scrape_fragrance(url)

            if fragrance_data:
                results.append(fragrance_data)

            # Be respectful with rate limiting
            if i < len(urls) - 1:
                await asyncio.sleep(self.rate_limit_delay)

        return results

    async def get_popular_fragrances(self, limit: int = 100) -> List[str]:
        """
        Get URLs of popular fragrances from Fragrantica.

        Args:
            limit: Maximum number of URLs to return

        Returns:
            List of fragrance URLs
        """
        urls = []

        # Fragrantica's popular perfumes page
        popular_url = f"{self.BASE_URL}/search/?type=popular"

        async with aiohttp.ClientSession() as session:
            html = await self._fetch_page(popular_url, session)

        if not html:
            return urls

        soup = BeautifulSoup(html, 'lxml')

        # Find all perfume links
        links = soup.find_all('a', href=re.compile('/perfume/'))

        for link in links:
            if len(urls) >= limit:
                break

            href = link.get('href')
            if href and '/perfume/' in href:
                full_url = urljoin(self.BASE_URL, href)
                if full_url not in urls:
                    urls.append(full_url)

        return urls[:limit]


# Convenience function for testing
async def test_scraper():
    """Test the scraper functionality."""
    scraper = FragranticaScraper(rate_limit_delay=2.0)

    # Test search
    print("Testing search...")
    results = await scraper.search_fragrance("Dior Sauvage")
    for r in results[:3]:
        print(f"  - {r['name']} by {r['brand']}")
        print(f"    {r['url']}")

    # Test scraping a single fragrance
    if results:
        print("\nTesting fragrance scraping...")
        fragrance = await scraper.scrape_fragrance(results[0]['url'])
        if fragrance:
            print(f"  Name: {fragrance['name']}")
            print(f"  Brand: {fragrance['brand']}")
            print(f"  Year: {fragrance['year']}")
            print(f"  Rating: {fragrance['rating']}")
            print(f"  Top notes: {', '.join(fragrance['notes']['top'])}")
            print(f"  Heart notes: {', '.join(fragrance['notes']['heart'])}")
            print(f"  Base notes: {', '.join(fragrance['notes']['base'])}")
            print(f"  Main accords: {fragrance['main_accords']}")


if __name__ == "__main__":
    asyncio.run(test_scraper())
