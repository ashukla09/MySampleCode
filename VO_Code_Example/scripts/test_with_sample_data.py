"""
Test script to ingest sample vulnerability data
"""
import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.session import init_db, get_db
from agents.ingestion_agent import IngestionAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_ingestion():
    """Test ingestion with sample data"""
    # Initialize database
    logger.info("Initializing database...")
    init_db()
    
    # Load sample data
    sample_data_path = Path(__file__).parent.parent / "sample_data" / "sample_vulnerabilities.json"
    
    if not sample_data_path.exists():
        logger.error(f"Sample data file not found: {sample_data_path}")
        return
    
    logger.info(f"Loading sample data from {sample_data_path}")
    with open(sample_data_path, 'r') as f:
        raw_records = json.load(f)
    
    # Create mock ingestion agent (no actual ServiceNow connection needed)
    ingestion_agent = IngestionAgent(
        servicenow_url="https://mock.service-now.com",
        api_token="mock_token"
    )
    
    # Normalize records
    logger.info("Normalizing records...")
    normalized_records = [ingestion_agent.normalize_record(r) for r in raw_records]
    
    # Ingest records
    logger.info("Ingesting records into database...")
    with get_db() as db:
        created_records = ingestion_agent.ingest(normalized_records, db)
        logger.info(f"Successfully ingested {len(created_records)} vulnerability records")
        
        # Display summary
        for record in created_records:
            logger.info(
                f"  - {record.servicenow_id}: {record.qid} on {record.asset_name} "
                f"(CVSS: {record.cvss_base_score}, Status: {record.status})"
            )


if __name__ == "__main__":
    test_ingestion()
