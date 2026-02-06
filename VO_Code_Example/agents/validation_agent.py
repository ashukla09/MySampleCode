"""
Validation Agent: Validate remediation success
"""
import logging
import requests
from datetime import datetime
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_

from db.models import (
    VulnerabilityRecord, RemediationLog, VulnerabilityStatus, HistoricalFix
)
from db.session import get_db

logger = logging.getLogger(__name__)


class ValidationAgent:
    """Validates remediation success via rescans and updates ServiceNow"""
    
    def __init__(self, servicenow_url: str, api_token: str, qualys_url: str = None):
        self.servicenow_url = servicenow_url
        self.api_token = api_token
        self.qualys_url = qualys_url
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }
    
    def validate_remediation(
        self, 
        vulnerability_id: int, 
        trigger_rescan: bool = True,
        db: Session = None
    ) -> VulnerabilityRecord:
        """
        Validate that remediation was successful
        
        Args:
            vulnerability_id: ID of vulnerability
            trigger_rescan: Whether to trigger Qualys rescan
            db: Database session
            
        Returns:
            Updated VulnerabilityRecord
        """
        if db is None:
            with get_db() as db_session:
                return self.validate_remediation(vulnerability_id, trigger_rescan, db_session)
        
        vuln = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id == vulnerability_id
        ).first()
        
        if not vuln:
            raise ValueError(f"Vulnerability {vulnerability_id} not found")
        
        if vuln.status != VulnerabilityStatus.IN_REMEDIATION:
            logger.warning(f"Vulnerability {vulnerability_id} not in remediation status")
            return vuln
        
        # Trigger rescan if requested
        if trigger_rescan:
            rescan_success = self._trigger_qualys_rescan(vuln.asset_id, vuln.qid)
            if not rescan_success:
                logger.warning(f"Failed to trigger rescan for vulnerability {vulnerability_id}")
        
        # Check if vulnerability still exists (simplified - in production, query Qualys API)
        vulnerability_closed = self._check_vulnerability_status(vuln)
        
        if vulnerability_closed:
            # Remediation successful
            vuln.validation_date = datetime.utcnow()
            vuln.status = VulnerabilityStatus.VALIDATED
            
            # Create historical fix record for ML training
            if vuln.remediation_started and vuln.remediation_completed:
                time_to_fix = (vuln.remediation_completed - vuln.remediation_started).total_seconds() / 3600
            else:
                time_to_fix = None
            
            from db.models import SolutionType
            solution_type = vuln.solution_type or vuln.predicted_solution_type or SolutionType.PATCH
            
            historical_fix = HistoricalFix(
                vulnerability_id=vuln.id,
                qid=vuln.qid,
                cve=vuln.cve,
                asset_type=vuln.asset_type,
                os_platform=vuln.os_platform,
                solution_type=solution_type,
                fix_details=vuln.known_fix_reference,
                time_to_fix_hours=time_to_fix,
                success=True
            )
            db.add(historical_fix)
            
            # Update ServiceNow
            self._update_servicenow_status(vuln, "closed")
            
            # Log validation
            log_entry = RemediationLog(
                vulnerability_id=vuln.id,
                action="validated",
                status_from=VulnerabilityStatus.IN_REMEDIATION,
                status_to=VulnerabilityStatus.VALIDATED,
                details="Remediation validated successfully",
                performed_by="ValidationAgent"
            )
            db.add(log_entry)
            
            logger.info(f"Validated remediation for vulnerability {vulnerability_id}")
        else:
            # Remediation failed or incomplete
            logger.warning(f"Remediation validation failed for vulnerability {vulnerability_id}")
            # Could reopen or escalate here
        
        vuln.updated_at = datetime.utcnow()
        db.commit()
        
        return vuln
    
    def validate_batch(
        self, 
        vulnerability_ids: List[int], 
        trigger_rescan: bool = True,
        db: Session = None
    ) -> Dict:
        """
        Validate multiple remediations
        
        Args:
            vulnerability_ids: List of vulnerability IDs
            trigger_rescan: Whether to trigger rescans
            db: Database session
            
        Returns:
            Dictionary with validation statistics
        """
        if db is None:
            with get_db() as db_session:
                return self.validate_batch(vulnerability_ids, trigger_rescan, db_session)
        
        results = {"validated": 0, "failed": 0, "errors": 0}
        
        for vuln_id in vulnerability_ids:
            try:
                vuln = self.validate_remediation(vuln_id, trigger_rescan, db)
                if vuln.status == VulnerabilityStatus.VALIDATED:
                    results["validated"] += 1
                else:
                    results["failed"] += 1
            except Exception as e:
                logger.error(f"Error validating vulnerability {vuln_id}: {e}")
                results["errors"] += 1
        
        logger.info(f"Validation batch complete: {results}")
        
        return results
    
    def process_pending_validations(self, db: Session, limit: int = 100) -> Dict:
        """
        Process all pending validations
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with validation results
        """
        pending = db.query(VulnerabilityRecord).filter(
            and_(
                VulnerabilityRecord.status == VulnerabilityStatus.IN_REMEDIATION,
                VulnerabilityRecord.remediation_completed.isnot(None)
            )
        ).limit(limit).all()
        
        if not pending:
            logger.info("No pending validations")
            return {"validated": 0, "failed": 0, "errors": 0}
        
        vuln_ids = [v.id for v in pending]
        return self.validate_batch(vuln_ids, trigger_rescan=True, db=db)
    
    def _trigger_qualys_rescan(self, asset_id: str, qid: str) -> bool:
        """
        Trigger Qualys rescan for asset
        
        Note: In production, call Qualys API
        
        Args:
            asset_id: Asset identifier
            qid: Qualys ID
            
        Returns:
            True if rescan triggered successfully
        """
        # Placeholder implementation
        # In production, make API call to Qualys to trigger rescan
        logger.debug(f"Triggering Qualys rescan for asset {asset_id}, QID {qid}")
        return True
    
    def _check_vulnerability_status(self, vuln: VulnerabilityRecord) -> bool:
        """
        Check if vulnerability still exists in Qualys
        
        Note: In production, query Qualys API
        
        Args:
            vuln: Vulnerability record
            
        Returns:
            True if vulnerability is closed/resolved
        """
        # Placeholder implementation
        # In production, query Qualys API to check if QID still exists for asset
        
        # For MVP, assume remediation was successful if completed
        # In production, this should query actual Qualys data
        return vuln.remediation_completed is not None
    
    def _update_servicenow_status(self, vuln: VulnerabilityRecord, status: str):
        """
        Update ServiceNow record status
        
        Args:
            vuln: Vulnerability record
            status: New status (e.g., "closed", "resolved")
        """
        try:
            url = f"{self.servicenow_url}/api/now/table/sn_vul_vulnerable_item/{vuln.servicenow_id}"
            data = {
                "state": status,
                "u_remediation_status": "validated"
            }
            
            response = requests.patch(url, headers=self.headers, json=data)
            response.raise_for_status()
            
            logger.debug(f"Updated ServiceNow record {vuln.servicenow_id} to status {status}")
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error updating ServiceNow status: {e}")
