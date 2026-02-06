"""
Ingestion Agent: Entry point for pulling vulnerability data from ServiceNow/Qualys
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional
import hashlib
import requests
from sqlalchemy.orm import Session

from db.models import VulnerabilityRecord, VulnerabilityStatus
from db.session import get_db

logger = logging.getLogger(__name__)


class IngestionAgent:
    """Handles ingestion of vulnerability data from ServiceNow Qualys VR"""
    
    def __init__(self, servicenow_url: str, api_token: str):
        self.servicenow_url = servicenow_url
        self.api_token = api_token
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }
    
    def fetch_vulnerabilities(
        self, 
        since: Optional[datetime] = None,
        limit: int = 1000
    ) -> List[Dict]:
        """
        Fetch vulnerability records from ServiceNow API
        
        Args:
            since: Only fetch records updated since this datetime
            limit: Maximum number of records to fetch
            
        Returns:
            List of vulnerability records
        """
        try:
            url = f"{self.servicenow_url}/api/now/table/sn_vul_vulnerable_item"
            params = {
                "sysparm_limit": limit,
                "sysparm_display_value": "true"
            }
            
            if since:
                params["sysparm_query"] = f"sys_updated_on>={since.isoformat()}"
            
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            
            data = response.json()
            records = data.get("result", [])
            
            logger.info(f"Fetched {len(records)} vulnerability records from ServiceNow")
            return records
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching vulnerabilities: {e}")
            raise
    
    def normalize_record(self, raw_record: Dict) -> Dict:
        """
        Normalize ServiceNow record to internal format
        
        Args:
            raw_record: Raw record from ServiceNow API
            
        Returns:
            Normalized record dictionary
        """
        # Extract common fields (adjust based on actual ServiceNow schema)
        normalized = {
            "servicenow_id": raw_record.get("sys_id", ""),
            "qid": raw_record.get("u_qid", "") or raw_record.get("qid", ""),
            "cve": raw_record.get("u_cve", "") or raw_record.get("cve", ""),
            "asset_id": raw_record.get("u_asset_id", "") or raw_record.get("asset_id", ""),
            "asset_name": raw_record.get("u_asset_name", "") or raw_record.get("asset_name", ""),
            "asset_type": raw_record.get("u_asset_type", "") or raw_record.get("asset_type", ""),
            "os_platform": raw_record.get("u_os_platform", "") or raw_record.get("os_platform", ""),
            "environment": raw_record.get("u_environment", "") or raw_record.get("environment", ""),
            "port": str(raw_record.get("u_port", "")) or str(raw_record.get("port", "")),
            "protocol": raw_record.get("u_protocol", "") or raw_record.get("protocol", ""),
            "severity": raw_record.get("u_severity", "") or raw_record.get("severity", ""),
            "cvss_base_score": self._parse_float(raw_record.get("u_cvss_base_score") or raw_record.get("cvss_base_score")),
            "cvss_vector": raw_record.get("u_cvss_vector", "") or raw_record.get("cvss_vector", ""),
            "vulnerability_category": raw_record.get("u_category", "") or raw_record.get("category", ""),
            "exploitability": raw_record.get("u_exploitability", "") or raw_record.get("exploitability", ""),
            "internet_facing": self._parse_bool(raw_record.get("u_internet_facing") or raw_record.get("internet_facing")),
            "asset_criticality": raw_record.get("u_criticality", "") or raw_record.get("criticality", ""),
            "detected_date": self._parse_datetime(raw_record.get("u_detected_date") or raw_record.get("detected_date") or raw_record.get("sys_created_on")),
            "owner": raw_record.get("u_owner", "") or raw_record.get("owner", ""),
        }
        
        return normalized
    
    def generate_fingerprint(self, asset_id: str, qid: str, port: str, protocol: str) -> str:
        """Generate unique fingerprint for vulnerability"""
        fingerprint_string = f"{asset_id}|{qid}|{port}|{protocol}"
        return hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    def ingest(self, records: List[Dict], db: Session) -> List[VulnerabilityRecord]:
        """
        Ingest and persist vulnerability records
        
        Args:
            records: List of normalized vulnerability records
            db: Database session
            
        Returns:
            List of created VulnerabilityRecord objects
        """
        created_records = []
        
        for record_data in records:
            try:
                # Check if record already exists
                existing = db.query(VulnerabilityRecord).filter(
                    VulnerabilityRecord.servicenow_id == record_data["servicenow_id"]
                ).first()
                
                if existing:
                    logger.debug(f"Record {record_data['servicenow_id']} already exists, skipping")
                    continue
                
                # Generate fingerprint
                fingerprint = self.generate_fingerprint(
                    record_data["asset_id"],
                    record_data["qid"],
                    record_data["port"],
                    record_data["protocol"]
                )
                
                # Create vulnerability record
                vuln_record = VulnerabilityRecord(
                    **record_data,
                    fingerprint=fingerprint,
                    status=VulnerabilityStatus.INGESTED,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                
                db.add(vuln_record)
                created_records.append(vuln_record)
                
            except Exception as e:
                logger.error(f"Error ingesting record {record_data.get('servicenow_id')}: {e}")
                continue
        
        db.commit()
        logger.info(f"Ingested {len(created_records)} new vulnerability records")
        
        return created_records
    
    def process_incremental_load(self, since: Optional[datetime] = None) -> int:
        """
        Process incremental load from ServiceNow
        
        Args:
            since: Only process records updated since this datetime
            
        Returns:
            Number of records ingested
        """
        with get_db() as db:
            raw_records = self.fetch_vulnerabilities(since=since)
            normalized_records = [self.normalize_record(r) for r in raw_records]
            created_records = self.ingest(normalized_records, db)
            return len(created_records)
    
    @staticmethod
    def _parse_float(value) -> Optional[float]:
        """Parse float value safely"""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def _parse_bool(value) -> bool:
        """Parse boolean value safely"""
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "1", "yes", "y")
        return bool(value)
    
    @staticmethod
    def _parse_datetime(value) -> datetime:
        """Parse datetime value safely"""
        if isinstance(value, datetime):
            return value
        if value is None:
            return datetime.utcnow()
        
        # Try parsing ISO format
        try:
            if isinstance(value, str):
                # Handle ServiceNow datetime format
                if "T" in value:
                    return datetime.fromisoformat(value.replace("Z", "+00:00"))
                return datetime.fromisoformat(value)
        except (ValueError, AttributeError):
            pass
        
        return datetime.utcnow()
