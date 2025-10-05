#!/usr/bin/env python3
"""
Advanced test suite for AI News Scraper
"""

import pytest
import sys
from datetime import date, timedelta
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import json
import tempfile
import logging

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from scraper_core import AINewsScraper, ScraperException, NetworkException
from config import ScraperConfig


class TestScraperConfig:
    """Test configuration management"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = ScraperConfig()
        assert config.timeout == 30
        assert config.max_retries == 3
        assert config.use_cloudscraper == True
        assert config.days_to_look_back == 3
    
    def test_config_validation(self):
        """Test configuration validation"""
        # Test invalid timeout
        with pytest.raises(ValueError):
            ScraperConfig(timeout=150)  # Over max
        
        # Test invalid retries
        with pytest.raises(ValueError):
            ScraperConfig(max_retries=15)  # Over max
        
        # Test valid delay configuration
        config = ScraperConfig(request_delay_min=1.0, request_delay_max=5.0)
        assert config.request_delay_max > config.request_delay_min
    
    def test_directory_creation(self):
        """Test automatic directory creation"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = ScraperConfig(
                output_directory=Path(tmpdir) / "test_output",
                log_directory=Path(tmpdir) / "test_logs"
            )
            assert config.output_directory.exists()
            assert config.log_directory.exists()


class TestAINewsScraper:
    """Test main scraper functionality"""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance with test configuration"""
        custom_config = {
            'timeout': 5,
            'use_cloudscraper': False,
            'log_level': 'DEBUG',
            'log_to_file': False
        }
        return AINewsScraper(custom_config)
    
    @pytest.fixture
    def sample_html(self):
        """Sample HTML content for testing"""
        return """
        <html>
        <body>
            <article>
                <h2><a href="/news/ai-breakthrough-2025/">AI Makes Major Breakthrough in 2025</a></h2>
                <a href="/categories/research/">Research</a>
                <p>September 28, 2025</p>
                <p>Scientists announce a major breakthrough in AI research...</p>
            </article>
            <article>
                <h2><a href="/news/openai-new-model/">OpenAI Releases New Model</a></h2>
                <a href="/categories/models/">Models</a>
                <p>September 27, 2025</p>
                <p>OpenAI has released its latest language model...</p>
            </article>
            <div class="news-item">
                <h3><a href="/news/ai-regulation-update/">New AI Regulations Announced</a></h3>
                <a href="/categories/policy/">Policy</a>
                <span>September 26, 2025</span>
                <p>Governments worldwide announce new AI regulations...</p>
            </div>
        </body>
        </html>
        """
    
    def test_initialization(self, scraper):
        """Test scraper initialization"""
        assert scraper.config.timeout == 5
        assert scraper.config.use_cloudscraper == False
        assert isinstance(scraper.logger, logging.Logger)
    
    @patch('scraper_core.requests.Session.get')
    def test_fetch_page_success(self, mock_get, scraper):
        """Test successful page fetching"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "<html><body>Test</body></html>"
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        result = scraper._fetch_page("http://example.com")
        assert result == "<html><body>Test</body></html>"
        mock_get.assert_called_once()
    
    @patch('scraper_core.requests.Session.get')
    def test_fetch_page_403_error(self, mock_get, scraper):
        """Test handling of 403 Forbidden error"""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.raise_for_status = Mock(side_effect=Exception("403"))
        mock_get.return_value = mock_response
        
        with pytest.raises(NetworkException) as exc_info:
            scraper._fetch_page("http://example.com")
        
        assert "Access forbidden" in str(exc_info.value)
    
    def test_parse_date_formats(self, scraper):
        """Test date parsing with various formats"""
        test_dates = [
            ("September 28, 2025", date(2025, 9, 28)),
            ("Sep 28, 2025", date(2025, 9, 28)),
            ("2025-09-28", date(2025, 9, 28)),
            ("28/09/2025", date(2025, 9, 28)),
            ("28 September 2025", date(2025, 9, 28)),
            ("Invalid Date", None),
            ("", None),
            (None, None)
        ]
        
        for date_str, expected in test_dates:
            result = scraper._parse_date(date_str)
            assert result == expected
    
    def test_extract_article_data(self, scraper, sample_html):
        """Test article data extraction"""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(sample_html, 'lxml')
        article = soup.find('article')
        
        data = scraper._extract_article_data(article, soup)
        
        assert data is not None
        assert data['title'] == "AI Makes Major Breakthrough in 2025"
        assert data['url'].endswith("/news/ai-breakthrough-2025/")
        assert data['category'] == "Research"
        assert data['date_str'] == "September 28, 2025"
        assert data['date'] == date(2025, 9, 28)
        assert "Scientists announce" in data['excerpt']
    
    @patch('scraper_core.AINewsScraper._fetch_page')
    def test_scrape_news_success(self, mock_fetch, scraper, sample_html):
        """Test successful news scraping"""
        mock_fetch.return_value = sample_html
        
        articles = scraper.scrape_news(target_date=date(2025, 9, 28), days_back=2)
        
        assert len(articles) == 3
        assert articles[0]['title'] == "AI Makes Major Breakthrough in 2025"
        assert articles[1]['title'] == "OpenAI Releases New Model"
        assert articles[2]['title'] == "New AI Regulations Announced"
    
    @patch('scraper_core.AINewsScraper._fetch_page')
    def test_scrape_news_with_date_filter(self, mock_fetch, scraper, sample_html):
        """Test news scraping with date filtering"""
        mock_fetch.return_value = sample_html
        
        # Only get today's news
        articles = scraper.scrape_news(target_date=date(2025, 9, 28), days_back=0)
        
        assert len(articles) == 1
        assert articles[0]['date'] == date(2025, 9, 28)
    
    def test_remove_duplicates(self, scraper):
        """Test duplicate article removal"""
        articles = [
            {'title': 'Article 1', 'url': 'http://example.com/1'},
            {'title': 'Article 2', 'url': 'http://example.com/2'},
            {'title': 'Article 1 Duplicate', 'url': 'http://example.com/1'},
            {'title': 'Article 3', 'url': 'http://example.com/3'},
        ]
        
        unique = scraper._remove_duplicates(articles)
        assert len(unique) == 3
        urls = [a['url'] for a in unique]
        assert len(set(urls)) == 3
    
    def test_save_results(self, scraper):
        """Test saving results to files"""
        with tempfile.TemporaryDirectory() as tmpdir:
            scraper.config.output_directory = Path(tmpdir)
            scraper.config.save_json = True
            scraper.config.save_csv = True
            
            articles = [
                {
                    'title': 'Test Article',
                    'url': 'http://example.com/test',
                    'date': date(2025, 9, 28),
                    'category': 'Test'
                }
            ]
            
            scraper.save_results(articles, 'test_output')
            
            # Check JSON file
            json_path = Path(tmpdir) / 'test_output.json'
            assert json_path.exists()
            with open(json_path) as f:
                data = json.load(f)
                assert len(data) == 1
                assert data[0]['title'] == 'Test Article'
            
            # Check CSV file
            csv_path = Path(tmpdir) / 'test_output.csv'
            assert csv_path.exists()


class TestIntegration:
    """Integration tests"""
    
    @pytest.mark.integration
    def test_real_website_structure(self):
        """Test against real website (skip if no internet)"""
        try:
            scraper = AINewsScraper({
                'timeout': 10,
                'use_cloudscraper': True
            })
            
            # Just test that we can fetch the page without error
            # Don't test specific content as website may change
            articles = scraper.scrape_news(days_back=7)
            
            # We should get some articles or empty list (not exception)
            assert isinstance(articles, list)
            
        except NetworkException:
            pytest.skip("Cannot reach website - skipping integration test")


def run_quick_test():
    """Run a quick test of the scraper"""
    print("Running quick scraper test...")
    
    try:
        # Initialize with test config
        scraper = AINewsScraper({
            'timeout': 15,
            'use_cloudscraper': True,
            'log_level': 'INFO'
        })
        
        # Try to scrape
        print(f"\nAttempting to scrape news from {scraper.base_url}")
        articles = scraper.scrape_news(days_back=7)
        
        if articles:
            print(f"\nSuccess! Found {len(articles)} articles:")
            for i, article in enumerate(articles[:5], 1):
                print(f"\n{i}. {article.get('title', 'No title')}")
                print(f"   Date: {article.get('date_str', 'No date')}")
                print(f"   Category: {article.get('category', 'N/A')}")
        else:
            print("\nNo articles found. This could be due to:")
            print("- Anti-bot protection on the website")
            print("- No recent articles published")
            print("- Changes in website structure")
        
        return True
        
    except Exception as e:
        print(f"\nError during test: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        # Run quick test
        success = run_quick_test()
        sys.exit(0 if success else 1)
    else:
        # Run pytest
        pytest.main([__file__, "-v"])