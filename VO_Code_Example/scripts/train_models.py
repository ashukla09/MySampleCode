"""
Script to train ML models using historical data
"""
import os
import sys
import logging
import pandas as pd
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.risk_model import RiskScoringModel
from ml.solution_model import SolutionPredictionModel
from ml.blocker_model import BlockerPredictionModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def train_risk_model(data_path: str, output_path: str = "models/risk_model.joblib"):
    """Train risk scoring model"""
    logger.info(f"Loading training data from {data_path}")
    df = pd.read_csv(data_path)
    
    # Prepare features
    X = df[['cvss_base_score', 'exploitability', 'internet_facing', 
            'asset_criticality', 'environment']]
    y = df['risk_score']
    
    logger.info(f"Training risk model on {len(X)} samples")
    model = RiskScoringModel()
    model.train(X, y)
    model.save(output_path)
    logger.info(f"Saved model to {output_path}")


def train_solution_model(data_path: str, output_path: str = "models/solution_model.joblib"):
    """Train solution prediction model"""
    logger.info(f"Loading training data from {data_path}")
    df = pd.read_csv(data_path)
    
    # Prepare features
    feature_cols = ['qid', 'cve', 'vulnerability_category', 'asset_type', 
                   'os_platform', 'past_fix_type', 'time_to_fix_avg', 'cvss_base_score']
    X = df[feature_cols]
    y = df['solution_type']
    
    logger.info(f"Training solution model on {len(X)} samples")
    model = SolutionPredictionModel()
    model.train(X, y)
    model.save(output_path)
    logger.info(f"Saved model to {output_path}")


def train_blocker_model(data_path: str, output_path: str = "models/blocker_model.joblib"):
    """Train blocker prediction model"""
    logger.info(f"Loading training data from {data_path}")
    df = pd.read_csv(data_path)
    
    # Prepare features
    X = df[['owner_mttr_days', 'reopen_count', 'dependency_count', 
            'days_since_detection', 'previous_sla_breaches']]
    y = df['has_blocker']
    
    logger.info(f"Training blocker model on {len(X)} samples")
    model = BlockerPredictionModel()
    model.train(X, y)
    model.save(output_path)
    logger.info(f"Saved model to {output_path}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train ML models")
    parser.add_argument("--risk-data", type=str, help="Path to risk training data CSV")
    parser.add_argument("--solution-data", type=str, help="Path to solution training data CSV")
    parser.add_argument("--blocker-data", type=str, help="Path to blocker training data CSV")
    parser.add_argument("--all", action="store_true", help="Train all models")
    
    args = parser.parse_args()
    
    os.makedirs("models", exist_ok=True)
    
    if args.all or args.risk_data:
        if args.risk_data:
            train_risk_model(args.risk_data)
        else:
            logger.warning("--risk-data required for risk model training")
    
    if args.all or args.solution_data:
        if args.solution_data:
            train_solution_model(args.solution_data)
        else:
            logger.warning("--solution-data required for solution model training")
    
    if args.all or args.blocker_data:
        if args.blocker_data:
            train_blocker_model(args.blocker_data)
        else:
            logger.warning("--blocker-data required for blocker model training")
