#!/usr/bin/env python3
"""Sample queries demonstrating W9 Analyzer capabilities."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import db_manager
from src.services.query_service import QueryService


def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'=' * 60}")
    print(f"{title:^60}")
    print(f"{'=' * 60}\n")


def run_sample_queries():
    """Run sample queries to demonstrate functionality."""
    
    with db_manager.get_session() as session:
        service = QueryService(session)
        
        # Query 1: Summary Statistics
        print_section("Summary Statistics")
        summary = service.get_summary_statistics()
        print(f"Total Forms: {summary['total_forms']}")
        print(f"Total States: {summary['total_states']}")
        print(f"Most Common Business Type: {summary['most_common_business_type']}")
        
        # Query 2: Top 5 States
        print_section("Top 5 States")
        for i, (state, count) in enumerate(summary['top_5_states'].items(), 1):
            percentage = (count / summary['total_forms'] * 100) if summary['total_forms'] > 0 else 0
            print(f"{i}. {state}: {count} forms ({percentage:.1f}%)")
        
        # Query 3: Business Type Distribution
        print_section("Business Type Distribution")
        for btype, count in sorted(
            summary['business_type_distribution'].items(),
            key=lambda x: x[1],
            reverse=True
        ):
            percentage = (count / summary['total_forms'] * 100) if summary['total_forms'] > 0 else 0
            print(f"  {btype:<30} {count:>4} ({percentage:>5.1f}%)")
        
        # Query 4: LLCs by State
        print_section("LLC Distribution by State")
        llc_by_state = {}
        for state in summary['state_distribution'].keys():
            counts = service.count_by_business_type(state=state)
            llc_total = sum(c for bt, c in counts.items() if "LLC" in bt)
            if llc_total > 0:
                llc_by_state[state] = llc_total
        
        for state, count in sorted(llc_by_state.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {state}: {count} LLCs")
        
        # Query 5: Indiana Analysis
        print_section("Indiana (IN) Analysis")
        in_counts = service.count_by_business_type(state="IN")
        total_in = sum(in_counts.values())
        print(f"Total forms in Indiana: {total_in}\n")
        
        if total_in > 0:
            print("Business type breakdown:")
            for btype, count in sorted(in_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_in * 100)
                print(f"  {btype:<30} {count:>4} ({percentage:>5.1f}%)")
        
        # Query 6: Natural Language Questions
        print_section("Natural Language Queries")
        
        questions = [
            "How many LLCs are in Indiana?",
            "How many C Corporations are in California?",
            "How many S Corps are in Texas?",
        ]
        
        for question in questions:
            result = service.answer_question(question)
            print(f"Q: {question}")
            print(f"A: {result['answer']}\n")
        
        # Query 7: Individual/Sole Proprietors
        print_section("Individual/Sole Proprietor Analysis")
        individual_counts = service.count_by_state(
            business_type="Individual/Sole Proprietor"
        )
        total_individuals = sum(individual_counts.values())
        print(f"Total Individuals/Sole Proprietors: {total_individuals}\n")
        
        if total_individuals > 0:
            print("Top states:")
            for state, count in sorted(
                individual_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]:
                percentage = (count / total_individuals * 100)
                print(f"  {state}: {count} ({percentage:.1f}%)")
        
        # Query 8: Corporations (C + S)
        print_section("Corporation Analysis (C Corp + S Corp)")
        c_corp_counts = service.count_by_state(business_type="C Corporation")
        s_corp_counts = service.count_by_state(business_type="S Corporation")
        
        total_corps = sum(c_corp_counts.values()) + sum(s_corp_counts.values())
        print(f"Total Corporations: {total_corps}")
        print(f"  C Corporations: {sum(c_corp_counts.values())}")
        print(f"  S Corporations: {sum(s_corp_counts.values())}")
        
        # Query 9: Search Examples
        print_section("Search Examples")
        
        # Search for common names
        for search_term in ["Smith", "Johnson", "Williams"]:
            results = service.search_by_name(search_term, limit=5)
            if results:
                print(f"Forms with '{search_term}' in name: {len(results)}")
                for form in results[:3]:
                    print(f"  - {form.name} ({form.business_type}, {form.state})")
                print()
        
        # Query 10: City Analysis
        print_section("Top Cities")
        
        # Get all forms and count by city
        all_forms = service.get_all_forms(limit=10000)
        city_counts = {}
        for form in all_forms:
            if form.city:
                key = f"{form.city}, {form.state}"
                city_counts[key] = city_counts.get(key, 0) + 1
        
        print("Top 10 cities by number of forms:")
        for i, (city, count) in enumerate(
            sorted(city_counts.items(), key=lambda x: x[1], reverse=True)[:10],
            1
        ):
            print(f"{i:>2}. {city:<30} {count:>4} forms")


def main():
    """Main entry point."""
    print("\nW9 Analyzer - Sample Queries Demonstration")
    print("=" * 60)
    
    try:
        run_sample_queries()
        
        print("\n" + "=" * 60)
        print("Sample queries completed successfully!")
        print("=" * 60 + "\n")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

