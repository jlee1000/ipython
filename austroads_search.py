#!/usr/bin/env python3
"""
Austroads Publication Search Tool

A comprehensive tool to search through Austroads publications by:
- Publication ID/Code (e.g., AP-R123-45)
- Title keywords
- Category
- Year

Author: Claude
Date: 2025-11-14
"""

import json
import re
import argparse
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import sys


@dataclass
class AustroadsPublication:
    """Represents an Austroads publication"""
    id: str
    title: str
    category: str
    year: int
    description: str
    url: Optional[str] = None

    def matches(self, query: str, field: Optional[str] = None) -> bool:
        """Check if publication matches the search query"""
        query_lower = query.lower()

        if field:
            field_value = str(getattr(self, field, "")).lower()
            return query_lower in field_value

        # Search across all text fields
        searchable_text = f"{self.id} {self.title} {self.category} {self.description}".lower()
        return query_lower in searchable_text


class AustroadsSearchEngine:
    """Search engine for Austroads publications"""

    def __init__(self, data_file: Optional[str] = None):
        """Initialize the search engine with publication data"""
        self.publications: List[AustroadsPublication] = []
        self.data_file = data_file or "austroads_publications.json"
        self.load_publications()

    def load_publications(self):
        """Load publications from JSON file"""
        data_path = Path(self.data_file)

        if not data_path.exists():
            print(f"Warning: Data file '{self.data_file}' not found. Using sample data.")
            self._load_sample_data()
            return

        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.publications = [
                    AustroadsPublication(**pub) for pub in data
                ]
            print(f"Loaded {len(self.publications)} publications from {self.data_file}")
        except Exception as e:
            print(f"Error loading publications: {e}")
            self._load_sample_data()

    def _load_sample_data(self):
        """Load sample Austroads publications for demonstration"""
        sample_data = [
            {
                "id": "AP-R123-45",
                "title": "Road Safety Audit Guidelines",
                "category": "Road Safety",
                "year": 2023,
                "description": "Comprehensive guidelines for conducting road safety audits on Australian road networks.",
                "url": "https://austroads.com.au/publications/road-safety"
            },
            {
                "id": "AP-R234-56",
                "title": "Pavement Design Guidelines",
                "category": "Pavement Engineering",
                "year": 2022,
                "description": "Best practices and standards for pavement design in Australia and New Zealand.",
                "url": "https://austroads.com.au/publications/pavement"
            },
            {
                "id": "AP-T345-67",
                "title": "Traffic Management Standards",
                "category": "Traffic Management",
                "year": 2023,
                "description": "Standards and guidelines for traffic management on road networks.",
                "url": "https://austroads.com.au/publications/traffic"
            },
            {
                "id": "AP-G456-78",
                "title": "Bridge Assessment Guidelines",
                "category": "Bridge Engineering",
                "year": 2021,
                "description": "Technical guide for assessing the structural integrity of bridges.",
                "url": "https://austroads.com.au/publications/bridges"
            },
            {
                "id": "AP-R567-89",
                "title": "Environmental Impact Assessment for Road Projects",
                "category": "Environment",
                "year": 2023,
                "description": "Framework for conducting environmental impact assessments for road infrastructure projects.",
                "url": "https://austroads.com.au/publications/environment"
            },
            {
                "id": "AP-T678-90",
                "title": "Intelligent Transport Systems Technical Report",
                "category": "Technology",
                "year": 2024,
                "description": "Research on implementation of intelligent transport systems in urban areas.",
                "url": "https://austroads.com.au/publications/technology"
            },
            {
                "id": "AP-G789-01",
                "title": "Road Maintenance Guidelines",
                "category": "Maintenance",
                "year": 2022,
                "description": "Best practices for maintaining road infrastructure and extending asset life.",
                "url": "https://austroads.com.au/publications/maintenance"
            },
            {
                "id": "AP-R890-12",
                "title": "Pedestrian and Cyclist Safety Standards",
                "category": "Road Safety",
                "year": 2023,
                "description": "Standards and recommendations for improving pedestrian and cyclist safety.",
                "url": "https://austroads.com.au/publications/active-transport"
            }
        ]

        self.publications = [AustroadsPublication(**pub) for pub in sample_data]
        print(f"Loaded {len(self.publications)} sample publications")

    def search(self, query: str, field: Optional[str] = None,
               category: Optional[str] = None, year: Optional[int] = None) -> List[AustroadsPublication]:
        """
        Search publications by query

        Args:
            query: Search query string
            field: Specific field to search in (id, title, description)
            category: Filter by category
            year: Filter by year

        Returns:
            List of matching publications
        """
        results = []

        for pub in self.publications:
            # Apply filters
            if category and pub.category.lower() != category.lower():
                continue

            if year and pub.year != year:
                continue

            # Check if matches query
            if pub.matches(query, field):
                results.append(pub)

        return results

    def search_by_id(self, pub_id: str) -> Optional[AustroadsPublication]:
        """Search for a publication by exact ID"""
        for pub in self.publications:
            if pub.id.upper() == pub_id.upper():
                return pub
        return None

    def list_categories(self) -> List[str]:
        """Get all unique categories"""
        return sorted(list(set(pub.category for pub in self.publications)))

    def list_years(self) -> List[int]:
        """Get all unique years"""
        return sorted(list(set(pub.year for pub in self.publications)))

    def get_all_publications(self) -> List[AustroadsPublication]:
        """Get all publications"""
        return self.publications

    def export_results(self, results: List[AustroadsPublication], format: str = "text") -> str:
        """
        Export search results in different formats

        Args:
            results: List of publications to export
            format: Export format ('text', 'json', 'csv')

        Returns:
            Formatted string
        """
        if format == "json":
            return json.dumps([asdict(pub) for pub in results], indent=2)

        elif format == "csv":
            if not results:
                return "id,title,category,year,description,url"

            lines = ["id,title,category,year,description,url"]
            for pub in results:
                lines.append(f'"{pub.id}","{pub.title}","{pub.category}",{pub.year},"{pub.description}","{pub.url or ""}"')
            return "\n".join(lines)

        else:  # text format
            if not results:
                return "No results found."

            output = []
            for i, pub in enumerate(results, 1):
                output.append(f"\n{'='*80}")
                output.append(f"Result {i}/{len(results)}")
                output.append(f"{'='*80}")
                output.append(f"ID:          {pub.id}")
                output.append(f"Title:       {pub.title}")
                output.append(f"Category:    {pub.category}")
                output.append(f"Year:        {pub.year}")
                output.append(f"Description: {pub.description}")
                if pub.url:
                    output.append(f"URL:         {pub.url}")

            return "\n".join(output)


def create_sample_data_file():
    """Create a sample JSON data file"""
    sample_file = "austroads_publications.json"

    sample_data = [
        {
            "id": "AP-R123-45",
            "title": "Road Safety Audit Guidelines",
            "category": "Road Safety",
            "year": 2023,
            "description": "Comprehensive guidelines for conducting road safety audits on Australian road networks.",
            "url": "https://austroads.com.au/publications/road-safety"
        },
        {
            "id": "AP-R234-56",
            "title": "Pavement Design Guidelines",
            "category": "Pavement Engineering",
            "year": 2022,
            "description": "Best practices and standards for pavement design in Australia and New Zealand.",
            "url": "https://austroads.com.au/publications/pavement"
        },
        {
            "id": "AP-T345-67",
            "title": "Traffic Management Standards",
            "category": "Traffic Management",
            "year": 2023,
            "description": "Standards and guidelines for traffic management on road networks.",
            "url": "https://austroads.com.au/publications/traffic"
        }
    ]

    with open(sample_file, 'w', encoding='utf-8') as f:
        json.dump(sample_data, f, indent=2)

    print(f"Created sample data file: {sample_file}")


def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(
        description="Search through Austroads publications",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search for 'safety' in all fields
  %(prog)s "safety"

  # Search in titles only
  %(prog)s "pavement" --field title

  # Filter by category
  %(prog)s "guidelines" --category "Road Safety"

  # Filter by year
  %(prog)s "design" --year 2023

  # Search by publication ID
  %(prog)s --id AP-R123-45

  # List all categories
  %(prog)s --list-categories

  # Export results as JSON
  %(prog)s "safety" --format json

  # Create sample data file
  %(prog)s --create-sample-data
        """
    )

    parser.add_argument('query', nargs='?', help='Search query')
    parser.add_argument('--field', choices=['id', 'title', 'description', 'category'],
                       help='Search in specific field only')
    parser.add_argument('--category', help='Filter by category')
    parser.add_argument('--year', type=int, help='Filter by year')
    parser.add_argument('--id', dest='pub_id', help='Search by exact publication ID')
    parser.add_argument('--format', choices=['text', 'json', 'csv'], default='text',
                       help='Output format (default: text)')
    parser.add_argument('--data-file', default='austroads_publications.json',
                       help='Path to publications JSON file')
    parser.add_argument('--list-categories', action='store_true',
                       help='List all available categories')
    parser.add_argument('--list-years', action='store_true',
                       help='List all available years')
    parser.add_argument('--list-all', action='store_true',
                       help='List all publications')
    parser.add_argument('--create-sample-data', action='store_true',
                       help='Create a sample data file')

    args = parser.parse_args()

    # Handle sample data creation
    if args.create_sample_data:
        create_sample_data_file()
        return 0

    # Initialize search engine
    engine = AustroadsSearchEngine(args.data_file)

    # Handle listing operations
    if args.list_categories:
        categories = engine.list_categories()
        print("\nAvailable Categories:")
        print("=" * 40)
        for cat in categories:
            print(f"  - {cat}")
        return 0

    if args.list_years:
        years = engine.list_years()
        print("\nAvailable Years:")
        print("=" * 40)
        for year in years:
            print(f"  - {year}")
        return 0

    if args.list_all:
        results = engine.get_all_publications()
        print(f"\nAll Publications ({len(results)} total):")
        print(engine.export_results(results, args.format))
        return 0

    # Handle ID search
    if args.pub_id:
        result = engine.search_by_id(args.pub_id)
        if result:
            print(engine.export_results([result], args.format))
        else:
            print(f"No publication found with ID: {args.pub_id}")
            return 1
        return 0

    # Handle query search
    if not args.query:
        parser.print_help()
        return 1

    results = engine.search(
        args.query,
        field=args.field,
        category=args.category,
        year=args.year
    )

    print(f"\nSearch Results ({len(results)} found):")
    print(engine.export_results(results, args.format))

    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(main())
