import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import warnings
warnings.filterwarnings('ignore')

class DataTransposer:
    """Enhanced data transposer with multiple format support"""
    
    def __init__(self):
        self.month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                           'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        self.month_days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    
    def load_hydrological_data(self, excel_path, sheet_name=None, data_format='auto', 
                               data_type='Precipitation', year_range=None, 
                               station_ids=None, single_station=False):
        """
        Load hydrological data from Excel with auto-detection
        
        Args:
            excel_path: Path to Excel file
            sheet_name: Sheet to read (None = first sheet)
            data_format: 'auto', 'days_vertical', 'months_vertical', 'time_series'
            data_type: 'Precipitation', 'Flow', 'WaterQuality', 'Temperature'
            year_range: Tuple (start_year, end_year)
            station_ids: List of station IDs
            single_station: True for single station data
        
        Returns:
            DataFrame in standardized format
        """
        try:
            # Read Excel file
            if sheet_name:
                df_raw = pd.read_excel(excel_path, sheet_name=sheet_name, header=None)
            else:
                xl = pd.ExcelFile(excel_path)
                df_raw = xl.parse(xl.sheet_names[0], header=None)
            
            # Auto-detect format if needed
            if data_format == 'auto':
                data_format = self._detect_data_format(df_raw)
                print(f"📊 Auto-detected format: {data_format}")
            
            # Process based on format
            if data_format == 'days_vertical':
                return self._process_days_vertical(df_raw, data_type, year_range, station_ids, single_station)
            elif data_format == 'months_vertical':
                return self._process_months_vertical(df_raw, data_type, year_range, station_ids, single_station)
            elif data_format == 'time_series':
                return self._process_time_series(df_raw, data_type, station_ids, single_station)
            else:
                raise ValueError(f"Unsupported format: {data_format}")
                
        except Exception as e:
            raise Exception(f"Error loading data: {str(e)}")
    
    def _detect_data_format(self, df):
        """Auto-detect data format"""
        # Check if first column contains day numbers (1-31)
        first_col = df.iloc[:, 0].dropna()
        if len(first_col) > 0:
            # Check if values are between 1-31 (days)
            if all(first_col.astype(str).str.strip().str.match(r'^\d{1,2}$')):
                try:
                    days = first_col.astype(int)
                    if all((days >= 1) & (days <= 31)):
                        # Check if headers contain month names
                        second_row = df.iloc[0, 1:].dropna()
                        if any(any(month in str(cell).lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                                            'jul', 'aug', 'sep', 'oct', 'nov', 'dec']) 
                               for cell in second_row):
                            return 'days_vertical'
                except:
                    pass
        
        # Check if first column contains month names
        first_col_str = first_col.astype(str).str.lower().str.strip()
        month_patterns = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                         'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
        if any(any(pattern in cell for pattern in month_patterns) for cell in first_col_str):
            return 'months_vertical'
        
        # Check if first row contains dates
        try:
            pd.to_datetime(df.iloc[0, 1:].dropna(), errors='raise')
            return 'time_series'
        except:
            pass
        
        # Default to days_vertical
        return 'days_vertical'
    
    def _process_days_vertical(self, df, data_type, year_range, station_ids, single_station):
        """Process days vertical format (days in rows, months in columns)"""
        all_data = []
        
        # Get headers (assuming row 0 has month names)
        headers = df.iloc[0, :].fillna('').astype(str).tolist()
        
        # Process each year if provided
        if year_range:
            start_year, end_year = year_range
            years = range(start_year, end_year + 1)
        else:
            # Default to current year
            years = [datetime.now().year]
        
        for year in years:
            # Process each row (starting from row 1, assuming row 0 is header)
            for row_idx in range(1, len(df)):
                day_value = df.iat[row_idx, 0]
                
                # Skip if not a day number
                if pd.isna(day_value):
                    continue
                
                try:
                    day = int(float(day_value))
                except:
                    continue
                
                # Process each month column
                for col_idx in range(1, len(headers)):
                    month_header = headers[col_idx]
                    month_num = self._month_name_to_number(month_header)
                    
                    if month_num is None:
                        continue
                    
                    # Check if day is valid for this month
                    days_in_month = self._get_days_in_month(year, month_num)
                    if day > days_in_month:
                        continue
                    
                    value = df.iat[row_idx, col_idx]
                    
                    # Skip NaN values
                    if pd.isna(value):
                        continue
                    
                    try:
                        date = datetime(year, month_num, day)
                        
                        # Determine station ID
                        if single_station and station_ids:
                            station_id = station_ids[0]
                        elif station_ids and row_idx - 1 < len(station_ids):
                            station_id = station_ids[row_idx - 1]
                        else:
                            station_id = f"Station_{row_idx:03d}"
                        
                        all_data.append({
                            'station_id': station_id,
                            'date': date,
                            'value': float(value),
                            'year': year,
                            'month': month_num,
                            'day': day,
                            'month_name': self.month_names[month_num - 1],
                            'data_type': data_type,
                            'original_row': row_idx,
                            'original_col': col_idx
                        })
                    except:
                        continue
        
        return pd.DataFrame(all_data)
    
    def _process_months_vertical(self, df, data_type, year_range, station_ids, single_station):
        """Process months vertical format (months in rows, days in columns)"""
        all_data = []
        
        # Get years from headers or parameters
        if year_range:
            start_year, end_year = year_range
            years = range(start_year, end_year + 1)
        else:
            # Try to extract years from column headers
            years = self._extract_years_from_headers(df.iloc[0, 1:])
            if not years:
                years = [datetime.now().year]
        
        for year in years:
            # Process each row (months)
            for row_idx in range(len(df)):
                month_cell = df.iat[row_idx, 0]
                if pd.isna(month_cell):
                    continue
                
                month_num = self._month_name_to_number(str(month_cell))
                if month_num is None:
                    continue
                
                days_in_month = self._get_days_in_month(year, month_num)
                
                # Process each day column
                for day in range(1, days_in_month + 1):
                    if day >= len(df.columns):
                        break
                    
                    value = df.iat[row_idx, day]
                    if pd.isna(value):
                        continue
                    
                    try:
                        date = datetime(year, month_num, day)
                        
                        # Determine station ID
                        if single_station and station_ids:
                            station_id = station_ids[0]
                        elif station_ids and row_idx < len(station_ids):
                            station_id = station_ids[row_idx]
                        else:
                            station_id = f"Station_{year}_{month_num:02d}"
                        
                        all_data.append({
                            'station_id': station_id,
                            'date': date,
                            'value': float(value),
                            'year': year,
                            'month': month_num,
                            'day': day,
                            'month_name': self.month_names[month_num - 1],
                            'data_type': data_type
                        })
                    except:
                        continue
        
        return pd.DataFrame(all_data)
    
    def _process_time_series(self, df, data_type, station_ids, single_station):
        """Process time series format (dates in columns, stations in rows)"""
        all_data = []
        
        # First row contains dates
        dates = []
        for col_idx in range(1, len(df.columns)):
            date_str = df.iat[0, col_idx]
            try:
                date = pd.to_datetime(date_str)
                dates.append(date)
            except:
                dates.append(None)
        
        # Process each station row
        for row_idx in range(1, len(df)):
            # Get station ID
            if single_station and station_ids:
                station_id = station_ids[0]
            elif station_ids and row_idx - 1 < len(station_ids):
                station_id = station_ids[row_idx - 1]
            else:
                station_id = f"Station_{row_idx:03d}"
            
            # Process each date column
            for col_idx, date in enumerate(dates, 1):
                if date is None:
                    continue
                
                value = df.iat[row_idx, col_idx]
                if pd.isna(value):
                    continue
                
                try:
                    all_data.append({
                        'station_id': station_id,
                        'date': date,
                        'value': float(value),
                        'year': date.year,
                        'month': date.month,
                        'day': date.day,
                        'month_name': self.month_names[date.month - 1],
                        'data_type': data_type
                    })
                except:
                    continue
        
        return pd.DataFrame(all_data)
    
    def _month_name_to_number(self, month_input):
        """Convert month name or number to month number (1-12)"""
        if pd.isna(month_input):
            return None
        
        month_str = str(month_input).strip().lower()
        
        # Check for month numbers
        try:
            month_num = int(float(month_str))
            if 1 <= month_num <= 12:
                return month_num
        except:
            pass
        
        # Check for month names
        month_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
            'january': 1, 'february': 2, 'march': 3, 'april': 4,
            'june': 6, 'july': 7, 'august': 8, 'september': 9,
            'october': 10, 'november': 11, 'december': 12
        }
        
        for key, value in month_map.items():
            if key in month_str:
                return value
        
        return None
    
    def _get_days_in_month(self, year, month):
        """Get days in month considering leap years"""
        if month == 2:
            if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0):
                return 29
            else:
                return 28
        elif month in [4, 6, 9, 11]:
            return 30
        else:
            return 31
    
    def _extract_years_from_headers(self, headers):
        """Extract years from column headers"""
        years = set()
        for header in headers:
            if pd.isna(header):
                continue
            
            # Try to find year in string
            import re
            matches = re.findall(r'\b(19\d{2}|20\d{2})\b', str(header))
            if matches:
                years.add(int(matches[0]))
        
        return sorted(years) if years else []
    
    def analyze_data_gaps(self, df):
        """
        Comprehensive gap analysis
        
        Returns:
            Dictionary with detailed gap statistics
        """
        if df.empty:
            return {}
        
        gap_info = {
            'summary': {},
            'by_station': {},
            'by_year': {},
            'by_month': {},
            'gap_lengths': [],
            'recommendations': []
        }
        
        # Overall statistics
        total_days = len(df)
        missing_count = df['value'].isna().sum()
        missing_pct = (missing_count / total_days * 100) if total_days > 0 else 0
        
        gap_info['summary'] = {
            'total_days': total_days,
            'missing_count': int(missing_count),
            'missing_percentage': round(missing_pct, 2),
            'stations_count': df['station_id'].nunique(),
            'date_range': {
                'start': df['date'].min().strftime('%Y-%m-%d'),
                'end': df['date'].max().strftime('%Y-%m-%d')
            }
        }
        
        # Analyze by station
        for station in df['station_id'].unique():
            station_data = df[df['station_id'] == station].copy()
            station_data = station_data.sort_values('date')
            
            # Create complete date range
            start_date = station_data['date'].min()
            end_date = station_data['date'].max()
            full_range = pd.date_range(start=start_date, end=end_date, freq='D')
            
            # Find missing dates
            existing_dates = set(station_data['date'])
            missing_dates = [d for d in full_range if d not in existing_dates]
            
            # Group consecutive missing dates
            gaps = []
            if missing_dates:
                current_gap = [missing_dates[0]]
                for date in missing_dates[1:]:
                    if (date - current_gap[-1]).days == 1:
                        current_gap.append(date)
                    else:
                        gaps.append(current_gap)
                        current_gap = [date]
                if current_gap:
                    gaps.append(current_gap)
            
            gap_lengths = [len(gap) for gap in gaps]
            
            gap_info['by_station'][station] = {
                'total_days': len(full_range),
                'missing_days': len(missing_dates),
                'missing_percentage': round((len(missing_dates) / len(full_range)) * 100, 2),
                'gap_count': len(gaps),
                'max_gap_length': max(gap_lengths) if gap_lengths else 0,
                'avg_gap_length': round(np.mean(gap_lengths), 2) if gap_lengths else 0,
                'gap_lengths': gap_lengths
            }
        
        # Analyze by year
        df['year'] = df['date'].dt.year
        for year in df['year'].unique():
            year_data = df[df['year'] == year]
            year_missing = year_data['value'].isna().sum()
            year_total = len(year_data)
            
            gap_info['by_year'][str(year)] = {
                'total': year_total,
                'missing': int(year_missing),
                'percentage': round((year_missing / year_total) * 100, 2) if year_total > 0 else 0
            }
        
        # Analyze by month
        df['month'] = df['date'].dt.month
        for month in range(1, 13):
            month_data = df[df['month'] == month]
            if len(month_data) > 0:
                month_missing = month_data['value'].isna().sum()
                month_total = len(month_data)
                
                gap_info['by_month'][self.month_names[month-1]] = {
                    'total': month_total,
                    'missing': int(month_missing),
                    'percentage': round((month_missing / month_total) * 100, 2) if month_total > 0 else 0
                }
        
        # Generate recommendations
        recommendations = []
        
        if missing_pct < 5:
            recommendations.append("Low missing data (<5%). Simple interpolation methods recommended.")
        elif missing_pct < 20:
            recommendations.append("Moderate missing data (5-20%). Consider advanced interpolation methods.")
        elif missing_pct < 40:
            recommendations.append("High missing data (20-40%). Machine learning methods recommended.")
        else:
            recommendations.append("Very high missing data (>40%). Consider data collection or expert consultation.")
        
        # Check for seasonal patterns
        monthly_missing = gap_info['by_month']
        if monthly_missing:
            max_month = max(monthly_missing.items(), key=lambda x: x[1]['percentage'])
            min_month = min(monthly_missing.items(), key=lambda x: x[1]['percentage'])
            
            if max_month[1]['percentage'] > 30:
                recommendations.append(f"High missing data in {max_month[0]}. Consider seasonal adjustment.")
        
        gap_info['recommendations'] = recommendations
        
        return gap_info
    
    def prepare_swat_format(self, df_filled, output_folder):
        """
        Prepare SWAT-ready format
        
        Returns:
            Dictionary with SWAT file paths
        """
        swat_files = {}
        
        try:
            # SWAT Daily format
            swat_daily = df_filled.pivot_table(
                index='date',
                columns='station_id',
                values='value'
            ).reset_index()
            
            # Format date as YYYY-MM-DD
            swat_daily['date'] = swat_daily['date'].dt.strftime('%Y-%m-%d')
            swat_daily = swat_daily.rename(columns={'date': 'Date'})
            
            daily_path = os.path.join(output_folder, 'swat_daily_input.csv')
            swat_daily.to_csv(daily_path, index=False)
            swat_files['daily'] = daily_path
            
            # SWAT Monthly format
            df_filled['year'] = df_filled['date'].dt.year
            df_filled['month'] = df_filled['date'].dt.month
            
            monthly_stats = df_filled.groupby(['station_id', 'year', 'month']).agg({
                'value': ['sum', 'mean', 'max', 'min', 'std']
            }).round(3)
            
            monthly_stats.columns = ['total', 'average', 'maximum', 'minimum', 'std_dev']
            monthly_stats = monthly_stats.reset_index()
            
            # Add month name
            monthly_stats['month_name'] = monthly_stats['month'].apply(
                lambda x: self.month_names[x-1]
            )
            
            monthly_path = os.path.join(output_folder, 'swat_monthly_statistics.csv')
            monthly_stats.to_csv(monthly_path, index=False)
            swat_files['monthly'] = monthly_path
            
            # SWAT metadata
            metadata = {
                'format': 'SWAT Input Format',
                'generated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'data_type': df_filled['data_type'].iloc[0] if 'data_type' in df_filled.columns else 'Unknown',
                'stations': list(df_filled['station_id'].unique()),
                'period': {
                    'start': df_filled['date'].min().strftime('%Y-%m-%d'),
                    'end': df_filled['date'].max().strftime('%Y-%m-%d')
                },
                'files': {
                    'daily': 'swat_daily_input.csv',
                    'monthly': 'swat_monthly_statistics.csv'
                }
            }
            
            import json
            metadata_path = os.path.join(output_folder, 'swat_metadata.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            swat_files['metadata'] = metadata_path
            
            return swat_files
            
        except Exception as e:
            raise Exception(f"Error preparing SWAT format: {str(e)}")