import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any, Optional
import os
from datetime import datetime
import json

from .excel_processor import ExcelProcessor
from .data_type_detector import DataTypeDetector
from .format_parser import FormatParser
from .data_storage import DataStorage


class FinancialDataParser:
    """
    Main financial data parsing system that integrates all components.
    Provides a unified interface for processing Excel files with intelligent
    data type detection, format parsing, and optimized storage.
    """
    
    def __init__(self, storage_type: str = 'pandas'):
        """
        Initialize the financial data parser.
        
        Args:
            storage_type: Type of storage system to use
        """
        self.excel_processor = ExcelProcessor()
        self.type_detector = DataTypeDetector()
        self.format_parser = FormatParser()
        self.storage = DataStorage(storage_type)
        
        self.processed_files = {}
        self.parsing_results = {}
    
    def process_files(self, file_paths: List[str], 
                     parse_formats: bool = True,
                     create_indexes: bool = True) -> Dict[str, Any]:
        """
        Process multiple Excel files with full pipeline.
        
        Args:
            file_paths: List of file paths to process
            parse_formats: Whether to parse and normalize formats
            create_indexes: Whether to create indexes for fast retrieval
            
        Returns:
            Dictionary with processing results
        """
        results = {
            'files_processed': [],
            'files_failed': [],
            'total_datasets': 0,
            'processing_time': None,
            'summary': {}
        }
        
        start_time = datetime.now()
        
        # Load files
        load_results = self.excel_processor.load_files(file_paths)
        
        for file_path, success in load_results.items():
            if not success:
                results['files_failed'].append(file_path)
                continue
            
            try:
                # Process each file
                file_result = self._process_single_file(file_path, parse_formats, create_indexes)
                results['files_processed'].append({
                    'file_path': file_path,
                    'result': file_result
                })
                results['total_datasets'] += file_result['datasets_processed']
                
            except Exception as e:
                print(f"Error processing {file_path}: {str(e)}")
                results['files_failed'].append(file_path)
        
        results['processing_time'] = (datetime.now() - start_time).total_seconds()
        
        # Generate summary
        results['summary'] = self._generate_processing_summary()
        
        return results
    
    def _process_single_file(self, file_path: str, parse_formats: bool, 
                           create_indexes: bool) -> Dict[str, Any]:
        """
        Process a single Excel file through the complete pipeline.
        
        Args:
            file_path: Path to the Excel file
            parse_formats: Whether to parse formats
            create_indexes: Whether to create indexes
            
        Returns:
            Dictionary with processing results
        """
        file_result = {
            'file_path': file_path,
            'sheets_processed': 0,
            'datasets_processed': 0,
            'column_types_detected': {},
            'parsing_summary': {},
            'storage_info': {}
        }
        
        # Get file information
        file_info = self.excel_processor.get_sheet_info(file_path)
        
        # Process each sheet
        for sheet_name in file_info['sheet_names']:
            try:
                # Extract data
                df = self.excel_processor.extract_data(file_path, sheet_name)
                
                if df.empty:
                    continue
                
                # Detect column types
                column_types = self.type_detector.detect_column_types(df)
                file_result['column_types_detected'][sheet_name] = column_types
                
                # Parse formats if requested
                if parse_formats:
                    df = self._parse_dataframe_formats(df, column_types)
                
                # Store data
                dataset_name = f"{os.path.basename(file_path)}_{sheet_name}"
                success = self.storage.store_data(dataset_name, df, column_types)
                
                if success:
                    file_result['sheets_processed'] += 1
                    file_result['datasets_processed'] += 1
                    
                    # Get parsing summary
                    if parse_formats:
                        file_result['parsing_summary'][sheet_name] = self._get_parsing_summary(
                            df, column_types)
                    
                    # Get storage info
                    file_result['storage_info'][sheet_name] = self.storage.get_dataset_info(dataset_name)
                
            except Exception as e:
                print(f"Error processing sheet {sheet_name} in {file_path}: {str(e)}")
        
        return file_result
    
    def _parse_dataframe_formats(self, df: pd.DataFrame, 
                                column_types: Dict[str, Dict]) -> pd.DataFrame:
        """
        Parse formats for all columns in a DataFrame.
        
        Args:
            df: DataFrame to parse
            column_types: Column type information
            
        Returns:
            DataFrame with parsed columns added
        """
        parsed_df = df.copy()
        
        for column, type_info in column_types.items():
            if column in df.columns:
                data_type = type_info['type']
                parsed_df = self.format_parser.parse_dataframe_column(
                    parsed_df, column, data_type)
        
        return parsed_df
    
    def _get_parsing_summary(self, df: pd.DataFrame, 
                            column_types: Dict[str, Dict]) -> Dict[str, Any]:
        """
        Get parsing summary for all columns.
        
        Args:
            df: DataFrame that was parsed
            column_types: Column type information
            
        Returns:
            Dictionary with parsing summary
        """
        summary = {}
        
        for column, type_info in column_types.items():
            if column in df.columns:
                data_type = type_info['type']
                summary[column] = self.format_parser.get_parsing_summary(
                    df, column, data_type)
        
        return summary
    
    def _generate_processing_summary(self) -> Dict[str, Any]:
        """
        Generate overall processing summary.
        
        Returns:
            Dictionary with processing summary
        """
        summary = {
            'total_files': len(self.storage.data),
            'total_rows': sum(df.shape[0] for df in self.storage.data.values()),
            'total_columns': sum(df.shape[1] for df in self.storage.data.values()),
            'memory_usage': self.storage.get_performance_stats()['total_memory_usage'],
            'type_distribution': self._get_type_distribution(),
            'storage_performance': self.storage.get_performance_stats()
        }
        
        return summary
    
    def _get_type_distribution(self) -> Dict[str, int]:
        """
        Get distribution of detected data types across all datasets.
        
        Returns:
            Dictionary with type counts
        """
        type_counts = {'string': 0, 'number': 0, 'date': 0, 'unknown': 0}
        
        for dataset_name in self.storage.data.keys():
            if dataset_name in self.storage.metadata:
                column_types = self.storage.metadata[dataset_name]['column_types']
                for col_info in column_types.values():
                    detected_type = col_info.get('type', 'unknown')
                    type_counts[detected_type] += 1
        
        return type_counts
    
    def query_data(self, filters: Dict[str, Any], 
                   dataset_names: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Query data across multiple datasets.
        
        Args:
            filters: Dictionary of filters to apply
            dataset_names: Specific datasets to query (if None, queries all)
            
        Returns:
            Combined filtered DataFrame
        """
        if dataset_names is None:
            dataset_names = list(self.storage.data.keys())
        
        results = []
        
        for dataset_name in dataset_names:
            if dataset_name in self.storage.data:
                try:
                    filtered_df = self.storage.query_by_criteria(dataset_name, filters)
                    if not filtered_df.empty:
                        filtered_df['_dataset'] = dataset_name
                        results.append(filtered_df)
                except Exception as e:
                    print(f"Error querying {dataset_name}: {str(e)}")
        
        if results:
            return pd.concat(results, ignore_index=True)
        else:
            return pd.DataFrame()
    
    def aggregate_data(self, group_by: List[str], measures: List[str],
                      filters: Optional[Dict[str, Any]] = None,
                      dataset_names: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Aggregate data across multiple datasets.
        
        Args:
            group_by: Columns to group by
            measures: Columns to aggregate
            filters: Optional filters to apply
            dataset_names: Specific datasets to aggregate (if None, uses all)
            
        Returns:
            Aggregated DataFrame
        """
        if dataset_names is None:
            dataset_names = list(self.storage.data.keys())
        
        results = []
        
        for dataset_name in dataset_names:
            if dataset_name in self.storage.data:
                try:
                    # Apply filters if provided
                    if filters:
                        df = self.storage.query_by_criteria(dataset_name, filters)
                    else:
                        df = self.storage.data[dataset_name]
                    
                    if not df.empty:
                        # Check if required columns exist
                        available_group_by = [col for col in group_by if col in df.columns]
                        available_measures = [col for col in measures if col in df.columns]
                        
                        if available_group_by and available_measures:
                            agg_result = self.storage.aggregate_data(
                                dataset_name, available_group_by, available_measures)
                            agg_result['_dataset'] = dataset_name
                            results.append(agg_result)
                
                except Exception as e:
                    print(f"Error aggregating {dataset_name}: {str(e)}")
        
        if results:
            return pd.concat(results, ignore_index=True)
        else:
            return pd.DataFrame()
    
    def get_data_overview(self) -> Dict[str, Any]:
        """
        Get comprehensive overview of all processed data.
        
        Returns:
            Dictionary with data overview
        """
        overview = {
            'datasets': {},
            'type_summary': self._get_type_distribution(),
            'performance_stats': self.storage.get_performance_stats(),
            'file_info': {}
        }
        
        for dataset_name in self.storage.data.keys():
            try:
                overview['datasets'][dataset_name] = self.storage.get_dataset_info(dataset_name)
            except Exception as e:
                print(f"Error getting info for {dataset_name}: {str(e)}")
        
        return overview
    
    def export_processed_data(self, output_dir: str = 'data/processed') -> Dict[str, bool]:
        """
        Export all processed data to various formats.
        
        Args:
            output_dir: Directory to export data to
            
        Returns:
            Dictionary with export results
        """
        os.makedirs(output_dir, exist_ok=True)
        
        export_results = {}
        
        for dataset_name in self.storage.data.keys():
            try:
                # Export to CSV
                csv_path = os.path.join(output_dir, f"{dataset_name}.csv")
                success_csv = self.storage.export_data(dataset_name, 'csv', csv_path)
                
                # Export to JSON
                json_path = os.path.join(output_dir, f"{dataset_name}.json")
                success_json = self.storage.export_data(dataset_name, 'json', json_path)
                
                export_results[dataset_name] = {
                    'csv': success_csv,
                    'json': success_json
                }
                
            except Exception as e:
                print(f"Error exporting {dataset_name}: {str(e)}")
                export_results[dataset_name] = {'csv': False, 'json': False}
        
        return export_results
    
    def generate_report(self, output_file: str = 'processing_report.json') -> bool:
        """
        Generate a comprehensive processing report.
        
        Args:
            output_file: Path to save the report
            
        Returns:
            Success status
        """
        try:
            report = {
                'timestamp': datetime.now().isoformat(),
                'overview': self.get_data_overview(),
                'performance_stats': self.storage.get_performance_stats(),
                'parsing_results': self.parsing_results
            }
            
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            return True
            
        except Exception as e:
            print(f"Error generating report: {str(e)}")
            return False
    
    def close(self):
        """
        Clean up resources and close connections.
        """
        self.storage.close() 