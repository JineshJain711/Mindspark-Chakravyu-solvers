import feedparser
import hashlib
from datetime import datetime
from app.services.database_manager import save_risk_event
import time
import requests
from bs4 import BeautifulSoup

class NewsCollector:
    def __init__(self, app):
        self.app = app
    
    def generate_article_id(self, title, published):
        """Generate unique ID for article"""
        unique_string = f"{title}_{published}"
        return hashlib.md5(unique_string.encode()).hexdigest()
    
    def parse_date(self, date_string):
        """Parse various date formats"""
        try:
            return datetime(*date_string[:6])
        except:
            try:
                # Parse timezone-aware datetime and convert to naive
                dt = datetime.strptime(date_string, '%a, %d %b %Y %H:%M:%S %z')
                return dt.replace(tzinfo=None)
            except:
                try:
                    # Parse timezone-aware datetime and convert to naive
                    dt = datetime.strptime(date_string, '%Y-%m-%dT%H:%M:%S%z')
                    return dt.replace(tzinfo=None)
                except:
                    return datetime.now()
    
    def fetch_live_news(self):
        """Fetch news from all RSS feeds"""
        all_news = []
        for url, category, broad_class in self.app.config['RSS_FEEDS']:
            try:
                print(f"📡 Fetching from: {url}")
                feed = feedparser.parse(url)
                
                for entry in feed.entries[:20]:  # Limit to 20 articles per feed
                    try:
                        article_time = self.parse_date(entry.published)
                        
                        # Only include recent articles (last 48 hours)
                        time_diff = datetime.now() - article_time
                        if abs(time_diff.days) <= 2:
                            news_item = {
                                'id': self.generate_article_id(entry.title, entry.published),
                                'title': entry.title,
                                'summary': entry.summary if "summary" in entry else "",
                                'published': entry.published,
                                'link': entry.link,
                                'rss_source': url,
                                'category': category,
                                'broad_class': broad_class,
                                'is_analyzed': False
                            }
                            all_news.append(news_item)
                    except Exception as e:
                        print(f"❌ Error processing article: {str(e)}")
                        continue
                        
            except Exception as e:
                print(f"❌ Error fetching from {url}: {str(e)}")
                continue
        
        return all_news
    
    def collect_and_store_news(self):
        """Main method to collect and store news"""
        with self.app.app_context():
            try:
                news_items = self.fetch_live_news()
                saved_count = 0
                
                for item in news_items:
                    save_risk_event(self.app, item)
                    saved_count += 1
                
                print(f"✅ Saved {saved_count} new articles")
                return saved_count
                
            except Exception as e:
                print(f"❌ Error in news collection: {e}")
                return 0

# Global instance
news_collector = None

def init_news_collector(app):
    global news_collector
    news_collector = NewsCollector(app)