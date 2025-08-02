import unittest
import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.format_parser import FormatParser


class TestFormatParser(unittest.TestCase):
    """Test cases for the FormatParser class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.parser = FormatParser()
    
    def test_parse_amount_basic(self):
        """Test basic amount parsing."""
        test_cases = [
            ("1234.56", 1234.56),
            ("$1,234.56", 1234.56),
            ("(2,500.00)", -2500.00),
            ("1234.56-", -1234.56),
            ("1.5M", 1500000.0),
            ("2.5B", 2500000000.0),
            ("500K", 500000.0),
            ("€1.234,56", 1234.56),
            ("₹1,23,456", 123456.0),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.parser.parse_amount(input_value)
                self.assertIsNotNone(result['parsed_value'])
                self.assertAlmostEqual(result['parsed_value'], expected, places=2)
    
    def test_parse_amount_currency_detection(self):
        """Test currency symbol detection."""
        test_cases = [
            ("$1234.56", "USD"),
            ("€1234.56", "EUR"),
            ("£1234.56", "GBP"),
            ("₹1234.56", "INR"),
        ]
        
        for input_value, expected_currency in test_cases:
            with self.subTest(input_value=input_value):
                result = self.parser.parse_amount(input_value)
                self.assertEqual(result['currency'], expected_currency)
    
    def test_parse_amount_negative_formats(self):
        """Test negative amount formats."""
        test_cases = [
            ("(1234.56)", -1234.56),
            ("1234.56-", -1234.56),
            ("-$1234.56", -1234.56),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.parser.parse_amount(input_value)
                self.assertIsNotNone(result['parsed_value'])
                self.assertAlmostEqual(result['parsed_value'], expected, places=2)
                self.assertTrue(result['is_negative'])
    
    def test_parse_date_basic(self):
        """Test basic date parsing."""
        test_cases = [
            ("12/31/2023", datetime(2023, 12, 31)),
            ("2023-12-31", datetime(2023, 12, 31)),
            ("31-12-2023", datetime(2023, 12, 31)),
            ("31 Dec 2023", datetime(2023, 12, 31)),
            ("Dec 31, 2023", datetime(2023, 12, 31)),
            ("Q4 2023", datetime(2023, 10, 1)),
            ("2023-Q4", datetime(2023, 10, 1)),
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(input_value=input_value):
                result = self.parser.parse_date(input_value)
                self.assertIsNotNone(result['parsed_date'])
                self.assertEqual(result['parsed_date'].date(), expected.date())
    
    def test_parse_date_excel_serial(self):
        """Test Excel serial date parsing."""
        # Excel serial date for January 1, 2023
        excel_date = 44927
        result = self.parser.parse_date(str(excel_date))
        
        self.assertIsNotNone(result['parsed_date'])
        self.assertEqual(result['detected_format'], 'excel_serial')
        self.assertEqual(result['serial_number'], excel_date)
    
    def test_parse_date_invalid(self):
        """Test invalid date parsing."""
        invalid_dates = [
            "invalid_date",
            "99/99/9999",
            "not_a_date",
            "",
            None,
        ]
        
        for invalid_date in invalid_dates:
            with self.subTest(invalid_date=invalid_date):
                result = self.parser.parse_date(invalid_date)
                self.assertIsNone(result['parsed_date'])
                self.assertIsNotNone(result['error'])
    
    def test_handle_special_formats(self):
        """Test special format handling."""
        test_cases = [
            ("50%", 0.5, "percentage"),
            ("2:1", 2.0, "ratio"),
            ("100-200", {"min": 100, "max": 200}, "range"),
            ("normal text", "normal text", "string"),
        ]
        
        for input_value, expected_value, expected_type in test_cases:
            with self.subTest(input_value=input_value):
                result = self.parser.handle_special_formats(input_value)
                self.assertEqual(result['format_type'], expected_type)
                if expected_type == "range":
                    self.assertEqual(result['processed_value'], expected_value)
                elif expected_type == "percentage":
                    self.assertAlmostEqual(result['processed_value'], expected_value, places=2)
                elif expected_type == "ratio":
                    self.assertAlmostEqual(result['processed_value'], expected_value, places=2)
                else:
                    self.assertEqual(result['processed_value'], expected_value)
    
    def test_parse_dataframe_column(self):
        """Test DataFrame column parsing."""
        # Create test DataFrame
        df = pd.DataFrame({
            'amounts': ['$1,234.56', '(2,500.00)', '1.5M', '€1.234,56'],
            'dates': ['12/31/2023', '2023-12-31', '31 Dec 2023', 'Q4 2023'],
            'text': ['Account 1', 'Account 2', 'Account 3', 'Account 4']
        })
        
        # Test number column parsing
        column_types = {
            'amounts': {'type': 'number'},
            'dates': {'type': 'date'},
            'text': {'type': 'string'}
        }
        
        parsed_df = self.parser.parse_dataframe_column(df, 'amounts', 'number')
        
        # Check that parsed columns were added
        self.assertIn('amounts_parsed', parsed_df.columns)
        self.assertIn('amounts_currency', parsed_df.columns)
        
        # Check that values were parsed correctly
        self.assertIsNotNone(parsed_df['amounts_parsed'].iloc[0])
        self.assertEqual(parsed_df['amounts_currency'].iloc[0], 'USD')
    
    def test_get_parsing_summary(self):
        """Test parsing summary generation."""
        df = pd.DataFrame({
            'amounts': ['$1,234.56', '(2,500.00)', '1.5M', '€1.234,56', 'invalid'],
            'dates': ['12/31/2023', '2023-12-31', '31 Dec 2023', 'Q4 2023', 'invalid_date']
        })
        
        # Test number summary
        number_summary = self.parser.get_parsing_summary(df, 'amounts', 'number')
        self.assertEqual(number_summary['total_values'], 5)
        self.assertEqual(number_summary['successfully_parsed'], 4)
        self.assertEqual(number_summary['error_count'], 1)
        self.assertIn('USD', number_summary['currencies_detected'])
        self.assertIn('EUR', number_summary['currencies_detected'])
        
        # Test date summary
        date_summary = self.parser.get_parsing_summary(df, 'dates', 'date')
        self.assertEqual(date_summary['total_values'], 5)
        self.assertEqual(date_summary['successfully_parsed'], 4)
        self.assertEqual(date_summary['error_count'], 1)
        self.assertGreater(len(date_summary['formats_detected']), 0)


if __name__ == '__main__':
    unittest.main()
