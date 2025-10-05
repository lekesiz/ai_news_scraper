# AI News Scraper - Professional Edition

A robust, production-ready web scraper for extracting AI-related news from artificialintelligence-news.com with advanced anti-bot measures and comprehensive error handling.

## Features

- **Anti-Bot Protection**: Uses CloudScraper to bypass basic anti-bot measures
- **Intelligent Retry Logic**: Automatic retries with exponential backoff
- **Random User Agents**: Rotates user agents to appear more human-like
- **Request Delays**: Configurable random delays between requests
- **Comprehensive Logging**: Detailed logs for debugging and monitoring
- **Multiple Output Formats**: Save as JSON or CSV
- **Date Filtering**: Search for articles from specific dates or date ranges
- **Duplicate Detection**: Automatically removes duplicate articles
- **Rich CLI Interface**: Beautiful terminal output with progress indicators
- **Configuration Management**: Flexible configuration via environment variables or arguments
- **Error Recovery**: Graceful handling of network errors and parsing issues

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ai_news_scraper_complete
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. (Optional) Copy and configure environment variables:
```bash
cp .env.example .env
# Edit .env with your preferred settings
```

## Usage

### Basic Usage

Scrape today's news:
```bash
python main.py
```

### Advanced Usage

Look back 7 days for articles:
```bash
python main.py --days-back 7
```

Scrape specific date:
```bash
python main.py --date 2025-09-20
```

Save as CSV:
```bash
python main.py --format csv
```

Save to custom directory:
```bash
python main.py --output-dir ./my_news
```

Use proxy:
```bash
python main.py --proxy http://proxy.example.com:8080
```

### Command Line Options

```
usage: main.py [-h] [-d DATE] [-b DAYS_BACK] [-o OUTPUT_DIR] 
               [-f {json,csv,both}] [--no-display] [--timeout TIMEOUT]
               [--log-level {DEBUG,INFO,WARNING,ERROR}] [--no-cloudscraper]
               [--proxy PROXY]

AI News Scraper - Fetch latest AI news articles

optional arguments:
  -h, --help            show this help message and exit
  -d DATE, --date DATE  Target date (YYYY-MM-DD format). Default: today
  -b DAYS_BACK, --days-back DAYS_BACK
                        Number of days to look back
  -o OUTPUT_DIR, --output-dir OUTPUT_DIR
                        Output directory for saved files
  -f {json,csv,both}, --format {json,csv,both}
                        Output format. Default: json
  --no-display          Don't display results in terminal
  --timeout TIMEOUT     Request timeout in seconds
  --log-level {DEBUG,INFO,WARNING,ERROR}
                        Logging level
  --no-cloudscraper     Disable cloudscraper (use regular requests)
  --proxy PROXY         Proxy URL (e.g., http://proxy:8080)
```

## Configuration

The scraper can be configured via environment variables or command-line arguments. See `.env.example` for all available options.

### Key Configuration Options

- `SCRAPER_TIMEOUT`: Request timeout (default: 30 seconds)
- `SCRAPER_MAX_RETRIES`: Maximum retry attempts (default: 3)
- `SCRAPER_USE_CLOUDSCRAPER`: Enable CloudScraper for anti-bot bypass (default: true)
- `SCRAPER_DAYS_TO_LOOK_BACK`: Days to search if no articles found today (default: 3)
- `SCRAPER_REQUEST_DELAY_MIN/MAX`: Random delay range between requests

## Output

The scraper saves articles with the following information:
- Title
- URL
- Category
- Publication date
- Excerpt (first 300 characters)
- Author (if available)
- Image URL (if available)

### Output Formats

**JSON Output** (`ai_news_YYYY-MM-DD.json`):
```json
[
  {
    "title": "AI Makes Major Breakthrough",
    "url": "https://example.com/article",
    "category": "Research",
    "date": "2025-09-28",
    "date_str": "September 28, 2025",
    "excerpt": "Scientists announce...",
    "author": "John Doe"
  }
]
```

**CSV Output** (`ai_news_YYYY-MM-DD.csv`):
```csv
title,url,category,date,date_str,excerpt,author
"AI Makes Major Breakthrough","https://example.com/article","Research","2025-09-28","September 28, 2025","Scientists announce...","John Doe"
```

## Testing

Run the test suite:
```bash
python -m pytest test_scraper_advanced.py -v
```

Run quick functional test:
```bash
python test_scraper_advanced.py --quick
```

## Error Handling

The scraper handles various error scenarios:
- **403 Forbidden**: Indicates anti-bot protection - scraper will retry with different headers
- **Network Errors**: Automatic retry with exponential backoff
- **Parsing Errors**: Gracefully skips malformed articles
- **Rate Limiting**: Configurable delays between requests

## Logging

Logs are saved to the `logs/` directory with timestamps. Log level can be configured via:
- Environment variable: `SCRAPER_LOG_LEVEL`
- Command line: `--log-level DEBUG`

## Troubleshooting

### No Articles Found
- Try increasing `--days-back` to search older articles
- Website structure may have changed - check logs for parsing errors
- Anti-bot protection may be blocking requests - ensure CloudScraper is enabled

### 403 Forbidden Errors
- Enable CloudScraper (default)
- Try using a proxy
- Increase request delays in configuration

### Timeout Errors
- Increase timeout with `--timeout 60`
- Check internet connection
- Website may be slow or down

## Architecture

```
main.py              # CLI entry point
├── scraper_core.py  # Core scraping logic
├── config.py        # Configuration management
├── requirements.txt # Python dependencies
└── tests/           # Test suite
```

### Key Components

- **ScraperConfig**: Pydantic-based configuration with validation
- **AINewsScraper**: Main scraper class with retry logic and error handling
- **CloudScraper Integration**: Bypasses JavaScript challenges and basic anti-bot measures
- **Rich CLI**: Beautiful terminal output with progress indicators

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

[Add your license here]

## Disclaimer

This scraper is for educational and research purposes. Always respect website terms of service and robots.txt. Use responsibly and avoid overwhelming servers with requests.