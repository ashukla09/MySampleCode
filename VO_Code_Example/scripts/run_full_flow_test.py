"""
Test script to run the complete flow with sample data
"""
import os
import sys
import json
import logging
import csv
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.session import init_db, get_db
from db.models import (
    HistoricalFix, RemediationLog, UnresolvedCase, MLModelVersion,
    VulnerabilityRecord, SolutionType, VulnerabilityStatus, BlockerType, BlockerRecord
)
from agents.ingestion_agent import IngestionAgent
from agents.classification_agent import ClassificationAgent
from agents.risk_agent import RiskAssessmentAgent
from agents.solution_detection_agent import SolutionDetectionAgent
from agents.ml_solution_agent import MLSolutionAgent
from agents.consolidation_agent import ConsolidationAgent
from agents.blocker_agent import BlockerDetectionAgent
from agents.remediation_agent import RemediationOrchestratorAgent
from agents.validation_agent import ValidationAgent

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def populate_ml_model_versions():
    """Populate ML model versions"""
    with get_db() as db:
        existing = db.query(MLModelVersion).count()
        if existing > 0:
            return
        
        models = [
            {
                "model_name": "risk_model",
                "version": "1.0.0",
                "model_path": "models/risk_model.joblib",
                "accuracy": 0.909,
                "precision": 0.95,
                "recall": 0.90,
                "f1_score": 0.92,
                "training_date": datetime.utcnow() - timedelta(hours=2),
                "is_active": True,
                "model_metadata": {"features": ["cvss_base_score", "exploitability"], "training_samples": 31}
            },
            {
                "model_name": "solution_model",
                "version": "1.0.0",
                "model_path": "models/solution_model.joblib",
                "accuracy": 1.0,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0,
                "training_date": datetime.utcnow() - timedelta(hours=2),
                "is_active": True,
                "model_metadata": {"features": ["qid", "cve"], "training_samples": 30}
            },
            {
                "model_name": "blocker_model",
                "version": "1.0.0",
                "model_path": "models/blocker_model.joblib",
                "accuracy": 1.0,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0,
                "training_date": datetime.utcnow() - timedelta(hours=2),
                "is_active": True,
                "model_metadata": {"features": ["owner_mttr_days"], "training_samples": 42}
            }
        ]
        
        for model_data in models:
            model = MLModelVersion(**model_data)
            db.add(model)
        db.commit()
        logger.info(f"✓ Populated {len(models)} ML model versions")


def populate_historical_fixes():
    """Populate historical fixes from training data"""
    with get_db() as db:
        existing = db.query(HistoricalFix).count()
        if existing > 0:
            return
        
        training_file = Path(__file__).parent.parent / "sample_data" / "training_solution_data.csv"
        if not training_file.exists():
            logger.warning(f"Training file not found: {training_file}")
            return
        
        fixes = []
        base_date = datetime.utcnow() - timedelta(days=90)
        
        with open(training_file, 'r') as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                fix = HistoricalFix(
                    qid=row.get('qid', ''),
                    cve=row.get('cve', ''),
                    asset_type=row.get('asset_type', ''),
                    os_platform=row.get('os_platform', ''),
                    solution_type=SolutionType(row.get('solution_type', 'patch')),
                    fix_details=f"Resolved via {row.get('solution_type')}",
                    time_to_fix_hours=float(row.get('time_to_fix_avg', 0)),
                    success=True,
                    created_at=base_date + timedelta(days=idx)
                )
                fixes.append(fix)
                db.add(fix)
        
        db.commit()
        logger.info(f"✓ Populated {len(fixes)} historical fixes")


def populate_remediation_logs():
    """Create remediation logs for workflow progression"""
    with get_db() as db:
        existing = db.query(RemediationLog).count()
        if existing > 0:
            return
        
        vulnerabilities = db.query(VulnerabilityRecord).all()
        base_date = datetime.utcnow()
        
        workflow_steps = [
            ("INGESTED", "Vulnerability ingested from ServiceNow", None, VulnerabilityStatus.INGESTED),
            ("CLASSIFIED", "Classified as new vulnerability", VulnerabilityStatus.INGESTED, VulnerabilityStatus.CLASSIFIED),
            ("RISK_ASSESSED", "Risk score calculated via ML model", VulnerabilityStatus.CLASSIFIED, VulnerabilityStatus.RISK_ASSESSED),
            ("SOLUTION_DETECTED", "Solution detection completed", VulnerabilityStatus.RISK_ASSESSED, VulnerabilityStatus.SOLUTION_DETECTED),
        ]
        
        logs = []
        for vuln in vulnerabilities:
            for step_idx, (action, details, status_from, status_to) in enumerate(workflow_steps):
                log = RemediationLog(
                    vulnerability_id=vuln.id,
                    action=action,
                    status_from=status_from,
                    status_to=status_to,
                    details=details,
                    performed_by="orchestrator",
                    created_at=base_date - timedelta(hours=len(workflow_steps)-step_idx-1)
                )
                logs.append(log)
                db.add(log)
            
            # Add escalation for high CVSS
            if vuln.cvss_base_score >= 9:
                log = RemediationLog(
                    vulnerability_id=vuln.id,
                    action="ESCALATED",
                    status_from=VulnerabilityStatus.SOLUTION_DETECTED,
                    status_to=VulnerabilityStatus.SCHEDULED,
                    details="Critical severity - escalated for immediate remediation",
                    performed_by="risk_agent",
                    created_at=base_date
                )
                logs.append(log)
                db.add(log)
        
        db.commit()
        logger.info(f"✓ Created {len(logs)} remediation logs")


def populate_unresolved_cases():
    """Create unresolved cases based on vulnerability characteristics"""
    with get_db() as db:
        existing = db.query(UnresolvedCase).count()
        if existing > 0:
            return
        
        vulnerabilities = db.query(VulnerabilityRecord).all()
        cases = []
        for idx, vuln in enumerate(vulnerabilities):
            if idx % 3 == 0 and vuln.asset_criticality == "Critical":
                case = UnresolvedCase(
                    vulnerability_id=vuln.id,
                    reason="Dependency_Blocker",
                    details=f"Blocked: {vuln.asset_name} has critical production dependencies",
                    escalation_required=True,
                    created_at=vuln.created_at + timedelta(hours=2)
                )
                cases.append(case)
                db.add(case)
            
            elif idx % 5 == 0 and vuln.environment == "Production":
                case = UnresolvedCase(
                    vulnerability_id=vuln.id,
                    reason="Resource_Constraint",
                    details=f"Limited patching window for production {vuln.asset_name}",
                    escalation_required=False,
                    created_at=vuln.created_at + timedelta(hours=3)
                )
                cases.append(case)
                db.add(case)
        
        db.commit()
        if cases:
            logger.info(f"✓ Created {len(cases)} unresolved cases")



def run_full_flow_test():
    """Run complete flow with sample data"""
    logger.info("=" * 60)
    logger.info("Starting Full Vulnerability Remediation Flow Test")
    logger.info("=" * 60)
    
    # Clear any existing data first
    logger.info("\n[0/9] Clearing existing data...")
    with get_db() as db:
        for model in [RemediationLog, UnresolvedCase, HistoricalFix, BlockerRecord, VulnerabilityRecord, MLModelVersion]:
            count = db.query(model).delete()
            if count > 0:
                logger.info(f"  Cleared {count} records from {model.__tablename__}")
        db.commit()
    
    # Step 1: Initialize database
    logger.info("\n[1/9] Initializing database...")
    init_db()
    
    # Step 2: Load and ingest sample data
    logger.info("\n[2/9] Loading and ingesting sample data...")
    sample_data_path = Path(__file__).parent.parent / "sample_data" / "sample_vulnerabilities.json"
    
    with open(sample_data_path, 'r') as f:
        raw_records = json.load(f)
    
    ingestion_agent = IngestionAgent(
        servicenow_url="https://mock.service-now.com",
        api_token="mock_token"
    )
    
    normalized_records = [ingestion_agent.normalize_record(r) for r in raw_records]
    
    with get_db() as db:
        created_records = ingestion_agent.ingest(normalized_records, db)
        logger.info(f"✓ Ingested {len(created_records)} vulnerabilities")
    
    # Step 3: Classification
    logger.info("\n[3/9] Classifying vulnerabilities (new vs existing)...")
    classification_agent = ClassificationAgent()
    with get_db() as db:
        results = classification_agent.process_pending_classifications(db)
        logger.info(f"✓ Classified: {results['new']} new, {results['existing']} existing")
    
    # Step 4: Risk Assessment
    logger.info("\n[4/9] Assessing risk...")
    risk_agent = RiskAssessmentAgent()
    with get_db() as db:
        results = risk_agent.process_pending_assessments(db)
        logger.info(f"✓ Assessed: {results['assessed']} vulnerabilities, {results['urgent']} urgent")
    
    # Step 5: Solution Detection
    logger.info("\n[5/9] Detecting solutions...")
    solution_agent = SolutionDetectionAgent()
    with get_db() as db:
        results = solution_agent.process_pending_detections(db)
        logger.info(f"✓ Solutions detected: {results['detected']}, Not found: {results['not_found']}")
    
    # Step 6: ML Solution Prediction
    logger.info("\n[6/9] Predicting solutions with ML...")
    ml_solution_agent = MLSolutionAgent()
    with get_db() as db:
        results = ml_solution_agent.process_pending_predictions(db)
        logger.info(f"✓ Predicted: {results['predicted']}, Unresolved: {results['unresolved']}")
    
    # Step 7: Consolidation
    logger.info("\n[7/9] Consolidating vulnerabilities...")
    consolidation_agent = ConsolidationAgent()
    with get_db() as db:
        results = consolidation_agent.process_pending_consolidations(db)
        logger.info(f"✓ Consolidated: {results['consolidated']} vulnerabilities")
    
    # Step 8: Blocker Detection
    logger.info("\n[8/9] Detecting blockers...")
    blocker_agent = BlockerDetectionAgent()
    with get_db() as db:
        results = blocker_agent.process_pending_detections(db)
        logger.info(f"✓ Blockers detected: {results['detected']}, No blocker: {results['no_blocker']}")
    
    # Step 9: Display final summary
    logger.info("\n[9/9] Final Summary")
    logger.info("=" * 60)
    with get_db() as db:
        from sqlalchemy import func
        
        # Populate supporting tables
        logger.info("\nPopulating supporting tables...")
        populate_ml_model_versions()
        populate_historical_fixes()
        populate_remediation_logs()
        populate_unresolved_cases()
        
        # Display comprehensive summary
        total = db.query(func.count(VulnerabilityRecord.id)).scalar()
        by_status = db.query(
            VulnerabilityRecord.status,
            func.count(VulnerabilityRecord.id)
        ).group_by(VulnerabilityRecord.status).all()
        
        logger.info(f"\n{'='*60}")
        logger.info("VULNERABILITY STATISTICS")
        logger.info(f"{'='*60}")
        logger.info(f"Total vulnerabilities: {total}")
        logger.info("\nBy Status:")
        for status, count in by_status:
            logger.info(f"  {status.value}: {count}")
        
        urgent = db.query(func.count(VulnerabilityRecord.id)).filter(
            VulnerabilityRecord.urgent_risk == True
        ).scalar()
        logger.info(f"\nUrgent risk vulnerabilities: {urgent}")
        
        blockers = db.query(func.count(VulnerabilityRecord.id)).filter(
            VulnerabilityRecord.has_blocker == True
        ).scalar()
        logger.info(f"Vulnerabilities with blockers: {blockers}")
        
        # Database population summary
        logger.info(f"\n{'='*60}")
        logger.info("DATABASE POPULATION SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"  vulnerability_records: {db.query(VulnerabilityRecord).count()}")
        logger.info(f"  ml_model_versions: {db.query(MLModelVersion).count()}")
        logger.info(f"  historical_fixes: {db.query(HistoricalFix).count()}")
        logger.info(f"  remediation_logs: {db.query(RemediationLog).count()}")
        logger.info(f"  unresolved_cases: {db.query(UnresolvedCase).count()}")
    
    logger.info("\n" + "=" * 60)
    logger.info("Flow test completed successfully!")
    logger.info("=" * 60)


if __name__ == "__main__":
    run_full_flow_test()
