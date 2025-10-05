import requests
import logging
from typing import Optional, List, Dict
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, date
import re

class AINewsScraper:
    def __init__(self, timeout: int = 10, user_agent: str = None):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.base_url = 'https://www.artificialintelligence-news.com/'
        
        # Configure logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
    
    def _parse_date(self, date_text: str) -> Optional[date]:
        """
        Parse date from AI News format (e.g., 'September 26, 2025')
        """
        try:
            # Handle various date formats
            date_text = date_text.strip()
            # Try standard format first
            return datetime.strptime(date_text, '%B %d, %Y').date()
        except Exception as e:
            self.logger.warning(f"Could not parse date '{date_text}': {e}")
            return None
    
    def scrape_page(self, url: str) -> Optional[dict]:
        """
        Scrape a webpage and extract basic information
        
        Args:
            url (str): The URL to scrape
            
        Returns:
            dict: Extracted data or None if failed
        """
        try:
            # Validate URL
            parsed_url = urlparse(url)
            if not all([parsed_url.scheme, parsed_url.netloc]):
                raise ValueError("Invalid URL format")
            
            self.logger.info(f"Scraping: {url}")
            
            # Make request with error handling
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract data
            data = {
                'url': url,
                'title': self._get_title(soup),
                'meta_description': self._get_meta_description(soup),
                'headings': self._get_headings(soup),
                'links': self._get_links(soup, url),
                'status_code': response.status_code
            }
            
            self.logger.info(f"Successfully scraped: {url}")
            return data
            
        except requests.RequestException as e:
            self.logger.error(f"Request failed for {url}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Scraping failed for {url}: {e}")
            return None
    
    def _get_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        title_tag = soup.find('title')
        return title_tag.get_text(strip=True) if title_tag else "No title found"
    
    def _get_meta_description(self, soup: BeautifulSoup) -> str:
        """Extract meta description"""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        return meta_desc.get('content', '') if meta_desc else "No description found"
    
    def _get_headings(self, soup: BeautifulSoup) -> dict:
        """Extract all headings (h1-h6)"""
        headings = {}
        for i in range(1, 7):
            tags = soup.find_all(f'h{i}')
            headings[f'h{i}'] = [tag.get_text(strip=True) for tag in tags]
        return headings
    
    def _get_links(self, soup: BeautifulSoup, base_url: str) -> list:
        """Extract all links from the page"""
        links = []
        for link in soup.find_all('a', href=True):
            absolute_url = urljoin(base_url, link['href'])
            links.append({
                'text': link.get_text(strip=True),
                'url': absolute_url
            })
        return links
    
    def _extract_news_article(self, article_element) -> Optional[Dict]:
        """
        Extract news article information from a news item element
        """
        try:
            article_data = {}
            
            # Find the title and URL
            title_link = article_element.find('h1') or article_element.find('h2') or article_element.find('h3')
            if title_link:
                link = title_link.find('a')
                if link:
                    article_data['title'] = link.get_text(strip=True)
                    article_data['url'] = urljoin(self.base_url, link.get('href', ''))
                else:
                    # Sometimes the h tag itself is wrapped in an anchor
                    parent_link = title_link.find_parent('a')
                    if parent_link:
                        article_data['title'] = title_link.get_text(strip=True)
                        article_data['url'] = urljoin(self.base_url, parent_link.get('href', ''))
            
            # Find category
            category_elem = article_element.find('a', href=lambda x: x and '/categories/' in x)
            if category_elem:
                article_data['category'] = category_elem.get_text(strip=True)
            
            # Find date
            # Look for date patterns in the text
            date_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}'
            article_text = article_element.get_text()
            date_match = re.search(date_pattern, article_text)
            if date_match:
                article_data['date_str'] = date_match.group()
                article_data['date'] = self._parse_date(date_match.group())
            
            # Extract excerpt if available
            # Look for any p tags that might contain description
            desc_elem = article_element.find('p')
            if desc_elem:
                article_data['excerpt'] = desc_elem.get_text(strip=True)[:200] + '...'
            
            return article_data if 'title' in article_data and 'url' in article_data else None
            
        except Exception as e:
            self.logger.error(f"Error extracting article: {e}")
            return None

    def scrape_todays_news(self, target_date: date = None, days_back: int = 0) -> List[Dict]:
        """
        Scrape today's news from AI News website
        
        Args:
            target_date: Specific date to search for (default is today)
            days_back: Number of days to look back (useful if today's news not yet published)
        """
        if target_date is None:
            target_date = date.today()
        
        self.logger.info(f"Scraping news for date: {target_date}")
        
        try:
            # Get the main page
            response = self.session.get(self.base_url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all article containers
            articles = []
            
            # Strategy 1: Look for news items by structure pattern
            # The site uses patterns like heading + date + category
            news_containers = []
            
            # Find all links that look like news articles (containing /news/ in URL)
            for link in soup.find_all('a', href=lambda x: x and '/news/' in x and x.endswith('/')):
                # Get the parent container that might have the date
                container = link.find_parent(['div', 'article', 'section', 'li'])
                if container and container not in news_containers:
                    news_containers.append(container)
            
            # Also look for h1, h2, h3 tags that are article titles
            for heading in soup.find_all(['h1', 'h2', 'h3']):
                if heading.find('a', href=lambda x: x and '/news/' in x):
                    container = heading.find_parent(['div', 'article', 'section', 'li'])
                    if container and container not in news_containers:
                        news_containers.append(container)
            
            # Extract articles from containers
            for container in news_containers:
                article = self._extract_news_article(container)
                if article:
                    articles.append(article)
            
            # Filter by date (today or within days_back)
            filtered_articles = []
            for article in articles:
                if 'date' in article and article['date']:
                    days_diff = (target_date - article['date']).days
                    if 0 <= days_diff <= days_back:
                        filtered_articles.append(article)
            
            # Remove duplicates based on URL
            seen_urls = set()
            unique_articles = []
            for article in filtered_articles:
                if article['url'] not in seen_urls:
                    seen_urls.add(article['url'])
                    unique_articles.append(article)
            
            # Sort by date (newest first)
            unique_articles.sort(key=lambda x: x.get('date', date.min), reverse=True)
            
            self.logger.info(f"Found {len(unique_articles)} unique articles")
            return unique_articles
            
        except Exception as e:
            self.logger.error(f"Error scraping today's news: {e}")
            return []

    def print_todays_news(self, articles: List[Dict]):
        """
        Pretty print news articles
        """
        if not articles:
            print("No news articles found.")
            return
            
        print(f"\n{'='*80}")
        print(f"AI NEWS - Recent Articles")
        print(f"{'='*80}\n")
        
        for i, article in enumerate(articles, 1):
            print(f"{i}. {article.get('title', 'No title')}")
            if 'category' in article:
                print(f"   Category: {article['category']}")
            print(f"   Date: {article.get('date_str', 'No date')}")
            print(f"   URL: {article.get('url', 'No URL')}")
            if 'excerpt' in article:
                print(f"   Excerpt: {article['excerpt']}")
            print(f"   {'-'*76}\n")

# Usage example
if __name__ == "__main__":
    try:
        # Initialize the scraper
        print("Initializing scraper...")
        scraper = AINewsScraper(timeout=15)
        
        # Scrape today's news
        print("Starting to scrape AI News website...")
        print(f"Looking for news from: {date.today().strftime('%B %d, %Y')}")
        
        # First try to get today's news
        todays_articles = scraper.scrape_todays_news()
        
        # If no articles found for today, try looking back a few days
        if not todays_articles:
            print("\nNo articles found for today. Looking for recent news (last 3 days)...")
            todays_articles = scraper.scrape_todays_news(days_back=3)
        
        # Print the results
        scraper.print_todays_news(todays_articles)
        
        # Also save to a file
        if todays_articles:
            import json
            filename = f"ai_news_{date.today().strftime('%Y-%m-%d')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(todays_articles, f, indent=2, ensure_ascii=False, default=str)
            print(f"\nResults saved to: {filename}")
    except Exception as e:
        print(f"Error occurred: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()