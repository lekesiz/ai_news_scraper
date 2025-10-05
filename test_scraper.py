#!/usr/bin/env python3

print("Starting test...")

try:
    from scraping import AINewsScraper
    from datetime import date
    
    print("Imports successful")
    
    # Create scraper instance
    scraper = AINewsScraper()
    print("Scraper created")
    
    # Try to fetch news
    print(f"Fetching news for: {date.today()}")
    articles = scraper.scrape_todays_news(days_back=3)
    
    print(f"Found {len(articles)} articles")
    
    # Print first article if any
    if articles:
        print("\nFirst article:")
        print(f"Title: {articles[0].get('title', 'No title')}")
        print(f"Date: {articles[0].get('date_str', 'No date')}")
        print(f"URL: {articles[0].get('url', 'No URL')}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()