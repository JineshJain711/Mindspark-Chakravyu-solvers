import joblib
import re
import random
from datetime import datetime
from app.services.database_manager import get_db_connection, save_risk_event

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
        
        return {
            'clean_text': clean_text,
            'risk_level': risk_level,
            'risk_type': risk_type,
            'severity_score': severity_score,
            'impacted_entity': impacted_entity,
            'is_analyzed': True,
            'analysis_timestamp': datetime.now()
        }
    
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

# Global instance
risk_predictor = None

def init_risk_predictor(app):
    global risk_predictor
    risk_predictor = RiskPredictor(app)