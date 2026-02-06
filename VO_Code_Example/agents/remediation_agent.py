"""
Remediation Orchestrator Agent: Drive remediation lifecycle
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_

from db.models import (
    VulnerabilityRecord, RemediationLog, VulnerabilityStatus
)
from db.session import get_db

logger = logging.getLogger(__name__)


class RemediationOrchestratorAgent:
    """Orchestrates remediation scheduling, execution, and tracking"""
    
    def schedule_remediation(
        self, 
        vulnerability_id: int, 
        scheduled_date: Optional[datetime] = None,
        db: Session = None
    ) -> VulnerabilityRecord:
        """
        Schedule remediation for a vulnerability
        
        Args:
            vulnerability_id: ID of vulnerability
            scheduled_date: When to schedule remediation (default: 7 days from now)
            db: Database session
            
        Returns:
            Updated VulnerabilityRecord
        """
        if db is None:
            with get_db() as db_session:
                return self.schedule_remediation(vulnerability_id, scheduled_date, db_session)
        
        vuln = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id == vulnerability_id
        ).first()
        
        if not vuln:
            raise ValueError(f"Vulnerability {vulnerability_id} not found")
        
        if scheduled_date is None:
            # Default: schedule 7 days from now
            scheduled_date = datetime.utcnow() + timedelta(days=7)
        
        vuln.scheduled_date = scheduled_date
        vuln.status = VulnerabilityStatus.SCHEDULED
        vuln.updated_at = datetime.utcnow()
        
        # Log the scheduling
        log_entry = RemediationLog(
            vulnerability_id=vuln.id,
            action="scheduled",
            status_from=vuln.status,
            status_to=VulnerabilityStatus.SCHEDULED,
            details=f"Scheduled for {scheduled_date.isoformat()}",
            performed_by="RemediationOrchestratorAgent"
        )
        db.add(log_entry)
        
        db.commit()
        
        logger.info(f"Scheduled remediation for vulnerability {vulnerability_id} on {scheduled_date}")
        
        return vuln
    
    def start_remediation(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Mark remediation as started
        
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
        
        vuln.remediation_started = datetime.utcnow()
        vuln.status = VulnerabilityStatus.IN_REMEDIATION
        vuln.updated_at = datetime.utcnow()
        
        # Log the start
        log_entry = RemediationLog(
            vulnerability_id=vuln.id,
            action="remediation_started",
            status_from=vuln.status,
            status_to=VulnerabilityStatus.IN_REMEDIATION,
            details="Remediation execution started",
            performed_by="RemediationOrchestratorAgent"
        )
        db.add(log_entry)
        
        db.commit()
        
        logger.info(f"Started remediation for vulnerability {vulnerability_id}")
        
        return vuln
    
    def complete_remediation(
        self, 
        vulnerability_id: int, 
        fix_details: Optional[str] = None,
        db: Session = None
    ) -> VulnerabilityRecord:
        """
        Mark remediation as completed
        
        Args:
            vulnerability_id: ID of vulnerability
            fix_details: Details about the fix applied
            db: Database session
            
        Returns:
            Updated VulnerabilityRecord
        """
        if db is None:
            with get_db() as db_session:
                return self.complete_remediation(vulnerability_id, fix_details, db_session)
        
        vuln = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.id == vulnerability_id
        ).first()
        
        if not vuln:
            raise ValueError(f"Vulnerability {vulnerability_id} not found")
        
        vuln.remediation_completed = datetime.utcnow()
        vuln.status = VulnerabilityStatus.IN_REMEDIATION  # Will be validated next
        vuln.updated_at = datetime.utcnow()
        
        # Log the completion
        log_entry = RemediationLog(
            vulnerability_id=vuln.id,
            action="remediation_completed",
            status_from=VulnerabilityStatus.IN_REMEDIATION,
            status_to=VulnerabilityStatus.IN_REMEDIATION,
            details=fix_details or "Remediation completed",
            performed_by="RemediationOrchestratorAgent"
        )
        db.add(log_entry)
        
        db.commit()
        
        logger.info(f"Completed remediation for vulnerability {vulnerability_id}")
        
        return vuln
    
    def process_scheduled_remediations(self, db: Session, limit: int = 100) -> Dict:
        """
        Process vulnerabilities that are due for remediation
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with processing statistics
        """
        now = datetime.utcnow()
        
        due_vulns = db.query(VulnerabilityRecord).filter(
            and_(
                VulnerabilityRecord.status == VulnerabilityStatus.SCHEDULED,
                VulnerabilityRecord.scheduled_date <= now
            )
        ).limit(limit).all()
        
        results = {"started": 0, "errors": 0}
        
        for vuln in due_vulns:
            try:
                self.start_remediation(vuln.id, db)
                results["started"] += 1
            except Exception as e:
                logger.error(f"Error starting remediation for {vuln.id}: {e}")
                results["errors"] += 1
        
        logger.info(f"Processed scheduled remediations: {results}")
        
        return results
    
    def check_overdue_remediations(self, db: Session, sla_days: int = 90) -> List[VulnerabilityRecord]:
        """
        Check for overdue remediations that need escalation
        
        Args:
            db: Database session
            sla_days: SLA threshold in days
            
        Returns:
            List of overdue vulnerabilities
        """
        cutoff_date = datetime.utcnow() - timedelta(days=sla_days)
        
        overdue = db.query(VulnerabilityRecord).filter(
            and_(
                VulnerabilityRecord.status.in_([
                    VulnerabilityStatus.SCHEDULED,
                    VulnerabilityStatus.IN_REMEDIATION
                ]),
                VulnerabilityRecord.detected_date <= cutoff_date
            )
        ).all()
        
        if overdue:
            logger.warning(f"Found {len(overdue)} overdue remediations")
            for vuln in overdue:
                # Log escalation
                log_entry = RemediationLog(
                    vulnerability_id=vuln.id,
                    action="escalation",
                    status_from=vuln.status,
                    status_to=vuln.status,
                    details=f"Overdue: {sla_days} days since detection",
                    performed_by="RemediationOrchestratorAgent"
                )
                db.add(log_entry)
            
            db.commit()
        
        return overdue
    
    def route_to_remediation(self, vulnerability_id: int, db: Session) -> VulnerabilityRecord:
        """
        Route vulnerability to remediation scheduling
        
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
        
        if vuln.has_blocker:
            raise ValueError(f"Vulnerability {vulnerability_id} has blocker, cannot route to remediation")
        
        # Schedule remediation
        return self.schedule_remediation(vulnerability_id, db=db)
