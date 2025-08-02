import pandas as pd
import numpy as np
import sqlite3
from typing import Dict, List, Tuple, Any, Optional, Union
from datetime import datetime, date
import json
import pickle


class DataStorage:
    """
    Optimized data storage system with multiple indexing strategies.
    Supports fast lookup, range queries, and aggregation capabilities.
    """
    
    def __init__(self, storage_type: str = 'pandas'):
        """
        Initialize data storage system.
        
        Args:
            storage_type: Type of storage ('pandas', 'sqlite', 'hybrid')
        """
        self.storage_type = storage_type
        self.data = {}
        self.indexes = {}
        self.metadata = {}
        self.connection = None
        
        if storage_type == 'sqlite':
            self.connection = sqlite3.connect(':memory:')
    
    def store_data(self, name: str, dataframe: pd.DataFrame, 
                   column_types: Dict[str, Dict]) -> bool:
        """
        Store data with metadata and create indexes.
        
        Args:
            name: Dataset name
            dataframe: DataFrame to store
            column_types: Column type information
            
        Returns:
            Success status
        """
        try:
            # Store main data
            if self.storage_type == 'pandas':
                self.data[name] = dataframe.copy()
            elif self.storage_type == 'sqlite':
                dataframe.to_sql(name, self.connection, if_exists='replace', index=False)
            
            # Store metadata
            self.metadata[name] = {
                'column_types': column_types,
                'shape': dataframe.shape,
                'memory_usage': dataframe.memory_usage(deep=True).sum(),
                'stored_at': datetime.now().isoformat()
            }
            
            # Create indexes
            self._create_indexes(name, dataframe, column_types)
            
            return True
            
        except Exception as e:
            print(f"Error storing data {name}: {str(e)}")
            return False
    
    def _create_indexes(self, name: str, dataframe: pd.DataFrame, 
                        column_types: Dict[str, Dict]) -> None:
        """
        Create indexes for fast lookup.
        
        Args:
            name: Dataset name
            dataframe: DataFrame to index
            column_types: Column type information
        """
        self.indexes[name] = {
            'date_index': {},
            'amount_index': {},
            'category_index': {},
            'text_index': {}
        }
        
        # Create date indexes
        date_columns = [col for col, info in column_types.items() 
                       if info['type'] == 'date']
        for col in date_columns:
            self.indexes[name]['date_index'][col] = self._create_date_index(dataframe[col])
        
        # Create amount indexes
        number_columns = [col for col, info in column_types.items() 
                         if info['type'] == 'number']
        for col in number_columns:
            self.indexes[name]['amount_index'][col] = self._create_amount_index(dataframe[col])
        
        # Create category indexes
        string_columns = [col for col, info in column_types.items() 
                         if info['type'] == 'string']
        for col in string_columns:
            self.indexes[name]['category_index'][col] = self._create_category_index(dataframe[col])
    
    def _create_date_index(self, series: pd.Series) -> Dict:
        """
        Create date-based index for range queries.
        
        Args:
            series: Date series to index
            
        Returns:
            Dictionary with date index
        """
        index = {
            'min_date': None,
            'max_date': None,
            'date_counts': {},
            'year_index': {},
            'month_index': {}
        }
        
        valid_dates = pd.to_datetime(series, errors='coerce').dropna()
        
        if len(valid_dates) > 0:
            index['min_date'] = valid_dates.min()
            index['max_date'] = valid_dates.max()
            
            # Count by date
            date_counts = valid_dates.value_counts()
            index['date_counts'] = date_counts.head(100).to_dict()  # Top 100 dates
            
            # Index by year
            year_counts = valid_dates.dt.year.value_counts()
            index['year_index'] = year_counts.to_dict()
            
            # Index by month
            month_counts = valid_dates.dt.month.value_counts()
            index['month_index'] = month_counts.to_dict()
        
        return index
    
    def _create_amount_index(self, series: pd.Series) -> Dict:
        """
        Create amount-based index for range queries.
        
        Args:
            series: Amount series to index
            
        Returns:
            Dictionary with amount index
        """
        index = {
            'min_amount': None,
            'max_amount': None,
            'amount_ranges': {},
            'currency_distribution': {},
            'negative_count': 0,
            'positive_count': 0
        }
        
        # Try to convert to numeric
        numeric_series = pd.to_numeric(series, errors='coerce').dropna()
        
        if len(numeric_series) > 0:
            index['min_amount'] = numeric_series.min()
            index['max_amount'] = numeric_series.max()
            
            # Count negative/positive
            index['negative_count'] = (numeric_series < 0).sum()
            index['positive_count'] = (numeric_series >= 0).sum()
            
            # Create amount ranges
            if len(numeric_series) > 0:
                percentiles = [0, 25, 50, 75, 100]
                range_values = np.percentile(numeric_series, percentiles)
                
                for i in range(len(percentiles) - 1):
                    range_name = f"{percentiles[i]}-{percentiles[i+1]}%"
                    count = ((numeric_series >= range_values[i]) & 
                            (numeric_series <= range_values[i+1])).sum()
                    index['amount_ranges'][range_name] = count
        
        return index
    
    def _create_category_index(self, series: pd.Series) -> Dict:
        """
        Create category-based index for text queries.
        
        Args:
            series: String series to index
            
        Returns:
            Dictionary with category index
        """
        index = {
            'unique_values': len(series.unique()),
            'top_categories': {},
            'value_lengths': {},
            'contains_keywords': {}
        }
        
        # Top categories
        value_counts = series.value_counts()
        index['top_categories'] = value_counts.head(50).to_dict()
        
        # Value length distribution
        lengths = series.astype(str).str.len()
        index['value_lengths'] = {
            'min': lengths.min(),
            'max': lengths.max(),
            'mean': lengths.mean()
        }
        
        return index
    
    def query_by_criteria(self, dataset_name: str, filters: Dict[str, Any]) -> pd.DataFrame:
        """
        Query data by multiple criteria.
        
        Args:
            dataset_name: Name of the dataset to query
            filters: Dictionary of filters to apply
            
        Returns:
            Filtered DataFrame
        """
        if dataset_name not in self.data:
            raise ValueError(f"Dataset {dataset_name} not found")
        
        df = self.data[dataset_name]
        mask = pd.Series([True] * len(df))
        
        for column, filter_value in filters.items():
            if column not in df.columns:
                continue
            
            if isinstance(filter_value, dict):
                # Range filter
                if 'min' in filter_value and 'max' in filter_value:
                    mask &= (df[column] >= filter_value['min']) & (df[column] <= filter_value['max'])
                elif 'min' in filter_value:
                    mask &= (df[column] >= filter_value['min'])
                elif 'max' in filter_value:
                    mask &= (df[column] <= filter_value['max'])
                    
            elif isinstance(filter_value, list):
                # In filter
                mask &= df[column].isin(filter_value)
                
            elif isinstance(filter_value, str):
                # String contains filter
                mask &= df[column].astype(str).str.contains(filter_value, case=False, na=False)
                
            else:
                # Exact match
                mask &= (df[column] == filter_value)
        
        return df[mask]
    
    def aggregate_data(self, dataset_name: str, group_by: List[str], 
                      measures: List[str], agg_functions: List[str] = None) -> pd.DataFrame:
        """
        Aggregate data by specified columns.
        
        Args:
            dataset_name: Name of the dataset
            group_by: Columns to group by
            measures: Columns to aggregate
            agg_functions: Aggregation functions (default: ['sum', 'mean', 'count'])
            
        Returns:
            Aggregated DataFrame
        """
        if dataset_name not in self.data:
            raise ValueError(f"Dataset {dataset_name} not found")
        
        df = self.data[dataset_name]
        
        if agg_functions is None:
            agg_functions = ['sum', 'mean', 'count']
        
        # Create aggregation dictionary
        agg_dict = {}
        for measure in measures:
            if measure in df.columns:
                agg_dict[measure] = agg_functions
        
        if agg_dict:
            result = df.groupby(group_by).agg(agg_dict).reset_index()
        else:
            result = df.groupby(group_by).size().reset_index(name='count')
        
        return result
    
    def get_index_info(self, dataset_name: str) -> Dict[str, Any]:
        """
        Get information about indexes for a dataset.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            Dictionary with index information
        """
        if dataset_name not in self.indexes:
            raise ValueError(f"Dataset {dataset_name} not found")
        
        index_info = {
            'date_indexes': list(self.indexes[dataset_name]['date_index'].keys()),
            'amount_indexes': list(self.indexes[dataset_name]['amount_index'].keys()),
            'category_indexes': list(self.indexes[dataset_name]['category_index'].keys()),
            'index_details': {}
        }
        
        # Add details for each index type
        for index_type, indexes in self.indexes[dataset_name].items():
            index_info['index_details'][index_type] = {}
            for col, index_data in indexes.items():
                if index_type == 'date_index':
                    index_info['index_details'][index_type][col] = {
                        'date_range': {
                            'min': str(index_data.get('min_date', 'N/A')),
                            'max': str(index_data.get('max_date', 'N/A'))
                        },
                        'year_count': len(index_data.get('year_index', {})),
                        'month_count': len(index_data.get('month_index', {}))
                    }
                elif index_type == 'amount_index':
                    index_info['index_details'][index_type][col] = {
                        'amount_range': {
                            'min': index_data.get('min_amount', 'N/A'),
                            'max': index_data.get('max_amount', 'N/A')
                        },
                        'negative_count': index_data.get('negative_count', 0),
                        'positive_count': index_data.get('positive_count', 0)
                    }
                elif index_type == 'category_index':
                    index_info['index_details'][index_type][col] = {
                        'unique_values': index_data.get('unique_values', 0),
                        'top_categories_count': len(index_data.get('top_categories', {}))
                    }
        
        return index_info
    
    def get_dataset_info(self, dataset_name: str) -> Dict[str, Any]:
        """
        Get comprehensive information about a dataset.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            Dictionary with dataset information
        """
        if dataset_name not in self.data:
            raise ValueError(f"Dataset {dataset_name} not found")
        
        df = self.data[dataset_name]
        metadata = self.metadata[dataset_name]
        
        info = {
            'name': dataset_name,
            'shape': df.shape,
            'columns': list(df.columns),
            'memory_usage': metadata['memory_usage'],
            'stored_at': metadata['stored_at'],
            'column_types': metadata['column_types'],
            'index_info': self.get_index_info(dataset_name),
            'sample_data': df.head(5).to_dict('records')
        }
        
        return info
    
    def export_data(self, dataset_name: str, format: str = 'csv', 
                   file_path: str = None) -> bool:
        """
        Export dataset to various formats.
        
        Args:
            dataset_name: Name of the dataset
            format: Export format ('csv', 'json', 'excel')
            file_path: Output file path
            
        Returns:
            Success status
        """
        if dataset_name not in self.data:
            raise ValueError(f"Dataset {dataset_name} not found")
        
        df = self.data[dataset_name]
        
        if file_path is None:
            file_path = f"{dataset_name}.{format}"
        
        try:
            if format == 'csv':
                df.to_csv(file_path, index=False)
            elif format == 'json':
                df.to_json(file_path, orient='records', indent=2)
            elif format == 'excel':
                df.to_excel(file_path, index=False)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            return True
            
        except Exception as e:
            print(f"Error exporting {dataset_name}: {str(e)}")
            return False
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get performance statistics for the storage system.
        
        Returns:
            Dictionary with performance statistics
        """
        stats = {
            'total_datasets': len(self.data),
            'total_memory_usage': sum(meta['memory_usage'] for meta in self.metadata.values()),
            'dataset_info': {}
        }
        
        for name in self.data.keys():
            stats['dataset_info'][name] = {
                'rows': self.data[name].shape[0],
                'columns': self.data[name].shape[1],
                'memory_usage': self.metadata[name]['memory_usage'],
                'index_count': len(self.indexes[name]['date_index']) + 
                              len(self.indexes[name]['amount_index']) + 
                              len(self.indexes[name]['category_index'])
            }
        
        return stats
    
    def close(self):
        """
        Close database connections and clean up resources.
        """
        if self.connection:
            self.connection.close()
            self.connection = None
