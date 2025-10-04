import sqlite3
import mysql.connector
from mysql.connector import Error
import json
from datetime import datetime
import hashlib
import os

def get_db_connection(app):
    """Get database connection based on configuration"""
    db_type = app.config.get('DATABASE_TYPE', 'sqlite')
    
    if db_type == 'mysql':
        return get_mysql_connection(app)
    else:
        return get_sqlite_connection(app)

def get_sqlite_connection(app):
    """Get SQLite database connection"""
    # Ensure instance directory exists
    os.makedirs(os.path.dirname(app.config['SQLITE_DATABASE_PATH']), exist_ok=True)
    
    conn = sqlite3.connect(app.config['SQLITE_DATABASE_PATH'])
    conn.row_factory = sqlite3.Row
    return conn

def get_mysql_connection(app):
    """Get MySQL database connection"""
    try:
        conn = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DATABASE'],
            port=app.config['MYSQL_PORT'],
            autocommit=True
        )
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        raise

def init_db(app):
    """Initialize database tables"""
    conn = get_db_connection(app)
    cursor = conn.cursor()
    
    # Risk events table
    if app.config.get('DATABASE_TYPE') == 'mysql':
        # MySQL table creation
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_events (
                id VARCHAR(255) PRIMARY KEY,
                title TEXT NOT NULL,
                summary TEXT,
                published TEXT,
                link TEXT,
                rss_source TEXT,
                category VARCHAR(255),
                broad_class VARCHAR(255),
                clean_text TEXT,
                risk_level VARCHAR(50),
                risk_type VARCHAR(50),
                severity_score INT,
                impacted_entity VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_analyzed BOOLEAN DEFAULT FALSE,
                analysis_timestamp TIMESTAMP NULL,
                INDEX idx_risk_level (risk_level),
                INDEX idx_risk_type (risk_type),
                INDEX idx_created_at (created_at),
                INDEX idx_impacted_entity (impacted_entity)
            )
        ''')
        
        # Risk statistics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_statistics (
                id INT AUTO_INCREMENT PRIMARY KEY,
                date DATE,
                total_risks INT,
                high_risks INT,
                medium_risks INT,
                low_risks INT,
                avg_severity FLOAT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_date (date)
            )
        ''')
    else:
        # SQLite table creation
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_events (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                summary TEXT,
                published TEXT,
                link TEXT,
                rss_source TEXT,
                category TEXT,
                broad_class TEXT,
                clean_text TEXT,
                risk_level TEXT,
                risk_type TEXT,
                severity_score INTEGER,
                impacted_entity TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_analyzed BOOLEAN DEFAULT FALSE,
                analysis_timestamp TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE,
                total_risks INTEGER,
                high_risks INTEGER,
                medium_risks INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
    
    # Alerts table
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                alert_type VARCHAR(50) NOT NULL,
                title VARCHAR(255) NOT NULL,
                message TEXT NOT NULL,
                severity VARCHAR(20) DEFAULT 'medium',
                risk_event_id VARCHAR(255),
                entity_affected VARCHAR(255),
                is_acknowledged BOOLEAN DEFAULT FALSE,
                acknowledged_by VARCHAR(100),
                acknowledged_at TIMESTAMP NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NULL,
                metadata JSON,
                INDEX idx_alert_type (alert_type),
                INDEX idx_severity (severity),
                INDEX idx_created_at (created_at),
                INDEX idx_acknowledged (is_acknowledged)
            )
        ''')
    else:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT DEFAULT 'medium',
                risk_event_id TEXT,
                entity_affected TEXT,
                is_acknowledged BOOLEAN DEFAULT FALSE,
                acknowledged_by TEXT,
                acknowledged_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                metadata TEXT
            )
        ''')
    
    # Create indexes for better performance
    if app.config.get('DATABASE_TYPE') == 'sqlite':
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_risk_level ON risk_events(risk_level)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_risk_type ON risk_events(risk_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON risk_events(created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_impacted_entity ON risk_events(impacted_entity)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alert_type ON alerts(alert_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alert_severity ON alerts(severity)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_alert_created ON alerts(created_at)')
    
    conn.commit()
    
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor.close()
    
    conn.close()
    print("✅ Database initialized successfully!")

def save_risk_event(app, event_data):
    """Save risk event to database"""
    conn = get_db_connection(app)
    cursor = conn.cursor()
    
    try:
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                INSERT INTO risk_events 
                (id, title, summary, published, link, rss_source, category, broad_class,
                 clean_text, risk_level, risk_type, severity_score, impacted_entity, 
                 is_analyzed, analysis_timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                title = VALUES(title),
                summary = VALUES(summary),
                clean_text = VALUES(clean_text),
                risk_level = VALUES(risk_level),
                risk_type = VALUES(risk_type),
                severity_score = VALUES(severity_score),
                impacted_entity = VALUES(impacted_entity),
                is_analyzed = VALUES(is_analyzed),
                analysis_timestamp = VALUES(analysis_timestamp)
            ''', (
                event_data['id'],
                event_data['title'],
                event_data.get('summary', ''),
                event_data.get('published', ''),
                event_data.get('link', ''),
                event_data.get('rss_source', ''),
                event_data.get('category', ''),
                event_data.get('broad_class', ''),
                event_data.get('clean_text', ''),
                event_data.get('risk_level', ''),
                event_data.get('risk_type', ''),
                event_data.get('severity_score', 0),
                event_data.get('impacted_entity', ''),
                event_data.get('is_analyzed', False),
                event_data.get('analysis_timestamp', datetime.now())
            ))
        else:
            cursor.execute('''
                INSERT OR REPLACE INTO risk_events 
                (id, title, summary, published, link, rss_source, category, broad_class,
                 clean_text, risk_level, risk_type, severity_score, impacted_entity, 
                 is_analyzed, analysis_timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                event_data['id'],
                event_data['title'],
                event_data.get('summary', ''),
                event_data.get('published', ''),
                event_data.get('link', ''),
                event_data.get('rss_source', ''),
                event_data.get('category', ''),
                event_data.get('broad_class', ''),
                event_data.get('clean_text', ''),
                event_data.get('risk_level', ''),
                event_data.get('risk_type', ''),
                event_data.get('severity_score', 0),
                event_data.get('impacted_entity', ''),
                event_data.get('is_analyzed', False),
                event_data.get('analysis_timestamp', datetime.now())
            ))
        
        conn.commit()
        
    except Exception as e:
        print(f"Error saving risk event: {e}")
        conn.rollback()
        raise
    finally:
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.close()
        conn.close()

def get_risk_events(app, filters=None, limit=1000):
    """Get risk events with optional filters"""
    conn = get_db_connection(app)
    
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor = conn.cursor(dictionary=True)
    else:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
    
    try:
        query = "SELECT * FROM risk_events WHERE 1=1"
        params = []
        
        if filters:
            if filters.get('risk_levels'):
                placeholders = ','.join(['%s' if app.config.get('DATABASE_TYPE') == 'mysql' else '?'] * len(filters['risk_levels']))
                query += f" AND risk_level IN ({placeholders})"
                params.extend(filters['risk_levels'])
            
            if filters.get('risk_types'):
                placeholders = ','.join(['%s' if app.config.get('DATABASE_TYPE') == 'mysql' else '?'] * len(filters['risk_types']))
                query += f" AND risk_type IN ({placeholders})"
                params.extend(filters['risk_types'])
            
            if filters.get('time_range'):
                if filters['time_range'] == '24h':
                    if app.config.get('DATABASE_TYPE') == 'mysql':
                        query += " AND created_at >= DATE_SUB(NOW(), INTERVAL 1 DAY)"
                    else:
                        query += " AND datetime(created_at) >= datetime('now', '-1 day')"
                elif filters['time_range'] == '7d':
                    if app.config.get('DATABASE_TYPE') == 'mysql':
                        query += " AND created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)"
                    else:
                        query += " AND datetime(created_at) >= datetime('now', '-7 days')"
                elif filters['time_range'] == '30d':
                    if app.config.get('DATABASE_TYPE') == 'mysql':
                        query += " AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)"
                    else:
                        query += " AND datetime(created_at) >= datetime('now', '-30 days')"
        
        query += " ORDER BY created_at DESC LIMIT %s" if app.config.get('DATABASE_TYPE') == 'mysql' else " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        
        if app.config.get('DATABASE_TYPE') == 'mysql':
            events = cursor.fetchall()
        else:
            events = cursor.fetchall()
            events = [dict(event) for event in events]
        
        return events
        
    except Exception as e:
        print(f"Error fetching risk events: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def get_risk_statistics(app):
    """Get risk statistics for dashboard"""
    conn = get_db_connection(app)
    
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor = conn.cursor(dictionary=True)
    else:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
    
    try:
        # Current statistics - get all records for now
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_risks,
                    SUM(CASE WHEN risk_level = 'High' THEN 1 ELSE 0 END) as high_risks,
                    SUM(CASE WHEN risk_level = 'Medium' THEN 1 ELSE 0 END) as medium_risks,
                    SUM(CASE WHEN risk_level = 'Low' THEN 1 ELSE 0 END) as low_risks,
                    AVG(severity_score) as avg_severity
                FROM risk_events 
                WHERE is_analyzed = 1
            ''')
        else:
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_risks,
                    SUM(CASE WHEN risk_level = 'High' THEN 1 ELSE 0 END) as high_risks,
                    SUM(CASE WHEN risk_level = 'Medium' THEN 1 ELSE 0 END) as medium_risks,
                    SUM(CASE WHEN risk_level = 'Low' THEN 1 ELSE 0 END) as low_risks,
                    AVG(severity_score) as avg_severity
                FROM risk_events 
                WHERE is_analyzed = 1
            ''')
        
        stats = cursor.fetchone()
        
        # Risk distribution by type
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                SELECT risk_type, COUNT(*) as count 
                FROM risk_events 
                WHERE is_analyzed = 1 AND risk_type IS NOT NULL AND risk_type != ''
                GROUP BY risk_type
            ''')
        else:
            cursor.execute('''
                SELECT risk_type, COUNT(*) as count 
                FROM risk_events 
                WHERE is_analyzed = 1 AND risk_type IS NOT NULL AND risk_type != ''
                GROUP BY risk_type
            ''')
        
        type_dist = cursor.fetchall()
        
        # Entity impact distribution
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                SELECT impacted_entity, COUNT(*) as count 
                FROM risk_events 
                WHERE is_analyzed = 1 AND impacted_entity IS NOT NULL AND impacted_entity != ''
                GROUP BY impacted_entity 
                ORDER BY count DESC 
                LIMIT 10
            ''')
        else:
            cursor.execute('''
                SELECT impacted_entity, COUNT(*) as count 
                FROM risk_events 
                WHERE is_analyzed = 1 AND impacted_entity IS NOT NULL AND impacted_entity != ''
                GROUP BY impacted_entity 
                ORDER BY count DESC 
                LIMIT 10
            ''')
        
        entity_dist = cursor.fetchall()
        
        # Convert to dictionaries
        if app.config.get('DATABASE_TYPE') == 'mysql':
            stats = dict(stats) if stats else {}
            type_dist = [dict(row) for row in type_dist]
            entity_dist = [dict(row) for row in entity_dist]
        else:
            stats = dict(stats) if stats else {}
            type_dist = [dict(row) for row in type_dist]
            entity_dist = [dict(row) for row in entity_dist]
        
        # Calculate type distribution counts
        supply_chain_count = 0
        strategic_count = 0
        for row in type_dist:
            if row['risk_type'] == 'Supply Chain':
                supply_chain_count = row['count']
            elif row['risk_type'] == 'Strategic':
                strategic_count = row['count']
        
        return {
            'total_events': stats.get('total_risks', 0) or 0,
            'high_risk_count': stats.get('high_risks', 0) or 0,
            'medium_risk_count': stats.get('medium_risks', 0) or 0,
            'low_risk_count': stats.get('low_risks', 0) or 0,
            'supply_chain_count': supply_chain_count,
            'strategic_count': strategic_count,
            'avg_severity': round(stats.get('avg_severity', 0) or 0, 1),
            'type_distribution': {row['risk_type']: row['count'] for row in type_dist},
            'entity_distribution': {row['impacted_entity']: row['count'] for row in entity_dist}
        }
        
    except Exception as e:
        print(f"Error fetching statistics: {e}")
        return {
            'total_events': 0,
            'high_risk_count': 0,
            'medium_risk_count': 0,
            'low_risk_count': 0,
            'supply_chain_count': 0,
            'strategic_count': 0,
            'avg_severity': 0,
            'type_distribution': {},
            'entity_distribution': {}
        }
    finally:
        cursor.close()
        conn.close()

def get_database_info(app):
    """Get database information and statistics"""
    conn = get_db_connection(app)
    
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor = conn.cursor(dictionary=True)
    else:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
    
    try:
        # Total records
        cursor.execute("SELECT COUNT(*) as total FROM risk_events")
        total_records = cursor.fetchone()[0] if app.config.get('DATABASE_TYPE') == 'sqlite' else cursor.fetchone()['total']
        
        # Analyzed records
        cursor.execute("SELECT COUNT(*) as analyzed FROM risk_events WHERE is_analyzed = 1")
        analyzed_records = cursor.fetchone()[0] if app.config.get('DATABASE_TYPE') == 'sqlite' else cursor.fetchone()['analyzed']
        
        # Latest record
        cursor.execute("SELECT MAX(created_at) as latest FROM risk_events")
        latest_record = cursor.fetchone()[0] if app.config.get('DATABASE_TYPE') == 'sqlite' else cursor.fetchone()['latest']
        
        return {
            'database_type': app.config.get('DATABASE_TYPE', 'sqlite'),
            'total_records': total_records,
            'analyzed_records': analyzed_records,
            'latest_record': latest_record,
            'pending_analysis': total_records - analyzed_records
        }
        
    except Exception as e:
        print(f"Error getting database info: {e}")
        return {}
    finally:
        cursor.close()
        conn.close()

def save_alert(app, alert_data):
    """Save alert to database"""
    conn = get_db_connection(app)
    cursor = conn.cursor()
    
    try:
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                INSERT INTO alerts 
                (alert_type, title, message, severity, risk_event_id, entity_affected, 
                 expires_at, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                alert_data['alert_type'],
                alert_data['title'],
                alert_data['message'],
                alert_data.get('severity', 'medium'),
                alert_data.get('risk_event_id'),
                alert_data.get('entity_affected'),
                alert_data.get('expires_at'),
                json.dumps(alert_data.get('metadata', {}))
            ))
        else:
            cursor.execute('''
                INSERT INTO alerts 
                (alert_type, title, message, severity, risk_event_id, entity_affected, 
                 expires_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                alert_data['alert_type'],
                alert_data['title'],
                alert_data['message'],
                alert_data.get('severity', 'medium'),
                alert_data.get('risk_event_id'),
                alert_data.get('entity_affected'),
                alert_data.get('expires_at'),
                json.dumps(alert_data.get('metadata', {}))
            ))
        
        conn.commit()
        return cursor.lastrowid
        
    except Exception as e:
        print(f"Error saving alert: {e}")
        conn.rollback()
        raise
    finally:
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.close()
        conn.close()

def get_active_alerts(app, limit=50):
    """Get active (unacknowledged) alerts"""
    conn = get_db_connection(app)
    
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor = conn.cursor(dictionary=True)
    else:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
    
    try:
        query = '''
            SELECT * FROM alerts 
            WHERE is_acknowledged = FALSE 
            AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
            ORDER BY created_at DESC 
        '''
        
        if app.config.get('DATABASE_TYPE') == 'mysql':
            query += 'LIMIT %s'
            cursor.execute(query, (limit,))
        else:
            query += 'LIMIT ?'
            cursor.execute(query, (limit,))
        
        alerts = cursor.fetchall()
        
        if app.config.get('DATABASE_TYPE') != 'mysql':
            alerts = [dict(alert) for alert in alerts]
        
        # Parse metadata JSON
        for alert in alerts:
            if alert.get('metadata'):
                try:
                    alert['metadata'] = json.loads(alert['metadata'])
                except:
                    alert['metadata'] = {}
        
        return alerts
        
    except Exception as e:
        print(f"Error fetching alerts: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def acknowledge_alert(app, alert_id, acknowledged_by=None):
    """Acknowledge an alert"""
    conn = get_db_connection(app)
    cursor = conn.cursor()
    
    try:
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                UPDATE alerts 
                SET is_acknowledged = TRUE, acknowledged_by = %s, acknowledged_at = CURRENT_TIMESTAMP
                WHERE id = %s
            ''', (acknowledged_by, alert_id))
        else:
            cursor.execute('''
                UPDATE alerts 
                SET is_acknowledged = TRUE, acknowledged_by = ?, acknowledged_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (acknowledged_by, alert_id))
        
        conn.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        print(f"Error acknowledging alert: {e}")
        conn.rollback()
        return False
    finally:
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.close()
        conn.close()

def get_alert_statistics(app):
    """Get alert statistics"""
    conn = get_db_connection(app)
    
    if app.config.get('DATABASE_TYPE') == 'mysql':
        cursor = conn.cursor(dictionary=True)
    else:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
    
    try:
        # Active alerts count
        cursor.execute('''
            SELECT COUNT(*) as active_count FROM alerts 
            WHERE is_acknowledged = FALSE 
            AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
        ''')
        active_count = cursor.fetchone()
        
        # Alerts by severity
        cursor.execute('''
            SELECT severity, COUNT(*) as count FROM alerts 
            WHERE is_acknowledged = FALSE 
            AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
            GROUP BY severity
        ''')
        severity_counts = cursor.fetchall()
        
        # Recent alerts (last 24 hours)
        if app.config.get('DATABASE_TYPE') == 'mysql':
            cursor.execute('''
                SELECT COUNT(*) as recent_count FROM alerts 
                WHERE created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
            ''')
        else:
            cursor.execute('''
                SELECT COUNT(*) as recent_count FROM alerts 
                WHERE datetime(created_at) >= datetime('now', '-24 hours')
            ''')
        recent_count = cursor.fetchone()
        
        # Convert to dictionaries
        if app.config.get('DATABASE_TYPE') != 'mysql':
            active_count = dict(active_count) if active_count else {'active_count': 0}
            severity_counts = [dict(row) for row in severity_counts]
            recent_count = dict(recent_count) if recent_count else {'recent_count': 0}
        
        return {
            'active_alerts': active_count.get('active_count', 0) or 0,
            'recent_alerts_24h': recent_count.get('recent_count', 0) or 0,
            'severity_distribution': {row['severity']: row['count'] for row in severity_counts}
        }
        
    except Exception as e:
        print(f"Error fetching alert statistics: {e}")
        return {
            'active_alerts': 0,
            'recent_alerts_24h': 0,
            'severity_distribution': {}
        }
    finally:
        cursor.close()
        conn.close()