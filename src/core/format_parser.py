import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any, Optional, Union
import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import locale
from dateutil import parser as date_parser


class FormatParser:
    """
    Handles parsing of various financial data formats including amounts, dates, and special formats.
    """
    
    def __init__(self):
        # Currency symbols and their multipliers
        self.currency_symbols = {
            '$': 'USD', '€': 'EUR', '£': 'GBP', '¥': 'JPY', '₹': 'INR',
            '₽': 'RUB', '₩': 'KRW', '₪': 'ILS', '₦': 'NGN', '₨': 'PKR'
        }
        
        # Abbreviation multipliers
        self.abbreviation_multipliers = {
            'K': 1000,
            'M': 1000000,
            'B': 1000000000,
            'T': 1000000000000
        }
        
        # Date format patterns
        self.date_patterns = {
            'MM/DD/YYYY': r'(\d{1,2})/(\d{1,2})/(\d{4})',
            'DD/MM/YYYY': r'(\d{1,2})/(\d{1,2})/(\d{4})',
            'YYYY-MM-DD': r'(\d{4})-(\d{1,2})-(\d{1,2})',
            'DD-MM-YYYY': r'(\d{1,2})-(\d{1,2})-(\d{4})',
            'DD MON YYYY': r'(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})',
            'MON DD, YYYY': r'([A-Za-z]{3})\s+(\d{1,2}),\s+(\d{4})',
            'Q1-YYYY': r'Q([1-4])-(\d{4})',
            'YYYY-Q1': r'(\d{4})-Q([1-4])'
        }
        
        # Month abbreviations
        self.month_abbreviations = {
            'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
            'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
        }
    
    def parse_amount(self, value: Any, detected_format: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse amount values with various formats.
        
        Args:
            value: The amount value to parse
            detected_format: Previously detected format (optional)
            
        Returns:
            Dictionary with parsed amount, currency, and metadata
        """
        if pd.isna(value):
            return {
                'parsed_value': None,
                'currency': None,
                'is_negative': False,
                'original_format': None,
                'error': 'Null value'
            }
        
        value_str = str(value).strip()
        original_value = value_str
        
        # Handle negative formats first
        is_negative = False
        if value_str.startswith('(') and value_str.endswith(')'):
            is_negative = True
            value_str = value_str[1:-1]
        elif value_str.endswith('-'):
            is_negative = True
            value_str = value_str[:-1]
        elif value_str.startswith('-'):
            is_negative = True
            value_str = value_str[1:]
        
        # Detect currency
        detected_currency = None
        for symbol, currency in self.currency_symbols.items():
            if symbol in value_str:
                detected_currency = currency
                value_str = value_str.replace(symbol, '')
                break
        
        # Remove spaces
        value_str = value_str.replace(' ', '')

        # Robustly handle number format (US vs European)
        if ',' in value_str and '.' in value_str:
            # Both present: decide by last occurrence
            if value_str.rfind(',') > value_str.rfind('.'):
                # European: 1.234,56 -> 1234.56
                value_str = value_str.replace('.', '').replace(',', '.')
            else:
                # US: 1,234.56 -> 1234.56
                value_str = value_str.replace(',', '')
        elif ',' in value_str and '.' not in value_str:
            # Only comma present
            if value_str.count(',') == 1 and len(value_str.split(',')[1]) <= 2:
                # Likely decimal: 1234,56 -> 1234.56
                value_str = value_str.replace(',', '.')
            else:
                # Likely thousands: 1,234 -> 1234
                value_str = value_str.replace(',', '')
        # else: only . or neither, do nothing

        # Handle abbreviations (K, M, B, T)
        multiplier = 1
        for abbrev, mult in self.abbreviation_multipliers.items():
            if value_str.upper().endswith(abbrev):
                multiplier = mult
                value_str = value_str[:-1]
                break
        
        # Try to parse as decimal
        try:
            numeric_value = Decimal(value_str) * multiplier
            if is_negative:
                numeric_value = -numeric_value
            
            return {
                'parsed_value': float(numeric_value),
                'currency': detected_currency,
                'is_negative': is_negative,
                'original_format': original_value,
                'multiplier_used': multiplier,
                'error': None
            }
            
        except (InvalidOperation, ValueError) as e:
            return {
                'parsed_value': None,
                'currency': detected_currency,
                'is_negative': is_negative,
                'original_format': original_value,
                'error': f'Failed to parse: {str(e)}'
            }
    
    def parse_date(self, value: Any, detected_format: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse date values with various formats.
        
        Args:
            value: The date value to parse
            detected_format: Previously detected format (optional)
            
        Returns:
            Dictionary with parsed date and metadata
        """
        if pd.isna(value):
            return {
                'parsed_date': None,
                'detected_format': None,
                'error': 'Null value'
            }
        
        value_str = str(value).strip()
        original_value = value_str
        
        # Handle Excel serial dates
        if value_str.isdigit():
            try:
                serial_date = int(value_str)
                if 1 <= serial_date <= 999999:
                    # Convert Excel serial date to datetime
                    # Excel dates start from January 1, 1900
                    excel_epoch = datetime(1900, 1, 1)
                    parsed_date = excel_epoch + pd.Timedelta(days=serial_date - 2)
                    
                    return {
                        'parsed_date': parsed_date,
                        'detected_format': 'excel_serial',
                        'serial_number': serial_date,
                        'error': None
                    }
            except ValueError:
                pass
        
        # Try parsing with dateutil first
        try:
            parsed_date = date_parser.parse(value_str)
            return {
                'parsed_date': parsed_date,
                'detected_format': 'dateutil_parsable',
                'error': None
            }
        except:
            pass
        
        # Try specific patterns
        for format_name, pattern in self.date_patterns.items():
            match = re.match(pattern, value_str, re.IGNORECASE)
            if match:
                try:
                    if format_name == 'MM/DD/YYYY':
                        month, day, year = map(int, match.groups())
                        parsed_date = datetime(year, month, day)
                    elif format_name == 'DD/MM/YYYY':
                        day, month, year = map(int, match.groups())
                        parsed_date = datetime(year, month, day)
                    elif format_name == 'YYYY-MM-DD':
                        year, month, day = map(int, match.groups())
                        parsed_date = datetime(year, month, day)
                    elif format_name == 'DD-MM-YYYY':
                        day, month, year = map(int, match.groups())
                        parsed_date = datetime(year, month, day)
                    elif format_name == 'DD MON YYYY':
                        day, month_abbr, year = match.groups()
                        month = self.month_abbreviations[month_abbr.upper()]
                        parsed_date = datetime(int(year), month, int(day))
                    elif format_name == 'MON DD, YYYY':
                        month_abbr, day, year = match.groups()
                        month = self.month_abbreviations[month_abbr.upper()]
                        parsed_date = datetime(int(year), month, int(day))
                    elif format_name == 'Q1-YYYY':
                        quarter, year = match.groups()
                        month = (int(quarter) - 1) * 3 + 1
                        parsed_date = datetime(int(year), month, 1)
                    elif format_name == 'YYYY-Q1':
                        year, quarter = match.groups()
                        month = (int(quarter) - 1) * 3 + 1
                        parsed_date = datetime(int(year), month, 1)
                    
                    return {
                        'parsed_date': parsed_date,
                        'detected_format': format_name,
                        'error': None
                    }
                    
                except (ValueError, KeyError):
                    continue
        
        # Handle quarter format without regex
        if value_str.upper().startswith('Q') and len(value_str) >= 6:
            try:
                # Extract quarter and year from "Q4 2023" format
                parts = value_str.split()
                if len(parts) == 2 and parts[0].upper().startswith('Q'):
                    quarter = int(parts[0][1])
                    year = int(parts[1])
                    if 1 <= quarter <= 4:
                        month = (quarter - 1) * 3 + 1
                        parsed_date = datetime(year, month, 1)
                        return {
                            'parsed_date': parsed_date,
                            'detected_format': 'quarter_format',
                            'error': None
                        }
            except (ValueError, IndexError):
                pass
        
        return {
            'parsed_date': None,
            'detected_format': None,
            'error': f'Could not parse date: {original_value}'
        }
    
    def normalize_currency(self, value: Any, target_currency: str = 'USD') -> Dict[str, Any]:
        """
        Normalize currency values to a target currency.
        
        Args:
            value: The currency value to normalize
            target_currency: Target currency code
            
        Returns:
            Dictionary with normalized value and conversion info
        """
        parsed = self.parse_amount(value)
        
        if parsed['parsed_value'] is None:
            return {
                'normalized_value': None,
                'original_currency': parsed['currency'],
                'target_currency': target_currency,
                'conversion_rate': None,
                'error': parsed['error']
            }
        
        # For now, return the original value (currency conversion would require rates)
        return {
            'normalized_value': parsed['parsed_value'],
            'original_currency': parsed['currency'],
            'target_currency': target_currency,
            'conversion_rate': 1.0,  # Placeholder
            'error': None
        }
    
    def handle_special_formats(self, value: Any) -> Dict[str, Any]:
        """
        Handle special financial data formats.
        
        Args:
            value: The value to process
            
        Returns:
            Dictionary with processed value and format information
        """
        if pd.isna(value):
            return {
                'processed_value': None,
                'format_type': 'null',
                'error': 'Null value'
            }
        
        value_str = str(value).strip()
        
        # Check for percentage
        if '%' in value_str:
            try:
                numeric_value = float(value_str.replace('%', '')) / 100
                return {
                    'processed_value': numeric_value,
                    'format_type': 'percentage',
                    'original_value': value_str,
                    'error': None
                }
            except ValueError:
                pass
        
        # Check for ratio (e.g., "2:1")
        if ':' in value_str:
            try:
                parts = value_str.split(':')
                if len(parts) == 2:
                    ratio = float(parts[0]) / float(parts[1])
                    return {
                        'processed_value': ratio,
                        'format_type': 'ratio',
                        'original_value': value_str,
                        'error': None
                    }
            except ValueError:
                pass
        
        # Check for range (e.g., "100-200")
        if '-' in value_str and not value_str.startswith('-'):
            try:
                parts = value_str.split('-')
                if len(parts) == 2:
                    min_val = float(parts[0])
                    max_val = float(parts[1])
                    return {
                        'processed_value': {'min': min_val, 'max': max_val},
                        'format_type': 'range',
                        'original_value': value_str,
                        'error': None
                    }
            except ValueError:
                pass
        
        # Default to string format
        return {
            'processed_value': value_str,
            'format_type': 'string',
            'original_value': value_str,
            'error': None
        }
    
    def parse_dataframe_column(self, dataframe: pd.DataFrame, column: str, 
                             data_type: str) -> pd.DataFrame:
        """
        Parse a DataFrame column based on detected data type.
        
        Args:
            dataframe: The DataFrame containing the column
            column: Column name to parse
            data_type: Detected data type ('number', 'date', 'string')
            
        Returns:
            DataFrame with parsed column added
        """
        df = dataframe.copy()
        
        if data_type == 'number':
            parsed_values = []
            for value in df[column]:
                parsed = self.parse_amount(value)
                parsed_values.append(parsed['parsed_value'])
            
            df[f'{column}_parsed'] = parsed_values
            df[f'{column}_currency'] = [self.parse_amount(v)['currency'] for v in df[column]]
            
        elif data_type == 'date':
            parsed_values = []
            for value in df[column]:
                parsed = self.parse_date(value)
                parsed_values.append(parsed['parsed_date'])
            
            df[f'{column}_parsed'] = parsed_values
            df[f'{column}_format'] = [self.parse_date(v)['detected_format'] for v in df[column]]
            
        else:  # string or unknown
            parsed_values = []
            for value in df[column]:
                parsed = self.handle_special_formats(value)
                parsed_values.append(parsed['processed_value'])
            
            df[f'{column}_parsed'] = parsed_values
            df[f'{column}_format'] = [self.handle_special_formats(v)['format_type'] for v in df[column]]
        
        return df
    
    def get_parsing_summary(self, dataframe: pd.DataFrame, column: str, 
                           data_type: str) -> Dict[str, Any]:
        """
        Get a summary of parsing results for a column.
        
        Args:
            dataframe: The DataFrame containing the column
            column: Column name
            data_type: Detected data type
            
        Returns:
            Dictionary with parsing summary
        """
        if data_type == 'number':
            parsed_values = []
            errors = []
            currencies = set()
            
            for value in dataframe[column]:
                parsed = self.parse_amount(value)
                parsed_values.append(parsed['parsed_value'])
                if parsed['error']:
                    errors.append(parsed['error'])
                if parsed['currency']:
                    currencies.add(parsed['currency'])
            
            valid_values = [v for v in parsed_values if v is not None]
            
            return {
                'total_values': len(dataframe[column]),
                'successfully_parsed': len(valid_values),
                'error_count': len(errors),
                'currencies_detected': list(currencies),
                'min_value': min(valid_values) if valid_values else None,
                'max_value': max(valid_values) if valid_values else None,
                'mean_value': np.mean(valid_values) if valid_values else None,
                'errors': errors[:10]  # First 10 errors
            }
            
        elif data_type == 'date':
            parsed_values = []
            errors = []
            formats = set()
            
            for value in dataframe[column]:
                parsed = self.parse_date(value)
                parsed_values.append(parsed['parsed_date'])
                if parsed['error']:
                    errors.append(parsed['error'])
                if parsed['detected_format']:
                    formats.add(parsed['detected_format'])
            
            valid_values = [v for v in parsed_values if v is not None]
            
            return {
                'total_values': len(dataframe[column]),
                'successfully_parsed': len(valid_values),
                'error_count': len(errors),
                'formats_detected': list(formats),
                'date_range': {
                    'min': min(valid_values) if valid_values else None,
                    'max': max(valid_values) if valid_values else None
                },
                'errors': errors[:10]
            }
        
        else:
            return {
                'total_values': len(dataframe[column]),
                'format_types': list(set([self.handle_special_formats(v)['format_type'] 
                                        for v in dataframe[column]]))
            }
