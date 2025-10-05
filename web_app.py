#!/usr/bin/env python3
"""
AI News Scraper Web Interface
A modern Flask web application for the AI News Scraper
"""

from flask import Flask, render_template, request, jsonify, send_file, Response
from flask_cors import CORS
import json
from datetime import datetime, date, timedelta
from pathlib import Path
import threading
import queue
import time
import io
import csv
from scraper_core import AINewsScraper, NetworkException
import logging

# Configure Flask app
app = Flask(__name__)
CORS(app)
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Global variables for progress tracking
scraping_progress = {}
scraping_results = {}

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_progress(task_id):
    """Generate progress updates for SSE"""
    while task_id in scraping_progress and scraping_progress[task_id]['status'] != 'completed':
        progress = scraping_progress.get(task_id, {})
        yield f"data: {json.dumps(progress)}\n\n"
        time.sleep(0.5)
    
    # Send final result
    if task_id in scraping_results:
        final_data = {
            'status': 'completed',
            'progress': 100,
            'message': 'Scraping completed!',
            'results': scraping_results[task_id]
        }
        yield f"data: {json.dumps(final_data)}\n\n"


def scrape_in_background(task_id, target_date, days_back):
    """Run scraper in background thread"""
    try:
        # Update progress
        scraping_progress[task_id] = {
            'status': 'running',
            'progress': 10,
            'message': 'Initializing scraper...'
        }
        
        # Initialize scraper
        scraper = AINewsScraper({
            'timeout': 15,
            'use_cloudscraper': True,
            'log_level': 'INFO',
            'save_json': False,
            'save_csv': False
        })
        
        # Update progress
        scraping_progress[task_id] = {
            'status': 'running',
            'progress': 30,
            'message': f'Fetching news from {target_date}...'
        }
        
        # Scrape news
        articles = scraper.scrape_news(target_date=target_date, days_back=days_back)
        
        # Store results
        scraping_results[task_id] = {
            'articles': articles,
            'count': len(articles),
            'date': target_date.isoformat(),
            'days_back': days_back
        }
        
        # Update progress
        scraping_progress[task_id] = {
            'status': 'completed',
            'progress': 100,
            'message': f'Found {len(articles)} articles!'
        }
        
    except NetworkException as e:
        scraping_progress[task_id] = {
            'status': 'error',
            'progress': 0,
            'message': f'Network error: {str(e)}'
        }
        scraping_results[task_id] = {'articles': [], 'error': str(e)}
    except Exception as e:
        scraping_progress[task_id] = {
            'status': 'error',
            'progress': 0,
            'message': f'Error: {str(e)}'
        }
        scraping_results[task_id] = {'articles': [], 'error': str(e)}


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/api/scrape', methods=['POST'])
def start_scraping():
    """Start scraping process"""
    try:
        data = request.get_json()
        
        # Parse date
        date_str = data.get('date', date.today().isoformat())
        target_date = datetime.fromisoformat(date_str).date()
        days_back = int(data.get('days_back', 3))
        
        # Generate task ID
        task_id = f"task_{int(time.time() * 1000)}"
        
        # Start background scraping
        thread = threading.Thread(
            target=scrape_in_background,
            args=(task_id, target_date, days_back)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'message': 'Scraping started'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


@app.route('/api/progress/<task_id>')
def get_progress(task_id):
    """Get scraping progress via Server-Sent Events"""
    return Response(
        generate_progress(task_id),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


@app.route('/api/results/<task_id>')
def get_results(task_id):
    """Get scraping results"""
    if task_id in scraping_results:
        return jsonify({
            'success': True,
            'data': scraping_results[task_id]
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Task not found'
        }), 404


@app.route('/api/export/<task_id>/<format>')
def export_results(task_id, format):
    """Export results as JSON, CSV or XML"""
    if task_id not in scraping_results:
        return jsonify({'error': 'Task not found'}), 404
    
    articles = scraping_results[task_id].get('articles', [])
    
    if format == 'json':
        # Create JSON file
        output = io.StringIO()
        json.dump(articles, output, indent=2, default=str)
        output.seek(0)
        
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='application/json',
            as_attachment=True,
            download_name=f'ai_news_{date.today()}.json'
        )
        
    elif format == 'csv':
        # Create CSV file
        output = io.StringIO()
        if articles:
            fieldnames = list(articles[0].keys())
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            for article in articles:
                # Convert date objects to strings
                row = {k: str(v) if isinstance(v, date) else v for k, v in article.items()}
                writer.writerow(row)
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'ai_news_{date.today()}.csv'
        )
    
    elif format == 'xml':
        # Create XML file
        xml_content = '<?xml version="1.0" encoding="UTF-8"?>\n<articles>\n'
        
        for article in articles:
            xml_content += '  <article>\n'
            xml_content += f'    <title>{escape_xml(article.get("title", ""))}</title>\n'
            xml_content += f'    <url>{escape_xml(article.get("url", ""))}</url>\n'
            xml_content += f'    <category>{escape_xml(article.get("category", ""))}</category>\n'
            xml_content += f'    <date>{escape_xml(str(article.get("date", "")))}</date>\n'
            xml_content += f'    <dateString>{escape_xml(article.get("date_str", ""))}</dateString>\n'
            xml_content += f'    <author>{escape_xml(article.get("author", ""))}</author>\n'
            xml_content += f'    <excerpt><![CDATA[{article.get("excerpt", "")}]]></excerpt>\n'
            if article.get("image_url"):
                xml_content += f'    <imageUrl>{escape_xml(article.get("image_url", ""))}</imageUrl>\n'
            xml_content += '  </article>\n'
        
        xml_content += '</articles>'
        
        return send_file(
            io.BytesIO(xml_content.encode('utf-8')),
            mimetype='application/xml',
            as_attachment=True,
            download_name=f'ai_news_{date.today()}.xml'
        )
    
    else:
        return jsonify({'error': 'Invalid format'}), 400


def escape_xml(text):
    """Escape special XML characters"""
    if not text:
        return ""
    text = str(text)
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&apos;"))


@app.route('/api/mock-scrape', methods=['POST'])
def mock_scrape():
    """Mock scrape for testing when site is not accessible"""
    try:
        data = request.get_json()
        task_id = f"mock_{int(time.time() * 1000)}"
        
        # Mock articles
        mock_articles = [
            {
                "title": "GPT-5 Achieves Human-Level Reasoning",
                "url": "https://example.com/gpt5-reasoning",
                "category": "Models",
                "date": date.today().isoformat(),
                "date_str": date.today().strftime("%B %d, %Y"),
                "excerpt": "OpenAI announces GPT-5 with unprecedented reasoning capabilities...",
                "author": "Sarah Chen"
            },
            {
                "title": "EU Finalizes AI Regulation Framework",
                "url": "https://example.com/eu-ai-regulation",
                "category": "Policy",
                "date": (date.today() - timedelta(days=1)).isoformat(),
                "date_str": (date.today() - timedelta(days=1)).strftime("%B %d, %Y"),
                "excerpt": "The European Union has finalized its comprehensive AI regulation framework...",
                "author": "Michael Brown"
            },
            {
                "title": "DeepMind's New Algorithm Solves Protein Folding",
                "url": "https://example.com/deepmind-proteins",
                "category": "Research",
                "date": (date.today() - timedelta(days=2)).isoformat(),
                "date_str": (date.today() - timedelta(days=2)).strftime("%B %d, %Y"),
                "excerpt": "DeepMind announces a breakthrough in protein structure prediction...",
                "author": "Dr. Lisa Wang"
            }
        ]
        
        # Store results
        scraping_results[task_id] = {
            'articles': mock_articles,
            'count': len(mock_articles),
            'date': date.today().isoformat(),
            'days_back': 3,
            'mock': True
        }
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'mock': True,
            'results': scraping_results[task_id]
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    Path('templates').mkdir(exist_ok=True)
    Path('static').mkdir(exist_ok=True)
    
    # Run the app
    app.run(debug=True, host='0.0.0.0', port=5001)