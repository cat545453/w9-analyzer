#!/usr/bin/env python3
"""Command-line interface for W9 Analyzer."""

import argparse
import sys
from pathlib import Path
from typing import Optional

from src.config import settings
from src.database import db_manager
from src.extractors.w9_extractor import W9Extractor
from src.models import W9Form, W9FormCreate
from src.services.query_service import QueryService
from src.logger import logger


def extract_command(args):
    """Extract data from W9 form(s)."""
    extractor = W9Extractor()
    
    files = []
    if args.file:
        files = [Path(args.file)]
    elif args.directory:
        directory = Path(args.directory)
        # Find all supported files in directory
        for ext in ['.pdf', '.jpg', '.jpeg', '.png']:
            files.extend(directory.glob(f"**/*{ext}"))
    
    if not files:
        print("No files found to process.")
        return
    
    print(f"Processing {len(files)} file(s)...")
    
    for file_path in files:
        try:
            print(f"\nProcessing: {file_path}")
            result, file_hash = extractor.extract_from_file(file_path)
            
            print(f"  Name: {result.name}")
            print(f"  Business Type: {result.business_type}")
            print(f"  State: {result.state or 'N/A'}")
            print(f"  City: {result.city or 'N/A'}")
            print(f"  Confidence: {result.confidence:.2%}")
            
            if args.save:
                # Save to database
                with db_manager.get_session() as session:
                    # Check for duplicates
                    existing = session.query(W9Form).filter(
                        W9Form.file_hash == file_hash
                    ).first()
                    
                    if existing:
                        print(f"  ⚠️  Already in database (ID: {existing.id})")
                    else:
                        form = W9Form(
                            name=result.name,
                            business_name=result.business_name,
                            business_type=result.business_type,
                            address_line1=result.address_line1,
                            address_line2=result.address_line2,
                            city=result.city,
                            state=result.state,
                            zip_code=result.zip_code,
                            tin=result.tin,
                            file_path=str(file_path),
                            file_hash=file_hash,
                        )
                        session.add(form)
                        session.commit()
                        print(f"  ✓ Saved to database (ID: {form.id})")
        
        except Exception as e:
            print(f"  ✗ Error: {e}")
            logger.error(f"Error processing {file_path}: {e}", exc_info=True)


def query_command(args):
    """Query W9 data."""
    with db_manager.get_session() as session:
        service = QueryService(session)
        
        if args.question:
            # Answer natural language question
            result = service.answer_question(args.question)
            print(f"\n{result['answer']}\n")
            
            if 'count' in result.get('data', {}):
                print(f"Count: {result['data']['count']}")
            
            if 'breakdown' in result.get('data', {}):
                print("\nBreakdown:")
                for key, value in result['data']['breakdown'].items():
                    print(f"  {key}: {value}")
        
        elif args.summary:
            # Show summary statistics
            summary = service.get_summary_statistics()
            print("\n=== W9 Data Summary ===\n")
            print(f"Total Forms: {summary['total_forms']}")
            print(f"Total States: {summary['total_states']}")
            print(f"Most Common Business Type: {summary['most_common_business_type']}")
            
            print("\n--- Top 5 States ---")
            for state, count in summary['top_5_states'].items():
                print(f"  {state}: {count}")
            
            print("\n--- Business Type Distribution ---")
            for btype, count in sorted(
                summary['business_type_distribution'].items(),
                key=lambda x: x[1],
                reverse=True
            ):
                print(f"  {btype}: {count}")
        
        elif args.state:
            # Count by business type for a state
            counts = service.count_by_business_type(state=args.state)
            print(f"\n=== Business Types in {args.state} ===\n")
            
            total = sum(counts.values())
            print(f"Total Forms: {total}\n")
            
            for btype, count in sorted(counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total * 100) if total > 0 else 0
                print(f"  {btype}: {count} ({percentage:.1f}%)")
        
        elif args.business_type:
            # Count by state for a business type
            counts = service.count_by_state(business_type=args.business_type)
            print(f"\n=== States with {args.business_type} ===\n")
            
            total = sum(counts.values())
            print(f"Total Forms: {total}\n")
            
            for state, count in sorted(counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total * 100) if total > 0 else 0
                print(f"  {state}: {count} ({percentage:.1f}%)")


def list_command(args):
    """List W9 forms."""
    with db_manager.get_session() as session:
        service = QueryService(session)
        
        forms = service.get_all_forms(
            skip=args.skip,
            limit=args.limit,
            business_type=args.business_type,
            state=args.state,
            city=args.city,
        )
        
        if not forms:
            print("No forms found.")
            return
        
        print(f"\n{'ID':<6} {'Name':<30} {'Business Type':<25} {'State':<7} {'City':<20}")
        print("-" * 95)
        
        for form in forms:
            print(
                f"{form.id:<6} "
                f"{form.name[:29]:<30} "
                f"{form.business_type[:24]:<25} "
                f"{form.state or 'N/A':<7} "
                f"{(form.city or 'N/A')[:19]:<20}"
            )
        
        print(f"\nShowing {len(forms)} form(s)")


def db_command(args):
    """Database management commands."""
    if args.init:
        print("Initializing database...")
        db_manager.create_tables()
        print("✓ Database initialized successfully")
    
    elif args.reset:
        response = input("⚠️  This will delete all data. Are you sure? (yes/no): ")
        if response.lower() == 'yes':
            print("Resetting database...")
            db_manager.drop_tables()
            db_manager.create_tables()
            print("✓ Database reset successfully")
        else:
            print("Cancelled.")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="W9 Analyzer CLI - Extract and analyze W9 forms",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Extract command
    extract_parser = subparsers.add_parser('extract', help='Extract data from W9 forms')
    extract_group = extract_parser.add_mutually_exclusive_group(required=True)
    extract_group.add_argument('-f', '--file', help='Path to W9 form file')
    extract_group.add_argument('-d', '--directory', help='Directory containing W9 forms')
    extract_parser.add_argument('--save', action='store_true', help='Save to database')
    extract_parser.set_defaults(func=extract_command)
    
    # Query command
    query_parser = subparsers.add_parser('query', help='Query W9 data')
    query_group = query_parser.add_mutually_exclusive_group(required=True)
    query_group.add_argument('-q', '--question', help='Ask a natural language question')
    query_group.add_argument('-s', '--summary', action='store_true', help='Show summary statistics')
    query_group.add_argument('--state', help='Show statistics for a specific state')
    query_group.add_argument('--business-type', help='Show statistics for a business type')
    query_parser.set_defaults(func=query_command)
    
    # List command
    list_parser = subparsers.add_parser('list', help='List W9 forms')
    list_parser.add_argument('--skip', type=int, default=0, help='Number of records to skip')
    list_parser.add_argument('--limit', type=int, default=50, help='Maximum records to show')
    list_parser.add_argument('--business-type', help='Filter by business type')
    list_parser.add_argument('--state', help='Filter by state')
    list_parser.add_argument('--city', help='Filter by city')
    list_parser.set_defaults(func=list_command)
    
    # Database command
    db_parser = subparsers.add_parser('db', help='Database management')
    db_group = db_parser.add_mutually_exclusive_group(required=True)
    db_group.add_argument('--init', action='store_true', help='Initialize database')
    db_group.add_argument('--reset', action='store_true', help='Reset database (delete all data)')
    db_parser.set_defaults(func=db_command)
    
    # Parse arguments
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Execute command
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        logger.error(f"CLI error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

