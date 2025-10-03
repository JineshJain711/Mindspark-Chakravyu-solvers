import os
from datetime import timedelta

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'tata-risk-monitor-secret-key'
    SQLITE_DATABASE_PATH = os.path.join(os.path.dirname(__file__), '../instance/risk_database.db')
    
    # RSS Feeds Configuration
    RSS_FEEDS = [
        ("https://auto.economictimes.indiatimes.com/rss/topstories", "Top Stories - Auto", "Automotive"),
        ("https://auto.economictimes.indiatimes.com/rss/auto-technology", "Auto Technology", "Automotive"),
        ("https://auto.economictimes.indiatimes.com/rss/passenger-vehicle", "Passenger Vehicle", "PV"),
        ("https://auto.hindustantimes.com/rss/auto/cars", "Cars", "PV"),
        ("https://auto.hindustantimes.com/rss/auto/electric-vehicles", "EV", "EV"),
        ("https://insideevs.com/rss/articles/all/", "Top Stories - EV", "EV"),
        ("https://www.autonews.com/arc/outboundfeeds/sitemap-news/", "All", "PV & EV"),
        ("https://www.theguardian.com/business/automotive-industry/rss", "All", "Automotive"),
        ("https://www.automotivedive.com/feeds/news/", "All", "Automotive"),
        ("https://www.business-standard.com/rss/industry/auto-21701.rss", "All", "Automotive"),
        ("https://www.spglobal.com/content/spglobal/commodity-insights/us/en/rss/metals.xml", "Metal", "Commodity"),
        ("https://in.investing.com/rss/commodities_Metals.rss", "Metals", "Commodity"),
    ]
    
    # Model Paths
    MODEL_PATHS = {
        'risk_level': 'app/models/rf_risk_level_model (1).pkl',
        'risk_type': 'app/models/rf_risk_type_model.pkl',
        'tfidf': 'app/models/tfidf_vectorizer.pkl',
        'le_level': 'app/models/label_encoder_level.pkl',
        'le_type': 'app/models/label_encoder_type.pkl'
    }
    
    # Update Intervals (seconds)
    UPDATE_INTERVALS = {
        'news_collection': 1800,  # 30 minutes
        'dashboard_refresh': 30   # 30 seconds
    }


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}