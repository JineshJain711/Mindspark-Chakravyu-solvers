from flask import Blueprint, jsonify, request
from app.services.database_manager import get_risk_events, get_risk_statistics

api_bp = Blueprint('api', __name__)

@api_bp.route('/risks')
def get_risks():
    """Get risk events with filtering"""
    filters = {
        'risk_levels': request.args.getlist('risk_level'),
        'risk_types': request.args.getlist('risk_type'),
        'time_range': request.args.get('time_range', '7d')
    }
    
    limit = int(request.args.get('limit', 100))
    events = get_risk_events(api_bp.app, filters, limit)
    
    return jsonify({
        'success': True,
        'data': events,
        'count': len(events)
    })

@api_bp.route('/statistics')
def get_statistics():
    """Get risk statistics"""
    stats = get_risk_statistics(api_bp.app)
    
    return jsonify({
        'success': True,
        'data': stats
    })

@api_bp.route('/high-risk-alerts')
def get_high_risk_alerts():
    """Get high risk alerts"""
    filters = {
        'risk_levels': ['High'],
        'time_range': '7d'
    }
    
    alerts = get_risk_events(api_bp.app, filters, 50)
    
    return jsonify({
        'success': True,
        'data': alerts,
        'count': len(alerts)
    })

@api_bp.route('/risk-distribution')
def risk_distribution():
    """Get risk distribution data for charts"""
    stats = get_risk_statistics(api_bp.app)
    
    # Risk level distribution
    level_distribution = {
        'High': stats['high_risks'],
        'Medium': stats['medium_risks'],
        'Low': stats['low_risks']
    }
    
    return jsonify({
        'success': True,
        'level_distribution': level_distribution,
        'type_distribution': stats['type_distribution'],
        'entity_distribution': stats['entity_distribution']
    })