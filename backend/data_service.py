import pandas as pd
import numpy as np
import sqlite3
import os
import logging
from itertools import combinations
from .database import get_db_connection
from .config import TABLE_NAME, UPLOAD_FOLDER

logger = logging.getLogger(__name__)

# Global state for column info
df_columns = {}

def get_df_columns():
    return df_columns

def set_df_columns(columns):
    global df_columns
    df_columns = columns

def process_dataframe(df):
    """
    Cleans the dataframe, infers types, saves to DB, and updates column metadata.
    """
    print(f"--- PROCESSING DATAFRAME: {df.shape} ---")
    logger.info(f"Processing dataframe with shape: {df.shape}")
    
    # Process and clean the DataFrame
    for col in df.columns:
        try: df[col] = pd.to_numeric(df[col])
        except (ValueError, TypeError): pass
        if df[col].dtype == 'object':
            try: df[col] = pd.to_datetime(df[col], errors='coerce', format='mixed')
            except (ValueError, TypeError): pass
    
    df.dropna(axis=1, how='all', inplace=True)

    # Store column type information
    columns_info = {
        "numerical": df.select_dtypes(include=np.number).columns.tolist(),
        "categorical": df.select_dtypes(include=['object', 'category']).columns.tolist(),
        "date": df.select_dtypes(include=['datetime64', 'datetime64[ns]']).columns.tolist(),
        "all": df.columns.tolist()
    }
    set_df_columns(columns_info)

    # Write the DataFrame to the SQLite database
    conn = get_db_connection()
    df.to_sql(TABLE_NAME, conn, if_exists='replace', index=False)
    conn.close()

def load_file_content(filepath):
    """Reads a file and returns a DataFrame."""
    ext = filepath.rsplit('.', 1)[1].lower()
    if ext == 'csv': return pd.read_csv(filepath)
    elif ext == 'xlsx': return pd.read_excel(filepath)
    elif ext == 'json': return pd.read_json(filepath, orient='records')
    else: raise ValueError("Unsupported file type")

def get_raw_data(filters=None):
    """Retrieves raw data from the database, optionally filtered."""
    conn = get_db_connection()
    try:
        query = f"SELECT * FROM {TABLE_NAME}"
        params = []
        if filters:
            conditions = []
            for col, val in filters.items():
                conditions.append(f'"{col}" = ?')
                params.append(val)
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
        
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        print(f"Error fetching raw data: {e}")
        return []
    finally:
        conn.close()

def export_dataset(format='csv'):
    """Exports the current dataset from the database."""
    conn = get_db_connection()
    try:
        df = pd.read_sql(f"SELECT * FROM {TABLE_NAME}", conn)
        if format == 'csv':
            return df.to_csv(index=False)
        elif format == 'json':
            return df.to_json(orient='records')
        else:
            raise ValueError("Unsupported format")
    finally:
        conn.close()

def generate_chart_data(config, filters=None):
    """Generates ECharts-compatible data based on a configuration object and optional filters."""
    chart_type = config.get("chart_type")
    x_col = config.get("x_axis_col")
    y_col = config.get("y_axis_col")
    agg = config.get("aggregation")
    limit = config.get("limit", 20) 
    
    if not x_col or not y_col: return None
    
    conn = get_db_connection()
    base_response = {**config}
    
    # Build Filter Clause
    where_parts = []
    params = []
    if filters:
        for col, val in filters.items():
            where_parts.append(f'"{col}" = ?')
            params.append(val)
    
    try:
        # Handle Scatter OR No Aggregation (Raw Data)
        if chart_type == 'scatter' or not agg:
            base_where = f'"{x_col}" IS NOT NULL AND "{y_col}" IS NOT NULL'
            if where_parts:
                full_where = "WHERE " + base_where + " AND " + " AND ".join(where_parts)
            else:
                full_where = "WHERE " + base_where
                
            query = f'SELECT "{x_col}", "{y_col}" FROM {TABLE_NAME} {full_where} LIMIT 1000'
            data = conn.execute(query, params).fetchall()
            
            # For scatter, we return coordinate pairs
            if chart_type == 'scatter':
                return {**base_response, "series_data": [list(row) for row in data]}
            
            # For Line/Bar with no agg, we return axis + series
            x_axis = [str(row[0]) for row in data]
            y_axis = [row[1] for row in data]
            return {**base_response, "x_axis": x_axis, "series_data": y_axis}
        
        agg_func = {"sum": "SUM", "mean": "AVG", "count": "COUNT"}.get(agg.lower())
        if not agg_func: return None
        
        where_clause = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        
        # Order by value descending to show top items
        query = f'SELECT "{x_col}", {agg_func}("{y_col}") FROM {TABLE_NAME} {where_clause} GROUP BY "{x_col}" ORDER BY {agg_func}("{y_col}") DESC LIMIT {limit}'
        rows = conn.execute(query, params).fetchall()
        
        if chart_type == 'pie':
            series_data = [{"name": str(row[0]), "value": row[1]} for row in rows]
            return {**base_response, "series_data": series_data}
        
        x_axis = [str(row[0]) for row in rows]
        y_axis = [row[1] for row in rows]
        
        return {**base_response, "x_axis": x_axis, "series_data": y_axis}
    except Exception as e:
        print(f"SQL Error in generate_chart_data: {e}")
        return None
    finally:
        conn.close()

def suggest_charts(filters=None):
    """Generates a list of suggested charts based on the current dataset."""
    columns = get_df_columns()
    if not columns: return []
    
    charts = []
    numerical = columns.get("numerical", [])
    categorical = columns.get("categorical", [])
    date = columns.get("date", [])
    
    conn = get_db_connection()
    try:
        for cat_col in categorical[:3]:
            unique_count = conn.execute(f'SELECT COUNT(DISTINCT "{cat_col}") FROM {TABLE_NAME}').fetchone()[0]
            if 1 < unique_count < 50:
                for num_col in numerical[:2]:
                    charts.append({"chart_type": "bar", "title": f"Total {num_col} by {cat_col}", "insight": f"Compares the total of '{num_col}' across '{cat_col}'.", "x_axis_col": cat_col, "y_axis_col": num_col, "aggregation": "sum"})
                    if 2 < unique_count < 10: charts.append({"chart_type": "pie", "title": f"{num_col} Distribution by {cat_col}", "insight": f"Shows the proportion of '{num_col}' for each '{cat_col}'.", "x_axis_col": cat_col, "y_axis_col": num_col, "aggregation": "sum"})
        
        if len(numerical) >= 2:
            for col1, col2 in list(combinations(numerical, 2))[:2]:
                 charts.append({"chart_type": "scatter", "title": f"{col1} vs. {col2}", "insight": f"Investigates the relationship between '{col1}' and '{col2}'.", "x_axis_col": col1, "y_axis_col": col2, "aggregation": None})
        for date_col in date[:1]:
            for num_col in numerical[:2]:
                charts.append({"chart_type": "line", "title": f"Trend of {num_col}", "insight": f"Tracks changes in '{num_col}' over time.", "x_axis_col": date_col, "y_axis_col": num_col, "aggregation": "sum"})
                
    except Exception as e:
        print(f"ERROR in suggest_charts: {e}")
    finally:
        conn.close()

    final_charts = [spec for spec in (generate_chart_data(s, filters) for s in charts) if spec]
    return final_charts

def get_correlation_matrix():
    columns = get_df_columns()
    if not columns: raise ValueError("No data available")
    
    conn = get_db_connection()
    try:
        df = pd.read_sql(f"SELECT * FROM {TABLE_NAME}", conn)
        numerical_cols = df.select_dtypes(include=np.number).columns.tolist()
        if len(numerical_cols) < 2:
            raise ValueError("Not enough numerical columns")
            
        corr_matrix = df[numerical_cols].corr()
        corr_matrix = corr_matrix.where(pd.notnull(corr_matrix), 0)
        
        data = []
        for i in range(len(numerical_cols)):
            for j in range(len(numerical_cols)):
                data.append([i, j, round(corr_matrix.iloc[i, j], 2)])
        
        return {"columns": numerical_cols, "data": data}
    finally:
        conn.close()

def apply_transformation(action, col_name, **kwargs):
    """
    Applies various transformations to a column: drop, rename, impute, outlier removal.
    """
    conn = get_db_connection()
    try:
        df = pd.read_sql(f"SELECT * FROM {TABLE_NAME}", conn)
        
        if col_name not in df.columns:
            raise ValueError(f"Column '{col_name}' not found.")
            
        if action == 'drop_col':
            df.drop(columns=[col_name], inplace=True)
            
        elif action == 'rename_col':
            new_name = kwargs.get('new_name')
            if new_name:
                df.rename(columns={col_name: new_name}, inplace=True)
                
        elif action == 'impute':
            strategy = kwargs.get('strategy', 'mean')
            if strategy == 'drop_rows':
                df.dropna(subset=[col_name], inplace=True)
            elif strategy == 'zero':
                 df[col_name] = df[col_name].fillna(0)
            elif strategy == 'mean' and pd.api.types.is_numeric_dtype(df[col_name]):
                df[col_name] = df[col_name].fillna(df[col_name].mean())
            elif strategy == 'median' and pd.api.types.is_numeric_dtype(df[col_name]):
                df[col_name] = df[col_name].fillna(df[col_name].median())
            elif strategy == 'mode':
                if not df[col_name].mode().empty:
                    df[col_name] = df[col_name].fillna(df[col_name].mode()[0])
            elif strategy == 'unknown' and pd.api.types.is_string_dtype(df[col_name]):
                df[col_name] = df[col_name].fillna("Unknown")

        elif action == 'outliers':
            method = kwargs.get('method', 'zscore')
            threshold = float(kwargs.get('threshold', 3))
            
            if method == 'zscore' and pd.api.types.is_numeric_dtype(df[col_name]):
                mean = df[col_name].mean()
                std = df[col_name].std()
                if std != 0:
                    z_scores = (df[col_name] - mean) / std
                    df = df[abs(z_scores) <= threshold]
            elif method == 'iqr' and pd.api.types.is_numeric_dtype(df[col_name]):
                Q1 = df[col_name].quantile(0.25)
                Q3 = df[col_name].quantile(0.75)
                IQR = Q3 - Q1
                df = df[~((df[col_name] < (Q1 - 1.5 * IQR)) | (df[col_name] > (Q3 + 1.5 * IQR)))]

        process_dataframe(df) # Recalculate types and save
    finally:
        conn.close()