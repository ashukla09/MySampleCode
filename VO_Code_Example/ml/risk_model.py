"""
Risk Scoring Model: ML model for risk prioritization
"""
import logging
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, r2_score
from typing import Dict, List, Optional
import os

logger = logging.getLogger(__name__)


class RiskScoringModel:
    """
    Gradient Boosted Trees model for risk scoring (0-100)
    
    Features:
    - CVSS base score
    - Exploitability
    - Internet exposure
    - Asset criticality
    - Environment (Prod/Non-prod)
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        self.scaler = StandardScaler()
        self.model_path = model_path or "models/risk_model.joblib"
        self.is_trained = False
        
        # Load model if exists
        if model_path and os.path.exists(model_path):
            self.load(model_path)
    
    def prepare_features(self, data: pd.DataFrame) -> np.ndarray:
        """
        Prepare features for training/prediction
        
        Args:
            data: DataFrame with vulnerability records
            
        Returns:
            Feature matrix
        """
        features = []
        
        # CVSS base score (normalize to 0-1)
        cvss_score = data['cvss_base_score'].fillna(0) / 10.0
        
        # Exploitability (encode: high=1.0, medium=0.5, low=0.25, none=0.0)
        exploitability_map = {
            'high': 1.0, 'medium': 0.5, 'low': 0.25, 'none': 0.0,
            'critical': 1.0, 'moderate': 0.5
        }
        exploitability = data['exploitability'].fillna('none').str.lower().map(
            lambda x: exploitability_map.get(x, 0.0)
        )
        
        # Internet facing (binary)
        internet_facing = data['internet_facing'].fillna(False).astype(float)
        
        # Asset criticality (encode: critical=1.0, high=0.75, medium=0.5, low=0.25)
        criticality_map = {
            'critical': 1.0, 'high': 0.75, 'medium': 0.5, 'low': 0.25
        }
        asset_criticality = data['asset_criticality'].fillna('low').str.lower().map(
            lambda x: criticality_map.get(x, 0.25)
        )
        
        # Environment (Prod=1.0, Non-prod=0.5)
        environment = data['environment'].fillna('non-prod').str.lower().map(
            lambda x: 1.0 if 'prod' in x else 0.5
        )
        
        # Combine features
        features = np.column_stack([
            cvss_score.values,
            exploitability.values,
            internet_facing.values,
            asset_criticality.values,
            environment.values
        ])
        
        return features
    
    def train(self, X: pd.DataFrame, y: pd.Series, test_size: float = 0.2):
        """
        Train the risk scoring model
        
        Args:
            X: Feature DataFrame
            y: Target risk scores (0-100)
            test_size: Proportion of data for testing
        """
        logger.info(f"Training risk scoring model on {len(X)} samples")
        
        # Prepare features
        X_features = self.prepare_features(X)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_features)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y.values, test_size=test_size, random_state=42
        )
        
        # Train model
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred_train = self.model.predict(X_train)
        y_pred_test = self.model.predict(X_test)
        
        train_mse = mean_squared_error(y_train, y_pred_train)
        test_mse = mean_squared_error(y_test, y_pred_test)
        train_r2 = r2_score(y_train, y_pred_train)
        test_r2 = r2_score(y_test, y_pred_test)
        
        logger.info(f"Training MSE: {train_mse:.2f}, R²: {train_r2:.3f}")
        logger.info(f"Test MSE: {test_mse:.2f}, R²: {test_r2:.3f}")
        
        self.is_trained = True
        
        # Save model
        self.save(self.model_path)
    
    def predict(self, data: pd.DataFrame) -> np.ndarray:
        """
        Predict risk scores for vulnerabilities
        
        Args:
            data: DataFrame with vulnerability records
            
        Returns:
            Array of risk scores (0-100)
        """
        if not self.is_trained:
            logger.warning("Model not trained, using default risk scoring")
            return self._default_risk_score(data)
        
        X_features = self.prepare_features(data)
        X_scaled = self.scaler.transform(X_features)
        
        predictions = self.model.predict(X_scaled)
        
        # Ensure scores are in 0-100 range
        predictions = np.clip(predictions, 0, 100)
        
        return predictions
    
    def predict_single(self, record: Dict) -> float:
        """
        Predict risk score for a single vulnerability record
        
        Args:
            record: Dictionary with vulnerability fields
            
        Returns:
            Risk score (0-100)
        """
        df = pd.DataFrame([record])
        scores = self.predict(df)
        return float(scores[0])
    
    def _default_risk_score(self, data: pd.DataFrame) -> np.ndarray:
        """Default rule-based risk scoring when model not trained"""
        scores = []
        
        for _, row in data.iterrows():
            score = 0.0
            
            # CVSS contribution (0-40 points)
            cvss = row.get('cvss_base_score', 0) or 0
            score += (cvss / 10.0) * 40
            
            # Exploitability contribution (0-20 points)
            exploitability = str(row.get('exploitability', 'none')).lower()
            if 'high' in exploitability or 'critical' in exploitability:
                score += 20
            elif 'medium' in exploitability or 'moderate' in exploitability:
                score += 10
            
            # Internet facing (0-20 points)
            if row.get('internet_facing'):
                score += 20
            
            # Asset criticality (0-10 points)
            criticality = str(row.get('asset_criticality', 'low')).lower()
            if 'critical' in criticality:
                score += 10
            elif 'high' in criticality:
                score += 7
            elif 'medium' in criticality:
                score += 4
            
            # Environment (0-10 points)
            env = str(row.get('environment', 'non-prod')).lower()
            if 'prod' in env:
                score += 10
            
            scores.append(min(score, 100.0))
        
        return np.array(scores)
    
    def save(self, path: str):
        """Save model to disk"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'is_trained': self.is_trained
        }, path)
        logger.info(f"Saved risk model to {path}")
    
    def load(self, path: str):
        """Load model from disk"""
        if not os.path.exists(path):
            logger.warning(f"Model file {path} not found")
            return
        
        data = joblib.load(path)
        self.model = data['model']
        self.scaler = data['scaler']
        self.is_trained = data.get('is_trained', True)
        logger.info(f"Loaded risk model from {path}")
