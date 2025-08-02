"""
Financial Data Parser - Main Script
Demonstrates the complete financial data parsing system.
"""

import os
import sys
import json
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from core.financial_parser import FinancialDataParser


def main():
    """
    Main function to demonstrate the financial data parser system.
    """
    print("=" * 60)
    print("Financial Data Parser System")
    print("=" * 60)
    
    # Initialize the parser
    parser = FinancialDataParser(storage_type='pandas')
    
    # Define file paths
    file_paths = [
        'data/sample/KH_Bank.XLSX',
        'data/sample/Customer_Ledger_Entries_FULL.xlsx'
    ]
    
    # Check if files exist
    existing_files = []
    for file_path in file_paths:
        if os.path.exists(file_path):
            existing_files.append(file_path)
            print(f"✓ Found: {file_path}")
        else:
            print(f"✗ Missing: {file_path}")
    
    if not existing_files:
        print("No files found to process. Please ensure the sample files are in data/sample/")
        return
    
    print(f"\nProcessing {len(existing_files)} files...")
    
    # Process files
    print("\nPhase 1: Processing Excel Files")
    print("-" * 40)
    
    results = parser.process_files(
        file_paths=existing_files,
        parse_formats=True,
        create_indexes=True
    )
    
    # Display results
    print(f"\nProcessing completed in {results['processing_time']:.2f} seconds")
    print(f"Files processed: {len(results['files_processed'])}")
    print(f"Files failed: {len(results['files_failed'])}")
    print(f"Total datasets: {results['total_datasets']}")
    
    # Display summary
    summary = results['summary']
    print(f"\nData Summary:")
    print(f"  Total rows: {summary['total_rows']:,}")
    print(f"  Total columns: {summary['total_columns']:,}")
    print(f"  Memory usage: {summary['memory_usage'] / 1024 / 1024:.2f} MB")
    
    # Display type distribution
    type_dist = summary['type_distribution']
    print(f"\nData Type Distribution:")
    for data_type, count in type_dist.items():
        print(f"  {data_type.capitalize()}: {count}")
    
    # Get data overview
    print("\nPhase 2: Data Overview")
    print("-" * 40)
    
    overview = parser.get_data_overview()
    
    for dataset_name, dataset_info in overview['datasets'].items():
        print(f"\nDataset: {dataset_name}")
        print(f"  Shape: {dataset_info['shape']}")
        print(f"  Memory: {dataset_info['memory_usage'] / 1024:.2f} KB")
        print(f"  Columns: {len(dataset_info['columns'])}")
        
        # Show column types
        column_types = dataset_info['column_types']
        type_summary = {}
        for col, info in column_types.items():
            col_type = info['type']
            type_summary[col_type] = type_summary.get(col_type, 0) + 1
        
        print(f"  Column types: {type_summary}")
    
    # Demonstrate querying
    print("\nPhase 3: Data Querying Examples")
    print("-" * 40)
    
    # Example queries
    queries = [
        {
            'name': 'Sample Query 1',
            'filters': {},
            'description': 'Get first 5 rows from all datasets'
        },
        {
            'name': 'Sample Query 2',
            'filters': {'_dataset': 'KH_Bank.XLSX_Sheet1'},
            'description': 'Get data from specific dataset'
        }
    ]
    
    for query in queries:
        print(f"\n{query['name']}: {query['description']}")
        try:
            result = parser.query_data(query['filters'])
            print(f"  Results: {len(result)} rows")
            if not result.empty:
                print(f"  Columns: {list(result.columns)}")
                print(f"  Sample data:")
                print(result.head(3).to_string())
        except Exception as e:
            print(f"  Error: {str(e)}")
    
    # Demonstrate aggregation
    print("\nPhase 4: Data Aggregation Examples")
    print("-" * 40)
    
    # Example aggregations
    aggregations = [
        {
            'name': 'Basic Count',
            'group_by': ['_dataset'],
            'measures': [],
            'description': 'Count records by dataset'
        }
    ]
    
    for agg in aggregations:
        print(f"\n{agg['name']}: {agg['description']}")
        try:
            result = parser.aggregate_data(
                group_by=agg['group_by'],
                measures=agg['measures']
            )
            print(f"  Results: {len(result)} groups")
            if not result.empty:
                print(result.to_string())
        except Exception as e:
            print(f"  Error: {str(e)}")
    
    # Export processed data
    print("\nPhase 5: Exporting Data")
    print("-" * 40)
    
    export_results = parser.export_processed_data()
    print(f"Export results:")
    for dataset, results in export_results.items():
        print(f"  {dataset}: CSV={results['csv']}, JSON={results['json']}")
    
    # Generate report
    print("\nPhase 6: Generating Report")
    print("-" * 40)
    
    report_success = parser.generate_report('processing_report.json')
    if report_success:
        print("✓ Processing report generated: processing_report.json")
    else:
        print("✗ Failed to generate processing report")
    
    # Performance statistics
    print("\nPhase 7: Performance Statistics")
    print("-" * 40)
    
    perf_stats = parser.storage.get_performance_stats()
    print(f"Total datasets: {perf_stats['total_datasets']}")
    print(f"Total memory usage: {perf_stats['total_memory_usage'] / 1024 / 1024:.2f} MB")
    
    for dataset_name, info in perf_stats['dataset_info'].items():
        print(f"\n{dataset_name}:")
        print(f"  Rows: {info['rows']:,}")
        print(f"  Columns: {info['columns']}")
        print(f"  Memory: {info['memory_usage'] / 1024:.2f} KB")
        print(f"  Indexes: {info['index_count']}")
    
    # Clean up
    parser.close()
    
    print("\n" + "=" * 60)
    print("Financial Data Parser Demo Completed!")
    print("=" * 60)


if __name__ == "__main__":
    main() 