"""
CSV-based data store for vulnerability data (alternative to database)
"""
import csv
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import json


class CSVDataStore:
    """Store and retrieve vulnerability data using CSV files"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        self.vulnerabilities_file = self.data_dir / "vulnerabilities.csv"
        self.risks_file = self.data_dir / "risks.csv"
        self.solutions_file = self.data_dir / "solutions.csv"
        self.blockers_file = self.data_dir / "blockers.csv"
        
        self._init_files()
    
    def _init_files(self):
        """Initialize CSV files with headers if they don't exist"""
        # Vulnerabilities CSV
        if not self.vulnerabilities_file.exists():
            with open(self.vulnerabilities_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'servicenow_id', 'qid', 'cve', 'asset_id', 'asset_name', 
                    'asset_type', 'os_platform', 'environment', 'port', 'protocol',
                    'severity', 'cvss_base_score', 'cvss_vector', 'category',
                    'exploitability', 'internet_facing', 'criticality',
                    'detected_date', 'owner', 'status', 'created_date'
                ])
                writer.writeheader()
        
        # Risks CSV
        if not self.risks_file.exists():
            with open(self.risks_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'servicenow_id', 'risk_score', 'risk_level', 'components',
                    'calculated_date'
                ])
                writer.writeheader()
        
        # Solutions CSV
        if not self.solutions_file.exists():
            with open(self.solutions_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'servicenow_id', 'solution_type', 'recommended_action',
                    'time_to_fix_hours', 'feasibility_score', 'detected_date'
                ])
                writer.writeheader()
        
        # Blockers CSV
        if not self.blockers_file.exists():
            with open(self.blockers_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'servicenow_id', 'blocker_type', 'blocker_details',
                    'severity_type', 'detected_date'
                ])
                writer.writeheader()
    
    def store_vulnerability(self, record: Dict[str, Any]) -> None:
        """Store a vulnerability record to CSV"""
        with open(self.vulnerabilities_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'servicenow_id', 'qid', 'cve', 'asset_id', 'asset_name',
                'asset_type', 'os_platform', 'environment', 'port', 'protocol',
                'severity', 'cvss_base_score', 'cvss_vector', 'category',
                'exploitability', 'internet_facing', 'criticality',
                'detected_date', 'owner', 'status', 'created_date'
            ])
            writer.writerow(record)
    
    def store_risk(self, record: Dict[str, Any]) -> None:
        """Store a risk record to CSV"""
        with open(self.risks_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'servicenow_id', 'risk_score', 'risk_level', 'components', 
                'calculated_date'
            ])
            writer.writerow(record)
    
    def store_solution(self, record: Dict[str, Any]) -> None:
        """Store a solution record to CSV"""
        with open(self.solutions_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'servicenow_id', 'solution_type', 'recommended_action',
                'time_to_fix_hours', 'feasibility_score', 'detected_date'
            ])
            writer.writerow(record)
    
    def store_blocker(self, record: Dict[str, Any]) -> None:
        """Store a blocker record to CSV"""
        with open(self.blockers_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'servicenow_id', 'blocker_type', 'blocker_details',
                'severity_type', 'detected_date'
            ])
            writer.writerow(record)
    
    def get_vulnerabilities(self) -> List[Dict[str, Any]]:
        """Read all vulnerabilities from CSV"""
        records = []
        if self.vulnerabilities_file.exists():
            with open(self.vulnerabilities_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                records = list(reader)
        return records
    
    def get_risks(self) -> List[Dict[str, Any]]:
        """Read all risks from CSV"""
        records = []
        if self.risks_file.exists():
            with open(self.risks_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                records = list(reader)
        return records
    
    def get_solutions(self) -> List[Dict[str, Any]]:
        """Read all solutions from CSV"""
        records = []
        if self.solutions_file.exists():
            with open(self.solutions_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                records = list(reader)
        return records
    
    def get_blockers(self) -> List[Dict[str, Any]]:
        """Read all blockers from CSV"""
        records = []
        if self.blockers_file.exists():
            with open(self.blockers_file, 'r', newline='') as f:
                reader = csv.DictReader(f)
                records = list(reader)
        return records
    
    def clear_all(self) -> None:
        """Clear all data files"""
        self._init_files()
    
    def export_to_json(self, output_file: str = "export.json") -> None:
        """Export all data to JSON file"""
        data = {
            "vulnerabilities": self.get_vulnerabilities(),
            "risks": self.get_risks(),
            "solutions": self.get_solutions(),
            "blockers": self.get_blockers(),
            "exported_date": datetime.now().isoformat()
        }
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
