"""
Master test script - supports both CSV and Database workflows
"""
import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.csv_store import CSVDataStore
from agents.ingestion_agent import IngestionAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_workflow():
    """
    Main test workflow using CSV data store
    This doesn't require SQL Server or any external database
    """
    # Initialize CSV store
    logger.info("Initializing CSV data store (no database required)...")
    csv_store = CSVDataStore(data_dir="data")
    csv_store.clear_all()  # Clear old data
    
    # Load sample data
    sample_data_path = Path(__file__).parent.parent / "sample_data" / "sample_vulnerabilities.json"
    
    if not sample_data_path.exists():
        logger.error(f"Sample data file not found: {sample_data_path}")
        return
    
    logger.info(f"Loading sample data from {sample_data_path}")
    with open(sample_data_path, 'r') as f:
        raw_records = json.load(f)
    
    # Create ingestion agent
    ingestion_agent = IngestionAgent(
        servicenow_url="https://mock.service-now.com",
        api_token="mock_token"
    )
    
    # Normalize records
    logger.info("Normalizing records...")
    normalized_records = [ingestion_agent.normalize_record(r) for r in raw_records]
    
    # Store records in CSV
    logger.info("Storing records to CSV...")
    created_records = []
    for record in normalized_records:
        csv_record = {
            'servicenow_id': record.get('servicenow_id', ''),
            'qid': record.get('qid', ''),
            'cve': record.get('cve', ''),
            'asset_id': record.get('asset_id', ''),
            'asset_name': record.get('asset_name', ''),
            'asset_type': record.get('asset_type', ''),
            'os_platform': record.get('os_platform', ''),
            'environment': record.get('environment', ''),
            'port': record.get('port', ''),
            'protocol': record.get('protocol', ''),
            'severity': record.get('severity', ''),
            'cvss_base_score': str(record.get('cvss_base_score', '')),
            'cvss_vector': record.get('cvss_vector', ''),
            'category': record.get('vulnerability_category', ''),
            'exploitability': record.get('exploitability', ''),
            'internet_facing': str(record.get('internet_facing', '')),
            'criticality': record.get('asset_criticality', ''),
            'detected_date': record.get('detected_date', ''),
            'owner': record.get('owner', ''),
            'status': 'INGESTED',
            'created_date': datetime.now().isoformat()
        }
        csv_store.store_vulnerability(csv_record)
        created_records.append(record)
    
    logger.info(f"Successfully stored {len(created_records)} vulnerability records to CSV")
    
    # Display summary
    logger.info("\nStored Vulnerabilities:")
    for record in created_records:
        logger.info(
            f"  ✓ {record.get('servicenow_id')}: {record.get('qid')} on {record.get('asset_name')} "
            f"(CVSS: {record.get('cvss_base_score')}, Status: INGESTED)"
        )
    
    # Export to JSON
    logger.info("\nExporting data to JSON...")
    csv_store.export_to_json("data/export.json")
    logger.info("✓ Data exported to data/export.json")
    
    # Display file locations
    logger.info("\n✓ CSV Data Files Created:")
    logger.info(f"  • Vulnerabilities: {csv_store.vulnerabilities_file}")
    logger.info(f"  • Risks: {csv_store.risks_file}")
    logger.info(f"  • Solutions: {csv_store.solutions_file}")
    logger.info(f"  • Blockers: {csv_store.blockers_file}")
    
    logger.info("\n✓ Workflow completed successfully!")
    logger.info("   No database server required. All data stored in CSV files.")


if __name__ == "__main__":
    test_workflow()
