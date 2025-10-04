from flask import Blueprint, render_template, jsonify, request, current_app
from app.services.database_manager import get_risk_events, get_risk_statistics
from app.services.news_collector import news_collector
from app.services.risk_predictor import risk_predictor
import json

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')

@dashboard_bp.route('/alerts')
def alerts():
    """Alerts page"""
    return render_template('alerts.html')


@dashboard_bp.route('/api/dashboard-data')
def dashboard_data():
    """API endpoint for dashboard data"""
    try:
        filters = {
            'risk_levels': request.args.getlist('risk_levels'),
            'risk_types': request.args.getlist('risk_types'),
            'time_range': request.args.get('time_range', '7d')
        }
        
        # Get risk events
        events = get_risk_events(current_app, filters)
        
        # Get statistics
        stats = get_risk_statistics(current_app)
        
        return jsonify({
            'events': events,
            'statistics': stats,
            'total_count': len(events)
        })
    except Exception as e:
        print(f"Error in dashboard_data: {e}")
        return jsonify({
            'error': str(e),
            'events': [],
            'statistics': {
                'total_events': 0,
                'high_risk_count': 0,
                'medium_risk_count': 0,
                'low_risk_count': 0,
                'supply_chain_count': 0,
                'strategic_count': 0
            },
            'total_count': 0
        }), 500

@dashboard_bp.route('/api/refresh-news')
def refresh_news():
    """Manually trigger news collection and analysis"""
    try:
        # Collect news
        collected_count = news_collector.collect_and_store_news()
        
        # Analyze news
        analyzed_count = risk_predictor.analyze_unanalyzed_articles()
        
        return jsonify({
            'success': True,
            'collected_count': collected_count,
            'analyzed_count': analyzed_count,
            'message': f'Collected {collected_count} articles and analyzed {analyzed_count} articles'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@dashboard_bp.route('/api/system-status')
def system_status():
    """Get real-time system status"""
    try:
        from app.services.database_manager import get_database_info
        from datetime import datetime
        
        db_info = get_database_info(current_app)
        
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'database': db_info,
            'update_intervals': current_app.config.get('UPDATE_INTERVALS', {}),
            'system_status': 'operational'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}',
            'system_status': 'error'
        }), 500

@dashboard_bp.route('/api/alerts')
def get_alerts():
    """Get active alerts"""
    try:
        from app.services.database_manager import get_active_alerts
        
        limit = request.args.get('limit', 50, type=int)
        alerts = get_active_alerts(current_app, limit)
        
        return jsonify({
            'success': True,
            'alerts': alerts,
            'count': len(alerts)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}',
            'alerts': [],
            'count': 0
        }), 500

@dashboard_bp.route('/api/alerts/<int:alert_id>/acknowledge', methods=['POST'])
def acknowledge_alert_endpoint(alert_id):
    """Acknowledge an alert"""
    try:
        from app.services.database_manager import acknowledge_alert
        
        data = request.get_json() or {}
        acknowledged_by = data.get('acknowledged_by', 'User')
        
        success = acknowledge_alert(current_app, alert_id, acknowledged_by)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Alert acknowledged successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Alert not found or already acknowledged'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@dashboard_bp.route('/api/alert-statistics')
def alert_statistics():
    """Get alert statistics"""
    try:
        from app.services.database_manager import get_alert_statistics
        
        stats = get_alert_statistics(current_app)
        
        return jsonify({
            'success': True,
            'statistics': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}',
            'statistics': {
                'active_alerts': 0,
                'recent_alerts_24h': 0,
                'severity_distribution': {}
            }
        }), 500
