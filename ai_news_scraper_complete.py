#!/usr/bin/env python3
"""
AI News Scraper - Scrapes today's news from artificialintelligence-news.com
"""

import requests
import logging
from typing import Optional, List, Dict
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, date
import re
import json
import sys

class AINewsScraper:
    def __init__(self, timeout: int = 10, user_agent: str = None):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.base_url = 'https://www.artificialintelligence-news.com/'
        
        # Configure logging to stdout
        logging.basicConfig(
            level=logging.INFO, 
            format='%(asctime)s - %(levelname)s - %(message)s',
            stream=sys.stdout
        )
        self.logger = logging.getLogger(__name__)
    
    def _parse_date(self, date_text: str) -> Optional[date]:
        """
        Parse date from AI News format (e.g., 'September 26, 2025')
        """
        try:
            date_text = date_text.strip()
            return datetime.strptime(date_text, '%B %d, %Y').date()
        except Exception as e:
            self.logger.warning(f"Could not parse date '{date_text}': {e}")
            return None
    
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
            date_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}'
            article_text = article_element.get_text()
            date_match = re.search(date_pattern, article_text)
            if date_match:
                article_data['date_str'] = date_match.group()
                article_data['date'] = self._parse_date(date_match.group())
            
            # Extract excerpt if available
            desc_elem = article_element.find('p')
            if desc_elem:
                article_data['excerpt'] = desc_elem.get_text(strip=True)[:200]
                if len(desc_elem.get_text(strip=True)) > 200:
                    article_data['excerpt'] += '...'
            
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
        
        self.logger.info(f"Scraping news from: {self.base_url}")
        self.logger.info(f"Looking for articles from the last {days_back + 1} days")
        
        try:
            # Get the main page
            self.logger.info("Fetching main page...")
            response = self.session.get(self.base_url, timeout=self.timeout)
            response.raise_for_status()
            self.logger.info(f"Page fetched successfully. Status code: {response.status_code}")
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all article containers
            articles = []
            
            # Strategy 1: Look for news items by structure pattern
            news_containers = []
            
            # Find all links that look like news articles (containing /news/ in URL)
            news_links = soup.find_all('a', href=lambda x: x and '/news/' in x and x.endswith('/'))
            self.logger.info(f"Found {len(news_links)} news links")
            
            for link in news_links:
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
            
            self.logger.info(f"Found {len(news_containers)} potential article containers")
            
            # Extract articles from containers
            for i, container in enumerate(news_containers):
                article = self._extract_news_article(container)
                if article:
                    articles.append(article)
                    if i < 5:  # Log first 5 for debugging
                        self.logger.debug(f"Article {i+1}: {article.get('title', 'No title')} - {article.get('date_str', 'No date')}")
            
            self.logger.info(f"Extracted {len(articles)} articles total")
            
            # Filter by date (today or within days_back)
            filtered_articles = []
            for article in articles:
                if 'date' in article and article['date']:
                    days_diff = (target_date - article['date']).days
                    if 0 <= days_diff <= days_back:
                        filtered_articles.append(article)
                        self.logger.debug(f"Including article from {article['date']}: {article.get('title', '')[:50]}...")
            
            self.logger.info(f"Found {len(filtered_articles)} articles within date range")
            
            # Remove duplicates based on URL
            seen_urls = set()
            unique_articles = []
            for article in filtered_articles:
                if article['url'] not in seen_urls:
                    seen_urls.add(article['url'])
                    unique_articles.append(article)
            
            # Sort by date (newest first)
            unique_articles.sort(key=lambda x: x.get('date', date.min), reverse=True)
            
            self.logger.info(f"Returning {len(unique_articles)} unique articles")
            return unique_articles
            
        except requests.RequestException as e:
            self.logger.error(f"Request failed: {e}")
            return []
        except Exception as e:
            self.logger.error(f"Error scraping news: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def print_todays_news(self, articles: List[Dict]):
        """
        Pretty print news articles
        """
        if not articles:
            print("\n❌ No news articles found.")
            return
            
        print(f"\n{'='*80}")
        print(f"🤖 AI NEWS - Recent Articles")
        print(f"{'='*80}\n")
        
        for i, article in enumerate(articles, 1):
            print(f"{i}. 📰 {article.get('title', 'No title')}")
            if 'category' in article:
                print(f"   📁 Category: {article['category']}")
            print(f"   📅 Date: {article.get('date_str', 'No date')}")
            print(f"   🔗 URL: {article.get('url', 'No URL')}")
            if 'excerpt' in article:
                print(f"   📝 Excerpt: {article['excerpt']}")
            print(f"   {'-'*76}\n")


def main():
    """Main function to run the scraper"""
    print("\n🚀 AI News Scraper Starting...\n")
    
    try:
        # Initialize the scraper
        scraper = AINewsScraper(timeout=15)
        
        # Scrape today's news
        print(f"📅 Today's date: {date.today().strftime('%B %d, %Y')}")
        print("🔍 Searching for today's articles...")
        
        # First try to get today's news
        todays_articles = scraper.scrape_todays_news()
        
        # If no articles found for today, try looking back a few days
        if not todays_articles:
            print("\n📊 No articles found for today. Looking for recent news (last 3 days)...")
            todays_articles = scraper.scrape_todays_news(days_back=3)
        
        # Print the results
        scraper.print_todays_news(todays_articles)
        
        # Also save to a file
        if todays_articles:
            filename = f"ai_news_{date.today().strftime('%Y-%m-%d')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(todays_articles, f, indent=2, ensure_ascii=False, default=str)
            print(f"💾 Results saved to: {filename}")
            print(f"📊 Total articles saved: {len(todays_articles)}")
        
        print("\n✅ Scraping completed successfully!")
        
    except KeyboardInterrupt:
        print("\n⚠️  Scraping interrupted by user")
    except Exception as e:
        print(f"\n❌ Error occurred: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()