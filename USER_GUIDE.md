# Hydrological Gap Filler v3.0 - User Guide

**Author:** M. G. Gurmu  
**Email:** mggurmu@gmail.com  
**Version:** 3.0.0  
**Date:** December 2024  

---

## Table of Contents
1. [Introduction](#introduction)
2. [System Requirements](#system-requirements)
3. [Installation](#installation)
4. [Quick Start Guide](#quick-start-guide)
5. [Data Format Requirements](#data-format-requirements)
6. [Plugin Interface](#plugin-interface)
7. [Processing Workflow](#processing-workflow)
8. [Gap Filling Methods](#gap-filling-methods)
9. [Output Files](#output-files)
10. [Troubleshooting](#troubleshooting)
11. [FAQ](#faq)
12. [Support](#support)

---

## 1. Introduction

The **Hydrological Gap Filler v3.0** is a comprehensive QGIS plugin designed for filling missing data in hydrological time series. It supports multiple gap-filling methods including statistical approaches and machine learning algorithms. The plugin is specifically designed for hydrological data such as precipitation, streamflow, and water quality measurements.

### Key Features:
- Multiple gap-filling methods (7 different algorithms)
- Automatic method selection based on missing data percentage
- Support for single and multiple stations
- Use of neighboring stations for improved gap filling
- Comprehensive statistics calculation
- Multiple export formats (CSV, Excel, CMhyd)
- Professional, user-friendly interface
- Progress tracking and error handling

## 2. System Requirements

### Minimum Requirements:
- **QGIS:** Version 3.10 or higher
- **Python:** 3.7 or higher (comes with QGIS)
- **RAM:** 4 GB minimum (8 GB recommended)
- **Disk Space:** 500 MB free space

### Required Python Packages:
The plugin automatically installs these dependencies:
- pandas >= 1.3.0
- numpy >= 1.21.0
- scipy >= 1.7.0
- scikit-learn >= 0.24.0
- openpyxl >= 3.0.0
- xlrd >= 2.0.0

## 3. Installation

### Method 1: Standard Installation
1. Download the plugin ZIP file or folder
2. Copy the `HydrologicalGapFiller_v3` folder to your QGIS plugins directory:
   - **Windows:** `C:\Users\[YourUsername]\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\`
   - **Linux:** `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/`
   - **macOS:** `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/`
3. Restart QGIS
4. Enable the plugin: **Plugins → Manage and Install Plugins → Installed →** Check "Hydrological Gap Filler v3"

### Method 2: Using ZIP File
1. Open QGIS
2. Go to **Plugins → Manage and Install Plugins**
3. Click on **Install from ZIP**
4. Select the plugin ZIP file
5. Click **Install Plugin**

### Verifying Installation:
1. Look for the plugin icon in the toolbar: 🌀
2. Check if "Hydrological Gap Filler v3" appears in the Plugins menu
3. Click the icon to launch the plugin interface

## 4. Quick Start Guide

### Step 1: Prepare Your Data
Ensure your Excel file follows this format:

| Day | Jan | Feb | Mar | ... | Dec |
|-----|-----|-----|-----|-----|-----|
| 1   | 12.5| 0.0 | 15.2| ... | 8.3 |
| 2   | 8.3 | 9.1 | NA  | ... | 12.1|
| 3   | 20.1| 18.5| 19.3| ... | 14.7|
| ... | ... | ... | ... | ... | ... |
| 31  | 10.5| NA  | 22.1| ... | 9.8 |

**Important Notes:**
- First column must contain day numbers (1-31)
- Column headers should be month names
- Missing values can be left blank or marked as "NA"
- Multiple sheets for different years or stations are supported

### Step 2: Launch the Plugin
1. Click the plugin icon 🌀 in the QGIS toolbar
2. Or go to **Plugins → Hydrological Gap Filler v3**

### Step 3: Configure Input
1. In the **Input Data** tab:
   - Click **Browse...** to select your Excel file
   - Select the appropriate sheet from dropdown
   - Choose data type (Precipitation, Flow, etc.)
   - Set year range
   - Select output folder

### Step 4: Configure Processing
1. In the **Processing** tab:
   - Select gap-filling method (or use auto-selection)
   - Set maximum gap length (default: 30 days)
   - Enable "Use neighboring stations" if available
   - Choose export formats

### Step 5: Process Data
1. Click **▶ Process Data**
2. Monitor progress in the status bar
3. Wait for completion message

### Step 6: Review Results
1. Check the **Output** tab for:
   - Processing summary
   - Missing data analysis
   - Statistical summaries
2. Find output files in your selected folder

## 5. Data Format Requirements

### Input Excel Structure:
The plugin expects Excel files with the following structure:

**Sheet Structure:**