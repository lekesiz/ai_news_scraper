"""
Core scraper implementation with professional error handling and anti-bot measures
"""

import cloudscraper
import requests
from bs4 import BeautifulSoup
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, date
import re
import time
import random
from urllib.parse import urljoin, urlparse
import logging
from pathlib import Path
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from fake_useragent import UserAgent
from config import config
import json
import csv
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn


class ScraperException(Exception):
    """Base exception for scraper errors"""
    pass


class NetworkException(ScraperException):
    """Network-related errors"""
    pass


class ParsingException(ScraperException):
    """HTML parsing errors"""
    pass


class AINewsScraper:
    """Professional AI News Scraper with anti-bot measures and robust error handling"""
    
    def __init__(self, custom_config: Optional[Dict[str, Any]] = None):
        """
        Initialize the scraper with configuration
        
        Args:
            custom_config: Optional dictionary to override default configuration
        """
        # Override config if custom values provided
        if custom_config:
            for key, value in custom_config.items():
                if hasattr(config, key):
                    setattr(config, key, value)
        
        self.config = config
        self.console = Console()
        
        # Set up logging
        self._setup_logging()
        
        # Initialize user agent
        self.ua = UserAgent() if self.config.use_random_user_agent else None
        
        # Initialize session
        self._setup_session()
        
        self.base_url = self.config.base_url
        self.logger.info(f"Scraper initialized for {self.base_url}")
    
    def _setup_logging(self):
        """Configure logging with both file and console output"""
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(getattr(logging, self.config.log_level))
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # Console handler with rich formatting
        console_handler = logging.StreamHandler()
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler if enabled
        if self.config.log_to_file:
            log_file = self.config.log_directory / f"scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            file_handler = logging.FileHandler(log_file)
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
    
    def _setup_session(self):
        """Set up HTTP session with anti-bot measures"""
        if self.config.use_cloudscraper:
            self.session = cloudscraper.create_scraper(
                browser={
                    'browser': 'chrome',
                    'platform': 'windows',
                    'desktop': True
                }
            )
        else:
            self.session = requests.Session()
        
        # Set default headers
        self._update_headers()
        
        # Configure proxy if enabled
        if self.config.use_proxy and self.config.proxy_url:
            self.session.proxies = {
                'http': self.config.proxy_url,
                'https': self.config.proxy_url
            }
            self.logger.info(f"Using proxy: {self.config.proxy_url}")
    
    def _update_headers(self):
        """Update session headers with user agent"""
        headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        if self.config.custom_user_agent:
            headers['User-Agent'] = self.config.custom_user_agent
        elif self.ua:
            headers['User-Agent'] = self.ua.random
        else:
            headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        
        self.session.headers.update(headers)
    
    def _random_delay(self):
        """Add random delay between requests"""
        delay = random.uniform(self.config.request_delay_min, self.config.request_delay_max)
        self.logger.debug(f"Waiting {delay:.2f} seconds...")
        time.sleep(delay)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(NetworkException),
        reraise=True
    )
    def _fetch_page(self, url: str) -> str:
        """
        Fetch a page with retry logic and error handling
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content
            
        Raises:
            NetworkException: If the request fails
        """
        try:
            self.logger.info(f"Fetching: {url}")
            
            # Update user agent periodically
            if self.ua and random.random() < 0.3:  # 30% chance to update
                self._update_headers()
            
            response = self.session.get(
                url,
                timeout=self.config.timeout,
                allow_redirects=True
            )
            
            if response.status_code == 403:
                self.logger.error("403 Forbidden - Site may be blocking bots")
                raise NetworkException("Access forbidden - anti-bot measures detected")
            
            response.raise_for_status()
            
            self.logger.info(f"Successfully fetched {url} (Status: {response.status_code})")
            return response.text
            
        except requests.exceptions.Timeout:
            raise NetworkException(f"Timeout while fetching {url}")
        except requests.exceptions.ConnectionError:
            raise NetworkException(f"Connection error while fetching {url}")
        except requests.exceptions.HTTPError as e:
            raise NetworkException(f"HTTP error {e.response.status_code} for {url}")
        except Exception as e:
            self.logger.error(f"Unexpected error fetching {url}: {e}")
            raise NetworkException(f"Failed to fetch {url}: {str(e)}")
    
    def _parse_date(self, date_text: str) -> Optional[date]:
        """Parse date from various formats"""
        if not date_text:
            return None
        
        date_text = date_text.strip()
        
        # Common date formats
        formats = [
            '%B %d, %Y',      # September 26, 2025
            '%b %d, %Y',      # Sep 26, 2025
            '%Y-%m-%d',       # 2025-09-26
            '%d/%m/%Y',       # 26/09/2025
            '%m/%d/%Y',       # 09/26/2025
            '%d %B %Y',       # 26 September 2025
            '%d %b %Y',       # 26 Sep 2025
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_text, fmt).date()
            except ValueError:
                continue
        
        self.logger.warning(f"Could not parse date: {date_text}")
        return None
    
    def _extract_article_data(self, article_elem, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """
        Extract article data from HTML element
        
        Args:
            article_elem: BeautifulSoup element containing article
            soup: Full page BeautifulSoup object
            
        Returns:
            Dictionary with article data or None
        """
        try:
            article_data = {}
            
            # Find title and URL
            title_elem = None
            url = None
            
            # Look for heading tags
            for h_tag in ['h1', 'h2', 'h3', 'h4']:
                heading = article_elem.find(h_tag)
                if heading:
                    link = heading.find('a')
                    if link and link.get('href'):
                        title_elem = link
                        url = urljoin(self.base_url, link.get('href'))
                        break
                    else:
                        # Check if heading is wrapped in anchor
                        parent = heading.find_parent('a')
                        if parent and parent.get('href'):
                            title_elem = heading
                            url = urljoin(self.base_url, parent.get('href'))
                            break
            
            # Alternative: look for any anchor with /news/ in URL
            if not title_elem:
                news_link = article_elem.find('a', href=lambda x: x and '/news/' in x)
                if news_link:
                    title_elem = news_link
                    url = urljoin(self.base_url, news_link.get('href'))
            
            if not title_elem or not url:
                return None
            
            article_data['title'] = title_elem.get_text(strip=True)
            article_data['url'] = url
            
            # Extract category
            cat_link = article_elem.find('a', href=lambda x: x and '/categories/' in x)
            if cat_link:
                article_data['category'] = cat_link.get_text(strip=True)
            
            # Extract author
            author_elem = article_elem.find(['span', 'div'], class_=re.compile(r'author|by', re.I))
            if author_elem:
                author_text = author_elem.get_text(strip=True)
                author_match = re.search(r'[Bb]y\s+(.+)', author_text)
                if author_match:
                    article_data['author'] = author_match.group(1).strip()
            
            # Extract date
            date_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}'
            article_text = article_elem.get_text()
            date_match = re.search(date_pattern, article_text)
            if date_match:
                article_data['date_str'] = date_match.group()
                parsed_date = self._parse_date(date_match.group())
                if parsed_date:
                    article_data['date'] = parsed_date
            
            # Extract excerpt
            excerpt_elem = article_elem.find('p', class_=lambda x: not x or 'date' not in x.lower())
            if excerpt_elem:
                excerpt = excerpt_elem.get_text(strip=True)
                article_data['excerpt'] = excerpt[:300] + '...' if len(excerpt) > 300 else excerpt
            
            # Extract image
            img_elem = article_elem.find('img')
            if img_elem and img_elem.get('src'):
                article_data['image_url'] = urljoin(self.base_url, img_elem.get('src'))
            
            return article_data
            
        except Exception as e:
            self.logger.error(f"Error extracting article data: {e}")
            return None
    
    def scrape_news(self, target_date: Optional[date] = None, days_back: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Main method to scrape news articles
        
        Args:
            target_date: Specific date to look for (default: today)
            days_back: Number of days to look back (default: from config)
            
        Returns:
            List of article dictionaries
        """
        if target_date is None:
            target_date = date.today()
        
        if days_back is None:
            days_back = self.config.days_to_look_back
        
        self.logger.info(f"Starting news scrape for {target_date} (looking back {days_back} days)")
        
        articles = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            
            task = progress.add_task("Fetching news page...", total=None)
            
            try:
                # Add delay before request
                self._random_delay()
                
                # Fetch main page
                html_content = self._fetch_page(self.base_url)
                
                progress.update(task, description="Parsing articles...")
                
                # Parse HTML
                soup = BeautifulSoup(html_content, 'lxml')
                
                # Find article containers
                article_containers = self._find_article_containers(soup)
                
                self.logger.info(f"Found {len(article_containers)} potential article containers")
                
                # Extract articles
                for container in article_containers[:self.config.max_articles_per_page]:
                    article = self._extract_article_data(container, soup)
                    if article:
                        articles.append(article)
                
                progress.update(task, description=f"Extracted {len(articles)} articles")
                
                # Filter by date
                filtered_articles = self._filter_articles_by_date(articles, target_date, days_back)
                
                # Remove duplicates
                unique_articles = self._remove_duplicates(filtered_articles)
                
                # Sort by date
                unique_articles.sort(key=lambda x: x.get('date', date.min), reverse=True)
                
                progress.update(task, description=f"Found {len(unique_articles)} unique articles", completed=True)
                
                self.logger.info(f"Scraping completed: {len(unique_articles)} articles found")
                
                return unique_articles
                
            except NetworkException as e:
                self.logger.error(f"Network error during scraping: {e}")
                self.console.print(f"[red]Network error: {e}[/red]")
                return []
            except Exception as e:
                self.logger.error(f"Unexpected error during scraping: {e}")
                self.console.print(f"[red]Error: {e}[/red]")
                return []
    
    def _find_article_containers(self, soup: BeautifulSoup) -> List:
        """Find potential article containers in the page"""
        containers = []
        seen = set()
        
        # Strategy 1: Find links with /news/ in URL
        news_links = soup.find_all('a', href=lambda x: x and '/news/' in x and x.endswith('/'))
        for link in news_links:
            # Find parent container
            for parent_tag in ['article', 'div', 'section', 'li']:
                container = link.find_parent(parent_tag)
                if container and id(container) not in seen:
                    seen.add(id(container))
                    containers.append(container)
                    break
        
        # Strategy 2: Find article tags
        for article in soup.find_all('article'):
            if id(article) not in seen:
                seen.add(id(article))
                containers.append(article)
        
        # Strategy 3: Find divs with specific classes
        article_classes = ['post', 'article', 'news-item', 'entry', 'content-item']
        for cls in article_classes:
            for div in soup.find_all('div', class_=re.compile(cls, re.I)):
                if id(div) not in seen:
                    seen.add(id(div))
                    containers.append(div)
        
        return containers
    
    def _filter_articles_by_date(self, articles: List[Dict], target_date: date, days_back: int) -> List[Dict]:
        """Filter articles by date range"""
        filtered = []
        
        for article in articles:
            if 'date' in article and article['date']:
                days_diff = (target_date - article['date']).days
                if 0 <= days_diff <= days_back:
                    filtered.append(article)
                    self.logger.debug(f"Including article from {article['date']}: {article.get('title', '')[:50]}...")
        
        return filtered
    
    def _remove_duplicates(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate articles based on URL"""
        seen_urls = set()
        unique = []
        
        for article in articles:
            url = article.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique.append(article)
        
        return unique
    
    def display_results(self, articles: List[Dict]):
        """Display results in a formatted table"""
        if not articles:
            self.console.print("[yellow]No articles found.[/yellow]")
            return
        
        table = Table(title=f"AI News - {len(articles)} Articles", show_lines=True)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Title", style="green", width=50)
        table.add_column("Category", style="yellow", width=15)
        table.add_column("Date", style="magenta", width=12)
        table.add_column("URL", style="blue", width=40)
        
        for idx, article in enumerate(articles, 1):
            table.add_row(
                str(idx),
                article.get('title', 'No title')[:50] + '...' if len(article.get('title', '')) > 50 else article.get('title', 'No title'),
                article.get('category', 'N/A'),
                article.get('date_str', 'N/A'),
                article.get('url', 'N/A')[:40] + '...' if len(article.get('url', '')) > 40 else article.get('url', 'N/A')
            )
        
        self.console.print(table)
    
    def save_results(self, articles: List[Dict], base_filename: Optional[str] = None):
        """Save results to files"""
        if not articles:
            self.logger.info("No articles to save")
            return
        
        if base_filename is None:
            base_filename = f"ai_news_{date.today().strftime('%Y-%m-%d')}"
        
        # Save JSON
        if self.config.save_json:
            json_path = self.config.output_directory / f"{base_filename}.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(articles, f, indent=2, ensure_ascii=False, default=str)
            self.console.print(f"[green]Saved JSON: {json_path}[/green]")
            self.logger.info(f"Saved {len(articles)} articles to {json_path}")
        
        # Save CSV
        if self.config.save_csv:
            csv_path = self.config.output_directory / f"{base_filename}.csv"
            if articles:
                keys = set()
                for article in articles:
                    keys.update(article.keys())
                
                with open(csv_path, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=sorted(keys))
                    writer.writeheader()
                    for article in articles:
                        # Convert date objects to strings
                        row = {k: str(v) if isinstance(v, date) else v for k, v in article.items()}
                        writer.writerow(row)
                
                self.console.print(f"[green]Saved CSV: {csv_path}[/green]")
                self.logger.info(f"Saved {len(articles)} articles to {csv_path}")