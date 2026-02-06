"""
Consolidation Agent: Merge new and existing vulnerabilities
"""
import logging
from datetime import datetime
from typing import List, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from db.models import VulnerabilityRecord, VulnerabilityStatus
from db.session import get_db

logger = logging.getLogger(__name__)


class ConsolidationAgent:
    """Consolidates new and existing vulnerabilities for blocker analysis"""
    
    def consolidate(self, db: Session, limit: int = 1000) -> Dict:
        """
        Consolidate vulnerabilities by asset, application, owner
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with consolidation statistics
        """
        # Get records ready for consolidation
        # These are records that have been through solution detection/prediction
        ready_records = db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.status.in_([
                VulnerabilityStatus.SOLUTION_DETECTED,
                VulnerabilityStatus.SOLUTION_PREDICTED,
                VulnerabilityStatus.UNRESOLVED
            ])
        ).limit(limit).all()
        
        if not ready_records:
            logger.info("No records ready for consolidation")
            return {"consolidated": 0, "by_asset": 0, "by_owner": 0}
        
        # Group by asset
        asset_groups = {}
        owner_groups = {}
        
        for vuln in ready_records:
            # Group by asset
            asset_key = vuln.asset_id
            if asset_key not in asset_groups:
                asset_groups[asset_key] = []
            asset_groups[asset_key].append(vuln)
            
            # Group by owner
            if vuln.owner:
                owner_key = vuln.owner
                if owner_key not in owner_groups:
                    owner_groups[owner_key] = []
                owner_groups[owner_key].append(vuln)
        
        # Update status to consolidated
        for vuln in ready_records:
            vuln.status = VulnerabilityStatus.CONSOLIDATED
            vuln.updated_at = datetime.utcnow()
        
        db.commit()
        
        stats = {
            "consolidated": len(ready_records),
            "by_asset": len(asset_groups),
            "by_owner": len(owner_groups),
            "asset_groups": {k: len(v) for k, v in asset_groups.items()},
            "owner_groups": {k: len(v) for k, v in owner_groups.items()}
        }
        
        logger.info(f"Consolidation complete: {stats}")
        
        return stats
    
    def get_consolidated_by_asset(self, asset_id: str, db: Session) -> List[VulnerabilityRecord]:
        """Get all consolidated vulnerabilities for an asset"""
        return db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.asset_id == asset_id,
            VulnerabilityRecord.status == VulnerabilityStatus.CONSOLIDATED
        ).all()
    
    def get_consolidated_by_owner(self, owner: str, db: Session) -> List[VulnerabilityRecord]:
        """Get all consolidated vulnerabilities for an owner"""
        return db.query(VulnerabilityRecord).filter(
            VulnerabilityRecord.owner == owner,
            VulnerabilityRecord.status == VulnerabilityStatus.CONSOLIDATED
        ).all()
    
    def process_pending_consolidations(self, db: Session, limit: int = 1000) -> Dict:
        """
        Process all pending consolidations
        
        Args:
            db: Database session
            limit: Maximum number of records to process
            
        Returns:
            Dictionary with consolidation results
        """
        return self.consolidate(db, limit=limit)
