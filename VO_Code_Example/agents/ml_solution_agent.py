"""
ML Solution Prediction Agent: Predict solutions when none exist
"""
import logging
from datetime import datetime
from typing import List, Dict
from sqlalchemy.orm import Session
import pandas as pd

from db.models import (
    VulnerabilityRecord, SolutionType, VulnerabilityStatus, UnresolvedCase
)
from db.session import get_db
from ml.solution_model import SolutionPredictionModel

logger = logging.getLogger(__name__)


class MLSolutionAgent:
    """Predicts solutions for vulnerabilities without known fixes"""
    
    def __init__(self, model_path: str = None):
        self.solution_model = SolutionPredictionModel(model_path=model_path)
    
    def predict_solution(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Predict solution for a vulnerability
        
        Args:
            vulnerability_id: ID of vulnerability
            db: Database session
            
        Returns:
            Updated VulnerabilityRecord
        """
        vuln = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id == vulnerability_id
        ).first()
        
        if not vuln:
            raise ValueError(f"Vulnerability {vulnerability_id} not found")
        
        # Prepare record for prediction
        record_dict = {
            'qid': vuln.qid,
            'cve': vuln.cve or '',
            'vulnerability_category': vuln.vulnerability_category or '',
            'asset_type': vuln.asset_type or 'VM',
            'os_platform': vuln.os_platform or '',
            'cvss_base_score': vuln.cvss_base_score or 0,
            'past_fix_type': None,  # Would need to query historical fixes
            'time_to_fix_avg': None  # Would need to calculate from historical data
        }
        
        # Get historical fix data if available
        self._enrich_with_historical_data(vuln, record_dict, db)
        
        try:
            # Predict solution
            solution_type_str, confidence = self.solution_model.predict_single(record_dict)
            
            # Convert to SolutionType enum
            try:
                solution_type = SolutionType(solution_type_str.lower())
            except ValueError:
                solution_type = SolutionType.UNKNOWN
            
            # Only update if confidence is above threshold
            confidence_threshold = 0.3  # Low threshold for MVP
            
            if confidence >= confidence_threshold:
                vuln.predicted_solution_type = solution_type
                vuln.prediction_confidence = confidence
                vuln.status = VulnerabilityStatus.SOLUTION_PREDICTED
                logger.info(
                    f"Predicted solution for vulnerability {vulnerability_id}: "
                    f"{solution_type} (confidence: {confidence:.2f})"
                )
            else:
                # No confident prediction - mark as unresolved
                vuln.status = VulnerabilityStatus.UNRESOLVED
                self._create_unresolved_case(vuln, "Low prediction confidence", db)
                logger.warning(
                    f"Low confidence prediction for vulnerability {vulnerability_id}: "
                    f"{confidence:.2f}"
                )
            
        except Exception as e:
            logger.error(f"Error predicting solution for vulnerability {vulnerability_id}: {e}")
            vuln.status = VulnerabilityStatus.UNRESOLVED
            self._create_unresolved_case(vuln, f"Prediction error: {str(e)}", db)
        
        vuln.updated_at = datetime.utcnow()
        db.commit()
        
        return vuln
    
    def predict_batch(self, vulnerability_ids: List[int], db: Session) -> Dict:
        """
        Predict solutions for multiple vulnerabilities
        
        Args:
            vulnerability_ids: List of vulnerability IDs
            db: Database session
            
        Returns:
            Dictionary with prediction statistics
        """
        vulns = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id.in_(vulnerability_ids)
        ).all()
        
        if not vulns:
            return {"predicted": 0, "unresolved": 0, "errors": 0}
        
        # Prepare DataFrame for batch prediction
        records = []
        for vuln in vulns:
            record_dict = {
                'qid': vuln.qid,
                'cve': vuln.cve or '',
                'vulnerability_category': vuln.vulnerability_category or '',
                'asset_type': vuln.asset_type or 'VM',
                'os_platform': vuln.os_platform or '',
                'cvss_base_score': vuln.cvss_base_score or 0,
            }
            self._enrich_with_historical_data(vuln, record_dict, db)
            records.append(record_dict)
        
        df = pd.DataFrame(records)
        
        try:
            predictions, confidences = self.solution_model.predict(df)
        except Exception as e:
            logger.error(f"Error in batch prediction: {e}")
            return {"predicted": 0, "unresolved": len(vulns), "errors": len(vulns)}
        
        results = {"predicted": 0, "unresolved": 0, "errors": 0}
        confidence_threshold = 0.3
        
        for i, vuln in enumerate(vulns):
            try:
                solution_type_str = str(predictions[i])
                confidence = float(confidences[i])
                
                try:
                    solution_type = SolutionType(solution_type_str.lower())
                except ValueError:
                    solution_type = SolutionType.UNKNOWN
                
                if confidence >= confidence_threshold:
                    vuln.predicted_solution_type = solution_type
                    vuln.prediction_confidence = confidence
                    vuln.status = VulnerabilityStatus.SOLUTION_PREDICTED
                    results["predicted"] += 1
                else:
                    vuln.status = VulnerabilityStatus.UNRESOLVED
                    self._create_unresolved_case(vuln, "Low prediction confidence", db)
                    results["unresolved"] += 1
                
                vuln.updated_at = datetime.utcnow()
                
            except Exception as e:
                logger.error(f"Error processing prediction for vulnerability {vuln.id}: {e}")
                vuln.status = VulnerabilityStatus.UNRESOLVED
                self._create_unresolved_case(vuln, f"Prediction error: {str(e)}", db)
                results["errors"] += 1
        
        db.commit()
        logger.info(f"Solution prediction complete: {results}")
        
        return results
    
    def process_pending_predictions(self, db: Session, limit: int = 100) -> Dict:
        """
        Process all pending solution predictions
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with prediction results
        """
        pending = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.status == VulnerabilityStatus.RISK_ASSESSED,
            VulnerabilityRecord.solution_exists == False
        ).limit(limit).all()
        
        if not pending:
            logger.info("No pending solution predictions")
            return {"predicted": 0, "unresolved": 0, "errors": 0}
        
        vuln_ids = [v.id for v in pending]
        return self.predict_batch(vuln_ids, db)
    
    def _enrich_with_historical_data(
        self, 
        vuln: VulnerabilityRecord, 
        record_dict: Dict, 
        db: Session
    ):
        """Enrich record with historical fix data"""
        # Query historical fixes for same QID
        from db.models import HistoricalFix
        from sqlalchemy import func
        
        historical = db.query(
            HistoricalFix.solution_type,
            func.avg(HistoricalFix.time_to_fix_hours).label('avg_ttf')
        ).filter(
            HistoricalFix.qid == vuln.qid,
            HistoricalFix.success == True
        ).group_by(HistoricalFix.solution_type).first()
        
        if historical:
            record_dict['past_fix_type'] = historical.solution_type.value if historical.solution_type else None
            record_dict['time_to_fix_avg'] = historical.avg_ttf or None
    
    def _create_unresolved_case(
        self, 
        vuln: VulnerabilityRecord, 
        reason: str, 
        db: Session
    ):
        """Create unresolved case record"""
        unresolved = UnresolvedCase(
            vulnerability_id=vuln.id,
            reason="No solution found",
            details=reason,
            escalation_required=True
        )
        db.add(unresolved)
