"""
Hydrological Data Gap Filler Plugin for QGIS
Author: M. G. Gurmu
Email: mggurmu@gmail.com
Version: 3.0 (2025 Release)
Description: Comprehensive hydrological and meteorological data gap filling tool
Supports: Precipitation, Temperature, Wind Speed, Solar Radiation, Humidity, Flow
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QComboBox,
    QSpinBox, QTextEdit, QProgressBar, QTabWidget,
    QFileDialog, QMessageBox, QCheckBox, QGridLayout,
    QTableWidget, QTableWidgetItem, QWidget, QSplitter,
    QHeaderView, QFrame, QScrollArea, QSizePolicy, QTextBrowser,
    QApplication, QListWidget, QListWidgetItem, QRadioButton,
    QDoubleSpinBox, QDateEdit, QCalendarWidget, QAction,
    QSizePolicy, QSpacerItem, QButtonGroup, QSlider, QListWidget, QAbstractItemView
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QDate, QThread, pyqtSignal, QSize
from PyQt5.QtGui import QFont, QColor, QPalette, QIcon, QPixmap, QCursor, QPainter, QBrush
import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import glob
warnings.filterwarnings('ignore')

# Import QGIS modules
try:
    from qgis.core import QgsProject, QgsVectorLayer, QgsRasterLayer
    from qgis.gui import QgsMessageBar
    from qgis.PyQt.QtWidgets import QAction
    QGIS_AVAILABLE = True
except:
    QGIS_AVAILABLE = False


# ============================================================================
# PROCESSING THREAD CLASS
# ============================================================================

class ProcessingThread(QThread):
    """Thread for processing data without freezing UI"""
    progress_updated = pyqtSignal(int, str)
    step_updated = pyqtSignal(int, str)
    results_ready = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, params):
        super().__init__()
        self.params = params
        self.canceled = False
        
    def run(self):
        """Main processing method"""
        try:
            self.step_updated.emit(0, "Loading data...")
            
            # Load data based on input type
            if self.params['input_type'] == 'single_station':
                df = self.load_single_station_data()
            elif self.params['input_type'] == 'multi_sheet':
                df_dict = self.load_multi_sheet_data()
                df = self.combine_station_data(df_dict)
            elif self.params['input_type'] == 'multi_folder':
                df_dict = self.load_multi_folder_data()
                df = self.combine_station_data(df_dict)
            else:
                df = self.load_excel_data()
            
            if df is None or df.empty:
                self.error_occurred.emit("No data loaded from input files")
                return
            
            self.progress_updated.emit(10, "Data loaded successfully")
            self.step_updated.emit(1, "Converting data format...")
            
            # Convert data to standard format (Days Horizontal, Months Vertical)
            converted_df = self.convert_to_standard_format(df)
            
            self.progress_updated.emit(20, "Data format standardized")
            self.step_updated.emit(2, "Analyzing data structure...")
            
            # Analyze data structure
            analysis_results = self.analyze_data_structure(converted_df)
            
            self.progress_updated.emit(30, "Data structure analyzed")
            self.step_updated.emit(3, "Detecting gaps...")
            
            # Detect gaps
            gap_analysis = self.detect_gaps(converted_df, analysis_results)
            
            self.progress_updated.emit(40, "Gaps detected")
            self.step_updated.emit(4, "Calculating statistics...")
            
            # Calculate statistics
            statistics = self.calculate_statistics(converted_df, gap_analysis)
            
            self.progress_updated.emit(50, "Statistics calculated")
            self.step_updated.emit(5, "Selecting filling method...")
            
            # Select gap filling method based on missing percentage
            selected_method = self.select_filling_method(gap_analysis, statistics)
            
            self.progress_updated.emit(60, f"Method selected: {selected_method}")
            self.step_updated.emit(6, "Filling gaps...")
            
            # Fill gaps
            filled_data = self.fill_gaps(converted_df, selected_method, gap_analysis)
            
            self.progress_updated.emit(75, "Gaps filled")
            self.step_updated.emit(7, "Converting back to original format...")
            
            # Convert back to original format if needed
            final_data = self.convert_to_original_format(filled_data)
            
            self.progress_updated.emit(85, "Format converted")
            self.step_updated.emit(8, "Calculating final results...")
            
            # Calculate final statistics
            final_results = self.calculate_final_results(filled_data, statistics)
            
            self.progress_updated.emit(90, "Results calculated")
            self.step_updated.emit(9, "Exporting files...")
            
            # Export files
            export_paths = self.export_files(final_data, final_results)
            
            self.progress_updated.emit(95, "Files exported")
            self.step_updated.emit(10, "Finalizing...")
            
            # Prepare results for UI
            results = {
                'original_data': df,
                'converted_data': converted_df,
                'filled_data': final_data,
                'gap_analysis': gap_analysis,
                'statistics': statistics,
                'final_results': final_results,
                'export_paths': export_paths,
                'selected_method': selected_method,
                'processing_params': self.params,
                'stations_list': list(df_dict.keys()) if self.params['input_type'] in ['multi_sheet', 'multi_folder'] else [self.params.get('station_id', 'Single Station')]
            }
            
            self.progress_updated.emit(100, "Processing complete")
            self.results_ready.emit(results)
            
        except Exception as e:
            self.error_occurred.emit(f"Processing error: {str(e)}")
    
    def load_excel_data(self):
        """Load data from Excel file"""
        try:
            file_path = self.params['excel_file']
            sheet_name = self.params['sheet_name']
            
            # Try different Excel engines
            try:
                df = pd.read_excel(file_path, sheet_name=sheet_name, engine='openpyxl')
            except:
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet_name, engine='xlrd')
                except:
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            return df
            
        except Exception as e:
            raise Exception(f"Failed to load Excel file: {str(e)}")
    
    def convert_to_standard_format(self, df):
        """Convert data to standard format (Days Horizontal, Months Vertical)"""
        try:
            # Check data format
            data_format = self.params.get('data_format', 'Days Horizontal, Months Vertical')
            
            if data_format == 'Days Horizontal, Months Vertical':
                # Already in standard format
                return df.copy()
            elif data_format == 'Days Vertical, Months Horizontal':
                # Need transposition
                return df.T.copy()
            else:
                # Try to auto-detect and convert
                # If more rows than columns, assume Days Vertical format
                if df.shape[0] > df.shape[1]:
                    return df.T.copy()
                else:
                    return df.copy()
                    
        except Exception as e:
            raise Exception(f"Failed to convert data format: {str(e)}")
    
    def convert_to_original_format(self, df):
        """Convert back to original format for export"""
        try:
            data_format = self.params.get('data_format', 'Days Horizontal, Months Vertical')
            
            if data_format == 'Days Vertical, Months Horizontal':
                # Convert back to original format
                return df.T.copy()
            else:
                return df.copy()
                
        except Exception as e:
            # If conversion fails, return as is
            return df
    
    def load_single_station_data(self):
        """Load data for single station"""
        try:
            file_path = self.params['excel_file']
            sheet_name = self.params.get('sheet_name', 0)
            
            # Try different Excel engines
            try:
                df = pd.read_excel(file_path, sheet_name=sheet_name, engine='openpyxl')
            except:
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet_name, engine='xlrd')
                except:
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            # Check if year headings are present
            if df.empty:
                raise Exception("Empty data file")
            
            # Clean column names (strip whitespace)
            df.columns = df.columns.astype(str).str.strip()
            
            return df
            
        except Exception as e:
            raise Exception(f"Failed to load Excel file: {str(e)}")
    
    def load_multi_sheet_data(self):
        """Load data from multiple sheets in same Excel file"""
        try:
            file_path = self.params['excel_file']
            df_dict = {}
            
            # Get all sheet names
            xl = pd.ExcelFile(file_path)
            sheet_names = xl.sheet_names
            
            # Load each sheet as a separate station
            for sheet_name in sheet_names:
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
                    
                    # Clean column names
                    df.columns = df.columns.astype(str).str.strip()
                    
                    # Use sheet name as station name
                    station_name = sheet_name.replace('_', ' ').title()
                    df_dict[station_name] = df
                    
                except Exception as e:
                    print(f"Warning: Could not load sheet {sheet_name}: {str(e)}")
                    continue
            
            if not df_dict:
                raise Exception("No valid sheets found in the Excel file")
            
            return df_dict
            
        except Exception as e:
            raise Exception(f"Failed to load multi-sheet Excel file: {str(e)}")
    
    def load_multi_folder_data(self):
        """Load data from multiple Excel files in a folder"""
        try:
            folder_path = self.params.get('input_folder', '')
            if not folder_path:
                raise Exception("No input folder specified")
            
            # Look for Excel files
            excel_files = glob.glob(os.path.join(folder_path, "*.xlsx"))
            excel_files.extend(glob.glob(os.path.join(folder_path, "*.xls")))
            excel_files.extend(glob.glob(os.path.join(folder_path, "*.xlsm")))
            
            if not excel_files:
                raise Exception(f"No Excel files found in {folder_path}")
            
            df_dict = {}
            
            for file_path in excel_files:
                try:
                    # Get station name from filename
                    station_name = os.path.splitext(os.path.basename(file_path))[0]
                    station_name = station_name.replace('_', ' ').title()
                    
                    # Load the first sheet
                    df = pd.read_excel(file_path, sheet_name=0)
                    
                    # Clean column names
                    df.columns = df.columns.astype(str).str.strip()
                    
                    df_dict[station_name] = df
                    
                except Exception as e:
                    print(f"Warning: Could not load file {file_path}: {str(e)}")
                    continue
            
            if not df_dict:
                raise Exception("No valid Excel files found in the folder")
            
            return df_dict
            
        except Exception as e:
            raise Exception(f"Failed to load multi-folder data: {str(e)}")
    
    def combine_station_data(self, df_dict):
        """Combine multiple station data into a single DataFrame"""
        try:
            combined_dfs = []
            
            for station_name, df in df_dict.items():
                # Add station identifier
                df_copy = df.copy()
                df_copy['Station'] = station_name
                combined_dfs.append(df_copy)
            
            if combined_dfs:
                return pd.concat(combined_dfs, ignore_index=True)
            else:
                raise Exception("No data to combine")
                
        except Exception as e:
            raise Exception(f"Failed to combine station data: {str(e)}")
    
    def analyze_data_structure(self, df):
        """Analyze the structure of the data"""
        try:
            analysis = {
                'columns': list(df.columns),
                'dtypes': df.dtypes.to_dict(),
                'shape': df.shape,
                'total_values': df.size,
                'numeric_columns': list(df.select_dtypes(include=[np.number]).columns),
                'datetime_columns': list(df.select_dtypes(include=['datetime64']).columns),
                'has_datetime': any(df.dtypes == 'datetime64'),
                'has_numeric': len(df.select_dtypes(include=[np.number]).columns) > 0
            }
            
            # Try to identify year columns (for Days Horizontal format)
            year_columns = []
            for col in df.columns:
                col_str = str(col).strip()
                try:
                    # Check if column name can be converted to integer (year)
                    year_val = int(col_str)
                    if 1900 <= year_val <= 2100:
                        year_columns.append(col)
                except:
                    pass
            
            analysis['year_columns'] = year_columns
            
            # Check if data might be in meteorological format
            analysis['is_meteo_format'] = len(year_columns) > 0
            
            return analysis
            
        except Exception as e:
            # Return basic analysis if detailed analysis fails
            return {
                'columns': list(df.columns),
                'shape': df.shape,
                'error': str(e)
            }
    
    def detect_gaps(self, df, analysis_results):
        """Detect gaps in the data"""
        try:
            # Get numeric columns
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            
            gap_analysis = {
                'total_values': df.size,
                'missing_values': df.isna().sum().sum(),
                'missing_percentage': (df.isna().sum().sum() / df.size) * 100 if df.size > 0 else 0,
                'missing_by_column': {},
                'missing_by_station': {},
                'gap_lengths': [],
                'gap_positions': []
            }
            
            # Calculate missing by column
            for col in numeric_cols:
                missing_count = df[col].isna().sum()
                missing_pct = (missing_count / len(df)) * 100 if len(df) > 0 else 0
                gap_analysis['missing_by_column'][col] = {
                    'missing_count': missing_count,
                    'missing_percentage': missing_pct,
                    'status': self.get_missing_status(missing_pct)
                }
            
            # Calculate missing by station if station column exists
            if 'Station' in df.columns:
                for station in df['Station'].unique():
                    station_data = df[df['Station'] == station]
                    numeric_cols_station = station_data.select_dtypes(include=[np.number]).columns
                    
                    if len(numeric_cols_station) > 0:
                        missing_count = station_data[numeric_cols_station].isna().sum().sum()
                        total_count = station_data[numeric_cols_station].size
                        missing_pct = (missing_count / total_count) * 100 if total_count > 0 else 0
                        
                        gap_analysis['missing_by_station'][station] = {
                            'missing_count': missing_count,
                            'missing_percentage': missing_pct,
                            'status': self.get_missing_status(missing_pct),
                            'recommendation': self.get_recommendation(missing_pct)
                        }
            
            # Detect gap lengths for each column
            for col in numeric_cols:
                # Find sequences of NaN values
                is_na = df[col].isna()
                gap_start = None
                
                for i, is_missing in enumerate(is_na):
                    if is_missing and gap_start is None:
                        gap_start = i
                    elif not is_missing and gap_start is not None:
                        gap_length = i - gap_start
                        if gap_length > 0:
                            gap_analysis['gap_lengths'].append(gap_length)
                            gap_analysis['gap_positions'].append({
                                'column': col,
                                'start': gap_start,
                                'end': i-1,
                                'length': gap_length
                            })
                        gap_start = None
                
                # Handle gap at the end
                if gap_start is not None:
                    gap_length = len(df) - gap_start
                    gap_analysis['gap_lengths'].append(gap_length)
                    gap_analysis['gap_positions'].append({
                        'column': col,
                        'start': gap_start,
                        'end': len(df)-1,
                        'length': gap_length
                    })
            
            # Calculate gap statistics
            if gap_analysis['gap_lengths']:
                gap_analysis['max_gap_length'] = max(gap_analysis['gap_lengths'])
                gap_analysis['avg_gap_length'] = sum(gap_analysis['gap_lengths']) / len(gap_analysis['gap_lengths'])
            else:
                gap_analysis['max_gap_length'] = 0
                gap_analysis['avg_gap_length'] = 0
            
            # Get overall status and recommendation
            gap_analysis['overall_status'] = self.get_missing_status(gap_analysis['missing_percentage'])
            gap_analysis['overall_recommendation'] = self.get_recommendation(gap_analysis['missing_percentage'])
            
            return gap_analysis
            
        except Exception as e:
            # Return basic gap analysis if detailed analysis fails
            return {
                'total_values': df.size,
                'missing_values': df.isna().sum().sum(),
                'missing_percentage': (df.isna().sum().sum() / df.size) * 100 if df.size > 0 else 0,
                'error': str(e)
            }
    
    def get_missing_status(self, missing_pct):
        """Get status based on missing percentage"""
        if missing_pct == 0:
            return "Complete"
        elif missing_pct < 10:
            return "Good"
        elif missing_pct < 20:
            return "Moderate"
        elif missing_pct < 60:
            return "Poor"
        else:
            return "Critical"
    
    def get_recommendation(self, missing_pct):
        """Get recommendation based on missing percentage"""
        if missing_pct < 10:
            return "Linear/Cubic Interpolation"
        elif missing_pct < 20:
            return "Seasonal/Regression Methods"
        elif missing_pct < 60:
            return "Machine Learning (KNN/Random Forest)"
        else:
            return "ML with Satellite Data Consideration"
    
    def calculate_statistics(self, df, gap_analysis):
        """Calculate comprehensive statistics for all data types"""
        stats = {
            'summary': {},
            'monthly': {},
            'yearly': {},
            'by_station': {},
            'missing_analysis': gap_analysis
        }
        
        # Get numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if len(numeric_cols) > 0:
            # Basic statistics
            stats['summary'] = {
                'mean': df[numeric_cols].mean().mean(),
                'std': df[numeric_cols].std().mean(),
                'min': df[numeric_cols].min().min(),
                'max': df[numeric_cols].max().max(),
                'median': df[numeric_cols].median().median(),
                'total_missing': gap_analysis.get('missing_values', 0),
                'missing_percentage': gap_analysis.get('missing_percentage', 0),
                'status': gap_analysis.get('overall_status', 'Unknown'),
                'recommendation': gap_analysis.get('overall_recommendation', 'Unknown')
            }
            
            # Data type specific calculations
            data_type = self.params.get('data_type', '').lower()
            
            if 'precipitation' in data_type or 'rainfall' in data_type:
                # Sum for precipitation
                stats['summary']['total'] = df[numeric_cols].sum().sum()
                stats['summary']['wet_days'] = (df[numeric_cols] > 0.1).sum().sum()  # Days with >0.1 mm
                
            elif 'temperature' in data_type:
                # Averages for temperature
                stats['summary']['avg_max'] = df[numeric_cols].max().mean()
                stats['summary']['avg_min'] = df[numeric_cols].min().mean()
                stats['summary']['avg_mean'] = df[numeric_cols].mean().mean()
                
            elif 'flow' in data_type or 'discharge' in data_type:
                # Average flow
                stats['summary']['avg_flow'] = df[numeric_cols].mean().mean()
                stats['summary']['total_flow'] = df[numeric_cols].sum().sum()
                
            elif 'wind' in data_type:
                # Average wind speed
                stats['summary']['avg_wind'] = df[numeric_cols].mean().mean()
                
            elif 'humidity' in data_type:
                # Average humidity
                stats['summary']['avg_humidity'] = df[numeric_cols].mean().mean()
                
            elif 'radiation' in data_type or 'sunshine' in data_type:
                # Total/avg radiation or sunshine hours
                stats['summary']['total'] = df[numeric_cols].sum().sum()
                stats['summary']['avg'] = df[numeric_cols].mean().mean()
            
            # If no specific data type matched
            if 'total' not in stats['summary']:
                stats['summary']['total'] = df[numeric_cols].sum().sum()
                stats['summary']['avg'] = df[numeric_cols].mean().mean()
        
        return stats
    
    def select_filling_method(self, gap_analysis, statistics):
        """Intelligently select the best gap filling method based on missing data percentage"""
        missing_pct = gap_analysis['missing_percentage']
        
        # Decision based on missing percentage ranges
        if missing_pct < 10:
            return "linear_interpolation"
        elif missing_pct < 20:
            # Recommended methods for moderate missing data
            data_type = self.params.get('data_type', '').lower()
            if 'precipitation' in data_type or 'flow' in data_type:
                return "seasonal_pattern"
            elif 'temperature' in data_type or 'humidity' in data_type:
                return "cubic_spline"
            else:
                return "regression_imputation"
        elif missing_pct < 60:
            # Machine Learning methods for high missing data
            return "random_forest"
        else:
            # Very high missing data - use ML with warning
            return "random_forest_warning"
    
    def fill_gaps(self, df, method, gap_analysis):
        """Fill gaps using selected method"""
        filled_df = df.copy()
        
        # Get numeric columns
        numeric_cols = filled_df.select_dtypes(include=[np.number]).columns
        
        if method == "linear_interpolation":
            for col in numeric_cols:
                filled_df[col] = filled_df[col].interpolate(method='linear', limit_direction='both')
        
        elif method == "cubic_spline":
            for col in numeric_cols:
                filled_df[col] = filled_df[col].interpolate(method='cubic', limit_direction='both')
        
        elif method == "seasonal_pattern":
            # Monthly averages for seasonal data
            for col in numeric_cols:
                monthly_means = filled_df.groupby(filled_df.index.month)[col].transform('mean')
                filled_df[col] = filled_df[col].fillna(monthly_means)
        
        elif method == "regression_imputation":
            # Simple regression imputation
            for col in numeric_cols:
                # Use mean as simple regression
                col_mean = filled_df[col].mean()
                filled_df[col] = filled_df[col].fillna(col_mean)
        
        elif method == "nearest_neighbor":
            for col in numeric_cols:
                filled_df[col] = filled_df[col].fillna(method='ffill').fillna(method='bfill')
        
        elif method == "random_forest":
            # Random Forest imputation for ML
            try:
                from sklearn.ensemble import RandomForestRegressor
                from sklearn.experimental import enable_iterative_imputer
                from sklearn.impute import IterativeImputer
                
                imputer = IterativeImputer(estimator=RandomForestRegressor(n_estimators=10),
                                          random_state=42)
                filled_values = imputer.fit_transform(filled_df[numeric_cols])
                filled_df[numeric_cols] = filled_values
            except:
                # Fallback to seasonal pattern if ML fails
                for col in numeric_cols:
                    monthly_means = filled_df.groupby(filled_df.index.month)[col].transform('mean')
                    filled_df[col] = filled_df[col].fillna(monthly_means)
        
        elif method == "random_forest_warning":
            # ML with high missing warning
            try:
                from sklearn.ensemble import RandomForestRegressor
                from sklearn.experimental import enable_iterative_imputer
                from sklearn.impute import IterativeImputer
                
                imputer = IterativeImputer(estimator=RandomForestRegressor(n_estimators=10),
                                          random_state=42)
                filled_values = imputer.fit_transform(filled_df[numeric_cols])
                filled_df[numeric_cols] = filled_values
            except:
                # Fallback
                for col in numeric_cols:
                    filled_df[col] = filled_df[col].interpolate(method='linear', limit_direction='both')
        
        else:
            # Default to linear interpolation
            for col in numeric_cols:
                filled_df[col] = filled_df[col].interpolate(method='linear', limit_direction='both')
        
        return filled_df
    
    def calculate_final_results(self, filled_data, statistics):
        """Calculate final results after gap filling"""
        try:
            # Get numeric columns
            numeric_cols = filled_data.select_dtypes(include=[np.number]).columns
            
            # Calculate missing after filling (should be 0 or very low)
            missing_after = filled_data[numeric_cols].isna().sum().sum()
            total_values = filled_data[numeric_cols].size
            
            final_results = {
                'mean_value': filled_data[numeric_cols].mean().mean(),
                'total_value': filled_data[numeric_cols].sum().sum(),
                'original_missing_pct': statistics['summary'].get('missing_percentage', 0),
                'missing_after_filling': missing_after,
                'missing_after_pct': (missing_after / total_values) * 100 if total_values > 0 else 0,
                'improvement_pct': statistics['summary'].get('missing_percentage', 0) - ((missing_after / total_values) * 100 if total_values > 0 else 0),
                'data_quality': 100 - statistics['summary'].get('missing_percentage', 0),
                'method_used': self.params.get('method', 'Auto-selected')
            }
            
            return final_results
            
        except Exception as e:
            return {
                'error': str(e),
                'mean_value': 0,
                'total_value': 0,
                'data_quality': 0
            }
    
    def export_files(self, filled_data, final_results):
        """Export files to output folder"""
        try:
            output_folder = self.params['output_folder']
            
            # Create output folder if it doesn't exist
            os.makedirs(output_folder, exist_ok=True)
            
            # Create timestamp for file names
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = f"gap_filled_data_{timestamp}"
            
            export_paths = {
                'csv': os.path.join(output_folder, f"{base_name}.csv"),
                'excel': os.path.join(output_folder, f"{base_name}.xlsx"),
                'summary': os.path.join(output_folder, f"{base_name}_summary.txt"),
                'cmhyd': os.path.join(output_folder, f"{base_name}_cmhyd.txt"),
                'swat': os.path.join(output_folder, f"{base_name}_swat.txt")
            }
            
            # Export to CSV (in standard format)
            filled_data.to_csv(export_paths['csv'], index=False)
            
            # Export to Excel with multiple sheets
            with pd.ExcelWriter(export_paths['excel'], engine='openpyxl') as writer:
                # Filled data sheet
                filled_data.to_excel(writer, sheet_name='Filled_Data', index=False)
                
                # Summary sheet
                summary_df = pd.DataFrame([final_results])
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                
                # Statistics sheet
                if hasattr(self, 'gap_analysis'):
                    stats_df = pd.DataFrame([self.gap_analysis])
                    stats_df.to_excel(writer, sheet_name='Statistics', index=False)
            
            # Export summary text file
            with open(export_paths['summary'], 'w') as f:
                f.write("HYDROLOGICAL DATA GAP FILLING REPORT\n")
                f.write("=" * 60 + "\n\n")
                f.write(f"Date/Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Data Type: {self.params['data_type']}\n")
                f.write(f"Input Format: {self.params['data_format']}\n")
                f.write(f"Method Used: {final_results.get('method_used', 'Auto-selected')}\n")
                f.write(f"Period: {self.params['start_year']} - {self.params['end_year']}\n\n")
                
                f.write("RESULTS:\n")
                f.write("-" * 40 + "\n")
                f.write(f"Original Missing Data: {final_results.get('original_missing_pct', 0):.1f}%\n")
                f.write(f"Missing After Filling: {final_results.get('missing_after_pct', 0):.2f}%\n")
                f.write(f"Improvement: {final_results.get('improvement_pct', 0):.1f}%\n")
                f.write(f"Data Quality: {final_results.get('data_quality', 0):.1f}%\n")
                f.write(f"Mean Value: {final_results.get('mean_value', 0):.2f}\n")
                f.write(f"Total Value: {final_results.get('total_value', 0):.2f}\n")
            
            # Export CMhyd format
            self.export_cmhyd_format(filled_data, export_paths['cmhyd'])
            
            # Export SWAT format
            self.export_swat_format(filled_data, export_paths['swat'])
            
            return export_paths
            
        except Exception as e:
            raise Exception(f"Export failed: {str(e)}")
    
    def export_cmhyd_format(self, df, filepath):
        """Export in CMhyd format"""
        try:
            with open(filepath, 'w') as f:
                # CMhyd header format
                f.write("CMhyd Format - Gap Filled Data\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 40 + "\n")
                
                # Write data
                df.to_csv(f, index=False, sep='\t')
        except:
            # If CMhyd export fails, create a simple text file
            with open(filepath, 'w') as f:
                f.write("CMhyd format export not available\n")
    
    def export_swat_format(self, df, filepath):
        """Export in SWAT format"""
        try:
            with open(filepath, 'w') as f:
                # SWAT header format
                f.write("SWAT Format - Gap Filled Data\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 40 + "\n")
                
                # Write data in SWAT compatible format
                df.to_csv(f, index=False, sep=',')
        except:
            # If SWAT export fails, create a simple text file
            with open(filepath, 'w') as f:
                f.write("SWAT format export not available\n")


# ============================================================================
# MAIN DIALOG CLASS
# ============================================================================

class HydrologicalGapFillerDialog(QDialog):
    """Main dialog for Hydrological Gap Filler plugin"""
    
    # Signals
    processing_started = pyqtSignal()
    processing_finished = pyqtSignal()
    
    def __init__(self, parent=None):
        super(HydrologicalGapFillerDialog, self).__init__(parent)
        
        # Initialize processing thread
        self.processing_thread = None
        
        # Initialize progress tracking FIRST
        self.setup_progress_tracking()
        
        # Window properties
        self.setWindowTitle("Hydrological Data Gap Filler v3.0 (2025)")
        self.setMinimumSize(1000, 750)
        self.resize(1200, 850)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        
        # Try to load icon
        try:
            if QGIS_AVAILABLE:
                icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
                if os.path.exists(icon_path):
                    self.setWindowIcon(QIcon(icon_path))
                else:
                    # Create default icon
                    self.create_default_icon(icon_path)
        except:
            pass
        
        # Apply stylesheet
        self.setStyleSheet(self.get_stylesheet())
        
        # Initialize UI
        self.init_ui()
        
        # Connect signals
        self.connect_signals()
        
        # Set initial status
        self.update_status("Ready to process data", 0)
    
    def create_default_icon(self, icon_path):
        """Create a default icon if none exists"""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw water drop shape
        painter.setBrush(QBrush(QColor(33, 150, 243)))  # Blue color
        painter.setPen(Qt.NoPen)
        
        # Water drop shape
        painter.drawEllipse(16, 8, 32, 32)
        painter.drawEllipse(20, 32, 24, 24)
        
        # Add HDF text
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Arial", 16, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "HDF")
        painter.end()
        
        pixmap.save(icon_path)
    
    def get_stylesheet(self):
        """Return modern, professional stylesheet"""
        return """
        /* Modern, clean stylesheet */
        QDialog {
            background-color: #f8fafc;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 11px;
        }
        
        /* Group boxes */
        QGroupBox {
            font-weight: bold;
            border: 1px solid #d1d9e6;
            border-radius: 6px;
            margin-top: 10px;
            padding-top: 12px;
            background-color: white;
            font-size: 11px;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 8px 0 8px;
            color: #2c5282;
            font-weight: bold;
            font-size: 11px;
        }
        
        /* Buttons */
        QPushButton {
            background-color: #4299e1;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: 600;
            min-width: 90px;
            font-size: 11px;
        }
        
        QPushButton:hover {
            background-color: #3182ce;
        }
        
        QPushButton:pressed {
            background-color: #2c5282;
        }
        
        QPushButton:disabled {
            background-color: #cbd5e0;
            color: #718096;
        }
        
        QPushButton#btnProcess {
            background-color: #38a169;
            font-size: 12px;
            padding: 10px 20px;
        }
        
        QPushButton#btnProcess:hover {
            background-color: #2f855a;
        }
        
        QPushButton#btnExport {
            background-color: #805ad5;
        }
        
        QPushButton#btnExport:hover {
            background-color: #6b46c1;
        }
        
        QPushButton#btnHelp {
            background-color: #ed8936;
        }
        
        QPushButton#btnHelp:hover {
            background-color: #dd6b20;
        }
        
        QPushButton#btnClear {
            background-color: #f56565;
        }
        
        QPushButton#btnClear:hover {
            background-color: #e53e3e;
        }
        
        /* Form controls */
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
            padding: 6px 8px;
            border: 1px solid #cbd5e0;
            border-radius: 4px;
            background-color: white;
            font-size: 11px;
            min-height: 24px;
        }
        
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
            border: 1px solid #4299e1;
            background-color: #ebf8ff;
        }
        
        /* Tables */
        QTableWidget {
            background-color: white;
            alternate-background-color: #f7fafc;
            gridline-color: #e2e8f0;
            selection-background-color: #4299e1;
            selection-color: white;
            font-size: 10px;
        }
        
        QTableWidget::item {
            padding: 4px 6px;
        }
        
        QHeaderView::section {
            background-color: #2c5282;
            color: white;
            padding: 6px 8px;
            font-weight: 600;
            border: none;
            font-size: 10px;
        }
        
        /* Progress bar */
        QProgressBar {
            border: 1px solid #cbd5e0;
            border-radius: 3px;
            background-color: white;
            font-weight: 600;
            height: 20px;
        }
        
        QProgressBar::chunk {
            background-color: #38a169;
            border-radius: 3px;
        }
        
        /* Tabs */
        QTabWidget::pane {
            border: 1px solid #cbd5e0;
            background-color: white;
            border-radius: 4px;
        }
        
        QTabBar::tab {
            background-color: #edf2f7;
            padding: 8px 16px;
            margin-right: 2px;
            border-radius: 4px 4px 0 0;
            font-weight: 600;
            color: #4a5568;
            font-size: 11px;
            min-width: 100px;
        }
        
        QTabBar::tab:selected {
            background-color: #4299e1;
            color: white;
        }
        
        QTabBar::tab:hover:!selected {
            background-color: #e2e8f0;
        }
        
        /* Title - FIXED: Clean solid color */
        QLabel#titleLabel {
            font-size: 20px;
            font-weight: bold;
            color: #2c5282;
            padding: 6px 0;
        }
        
        /* Status label */
        QLabel#statusLabel {
            font-weight: 600;
            color: #2c5282;
            padding: 6px 10px;
            background-color: #ebf8ff;
            border-radius: 4px;
            border: 1px solid #bee3f8;
            font-size: 11px;
        }
        
        /* Checkboxes and radio buttons */
        QCheckBox, QRadioButton {
            font-size: 11px;
            spacing: 6px;
        }
        
        QCheckBox::indicator, QRadioButton::indicator {
            width: 14px;
            height: 14px;
        }
        
        QCheckBox::indicator:checked {
            background-color: #4299e1;
            border: 1px solid #2c5282;
        }
        
        QRadioButton::indicator:checked {
            background-color: #4299e1;
            border: 1px solid #2c5282;
            border-radius: 7px;
        }
        """
    
    def setup_progress_tracking(self):
        """Setup progress tracking system"""
        self.processing_steps = [
            "Loading data from input source...",
            "Converting data to standard format...",
            "Analyzing data structure...",
            "Detecting gaps and missing values...",
            "Calculating statistics...",
            "Selecting optimal filling method...",
            "Filling gaps using selected method...",
            "Converting back to original format...",
            "Calculating final results...",
            "Exporting files in selected formats...",
            "Finalizing and cleaning up..."
        ]
        
        self.current_step = 0
    
    def init_ui(self):
        """Initialize the user interface"""
        main_layout = QVBoxLayout()
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(12, 12, 12, 12)
        
        # Header
        header_widget = self.create_header()
        main_layout.addWidget(header_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        self.tab_widget.setTabPosition(QTabWidget.North)
        
        # Create tabs
        self.input_tab = self.create_input_tab()
        self.processing_tab = self.create_processing_tab()
        self.output_tab = self.create_output_tab()
        self.help_tab = self.create_help_tab()
        
        self.tab_widget.addTab(self.input_tab, "📁 Input Data")
        self.tab_widget.addTab(self.processing_tab, "⚙️ Processing")
        self.tab_widget.addTab(self.output_tab, "📊 Results")
        self.tab_widget.addTab(self.help_tab, "❓ Help")
        
        main_layout.addWidget(self.tab_widget, 1)
        
        # Status bar
        status_widget = self.create_status_bar()
        main_layout.addWidget(status_widget)
        
        # Control buttons
        button_widget = self.create_control_buttons()
        main_layout.addWidget(button_widget)
        
        self.setLayout(main_layout)
        
        # Store for results
        self.processing_results = None
    
    def create_header(self):
        """Create header with title and logo"""
        header_widget = QWidget()
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 10)
        
        # Logo
        logo_widget = QWidget()
        logo_widget.setFixedSize(50, 50)
        logo_widget.setStyleSheet("""
            QWidget {
                background: qradialgradient(cx:0.5, cy:0.5, radius: 0.5,
                                          fx:0.5, fy:0.5,
                                          stop:0 white, stop:1 #4299e1);
                border-radius: 25px;
                border: 2px solid #2c5282;
            }
        """)
        
        logo_text = QLabel("HDF")
        logo_text.setAlignment(Qt.AlignCenter)
        logo_text.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        
        logo_layout = QVBoxLayout(logo_widget)
        logo_layout.addWidget(logo_text)
        
        # Title and info
        title_widget = QWidget()
        title_layout = QVBoxLayout()
        title_layout.setSpacing(2)
        
        title_label = QLabel("Hydrological Data Gap Filler v3.0")
        title_label.setObjectName("titleLabel")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        
        subtitle_label = QLabel("Comprehensive hydrological & meteorological data processing")
        subtitle_label.setStyleSheet("color: #4a5568; font-size: 10px; font-style: italic;")
        
        author_label = QLabel("© 2025 M. G. Gurmu | mggurmu@gmail.com")
        author_label.setStyleSheet("color: #2c5282; font-size: 9px; font-weight: 600;")
        
        title_layout.addWidget(title_label)
        title_layout.addWidget(subtitle_label)
        title_layout.addWidget(author_label)
        title_widget.setLayout(title_layout)
        
        header_layout.addWidget(logo_widget)
        header_layout.addSpacing(10)
        header_layout.addWidget(title_widget)
        header_layout.addStretch()
        
        header_widget.setLayout(header_layout)
        return header_widget
    
    def create_input_tab(self):
        """Create input data tab with simplified format options"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(10)
        
        # 1. Input Type Selection
        input_type_group = QGroupBox("📊 Input Type")
        input_type_layout = QVBoxLayout()
        
        # Input type radio buttons
        self.rbnSingleFile = QRadioButton("Single Station (One Excel File)")
        self.rbnMultiSheet = QRadioButton("Multiple Stations (Multiple Sheets in One Excel File)")
        self.rbnMultiFolder = QRadioButton("Multiple Stations (Multiple Excel Files in Folder)")
        
        self.rbnSingleFile.setChecked(True)
        
        input_type_layout.addWidget(self.rbnSingleFile)
        input_type_layout.addWidget(self.rbnMultiSheet)
        input_type_layout.addWidget(self.rbnMultiFolder)
        
        input_type_group.setLayout(input_type_layout)
        scroll_layout.addWidget(input_type_group)
        
        # 2. File Selection (Dynamic based on input type)
        self.file_selection_group = QGroupBox("📂 File Selection")
        self.file_selection_layout = QGridLayout()
        self.file_selection_layout.setSpacing(6)
        self.file_selection_layout.setColumnStretch(1, 1)
        
        # Single file selection
        self.lblExcelFile = QLabel("Excel File:")
        self.txtExcelPath = QLineEdit()
        self.txtExcelPath.setPlaceholderText("Browse to select Excel file...")
        self.btnBrowseExcel = QPushButton("Browse...")
        self.btnBrowseExcel.setFixedWidth(80)
        
        # Sheet selection (for single and multi-sheet)
        self.lblSheetName = QLabel("Sheet Name:")
        self.cmbSheet = QComboBox()
        self.cmbSheet.setEditable(True)
        self.btnReloadSheets = QPushButton("Reload")
        self.btnReloadSheets.setFixedWidth(80)
        
        # Folder selection (for multi-folder)
        self.lblInputFolder = QLabel("Input Folder:")
        self.txtInputFolder = QLineEdit()
        self.txtInputFolder.setPlaceholderText("Browse to select folder with Excel files...")
        self.btnBrowseFolder = QPushButton("Browse...")
        self.btnBrowseFolder.setFixedWidth(80)
        
        # Output folder (common for all)
        self.lblOutputFolder = QLabel("Output Folder:")
        self.txtOutputPath = QLineEdit()
        self.txtOutputPath.setPlaceholderText("Select folder for output files...")
        self.btnBrowseOutput = QPushButton("Browse...")
        self.btnBrowseOutput.setFixedWidth(80)
        
        # Add widgets to layout (will be shown/hidden based on input type)
        self.file_selection_layout.addWidget(self.lblExcelFile, 0, 0)
        self.file_selection_layout.addWidget(self.txtExcelPath, 0, 1)
        self.file_selection_layout.addWidget(self.btnBrowseExcel, 0, 2)
        
        self.file_selection_layout.addWidget(self.lblSheetName, 1, 0)
        self.file_selection_layout.addWidget(self.cmbSheet, 1, 1)
        self.file_selection_layout.addWidget(self.btnReloadSheets, 1, 2)
        
        self.file_selection_layout.addWidget(self.lblInputFolder, 2, 0)
        self.file_selection_layout.addWidget(self.txtInputFolder, 2, 1)
        self.file_selection_layout.addWidget(self.btnBrowseFolder, 2, 2)
        
        self.file_selection_layout.addWidget(self.lblOutputFolder, 3, 0)
        self.file_selection_layout.addWidget(self.txtOutputPath, 3, 1)
        self.file_selection_layout.addWidget(self.btnBrowseOutput, 3, 2)
        
        self.file_selection_group.setLayout(self.file_selection_layout)
        scroll_layout.addWidget(self.file_selection_group)
        
        # 3. Data Configuration
        config_group = QGroupBox("⚙️ Data Configuration")
        config_layout = QGridLayout()
        config_layout.setSpacing(6)
        
        # Data type
        config_layout.addWidget(QLabel("Data Type:"), 0, 0)
        self.cmbDataType = QComboBox()
        self.cmbDataType.addItems([
            "Precipitation/Rainfall (mm)",
            "Temperature - Maximum (°C)",
            "Temperature - Minimum (°C)",
            "Temperature - Average (°C)",
            "Wind Speed (m/s)",
            "Solar Radiation (W/m²)",
            "Sunshine Hours (hours)",
            "Relative Humidity (%)",
            "Flow/Discharge (m³/s)",
            "Water Quality Parameters",
            "Other"
        ])
        config_layout.addWidget(self.cmbDataType, 0, 1)
        
        # Data format (SIMPLIFIED to only two options)
        config_layout.addWidget(QLabel("Data Format:"), 1, 0)
        self.cmbDataFormat = QComboBox()
        self.cmbDataFormat.addItems([
            "Days Horizontal, Months Vertical",
            "Days Vertical, Months Horizontal"
        ])
        config_layout.addWidget(self.cmbDataFormat, 1, 1)
        
        # Format description
        format_info = QLabel(
            "Days Horizontal, Months Vertical: Standard meteorological format with years as columns\n"
            "Days Vertical, Months Horizontal: Will be transposed to standard format"
        )
        format_info.setStyleSheet("""
            QLabel {
                background-color: #ebf8ff;
                border: 1px solid #bee3f8;
                border-radius: 4px;
                padding: 6px;
                color: #2c5282;
                font-size: 9px;
            }
        """)
        format_info.setWordWrap(True)
        config_layout.addWidget(format_info, 2, 0, 1, 2)
        
        # Year range
        config_layout.addWidget(QLabel("Year Range:"), 3, 0)
        year_widget = QWidget()
        year_layout = QHBoxLayout(year_widget)
        year_layout.setContentsMargins(0, 0, 0, 0)
        
        self.spnStartYear = QSpinBox()
        self.spnStartYear.setRange(1900, 2100)
        self.spnStartYear.setValue(2000)
        self.spnStartYear.setFixedWidth(80)
        
        self.spnEndYear = QSpinBox()
        self.spnEndYear.setRange(1900, 2100)
        self.spnEndYear.setValue(2025)
        self.spnEndYear.setFixedWidth(80)
        
        year_layout.addWidget(QLabel("From:"))
        year_layout.addWidget(self.spnStartYear)
        year_layout.addWidget(QLabel("To:"))
        year_layout.addWidget(self.spnEndYear)
        year_layout.addStretch()
        
        config_layout.addWidget(year_widget, 3, 1)
        
        config_group.setLayout(config_layout)
        scroll_layout.addWidget(config_group)
        
        # 4. Stations List (for multi-station inputs)
        self.stations_group = QGroupBox("🏭 Stations List")
        self.stations_group.setVisible(False)
        stations_layout = QVBoxLayout()
        
        self.lstStations = QListWidget()
        self.lstStations.setMaximumHeight(100)
        
        stations_layout.addWidget(self.lstStations)
        self.stations_group.setLayout(stations_layout)
        scroll_layout.addWidget(self.stations_group)
        
        # 5. Data Preview
        preview_group = QGroupBox("🔍 Data Preview")
        preview_layout = QVBoxLayout()
        
        # Preview controls
        preview_controls = QWidget()
        controls_layout = QHBoxLayout(preview_controls)
        
        self.btnPreviewData = QPushButton("Preview Data")
        self.btnPreviewData.setFixedWidth(100)
        self.lblPreviewInfo = QLabel("No data loaded")
        self.lblPreviewInfo.setStyleSheet("color: #718096; font-size: 10px;")
        
        controls_layout.addWidget(self.btnPreviewData)
        controls_layout.addWidget(self.lblPreviewInfo)
        controls_layout.addStretch()
        
        preview_layout.addWidget(preview_controls)
        
        # Preview table
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(6)
        self.preview_table.setHorizontalHeaderLabels(["Year", "Jan", "Feb", "Mar", "Apr", "..."])
        self.preview_table.setMaximumHeight(200)
        
        preview_layout.addWidget(self.preview_table)
        preview_group.setLayout(preview_layout)
        scroll_layout.addWidget(preview_group)
        
        scroll_layout.addStretch()
        
        # Set scroll area
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)
        
        widget.setLayout(layout)
        return widget
    
    def create_processing_tab(self):
        """Create processing options tab with updated thresholds"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(10)
        
        # 1. Gap Filling Strategy with AUTOMATIC selection
        strategy_group = QGroupBox("🎯 Gap Filling Strategy (Automatic Selection)")
        strategy_layout = QVBoxLayout()
        
        # Method selection - Now for display only, selection is automatic
        self.lblSelectedMethod = QLabel("Method will be selected AUTOMATICALLY based on missing data percentage")
        self.lblSelectedMethod.setStyleSheet("""
            QLabel {
                font-weight: bold;
                color: #2c5282;
                padding: 8px;
                background-color: #ebf8ff;
                border-radius: 4px;
                border: 1px solid #bee3f8;
            }
        """)
        self.lblSelectedMethod.setWordWrap(True)
        strategy_layout.addWidget(self.lblSelectedMethod)
        
        # Threshold information - UPDATED with your ranges
        threshold_info = QLabel(
            "AUTOMATIC METHOD SELECTION BASED ON MISSING DATA:\n\n"
            "• <10% missing: Linear/Cubic Interpolation\n"
            "• 10-20% missing: Seasonal/Regression Methods\n"
            "• 20-60% missing: Machine Learning (KNN/Random Forest)\n"
            "• >60% missing: ML with Satellite Data Consideration\n\n"
            "Percentage will be calculated automatically from your data."
        )
        threshold_info.setStyleSheet("""
            QLabel {
                background-color: #f0fff4;
                border: 1px solid #c6f6d5;
                border-radius: 4px;
                padding: 10px;
                color: #276749;
                font-size: 10px;
            }
        """)
        threshold_info.setWordWrap(True)
        strategy_layout.addWidget(threshold_info)
        
        # Current missing percentage display
        self.lblMissingInfo = QLabel("Missing percentage will be calculated after data loading")
        self.lblMissingInfo.setStyleSheet("""
            QLabel {
                font-weight: 600;
                color: #d69e2e;
                padding: 6px;
                background-color: #fffaf0;
                border-radius: 4px;
                border: 1px solid #feebc8;
            }
        """)
        strategy_layout.addWidget(self.lblMissingInfo)
        
        strategy_group.setLayout(strategy_layout)
        scroll_layout.addWidget(strategy_group)
        
        # 2. Parameters
        params_group = QGroupBox("⚙️ Parameters")
        params_layout = QGridLayout()
        params_layout.setSpacing(6)
        
        # Max gap length
        params_layout.addWidget(QLabel("Max Gap Length (days):"), 0, 0)
        self.spnMaxGap = QSpinBox()
        self.spnMaxGap.setRange(1, 365)
        self.spnMaxGap.setValue(30)
        self.spnMaxGap.setSuffix(" days")
        params_layout.addWidget(self.spnMaxGap, 0, 1)
        
        # Advanced options
        self.chkUseNeighbors = QCheckBox("Use neighboring stations correlation (for multi-station data)")
        self.chkUseNeighbors.setChecked(True)
        params_layout.addWidget(self.chkUseNeighbors, 1, 0, 1, 2)
        
        self.chkSeasonalAdjust = QCheckBox("Apply seasonal adjustment")
        self.chkSeasonalAdjust.setChecked(True)
        params_layout.addWidget(self.chkSeasonalAdjust, 2, 0, 1, 2)
        
        self.chkSatelliteData = QCheckBox("Consider satellite data reference for gaps >60%")
        params_layout.addWidget(self.chkSatelliteData, 3, 0, 1, 2)
        
        params_group.setLayout(params_layout)
        scroll_layout.addWidget(params_group)
        
        # 3. Analysis Options
        analysis_group = QGroupBox("📈 Analysis Options")
        analysis_layout = QGridLayout()
        
        self.chkCalculateStats = QCheckBox("Calculate comprehensive statistics")
        self.chkCalculateStats.setChecked(True)
        
        self.chkExportStats = QCheckBox("Export statistics reports")
        self.chkExportStats.setChecked(True)
        
        self.chkGapAnalysis = QCheckBox("Perform detailed gap analysis")
        self.chkGapAnalysis.setChecked(True)
        
        self.chkTrendAnalysis = QCheckBox("Perform trend analysis")
        
        analysis_layout.addWidget(self.chkCalculateStats, 0, 0)
        analysis_layout.addWidget(self.chkExportStats, 0, 1)
        analysis_layout.addWidget(self.chkGapAnalysis, 1, 0)
        analysis_layout.addWidget(self.chkTrendAnalysis, 1, 1)
        
        analysis_group.setLayout(analysis_layout)
        scroll_layout.addWidget(analysis_group)
        
        # 4. Export Formats
        export_group = QGroupBox("💾 Export Formats")
        export_layout = QGridLayout()
        
        self.chkExportCSV = QCheckBox("CSV (Standard Format)")
        self.chkExportCSV.setChecked(True)
        
        self.chkExportExcel = QCheckBox("Excel (Multiple Sheets)")
        self.chkExportExcel.setChecked(True)
        
        self.chkExportCMhyd = QCheckBox("CMhyd Format")
        self.chkExportCMhyd.setChecked(True)
        
        self.chkExportSWAT = QCheckBox("SWAT Format")
        self.chkExportSWAT.setChecked(True)
        
        self.chkExportSummary = QCheckBox("Summary Report")
        self.chkExportSummary.setChecked(True)
        
        export_layout.addWidget(self.chkExportCSV, 0, 0)
        export_layout.addWidget(self.chkExportExcel, 0, 1)
        export_layout.addWidget(self.chkExportCMhyd, 1, 0)
        export_layout.addWidget(self.chkExportSWAT, 1, 1)
        export_layout.addWidget(self.chkExportSummary, 2, 0)
        
        export_group.setLayout(export_layout)
        scroll_layout.addWidget(export_group)
        
        # 5. Progress Tracking
        progress_group = QGroupBox("📊 Progress Tracking")
        progress_layout = QVBoxLayout()
        
        self.progress_steps_widget = QListWidget()
        self.progress_steps_widget.setMaximumHeight(150)
        
        # Initialize steps
        for step in self.processing_steps:
            item = QListWidgetItem(f"○ {step}")
            item.setForeground(QColor(100, 100, 100))
            self.progress_steps_widget.addItem(item)
        
        progress_layout.addWidget(self.progress_steps_widget)
        progress_group.setLayout(progress_layout)
        scroll_layout.addWidget(progress_group)
        
        scroll_layout.addStretch()
        
        # Set scroll area
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)
        
        widget.setLayout(layout)
        return widget
    
    def create_output_tab(self):
        """Create output/results tab with comprehensive statistics"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Splitter for resizable sections
        splitter = QSplitter(Qt.Vertical)
        splitter.setChildrenCollapsible(False)
        
        # 1. Results Summary
        results_group = QGroupBox("✅ Processing Results")
        results_layout = QVBoxLayout()
        
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(150)
        self.results_text.setStyleSheet("font-family: 'Courier New', monospace; font-size: 10px;")
        
        results_layout.addWidget(self.results_text)
        results_group.setLayout(results_layout)
        splitter.addWidget(results_group)
        
        # 2. Missing Data Analysis
        missing_group = QGroupBox("⚠️ Missing Data Analysis")
        missing_layout = QVBoxLayout()
        
        self.missing_table = QTableWidget()
        self.missing_table.setColumnCount(6)
        self.missing_table.setHorizontalHeaderLabels(["Station", "Total", "Missing", "Missing %", "Status", "Recommendation"])
        self.missing_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.missing_table.setMaximumHeight(180)
        
        missing_layout.addWidget(self.missing_table)
        missing_group.setLayout(missing_layout)
        splitter.addWidget(missing_group)
        
        # 3. Statistics Preview
        stats_group = QGroupBox("📊 Statistics Summary")
        stats_layout = QVBoxLayout()
        
        # Tab widget for different statistics views
        stats_tabs = QTabWidget()
        
        # Monthly statistics
        monthly_tab = QWidget()
        monthly_layout = QVBoxLayout()
        self.monthly_stats_table = QTableWidget()
        self.monthly_stats_table.setColumnCount(8)
        self.monthly_stats_table.setHorizontalHeaderLabels(["Year", "Month", "Sum/Total", "Average", "Max", "Min", "Std Dev", "Dry Days"])
        monthly_layout.addWidget(self.monthly_stats_table)
        monthly_tab.setLayout(monthly_layout)
        stats_tabs.addTab(monthly_tab, "📅 Monthly")
        
        # Yearly statistics
        yearly_tab = QWidget()
        yearly_layout = QVBoxLayout()
        self.yearly_stats_table = QTableWidget()
        self.yearly_stats_table.setColumnCount(7)
        self.yearly_stats_table.setHorizontalHeaderLabels(["Year", "Annual Total", "Annual Avg", "Max Daily", "Min Daily", "Std Dev", "Wet Days"])
        yearly_layout.addWidget(self.yearly_stats_table)
        yearly_tab.setLayout(yearly_layout)
        stats_tabs.addTab(yearly_tab, "📈 Yearly")
        
        # Station statistics
        station_tab = QWidget()
        station_layout = QVBoxLayout()
        self.station_stats_table = QTableWidget()
        self.station_stats_table.setColumnCount(6)
        self.station_stats_table.setHorizontalHeaderLabels(["Station", "Period", "Mean", "Total", "Max", "Missing %"])
        station_layout.addWidget(self.station_stats_table)
        station_tab.setLayout(station_layout)
        stats_tabs.addTab(station_tab, "🏭 Stations")
        
        stats_layout.addWidget(stats_tabs)
        stats_group.setLayout(stats_layout)
        splitter.addWidget(stats_group)
        
        # Set initial sizes
        splitter.setSizes([150, 180, 400])
        
        layout.addWidget(splitter, 1)
        widget.setLayout(layout)
        return widget
    
    def create_help_tab(self):
        """Create help/documentation tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        help_content = QWidget()
        help_layout = QVBoxLayout(help_content)
        
        # Help text browser
        help_text = QTextBrowser()
        help_text.setOpenExternalLinks(True)
        
        # Comprehensive help content
        help_content_html = """
        <html>
        <head>
        <style>
            body { 
                font-family: 'Segoe UI', Arial, sans-serif; 
                line-height: 1.5; 
                color: #2d3748;
                margin: 15px;
                font-size: 11px;
            }
            h1 { 
                color: #2c5282; 
                border-bottom: 2px solid #4299e1; 
                padding-bottom: 8px;
                font-size: 18px;
                margin-top: 0;
            }
            h2 { 
                color: #2c5282; 
                margin-top: 20px; 
                padding-bottom: 4px;
                border-bottom: 1px solid #cbd5e0;
                font-size: 14px;
            }
            h3 { 
                color: #4a5568; 
                margin-top: 15px;
                font-size: 12px;
            }
            .info-box {
                background-color: #ebf8ff;
                border-left: 4px solid #4299e1;
                padding: 12px;
                margin: 12px 0;
                border-radius: 0 4px 4px 0;
            }
            .warning-box {
                background-color: #fff5f5;
                border-left: 4px solid #f56565;
                padding: 12px;
                margin: 12px 0;
                border-radius: 0 4px 4px 0;
            }
            .success-box {
                background-color: #f0fff4;
                border-left: 4px solid #38a169;
                padding: 12px;
                margin: 12px 0;
                border-radius: 0 4px 4px 0;
            }
            table { 
                border-collapse: collapse; 
                width: 100%; 
                margin: 12px 0;
                font-size: 11px;
                border: 1px solid #e2e8f0;
            }
            th { 
                background-color: #2c5282; 
                color: white; 
                padding: 8px; 
                text-align: left;
                font-weight: 600;
            }
            td { 
                padding: 8px; 
                border-bottom: 1px solid #e2e8f0;
                border-right: 1px solid #e2e8f0;
            }
            tr:nth-child(even) {
                background-color: #f7fafc;
            }
            .step {
                background-color: #4299e1;
                color: white;
                width: 20px;
                height: 20px;
                border-radius: 50%;
                display: inline-block;
                text-align: center;
                margin-right: 8px;
                font-weight: bold;
                line-height: 20px;
            }
            .data-type {
                background-color: #edf2f7;
                padding: 4px 8px;
                border-radius: 3px;
                margin: 2px;
                display: inline-block;
                font-size: 10px;
            }
        </style>
        </head>
        <body>
        
        <h1>🌊 Hydrological Data Gap Filler v3.0 (2025)</h1>
        
        <div class="info-box">
        <strong>📋 Plugin Information:</strong><br>
        <strong>Author:</strong> M. G. Gurmu<br>
        <strong>Email:</strong> mggurmu@gmail.com<br>
        <strong>Version:</strong> 3.0.0 (2025 Release)<br>
        <strong>Purpose:</strong> Comprehensive hydrological and meteorological data gap filling tool
        </div>
        
        <h2>📊 Supported Data Types</h2>
        <p>This plugin supports the following data types with appropriate units:</p>
        
        <span class="data-type">Precipitation/Rainfall (mm)</span>
        <span class="data-type">Temperature - Maximum (°C)</span>
        <span class="data-type">Temperature - Minimum (°C)</span>
        <span class="data-type">Temperature - Average (°C)</span>
        <span class="data-type">Wind Speed (m/s)</span>
        <span class="data-type">Solar Radiation (W/m²)</span>
        <span class="data-type">Sunshine Hours (hours)</span>
        <span class="data-type">Relative Humidity (%)</span>
        <span class="data-type">Flow/Discharge (m³/s)</span>
        <span class="data-type">Water Quality Parameters</span>
        
        <h2>🚀 Quick Start Guide</h2>
        <p><span class="step">1</span> <strong>Select Input Type:</strong> Choose single station or multiple stations</p>
        <p><span class="step">2</span> <strong>Select Data Format:</strong> Choose Days Horizontal or Days Vertical format</p>
        <p><span class="step">3</span> <strong>Browse Files/Folders:</strong> Select your Excel file(s) or folder</p>
        <p><span class="step">4</span> <strong>Configure Data Type:</strong> Select the appropriate data type</p>
        <p><span class="step">5</span> <strong>Process Data:</strong> Click "Start Processing" - method selected automatically</p>
        <p><span class="step">6</span> <strong>Export Results:</strong> Export in multiple formats for different applications</p>
        
        <div class="success-box">
        <strong>💡 Key Feature:</strong> Method selection is AUTOMATIC based on missing data percentage calculated from your data.
        </div>
        
        <h2>🎯 Automatic Gap Filling Strategy</h2>
        <p>The plugin automatically selects methods based on missing data percentage:</p>
        
        <table>
        <tr><th>Missing Data %</th><th>Recommended Method</th><th>Description</th></tr>
        <tr><td>&lt; 10%</td><td>Linear/Cubic Interpolation</td><td>Simple interpolation methods</td></tr>
        <tr><td>10-20%</td><td>Seasonal/Regression Methods</td><td>Pattern-based and statistical methods</td></tr>
        <tr><td>20-60%</td><td>Machine Learning (KNN/Random Forest)</td><td>Advanced ML algorithms</td></tr>
        <tr><td>&gt; 60%</td><td>ML with Satellite Data Consideration</td><td>Advanced methods with external data</td></tr>
        </table>
        
        <h2>📈 Data Format Support</h2>
        <p>Two input formats are supported:</p>
        
        <table>
        <tr><th>Format</th><th>Description</th><th>Example</th></tr>
        <tr><td>Days Horizontal, Months Vertical</td><td>Standard meteorological format with years as columns</td><td>Years as column headers, months as rows</td></tr>
        <tr><td>Days Vertical, Months Horizontal</td><td>Transposed format - will be converted automatically</td><td>Months as column headers, days as rows</td></tr>
        </table>
        
        <div class="info-box">
        <strong>📝 Note:</strong> All data is internally converted to "Days Horizontal, Months Vertical" format for processing, then converted back for export if needed.
        </div>
        
        <h2>🏭 Multi-Station Support</h2>
        <p>Three input modes for stations:</p>
        <ul>
            <li><strong>Single Station:</strong> One Excel file with one sheet</li>
            <li><strong>Multiple Sheets:</strong> One Excel file with multiple sheets (one sheet per station)</li>
            <li><strong>Multiple Files:</strong> Multiple Excel files in a folder (one file per station)</li>
        </ul>
        
        <h2>💾 Export Formats</h2>
        <ul>
            <li><strong>CSV:</strong> Standard comma-separated values</li>
            <li><strong>Excel:</strong> Multi-sheet Excel file with data and statistics</li>
            <li><strong>CMhyd:</strong> Ready-to-use format for CMhyd software</li>
            <li><strong>SWAT:</strong> Formatted input for SWAT hydrological model</li>
            <li><strong>Summary Report:</strong> Comprehensive text report of all analyses</li>
        </ul>
        
        <div class="warning-box">
        <strong>⚠️ Important Notes:</strong><br>
        1. Input data should be in daily time series format<br>
        2. Use consistent units throughout your dataset<br>
        3. For data with &gt;60% missing, consider using satellite data sources<br>
        4. Always validate results against known data points<br>
        5. Save processing parameters for reproducibility
        </div>
        
        <h2>🆘 Troubleshooting</h2>
        
        <table>
        <tr><th>Issue</th><th>Solution</th></tr>
        <tr><td>File not loading</td><td>Check file path and Excel format</td></tr>
        <tr><td>Wrong data format</td><td>Select correct format (Days Horizontal or Days Vertical)</td></tr>
        <tr><td>Memory error</td><td>Process smaller year ranges or fewer stations</td></tr>
        <tr><td>Export errors</td><td>Check output folder permissions</td></tr>
        <tr><td>Missing libraries</td><td>Install required packages (pandas, scikit-learn)</td></tr>
        </table>
        
        <h2>📞 Support & Contact</h2>
        <p>For technical support, bug reports, or feature requests:</p>
        <ul>
            <li><strong>Author:</strong> M. G. Gurmu</li>
            <li><strong>Email:</strong> mggurmu@gmail.com</li>
            <li><strong>Year:</strong> 2025 Release</li>
            <li><strong>Compatibility:</strong> QGIS 3.16+</li>
        </ul>
        
        </body>
        </html>
        """
        
        help_text.setHtml(help_content_html)
        help_layout.addWidget(help_text)
        
        scroll_area.setWidget(help_content)
        layout.addWidget(scroll_area)
        widget.setLayout(layout)
        return widget
    
    def create_status_bar(self):
        """Create status bar with progress"""
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 4, 0, 4)
        
        # Status label
        self.status_label = QLabel("Ready to process data")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.status_label.setMinimumWidth(200)
        
        # Progress bar (only visible during processing)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setVisible(False)
        self.progress_bar.setMinimumWidth(150)
        
        # Time estimate
        self.lbl_time_estimate = QLabel("")
        self.lbl_time_estimate.setStyleSheet("color: #718096; font-size: 10px;")
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar, 1)
        layout.addWidget(self.lbl_time_estimate)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def create_control_buttons(self):
        """Create control buttons panel"""
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setSpacing(8)
        
        # Process button
        self.btnProcess = QPushButton("▶ Start Processing")
        self.btnProcess.setObjectName("btnProcess")
        self.btnProcess.setMinimumHeight(36)
        
        # Export button
        self.btnExport = QPushButton("💾 Export Results")
        self.btnExport.setObjectName("btnExport")
        self.btnExport.setToolTip("Export current results")
        self.btnExport.setEnabled(False)
        
        # Statistics button
        self.btnViewStats = QPushButton("📊 View Statistics")
        self.btnViewStats.setToolTip("View detailed statistics")
        self.btnViewStats.setEnabled(False)
        
        layout.addWidget(self.btnProcess)
        layout.addWidget(self.btnExport)
        layout.addWidget(self.btnViewStats)
        layout.addStretch()
        
        # Help button
        self.btnHelp = QPushButton("❓ Help")
        self.btnHelp.setObjectName("btnHelp")
        self.btnHelp.setToolTip("Open help documentation")
        
        # Clear button
        self.btnClear = QPushButton("🗑️ Clear All")
        self.btnClear.setObjectName("btnClear")
        self.btnClear.setToolTip("Clear all inputs and results")
        
        # Close button
        self.btnClose = QPushButton("✕ Close")
        self.btnClose.setToolTip("Close the plugin window")
        
        layout.addWidget(self.btnHelp)
        layout.addWidget(self.btnClear)
        layout.addWidget(self.btnClose)
        
        widget.setLayout(layout)
        return widget
    
    def connect_signals(self):
        """Connect all signals and slots"""
        # Input type changes
        self.rbnSingleFile.toggled.connect(self.on_input_type_changed)
        self.rbnMultiSheet.toggled.connect(self.on_input_type_changed)
        self.rbnMultiFolder.toggled.connect(self.on_input_type_changed)
        
        # File browsing
        self.btnBrowseExcel.clicked.connect(self.browse_excel_file)
        self.btnBrowseFolder.clicked.connect(self.browse_input_folder)
        self.btnBrowseOutput.clicked.connect(self.browse_output_folder)  # Fixed this line
        self.btnReloadSheets.clicked.connect(lambda: self.load_excel_sheets(self.txtExcelPath.text()))
        
        # Preview button
        self.btnPreviewData.clicked.connect(self.preview_data)
        
        # Control buttons
        self.btnProcess.clicked.connect(self.process_data)
        self.btnExport.clicked.connect(self.export_results)
        self.btnViewStats.clicked.connect(self.view_detailed_statistics)
        self.btnHelp.clicked.connect(lambda: self.tab_widget.setCurrentIndex(3))
        self.btnClear.clicked.connect(self.clear_all)
        self.btnClose.clicked.connect(self.close)
        
        # Connect processing signals
        self.processing_started.connect(self.on_processing_started)
        self.processing_finished.connect(self.on_processing_finished)
    
    def browse_output_folder(self):
        """Browse for output folder"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder",
            ""
        )
        if folder_path:
            self.txtOutputPath.setText(folder_path)
    
    def on_input_type_changed(self):
        """Handle input type selection change"""
        is_single = self.rbnSingleFile.isChecked()
        is_multi_sheet = self.rbnMultiSheet.isChecked()
        is_multi_folder = self.rbnMultiFolder.isChecked()
        
        # Show/hide file selection widgets
        self.lblExcelFile.setVisible(is_single or is_multi_sheet)
        self.txtExcelPath.setVisible(is_single or is_multi_sheet)
        self.btnBrowseExcel.setVisible(is_single or is_multi_sheet)
        
        self.lblSheetName.setVisible(is_single)
        self.cmbSheet.setVisible(is_single)
        self.btnReloadSheets.setVisible(is_single)
        
        self.lblInputFolder.setVisible(is_multi_folder)
        self.txtInputFolder.setVisible(is_multi_folder)
        self.btnBrowseFolder.setVisible(is_multi_folder)
        
        # Show/hide stations group
        self.stations_group.setVisible(is_multi_sheet or is_multi_folder)
        
        # Update status
        if is_single:
            self.update_status("Single station mode selected", 0)
        elif is_multi_sheet:
            self.update_status("Multiple stations (multi-sheet) mode selected", 0)
            self.load_stations_list()
        elif is_multi_folder:
            self.update_status("Multiple stations (multi-folder) mode selected", 0)
            self.load_stations_list()
    
    def browse_input_folder(self):
        """Browse for input folder with multiple Excel files"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "Select Folder with Excel Files",
            ""
        )
        if folder_path:
            self.txtInputFolder.setText(folder_path)
            self.load_stations_list()
    
    def load_stations_list(self):
        """Load stations list based on input type"""
        self.lstStations.clear()
        
        if self.rbnMultiSheet.isChecked() and self.txtExcelPath.text():
            # Load sheet names as stations
            try:
                xl = pd.ExcelFile(self.txtExcelPath.text())
                sheet_names = xl.sheet_names
                
                for sheet_name in sheet_names:
                    station_name = sheet_name.replace('_', ' ').title()
                    self.lstStations.addItem(f"📄 {station_name}")
                
                self.update_status(f"Found {len(sheet_names)} stations (sheets)", 0)
                
            except Exception as e:
                self.lstStations.addItem(f"Error: {str(e)}")
                
        elif self.rbnMultiFolder.isChecked() and self.txtInputFolder.text():
            # Load Excel files as stations
            folder_path = self.txtInputFolder.text()
            
            if os.path.exists(folder_path):
                # Find Excel files
                excel_files = []
                for ext in ['*.xlsx', '*.xls', '*.xlsm']:
                    excel_files.extend(glob.glob(os.path.join(folder_path, ext)))
                
                for file_path in excel_files:
                    station_name = os.path.splitext(os.path.basename(file_path))[0]
                    station_name = station_name.replace('_', ' ').title()
                    self.lstStations.addItem(f"📁 {station_name}")
                
                self.update_status(f"Found {len(excel_files)} stations (files)", 0)
            else:
                self.lstStations.addItem("Folder does not exist")
    
    def browse_excel_file(self):
        """Browse for Excel file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Select Excel File", 
            "", 
            "Excel Files (*.xlsx *.xls *.xlsm);;All Files (*.*)"
        )
        if file_path:
            self.txtExcelPath.setText(file_path)
            self.load_excel_sheets(file_path)
            
            # If in multi-sheet mode, load stations list
            if self.rbnMultiSheet.isChecked():
                self.load_stations_list()
    
    def load_excel_sheets(self, file_path):
        """Load sheet names from Excel file"""
        if not file_path or not os.path.exists(file_path):
            return
        
        try:
            # Get sheet names
            xl = pd.ExcelFile(file_path)
            sheet_names = xl.sheet_names
            
            self.cmbSheet.clear()
            self.cmbSheet.addItems(sheet_names)
            
            if sheet_names:
                self.cmbSheet.setCurrentIndex(0)
                self.update_status(f"Loaded {len(sheet_names)} sheet(s)", 0)
        except Exception as e:
            QMessageBox.warning(self, "Warning", f"Could not read Excel file: {str(e)}")
    
    def preview_data(self):
        """Preview data from selected input"""
        try:
            if self.rbnSingleFile.isChecked():
                if not self.txtExcelPath.text():
                    QMessageBox.warning(self, "Warning", "Please select an Excel file first!")
                    return
                
                sheet_name = self.cmbSheet.currentText()
                if not sheet_name:
                    QMessageBox.warning(self, "Warning", "Please select a sheet name!")
                    return
                
                # Load first few rows for preview
                df = pd.read_excel(self.txtExcelPath.text(), sheet_name=sheet_name, nrows=10)
                
            elif self.rbnMultiSheet.isChecked():
                if not self.txtExcelPath.text():
                    QMessageBox.warning(self, "Warning", "Please select an Excel file first!")
                    return
                
                # Load first sheet for preview
                df = pd.read_excel(self.txtExcelPath.text(), sheet_name=0, nrows=10)
                
            elif self.rbnMultiFolder.isChecked():
                if not self.txtInputFolder.text():
                    QMessageBox.warning(self, "Warning", "Please select an input folder first!")
                    return
                
                # Find first Excel file
                folder_path = self.txtInputFolder.text()
                excel_files = glob.glob(os.path.join(folder_path, "*.xlsx"))
                if not excel_files:
                    excel_files = glob.glob(os.path.join(folder_path, "*.xls"))
                
                if not excel_files:
                    QMessageBox.warning(self, "Warning", "No Excel files found in the folder!")
                    return
                
                # Load first file for preview
                df = pd.read_excel(excel_files[0], sheet_name=0, nrows=10)
            
            else:
                QMessageBox.warning(self, "Warning", "Please select an input type first!")
                return
            
            # Update preview table
            self.update_preview_table(df)
            
            # Calculate and display estimated missing percentage
            if len(df) > 0:
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                if len(numeric_cols) > 0:
                    missing_pct = (df[numeric_cols].isna().sum().sum() / df[numeric_cols].size) * 100
                    self.lblMissingInfo.setText(f"Estimated missing data: {missing_pct:.1f}%")
                    self.lblPreviewInfo.setText(f"Preview: {df.shape[0]} rows × {df.shape[1]} columns | Missing: {missing_pct:.1f}%")
                else:
                    self.lblPreviewInfo.setText(f"Preview: {df.shape[0]} rows × {df.shape[1]} columns")
            else:
                self.lblPreviewInfo.setText("No data loaded")
            
        except Exception as e:
            QMessageBox.warning(self, "Warning", f"Could not preview data: {str(e)}")
    
    def update_preview_table(self, df):
        """Update the preview table with DataFrame data"""
        # Clear table
        self.preview_table.clear()
        self.preview_table.setRowCount(min(len(df), 10))
        
        # Determine number of columns to show (max 6)
        n_cols = min(len(df.columns), 6)
        self.preview_table.setColumnCount(n_cols)
        
        # Set headers
        headers = []
        for i in range(n_cols):
            col_name = str(df.columns[i])
            # Shorten long column names
            if len(col_name) > 15:
                col_name = col_name[:12] + "..."
            headers.append(col_name)
        
        self.preview_table.setHorizontalHeaderLabels(headers)
        
        # Populate table
        for i in range(min(len(df), 10)):
            for j in range(n_cols):
                value = df.iloc[i, j]
                if pd.isna(value):
                    item = QTableWidgetItem("NaN")
                    item.setBackground(QColor(255, 200, 200))
                else:
                    # Format numeric values
                    if isinstance(value, (int, float)):
                        if abs(value) < 0.001 or abs(value) > 1000:
                            item = QTableWidgetItem(f"{value:.2e}")
                        else:
                            item = QTableWidgetItem(f"{value:.2f}")
                    else:
                        item = QTableWidgetItem(str(value))
                self.preview_table.setItem(i, j, item)
    
    def process_data(self):
        """Start the gap filling process"""
        # Validate inputs based on input type
        if self.rbnSingleFile.isChecked():
            if not self.txtExcelPath.text():
                QMessageBox.warning(self, "Warning", "Please select an Excel file!")
                return
            if not self.cmbSheet.currentText():
                QMessageBox.warning(self, "Warning", "Please select a sheet name!")
                return
        
        elif self.rbnMultiSheet.isChecked():
            if not self.txtExcelPath.text():
                QMessageBox.warning(self, "Warning", "Please select an Excel file!")
                return
        
        elif self.rbnMultiFolder.isChecked():
            if not self.txtInputFolder.text():
                QMessageBox.warning(self, "Warning", "Please select an input folder!")
                return
        
        if not self.txtOutputPath.text():
            QMessageBox.warning(self, "Warning", "Please select an output folder!")
            return
        
        # Prepare parameters
        params = {
            'output_folder': self.txtOutputPath.text(),
            'data_type': self.cmbDataType.currentText(),
            'data_format': self.cmbDataFormat.currentText(),
            'start_year': self.spnStartYear.value(),
            'end_year': self.spnEndYear.value(),
            'method': 'Auto-select',  # Always auto-select
            'max_gap_length': self.spnMaxGap.value(),
            'use_neighbors': self.chkUseNeighbors.isChecked(),
            'seasonal_adjust': self.chkSeasonalAdjust.isChecked(),
            'satellite_data': self.chkSatelliteData.isChecked()
        }
        
        # Set input type specific parameters
        if self.rbnSingleFile.isChecked():
            params['input_type'] = 'single_station'
            params['excel_file'] = self.txtExcelPath.text()
            params['sheet_name'] = self.cmbSheet.currentText()
            
        elif self.rbnMultiSheet.isChecked():
            params['input_type'] = 'multi_sheet'
            params['excel_file'] = self.txtExcelPath.text()
            
        elif self.rbnMultiFolder.isChecked():
            params['input_type'] = 'multi_folder'
            params['input_folder'] = self.txtInputFolder.text()
        
        # Start processing thread
        self.processing_thread = ProcessingThread(params)
        self.processing_thread.progress_updated.connect(self.update_progress)
        self.processing_thread.step_updated.connect(self.update_step)
        self.processing_thread.results_ready.connect(self.on_processing_complete)
        self.processing_thread.error_occurred.connect(self.on_processing_error)
        
        # Update UI for processing
        self.btnProcess.setEnabled(False)
        self.btnProcess.setText("Processing...")
        self.progress_bar.setVisible(True)
        self.update_status("Processing started...", 0)
        
        # Start thread
        self.processing_thread.start()
        
        # Emit processing started signal
        self.processing_started.emit()
    
    def update_progress(self, value, message):
        """Update progress bar and status"""
        self.progress_bar.setValue(value)
        self.update_status(message, value)
        
        # Update time estimate based on progress
        if value > 0 and value < 100:
            if not hasattr(self, '_processing_start_time'):
                self._processing_start_time = datetime.now()
            
            elapsed_seconds = (datetime.now() - self._processing_start_time).seconds
            if value > 0:
                remaining_seconds = int((elapsed_seconds / value) * (100 - value))
                self.lbl_time_estimate.setText(f"Estimated: {remaining_seconds}s remaining")
    
    def update_step(self, step_index, step_description):
        """Update current step in progress tracking"""
        if 0 <= step_index < len(self.processing_steps):
            # Update all steps
            for i in range(self.progress_steps_widget.count()):
                item = self.progress_steps_widget.item(i)
                
                if i == step_index:
                    # Current step
                    item.setForeground(QColor(33, 150, 243))
                    item.setText(f"▶ {self.processing_steps[i]}")
                elif i < step_index:
                    # Completed steps
                    item.setForeground(QColor(76, 175, 80))
                    item.setText(f"✓ {self.processing_steps[i]}")
                else:
                    # Pending steps
                    item.setForeground(QColor(100, 100, 100))
                    item.setText(f"○ {self.processing_steps[i]}")
            
            self.current_step = step_index
    
    def on_processing_complete(self, results):
        """Handle successful processing completion"""
        self.processing_results = results
        
        # Update UI
        self.btnProcess.setEnabled(True)
        self.btnProcess.setText("▶ Start Processing")
        self.progress_bar.setVisible(False)
        self.btnExport.setEnabled(True)
        self.btnViewStats.setEnabled(True)
        
        # Update results tab with missing percentage information
        self.update_results_tab(results)
        
        # Update missing info label
        if 'gap_analysis' in results:
            missing_pct = results['gap_analysis'].get('missing_percentage', 0)
            method_used = results.get('selected_method', 'Auto-selected')
            
            self.lblMissingInfo.setText(
                f"Data Analysis Complete:\n"
                f"Missing Data: {missing_pct:.1f}% | Method Used: {method_used}"
            )
        
        # Show success message
        QMessageBox.information(self, "Success", "Gap filling completed successfully!")
        self.update_status("Processing complete", 100)
        
        # Switch to results tab
        self.tab_widget.setCurrentIndex(2)
        
        # Emit processing finished signal
        self.processing_finished.emit()
    
    def update_results_tab(self, results):
        """Update the results tab with processing outcomes"""
        try:
            # Clear existing content
            self.results_text.clear()
            self.missing_table.setRowCount(0)
            
            # Update results text
            if 'final_results' in results and 'gap_analysis' in results:
                final_results = results['final_results']
                gap_analysis = results['gap_analysis']
                params = results.get('processing_params', {})
                
                # Format summary with MISSING PERCENTAGE prominently displayed
                summary = f"""HYDROLOGICAL DATA GAP FILLING REPORT
{'=' * 60}

INPUT INFORMATION:
• Data Type: {params.get('data_type', 'N/A')}
• Data Format: {params.get('data_format', 'N/A')}
• Input Type: {params.get('input_type', 'N/A').replace('_', ' ').title()}
• Year Range: {params.get('start_year', 'N/A')} - {params.get('end_year', 'N/A')}

MISSING DATA ANALYSIS:
{'=' * 30}
• Original Missing Data: {gap_analysis.get('missing_percentage', 0):.1f}%
• Status: {gap_analysis.get('overall_status', 'Unknown')}
• Recommendation: {gap_analysis.get('overall_recommendation', 'Unknown')}

PROCESSING RESULTS:
{'=' * 30}
• Method Used: {results.get('selected_method', 'Auto-selected')}
• Missing After Filling: {final_results.get('missing_after_pct', 0):.2f}%
• Improvement: {final_results.get('improvement_pct', 0):.1f}%
• Data Quality: {final_results.get('data_quality', 0):.1f}%
• Mean Value: {final_results.get('mean_value', 0):.2f}
• Total Value: {final_results.get('total_value', 0):.2f}

{'=' * 60}
✅ PROCESSING COMPLETE: Gap filling successful!
"""
                self.results_text.setPlainText(summary)
            
            # Update missing data table
            if 'gap_analysis' in results:
                gap_analysis = results['gap_analysis']
                
                # Clear and set up missing table
                self.missing_table.setRowCount(0)
                
                # Add overall summary row
                self.missing_table.insertRow(0)
                self.missing_table.setItem(0, 0, QTableWidgetItem("OVERALL"))
                self.missing_table.setItem(0, 1, QTableWidgetItem(str(gap_analysis.get('total_values', 0))))
                self.missing_table.setItem(0, 2, QTableWidgetItem(str(gap_analysis.get('missing_values', 0))))
                
                missing_pct = gap_analysis.get('missing_percentage', 0)
                item_pct = QTableWidgetItem(f"{missing_pct:.1f}%")
                
                # Color code based on percentage
                if missing_pct > 50:
                    item_pct.setBackground(QColor(255, 200, 200))
                elif missing_pct > 20:
                    item_pct.setBackground(QColor(255, 255, 200))
                else:
                    item_pct.setBackground(QColor(200, 255, 200))
                
                self.missing_table.setItem(0, 3, item_pct)
                self.missing_table.setItem(0, 4, QTableWidgetItem(gap_analysis.get('overall_status', 'Unknown')))
                self.missing_table.setItem(0, 5, QTableWidgetItem(gap_analysis.get('overall_recommendation', 'Unknown')))
                
                # Add station-wise data if available
                if 'missing_by_station' in gap_analysis and gap_analysis['missing_by_station']:
                    row = 1
                    for station, station_data in gap_analysis['missing_by_station'].items():
                        self.missing_table.insertRow(row)
                        self.missing_table.setItem(row, 0, QTableWidgetItem(str(station)))
                        self.missing_table.setItem(row, 1, QTableWidgetItem("N/A"))  # Total values
                        self.missing_table.setItem(row, 2, QTableWidgetItem(str(station_data.get('missing_count', 0))))
                        
                        station_missing_pct = station_data.get('missing_percentage', 0)
                        item_station_pct = QTableWidgetItem(f"{station_missing_pct:.1f}%")
                        
                        # Color code
                        if station_missing_pct > 50:
                            item_station_pct.setBackground(QColor(255, 200, 200))
                        elif station_missing_pct > 20:
                            item_station_pct.setBackground(QColor(255, 255, 200))
                        else:
                            item_station_pct.setBackground(QColor(200, 255, 200))
                        
                        self.missing_table.setItem(row, 3, item_station_pct)
                        self.missing_table.setItem(row, 4, QTableWidgetItem(station_data.get('status', 'Unknown')))
                        self.missing_table.setItem(row, 5, QTableWidgetItem(station_data.get('recommendation', 'Unknown')))
                        row += 1
                
                # Add column-wise data if available
                elif 'missing_by_column' in gap_analysis and gap_analysis['missing_by_column']:
                    row = 1
                    for col, col_data in gap_analysis['missing_by_column'].items():
                        # Show only first few columns to avoid overcrowding
                        if row > 10:  # Limit to 10 columns
                            break
                        
                        self.missing_table.insertRow(row)
                        
                        # Shorten column name if too long
                        col_name = str(col)
                        if len(col_name) > 20:
                            col_name = col_name[:17] + "..."
                        self.missing_table.setItem(row, 0, QTableWidgetItem(col_name))
                        self.missing_table.setItem(row, 1, QTableWidgetItem("N/A"))
                        self.missing_table.setItem(row, 2, QTableWidgetItem(str(col_data.get('missing_count', 0))))
                        
                        col_missing_pct = col_data.get('missing_percentage', 0)
                        item_col_pct = QTableWidgetItem(f"{col_missing_pct:.1f}%")
                        
                        # Color code
                        if col_missing_pct > 50:
                            item_col_pct.setBackground(QColor(255, 200, 200))
                        elif col_missing_pct > 20:
                            item_col_pct.setBackground(QColor(255, 255, 200))
                        else:
                            item_col_pct.setBackground(QColor(200, 255, 200))
                        
                        self.missing_table.setItem(row, 3, item_col_pct)
                        self.missing_table.setItem(row, 4, QTableWidgetItem(col_data.get('status', 'Unknown')))
                        self.missing_table.setItem(row, 5, QTableWidgetItem("See overall recommendation"))
                        row += 1
            
        except Exception as e:
            self.results_text.setPlainText(f"Error updating results: {str(e)}")
    
    def on_processing_error(self, error_message):
        """Handle processing errors"""
        self.btnProcess.setEnabled(True)
        self.btnProcess.setText("▶ Start Processing")
        self.progress_bar.setVisible(False)
        self.lbl_time_estimate.setText("")
        
        QMessageBox.critical(self, "Error", f"Processing failed:\n{error_message}")
        self.update_status("Processing failed", 0)
    
    def export_results(self):
        """Export results to files"""
        if not self.processing_results:
            QMessageBox.warning(self, "Warning", "No results to export! Please process data first.")
            return
        
        # Get export options
        export_formats = []
        if self.chkExportCSV.isChecked():
            export_formats.append('csv')
        if self.chkExportExcel.isChecked():
            export_formats.append('excel')
        if self.chkExportCMhyd.isChecked():
            export_formats.append('cmhyd')
        if self.chkExportSWAT.isChecked():
            export_formats.append('swat')
        
        if not export_formats:
            QMessageBox.warning(self, "Warning", "Please select at least one export format!")
            return
        
        # Show export dialog
        export_path = QFileDialog.getExistingDirectory(self, "Select Export Location")
        if not export_path:
            return
        
        try:
            # Simple export implementation
            filled_data = self.processing_results.get('filled_data')
            
            for fmt in export_formats:
                if fmt == 'csv':
                    csv_path = os.path.join(export_path, "gap_filled_data.csv")
                    filled_data.to_csv(csv_path, index=False)
                    
                elif fmt == 'excel':
                    excel_path = os.path.join(export_path, "gap_filled_data.xlsx")
                    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                        filled_data.to_excel(writer, sheet_name='Filled_Data', index=False)
                        
                        # Add summary sheet
                        if 'final_results' in self.processing_results:
                            summary_df = pd.DataFrame([self.processing_results['final_results']])
                            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            QMessageBox.information(self, "Success", f"Files exported to:\n{export_path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Export failed:\n{str(e)}")
    
    def view_detailed_statistics(self):
        """Open detailed statistics viewer"""
        if not self.processing_results:
            QMessageBox.warning(self, "Warning", "No results to display!")
            return
        
        # Create a simple statistics dialog
        stats_dialog = QDialog(self)
        stats_dialog.setWindowTitle("Detailed Statistics")
        stats_dialog.resize(600, 400)
        
        layout = QVBoxLayout()
        
        # Add text browser for statistics
        text_browser = QTextBrowser()
        
        # Format statistics for display
        stats_text = "DETAILED STATISTICS\n"
        stats_text += "=" * 50 + "\n\n"
        
        if 'final_results' in self.processing_results:
            final_results = self.processing_results['final_results']
            for key, value in final_results.items():
                if isinstance(value, float):
                    stats_text += f"{key}: {value:.4f}\n"
                else:
                    stats_text += f"{key}: {value}\n"
        
        stats_text += "\n" + "=" * 50 + "\n"
        
        if 'gap_analysis' in self.processing_results:
            gap_analysis = self.processing_results['gap_analysis']
            stats_text += "\nGAP ANALYSIS:\n"
            stats_text += f"Total Values: {gap_analysis.get('total_values', 0)}\n"
            stats_text += f"Missing Values: {gap_analysis.get('missing_values', 0)}\n"
            stats_text += f"Missing Percentage: {gap_analysis.get('missing_percentage', 0):.1f}%\n"
            
            if 'max_gap_length' in gap_analysis:
                stats_text += f"Maximum Gap Length: {gap_analysis['max_gap_length']}\n"
                stats_text += f"Average Gap Length: {gap_analysis.get('avg_gap_length', 0):.1f}\n"
        
        text_browser.setPlainText(stats_text)
        layout.addWidget(text_browser)
        
        # Add close button
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(stats_dialog.close)
        layout.addWidget(btn_close)
        
        stats_dialog.setLayout(layout)
        stats_dialog.exec_()
    
    def clear_all(self):
        """Clear all inputs and results"""
        reply = QMessageBox.question(
            self, 
            "Confirm Clear",
            "Are you sure you want to clear all inputs and results?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Clear inputs
            self.txtExcelPath.clear()
            self.txtOutputPath.clear()
            self.txtInputFolder.clear()
            self.cmbSheet.clear()
            self.cmbDataType.setCurrentIndex(0)
            self.cmbDataFormat.setCurrentIndex(0)
            
            # Clear results
            self.processing_results = None
            self.results_text.clear()
            self.missing_table.setRowCount(0)
            self.monthly_stats_table.setRowCount(0)
            self.yearly_stats_table.setRowCount(0)
            self.station_stats_table.setRowCount(0)
            
            # Reset progress
            self.progress_bar.setValue(0)
            self.progress_bar.setVisible(False)
            self.btnExport.setEnabled(False)
            self.btnViewStats.setEnabled(False)
            self.lbl_time_estimate.setText("")
            
            # Reset progress steps
            for i in range(self.progress_steps_widget.count()):
                item = self.progress_steps_widget.item(i)
                item.setForeground(QColor(100, 100, 100))
                item.setText(f"○ {self.processing_steps[i]}")
            
            self.update_status("Ready to process data", 0)
            
            # Reset preview
            self.preview_table.setRowCount(0)
            self.lblPreviewInfo.setText("No data loaded")
            self.lblMissingInfo.setText("Missing percentage will be calculated after data loading")
            
            # Reset stations list
            self.lstStations.clear()
    
    def update_status(self, message, progress=None):
        """Update status label"""
        self.status_label.setText(message)
        
        # Optional: Update color based on progress/status
        if progress is not None:
            if progress == 0:
                self.status_label.setStyleSheet("""
                    QLabel#statusLabel {
                        color: #4a5568;
                        background-color: #f7fafc;
                        border: 1px solid #e2e8f0;
                    }
                """)
            elif progress < 100:
                self.status_label.setStyleSheet("""
                    QLabel#statusLabel {
                        color: #d69e2e;
                        background-color: #fffaf0;
                        border: 1px solid #fed7d7;
                    }
                """)
            else:
                self.status_label.setStyleSheet("""
                    QLabel#statusLabel {
                        color: #38a169;
                        background-color: #f0fff4;
                        border: 1px solid #c6f6d5;
                    }
                """)
    
    def on_processing_started(self):
        """Handle processing started signal"""
        self._processing_start_time = datetime.now()
        self.lbl_time_estimate.setText("Starting...")
    
    def on_processing_finished(self):
        """Handle processing finished signal"""
        self.lbl_time_estimate.setText("Completed")
        if hasattr(self, '_processing_start_time'):
            delattr(self, '_processing_start_time')


# ============================================================================
# QGIS PLUGIN WRAPPER CLASS
# ============================================================================

class HydrologicalGapFillerPlugin:
    """QGIS Plugin wrapper class"""
    
    def __init__(self, iface):
        self.iface = iface
        self.dialog = None
    
    def initGui(self):
        """Initialize GUI for QGIS"""
        # Create action
        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        
        # Create icon if it doesn't exist
        if not os.path.exists(icon_path):
            try:
                pixmap = QPixmap(32, 32)
                pixmap.fill(Qt.transparent)
                
                painter = QPainter(pixmap)
                painter.setRenderHint(QPainter.Antialiasing)
                
                # Draw 3D water drop
                painter.setBrush(QBrush(QColor(33, 150, 243)))  # Blue color
                painter.setPen(Qt.NoPen)
                
                # Main drop body with 3D effect
                painter.drawEllipse(4, 4, 24, 24)
                
                # Add highlight for 3D effect
                painter.setBrush(QBrush(QColor(100, 200, 255)))
                painter.drawEllipse(6, 6, 16, 16)
                
                # Add HDF text with shadow for 3D effect
                painter.setPen(QColor(20, 80, 150))  # Shadow
                painter.setFont(QFont("Arial", 10, QFont.Bold))
                painter.drawText(QRect(11, 11, 32, 32), Qt.AlignCenter, "HDF")
                
                painter.setPen(QColor(255, 255, 255))  # Main text
                painter.drawText(QRect(10, 10, 32, 32), Qt.AlignCenter, "HDF")
                painter.end()
                
                pixmap.save(icon_path)
            except Exception as e:
                print(f"Error creating icon: {e}")
                # Create a simple icon as fallback
                pixmap = QPixmap(32, 32)
                pixmap.fill(QColor(33, 150, 243))
                painter = QPainter(pixmap)
                painter.setPen(QColor(255, 255, 255))
                painter.setFont(QFont("Arial", 14, QFont.Bold))
                painter.drawText(pixmap.rect(), Qt.AlignCenter, "H")
                painter.end()
                pixmap.save(icon_path)
        
        self.action = QAction(
            QIcon(icon_path),
            "Hydrological Gap Filler",
            self.iface.mainWindow()
        )
        self.action.setObjectName("HydrologicalGapFiller")
        self.action.setWhatsThis("Fill gaps in hydrological and meteorological time series data")
        self.action.setStatusTip("Open Hydrological Gap Filler plugin")
        self.action.triggered.connect(self.run)
        
        # Add to menu and toolbar
        self.iface.addPluginToMenu("&Hydrology", self.action)
        self.iface.addToolBarIcon(self.action)
    
    def unload(self):
        """Unload plugin from QGIS"""
        self.iface.removePluginMenu("&Hydrology", self.action)
        self.iface.removeToolBarIcon(self.action)
        
        if self.dialog:
            self.dialog.close()
    
    def run(self):
        """Run the plugin"""
        if not self.dialog:
            self.dialog = HydrologicalGapFillerDialog(self.iface.mainWindow())
        
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()