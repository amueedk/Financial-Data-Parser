# Financial Data Parser

A financial data parsing system that can process Excel files, intelligently detect data types, handle various formats, and store data in optimized structures for fast retrieval. Available as both a **Command-Line Interface (CLI)** and **Web Application**.

## Features

### Core Capabilities
- **Excel File Processing**: Handle multiple worksheets with pandas and openpyxl
- **Intelligent Data Type Detection**: Automatically classify columns as string, number, or date
- **Advanced Format Parsing**: Support for various financial data formats
- **Optimized Storage**: Multiple indexing strategies for fast retrieval
- **Comprehensive Error Handling**: Robust error handling and data quality assurance

### Data Type Detection
- **String Columns**: Account names, descriptions, categories, transaction references
- **Number Columns**: Financial amounts, quantities, percentages, ratios
- **Date Columns**: Transaction dates, reporting periods, fiscal year-end dates

### Amount Format Support
- `$1,234.56` (US currency)
- `€1.234,56` (European format)
- `₹1,23,456.78` (Indian format)
- `(1,234.56)` (Negative in parentheses)
- `1234.56-` (Trailing negative)
- `1.23K, 2.5M, 1.2B` (Abbreviated amounts)

### Date Format Support
- `MM/DD/YYYY, DD/MM/YYYY`
- `YYYY-MM-DD, DD-MON-YYYY`
- `Quarter 1 2024, Q1-24`
- `Mar 2024, March 2024`
- Excel serial dates (44927 = Jan 1, 2023)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd financial-data-parser
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### Command-Line Interface (CLI)

Run the interactive CLI:

```bash
python cli.py
```

**CLI Features:**
- 📁 Load Excel files from `data/sample/` directory
- 📊 Interactive data aggregation with column guidance
- 💾 Export data to CSV/JSON formats
- ⚡ Performance statistics and memory usage
- 🧪 Built-in testing capabilities
- ❓ Comprehensive help and guidance

**CLI Usage:**
1. Start the CLI: `python cli.py`
2. Choose option 1 to load Excel files
3. Choose option 2 for data aggregation
4. Follow the column guidance (🔢 numeric, 📊 categorical, 📅 date)
5. Export results with option 3

### Web Application

Run the Flask web app:

```bash
python web_app.py
```

Then open your browser to: `http://localhost:5000`

**Web App Features:**
- 🌐 Modern web interface with Bootstrap styling
- 📤 Drag-and-drop file upload
- 📊 Interactive dashboard with data overview
- 🔍 Real-time data aggregation with column analysis
- 💾 Export functionality
- 🔄 Auto-processing of files in uploads folder
- 📅 Smart column type detection (numeric, categorical, date)

**Web App Usage:**
1. Start the web app: `python web_app.py`
2. Open browser: `http://localhost:5000`
3. Upload Excel files or use existing files in uploads folder
4. Navigate to Dashboard for data analysis
5. Use the aggregation interface with column guidance

### Basic Usage (Programmatic)

```python
from src.core.financial_parser import FinancialDataParser

# Initialize the parser
parser = FinancialDataParser()

# Process Excel files
file_paths = [
    'data/sample/KH_Bank.XLSX',
    'data/sample/Customer_Ledger_Entries_FULL.xlsx'
]

# Process files with full pipeline
results = parser.process_files(
    file_paths=file_paths,
    parse_formats=True,
    create_indexes=True
)

# Get data overview
overview = parser.get_data_overview()
print(f"Processed {len(overview['datasets'])} datasets")

# Query data
filtered_data = parser.query_data({'column_name': 'value'})

# Aggregate data
aggregated = parser.aggregate_data(
    group_by=['category'],
    measures=['amount']
)
```

### Running the Demo

```bash
python main.py
```

This will:
1. Process the sample Excel files
2. Display data type detection results
3. Show parsing summaries
4. Demonstrate querying and aggregation
5. Export processed data
6. Generate a comprehensive report


## Architecture

### Core Components

#### 1. ExcelProcessor (`src/core/excel_processor.py`)
- Handles Excel file reading with multiple libraries
- Supports multiple worksheets
- Provides file information and data extraction

#### 2. DataTypeDetector (`src/core/data_type_detector.py`)
- Intelligent column classification
- Confidence scoring for type detection
- Pattern-based detection for financial data

#### 3. FormatParser (`src/core/format_parser.py`)
- Parses various amount formats
- Handles multiple date formats
- Supports special financial formats

#### 4. DataStorage (`src/core/data_storage.py`)
- Optimized storage with multiple indexing strategies
- Fast lookup and range queries
- Aggregation capabilities

#### 5. FinancialDataParser (`src/core/financial_parser.py`)
- Main integration class
- Unified interface for all operations
- Complete processing pipeline

## API Reference

### FinancialDataParser

#### Methods

##### `process_files(file_paths, parse_formats=True, create_indexes=True)`
Process multiple Excel files through the complete pipeline.

**Parameters:**
- `file_paths` (List[str]): List of file paths to process
- `parse_formats` (bool): Whether to parse and normalize formats
- `create_indexes` (bool): Whether to create indexes for fast retrieval

**Returns:**
- Dictionary with processing results

##### `query_data(filters, dataset_names=None)`
Query data across multiple datasets.

**Parameters:**
- `filters` (Dict[str, Any]): Dictionary of filters to apply
- `dataset_names` (Optional[List[str]]): Specific datasets to query

**Returns:**
- Combined filtered DataFrame

##### `aggregate_data(group_by, measures, filters=None, dataset_names=None)`
Aggregate data across multiple datasets.

**Parameters:**
- `group_by` (List[str]): Columns to group by
- `measures` (List[str]): Columns to aggregate
- `filters` (Optional[Dict[str, Any]]): Optional filters to apply
- `dataset_names` (Optional[List[str]]): Specific datasets to aggregate

**Returns:**
- Aggregated DataFrame

##### `get_data_overview()`
Get comprehensive overview of all processed data.

**Returns:**
- Dictionary with data overview

##### `export_processed_data(output_dir='data/processed')`
Export all processed data to various formats.

**Parameters:**
- `output_dir` (str): Directory to export data to

**Returns:**
- Dictionary with export results

##### `generate_report(output_file='processing_report.json')`
Generate a comprehensive processing report.

**Parameters:**
- `output_file` (str): Path to save the report

**Returns:**
- Success status

## Testing

Run the test suite:

```bash
python -m pytest tests/
```

Or run specific test files:

```bash
python tests/test_format_parser.py
```

## Sample Data

The system comes with sample Excel files in the `data/sample/` directory:
- `KH_Bank.XLSX`: Sample bank transaction data
- `Customer_Ledger_Entries_FULL.xlsx`: Customer ledger entries

## Performance Features

### Storage Optimization
- **Pandas DataFrame**: Fast in-memory operations
- **SQLite**: Persistent storage option
- **Multi-indexing**: Fast lookup by multiple criteria
- **Range queries**: Efficient date and amount range filtering

### Memory Management
- Efficient memory usage with optimized data types
- Automatic cleanup of resources
- Memory usage tracking and reporting

## Error Handling

The system includes comprehensive error handling:
- File loading errors
- Data parsing errors
- Type detection failures
- Storage operation errors
- Detailed error reporting and logging
## Project Structure

```
financial-data-parser/
├── src/
│   ├── core/
│   │   ├── excel_processor.py
│   │   ├── data_type_detector.py
│   │   ├── format_parser.py
│   │   ├── data_storage.py
│   │   └── financial_parser.py
│   └── utils/
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── upload.html
│   └── dashboard.html
├── tests/
│   └── test_format_parser.py
├── data/
│   ├── sample/
│   └── processed/
├── cli.py
├── web_app.py
├── main.py
├── requirements.txt
└── README.md
```
