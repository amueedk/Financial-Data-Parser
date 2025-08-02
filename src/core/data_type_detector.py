import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any
import re
from datetime import datetime
import locale
from decimal import Decimal, InvalidOperation


class DataTypeDetector:
    """
    Intelligent column classification system for financial data.
    Detects string, number, and date columns with confidence scores.
    """
    
    def __init__(self):
        # Common financial keywords for string classification
        self.financial_keywords = {
            'account', 'description', 'category', 'reference', 'notes',
            'company', 'address', 'name', 'type', 'status', 'code',
            'bank', 'ledger', 'entry', 'transaction', 'customer',
            'vendor', 'supplier', 'client', 'branch', 'department'
        }
        
        # Currency symbols and formats
        self.currency_symbols = ['$', '€', '£', '¥', '₹', '₽', '₩', '₪', '₦', '₨']
        
        # Date patterns
        self.date_patterns = [
            r'\d{1,2}/\d{1,2}/\d{2,4}',  # MM/DD/YYYY or DD/MM/YYYY
            r'\d{4}-\d{1,2}-\d{1,2}',    # YYYY-MM-DD
            r'\d{1,2}-\d{1,2}-\d{2,4}',  # DD-MM-YYYY
            r'\d{1,2}\s+[A-Za-z]{3}\s+\d{4}',  # DD MON YYYY
            r'[A-Za-z]{3}\s+\d{1,2},\s+\d{4}',  # MON DD, YYYY
            r'Q[1-4]\s+\d{4}',  # Quarter format
            r'\d{5}',  # Excel serial date
        ]
        
        # Number patterns
        self.number_patterns = [
            r'^[\d,]+\.?\d*$',  # Basic number
            r'^[\d,]+\.?\d*[KMB]?$',  # With abbreviations
            r'^\([\d,]+\.?\d*\)$',  # Negative in parentheses
            r'^[\d,]+\.?\d*-$',  # Trailing negative
        ]
    
    def analyze_column(self, column_data: pd.Series) -> Dict[str, Any]:
        """
        Analyze a column and determine its data type with confidence scores.
        
        Args:
            column_data: Pandas Series containing the column data
            
        Returns:
            Dictionary with detected type, confidence, and metadata
        """
        # Remove null values for analysis
        non_null_data = column_data.dropna()
        
        if len(non_null_data) == 0:
            return {
                'type': 'unknown',
                'confidence': 0.0,
                'metadata': {'reason': 'All values are null'}
            }
        
        # Convert to string for pattern matching
        sample_values = non_null_data.astype(str).head(100)
        
        # Try each type detection
        date_result = self._detect_date_format(sample_values)
        number_result = self._detect_number_format(sample_values)
        string_result = self._classify_string_type(sample_values)
        
        # Compare confidence scores
        results = [
            ('date', date_result),
            ('number', number_result),
            ('string', string_result)
        ]
        
        # Find the type with highest confidence
        best_type = max(results, key=lambda x: x[1]['confidence'])
        
        return {
            'type': best_type[0],
            'confidence': best_type[1]['confidence'],
            'metadata': best_type[1]['metadata'],
            'all_scores': {
                'date': date_result['confidence'],
                'number': number_result['confidence'],
                'string': string_result['confidence']
            }
        }
    
    def _detect_date_format(self, sample_values: pd.Series) -> Dict[str, Any]:
        """
        Detect if the column contains date values.
        
        Args:
            sample_values: Sample values to analyze
            
        Returns:
            Dictionary with confidence score and date format metadata
        """
        date_count = 0
        total_count = len(sample_values)
        detected_formats = set()
        
        for value in sample_values:
            value_str = str(value).strip()
            
            # Check for Excel serial dates (numbers between 1 and 999999)
            if value_str.isdigit():
                num_val = int(value_str)
                if 1 <= num_val <= 999999:
                    # This could be an Excel serial date
                    date_count += 1
                    detected_formats.add('excel_serial')
                    continue
            
            # Check for date patterns
            for pattern in self.date_patterns:
                if re.match(pattern, value_str, re.IGNORECASE):
                    date_count += 1
                    detected_formats.add(pattern)
                    break
            
            # Try parsing with dateutil
            try:
                from dateutil import parser
                parser.parse(value_str)
                date_count += 1
                detected_formats.add('dateutil_parsable')
            except:
                pass
        
        confidence = date_count / total_count if total_count > 0 else 0.0
        
        return {
            'confidence': confidence,
            'metadata': {
                'detected_formats': list(detected_formats),
                'date_count': date_count,
                'total_count': total_count
            }
        }
    
    def _detect_number_format(self, sample_values: pd.Series) -> Dict[str, Any]:
        """
        Detect if the column contains numeric values.
        
        Args:
            sample_values: Sample values to analyze
            
        Returns:
            Dictionary with confidence score and number format metadata
        """
        number_count = 0
        total_count = len(sample_values)
        detected_formats = set()
        currency_detected = False
        
        for value in sample_values:
            value_str = str(value).strip()
            
            # Check for currency symbols
            if any(symbol in value_str for symbol in self.currency_symbols):
                currency_detected = True
                detected_formats.add('currency')
            
            # Check number patterns
            for pattern in self.number_patterns:
                if re.match(pattern, value_str):
                    number_count += 1
                    detected_formats.add(pattern)
                    break
            
            # Try parsing as decimal
            try:
                # Remove currency symbols and commas for parsing
                clean_value = value_str
                for symbol in self.currency_symbols:
                    clean_value = clean_value.replace(symbol, '')
                clean_value = clean_value.replace(',', '')
                
                # Handle negative formats
                if clean_value.endswith('-'):
                    clean_value = '-' + clean_value[:-1]
                elif clean_value.startswith('(') and clean_value.endswith(')'):
                    clean_value = '-' + clean_value[1:-1]
                
                # Handle abbreviations
                if clean_value.upper().endswith('K'):
                    clean_value = str(float(clean_value[:-1]) * 1000)
                elif clean_value.upper().endswith('M'):
                    clean_value = str(float(clean_value[:-1]) * 1000000)
                elif clean_value.upper().endswith('B'):
                    clean_value = str(float(clean_value[:-1]) * 1000000000)
                
                Decimal(clean_value)
                number_count += 1
                detected_formats.add('decimal_parsable')
                
            except (InvalidOperation, ValueError):
                pass
        
        confidence = number_count / total_count if total_count > 0 else 0.0
        
        return {
            'confidence': confidence,
            'metadata': {
                'detected_formats': list(detected_formats),
                'currency_detected': currency_detected,
                'number_count': number_count,
                'total_count': total_count
            }
        }
    
    def _classify_string_type(self, sample_values: pd.Series) -> Dict[str, Any]:
        """
        Classify string columns based on content analysis.
        
        Args:
            sample_values: Sample values to analyze
            
        Returns:
            Dictionary with confidence score and string classification metadata
        """
        total_count = len(sample_values)
        if total_count == 0:
            return {'confidence': 0.0, 'metadata': {}}
        
        # Analyze string characteristics
        avg_length = np.mean([len(str(val)) for val in sample_values])
        unique_ratio = len(sample_values.unique()) / total_count
        
        # Check for financial keywords
        keyword_count = 0
        for value in sample_values:
            value_lower = str(value).lower()
            if any(keyword in value_lower for keyword in self.financial_keywords):
                keyword_count += 1
        
        keyword_ratio = keyword_count / total_count
        
        # Calculate confidence based on string characteristics
        confidence = 0.0
        
        # High confidence if contains financial keywords
        if keyword_ratio > 0.3:
            confidence += 0.4
        
        # Medium confidence for reasonable string characteristics
        if 5 <= avg_length <= 100:
            confidence += 0.3
        
        # Lower confidence for very high uniqueness (might be IDs)
        if unique_ratio < 0.8:
            confidence += 0.2
        
        # Default confidence for string-like data
        confidence = max(confidence, 0.1)
        
        return {
            'confidence': min(confidence, 1.0),
            'metadata': {
                'average_length': avg_length,
                'unique_ratio': unique_ratio,
                'keyword_ratio': keyword_ratio,
                'financial_keywords_found': keyword_count
            }
        }
    
    def detect_column_types(self, dataframe: pd.DataFrame) -> Dict[str, Dict]:
        """
        Detect types for all columns in a DataFrame.
        
        Args:
            dataframe: Pandas DataFrame to analyze
            
        Returns:
            Dictionary with column names as keys and type information as values
        """
        column_types = {}
        
        for column in dataframe.columns:
            column_types[column] = self.analyze_column(dataframe[column])
        
        return column_types
    
    def get_type_summary(self, column_types: Dict[str, Dict]) -> Dict[str, List[str]]:
        """
        Get a summary of detected column types.
        
        Args:
            column_types: Dictionary of column type analysis results
            
        Returns:
            Dictionary with type categories and column lists
        """
        summary = {
            'string_columns': [],
            'number_columns': [],
            'date_columns': [],
            'unknown_columns': []
        }
        
        for column, analysis in column_types.items():
            detected_type = analysis['type']
            if detected_type == 'string':
                summary['string_columns'].append(column)
            elif detected_type == 'number':
                summary['number_columns'].append(column)
            elif detected_type == 'date':
                summary['date_columns'].append(column)
            else:
                summary['unknown_columns'].append(column)
        
        return summary 