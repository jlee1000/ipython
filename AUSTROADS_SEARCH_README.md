# Austroads Publication Search Tool

A comprehensive Python tool for searching through Austroads publications by ID, title, category, year, and keywords.

## Features

- **Multi-field search**: Search across publication IDs, titles, descriptions, and categories
- **Advanced filtering**: Filter results by category, year, or specific fields
- **Multiple export formats**: Export results as text, JSON, or CSV
- **Flexible data source**: Load publications from a JSON file or use sample data
- **Command-line interface**: Easy-to-use CLI with comprehensive options

## Installation

No additional dependencies required - uses Python standard library only.

```bash
chmod +x austroads_search.py
```

## Usage

### Basic Search

Search for a keyword across all fields:

```bash
./austroads_search.py "safety"
```

### Search in Specific Field

Search only in titles:

```bash
./austroads_search.py "pavement" --field title
```

Search only in descriptions:

```bash
./austroads_search.py "bridge" --field description
```

### Filter by Category

```bash
./austroads_search.py "guidelines" --category "Road Safety"
```

### Filter by Year

```bash
./austroads_search.py "design" --year 2023
```

### Search by Publication ID

Find a specific publication by its ID:

```bash
./austroads_search.py --id AP-R123-45
```

### List Available Categories

```bash
./austroads_search.py --list-categories
```

### List Available Years

```bash
./austroads_search.py --list-years
```

### List All Publications

```bash
./austroads_search.py --list-all
```

### Export Formats

Export results as JSON:

```bash
./austroads_search.py "safety" --format json
```

Export results as CSV:

```bash
./austroads_search.py "traffic" --format csv
```

### Create Sample Data File

Generate a sample `austroads_publications.json` file:

```bash
./austroads_search.py --create-sample-data
```

### Use Custom Data File

Specify a custom JSON data file:

```bash
./austroads_search.py "safety" --data-file /path/to/my_publications.json
```

## Data File Format

The tool expects a JSON file with the following structure:

```json
[
  {
    "id": "AP-R123-45",
    "title": "Road Safety Audit Guidelines",
    "category": "Road Safety",
    "year": 2023,
    "description": "Comprehensive guidelines for conducting road safety audits...",
    "url": "https://austroads.com.au/publications/road-safety"
  },
  {
    "id": "AP-R234-56",
    "title": "Pavement Design Guidelines",
    "category": "Pavement Engineering",
    "year": 2022,
    "description": "Best practices and standards for pavement design...",
    "url": "https://austroads.com.au/publications/pavement"
  }
]
```

### Required Fields

- `id`: Publication ID (string)
- `title`: Publication title (string)
- `category`: Category name (string)
- `year`: Publication year (integer)
- `description`: Brief description (string)

### Optional Fields

- `url`: Link to the publication (string)

## Examples

### Example 1: Find all road safety publications

```bash
./austroads_search.py "safety" --category "Road Safety"
```

### Example 2: Find recent publications (2023)

```bash
./austroads_search.py "" --year 2023 --list-all
```

### Example 3: Search for pavement-related publications and export to CSV

```bash
./austroads_search.py "pavement" --format csv > pavement_results.csv
```

### Example 4: Find a specific publication

```bash
./austroads_search.py --id AP-T345-67
```

### Example 5: Complex search with multiple filters

```bash
./austroads_search.py "guidelines" --field title --category "Road Safety" --year 2023
```

## Output Format

### Text Output (Default)

```
Search Results (2 found):

================================================================================
Result 1/2
================================================================================
ID:          AP-R123-45
Title:       Road Safety Audit Guidelines
Category:    Road Safety
Year:        2023
Description: Comprehensive guidelines for conducting road safety audits...
URL:         https://austroads.com.au/publications/road-safety
```

### JSON Output

```json
[
  {
    "id": "AP-R123-45",
    "title": "Road Safety Audit Guidelines",
    "category": "Road Safety",
    "year": 2023,
    "description": "Comprehensive guidelines for conducting road safety audits...",
    "url": "https://austroads.com.au/publications/road-safety"
  }
]
```

### CSV Output

```csv
id,title,category,year,description,url
"AP-R123-45","Road Safety Audit Guidelines","Road Safety",2023,"Comprehensive guidelines...","https://austroads.com.au/..."
```

## Python API Usage

You can also use the tool programmatically:

```python
from austroads_search import AustroadsSearchEngine

# Initialize search engine
engine = AustroadsSearchEngine('austroads_publications.json')

# Search for publications
results = engine.search('safety', category='Road Safety')

# Search by ID
pub = engine.search_by_id('AP-R123-45')

# Get all categories
categories = engine.list_categories()

# Export results
json_output = engine.export_results(results, format='json')
```

## Sample Data

The tool includes sample Austroads publications covering:

- Road Safety (audits, pedestrian/cyclist safety)
- Pavement Engineering (design guidelines)
- Traffic Management (standards)
- Bridge Engineering (assessment)
- Environmental Impact Assessment
- Intelligent Transport Systems
- Road Maintenance
- Active Transport

## Extending the Tool

### Adding More Publications

Edit the `austroads_publications.json` file or create your own JSON file following the format above.

### Customizing Search Logic

The `AustroadsPublication.matches()` method can be modified to implement custom search logic, such as:

- Fuzzy matching
- Regular expression patterns
- Weighted search results
- Relevance scoring

## License

This tool is provided as-is for searching Austroads publications.

## About Austroads

Austroads is the peak organization of Australasian road transport and traffic agencies. They publish technical reports, guidelines, and standards for road design, construction, and management across Australia and New Zealand.

For official Austroads publications, visit: https://austroads.com.au/publications

## Troubleshooting

### Data file not found

If you see "Warning: Data file not found", either:
1. Create a data file using `--create-sample-data`
2. Specify a valid data file with `--data-file`
3. The tool will use built-in sample data automatically

### No results found

- Check your search query spelling
- Try searching without filters first
- Use `--list-all` to see all available publications
- Use `--list-categories` to see valid category names

### Permission denied

Make the script executable:

```bash
chmod +x austroads_search.py
```

## Contributing

To add features or fix issues:

1. Modify `austroads_search.py`
2. Test thoroughly with various search queries
3. Update this README with new features
4. Submit your changes

## Contact

For questions or issues with this tool, please refer to the repository documentation.
