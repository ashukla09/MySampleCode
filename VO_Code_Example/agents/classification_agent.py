"""
Classification Agent: Determine if vulnerability is new or existing
"""
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from db.models import VulnerabilityRecord, VulnerabilityStatus
from db.session import get_db

logger = logging.getLogger(__name__)


class ClassificationAgent:
    """Classifies vulnerabilities as new or existing based on fingerprint"""
    
    def classify(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Classify a vulnerability as new or existing
        
        Args:
            vulnerability_id: ID of vulnerability to classify
            db: Database session
            
        Returns:
            Updated VulnerabilityRecord
        """
        vuln = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id == vulnerability_id
        ).first()
        
        if not vuln:
            raise ValueError(f"Vulnerability {vulnerability_id} not found")
        
        if vuln.fingerprint is None:
            logger.warning(f"Vulnerability {vulnerability_id} has no fingerprint")
            return vuln
        
        # Check if fingerprint exists in historical records
        existing = db.query(VulnerabilityRecord).filter(
            and_(
                VulnerabilityRecord.fingerprint == vuln.fingerprint,
                VulnerabilityRecord.id != vuln.id
            )
        ).order_by(VulnerabilityRecord.first_seen.asc()).first()
        
        if existing:
            # This is an existing vulnerability
            vuln.is_new = False
            vuln.first_seen = existing.first_seen or existing.detected_date
            logger.debug(f"Vulnerability {vulnerability_id} classified as EXISTING (first seen: {vuln.first_seen})")
        else:
            # This is a new vulnerability
            vuln.is_new = True
            vuln.first_seen = vuln.detected_date or datetime.utcnow()
            logger.debug(f"Vulnerability {vulnerability_id} classified as NEW (first seen: {vuln.first_seen})")
        
        vuln.status = VulnerabilityStatus.CLASSIFIED
        vuln.updated_at = datetime.utcnow()
        
        db.commit()
        return vuln
    
    def classify_batch(self, vulnerability_ids: list[int], db: Session) -> dict:
        """
        Classify multiple vulnerabilities
        
        Args:
            vulnerability_ids: List of vulnerability IDs
            db: Database session
            
        Returns:
            Dictionary with counts of new vs existing
        """
        results = {"new": 0, "existing": 0, "errors": 0}
        
        for vuln_id in vulnerability_ids:
            try:
                vuln = self.classify(vuln_id, db)
                if vuln.is_new:
                    results["new"] += 1
                else:
                    results["existing"] += 1
            except Exception as e:
                logger.error(f"Error classifying vulnerability {vuln_id}: {e}")
                results["errors"] += 1
        
        logger.info(f"Classification complete: {results['new']} new, {results['existing']} existing, {results['errors']} errors")
        return results
    
    def process_pending_classifications(self, db: Session, limit: int = 100) -> dict:
        """
        Process all pending classifications
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with classification results
        """
        pending = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.status == VulnerabilityStatus.INGESTED
        ).limit(limit).all()
        
        if not pending:
            logger.info("No pending classifications")
            return {"new": 0, "existing": 0, "errors": 0}
        
        vuln_ids = [v.id for v in pending]
        return self.classify_batch(vuln_ids, db)
