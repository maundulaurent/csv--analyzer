#!/usr/bin/env python3
"""
CSV Analyzer with Container Stats
A tool that analyzes CSV files and monitors its own container performance
"""

import pandas as pd
import os
import sys
import json
import psutil
from datetime import datetime
import argparse
import numpy as np

def convert_to_serializable(obj):
    """Convert numpy types to Python native types for JSON serialization"""
    if isinstance(obj, (np.int_, np.intc, np.intp, np.int8,
                        np.int16, np.int32, np.int64, np.uint8,
                        np.uint16, np.uint32, np.uint64)):
        return int(obj)
    elif isinstance(obj, (np.float_, np.float16, np.float32, np.float64)):
        return float(obj)
    elif isinstance(obj, (np.bool_)):
        return bool(obj)
    elif isinstance(obj, (np.void)):
        return None
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    elif isinstance(obj, pd.Series):
        return obj.to_dict()
    elif isinstance(obj, pd.DataFrame):
        return obj.to_dict('records')
    return obj

def get_container_stats():
    """Get current resource usage (works inside Docker containers)"""
    stats = {
        "timestamp": datetime.now().isoformat(),
        "memory_usage_mb": round(psutil.Process().memory_info().rss / 1024 / 1024, 2),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "container_id": os.environ.get('HOSTNAME', 'unknown')  # Docker sets HOSTNAME to container ID
    }
    return stats

def analyze_csv(file_path):
    """Analyze a CSV file and return statistics"""
    try:
        df = pd.read_csv(file_path)
        
        # Get basic info - convert numpy types to Python native types
        analysis = {
            "filename": os.path.basename(file_path),
            "rows": int(len(df)),  # Convert to Python int
            "columns": int(len(df.columns)),  # Convert to Python int
            "column_names": list(df.columns),
            "missing_values": int(df.isnull().sum().sum()),  # Convert to Python int
            "numeric_columns": int(len(df.select_dtypes(include=['number']).columns)),  # Convert to Python int
            "text_columns": int(len(df.select_dtypes(include=['object']).columns)),  # Convert to Python int
            "file_size_kb": round(os.path.getsize(file_path) / 1024, 2),
            "sample_data": df.head(3).to_dict('records')
        }
        
        return analysis, None
    except Exception as e:
        return None, str(e)

def main():
    parser = argparse.ArgumentParser(description='Analyze CSV files with container monitoring')
    parser.add_argument('file', help='CSV file to analyze')
    parser.add_argument('--output', '-o', help='Output JSON file (optional)')
    args = parser.parse_args()
    
    print(f"🔍 CSV Analyzer (running in container: {os.environ.get('HOSTNAME', 'unknown')})")
    print("=" * 50)
    
    # Check if file exists
    if not os.path.exists(args.file):
        print(f"❌ Error: File '{args.file}' not found")
        sys.exit(1)
    
    # Get initial stats
    stats_start = get_container_stats()
    print(f"📊 Container stats before analysis:")
    print(f"   Memory: {stats_start['memory_usage_mb']} MB")
    print(f"   CPU: {stats_start['cpu_percent']}%")
    print()
    
    # Analyze the file
    print(f"📝 Analyzing: {args.file}")
    analysis, error = analyze_csv(args.file)
    
    # Get final stats
    stats_end = get_container_stats()
    
    if error:
        print(f"❌ Analysis failed: {error}")
        sys.exit(1)
    
    # Display results
    print("\n✅ Analysis complete!")
    print("-" * 30)
    print(f"📁 File: {analysis['filename']} ({analysis['file_size_kb']} KB)")
    print(f"📊 Dimensions: {analysis['rows']} rows × {analysis['columns']} columns")
    print(f"🔢 Numeric columns: {analysis['numeric_columns']}")
    print(f"📝 Text columns: {analysis['text_columns']}")
    print(f"❓ Missing values: {analysis['missing_values']}")
    
    print("\n👀 Sample data (first 3 rows):")
    for row in analysis['sample_data']:
        # Format the row for display
        formatted_row = {k: (v if not isinstance(v, (np.int64, np.float64)) else int(v) if isinstance(v, np.int64) else float(v)) 
                        for k, v in row.items()}
        print(f"   {formatted_row}")
    
    print("\n💻 Container performance:")
    print(f"   Memory used: {stats_end['memory_usage_mb']} MB")
    print(f"   CPU used: {stats_end['cpu_percent']}%")
    print(f"   Memory change: +{round(stats_end['memory_usage_mb'] - stats_start['memory_usage_mb'], 2)} MB")
    
    # Save to file if requested
    if args.output:
        # Convert numpy types in sample_data
        serializable_sample_data = []
        for row in analysis['sample_data']:
            serializable_row = {}
            for key, value in row.items():
                if isinstance(value, (np.int64, np.int32)):
                    serializable_row[key] = int(value)
                elif isinstance(value, (np.float64, np.float32)):
                    serializable_row[key] = float(value)
                else:
                    serializable_row[key] = value
            serializable_sample_data.append(serializable_row)
        
        analysis['sample_data'] = serializable_sample_data
        
        output_data = {
            "analysis": analysis,
            "container_stats": {
                "before": stats_start,
                "after": stats_end
            },
            "environment": {
                "python_version": sys.version,
                "pandas_version": pd.__version__
            }
        }
        
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2, default=convert_to_serializable)
        print(f"\n💾 Results saved to: {args.output}")

if __name__ == "__main__":
    main()