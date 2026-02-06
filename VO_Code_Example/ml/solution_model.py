"""
Solution Prediction Model: Multi-class classification for remediation solutions
"""
import logging
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import classification_report, accuracy_score
from typing import Dict, List, Optional, Tuple
import os

logger = logging.getLogger(__name__)


class SolutionPredictionModel:
    """
    Multi-class classification model for predicting remediation solutions
    
    Features:
    - QID
    - CVE vector
    - Vulnerability category
    - Asset type (VM, container, DB, app)
    - OS / Platform
    - Past successful fix type
    - Time-to-fix historical average
    
    Labels: Patch | Config Change | Upgrade | Compensating Control | Exception
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        self.label_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        self.model_path = model_path or "models/solution_model.joblib"
        self.is_trained = False
        self.feature_names = []
        
        # Load model if exists
        if model_path and os.path.exists(model_path):
            self.load(model_path)
    
    def prepare_features(self, data: pd.DataFrame) -> Tuple[np.ndarray, List[str]]:
        """
        Prepare features for training/prediction
        
        Args:
            data: DataFrame with vulnerability records
            
        Returns:
            Feature matrix and feature names
        """
        features_list = []
        feature_names = []
        
        # QID (encode as hash or use categorical encoding)
        if 'qid' in data.columns:
            qid_encoded = pd.Categorical(data['qid']).codes
            features_list.append(qid_encoded)
            feature_names.append('qid_encoded')
        
        # CVE vector (simplified - extract year and number)
        if 'cve' in data.columns:
            cve_year = data['cve'].str.extract(r'CVE-(\d{4})', expand=False).fillna(0).astype(float)
            features_list.append(cve_year.values)
            feature_names.append('cve_year')
        
        # Vulnerability category (one-hot encode)
        if 'vulnerability_category' in data.columns:
            category_encoded = pd.Categorical(data['vulnerability_category']).codes
            features_list.append(category_encoded)
            feature_names.append('category_encoded')
        
        # Asset type (one-hot encode)
        asset_type_map = {'VM': 0, 'container': 1, 'DB': 2, 'app': 3}
        if 'asset_type' in data.columns:
            asset_type = data['asset_type'].fillna('VM').map(
                lambda x: asset_type_map.get(str(x).lower(), 0)
            )
            features_list.append(asset_type.values)
            feature_names.append('asset_type')
        
        # OS Platform (encode)
        if 'os_platform' in data.columns:
            os_encoded = pd.Categorical(data['os_platform']).codes
            features_list.append(os_encoded)
            feature_names.append('os_platform_encoded')
        
        # Past successful fix type (if available)
        if 'past_fix_type' in data.columns:
            past_fix_encoded = pd.Categorical(data['past_fix_type']).codes
            features_list.append(past_fix_encoded)
            feature_names.append('past_fix_type_encoded')
        else:
            # Add zeros if not available
            features_list.append(np.zeros(len(data)))
            feature_names.append('past_fix_type_encoded')
        
        # Time-to-fix historical average (normalize)
        if 'time_to_fix_avg' in data.columns:
            ttf_avg = data['time_to_fix_avg'].fillna(0) / 168.0  # Normalize by week
            features_list.append(ttf_avg.values)
            feature_names.append('time_to_fix_avg')
        else:
            features_list.append(np.zeros(len(data)))
            feature_names.append('time_to_fix_avg')
        
        # CVSS score (normalize)
        if 'cvss_base_score' in data.columns:
            cvss = data['cvss_base_score'].fillna(0) / 10.0
            features_list.append(cvss.values)
            feature_names.append('cvss_score')
        
        # Combine features
        X = np.column_stack(features_list)
        self.feature_names = feature_names
        
        return X, feature_names
    
    def train(self, X: pd.DataFrame, y: pd.Series, test_size: float = 0.2):
        """
        Train the solution prediction model
        
        Args:
            X: Feature DataFrame
            y: Target solution types (Patch, Config Change, etc.)
            test_size: Proportion of data for testing
        """
        logger.info(f"Training solution prediction model on {len(X)} samples")
        
        # Prepare features
        X_features, feature_names = self.prepare_features(X)
        
        # Encode labels
        y_encoded = self.label_encoder.fit_transform(y)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_features)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_encoded, test_size=test_size, random_state=42, stratify=y_encoded
        )
        
        # Train model
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred_train = self.model.predict(X_train)
        y_pred_test = self.model.predict(X_test)
        
        train_acc = accuracy_score(y_train, y_pred_train)
        test_acc = accuracy_score(y_test, y_pred_test)
        
        logger.info(f"Training Accuracy: {train_acc:.3f}")
        logger.info(f"Test Accuracy: {test_acc:.3f}")
        
        # Classification report
        class_names = self.label_encoder.classes_
        logger.info("\nClassification Report:\n" + 
                   classification_report(y_test, y_pred_test, target_names=class_names, labels=np.arange(len(class_names))))
        
        self.is_trained = True
        
        # Save model
        self.save(self.model_path)
    
    def predict(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict solution types for vulnerabilities
        
        Args:
            data: DataFrame with vulnerability records
            
        Returns:
            Tuple of (predicted_classes, confidence_scores)
        """
        if not self.is_trained:
            logger.warning("Model not trained, using default predictions")
            return self._default_predict(data)
        
        X_features, _ = self.prepare_features(data)
        X_scaled = self.scaler.transform(X_features)
        
        # Get predictions and probabilities
        predictions_encoded = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        
        # Decode predictions
        predictions = self.label_encoder.inverse_transform(predictions_encoded)
        
        # Get confidence (max probability)
        confidence_scores = np.max(probabilities, axis=1)
        
        return predictions, confidence_scores
    
    def predict_single(self, record: Dict) -> Tuple[str, float]:
        """
        Predict solution for a single vulnerability record
        
        Args:
            record: Dictionary with vulnerability fields
            
        Returns:
            Tuple of (solution_type, confidence)
        """
        df = pd.DataFrame([record])
        predictions, confidences = self.predict(df)
        return str(predictions[0]), float(confidences[0])
    
    def _default_predict(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Default rule-based prediction when model not trained"""
        predictions = []
        confidences = []
        
        for _, row in data.iterrows():
            # Simple rule-based prediction
            asset_type = str(row.get('asset_type', 'VM')).lower()
            cvss = row.get('cvss_base_score', 0) or 0
            
            if asset_type == 'db':
                pred = 'config_change'
            elif cvss >= 9.0:
                pred = 'patch'
            elif 'upgrade' in str(row.get('vulnerability_category', '')).lower():
                pred = 'upgrade'
            else:
                pred = 'patch'
            
            predictions.append(pred)
            confidences.append(0.5)  # Low confidence for default
        
        return np.array(predictions), np.array(confidences)
    
    def save(self, path: str):
        """Save model to disk"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump({
            'model': self.model,
            'label_encoder': self.label_encoder,
            'scaler': self.scaler,
            'is_trained': self.is_trained,
            'feature_names': self.feature_names
        }, path)
        logger.info(f"Saved solution model to {path}")
    
    def load(self, path: str):
        """Load model from disk"""
        if not os.path.exists(path):
            logger.warning(f"Model file {path} not found")
            return
        
        data = joblib.load(path)
        self.model = data['model']
        self.label_encoder = data['label_encoder']
        self.scaler = data['scaler']
        self.is_trained = data.get('is_trained', True)
        self.feature_names = data.get('feature_names', [])
        logger.info(f"Loaded solution model from {path}")
