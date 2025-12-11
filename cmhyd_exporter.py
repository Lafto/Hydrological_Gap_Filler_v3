import pandas as pd
import numpy as np
import os
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class CMhydExporter:
    """Exports data in multiple formats including CMhyd and SWAT"""
    
    def __init__(self):
        self.cmhyd_templates = {
            'precipitation': self._format_precipitation,
            'flow': self._format_flow,
            'water_quality': self._format_water_quality
        }
    
    def export_all(self, output_data, output_folder, export_formats):
        """
        Export all data in requested formats
        
        Args:
            output_data: Dictionary containing all output data
            output_folder: Output directory
            export_formats: List of formats to export
        
        Returns:
            List of created file paths
        """
        created_files = []
        
        # Create output directory
        os.makedirs(output_folder, exist_ok=True)
        
        # Export based on requested formats
        if 'csv' in export_formats:
            csv_files = self.export_csv(output_data, output_folder)
            created_files.extend(csv_files)
        
        if 'excel' in export_formats:
            excel_files = self.export_excel(output_data, output_folder)
            created_files.extend(excel_files)
        
        if 'cmhyd' in export_formats:
            cmhyd_files = self.export_cmhyd(output_data, output_folder)
            created_files.extend(cmhyd_files)
        
        if 'swat' in export_formats:
            swat_files = self.export_swat_format(output_data, output_folder)
            created_files.extend(swat_files)
        
        # Export metadata
        metadata_file = self.export_metadata(output_data, output_folder)
        created_files.append(metadata_file)
        
        # Export statistics report
        if 'monthly_stats' in output_data and 'summary_stats' in output_data:
            stats_file = os.path.join(output_folder, "statistics_report.txt")
            self._create_statistics_report(
                output_data['monthly_stats'],
                output_data['annual_stats'],
                output_data['summary_stats'],
                stats_file
            )
            created_files.append(stats_file)
        
        # Export gap analysis report
        if 'gap_analysis' in output_data:
            gap_file = os.path.join(output_folder, "gap_analysis_report.txt")
            self._create_gap_analysis_report(output_data['gap_analysis'], gap_file)
            created_files.append(gap_file)
        
        return created_files
    
    def export_swat_format(self, output_data, output_folder):
        """
        Export data in SWAT input format
        
        Args:
            output_data: Dictionary containing output data
            output_folder: Output directory
        
        Returns:
            List of created file paths
        """
        swat_files = []
        
        if 'df_filled' not in output_data:
            return swat_files
        
        try:
            df_filled = output_data['df_filled'].copy()
            
            # Format 1: Daily data for each station (SWAT standard format)
            # Create pivot: Date as index, Stations as columns
            swat_daily = df_filled.pivot_table(
                index='date',
                columns='station_id',
                values='value'
            ).reset_index()
            
            # Rename and format
            swat_daily = swat_daily.rename(columns={'date': 'Date'})
            swat_daily['Date'] = swat_daily['Date'].dt.strftime('%Y-%m-%d')
            
            # Save daily SWAT format
            daily_path = os.path.join(output_folder, "swat_daily_input.csv")
            swat_daily.to_csv(daily_path, index=False)
            swat_files.append(daily_path)
            
            # Format 2: Monthly summarized data (alternative SWAT format)
            df_filled['year'] = df_filled['date'].dt.year
            df_filled['month'] = df_filled['date'].dt.month
            
            # Calculate monthly totals
            monthly_totals = df_filled.groupby(['station_id', 'year', 'month']).agg({
                'value': 'sum'
            }).reset_index()
            
            # Pivot to wide format
            swat_monthly = monthly_totals.pivot_table(
                index=['year', 'month'],
                columns='station_id',
                values='value'
            ).reset_index()
            
            # Add month name
            month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                          'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            swat_monthly['Month'] = swat_monthly['month'].apply(lambda x: month_names[x-1])
            
            # Reorder columns
            cols = ['year', 'Month'] + [col for col in swat_monthly.columns if col not in ['year', 'month', 'Month']]
            swat_monthly = swat_monthly[cols]
            
            # Save monthly SWAT format
            monthly_path = os.path.join(output_folder, "swat_monthly_totals.csv")
            swat_monthly.to_csv(monthly_path, index=False)
            swat_files.append(monthly_path)
            
            # Create SWAT metadata
            swat_metadata = {
                'format': 'SWAT Input Data',
                'generated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'files': {
                    'daily_data': os.path.basename(daily_path),
                    'monthly_totals': os.path.basename(monthly_path)
                },
                'stations': list(df_filled['station_id'].unique()),
                'data_period': {
                    'start': df_filled['date'].min().strftime('%Y-%m-%d'),
                    'end': df_filled['date'].max().strftime('%Y-%m-%d')
                },
                'units': self._get_units(output_data.get('processing_params', {}).get('data_type', 'precipitation'))
            }
            
            metadata_path = os.path.join(output_folder, "swat_metadata.json")
            with open(metadata_path, 'w') as f:
                json.dump(swat_metadata, f, indent=2)
            
            swat_files.append(metadata_path)
            
            # Create SWAT file header description
            header_file = os.path.join(output_folder, "swat_format_description.txt")
            with open(header_file, 'w') as f:
                f.write(self._get_swat_format_description())
            
            swat_files.append(header_file)
            
            return swat_files
            
        except Exception as e:
            print(f"Warning: Could not create SWAT format: {str(e)}")
            return []
    
    def _get_units(self, data_type):
        """Get units based on data type"""
        units = {
            'precipitation': 'mm',
            'flow': 'm3/s',
            'water_quality': 'mg/L',
            'temperature': '°C',
            'other': 'units'
        }
        return units.get(data_type.lower(), 'units')
    
    def _get_swat_format_description(self):
        """Get description of SWAT file formats"""
        return """SWAT INPUT FILE FORMATS
================================

1. swat_daily_input.csv
   - Format: Date, Station1, Station2, ...
   - Date format: YYYY-MM-DD
   - Units: mm/day for precipitation, m³/s for flow
   - Usage: Direct input for SWAT weather generator

2. swat_monthly_totals.csv
   - Format: Year, Month, Station1, Station2, ...
   - Month: Three-letter abbreviation (Jan, Feb, ...)
   - Units: Monthly totals (mm/month)
   - Usage: Monthly statistics and analysis

3. SWAT File Preparation:
   a) Copy data to SWAT weather input files
   b) Ensure proper station naming in SWAT
   c) Verify date ranges match simulation period
   d) Check units consistency

Note: These files are compatible with SWAT2012 and later versions.
"""
    
    def export_csv(self, output_data, output_folder):
        """Export data to CSV format"""
        csv_files = []
        
        # Export filled data
        if 'df_filled' in output_data:
            filled_file = os.path.join(output_folder, "filled_data.csv")
            output_data['df_filled'].to_csv(filled_file, index=False)
            csv_files.append(filled_file)
        
        # Export monthly statistics
        if 'monthly_stats' in output_data:
            monthly_file = os.path.join(output_folder, "monthly_statistics.csv")
            output_data['monthly_stats'].to_csv(monthly_file, index=False)
            csv_files.append(monthly_file)
        
        # Export annual statistics
        if 'annual_stats' in output_data:
            annual_file = os.path.join(output_folder, "annual_statistics.csv")
            output_data['annual_stats'].to_csv(annual_file, index=False)
            csv_files.append(annual_file)
        
        # Export missing statistics
        if 'missing_stats' in output_data:
            # Create DataFrame from station missing data
            station_missing = output_data['missing_stats'].get('station_missing', {})
            if station_missing:
                missing_list = []
                for station, stats in station_missing.items():
                    missing_list.append({
                        'station_id': station,
                        'missing_percentage': stats.get('missing_percentage', 0),
                        'total_missing_days': stats.get('total_missing', 0),
                        'total_days': stats.get('total_days', 0),
                        'max_gap_length': stats.get('max_gap_length', 0),
                        'gap_count': stats.get('gap_count', 0)
                    })
                
                missing_df = pd.DataFrame(missing_list)
                missing_file = os.path.join(output_folder, "missing_data_summary.csv")
                missing_df.to_csv(missing_file, index=False)
                csv_files.append(missing_file)
        
        # Export gap analysis
        if 'gap_analysis' in output_data:
            gap_df = pd.DataFrame([output_data['gap_analysis']])
            gap_file = os.path.join(output_folder, "gap_analysis.csv")
            gap_df.to_csv(gap_file, index=False)
            csv_files.append(gap_file)
        
        return csv_files
    
    def _create_gap_analysis_report(self, gap_info, output_path):
        """Create gap analysis report"""
        report_lines = [
            "GAP ANALYSIS REPORT",
            "=" * 60,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ""
        ]
        
        if gap_info:
            report_lines.extend([
                "OVERALL STATISTICS:",
                f"Total days in period: {gap_info.get('total_days', 0)}",
                f"Missing days: {gap_info.get('total_missing_days', 0)}",
                f"Missing percentage: {gap_info.get('missing_percentage', 0):.1f}%",
                f"Number of gaps: {gap_info.get('gap_count', 0)}",
                f"Maximum gap length: {gap_info.get('max_gap_length', 0)} days",
                ""
            ])
            
            # Monthly gaps
            monthly_gaps = gap_info.get('monthly_gaps', {})
            if monthly_gaps:
                report_lines.append("MONTHLY GAP DISTRIBUTION:")
                for month_key, count in sorted(monthly_gaps.items()):
                    report_lines.append(f"  {month_key}: {count} missing days")
                report_lines.append("")
            
            # Yearly gaps
            yearly_gaps = gap_info.get('yearly_gaps', {})
            if yearly_gaps:
                report_lines.append("YEARLY GAP DISTRIBUTION:")
                for year, count in sorted(yearly_gaps.items()):
                    report_lines.append(f"  {year}: {count} missing days")
        
        # Write to file
        with open(output_path, 'w') as f:
            f.write('\n'.join(report_lines))