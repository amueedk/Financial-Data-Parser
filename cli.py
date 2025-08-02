#!/usr/bin/env python3
"""
Financial Data Parser - Command Line Interface
Interactive CLI for processing and analyzing financial data
"""

import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from core.financial_parser import FinancialDataParser
import pandas as pd

class FinancialDataCLI:
    def __init__(self):
        self.parser = FinancialDataParser(storage_type='pandas')
        self.current_files = []
        
    def print_banner(self):
        """Print the application banner"""
        print("=" * 60)
        print("💰 Financial Data Parser - CLI Interface")
        print("=" * 60)
        print("📊 Process Excel files, detect data types, parse formats")
        print("🔍 Query and analyze financial data efficiently")
        print("=" * 60)
    
    def print_menu(self):
        """Print the main menu options"""
        print("\n📋 MAIN MENU:")
        print("1. 📁 Load Excel Files")
        print("2. 📊 Aggregate Data")
        print("3. 💾 Export Data")
        print("4. ⚡ Performance Stats")
        print("5. 🧪 Run Tests")
        print("6. ❓ Help")
        print("0. 🚪 Exit")
        print("-" * 40)
    
    def get_user_choice(self, prompt: str = "Enter your choice: ") -> str:
        """Get user input with error handling"""
        try:
            return input(prompt).strip()
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            sys.exit(0)
    
    def load_files(self):
        """Load Excel files from data/sample directory"""
        print("\n📁 LOADING EXCEL FILES")
        print("-" * 40)
        
        # Check for sample files
        sample_dir = "data/sample"
        if not os.path.exists(sample_dir):
            print(f"❌ Sample directory not found: {sample_dir}")
            return
        
        excel_files = []
        for file in os.listdir(sample_dir):
            if file.endswith(('.xlsx', '.xls', '.XLSX')):
                excel_files.append(os.path.join(sample_dir, file))
        
        if not excel_files:
            print("❌ No Excel files found in data/sample/")
            return
        
        print(f"📂 Found {len(excel_files)} Excel file(s):")
        for i, file in enumerate(excel_files, 1):
            print(f"  {i}. {os.path.basename(file)}")
        
        # Process all files
        print("\n🔄 Processing files...")
        try:
            results = self.parser.process_files(
                file_paths=excel_files,
                parse_formats=True,
                create_indexes=True
            )
            
            self.current_files = excel_files
            
            print("✅ Files processed successfully!")
            print(f"📊 Total datasets: {len(results)}")
            
            for file_path, result in results.items():
                file_name = os.path.basename(file_path)
                if isinstance(result, dict):
                    print(f"  📄 {file_name}: {result.get('rows', 0)} rows, {result.get('columns', 0)} columns")
                else:
                    print(f"  📄 {file_name}: Processed successfully")
                
        except Exception as e:
            print(f"❌ Error processing files: {str(e)}")
    
    def aggregate_data(self):
        """Interactive data aggregation"""
        print("\n📊 DATA AGGREGATION")
        print("-" * 40)
        
        if not self.parser.storage.data:
            print("❌ No data loaded. Please load files first.")
            return
        
        # Show available datasets
        datasets = list(self.parser.storage.data.keys())
        print("📊 Available datasets:")
        for i, dataset in enumerate(datasets, 1):
            print(f"  {i}. {dataset}")
        
        # Get dataset choice
        choice = self.get_user_choice("\nSelect dataset (or press Enter for all): ")
        
        if choice.strip():
            try:
                dataset_idx = int(choice) - 1
                if 0 <= dataset_idx < len(datasets):
                    selected_dataset = datasets[dataset_idx]
                    df = self.parser.storage.data[selected_dataset]
                else:
                    print("❌ Invalid choice. Using all datasets.")
                    return
            except ValueError:
                print("❌ Invalid choice. Using all datasets.")
                return
        else:
            print("❌ Please select a specific dataset for aggregation.")
            return
        
        # Analyze columns for better guidance
        print(f"\n📋 Analyzing columns in {selected_dataset}...")
        column_info = self._analyze_columns(df)
        
        # Show column guidance
        numeric_cols = [col for col, info in column_info.items() if info['is_numeric'] and not info['is_date']]
        categorical_cols = [col for col, info in column_info.items() if info['is_categorical']]
        date_cols = [col for col, info in column_info.items() if info['is_date']]
        
        print("\n💡 COLUMN GUIDANCE:")
        print(f"📊 Good for grouping: {', '.join(categorical_cols[:5])}{'...' if len(categorical_cols) > 5 else ''}")
        print(f"🔢 Good for aggregation: {', '.join(numeric_cols[:5])}{'...' if len(numeric_cols) > 5 else ''}")
        if date_cols:
            print(f"📅 Date columns (good for grouping): {', '.join(date_cols[:3])}{'...' if len(date_cols) > 3 else ''}")
        
        # Show available columns with type indicators
        columns = df.columns.tolist()
        print(f"\n📋 Available columns in {selected_dataset}:")
        for i, col in enumerate(columns[:20], 1):  # Show first 20
            info = column_info.get(col, {})
            type_icon = "🔢" if info.get('is_numeric') and not info.get('is_date') else "📊" if info.get('is_categorical') else "📅" if info.get('is_date') else "📝"
            unique_count = info.get('unique_count', '?')
            print(f"  {i}. {type_icon} {col} ({unique_count} unique)")
        if len(columns) > 20:
            print(f"  ... and {len(columns) - 20} more")
        
        # Get group by column
        group_by_input = self.get_user_choice("\nEnter column to group by (number or name): ")
        if not group_by_input.strip():
            print("❌ Please provide a column to group by.")
            return
        
        # Handle column selection (number or name)
        group_by = self._get_column_from_input(group_by_input.strip(), columns)
        if not group_by:
            return
        
        # Validate group by column
        group_info = column_info.get(group_by, {})
        if group_info.get('unique_count', 0) == len(df):
            print(f"❌ Column '{group_by}' has too many unique values ({group_info['unique_count']}). Try a different grouping column.")
            return
        elif group_info.get('unique_count', 0) == 0:
            print(f"❌ Column '{group_by}' has no unique values. Try a different grouping column.")
            return
        
        # Get measure column
        measure_input = self.get_user_choice("Enter column to aggregate (number or name): ")
        if not measure_input.strip():
            print("❌ Please provide a column to aggregate.")
            return
        
        # Handle column selection (number or name)
        measure = self._get_column_from_input(measure_input.strip(), columns)
        if not measure:
            return
        
        # Validate measure column
        measure_info = column_info.get(measure, {})
        if not measure_info.get('is_numeric'):
            print(f"❌ Column '{measure}' is not numeric. Please select a column with numbers.")
            return
        
        print(f"\n📊 Aggregating {measure} by {group_by}...")
        try:
            # Additional validation before aggregation
            if df[group_by].isna().all():
                print(f"❌ Column '{group_by}' contains only null values. Try a different grouping column.")
                return
            
            if df[measure].isna().all():
                print(f"❌ Column '{measure}' contains only null values. Try a different aggregation column.")
                return
            
            result = df.groupby(group_by)[measure].agg(['count', 'sum', 'mean']).round(2)
            result.columns = ['Count', 'Sum', 'Average']
            
            if result.empty:
                print("❌ No aggregation results found.")
                print("💡 This might happen if:")
                print("   • The grouping column has no valid values")
                print("   • The measure column has no numeric data")
                print("   • There are no matching records")
            else:
                print(f"✅ Aggregation complete: {len(result)} groups")
                print(f"📊 Summary: {result['Count'].sum()} total records processed")
                
                # Show some statistics
                if len(result) > 1:
                    print(f"📈 Range: {result['Sum'].min():.2f} to {result['Sum'].max():.2f}")
                    print(f"📊 Average per group: {result['Sum'].mean():.2f}")
                
                print("\n📋 Results:")
                print(result.head(10).to_string())  # Show first 10 results
                if len(result) > 10:
                    print(f"\n... and {len(result) - 10} more groups")
                
                # Show top groups by sum
                print(f"\n🏆 Top 5 groups by total:")
                top_groups = result.nlargest(5, 'Sum')[['Count', 'Sum', 'Average']]
                print(top_groups.to_string())
                
        except Exception as e:
            error_msg = str(e)
            print(f"❌ Error aggregating data: {error_msg}")
            
            # Provide specific guidance based on error type
            if "cannot be performed" in error_msg.lower():
                print("💡 This usually means the column types are incompatible.")
                print("   • Make sure you're aggregating a numeric column")
                print("   • Make sure you're grouping by a categorical column")
            elif "empty" in error_msg.lower():
                print("💡 No data to aggregate. Check if your columns have valid data.")
            else:
                print("💡 Try different columns or check if the data is valid.")
                print("   • Use numeric columns for aggregation (Amount, Price, etc.)")
                print("   • Use categorical columns for grouping (Customer, Product, etc.)")
    
    def _analyze_columns(self, df):
        """Analyze columns for type and characteristics"""
        column_info = {}
        
        for col in df.columns:
            info = {
                'dtype': str(df[col].dtype),
                'unique_count': int(df[col].nunique()),
                'is_numeric': False,
                'is_categorical': False,
                'is_date': False,
                'has_nulls': bool(df[col].isna().any())
            }
            
            # Check if date column
            if 'date' in col.lower() or 'time' in col.lower() or 'datetime' in str(df[col].dtype).lower():
                info['is_date'] = True
                info['is_categorical'] = True  # Dates are good for grouping
            
            # Check if numeric (but not dates)
            if not info['is_date']:
                try:
                    numeric_col = pd.to_numeric(df[col], errors='coerce')
                    info['is_numeric'] = not numeric_col.isna().all()
                except:
                    pass
            
            # Check if categorical (low unique values relative to total, and not dates)
            if not info['is_date']:
                total_rows = len(df)
                if info['unique_count'] < total_rows * 0.1:  # Less than 10% unique values
                    info['is_categorical'] = True
            
            column_info[col] = info
        
        return column_info
    
    def _get_column_from_input(self, user_input: str, columns: List[str]) -> str:
        """Convert user input to column name (handles both numbers and names)"""
        # Try as number first
        try:
            col_idx = int(user_input) - 1
            if 0 <= col_idx < len(columns):
                return columns[col_idx]
            else:
                print(f"❌ Column number {user_input} not found. Available: 1-{len(columns)}")
                return None
        except ValueError:
            # Try as column name
            if user_input in columns:
                return user_input
            else:
                print(f"❌ Column '{user_input}' not found.")
                return None
    
    def export_data(self):
        """Export processed data"""
        print("\n💾 EXPORTING DATA")
        print("-" * 40)
        
        if not self.parser.storage.data:
            print("❌ No data loaded. Please load files first.")
            return
        
        export_dir = "data/processed"
        os.makedirs(export_dir, exist_ok=True)
        
        print(f"📁 Exporting to: {export_dir}")
        
        try:
            export_results = self.parser.export_processed_data(export_dir)
            
            print("✅ Export results:")
            success_count = 0
            total_count = len(export_results)
            
            for dataset, results in export_results.items():
                csv_success = results.get('csv', False)
                json_success = results.get('json', False)
                
                if csv_success and json_success:
                    status = "✅"
                    success_count += 1
                elif csv_success or json_success:
                    status = "⚠️"
                else:
                    status = "❌"
                
                print(f"  {status} {dataset}")
                
                if csv_success:
                    print(f"    📄 CSV: {dataset}.csv")
                if json_success:
                    print(f"    📄 JSON: {dataset}.json")
                if not csv_success and not json_success:
                    print(f"    ❌ Failed to export")
            
            print(f"\n📊 Summary: {success_count}/{total_count} datasets exported successfully")
            if success_count < total_count:
                print("💡 Tip: Close any open files in data/processed/ directory")
                    
        except Exception as e:
            print(f"❌ Error exporting data: {str(e)}")
            print("💡 Tip: Make sure no files are open in data/processed/ directory")
    
    def performance_stats(self):
        """Show performance statistics"""
        print("\n⚡ PERFORMANCE STATISTICS")
        print("-" * 40)
        
        if not self.parser.storage.data:
            print("❌ No data loaded. Please load files first.")
            return
        
        try:
            perf_stats = self.parser.storage.get_performance_stats()
            
            print(f"📊 Total datasets: {perf_stats['total_datasets']}")
            print(f"💾 Total memory usage: {perf_stats['total_memory_usage'] / 1024 / 1024:.2f} MB")
            
            for dataset_name, info in perf_stats['dataset_info'].items():
                print(f"\n📄 {dataset_name}:")
                print(f"  📏 Rows: {info['rows']:,}")
                print(f"  📋 Columns: {info['columns']}")
                print(f"  💾 Memory: {info['memory_usage'] / 1024:.2f} KB")
                print(f"  🔗 Indexes: {info['index_count']}")
                
        except Exception as e:
            print(f"❌ Error getting performance stats: {str(e)}")
    
    def run_tests(self):
        """Run the test suite"""
        print("\n🧪 RUNNING TESTS")
        print("-" * 40)
        
        try:
            import subprocess
            result = subprocess.run(
                ["python", "-m", "unittest", "discover", "tests"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print("✅ All tests passed!")
                print(result.stdout)
            else:
                print("❌ Some tests failed:")
                print(result.stderr)
                
        except Exception as e:
            print(f"❌ Error running tests: {str(e)}")
    
    def show_help(self):
        """Show help information"""
        print("\n❓ HELP & GUIDANCE")
        print("-" * 40)
        print("📊 AGGREGATION FEATURES:")
        print("• Column type analysis (🔢 numeric, 📊 categorical)")
        print("• Smart validation to prevent errors")
        print("• Detailed error messages with tips")
        print("• Column guidance for better combinations")
        print("• Statistics and top groups display")
        print()
        print("💡 AGGREGATION TIPS:")
        print("• Use numeric columns for aggregation (Amount, Price, Quantity)")
        print("• Use categorical columns for grouping (Customer, Product, Date)")
        print("• Avoid columns with too many unique values for grouping")
        print("• Check column information before selecting")
        print()
        print("🔧 COMMON ISSUES:")
        print("• 'Not numeric' error → Choose a column with numbers")
        print("• 'Too many unique values' → Choose a different grouping column")
        print("• 'No results' → Check if columns have valid data")
        print()
        print("📁 FILE SUPPORT:")
        print("• Excel files (.xlsx, .xls, .XLSX)")
        print("• Multiple sheets per file")
        print("• Automatic data type detection")
        print()
        print("💾 EXPORT OPTIONS:")
        print("• CSV format for spreadsheet analysis")
        print("• JSON format for data processing")
        print("• Processed data with parsed formats")
        print()
        print("⚡ PERFORMANCE:")
        print("• Memory usage statistics")
        print("• Processing time tracking")
        print("• Optimized data storage")
        print()
        print("🧪 TESTING:")
        print("• Run tests to verify functionality")
        print("• Check system compatibility")
        print("• Validate data processing")
    
    def run(self):
        """Main CLI loop"""
        self.print_banner()
        
        while True:
            self.print_menu()
            choice = self.get_user_choice()
            
            if choice == "1":
                self.load_files()
            elif choice == "2":
                self.aggregate_data()
            elif choice == "3":
                self.export_data()
            elif choice == "4":
                self.performance_stats()
            elif choice == "5":
                self.run_tests()
            elif choice == "6":
                self.show_help()
            elif choice == "0":
                print("\n👋 Goodbye! Thanks for using Financial Data Parser!")
                self.parser.close()
                break
            else:
                print("❌ Invalid choice. Please try again.")
            
            input("\nPress Enter to continue...")

def main():
    """Main entry point"""
    cli = FinancialDataCLI()
    cli.run()

if __name__ == "__main__":
    main() 