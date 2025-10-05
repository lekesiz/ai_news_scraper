#!/usr/bin/env python3
"""
Offline test for AI News Scraper with mock HTML
"""

from scraper_core import AINewsScraper
from unittest.mock import patch, Mock
from datetime import date
import json
from pathlib import Path


def create_mock_html():
    """Create a realistic mock HTML page"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI News - Latest Artificial Intelligence News</title>
    </head>
    <body>
        <header>
            <h1>AI News</h1>
            <nav>
                <a href="/categories/research/">Research</a>
                <a href="/categories/models/">Models</a>
                <a href="/categories/policy/">Policy</a>
            </nav>
        </header>
        
        <main>
            <article class="news-item">
                <h2><a href="/news/gpt-5-announced-breakthrough/">GPT-5 Announced: Major Breakthrough in AI Reasoning</a></h2>
                <div class="meta">
                    <span class="date">September 28, 2025</span>
                    <a href="/categories/models/" class="category">Models</a>
                    <span class="author">By Sarah Johnson</span>
                </div>
                <p class="excerpt">OpenAI has announced GPT-5, their latest language model that demonstrates unprecedented reasoning capabilities. The model shows significant improvements in logical reasoning, mathematical problem-solving, and creative tasks. Researchers claim it represents a major step towards AGI...</p>
                <img src="/images/gpt5-announcement.jpg" alt="GPT-5 Announcement">
            </article>
            
            <article class="news-item">
                <h2><a href="/news/eu-ai-act-implementation/">EU AI Act Implementation Begins</a></h2>
                <div class="meta">
                    <span class="date">September 27, 2025</span>
                    <a href="/categories/policy/" class="category">Policy</a>
                    <span class="author">By Michael Chen</span>
                </div>
                <p class="excerpt">The European Union begins implementing its landmark AI Act today, setting new standards for AI development and deployment. The regulation introduces risk-based categories for AI systems and establishes strict requirements for high-risk applications...</p>
            </article>
            
            <div class="news-post">
                <h3><a href="/news/deepmind-protein-folding-update/">DeepMind's AlphaFold 3 Solves Complex Protein Interactions</a></h3>
                <div class="post-meta">
                    <time>September 26, 2025</time>
                    <a href="/categories/research/">Research</a>
                </div>
                <p>DeepMind has released AlphaFold 3, which can now predict complex protein-protein interactions with remarkable accuracy. This breakthrough could accelerate drug discovery and our understanding of biological processes at the molecular level...</p>
            </div>
            
            <article>
                <h2><a href="/news/ai-job-market-report/">AI Creates 2 Million New Jobs in 2025</a></h2>
                <span>September 25, 2025</span> | <a href="/categories/industry/">Industry</a>
                <p>A new report shows that AI has created over 2 million new jobs in 2025, offsetting concerns about job displacement. The majority of new positions are in AI development, AI ethics, and human-AI collaboration roles...</p>
            </article>
            
            <div class="old-article">
                <h3><a href="/news/old-news-item/">Older AI News from Last Month</a></h3>
                <span>August 20, 2025</span>
                <p>This is an older article that should be filtered out...</p>
            </div>
        </main>
    </body>
    </html>
    """


def test_offline_scraping():
    """Test the scraper with mock HTML"""
    print("🧪 Running offline scraper test with mock HTML...\n")
    
    # Create scraper with test configuration
    scraper = AINewsScraper({
        'timeout': 5,
        'use_cloudscraper': False,
        'log_level': 'INFO',
        'save_json': True,
        'save_csv': True,
        'output_directory': Path('./offline_test_output')
    })
    
    # Mock the _fetch_page method to return our test HTML
    with patch.object(scraper, '_fetch_page', return_value=create_mock_html()):
        # Test 1: Scrape today's news (should get 1 article)
        print("Test 1: Scraping today's news only...")
        articles_today = scraper.scrape_news(target_date=date(2025, 9, 28), days_back=0)
        print(f"✅ Found {len(articles_today)} articles for today")
        
        # Test 2: Scrape with 3 days lookback (should get 4 articles)
        print("\nTest 2: Scraping with 3 days lookback...")
        articles_3days = scraper.scrape_news(target_date=date(2025, 9, 28), days_back=3)
        print(f"✅ Found {len(articles_3days)} articles in last 3 days")
        
        # Test 3: Display results
        print("\nTest 3: Displaying results...")
        scraper.display_results(articles_3days)
        
        # Test 4: Save results
        print("\nTest 4: Saving results to files...")
        scraper.save_results(articles_3days, "offline_test")
        
        # Test 5: Verify article content
        print("\nTest 5: Verifying article content...")
        if articles_3days:
            first_article = articles_3days[0]
            print(f"  Title: {first_article.get('title', 'N/A')}")
            print(f"  Category: {first_article.get('category', 'N/A')}")
            print(f"  Date: {first_article.get('date_str', 'N/A')}")
            print(f"  URL: {first_article.get('url', 'N/A')}")
            print(f"  Excerpt: {first_article.get('excerpt', 'N/A')[:100]}...")
            
            # Verify expected content
            assert first_article['title'] == "GPT-5 Announced: Major Breakthrough in AI Reasoning"
            assert first_article['category'] == "Models"
            assert first_article['date'] == date(2025, 9, 28)
            assert "OpenAI has announced GPT-5" in first_article['excerpt']
            print("  ✅ Content verification passed!")
        
        # Test 6: Check date filtering
        print("\nTest 6: Verifying date filtering...")
        dates = [a['date'] for a in articles_3days if 'date' in a]
        print(f"  Article dates: {dates}")
        assert all(d >= date(2025, 9, 25) for d in dates if d)
        assert all(d <= date(2025, 9, 28) for d in dates if d)
        print("  ✅ Date filtering working correctly!")
        
        # Test 7: Check duplicate handling
        print("\nTest 7: Testing duplicate handling...")
        # Mock HTML with duplicates
        duplicate_html = create_mock_html() + create_mock_html()
        with patch.object(scraper, '_fetch_page', return_value=duplicate_html):
            articles_dup = scraper.scrape_news(target_date=date(2025, 9, 28), days_back=3)
            print(f"  Articles after duplicate removal: {len(articles_dup)}")
            assert len(articles_dup) == len(articles_3days)  # Should be same as without duplicates
            print("  ✅ Duplicate handling working correctly!")
        
        print("\n✅ All offline tests passed successfully!")
        
        # Show summary
        print("\n📊 Test Summary:")
        print(f"  - Total unique articles found: {len(articles_3days)}")
        print(f"  - Date range: {min(dates)} to {max(dates)}")
        print(f"  - Categories found: {set(a.get('category', 'N/A') for a in articles_3days)}")
        
        return True


def test_error_scenarios():
    """Test error handling scenarios"""
    print("\n\n🧪 Testing error scenarios...\n")
    
    scraper = AINewsScraper({
        'timeout': 5,
        'use_cloudscraper': False,
        'log_level': 'WARNING'
    })
    
    # Test 1: Empty HTML
    print("Test 1: Empty HTML response...")
    with patch.object(scraper, '_fetch_page', return_value="<html><body></body></html>"):
        articles = scraper.scrape_news()
        assert len(articles) == 0
        print("✅ Handled empty HTML correctly")
    
    # Test 2: Malformed HTML
    print("\nTest 2: Malformed HTML...")
    with patch.object(scraper, '_fetch_page', return_value="<html><body><article><h2>Broken"):
        articles = scraper.scrape_news()
        # Should handle gracefully without crashing
        print("✅ Handled malformed HTML without crashing")
    
    # Test 3: Network error simulation
    print("\nTest 3: Network error handling...")
    from scraper_core import NetworkException
    with patch.object(scraper, '_fetch_page', side_effect=NetworkException("Connection refused")):
        articles = scraper.scrape_news()
        assert len(articles) == 0
        print("✅ Handled network error gracefully")
    
    print("\n✅ All error scenarios handled correctly!")


if __name__ == "__main__":
    try:
        # Run offline tests
        test_offline_scraping()
        
        # Run error scenario tests
        test_error_scenarios()
        
        print("\n🎉 All tests completed successfully!")
        
    except AssertionError as e:
        print(f"\n❌ Test assertion failed: {e}")
    except Exception as e:
        print(f"\n❌ Test error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()