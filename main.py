#!/usr/bin/env python3
"""
AI News Scraper - Professional Implementation
Scrapes AI news from artificialintelligence-news.com with anti-bot measures
"""

import argparse
import sys
from datetime import datetime, date, timedelta
from typing import Optional
import signal
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from scraper_core import AINewsScraper, ScraperException
from config import config
import logging


console = Console()


def signal_handler(signum, frame):
    """Handle interrupt signals gracefully"""
    console.print("\n[yellow]Scraping interrupted by user.[/yellow]")
    sys.exit(0)


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="AI News Scraper - Fetch latest AI news articles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                     # Scrape today's news
  %(prog)s --days-back 7       # Look back 7 days
  %(prog)s --date 2025-09-20   # Scrape specific date
  %(prog)s --output-dir ./news # Save to specific directory
  %(prog)s --format csv        # Save as CSV instead of JSON
  %(prog)s --no-display        # Don't display results, just save
        """
    )
    
    parser.add_argument(
        '-d', '--date',
        type=str,
        help='Target date (YYYY-MM-DD format). Default: today'
    )
    
    parser.add_argument(
        '-b', '--days-back',
        type=int,
        help=f'Number of days to look back. Default: {config.days_to_look_back}'
    )
    
    parser.add_argument(
        '-o', '--output-dir',
        type=str,
        help=f'Output directory for saved files. Default: {config.output_directory}'
    )
    
    parser.add_argument(
        '-f', '--format',
        choices=['json', 'csv', 'both'],
        default='json',
        help='Output format. Default: json'
    )
    
    parser.add_argument(
        '--no-display',
        action='store_true',
        help="Don't display results in terminal"
    )
    
    parser.add_argument(
        '--timeout',
        type=int,
        help=f'Request timeout in seconds. Default: {config.timeout}'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help=f'Logging level. Default: {config.log_level}'
    )
    
    parser.add_argument(
        '--no-cloudscraper',
        action='store_true',
        help='Disable cloudscraper (use regular requests)'
    )
    
    parser.add_argument(
        '--proxy',
        type=str,
        help='Proxy URL (e.g., http://proxy:8080)'
    )
    
    return parser.parse_args()


def main():
    """Main entry point"""
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Parse arguments
    args = parse_arguments()
    
    # Show banner
    banner_text = Text("AI News Scraper", style="bold blue")
    banner = Panel(banner_text, expand=False, border_style="blue")
    console.print(banner)
    console.print()
    
    try:
        # Build custom configuration from arguments
        custom_config = {}
        
        if args.days_back is not None:
            custom_config['days_to_look_back'] = args.days_back
        
        if args.output_dir:
            custom_config['output_directory'] = args.output_dir
        
        if args.timeout:
            custom_config['timeout'] = args.timeout
        
        if args.log_level:
            custom_config['log_level'] = args.log_level
        
        if args.no_cloudscraper:
            custom_config['use_cloudscraper'] = False
        
        if args.proxy:
            custom_config['use_proxy'] = True
            custom_config['proxy_url'] = args.proxy
        
        # Set save format
        if args.format == 'json':
            custom_config['save_json'] = True
            custom_config['save_csv'] = False
        elif args.format == 'csv':
            custom_config['save_json'] = False
            custom_config['save_csv'] = True
        elif args.format == 'both':
            custom_config['save_json'] = True
            custom_config['save_csv'] = True
        
        # Parse target date
        target_date = None
        if args.date:
            try:
                target_date = datetime.strptime(args.date, '%Y-%m-%d').date()
                console.print(f"Target date: [cyan]{target_date.strftime('%B %d, %Y')}[/cyan]")
            except ValueError:
                console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
                return 1
        else:
            target_date = date.today()
            console.print(f"Target date: [cyan]{target_date.strftime('%B %d, %Y')} (today)[/cyan]")
        
        # Initialize scraper
        console.print("\n[yellow]Initializing scraper...[/yellow]")
        scraper = AINewsScraper(custom_config)
        
        # Scrape news
        console.print()
        articles = scraper.scrape_news(target_date=target_date)
        
        # Handle results
        if articles:
            console.print(f"\n[green]Successfully scraped {len(articles)} articles![/green]\n")
            
            # Display results unless disabled
            if not args.no_display:
                scraper.display_results(articles)
            
            # Save results
            scraper.save_results(articles)
            
            # Show summary
            console.print(f"\n[bold green]Summary:[/bold green]")
            console.print(f"  Total articles: {len(articles)}")
            
            # Date range of articles
            if articles:
                dates = [a['date'] for a in articles if 'date' in a and a['date']]
                if dates:
                    console.print(f"  Date range: {min(dates)} to {max(dates)}")
            
            # Categories breakdown
            categories = {}
            for article in articles:
                cat = article.get('category', 'Uncategorized')
                categories[cat] = categories.get(cat, 0) + 1
            
            if categories:
                console.print("\n[bold]Articles by category:[/bold]")
                for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
                    console.print(f"  {cat}: {count}")
        
        else:
            console.print("\n[yellow]No articles found for the specified criteria.[/yellow]")
            
            # Suggest looking back further
            if custom_config.get('days_to_look_back', config.days_to_look_back) < 7:
                console.print("[dim]Tip: Try using --days-back 7 to look back a full week[/dim]")
        
        console.print("\n[green]Scraping completed![/green]")
        return 0
        
    except ScraperException as e:
        console.print(f"\n[red]Scraper error: {e}[/red]")
        return 1
    except KeyboardInterrupt:
        console.print("\n[yellow]Scraping interrupted by user.[/yellow]")
        return 0
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")
        logging.exception("Unexpected error in main")
        return 1


if __name__ == "__main__":
    sys.exit(main())