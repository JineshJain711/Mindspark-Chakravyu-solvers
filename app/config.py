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
        'news_collection': 300,   # 5 minutes for live updates
        'dashboard_refresh': 1    # 1 second for real-time dashboard
    }
    
    # Alert Configuration
    ALERT_THRESHOLDS = {
        'high_risk_severity': 75,      # Alert when severity >= 75
        'critical_keywords': [         # Keywords that trigger immediate alerts
            'shutdown', 'recall', 'crisis', 'emergency', 'critical', 
            'severe', 'major disruption', 'supply shortage', 'strike'
        ],
        'entity_impact_threshold': 3,   # Alert when same entity has 3+ risks in 24h
        'risk_spike_threshold': 5,      # Alert when 5+ high risks in 1 hour
        'notification_cooldown': 300    # 5 minutes between similar alerts
    }
    
    # Alert Types
    ALERT_TYPES = {
        'HIGH_SEVERITY': 'High Severity Risk Detected',
        'CRITICAL_KEYWORD': 'Critical Keyword Alert',
        'ENTITY_IMPACT': 'Multiple Risks for Same Entity',
        'RISK_SPIKE': 'Risk Spike Detected',
        'SYSTEM_ERROR': 'System Error Alert'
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