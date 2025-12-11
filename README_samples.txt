Sample Data for Hydrological Gap Filler v3.0
=============================================

Files Included:
---------------
1. stacked_daily_example.xlsx
   - Complete example dataset
   - 5 stations, 365 days
   - Contains artificial gaps for testing
   - Format: Station IDs in column A, dates as column headers

2. rainfall_template.csv
   - Template for rainfall data entry
   - Pre-formatted with dates
   - Can be filled with your data and converted to Excel

3. temperature_sample.xlsx
   - Example temperature data
   - Shows different value ranges
   - Includes seasonal patterns

4. flow_data_sample.xlsx
   - Streamflow data example
   - Higher variability than rainfall
   - More frequent zero values

How to Use Sample Data:
----------------------
1. Start with stacked_daily_example.xlsx
2. Open the plugin in QGIS
3. Browse to select this file
4. Process using default settings
5. Check output to understand results

Data Characteristics:
-------------------
- Time period: 2020-01-01 to 2020-12-31
- Stations: ST001 to ST005
- Data types: Rainfall (mm/day)
- Missing data: Approximately 10% artificially removed
- Gaps: Range from 1 to 15 days

Expected Results:
----------------
When processing stacked_daily_example.xlsx:

1. Input statistics:
   - 5 stations
   - 365 days each
   - 1,825 total data points
   - ~180 missing values (10%)

2. After processing (linear interpolation):
   - All gaps ≤15 days filled
   - 0 missing values in output
   - Statistics report generated

3. Output files:
   - filled_data.csv
   - statistics_summary.csv
   - rainfall_ST001.txt to rainfall_ST005.txt
   - processing_metadata.json

Using Your Own Data:
-------------------
1. Use rainfall_template.csv as starting point
2. Fill with your station IDs and dates
3. Save as Excel (.xlsx) format
4. Process through the plugin

Notes:
-----
- Sample data uses synthetic values for demonstration
- Real data may have different characteristics
- Always validate results with domain knowledge
- Check statistics for data quality indicators

For Support:
-----------
Contact: your.email@example.com
Include sample data file if reporting issues.