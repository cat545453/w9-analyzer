#!/usr/bin/env python3
"""Generate sample W9 data for testing and demonstration."""

import random
from datetime import datetime
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import db_manager
from src.models import W9Form, BusinessTypeEnum


# Sample data
FIRST_NAMES = [
    "John", "Jane", "Michael", "Sarah", "David", "Emily", "Robert", "Jennifer",
    "William", "Jessica", "James", "Linda", "Richard", "Patricia", "Joseph",
    "Maria", "Thomas", "Nancy", "Charles", "Lisa"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin"
]

COMPANY_TYPES = [
    "Consulting", "Technologies", "Solutions", "Services", "Enterprises",
    "Group", "Associates", "Partners", "Industries", "Corporation"
]

CITIES = {
    "IN": ["Indianapolis", "Fort Wayne", "Evansville", "South Bend", "Carmel", "Fishers", "Bloomington"],
    "IL": ["Chicago", "Aurora", "Naperville", "Joliet", "Rockford", "Springfield"],
    "CA": ["Los Angeles", "San Francisco", "San Diego", "San Jose", "Sacramento", "Oakland"],
    "NY": ["New York", "Buffalo", "Rochester", "Albany", "Syracuse"],
    "TX": ["Houston", "Dallas", "Austin", "San Antonio", "Fort Worth", "El Paso"],
    "FL": ["Miami", "Tampa", "Orlando", "Jacksonville", "Fort Lauderdale"],
    "PA": ["Philadelphia", "Pittsburgh", "Allentown", "Erie", "Reading"],
    "OH": ["Columbus", "Cleveland", "Cincinnati", "Toledo", "Akron"],
    "MI": ["Detroit", "Grand Rapids", "Warren", "Sterling Heights", "Lansing"],
    "GA": ["Atlanta", "Augusta", "Columbus", "Macon", "Savannah"],
}

STREETS = [
    "Main St", "Oak Ave", "Maple Dr", "Pine St", "Cedar Ln",
    "Elm St", "Washington Blvd", "Park Ave", "Lake Dr", "River Rd",
    "Market St", "Church St", "Spring St", "College Ave", "Broadway"
]

BUSINESS_TYPES = [
    BusinessTypeEnum.INDIVIDUAL,
    BusinessTypeEnum.C_CORPORATION,
    BusinessTypeEnum.S_CORPORATION,
    BusinessTypeEnum.PARTNERSHIP,
    BusinessTypeEnum.LLC_C,
    BusinessTypeEnum.LLC_S,
    BusinessTypeEnum.LLC_P,
    BusinessTypeEnum.LLC_SINGLE,
]


def generate_name():
    """Generate a random person name."""
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def generate_business_name(owner_name, include_company=True):
    """Generate a business name."""
    if not include_company or random.random() < 0.3:
        return None
    
    last_name = owner_name.split()[-1]
    company_type = random.choice(COMPANY_TYPES)
    
    return f"{last_name} {company_type}"


def generate_address(state):
    """Generate a random address."""
    number = random.randint(100, 9999)
    street = random.choice(STREETS)
    city = random.choice(CITIES[state])
    zip_code = f"{random.randint(10000, 99999)}"
    
    # Sometimes add suite/apt number
    address_line2 = None
    if random.random() < 0.3:
        address_line2 = f"Suite {random.randint(100, 999)}"
    
    return {
        "address_line1": f"{number} {street}",
        "address_line2": address_line2,
        "city": city,
        "state": state,
        "zip_code": zip_code,
    }


def generate_tin(business_type):
    """Generate a fake TIN (for demonstration only)."""
    if "Individual" in business_type:
        # SSN format: XXX-XX-XXXX
        return f"{random.randint(100, 999)}-{random.randint(10, 99)}-{random.randint(1000, 9999)}"
    else:
        # EIN format: XX-XXXXXXX
        return f"{random.randint(10, 99)}-{random.randint(1000000, 9999999)}"


def generate_sample_forms(count=100):
    """Generate sample W9 forms."""
    print(f"Generating {count} sample W9 forms...")
    
    # Initialize database
    db_manager.create_tables()
    
    forms = []
    states = list(CITIES.keys())
    
    with db_manager.get_session() as session:
        for i in range(count):
            name = generate_name()
            business_type = random.choice(BUSINESS_TYPES)
            state = random.choice(states)
            
            # Generate business name based on business type
            include_company = business_type != BusinessTypeEnum.INDIVIDUAL
            business_name = generate_business_name(name, include_company)
            
            # Generate address
            address = generate_address(state)
            
            # Generate TIN
            tin = generate_tin(business_type.value)
            
            # Create form
            form = W9Form(
                name=name,
                business_name=business_name,
                business_type=business_type.value,
                address_line1=address["address_line1"],
                address_line2=address["address_line2"],
                city=address["city"],
                state=address["state"],
                zip_code=address["zip_code"],
                tin=tin,
                file_hash=f"sample_hash_{i}_{datetime.now().timestamp()}",
                file_path=f"sample_data/form_{i}.pdf",
            )
            
            forms.append(form)
            session.add(form)
            
            if (i + 1) % 10 == 0:
                print(f"  Generated {i + 1}/{count} forms...")
        
        session.commit()
    
    print(f"\n✓ Successfully generated {count} sample W9 forms")
    
    # Print statistics
    with db_manager.get_session() as session:
        from src.services.query_service import QueryService
        service = QueryService(session)
        
        summary = service.get_summary_statistics()
        
        print("\n=== Summary Statistics ===")
        print(f"Total Forms: {summary['total_forms']}")
        print(f"Total States: {summary['total_states']}")
        print(f"\nTop 5 States:")
        for state, count in summary['top_5_states'].items():
            print(f"  {state}: {count}")
        
        print(f"\nBusiness Type Distribution:")
        for btype, count in sorted(
            summary['business_type_distribution'].items(),
            key=lambda x: x[1],
            reverse=True
        ):
            print(f"  {btype}: {count}")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate sample W9 data")
    parser.add_argument(
        "-n", "--count",
        type=int,
        default=100,
        help="Number of sample forms to generate (default: 100)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset database before generating (WARNING: deletes all data)"
    )
    
    args = parser.parse_args()
    
    if args.reset:
        response = input("⚠️  This will delete all existing data. Continue? (yes/no): ")
        if response.lower() != 'yes':
            print("Cancelled.")
            return
        
        print("Resetting database...")
        db_manager.drop_tables()
        db_manager.create_tables()
        print("✓ Database reset")
    
    generate_sample_forms(args.count)


if __name__ == '__main__':
    main()

