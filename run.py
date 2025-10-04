from app import create_app
import threading
import time
from datetime import datetime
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
        
        # Get update interval from config
        update_interval = app.config['UPDATE_INTERVALS']['news_collection']
        
        print(f"🔄 Background news collection started (every {update_interval} seconds)")
        
        while True:
            try:
                # Collect news
                if local_news_collector is not None:
                    collected_count = local_news_collector.collect_and_store_news()
                    print(f"📰 Collected {collected_count} new articles")
                else:
                    print("❌ News collector not initialized")
                
                # Analyze unanalyzed articles
                if local_risk_predictor is not None:
                    analyzed_count = local_risk_predictor.analyze_unanalyzed_articles()
                    print(f"🔍 Analyzed {analyzed_count} articles")
                else:
                    print("❌ Risk predictor not initialized")
                    
                print(f"✅ Background collection cycle completed at {datetime.now().strftime('%H:%M:%S')}")
            except Exception as e:
                print(f"❌ Background collection error: {e}")
            
            # Wait for configured interval
            time.sleep(update_interval)

if __name__ == '__main__':
    app = create_app('development')
    
    # Start background news collection thread
    bg_thread = threading.Thread(target=background_news_collector, args=(app,), daemon=True)
    bg_thread.start()
    
    print("🚀 Starting Tata Motors Risk Monitor...")
    print("📊 Dashboard available at: http://localhost:5000")
    print("🔄 Background news collection started")
    
    app.run(debug=True, host='0.0.0.0', port=5000)