"""
Blocker Prediction Model: Binary classification for remediation blockers
"""
import logging
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, accuracy_score, roc_auc_score
from typing import Dict, List, Optional, Tuple
import os

logger = logging.getLogger(__name__)


class BlockerPredictionModel:
    """
    Binary classification model for predicting remediation blockers
    
    Features:
    - Owner historical MTTR (Mean Time To Remediate)
    - Reopen count
    - Dependency count
    - Days since detection
    - Previous SLA breaches
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        self.scaler = StandardScaler()
        self.model_path = model_path or "models/blocker_model.joblib"
        self.is_trained = False
        
        # Load model if exists
        if model_path and os.path.exists(model_path):
            self.load(model_path)
    
    def prepare_features(self, data: pd.DataFrame) -> np.ndarray:
        """
        Prepare features for training/prediction
        
        Args:
            data: DataFrame with vulnerability/owner records
            
        Returns:
            Feature matrix
        """
        features = []
        
        # Owner historical MTTR (normalize by days)
        owner_mttr = data['owner_mttr_days'].fillna(30) / 30.0  # Normalize by month
        
        # Reopen count
        reopen_count = data['reopen_count'].fillna(0)
        
        # Dependency count
        dependency_count = data['dependency_count'].fillna(0)
        
        # Days since detection (normalize)
        days_since = data['days_since_detection'].fillna(0) / 90.0  # Normalize by quarter
        
        # Previous SLA breaches
        sla_breaches = data['previous_sla_breaches'].fillna(0)
        
        # Combine features
        features = np.column_stack([
            owner_mttr.values,
            reopen_count.values,
            dependency_count.values,
            days_since.values,
            sla_breaches.values
        ])
        
        return features
    
    def train(self, X: pd.DataFrame, y: pd.Series, test_size: float = 0.2):
        """
        Train the blocker prediction model
        
        Args:
            X: Feature DataFrame
            y: Target blocker labels (True/False)
            test_size: Proportion of data for testing
        """
        logger.info(f"Training blocker prediction model on {len(X)} samples")
        
        # Prepare features
        X_features = self.prepare_features(X)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_features)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y.values, test_size=test_size, random_state=42, stratify=y
        )
        
        # Train model
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred_train = self.model.predict(X_train)
        y_pred_test = self.model.predict(X_test)
        y_pred_proba_test = self.model.predict_proba(X_test)[:, 1]
        
        train_acc = accuracy_score(y_train, y_pred_train)
        test_acc = accuracy_score(y_test, y_pred_test)
        test_auc = roc_auc_score(y_test, y_pred_proba_test)
        
        logger.info(f"Training Accuracy: {train_acc:.3f}")
        logger.info(f"Test Accuracy: {test_acc:.3f}, AUC: {test_auc:.3f}")
        
        # Classification report
        logger.info("\nClassification Report:\n" + 
                   classification_report(y_test, y_pred_test))
        
        self.is_trained = True
        
        # Save model
        self.save(self.model_path)
    
    def predict(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict blockers for vulnerabilities
        
        Args:
            data: DataFrame with vulnerability/owner records
            
        Returns:
            Tuple of (predictions, probabilities)
        """
        if not self.is_trained:
            logger.warning("Model not trained, using default blocker detection")
            return self._default_predict(data)
        
        X_features = self.prepare_features(data)
        X_scaled = self.scaler.transform(X_features)
        
        # Get predictions and probabilities
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)[:, 1]
        
        return predictions, probabilities
    
    def predict_single(self, record: Dict) -> Tuple[bool, float]:
        """
        Predict blocker for a single vulnerability record
        
        Args:
            record: Dictionary with blocker features
            
        Returns:
            Tuple of (has_blocker, probability)
        """
        df = pd.DataFrame([record])
        predictions, probabilities = self.predict(df)
        return bool(predictions[0]), float(probabilities[0])
    
    def _default_predict(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Default rule-based prediction when model not trained"""
        predictions = []
        probabilities = []
        
        for _, row in data.iterrows():
            has_blocker = False
            prob = 0.0
            
            # Rule-based blocker detection
            owner_mttr = row.get('owner_mttr_days', 0) or 0
            days_since = row.get('days_since_detection', 0) or 0
            reopen_count = row.get('reopen_count', 0) or 0
            sla_breaches = row.get('previous_sla_breaches', 0) or 0
            
            # High MTTR (>60 days) indicates blocker
            if owner_mttr > 60:
                has_blocker = True
                prob = 0.7
            
            # Old vulnerabilities (>90 days) likely have blockers
            if days_since > 90:
                has_blocker = True
                prob = max(prob, 0.6)
            
            # Multiple reopens indicate blocker
            if reopen_count >= 2:
                has_blocker = True
                prob = max(prob, 0.8)
            
            # Previous SLA breaches indicate blocker
            if sla_breaches > 0:
                has_blocker = True
                prob = max(prob, 0.5)
            
            predictions.append(has_blocker)
            probabilities.append(prob)
        
        return np.array(predictions), np.array(probabilities)
    
    def save(self, path: str):
        """Save model to disk"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'is_trained': self.is_trained
        }, path)
        logger.info(f"Saved blocker model to {path}")
    
    def load(self, path: str):
        """Load model from disk"""
        if not os.path.exists(path):
            logger.warning(f"Model file {path} not found")
            return
        
        data = joblib.load(path)
        self.model = data['model']
        self.scaler = data['scaler']
        self.is_trained = data.get('is_trained', True)
        logger.info(f"Loaded blocker model from {path}")
