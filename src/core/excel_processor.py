import pandas as pd
import openpyxl
import numpy as np
from typing import Dict, List, Tuple, Optional
import os


class ExcelProcessor:
    """
    Handles Excel file processing with support for multiple worksheets.
    Provides basic file information and data extraction capabilities.
    """
    
    def __init__(self):
        self.loaded_files = {}
        self.file_info = {}
    
    def load_files(self, file_paths: List[str]) -> Dict[str, bool]:
        """
        Load multiple Excel files and store their information.
        
        Args:
            file_paths: List of file paths to load
            
        Returns:
            Dictionary with file names as keys and success status as values
        """
        results = {}
        
        for file_path in file_paths:
            if not os.path.exists(file_path):
                results[file_path] = False
                continue
                
            try:
                # Load with openpyxl for detailed information
                workbook = openpyxl.load_workbook(file_path, data_only=True)
                
                # Store workbook object
                self.loaded_files[file_path] = {
                    'workbook': workbook,
                    'sheets': {}
                }
                
                # Extract sheet information
                sheet_info = {}
                for sheet_name in workbook.sheetnames:
                    sheet = workbook[sheet_name]
                    sheet_info[sheet_name] = {
                        'dimensions': f"{sheet.max_row} rows x {sheet.max_column} columns",
                        'max_row': sheet.max_row,
                        'max_column': sheet.max_column
                    }
                
                self.file_info[file_path] = {
                    'sheets': sheet_info,
                    'total_sheets': len(workbook.sheetnames),
                    'sheet_names': workbook.sheetnames
                }
                
                results[file_path] = True
                
            except Exception as e:
                print(f"Error loading {file_path}: {str(e)}")
                results[file_path] = False
        
        return results
    
    def get_sheet_info(self, file_path: str) -> Dict:
        """
        Get detailed information about all sheets in a file.
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            Dictionary containing sheet information
        """
        if file_path not in self.file_info:
            raise ValueError(f"File {file_path} not loaded")
        
        return self.file_info[file_path]
    
    def extract_data(self, file_path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """
        Extract data from a specific sheet or all sheets.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Specific sheet name (if None, returns first sheet)
            
        Returns:
            Pandas DataFrame containing the extracted data
        """
        if file_path not in self.loaded_files:
            raise ValueError(f"File {file_path} not loaded")
        
        try:
            if sheet_name is None:
                # Return first sheet
                sheet_name = self.file_info[file_path]['sheet_names'][0]
            
            # Read with pandas for better data handling
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            # Store in loaded_files for caching
            self.loaded_files[file_path]['sheets'][sheet_name] = df
            
            return df
            
        except Exception as e:
            print(f"Error extracting data from {file_path}, sheet {sheet_name}: {str(e)}")
            return pd.DataFrame()
    
    def extract_all_sheets(self, file_path: str) -> Dict[str, pd.DataFrame]:
        """
        Extract data from all sheets in a file.
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            Dictionary with sheet names as keys and DataFrames as values
        """
        if file_path not in self.loaded_files:
            raise ValueError(f"File {file_path} not loaded")
        
        all_sheets = {}
        
        for sheet_name in self.file_info[file_path]['sheet_names']:
            df = self.extract_data(file_path, sheet_name)
            all_sheets[sheet_name] = df
        
        return all_sheets
    
    def preview_data(self, file_path: str, sheet_name: Optional[str] = None, rows: int = 5) -> pd.DataFrame:
        """
        Preview data from a specific sheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Specific sheet name (if None, uses first sheet)
            rows: Number of rows to preview
            
        Returns:
            DataFrame with preview data
        """
        df = self.extract_data(file_path, sheet_name)
        return df.head(rows)
    
    def get_column_names(self, file_path: str, sheet_name: Optional[str] = None) -> List[str]:
        """
        Get column names from a specific sheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Specific sheet name (if None, uses first sheet)
            
        Returns:
            List of column names
        """
        df = self.extract_data(file_path, sheet_name)
        return list(df.columns)
    
    def get_data_info(self, file_path: str, sheet_name: Optional[str] = None) -> Dict:
        """
        Get comprehensive information about the data in a sheet.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Specific sheet name (if None, uses first sheet)
            
        Returns:
            Dictionary with data information
        """
        df = self.extract_data(file_path, sheet_name)
        
        info = {
            'shape': df.shape,
            'columns': list(df.columns),
            'dtypes': df.dtypes.to_dict(),
            'null_counts': df.isnull().sum().to_dict(),
            'memory_usage': df.memory_usage(deep=True).sum(),
            'sample_values': {}
        }
        
        # Get sample values for each column
        for col in df.columns:
            non_null_values = df[col].dropna()
            if len(non_null_values) > 0:
                info['sample_values'][col] = non_null_values.head(3).tolist()
        
        return info
