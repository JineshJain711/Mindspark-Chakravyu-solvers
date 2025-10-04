import joblib
import re
import random
from datetime import datetime, timedelta
from app.services.database_manager import get_db_connection, save_risk_event, save_alert

class RiskPredictor:
    def __init__(self, app):
        self.app = app
        self.models_loaded = False
        self.load_models()
    
    def load_models(self):
        """Load trained ML models"""
        try:
            import warnings
            warnings.filterwarnings('ignore', category=UserWarning)
            
            self.rf_level = joblib.load(self.app.config['MODEL_PATHS']['risk_level'])
            self.rf_type = joblib.load(self.app.config['MODEL_PATHS']['risk_type'])
            self.tfidf = joblib.load(self.app.config['MODEL_PATHS']['tfidf'])
            self.le_level = joblib.load(self.app.config['MODEL_PATHS']['le_level'])
            self.le_type = joblib.load(self.app.config['MODEL_PATHS']['le_type'])
            self.models_loaded = True
            print("✅ ML Models loaded successfully!")
        except Exception as e:
            print(f"❌ Error loading models: {e}")
            print("🔄 Using fallback keyword-based analysis instead")
            self.models_loaded = False
            # Initialize fallback attributes
            self.rf_level = None
            self.rf_type = None
            self.tfidf = None
            self.le_level = None
            self.le_type = None
    
    def clean_text(self, text):
        """Clean text for analysis"""
        text = str(text).lower()
        text = re.sub(r"http\S+|www\S+|https\S+", "", text)
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
    
    def predict_risk_level(self, text):
        """Predict risk level"""
        if not self.models_loaded:
            return self.fallback_risk_level(text)
        
        try:
            clean_text = self.clean_text(text)
            vectorized = self.tfidf.transform([clean_text])
            prediction = self.rf_level.predict(vectorized)[0]
            return self.le_level.inverse_transform([prediction])[0]
        except:
            return self.fallback_risk_level(text)
    
    def predict_risk_type(self, text):
        """Predict risk type"""
        if not self.models_loaded:
            return self.fallback_risk_type(text)
        
        try:
            clean_text = self.clean_text(text)
            vectorized = self.tfidf.transform([clean_text])
            prediction = self.rf_type.predict(vectorized)[0]
            return self.le_type.inverse_transform([prediction])[0]
        except:
            return self.fallback_risk_type(text)
    
    def fallback_risk_level(self, text):
        """Fallback keyword-based risk level prediction"""
        text_lower = text.lower()
        high_keywords = ["shortage", "strike", "delay", "recall", "shutdown", "disruption", "fine", "crash"]
        medium_keywords = ["fluctuation", "policy", "review", "discussion", "increase", "change"]
        
        if any(k in text_lower for k in high_keywords):
            return "High"
        elif any(k in text_lower for k in medium_keywords):
            return "Medium"
        else:
            return "Low"
    
    def fallback_risk_type(self, text):
        """Fallback keyword-based risk type prediction"""
        text_lower = text.lower()
        supply_chain_keywords = ["supplier", "delivery", "logistics", "port", "material", "chip", "lithium", "battery"]
        strategic_keywords = ["policy", "regulation", "ev", "competition", "sustainability", "government", "tax"]
        
        if any(k in text_lower for k in supply_chain_keywords):
            return "Supply Chain"
        elif any(k in text_lower for k in strategic_keywords):
            return "Strategic"
        else:
            return random.choice(["Supply Chain", "Strategic"])
    
    def calculate_severity_score(self, text, risk_level, risk_type):
        """Calculate risk severity score"""
        base_scores = {'Low': 25, 'Medium': 50, 'High': 75}
        score = base_scores.get(risk_level, 50)
        
        # Adjust based on keywords
        text_lower = text.lower()
        severity_boosters = ["critical", "urgent", "emergency", "crisis", "severe", "major"]
        for booster in severity_boosters:
            if booster in text_lower:
                score += 15
                break
        
        return min(100, max(1, score))
    
    def identify_impacted_entity(self, text):
        """Identify impacted supply chain entity"""
        entities = {
            'Lithium Supply': ['lithium', 'battery mineral', 'raw material'],
            'Battery Production': ['battery', 'cell production', 'energy storage'],
            'Semiconductor': ['chip', 'semiconductor', 'microprocessor'],
            'Logistics': ['shipping', 'logistics', 'delivery', 'port', 'transport'],
            'Raw Materials': ['steel', 'aluminum', 'copper', 'rubber', 'plastic'],
            'Manufacturing': ['production', 'factory', 'assembly', 'plant'],
            'Policy': ['regulation', 'policy', 'government', 'tax', 'subsidy'],
            'Market Demand': ['demand', 'sales', 'market', 'consumption'],
            'General Operations': ['operations', 'business', 'company']
        }
        
        text_lower = text.lower()
        for entity, keywords in entities.items():
            if any(keyword in text_lower for keyword in keywords):
                return entity
        
        return "General Operations"
    
    def analyze_article(self, article_data):
        """Complete risk analysis for an article"""
        full_text = f"{article_data['title']} {article_data.get('summary', '')}"
        
        risk_level = self.predict_risk_level(full_text)
        risk_type = self.predict_risk_type(full_text)
        severity_score = self.calculate_severity_score(full_text, risk_level, risk_type)
        impacted_entity = self.identify_impacted_entity(full_text)
        clean_text = self.clean_text(full_text)
        
        analysis_result = {
            'clean_text': clean_text,
            'risk_level': risk_level,
            'risk_type': risk_type,
            'severity_score': severity_score,
            'impacted_entity': impacted_entity,
            'is_analyzed': True,
            'analysis_timestamp': datetime.now()
        }
        
        # Check for alerts after analysis
        self.check_and_create_alerts(article_data, analysis_result)
        
        return analysis_result
    
    def analyze_unanalyzed_articles(self):
        """Analyze all unanalyzed articles"""
        with self.app.app_context():
            conn = get_db_connection(self.app)
            unanalyzed = conn.execute(
                "SELECT * FROM risk_events WHERE is_analyzed = FALSE"
            ).fetchall()
            conn.close()
            
            analyzed_count = 0
            for article in unanalyzed:
                article_dict = dict(article)
                analysis = self.analyze_article(article_dict)
                
                # Update article with analysis results
                article_dict.update(analysis)
                save_risk_event(self.app, article_dict)
                analyzed_count += 1
            
            print(f"✅ Analyzed {analyzed_count} articles")
            return analyzed_count
    
    def check_and_create_alerts(self, article_data, analysis_result):
        """Check if analysis results warrant creating alerts"""
        try:
            alerts_to_create = []
            
            # Get alert thresholds from config
            thresholds = self.app.config.get('ALERT_THRESHOLDS', {})
            alert_types = self.app.config.get('ALERT_TYPES', {})
            
            # 1. High Severity Alert
            if analysis_result['severity_score'] >= thresholds.get('high_risk_severity', 75):
                alerts_to_create.append({
                    'alert_type': 'HIGH_SEVERITY',
                    'title': alert_types.get('HIGH_SEVERITY', 'High Severity Risk Detected'),
                    'message': f"High severity risk detected: {article_data['title']} (Score: {analysis_result['severity_score']})",
                    'severity': 'high',
                    'risk_event_id': article_data['id'],
                    'entity_affected': analysis_result['impacted_entity'],
                    'metadata': {
                        'severity_score': analysis_result['severity_score'],
                        'risk_level': analysis_result['risk_level'],
                        'risk_type': analysis_result['risk_type']
                    }
                })
            
            # 2. Critical Keyword Alert
            full_text = f"{article_data['title']} {article_data.get('summary', '')}".lower()
            critical_keywords = thresholds.get('critical_keywords', [])
            found_keywords = [kw for kw in critical_keywords if kw in full_text]
            
            if found_keywords:
                alerts_to_create.append({
                    'alert_type': 'CRITICAL_KEYWORD',
                    'title': alert_types.get('CRITICAL_KEYWORD', 'Critical Keyword Alert'),
                    'message': f"Critical keywords detected: {', '.join(found_keywords)} in {article_data['title']}",
                    'severity': 'critical',
                    'risk_event_id': article_data['id'],
                    'entity_affected': analysis_result['impacted_entity'],
                    'metadata': {
                        'keywords_found': found_keywords,
                        'severity_score': analysis_result['severity_score']
                    }
                })
            
            # 3. Entity Impact Alert (multiple risks for same entity in 24h)
            if self.check_entity_impact_threshold(analysis_result['impacted_entity']):
                alerts_to_create.append({
                    'alert_type': 'ENTITY_IMPACT',
                    'title': alert_types.get('ENTITY_IMPACT', 'Multiple Risks for Same Entity'),
                    'message': f"Multiple high-risk events detected for {analysis_result['impacted_entity']} in the last 24 hours",
                    'severity': 'high',
                    'risk_event_id': article_data['id'],
                    'entity_affected': analysis_result['impacted_entity'],
                    'metadata': {
                        'entity': analysis_result['impacted_entity'],
                        'time_window': '24h'
                    }
                })
            
            # 4. Risk Spike Alert (multiple high risks in short time)
            if self.check_risk_spike():
                alerts_to_create.append({
                    'alert_type': 'RISK_SPIKE',
                    'title': alert_types.get('RISK_SPIKE', 'Risk Spike Detected'),
                    'message': f"Unusual spike in high-risk events detected in the last hour",
                    'severity': 'critical',
                    'risk_event_id': article_data['id'],
                    'entity_affected': 'System-wide',
                    'metadata': {
                        'time_window': '1h',
                        'trigger_event': article_data['title']
                    }
                })
            
            # Save alerts to database
            for alert_data in alerts_to_create:
                if not self.is_duplicate_alert(alert_data):
                    save_alert(self.app, alert_data)
                    print(f"🚨 Alert created: {alert_data['title']}")
                    
        except Exception as e:
            print(f"❌ Error creating alerts: {e}")
    
    def check_entity_impact_threshold(self, entity):
        """Check if entity has exceeded impact threshold in last 24h"""
        try:
            with self.app.app_context():
                conn = get_db_connection(self.app)
                
                # Count high-risk events for this entity in last 24 hours
                if self.app.config.get('DATABASE_TYPE') == 'mysql':
                    query = '''
                        SELECT COUNT(*) as count FROM risk_events 
                        WHERE impacted_entity = %s 
                        AND risk_level = 'High' 
                        AND created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                    '''
                    result = conn.execute(query, (entity,)).fetchone()
                else:
                    query = '''
                        SELECT COUNT(*) as count FROM risk_events 
                        WHERE impacted_entity = ? 
                        AND risk_level = 'High' 
                        AND datetime(created_at) >= datetime('now', '-24 hours')
                    '''
                    result = conn.execute(query, (entity,)).fetchone()
                
                conn.close()
                count = result[0] if result else 0
                threshold = self.app.config.get('ALERT_THRESHOLDS', {}).get('entity_impact_threshold', 3)
                
                return count >= threshold
                
        except Exception as e:
            print(f"Error checking entity impact: {e}")
            return False
    
    def check_risk_spike(self):
        """Check if there's a spike in high-risk events in the last hour"""
        try:
            with self.app.app_context():
                conn = get_db_connection(self.app)
                
                # Count high-risk events in last hour
                if self.app.config.get('DATABASE_TYPE') == 'mysql':
                    query = '''
                        SELECT COUNT(*) as count FROM risk_events 
                        WHERE risk_level = 'High' 
                        AND created_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
                    '''
                    result = conn.execute(query).fetchone()
                else:
                    query = '''
                        SELECT COUNT(*) as count FROM risk_events 
                        WHERE risk_level = 'High' 
                        AND datetime(created_at) >= datetime('now', '-1 hour')
                    '''
                    result = conn.execute(query).fetchone()
                
                conn.close()
                count = result[0] if result else 0
                threshold = self.app.config.get('ALERT_THRESHOLDS', {}).get('risk_spike_threshold', 5)
                
                return count >= threshold
                
        except Exception as e:
            print(f"Error checking risk spike: {e}")
            return False
    
    def is_duplicate_alert(self, alert_data):
        """Check if similar alert was created recently (cooldown period)"""
        try:
            with self.app.app_context():
                conn = get_db_connection(self.app)
                cooldown = self.app.config.get('ALERT_THRESHOLDS', {}).get('notification_cooldown', 300)
                
                # Check for similar alerts in cooldown period
                if self.app.config.get('DATABASE_TYPE') == 'mysql':
                    query = '''
                        SELECT COUNT(*) as count FROM alerts 
                        WHERE alert_type = %s 
                        AND entity_affected = %s 
                        AND created_at >= DATE_SUB(NOW(), INTERVAL %s SECOND)
                    '''
                    result = conn.execute(query, (
                        alert_data['alert_type'], 
                        alert_data['entity_affected'], 
                        cooldown
                    )).fetchone()
                else:
                    query = '''
                        SELECT COUNT(*) as count FROM alerts 
                        WHERE alert_type = ? 
                        AND entity_affected = ? 
                        AND datetime(created_at) >= datetime('now', '-{} seconds')
                    '''.format(cooldown)
                    result = conn.execute(query, (
                        alert_data['alert_type'], 
                        alert_data['entity_affected']
                    )).fetchone()
                
                conn.close()
                count = result[0] if result else 0
                
                return count > 0
                
        except Exception as e:
            print(f"Error checking duplicate alert: {e}")
            return False

# Global instance
risk_predictor = None

def init_risk_predictor(app):
    global risk_predictor
    risk_predictor = RiskPredictor(app)