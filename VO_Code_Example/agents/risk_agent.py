"""
Risk Assessment Agent: Identify urgent risk vulnerabilities
"""
import logging
from datetime import datetime
from typing import List, Dict
from sqlalchemy.orm import Session
import pandas as pd

from db.models import VulnerabilityRecord, VulnerabilityStatus
from db.session import get_db
from ml.risk_model import RiskScoringModel

logger = logging.getLogger(__name__)


class RiskAssessmentAgent:
    """Assesses risk and identifies urgent vulnerabilities"""
    
    def __init__(self, risk_model_path: str = None):
        self.risk_model = RiskScoringModel(model_path=risk_model_path)
    
    def assess_risk(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Assess risk for a single vulnerability
        
        Args:
            vulnerability_id: ID of vulnerability to assess
            db: Database session
            
        Returns:
            Updated VulnerabilityRecord
        """
        vuln = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id == vulnerability_id
        ).first()
        
        if not vuln:
            raise ValueError(f"Vulnerability {vulnerability_id} not found")
        
        # Rule-based urgent risk check
        urgent_risk = self._check_urgent_risk_rules(vuln)
        
        # ML-based risk score
        record_dict = {
            'cvss_base_score': vuln.cvss_base_score,
            'exploitability': vuln.exploitability,
            'internet_facing': vuln.internet_facing,
            'asset_criticality': vuln.asset_criticality,
            'environment': vuln.environment
        }
        
        risk_score = self.risk_model.predict_single(record_dict)
        
        # Update if ML score indicates urgent risk
        if risk_score >= 70:
            urgent_risk = True
        
        vuln.urgent_risk = urgent_risk
        vuln.risk_score = risk_score
        vuln.status = VulnerabilityStatus.RISK_ASSESSED
        vuln.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.debug(
            f"Vulnerability {vulnerability_id}: urgent_risk={urgent_risk}, "
            f"risk_score={risk_score:.2f}"
        )
        
        return vuln
    
    def assess_batch(self, vulnerability_ids: List[int], db: Session) -> Dict:
        """
        Assess risk for multiple vulnerabilities
        
        Args:
            vulnerability_ids: List of vulnerability IDs
            db: Database session
            
        Returns:
            Dictionary with assessment statistics
        """
        vulns = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id.in_(vulnerability_ids)
        ).all()
        
        if not vulns:
            return {"assessed": 0, "urgent": 0, "errors": 0}
        
        # Prepare DataFrame for batch prediction
        records = []
        for vuln in vulns:
            records.append({
                'cvss_base_score': vuln.cvss_base_score,
                'exploitability': vuln.exploitability,
                'internet_facing': vuln.internet_facing,
                'asset_criticality': vuln.asset_criticality,
                'environment': vuln.environment
            })
        
        df = pd.DataFrame(records)
        risk_scores = self.risk_model.predict(df)
        
        results = {"assessed": 0, "urgent": 0, "errors": 0}
        
        for i, vuln in enumerate(vulns):
            try:
                urgent_risk = self._check_urgent_risk_rules(vuln)
                risk_score = float(risk_scores[i])
                
                if risk_score >= 70:
                    urgent_risk = True
                
                vuln.urgent_risk = urgent_risk
                vuln.risk_score = risk_score
                vuln.status = VulnerabilityStatus.RISK_ASSESSED
                vuln.updated_at = datetime.utcnow()
                
                results["assessed"] += 1
                if urgent_risk:
                    results["urgent"] += 1
                    
            except Exception as e:
                logger.error(f"Error assessing vulnerability {vuln.id}: {e}")
                results["errors"] += 1
        
        db.commit()
        logger.info(f"Risk assessment complete: {results}")
        
        return results
    
    def process_pending_assessments(self, db: Session, limit: int = 100) -> Dict:
        """
        Process all pending risk assessments
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with assessment results
        """
        pending = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.status == VulnerabilityStatus.CLASSIFIED,
            VulnerabilityRecord.is_new == True
        ).limit(limit).all()
        
        if not pending:
            logger.info("No pending risk assessments")
            return {"assessed": 0, "urgent": 0, "errors": 0}
        
        vuln_ids = [v.id for v in pending]
        return self.assess_batch(vuln_ids, db)
    
    def _check_urgent_risk_rules(self, vuln: VulnerabilityRecord) -> bool:
        """
        Rule-based urgent risk detection
        
        Checks:
        - CVSS >= 9.0 (Critical)
        - KEV (Known Exploited Vulnerabilities) - if CVE in KEV list
        - Internet-facing + CVSS >= 7.0
        - Critical asset + High severity
        """
        urgent = False
        
        # Critical CVSS
        if vuln.cvss_base_score and vuln.cvss_base_score >= 9.0:
            urgent = True
        
        # Internet-facing + High CVSS
        if vuln.internet_facing and vuln.cvss_base_score and vuln.cvss_base_score >= 7.0:
            urgent = True
        
        # Critical asset + High severity
        if vuln.asset_criticality and 'critical' in str(vuln.asset_criticality).lower():
            if vuln.severity and 'high' in str(vuln.severity).lower():
                urgent = True
        
        # KEV check (simplified - in production, check against CISA KEV list)
        if vuln.cve and self._is_kev(vuln.cve):
            urgent = True
        
        return urgent
    
    @staticmethod
    def _is_kev(cve: str) -> bool:
        """
        Check if CVE is in Known Exploited Vulnerabilities list
        
        Note: In production, this should query CISA KEV database
        """
        # Placeholder - implement actual KEV check
        # For now, return False
        return False
