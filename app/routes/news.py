from flask import Blueprint, jsonify, request
from app.services.news_collector import news_collector
from app.services.risk_predictor import risk_predictor

news_bp = Blueprint('news', __name__)

@news_bp.route('/collect', methods=['POST'])
def collect_news():
    """Manually collect news from RSS feeds"""
    try:
        count = news_collector.collect_and_store_news()
        return jsonify({
            'success': True,
            'message': f'Collected {count} new articles',
            'count': count
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@news_bp.route('/analyze', methods=['POST'])
def analyze_news():
    """Manually analyze unanalyzed news"""
    try:
        count = risk_predictor.analyze_unanalyzed_articles()
        return jsonify({
            'success': True,
            'message': f'Analyzed {count} articles',
            'count': count
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@news_bp.route('/latest')
def get_latest_news():
    """Get latest news articles"""
    from app.services.database_manager import get_risk_events
    
    limit = int(request.args.get('limit', 20))
    events = get_risk_events(news_bp.app, limit=limit)
    
    return jsonify({
        'success': True,
        'data': events,
        'count': len(events)
    })