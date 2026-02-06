"""
Blocker Detection Agent: Detect remediation blockers early
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
import pandas as pd

from db.models import (
    VulnerabilityRecord, BlockerRecord, BlockerType, 
    VulnerabilityStatus, RemediationLog
)
from db.session import get_db
from ml.blocker_model import BlockerPredictionModel

logger = logging.getLogger(__name__)


class BlockerDetectionAgent:
    """Detects blockers that prevent remediation"""
    
    def __init__(self, model_path: str = None): # type: ignore
        self.blocker_model = BlockerPredictionModel(model_path=model_path)
    
    def detect_blocker(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Detect blockers for a vulnerability
        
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
        
        # Calculate blocker features
        blocker_features = self._calculate_blocker_features(vuln, db)
        
        # Predict blocker using ML model
        has_blocker, blocker_probability = self.blocker_model.predict_single(blocker_features)
        
        # Rule-based blocker checks (override ML if rules indicate blocker)
        blocker_type, blocker_details = self._check_blocker_rules(vuln, blocker_features, db)
        
        if blocker_type != BlockerType.NONE:
            has_blocker = True
        
        # Update vulnerability record
        vuln.has_blocker = has_blocker
        if has_blocker:
            vuln.blocker_type = blocker_type
            vuln.blocker_details = blocker_details
            vuln.status = VulnerabilityStatus.BLOCKER_DETECTED
            
            # Create blocker record
            blocker_record = BlockerRecord(
                vulnerability_id=vuln.id,
                blocker_type=blocker_type,
                blocker_details=blocker_details,
                blocker_probability=blocker_probability,
                owner_mttr_days=blocker_features.get('owner_mttr_days'),
                reopen_count=blocker_features.get('reopen_count', 0),
                dependency_count=blocker_features.get('dependency_count', 0),
                days_since_detection=blocker_features.get('days_since_detection'),
                previous_sla_breaches=blocker_features.get('previous_sla_breaches', 0)
            )
            db.add(blocker_record)
            
            logger.info(
                f"Blocker detected for vulnerability {vulnerability_id}: "
                f"{blocker_type} (probability: {blocker_probability:.2f})"
            )
        else:
            vuln.status = VulnerabilityStatus.CONSOLIDATED  # Ready for remediation
        
        vuln.updated_at = datetime.utcnow()
        db.commit()
        
        return vuln
    
    def detect_batch(self, vulnerability_ids: List[int], db: Session) -> Dict:
        """
        Detect blockers for multiple vulnerabilities
        
        Args:
            vulnerability_ids: List of vulnerability IDs
            db: Database session
            
        Returns:
            Dictionary with detection statistics
        """
        vulns = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id.in_(vulnerability_ids)
        ).all()
        
        if not vulns:
            return {"detected": 0, "no_blocker": 0, "errors": 0}
        
        # Prepare features for batch prediction
        records = []
        for vuln in vulns:
            features = self._calculate_blocker_features(vuln, db)
            records.append(features)
        
        df = pd.DataFrame(records)
        
        try:
            predictions, probabilities = self.blocker_model.predict(df)
        except Exception as e:
            logger.error(f"Error in batch blocker prediction: {e}")
            return {"detected": 0, "no_blocker": 0, "errors": len(vulns)}
        
        results = {"detected": 0, "no_blocker": 0, "errors": 0}
        
        for i, vuln in enumerate(vulns):
            try:
                has_blocker_ml = bool(predictions[i])
                blocker_probability = float(probabilities[i])
                
                # Check rule-based blockers
                blocker_type, blocker_details = self._check_blocker_rules(
                    vuln, records[i], db
                )
                
                if blocker_type != BlockerType.NONE:
                    has_blocker = True
                else:
                    has_blocker = has_blocker_ml
                
                vuln.has_blocker = has_blocker
                
                if has_blocker:
                    vuln.blocker_type = blocker_type if blocker_type != BlockerType.NONE else BlockerType.TECHNICAL
                    vuln.blocker_details = blocker_details or f"ML prediction (confidence: {blocker_probability:.2f})"
                    vuln.status = VulnerabilityStatus.BLOCKER_DETECTED
                    
                    blocker_record = BlockerRecord(
                        vulnerability_id=vuln.id,
                        blocker_type=vuln.blocker_type,
                        blocker_details=vuln.blocker_details,
                        blocker_probability=blocker_probability,
                        **records[i]
                    )
                    db.add(blocker_record)
                    
                    results["detected"] += 1
                else:
                    vuln.status = VulnerabilityStatus.CONSOLIDATED
                    results["no_blocker"] += 1
                
                vuln.updated_at = datetime.utcnow()
                
            except Exception as e:
                logger.error(f"Error detecting blocker for vulnerability {vuln.id}: {e}")
                results["errors"] += 1
        
        db.commit()
        logger.info(f"Blocker detection complete: {results}")
        
        return results
    
    def process_pending_detections(self, db: Session, limit: int = 100) -> Dict:
        """
        Process all pending blocker detections
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with detection results
        """
        pending = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.status == VulnerabilityStatus.CONSOLIDATED
        ).limit(limit).all()
        
        if not pending:
            logger.info("No pending blocker detections")
            return {"detected": 0, "no_blocker": 0, "errors": 0}
        
        vuln_ids = [v.id for v in pending]
        return self.detect_batch(vuln_ids, db)
    
    def _calculate_blocker_features(
        self, 
        vuln: VulnerabilityRecord, 
        db: Session
    ) -> Dict:
        """Calculate features for blocker prediction"""
        features = {
            'owner_mttr_days': 30.0,  # Default
            'reopen_count': 0,
            'dependency_count': 0,
            'days_since_detection': 0,
            'previous_sla_breaches': 0
        }
        
        # Calculate days since detection
        if vuln.detected_date:
            days_since = (datetime.utcnow() - vuln.detected_date).days
            features['days_since_detection'] = days_since
        
        # Calculate owner MTTR (Mean Time To Remediate)
        if vuln.owner:
            owner_mttr = self._calculate_owner_mttr(vuln.owner, db)
            features['owner_mttr_days'] = owner_mttr
        
        # Count reopens (status changes back to in_remediation)
        reopen_count = db.query(RemediationLog).filter(
            and_(
                RemediationLog.vulnerability_id == vuln.id,
                RemediationLog.status_from == VulnerabilityStatus.VALIDATED,
                RemediationLog.status_to == VulnerabilityStatus.IN_REMEDIATION
            )
        ).count()
        features['reopen_count'] = reopen_count
        
        # Count dependencies (simplified - in production, query dependency graph)
        # For now, check if asset has other unresolved vulnerabilities
        dependency_count = db.query(VulnerabilityRecord).filter(
            and_(
                VulnerabilityRecord.asset_id == vuln.asset_id,
                VulnerabilityRecord.id != vuln.id,
                VulnerabilityRecord.status.in_([
                    VulnerabilityStatus.BLOCKER_DETECTED,
                    VulnerabilityStatus.IN_REMEDIATION
                ])
            )
        ).count()
        features['dependency_count'] = dependency_count
        
        # Count previous SLA breaches (simplified)
        # In production, check against SLA definitions
        if features['days_since_detection'] > 90:  # Assuming 90-day SLA
            features['previous_sla_breaches'] = 1
        
        return features
    
    def _calculate_owner_mttr(self, owner: str, db: Session) -> float:
        """Calculate Mean Time To Remediate for owner"""
        # Query historical remediations for this owner
        completed = db.query(VulnerabilityRecord).filter(
            and_(
                VulnerabilityRecord.owner == owner,
                VulnerabilityRecord.remediation_completed.isnot(None),
                VulnerabilityRecord.remediation_started.isnot(None)
            )
        ).all()
        
        if not completed:
            return 30.0  # Default MTTR
        
        total_days = 0
        count = 0
        
        for vuln in completed:
            if vuln.remediation_started and vuln.remediation_completed:
                days = (vuln.remediation_completed - vuln.remediation_started).days
                total_days += days
                count += 1
        
        return total_days / count if count > 0 else 30.0
    
    def _check_blocker_rules(
        self, 
        vuln: VulnerabilityRecord, 
        features: Dict, 
        db: Session
    ) -> Tuple[BlockerType, Optional[str]]:
        """
        Rule-based blocker detection
        
        Returns:
            Tuple of (blocker_type, blocker_details)
        """
        # Check for ownership blocker
        if not vuln.owner:
            return BlockerType.OWNERSHIP, "No owner assigned"
        
        # Check for high MTTR blocker
        if features.get('owner_mttr_days', 0) > 60:
            return BlockerType.OWNERSHIP, f"Owner MTTR is {features['owner_mttr_days']:.1f} days"
        
        # Check for dependency blocker
        if features.get('dependency_count', 0) > 3:
            return BlockerType.DEPENDENCY, f"{features['dependency_count']} dependencies detected"
        
        # Check for old vulnerability blocker
        if features.get('days_since_detection', 0) > 90:
            return BlockerType.TECHNICAL, f"Vulnerability is {features['days_since_detection']} days old"
        
        # Check for multiple reopens
        if features.get('reopen_count', 0) >= 2:
            return BlockerType.TECHNICAL, f"Vulnerability reopened {features['reopen_count']} times"
        
        return BlockerType.NONE, None
