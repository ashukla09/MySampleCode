"""
Solution Detection Agent: Identify if known solution exists
"""
import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import and_

from db.models import (
    VulnerabilityRecord, HistoricalFix, SolutionType, VulnerabilityStatus
)
from db.session import get_db

logger = logging.getLogger(__name__)


class SolutionDetectionAgent:
    """Detects if a known solution exists for vulnerabilities"""
    
    def detect_solution(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Detect if solution exists for a vulnerability
        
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
        
        solution_exists = False
        solution_type = None
        known_fix_reference = None
        
        # Check 1: Historical fixes for same QID
        historical_fix = db.query(HistoricalFix).filter(
            and_(
                HistoricalFix.qid == vuln.qid,
                HistoricalFix.success == True
            )
        ).order_by(HistoricalFix.created_at.desc()).first()
        
        if historical_fix:
            solution_exists = True
            solution_type = historical_fix.solution_type
            known_fix_reference = f"Historical fix ID: {historical_fix.id}"
            logger.debug(f"Found historical fix for QID {vuln.qid}")
        
        # Check 2: Qualys KB (simulated - in production, query Qualys API)
        if not solution_exists:
            qualys_solution = self._check_qualys_kb(vuln.qid, vuln.cve)
            if qualys_solution:
                solution_exists = True
                solution_type = qualys_solution.get('solution_type')
                known_fix_reference = qualys_solution.get('reference')
                logger.debug(f"Found Qualys KB solution for QID {vuln.qid}")
        
        # Check 3: Vendor advisories (simulated)
        if not solution_exists:
            vendor_solution = self._check_vendor_advisories(vuln.cve, vuln.os_platform)
            if vendor_solution:
                solution_exists = True
                solution_type = vendor_solution.get('solution_type')
                known_fix_reference = vendor_solution.get('reference')
                logger.debug(f"Found vendor advisory for CVE {vuln.cve}")
        
        # Update vulnerability record
        vuln.solution_exists = solution_exists
        if solution_type:
            vuln.solution_type = SolutionType(solution_type) if isinstance(solution_type, str) else solution_type
        vuln.known_fix_reference = known_fix_reference
        
        if solution_exists:
            vuln.status = VulnerabilityStatus.SOLUTION_DETECTED
        else:
            # Will be handled by ML Solution Prediction Agent
            vuln.status = VulnerabilityStatus.RISK_ASSESSED  # Keep at risk_assessed for ML agent
        
        vuln.updated_at = datetime.utcnow()
        db.commit()
        
        return vuln
    
    def detect_batch(self, vulnerability_ids: List[int], db: Session) -> dict:
        """
        Detect solutions for multiple vulnerabilities
        
        Args:
            vulnerability_ids: List of vulnerability IDs
            db: Database session
            
        Returns:
            Dictionary with detection statistics
        """
        results = {"detected": 0, "not_found": 0, "errors": 0}
        
        for vuln_id in vulnerability_ids:
            try:
                vuln = self.detect_solution(vuln_id, db)
                if vuln.solution_exists:
                    results["detected"] += 1
                else:
                    results["not_found"] += 1
            except Exception as e:
                logger.error(f"Error detecting solution for vulnerability {vuln_id}: {e}")
                results["errors"] += 1
        
        logger.info(f"Solution detection complete: {results}")
        return results
    
    def process_pending_detections(self, db: Session, limit: int = 100) -> dict:
        """
        Process all pending solution detections
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with detection results
        """
        pending = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.status == VulnerabilityStatus.RISK_ASSESSED,
            VulnerabilityRecord.urgent_risk == True
        ).limit(limit).all()
        
        if not pending:
            logger.info("No pending solution detections")
            return {"detected": 0, "not_found": 0, "errors": 0}
        
        vuln_ids = [v.id for v in pending]
        return self.detect_batch(vuln_ids, db)
    
    def _check_qualys_kb(self, qid: str, cve: Optional[str]) -> Optional[dict]:
        """
        Check Qualys Knowledge Base for solution
        
        Note: In production, this should query Qualys API
        
        Args:
            qid: Qualys ID
            cve: CVE identifier
            
        Returns:
            Solution dictionary or None
        """
        # Placeholder implementation
        # In production, make API call to Qualys KB
        
        # Simulate some common solutions
        common_solutions = {
            "QID-12345": {
                "solution_type": SolutionType.PATCH,
                "reference": "Qualys KB: Apply security patch KB123456"
            },
            "QID-67890": {
                "solution_type": SolutionType.CONFIG_CHANGE,
                "reference": "Qualys KB: Update configuration setting X"
            }
        }
        
        return common_solutions.get(qid)
    
    def _check_vendor_advisories(self, cve: Optional[str], os_platform: Optional[str]) -> Optional[dict]:
        """
        Check vendor advisories for solution
        
        Note: In production, query vendor security advisories
        
        Args:
            cve: CVE identifier
            os_platform: OS/platform name
            
        Returns:
            Solution dictionary or None
        """
        # Placeholder implementation
        # In production, query vendor security databases
        
        if not cve:
            return None
        
        # Simulate vendor advisories
        # In production, integrate with:
        # - Microsoft Security Update Guide
        # - Red Hat Security Advisories
        # - Ubuntu Security Notices
        # etc.
        
        return None
