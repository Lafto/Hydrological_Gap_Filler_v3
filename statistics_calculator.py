import pandas as pd
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

class StatisticsCalculator:
    """Calculates comprehensive statistics for hydrological data"""
    
    def __init__(self):
        self.month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                           'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    def calculate_comprehensive_statistics(self, df_filled):
        """
        Calculate comprehensive statistics
        
        Args:
            df_filled: DataFrame with filled data
        
        Returns:
            Tuple of (monthly_stats, annual_stats, summary_stats)
        """
        # Monthly statistics
        monthly_stats = self._calculate_monthly_statistics(df_filled)
        
        # Annual statistics
        annual_stats = self._calculate_annual_statistics(df_filled)
        
        # Summary statistics
        summary_stats = self._calculate_summary_statistics(df_filled, monthly_stats, annual_stats)
        
        return monthly_stats, annual_stats, summary_stats
    
    def _calculate_monthly_statistics(self, df):
        """Calculate monthly statistics"""
        # Add year and month columns
        df = df.copy()
        df['year'] = df['date'].dt.year
        df['month'] = df['date'].dt.month
        
        # Group by station, year, and month
        monthly_groups = df.groupby(['station_id', 'year', 'month'])
        
        # Calculate statistics
        monthly_stats = monthly_groups.agg({
            'value': ['count', 'sum', 'mean', 'median', 'std', 'min', 'max', 
                     lambda x: x.quantile(0.25), lambda x: x.quantile(0.75),
                     lambda x: x.quantile(0.90), lambda x: (x == 0).sum()]
        }).round(3)
        
        # Rename columns
        monthly_stats.columns = [
            'count', 'total', 'mean', 'median', 'std_dev', 'min', 'max',
            'percentile_25', 'percentile_75', 'percentile_90', 'zero_count'
        ]
        
        monthly_stats = monthly_stats.reset_index()
        
        # Add month name
        monthly_stats['month_name'] = monthly_stats['month'].apply(
            lambda x: self.month_names[x-1] if 1 <= x <= 12 else 'Unknown'
        )
        
        # Calculate zero percentage
        monthly_stats['zero_percentage'] = (monthly_stats['zero_count'] / monthly_stats['count'] * 100).round(1)
        
        return monthly_stats
    
    def _calculate_annual_statistics(self, df):
        """Calculate annual statistics"""
        df = df.copy()
        df['year'] = df['date'].dt.year
        
        # Group by station and year
        annual_groups = df.groupby(['station_id', 'year'])
        
        # Calculate statistics
        annual_stats = annual_groups.agg({
            'value': ['count', 'sum', 'mean', 'median', 'std', 'min', 'max',
                     'skew', lambda x: x.kurt(), lambda x: (x == 0).sum()]
        }).round(3)
        
        # Rename columns
        annual_stats.columns = [
            'count', 'annual_total', 'annual_mean', 'annual_median', 'annual_std',
            'annual_min', 'annual_max', 'skewness', 'kurtosis', 'zero_count'
        ]
        
        annual_stats = annual_stats.reset_index()
        
        # Calculate additional statistics
        annual_stats['cv'] = (annual_stats['annual_std'] / annual_stats['annual_mean'] * 100).round(1)
        annual_stats['zero_percentage'] = (annual_stats['zero_count'] / annual_stats['count'] * 100).round(1)
        
        return annual_stats
    
    def _calculate_summary_statistics(self, df, monthly_stats, annual_stats):
        """Calculate overall summary statistics"""
        summary_stats = {}
        
        # Basic counts
        summary_stats['total_stations'] = df['station_id'].nunique()
        summary_stats['total_observations'] = len(df)
        summary_stats['data_period'] = f"{df['date'].min().date()} to {df['date'].max().date()}"
        
        # Overall statistics
        overall_stats = df['value'].agg(['mean', 'median', 'std', 'min', 'max', 'skew']).round(3)
        for stat, value in overall_stats.items():
            summary_stats[f'overall_{stat}'] = value
        
        # Station statistics
        station_stats = df.groupby('station_id')['value'].agg(['mean', 'std', 'min', 'max']).round(3)
        summary_stats['station_mean_range'] = f"{station_stats['mean'].min():.2f} - {station_stats['mean'].max():.2f}"
        summary_stats['station_max_range'] = f"{station_stats['max'].min():.2f} - {station_stats['max'].max():.2f}"
        
        # Monthly summary
        monthly_summary = monthly_stats.groupby('month_name').agg({
            'mean': 'mean',
            'total': 'sum'
        }).round(2)
        summary_stats['monthly_averages'] = monthly_summary['mean'].to_dict()
        
        # Annual summary
        annual_summary = annual_stats.groupby('year').agg({
            'annual_total': 'sum',
            'annual_mean': 'mean'
        }).round(2)
        summary_stats['annual_totals'] = annual_summary['annual_total'].to_dict()
        
        return summary_stats
    
    def create_statistics_report(self, monthly_stats, annual_stats, summary_stats, output_path):
        """
        Create comprehensive statistics report
        
        Args:
            monthly_stats: Monthly statistics DataFrame
            annual_stats: Annual statistics DataFrame
            summary_stats: Summary statistics dictionary
            output_path: Path to save report
        """
        report_lines = [
            "=" * 60,
            "HYDROLOGICAL DATA STATISTICS REPORT",
            "=" * 60,
            f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ""
        ]
        
        # Summary section
        report_lines.extend([
            "SUMMARY STATISTICS",
            "-" * 40,
            f"Total Stations: {summary_stats.get('total_stations', 'N/A')}",
            f"Total Observations: {summary_stats.get('total_observations', 'N/A'):,}",
            f"Data Period: {summary_stats.get('data_period', 'N/A')}",
            f"Overall Mean: {summary_stats.get('overall_mean', 'N/A'):.2f}",
            f"Overall Standard Deviation: {summary_stats.get('overall_std', 'N/A'):.2f}",
            f"Station Mean Range: {summary_stats.get('station_mean_range', 'N/A')}",
            ""
        ])
        
        # Monthly statistics
        report_lines.extend([
            "MONTHLY STATISTICS (Average across all stations)",
            "-" * 40
        ])
        
        monthly_avgs = summary_stats.get('monthly_averages', {})
        for month in self.month_names:
            if month in monthly_avgs:
                report_lines.append(f"{month}: {monthly_avgs[month]:.2f}")
        
        report_lines.append("")
        
        # Annual statistics
        report_lines.extend([
            "ANNUAL TOTALS",
            "-" * 40
        ])
        
        annual_totals = summary_stats.get('annual_totals', {})
        for year, total in sorted(annual_totals.items()):
            report_lines.append(f"{year}: {total:,.2f}")
        
        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))