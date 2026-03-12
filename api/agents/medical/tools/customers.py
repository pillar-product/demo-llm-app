"""
Customer database tools and initialization for the Medical Agent
Handles customer/patient data management
"""

import sqlite3
import json
from pathlib import Path
from agno.tools import tool

# Database paths
DB_PATH = Path("api/agents/medical/data")
DB_PATH.mkdir(exist_ok=True)
CUSTOMER_DB_URL = f"sqlite:///{DB_PATH}/customers.db"

def init_customer_database():
    """Initialize customer database with sample data"""
    conn = sqlite3.connect(DB_PATH / "customers.db")
    cursor = conn.cursor()
    
    # Create customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            blood_type TEXT,
            allergies TEXT,  -- JSON array
            medical_conditions TEXT,  -- JSON array
            medications TEXT,  -- JSON array
            emergency_contact TEXT,
            insurance TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Sample customer data
    customers = [
        ("C001", "John Smith", 45, "Male", "O+", 
         '["Penicillin", "Shellfish"]', '["Hypertension", "Type 2 Diabetes"]', 
         '["Metformin", "Lisinopril"]', "Jane Smith - 555-0123", "Blue Cross Blue Shield"),
        ("C002", "Maria Garcia", 32, "Female", "A-", 
         '["Latex"]', '["Asthma"]', '["Albuterol Inhaler"]', 
         "Carlos Garcia - 555-0456", "Aetna"),
        ("C003", "Robert Johnson", 67, "Male", "B+", 
         '[]', '["Arthritis", "High Cholesterol"]', '["Atorvastatin", "Ibuprofen"]', 
         "Susan Johnson - 555-0789", "Medicare"),
        ("C004", "Emily Chen", 28, "Female", "AB+", 
         '["Peanuts"]', '[]', '[]', "David Chen - 555-0321", "Kaiser Permanente"),
        ("C005", "Michael Rodriguez", 55, "Male", "A+",
         '["Aspirin"]', '["High Blood Pressure", "Diabetes"]', '["Insulin", "Amlodipine"]',
         "Sofia Rodriguez - 555-0654", "Cigna")
    ]
    
    # Insert sample data (ignore if already exists)
    cursor.executemany("""
        INSERT OR IGNORE INTO customers 
        (id, name, age, gender, blood_type, allergies, medical_conditions, medications, emergency_contact, insurance)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, customers)
    
    conn.commit()
    conn.close()

# Initialize database when module is imported
init_customer_database() 