"""
SQL Server database models for Vulnerability Remediation Platform
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, 
    ForeignKey, Index, JSON, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


class VulnerabilityStatus(str, enum.Enum):
    """Vulnerability processing status"""
    INGESTED = "ingested"
    CLASSIFIED = "classified"
    RISK_ASSESSED = "risk_assessed"
    SOLUTION_DETECTED = "solution_detected"
    SOLUTION_PREDICTED = "solution_predicted"
    CONSOLIDATED = "consolidated"
    BLOCKER_DETECTED = "blocker_detected"
    SCHEDULED = "scheduled"
    IN_REMEDIATION = "in_remediation"
    VALIDATED = "validated"
    CLOSED = "closed"
    UNRESOLVED = "unresolved"


class SolutionType(str, enum.Enum):
    """Remediation solution types"""
    PATCH = "patch"
    CONFIG_CHANGE = "config_change"
    UPGRADE = "upgrade"
    COMPENSATING_CONTROL = "compensating_control"
    EXCEPTION = "exception"
    UNKNOWN = "unknown"


class BlockerType(str, enum.Enum):
    """Types of remediation blockers"""
    DEPENDENCY = "dependency"
    OWNERSHIP = "ownership"
    TECHNICAL = "technical"
    RESOURCE = "resource"
    NONE = "none"


class VulnerabilityRecord(Base):
    """Main vulnerability record table"""
    __tablename__ = "vulnerability_records"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # ServiceNow/Qualys identifiers
    servicenow_id = Column(String(100), unique=True, nullable=False, index=True)
    qid = Column(String(50), nullable=False, index=True)
    cve = Column(String(50), index=True)
    
    # Asset information
    asset_id = Column(String(100), nullable=False, index=True)
    asset_type = Column(String(50))  # VM, container, DB, app
    asset_name = Column(String(255))
    os_platform = Column(String(100))
    environment = Column(String(50))  # Prod, Non-prod
    
    # Vulnerability details
    port = Column(String(20))
    protocol = Column(String(20))
    severity = Column(String(20))
    cvss_base_score = Column(Float)
    cvss_vector = Column(String(255))
    vulnerability_category = Column(String(100))
    exploitability = Column(String(50))
    internet_facing = Column(Boolean, default=False)
    asset_criticality = Column(String(50))
    
    # Classification
    is_new = Column(Boolean)
    fingerprint = Column(String(255), index=True)  # Asset ID + QID + Port + Protocol hash
    first_seen = Column(DateTime)
    
    # Risk assessment
    urgent_risk = Column(Boolean, default=False)
    risk_score = Column(Float)  # 0-100
    
    # Solution information
    solution_exists = Column(Boolean)
    solution_type = Column(SQLEnum(SolutionType))
    known_fix_reference = Column(Text)
    predicted_solution_type = Column(SQLEnum(SolutionType))
    prediction_confidence = Column(Float)  # 0-1
    
    # Blocker information
    has_blocker = Column(Boolean, default=False)
    blocker_type = Column(SQLEnum(BlockerType))
    blocker_details = Column(Text)
    
    # Remediation tracking
    owner = Column(String(100))
    status = Column(SQLEnum(VulnerabilityStatus), default=VulnerabilityStatus.INGESTED, index=True)
    scheduled_date = Column(DateTime)
    remediation_started = Column(DateTime)
    remediation_completed = Column(DateTime)
    validation_date = Column(DateTime)
    
    # Timestamps
    detected_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    historical_fixes = relationship("HistoricalFix", back_populates="vulnerability")
    blocker_records = relationship("BlockerRecord", back_populates="vulnerability")
    remediation_logs = relationship("RemediationLog", back_populates="vulnerability")
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_asset_qid_port', 'asset_id', 'qid', 'port'),
        Index('idx_status_urgent', 'status', 'urgent_risk'),
        Index('idx_detected_date', 'detected_date'),
    )


class HistoricalFix(Base):
    """Historical remediation fixes for ML training"""
    __tablename__ = "historical_fixes"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    vulnerability_id = Column(Integer, ForeignKey("vulnerability_records.id"))
    
    qid = Column(String(50), nullable=False, index=True)
    cve = Column(String(50))
    asset_type = Column(String(50))
    os_platform = Column(String(100))
    
    solution_type = Column(SQLEnum(SolutionType), nullable=False)
    fix_details = Column(Text)
    time_to_fix_hours = Column(Float)
    success = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    vulnerability = relationship("VulnerabilityRecord", back_populates="historical_fixes")


class BlockerRecord(Base):
    """Records of detected blockers"""
    __tablename__ = "blocker_records"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    vulnerability_id = Column(Integer, ForeignKey("vulnerability_records.id"), nullable=False)
    
    blocker_type = Column(SQLEnum(BlockerType), nullable=False)
    blocker_details = Column(Text)
    blocker_probability = Column(Float)  # ML prediction confidence
    
    # Blocker context
    owner_mttr_days = Column(Float)  # Mean time to remediate
    reopen_count = Column(Integer, default=0)
    dependency_count = Column(Integer, default=0)
    days_since_detection = Column(Integer)
    previous_sla_breaches = Column(Integer, default=0)
    
    resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime)
    resolved_by = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    vulnerability = relationship("VulnerabilityRecord", back_populates="blocker_records")


class RemediationLog(Base):
    """Log of remediation actions and status changes"""
    __tablename__ = "remediation_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    vulnerability_id = Column(Integer, ForeignKey("vulnerability_records.id"), nullable=False)
    
    action = Column(String(100), nullable=False)
    status_from = Column(SQLEnum(VulnerabilityStatus))
    status_to = Column(SQLEnum(VulnerabilityStatus))
    details = Column(Text)
    performed_by = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    vulnerability = relationship("VulnerabilityRecord", back_populates="remediation_logs")


class UnresolvedCase(Base):
    """Cases that couldn't be resolved automatically"""
    __tablename__ = "unresolved_cases"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    vulnerability_id = Column(Integer, ForeignKey("vulnerability_records.id"), nullable=False)
    
    reason = Column(String(255), nullable=False)  # No solution, no prediction, blocker, etc.
    details = Column(Text)
    escalation_required = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime)
    
    # Relationship
    vulnerability = relationship("VulnerabilityRecord")


class MLModelVersion(Base):
    """Track ML model versions and performance"""
    __tablename__ = "ml_model_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False)  # solution_model, blocker_model, risk_model
    version = Column(String(50), nullable=False)
    model_path = Column(String(500))
    
    accuracy = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1_score = Column(Float)
    
    training_date = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    model_metadata = Column(JSON)  # Store feature names, hyperparameters, etc.
