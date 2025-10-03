from app import create_app
import threading
import time
from app.services.news_collector import init_news_collector, news_collector
from app.services.risk_predictor import init_risk_predictor, risk_predictor
from app.config import DevelopmentConfig

def background_news_collector(app):
    """Background thread for automatic news collection"""
    with app.app_context():
        # Import and initialize services locally
        from app.services.news_collector import NewsCollector
        from app.services.risk_predictor import RiskPredictor
        
        local_news_collector = NewsCollector(app)
        local_risk_predictor = RiskPredictor(app)
        
        while True:
            try:
                # Collect news every 30 minutes
                if local_news_collector is not None:
                    local_news_collector.collect_and_store_news()
                else:
                    print("❌ News collector not initialized")
                
                # Analyze unanalyzed articles
                if local_risk_predictor is not None:
                    local_risk_predictor.analyze_unanalyzed_articles()
                else:
                    print("❌ Risk predictor not initialized")
                    
                print("✅ Background news collection completed")
            except Exception as e:
                print(f"❌ Background collection error: {e}")
            
            # Wait 30 minutes
            time.sleep(1800)  # 30 minutes

if __name__ == '__main__':
    app = create_app('development')
    
    # Start background news collection thread
    bg_thread = threading.Thread(target=background_news_collector, args=(app,), daemon=True)
    bg_thread.start()
    
    print("🚀 Starting Tata Motors Risk Monitor...")
    print("📊 Dashboard available at: http://localhost:5000")
    print("🔄 Background news collection started")
    
    app.run(debug=True, host='0.0.0.0', port=5000)