#!/usr/bin/env python3
"""
Financial Data Parser - Web Interface
Flask web application for processing and analyzing financial data
"""

import os
import sys
import json
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
from werkzeug.utils import secure_filename
import tempfile
import shutil
import numpy as np

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from core.financial_parser import FinancialDataParser

app = Flask(__name__)
app.secret_key = 'financial_parser_secret_key_2024'

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'XLSX'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Global parser instance
parser = FinancialDataParser(storage_type='pandas')

# Auto-process existing files in uploads folder
def auto_process_uploads():
    """Automatically process any existing files in uploads folder"""
    if os.path.exists(UPLOAD_FOLDER):
        upload_files = []
        for file in os.listdir(UPLOAD_FOLDER):
            if file.endswith(('.xlsx', '.xls', '.XLSX')):
                upload_files.append(os.path.join(UPLOAD_FOLDER, file))
        
        if upload_files:
            try:
                print(f"🔄 Auto-processing {len(upload_files)} files from uploads folder...")
                results = parser.process_files(
                    file_paths=upload_files,
                    parse_formats=True,
                    create_indexes=True
                )
                print(f"✅ Auto-processed {len(results)} datasets")
            except Exception as e:
                print(f"⚠️ Auto-processing failed: {str(e)}")

# Run auto-processing on startup
auto_process_uploads()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload_file():
    """Handle file upload"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            try:
                # Clean up old files in uploads directory
                for old_file in os.listdir(UPLOAD_FOLDER):
                    old_file_path = os.path.join(UPLOAD_FOLDER, old_file)
                    if os.path.isfile(old_file_path):
                        os.remove(old_file_path)
                
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Process the uploaded file
                results = parser.process_files(
                    file_paths=[filepath],
                    parse_formats=True,
                    create_indexes=True
                )
                
                flash(f'File {filename} processed successfully! {len(results)} datasets created.', 'success')
                return redirect(url_for('dashboard'))
                
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'error')
                return redirect(request.url)
        else:
            flash('Invalid file type. Please upload Excel files only (.xlsx, .xls, .XLSX).', 'error')
            return redirect(request.url)
    
    return render_template('upload.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard with data overview"""
    if not parser.storage.data:
        return render_template('dashboard.html', data_loaded=False)
    
    overview = parser.get_data_overview()
    perf_stats = parser.storage.get_performance_stats()
    
    return render_template('dashboard.html', 
                         data_loaded=True,
                         overview=overview,
                         perf_stats=perf_stats)

@app.route('/api/datasets')
def get_datasets():
    """API endpoint to get dataset information"""
    if not parser.storage.data:
        return jsonify({'datasets': []})
    
    datasets = []
    for name, df in parser.storage.data.items():
        datasets.append({
            'name': name,
            'rows': int(len(df)),  # Convert to regular int
            'columns': int(len(df.columns)),  # Convert to regular int
            'memory_usage': int(df.memory_usage(deep=True).sum())  # Convert to regular int
        })
    
    return jsonify({'datasets': datasets})

@app.route('/api/aggregate', methods=['POST'])
def aggregate_data():
    """API endpoint for data aggregation"""
    try:
        data = request.get_json()
        dataset_name = data.get('dataset')
        group_by = data.get('group_by')
        measure = data.get('measure')
        
        if not dataset_name or dataset_name not in parser.storage.data:
            return jsonify({'error': 'Dataset not found'}), 404
        
        df = parser.storage.data[dataset_name]
        
        if not group_by or group_by not in df.columns:
            return jsonify({'error': 'Group by column not found'}), 400
        
        if not measure or measure not in df.columns:
            return jsonify({'error': 'Measure column not found'}), 400
        
        # Check if measure column is numeric
        try:
            # Try to convert to numeric, ignoring errors
            numeric_measure = pd.to_numeric(df[measure], errors='coerce')
            if numeric_measure.isna().all():
                return jsonify({'error': f'Column "{measure}" contains no numeric data. Please select a column with numbers.'}), 400
        except Exception:
            return jsonify({'error': f'Column "{measure}" cannot be aggregated. Please select a numeric column.'}), 400
        
        # Check if group_by column has enough unique values
        unique_groups = df[group_by].nunique()
        if unique_groups == 0:
            return jsonify({'error': f'Column "{group_by}" has no unique values to group by.'}), 400
        elif unique_groups == len(df):
            return jsonify({'error': f'Column "{group_by}" has too many unique values ({unique_groups}). Try a different grouping column.'}), 400
        
        # Perform aggregation with error handling
        try:
            result = df.groupby(group_by)[measure].agg(['count', 'sum', 'mean']).round(2)
            result.columns = ['Count', 'Sum', 'Average']
            
            if result.empty:
                return jsonify({'error': 'No aggregation results found. Try different columns.'}), 400
            
            # Convert to regular Python types for JSON serialization
            result_data = []
            for index, row in result.head(20).iterrows():
                result_data.append({
                    'name': str(index),  # Convert index to string
                    'Count': int(row['Count']),  # Convert to regular int
                    'Sum': float(row['Sum']) if pd.notna(row['Sum']) else 0.0,  # Handle NaN
                    'Average': float(row['Average']) if pd.notna(row['Average']) else 0.0  # Handle NaN
                })
            
            return jsonify({
                'data': result_data,
                'count': len(result_data),
                'total_groups': len(result),
                'message': f'Successfully aggregated {measure} by {group_by} ({len(result)} groups)'
            })
            
        except Exception as e:
            return jsonify({'error': f'Aggregation failed: {str(e)}. Try different columns.'}), 500
        
    except Exception as e:
        return jsonify({'error': f'Unexpected error: {str(e)}'}), 500

@app.route('/export/<format>')
def export_data(format):
    """Export data in specified format"""
    if not parser.storage.data:
        flash('No data to export', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        export_dir = 'data/processed'
        os.makedirs(export_dir, exist_ok=True)
        
        export_results = parser.export_processed_data(export_dir)
        
        if format == 'csv':
            # Return first CSV file
            for dataset_name in parser.storage.data.keys():
                csv_path = os.path.join(export_dir, f"{dataset_name}.csv")
                if os.path.exists(csv_path):
                    return send_file(csv_path, as_attachment=True)
        
        elif format == 'json':
            # Return processing report
            report_path = 'processing_report.json'
            parser.generate_report(report_path)
            return send_file(report_path, as_attachment=True)
        
        flash('Export completed', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        flash(f'Export error: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/api/columns/<dataset_name>')
def get_columns(dataset_name):
    """Get columns for a specific dataset"""
    if dataset_name not in parser.storage.data:
        return jsonify({'error': 'Dataset not found'}), 404
    
    df = parser.storage.data[dataset_name]
    columns = list(df.columns)
    
    # Analyze column types for better guidance
    column_info = []
    for col in columns:
        col_info = {
            'name': col,
            'dtype': str(df[col].dtype),
            'unique_count': int(df[col].nunique()),
            'is_numeric': False,
            'is_categorical': False,
            'is_date': False,
            'has_nulls': bool(df[col].isna().any())
        }
        
        # Check if date column
        if 'date' in col.lower() or 'time' in col.lower() or 'datetime' in str(df[col].dtype).lower():
            col_info['is_date'] = True
            col_info['is_categorical'] = True  # Dates are good for grouping
        
        # Check if numeric (but not dates)
        if not col_info['is_date']:
            try:
                numeric_col = pd.to_numeric(df[col], errors='coerce')
                col_info['is_numeric'] = not numeric_col.isna().all()
            except:
                pass
        
        # Check if categorical (low unique values relative to total, and not dates)
        if not col_info['is_date']:
            total_rows = len(df)
            if col_info['unique_count'] < total_rows * 0.1:  # Less than 10% unique values
                col_info['is_categorical'] = True
        
        column_info.append(col_info)
    
    return jsonify({
        'columns': columns,
        'column_info': column_info,
        'total_rows': int(len(df))
    })

@app.route('/api/sample/<dataset_name>')
def get_sample_data(dataset_name):
    """Get sample data for a dataset"""
    if dataset_name not in parser.storage.data:
        return jsonify({'error': 'Dataset not found'}), 404
    
    df = parser.storage.data[dataset_name]
    
    # Convert sample data to regular Python types
    sample_data = []
    for _, row in df.head(10).iterrows():
        sample_row = {}
        for col in df.columns:
            value = row[col]
            if pd.isna(value):
                sample_row[col] = None
            elif isinstance(value, (np.integer, np.int64)):
                sample_row[col] = int(value)
            elif isinstance(value, (np.floating, np.float64)):
                sample_row[col] = float(value)
            else:
                sample_row[col] = str(value)
        sample_data.append(sample_row)
    
    return jsonify({
        'data': sample_data,
        'columns': list(df.columns),
        'total_rows': int(len(df))
    })

@app.route('/status')
def status():
    """Status endpoint for debugging"""
    return jsonify({
        'status': 'running',
        'data_loaded': len(parser.storage.data) > 0,
        'datasets_count': len(parser.storage.data),
        'upload_folder': UPLOAD_FOLDER,
        'upload_folder_exists': os.path.exists(UPLOAD_FOLDER),
        'sample_files': len([f for f in os.listdir('data/sample') if f.endswith(('.xlsx', '.xls', '.XLSX'))]) if os.path.exists('data/sample') else 0
    })

@app.route('/clear')
def clear_data():
    """Clear all loaded data"""
    global parser
    parser.close()
    parser = FinancialDataParser(storage_type='pandas')
    flash('All data cleared', 'success')
    return redirect(url_for('dashboard'))

@app.route('/reload')
def reload_data():
    """Reload data from uploads folder"""
    global parser
    try:
        # Clear existing data
        parser.close()
        parser = FinancialDataParser(storage_type='pandas')
        
        # Process files in uploads folder
        upload_files = []
        if os.path.exists(UPLOAD_FOLDER):
            for file in os.listdir(UPLOAD_FOLDER):
                if file.endswith(('.xlsx', '.xls', '.XLSX')):
                    upload_files.append(os.path.join(UPLOAD_FOLDER, file))
        
        if upload_files:
            results = parser.process_files(
                file_paths=upload_files,
                parse_formats=True,
                create_indexes=True
            )
            flash(f'Reloaded {len(results)} datasets from uploads folder', 'success')
        else:
            flash('No files found in uploads folder', 'warning')
        
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        flash(f'Error reloading data: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 