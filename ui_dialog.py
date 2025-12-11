from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QComboBox,
    QSpinBox, QTextEdit, QProgressBar, QTabWidget,
    QFileDialog, QMessageBox, QCheckBox, QGridLayout,
    QTableWidget, QTableWidgetItem, QWidget, QSplitter,
    QHeaderView, QFrame, QScrollArea, QSizePolicy, QTextBrowser,
    QApplication, QListWidget, QListWidgetItem, QRadioButton
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette, QIcon, QPixmap

class HydrologicalGapFillerDialog(QDialog):
    """Main dialog for Hydrological Gap Filler plugin"""
    
    # Signals
    processing_started = pyqtSignal()
    processing_finished = pyqtSignal()
    
    def __init__(self, parent=None):
        super(HydrologicalGapFillerDialog, self).__init__(parent)
        
        # Window properties
        self.setWindowTitle("Hydrological Gap Filler v3.0")
        self.setMinimumSize(1000, 700)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        
        # Apply stylesheet
        self.setStyleSheet(self._get_stylesheet())
        
        # Initialize UI
        self.init_ui()
        
        # Set initial status
        self.update_status("Ready", 0)
    
    def _get_stylesheet(self):
        """Return custom stylesheet for the dialog"""
        return """
        QDialog {
            background-color: #f5f5f5;
            font-family: Segoe UI, Arial, sans-serif;
        }
        
        QGroupBox {
            font-weight: bold;
            border: 2px solid #4CAF50;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
            background-color: white;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
            color: #2E7D32;
        }
        
        QPushButton {
            background-color: #4CAF50;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
            min-width: 80px;
        }
        
        QPushButton:hover {
            background-color: #45a049;
        }
        
        QPushButton:pressed {
            background-color: #388E3C;
        }
        
        QPushButton#btnProcess {
            background-color: #2196F3;
            font-size: 14px;
            padding: 10px 20px;
        }
        
        QPushButton#btnProcess:hover {
            background-color: #1976D2;
        }
        
        QPushButton#btnHelp {
            background-color: #FF9800;
        }
        
        QPushButton#btnHelp:hover {
            background-color: #F57C00;
        }
        
        QPushButton#btnClear {
            background-color: #f44336;
        }
        
        QPushButton#btnClear:hover {
            background-color: #d32f2f;
        }
        
        QLineEdit, QComboBox, QSpinBox {
            padding: 6px;
            border: 1px solid #ccc;
            border-radius: 4px;
            background-color: white;
        }
        
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
            border: 2px solid #4CAF50;
        }
        
        QTableWidget {
            background-color: white;
            alternate-background-color: #f9f9f9;
            gridline-color: #e0e0e0;
            selection-background-color: #4CAF50;
            selection-color: white;
        }
        
        QTableWidget::item {
            padding: 5px;
        }
        
        QHeaderView::section {
            background-color: #4CAF50;
            color: white;
            padding: 8px;
            font-weight: bold;
            border: none;
        }
        
        QProgressBar {
            border: 1px solid #ccc;
            border-radius: 3px;
            text-align: center;
            background-color: white;
        }
        
        QProgressBar::chunk {
            background-color: #4CAF50;
            border-radius: 3px;
        }
        
        QTabWidget::pane {
            border: 1px solid #ccc;
            background-color: white;
        }
        
        QTabBar::tab {
            background-color: #e0e0e0;
            padding: 8px 16px;
            margin-right: 2px;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
        }
        
        QTabBar::tab:selected {
            background-color: #4CAF50;
            color: white;
            font-weight: bold;
        }
        
        QTabBar::tab:hover:!selected {
            background-color: #bdbdbd;
        }
        
        QLabel#titleLabel {
            font-size: 24px;
            font-weight: bold;
            color: #2E7D32;
            padding: 10px;
        }
        
        QLabel#statusLabel {
            font-weight: bold;
            color: #555;
            padding: 5px;
            background-color: #e8f5e8;
            border-radius: 3px;
        }
        """
    
    def init_ui(self):
        """Initialize the user interface"""
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # Header
        header_widget = self.create_header()
        main_layout.addWidget(header_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        
        # Create tabs
        self.input_tab = self.create_input_tab()
        self.processing_tab = self.create_processing_tab()
        self.output_tab = self.create_output_tab()
        self.help_tab = self.create_help_tab()
        
        self.tab_widget.addTab(self.input_tab, "📁 Input Data")
        self.tab_widget.addTab(self.processing_tab, "⚙️ Processing")
        self.tab_widget.addTab(self.output_tab, "📊 Output")
        self.tab_widget.addTab(self.help_tab, "❓ Help")
        
        main_layout.addWidget(self.tab_widget)
        
        # Status bar
        status_widget = self.create_status_bar()
        main_layout.addWidget(status_widget)
        
        # Control buttons
        button_widget = self.create_control_buttons()
        main_layout.addWidget(button_widget)
        
        self.setLayout(main_layout)
        
        # Initialize progress tracking
        self.setup_progress_tracking()
    
    def setup_progress_tracking(self):
        """Setup progress tracking system"""
        self.processing_steps = [
            "Loading data...",
            "Analyzing data structure...",
            "Detecting gaps...",
            "Calculating statistics...",
            "Selecting filling method...",
            "Filling gaps...",
            "Calculating results...",
            "Exporting files...",
            "Finalizing..."
        ]
        
        self.current_step = 0
    
    def create_header(self):
        """Create header with title and logo"""
        header_widget = QWidget()
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 10)
        
        # Title
        title_label = QLabel("Hydrological Gap Filler v3.0")
        title_label.setObjectName("titleLabel")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        
        # Subtitle
        subtitle_label = QLabel("Comprehensive hydrological data gap filling and analysis")
        subtitle_label.setStyleSheet("color: #666; font-style: italic;")
        
        # Logo/icon placeholder
        logo_label = QLabel()
        logo_label.setFixedSize(64, 64)
        logo_label.setStyleSheet("""
            QLabel {
                background-color: #4CAF50;
                border-radius: 32px;
                color: white;
                font-size: 24px;
                font-weight: bold;
                qproperty-alignment: AlignCenter;
            }
        """)
        logo_label.setText("HGF")
        
        # Layout setup
        text_layout = QVBoxLayout()
        text_layout.addWidget(title_label)
        text_layout.addWidget(subtitle_label)
        
        header_layout.addLayout(text_layout)
        header_layout.addStretch()
        header_layout.addWidget(logo_label)
        
        header_widget.setLayout(header_layout)
        return header_widget
    
    def create_input_tab(self):
        """Create input data tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # File selection group
        file_group = QGroupBox("Data Source Configuration")
        file_layout = QGridLayout()
        file_layout.setSpacing(10)
        
        # Row 0: Excel file
        file_layout.addWidget(QLabel("Excel File:"), 0, 0)
        self.txtExcelPath = QLineEdit()
        self.txtExcelPath.setPlaceholderText("Browse to select Excel file...")
        file_layout.addWidget(self.txtExcelPath, 0, 1)
        self.btnBrowseExcel = QPushButton("Browse...")
        self.btnBrowseExcel.setToolTip("Select Excel file containing hydrological data")
        file_layout.addWidget(self.btnBrowseExcel, 0, 2)
        
        # Row 1: Sheet selection
        file_layout.addWidget(QLabel("Sheet Name:"), 1, 0)
        self.cmbSheet = QComboBox()
        self.cmbSheet.setEditable(True)
        self.cmbSheet.setToolTip("Select or enter sheet name")
        file_layout.addWidget(self.cmbSheet, 1, 1)
        
        # Row 2: Data format selection
        file_layout.addWidget(QLabel("Data Format:"), 2, 0)
        self.cmbDataFormat = QComboBox()
        self.cmbDataFormat.addItems([
            "Auto-detect (Recommended)",
            "Days Vertical (Months Horizontal)",
            "Months Vertical (Days Horizontal)",
            "Time Series (Dates in Columns)"
        ])
        self.cmbDataFormat.setToolTip("Select how your data is arranged in Excel")
        file_layout.addWidget(self.cmbDataFormat, 2, 1)
        
        # Row 3: Data type
        file_layout.addWidget(QLabel("Data Type:"), 3, 0)
        self.cmbDataType = QComboBox()
        self.cmbDataType.addItems(["Precipitation", "Flow", "Water Quality", "Temperature", "Other"])
        self.cmbDataType.setToolTip("Select type of hydrological data")
        file_layout.addWidget(self.cmbDataType, 3, 1)
        
        # Row 4: Station configuration
        file_layout.addWidget(QLabel("Station Configuration:"), 4, 0)
        station_layout = QHBoxLayout()
        self.rbnSingleStation = QRadioButton("Single Station")
        self.rbnMultipleStations = QRadioButton("Multiple Stations")
        self.rbnMultipleStations.setChecked(True)
        station_layout.addWidget(self.rbnSingleStation)
        station_layout.addWidget(self.rbnMultipleStations)
        station_layout.addStretch()
        
        station_widget = QWidget()
        station_widget.setLayout(station_layout)
        file_layout.addWidget(station_widget, 4, 1)
        
        # Row 5: Station ID (if single station)
        file_layout.addWidget(QLabel("Station ID:"), 5, 0)
        self.txtStationID = QLineEdit()
        self.txtStationID.setPlaceholderText("Enter station ID (optional)")
        self.txtStationID.setToolTip("Enter station identifier (optional)")
        file_layout.addWidget(self.txtStationID, 5, 1)
        
        # Row 6: Year range
        file_layout.addWidget(QLabel("Year Range:"), 6, 0)
        year_layout = QHBoxLayout()
        year_layout.setSpacing(5)
        
        self.spnStartYear = QSpinBox()
        self.spnStartYear.setRange(1900, 2100)
        self.spnStartYear.setValue(2000)
        self.spnStartYear.setToolTip("Start year")
        
        self.spnEndYear = QSpinBox()
        self.spnEndYear.setRange(1900, 2100)
        self.spnEndYear.setValue(2023)
        self.spnEndYear.setToolTip("End year")
        
        year_layout.addWidget(QLabel("From:"))
        year_layout.addWidget(self.spnStartYear)
        year_layout.addWidget(QLabel("To:"))
        year_layout.addWidget(self.spnEndYear)
        year_layout.addStretch()
        
        year_widget = QWidget()
        year_widget.setLayout(year_layout)
        file_layout.addWidget(year_widget, 6, 1)
        
        # Row 7: Output folder
        file_layout.addWidget(QLabel("Output Folder:"), 7, 0)
        self.txtOutputPath = QLineEdit()
        self.txtOutputPath.setPlaceholderText("Select folder for output files...")
        file_layout.addWidget(self.txtOutputPath, 7, 1)
        self.btnBrowseOutput = QPushButton("Browse...")
        self.btnBrowseOutput.setToolTip("Select folder to save results")
        file_layout.addWidget(self.btnBrowseOutput, 7, 2)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # Data preview group
        preview_group = QGroupBox("Data Preview")
        preview_layout = QVBoxLayout()
        
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(5)
        self.preview_table.setHorizontalHeaderLabels(["Station ID", "Date", "Value", "Month", "Day"])
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.preview_table.setMaximumHeight(200)
        
        preview_layout.addWidget(self.preview_table)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_processing_tab(self):
        """Create processing options tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Gap filling method group
        method_group = QGroupBox("Gap Filling Configuration")
        method_layout = QGridLayout()
        method_layout.setSpacing(10)
        
        # Row 0: Method selection
        method_layout.addWidget(QLabel("Filling Method:"), 0, 0)
        self.cmbMethod = QComboBox()
        self.cmbMethod.addItems([
            "Auto-select (Recommended)",
            "Linear Interpolation",
            "Cubic Spline",
            "Nearest Neighbor",
            "Arithmetic Mean",
            "Regression Imputation",
            "K-Nearest Neighbors",
            "Random Forest",
            "Gradient Boosting",
            "Seasonal Pattern",
            "Hybrid Approach"
        ])
        self.cmbMethod.setToolTip("Select method for filling gaps")
        method_layout.addWidget(self.cmbMethod, 0, 1)
        
        # Row 1: Max gap length
        method_layout.addWidget(QLabel("Max Gap Length (days):"), 1, 0)
        self.spnMaxGap = QSpinBox()
        self.spnMaxGap.setRange(1, 365)
        self.spnMaxGap.setValue(30)
        self.spnMaxGap.setToolTip("Maximum consecutive days to fill")
        method_layout.addWidget(self.spnMaxGap, 1, 1)
        
        # Row 2: Missing data threshold
        method_layout.addWidget(QLabel("High Missing Threshold (%):"), 2, 0)
        self.spnMissingThreshold = QSpinBox()
        self.spnMissingThreshold.setRange(0, 100)
        self.spnMissingThreshold.setValue(20)
        self.spnMissingThreshold.setSuffix("%")
        self.spnMissingThreshold.setToolTip("Percentage threshold for considering high missing data")
        method_layout.addWidget(self.spnMissingThreshold, 2, 1)
        
        # Row 3: Use neighboring stations
        self.chkUseNeighbors = QCheckBox("Use neighboring stations for filling")
        self.chkUseNeighbors.setChecked(True)
        self.chkUseNeighbors.setToolTip("Use data from neighboring stations to fill gaps")
        method_layout.addWidget(self.chkUseNeighbors, 3, 0, 1, 2)
        
        # Row 4: Seasonal adjustment
        self.chkSeasonalAdjust = QCheckBox("Apply seasonal adjustment")
        self.chkSeasonalAdjust.setChecked(True)
        self.chkSeasonalAdjust.setToolTip("Adjust for seasonal patterns in data")
        method_layout.addWidget(self.chkSeasonalAdjust, 4, 0, 1, 2)
        
        method_group.setLayout(method_layout)
        layout.addWidget(method_group)
        
        # Statistics options group
        stats_group = QGroupBox("Statistics Options")
        stats_layout = QVBoxLayout()
        stats_layout.setSpacing(8)
        
        self.chkCalculateStats = QCheckBox("Calculate comprehensive statistics")
        self.chkCalculateStats.setChecked(True)
        stats_layout.addWidget(self.chkCalculateStats)
        
        self.chkExportStats = QCheckBox("Export statistics reports")
        self.chkExportStats.setChecked(True)
        stats_layout.addWidget(self.chkExportStats)
        
        self.chkGapAnalysis = QCheckBox("Perform detailed gap analysis")
        self.chkGapAnalysis.setChecked(True)
        stats_layout.addWidget(self.chkGapAnalysis)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # Export format group
        export_group = QGroupBox("Export Formats")
        export_layout = QGridLayout()
        export_layout.setSpacing(10)
        
        # Row for labels
        export_layout.addWidget(QLabel("Export Formats:"), 0, 0)
        
        # Checkboxes
        self.chkExportCSV = QCheckBox("CSV")
        self.chkExportCSV.setChecked(True)
        export_layout.addWidget(self.chkExportCSV, 1, 0)
        
        self.chkExportExcel = QCheckBox("Excel")
        self.chkExportExcel.setChecked(True)
        export_layout.addWidget(self.chkExportExcel, 1, 1)
        
        self.chkExportCMhyd = QCheckBox("CMhyd")
        self.chkExportCMhyd.setChecked(True)
        export_layout.addWidget(self.chkExportCMhyd, 2, 0)
        
        self.chkExportSWAT = QCheckBox("SWAT")
        self.chkExportSWAT.setChecked(True)
        self.chkExportSWAT.setToolTip("Export in SWAT input format")
        export_layout.addWidget(self.chkExportSWAT, 2, 1)
        
        export_group.setLayout(export_layout)
        layout.addWidget(export_group)
        
        # Progress tracking group
        progress_group = QGroupBox("Progress Tracking")
        progress_layout = QVBoxLayout()
        
        self.progress_steps_widget = QListWidget()
        self.progress_steps_widget.setMaximumHeight(150)
        
        # Initialize steps
        for step in self.processing_steps:
            item = QListWidgetItem(f"○ {step}")
            self.progress_steps_widget.addItem(item)
        
        progress_layout.addWidget(self.progress_steps_widget)
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_output_tab(self):
        """Create output/results tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Splitter for multiple output views
        splitter = QSplitter(Qt.Vertical)
        
        # Results summary
        results_group = QGroupBox("Processing Results Summary")
        results_layout = QVBoxLayout()
        
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(150)
        
        results_layout.addWidget(self.results_text)
        results_group.setLayout(results_layout)
        splitter.addWidget(results_group)
        
        # Missing data analysis
        missing_group = QGroupBox("Missing Data Analysis")
        missing_layout = QVBoxLayout()
        
        self.missing_table = QTableWidget()
        self.missing_table.setColumnCount(3)
        self.missing_table.setHorizontalHeaderLabels(["Station ID", "Missing %", "Status"])
        self.missing_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        missing_layout.addWidget(self.missing_table)
        missing_group.setLayout(missing_layout)
        splitter.addWidget(missing_group)
        
        # Statistics preview
        stats_group = QGroupBox("Statistics Preview")
        stats_layout = QVBoxLayout()
        
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(6)
        self.stats_table.setHorizontalHeaderLabels(["Station", "Year", "Month", "Mean", "Total", "Std Dev"])
        self.stats_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        stats_layout.addWidget(self.stats_table)
        stats_group.setLayout(stats_layout)
        splitter.addWidget(stats_group)
        
        # Set splitter sizes
        splitter.setSizes([150, 200, 250])
        
        layout.addWidget(splitter)
        widget.setLayout(layout)
        return widget
    
    def create_help_tab(self):
        """Create help/documentation tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Create scroll area for help content
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        help_content = QWidget()
        help_layout = QVBoxLayout()
        
        # Help text
        help_text = QTextBrowser()
        help_text.setOpenExternalLinks(True)
        
        help_content_html = """
        <html>
        <head>
        <style>
            body { font-family: Arial, sans-serif; line-height: 1.6; }
            h1 { color: #2E7D32; border-bottom: 2px solid #4CAF50; padding-bottom: 5px; }
            h2 { color: #388E3C; margin-top: 20px; }
            h3 { color: #4CAF50; }
            .important { background-color: #e8f5e8; padding: 10px; border-left: 4px solid #4CAF50; margin: 10px 0; }
            .warning { background-color: #fff3e0; padding: 10px; border-left: 4px solid #ff9800; margin: 10px 0; }
            .code { background-color: #f5f5f5; padding: 10px; font-family: monospace; margin: 10px 0; }
            table { border-collapse: collapse; width: 100%; margin: 10px 0; }
            th { background-color: #4CAF50; color: white; padding: 8px; text-align: left; }
            td { padding: 8px; border-bottom: 1px solid #ddd; }
        </style>
        </head>
        <body>
        
        <h1>Hydrological Gap Filler v3.0 - User Guide</h1>
        
        <div class="important">
        <strong>Author:</strong> M. G. Gurmu<br>
        <strong>Email:</strong> mggurmu@gmail.com<br>
        <strong>Version:</strong> 3.0.0
        </div>
        
        <h2>1. Introduction</h2>
        <p>This plugin provides comprehensive tools for filling gaps in hydrological time series data.</p>
        
        <h2>2. Quick Start</h2>
        <ol>
        <li>Select your Excel file</li>
        <li>Choose data format (Auto-detect recommended)</li>
        <li>Set processing parameters</li>
        <li>Click "Process Data"</li>
        </ol>
        
        <h2>3. Data Formats</h2>
        
        <h3>Format 1: Days Vertical (Months Horizontal)</h3>
        <table>
        <tr><th>Day</th><th>Jan</th><th>Feb</th><th>Mar</th><th>...</th><th>Dec</th></tr>
        <tr><td>1</td><td>12.5</td><td>0.0</td><td>15.2</td><td>...</td><td>8.3</td></tr>
        <tr><td>2</td><td>8.3</td><td>9.1</td><td>NA</td><td>...</td><td>12.1</td></tr>
        </table>
        
        <h3>Format 2: Months Vertical (Days Horizontal)</h3>
        <table>
        <tr><th>Month</th><th>1</th><th>2</th><th>3</th><th>...</th><th>31</th></tr>
        <tr><td>Jan</td><td>12.5</td><td>8.3</td><td>20.1</td><td>...</td><td>10.5</td></tr>
        <tr><td>Feb</td><td>0.0</td><td>9.1</td><td>18.5</td><td>...</td><td>NA</td></tr>
        </table>
        
        <h2>4. Gap Filling Methods</h2>
        <ul>
        <li><strong>Auto-select:</strong> Intelligent method selection based on data characteristics</li>
        <li><strong>Linear Interpolation:</strong> Simple linear interpolation between known points</li>
        <li><strong>Random Forest:</strong> Machine learning approach for complex patterns</li>
        <li><strong>Seasonal Pattern:</strong> Uses seasonal patterns for gap filling</li>
        <li><strong>Hybrid Approach:</strong> Combines multiple methods for best results</li>
        </ul>
        
        <h2>5. Export Formats</h2>
        <ul>
        <li><strong>CSV:</strong> Standard comma-separated values</li>
        <li><strong>Excel:</strong> Microsoft Excel format</li>
        <li><strong>CMhyd:</strong> CMhyd-compatible format</li>
        <li><strong>SWAT:</strong> SWAT model input format</li>
        </ul>
        
        </body>
        </html>
        """
        
        help_text.setHtml(help_content_html)
        help_layout.addWidget(help_text)
        
        help_content.setLayout(help_layout)
        scroll_area.setWidget(help_content)
        
        layout.addWidget(scroll_area)
        widget.setLayout(layout)
        return widget
    
    def create_status_bar(self):
        """Create status bar with progress"""
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 5, 0, 5)
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setVisible(False)
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def create_control_buttons(self):
        """Create control buttons panel"""
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setSpacing(15)
        
        # Process button
        self.btnProcess = QPushButton("▶ Process Data")
        self.btnProcess.setObjectName("btnProcess")
        self.btnProcess.setMinimumHeight(40)
        
        # Export button
        self.btnExport = QPushButton("💾 Export Results")
        self.btnExport.setToolTip("Export current results")
        
        # View stats button
        self.btnViewStats = QPushButton("📊 View Statistics")
        self.btnViewStats.setToolTip("View detailed statistics")
        
        # Help button
        self.btnHelp = QPushButton("❓ Help")
        self.btnHelp.setObjectName("btnHelp")
        
        # Clear button
        self.btnClear = QPushButton("🗑️ Clear All")
        self.btnClear.setObjectName("btnClear")
        
        # Close button
        self.btnClose = QPushButton("✕ Close")
        self.btnClose.clicked.connect(self.close)
        
        # Add buttons to layout
        layout.addWidget(self.btnProcess)
        layout.addWidget(self.btnExport)
        layout.addWidget(self.btnViewStats)
        layout.addStretch()
        layout.addWidget(self.btnHelp)
        layout.addWidget(self.btnClear)
        layout.addWidget(self.btnClose)
        
        widget.setLayout(layout)
        return widget
    
    def update_status(self, message, progress=None):
        """Update status bar and progress"""
        self.status_label.setText(message)
        
        if progress is not None:
            self.progress_bar.setValue(progress)
            self.progress_bar.setVisible(progress > 0 and progress < 100)
        
        # Force UI update
        QApplication.processEvents()
    
    def update_progress_step(self, step_index, message=None):
        """Update progress step indicators"""
        if 0 <= step_index < len(self.processing_steps):
            # Update all items
            for i in range(len(self.processing_steps)):
                item = self.progress_steps_widget.item(i)
                if i < step_index:
                    item.setText(f"✓ {self.processing_steps[i]}")
                    item.setForeground(QColor(0, 128, 0))  # Green
                elif i == step_index:
                    current_text = message if message else self.processing_steps[i]
                    item.setText(f"⏳ {current_text}")
                    item.setForeground(QColor(255, 165, 0))  # Orange
                else:
                    item.setText(f"○ {self.processing_steps[i]}")
                    item.setForeground(QColor(128, 128, 128))  # Gray
            
            self.current_step = step_index
            
            # Force UI update
            QApplication.processEvents()
    
    def update_results_preview(self, summary_stats):
        """Update results preview with summary statistics"""
        if not summary_stats:
            return
        
        text = "=== PROCESSING RESULTS ===\n\n"
        text += f"Total Stations: {summary_stats.get('total_stations', 'N/A')}\n"
        text += f"Total Observations: {summary_stats.get('total_observations', 'N/A'):,}\n"
        text += f"Data Period: {summary_stats.get('data_period', 'N/A')}\n"
        text += f"Overall Mean: {summary_stats.get('overall_mean', 'N/A'):.2f}\n"
        text += f"Overall Standard Deviation: {summary_stats.get('overall_std', 'N/A'):.2f}\n"
        
        self.results_text.setText(text)
    
    def update_missing_stats(self, missing_stats):
        """Update missing data table"""
        if not missing_stats or 'by_station' not in missing_stats:
            return
        
        station_stats = missing_stats['by_station']
        self.missing_table.setRowCount(len(station_stats))
        
        for i, (station_id, stats) in enumerate(station_stats.items()):
            missing_pct = stats.get('missing_percentage', 0)
            
            self.missing_table.setItem(i, 0, QTableWidgetItem(station_id))
            self.missing_table.setItem(i, 1, QTableWidgetItem(f"{missing_pct:.1f}%"))
            
            # Color code based on missing percentage
            status_item = QTableWidgetItem()
            if missing_pct < 5:
                status_item.setText("Low")
                status_item.setBackground(QColor(200, 255, 200))
            elif missing_pct < 20:
                status_item.setText("Moderate")
                status_item.setBackground(QColor(255, 255, 200))
            else:
                status_item.setText("High")
                status_item.setBackground(QColor(255, 200, 200))
            
            self.missing_table.setItem(i, 2, status_item)
    
    def clear_results(self):
        """Clear all results and previews"""
        self.results_text.clear()
        self.missing_table.setRowCount(0)
        self.stats_table.setRowCount(0)
        self.preview_table.setRowCount(0)
        
        # Reset progress steps
        for i in range(len(self.processing_steps)):
            item = self.progress_steps_widget.item(i)
            item.setText(f"○ {self.processing_steps[i]}")
            item.setForeground(QColor(128, 128, 128))
        
        self.update_status("Ready", 0)
    
    def show_method_recommendation_dialog(self, gap_analysis):
        """Show method recommendation dialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Method Selection Recommendation")
        dialog.setMinimumSize(500, 400)
        
        layout = QVBoxLayout()
        
        # Analysis summary
        summary_text = QTextEdit()
        summary_text.setReadOnly(True)
        
        summary = "=== GAP ANALYSIS RESULTS ===\n\n"
        if 'summary' in gap_analysis:
            summary += f"Total stations: {gap_analysis['summary'].get('stations_count', 0)}\n"
            summary += f"Overall missing data: {gap_analysis['summary'].get('missing_percentage', 0):.1f}%\n"
            summary += f"Date range: {gap_analysis['summary'].get('date_range', {}).get('start', 'N/A')} to {gap_analysis['summary'].get('date_range', {}).get('end', 'N/A')}\n\n"
        
        summary += "=== RECOMMENDED METHODS ===\n"
        
        # Add recommendations
        recommendations = gap_analysis.get('recommendations', [])
        if recommendations:
            for rec in recommendations:
                summary += f"• {rec}\n"
        else:
            summary += "• Auto-select (intelligent method selection)\n"
            summary += "• Linear interpolation for small gaps\n"
            summary += "• Machine learning for complex patterns\n"
        
        summary_text.setText(summary)
        layout.addWidget(summary_text)
        
        # Method selection
        method_group = QGroupBox("Select Gap Filling Method")
        method_layout = QVBoxLayout()
        
        self.method_buttons = {}
        methods = [
            ("Auto-select (Recommended)", "auto"),
            ("Linear Interpolation", "linear"),
            ("Cubic Spline", "cubic"),
            ("K-Nearest Neighbors", "knn"),
            ("Random Forest (ML)", "random_forest"),
            ("Seasonal Pattern", "seasonal"),
            ("Hybrid Approach", "hybrid")
        ]
        
        for method_name, method_code in methods:
            btn = QRadioButton(method_name)
            btn.method_code = method_code
            if method_code == "auto":
                btn.setChecked(True)
            method_layout.addWidget(btn)
            self.method_buttons[method_code] = btn
        
        method_group.setLayout(method_layout)
        layout.addWidget(method_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        btn_ok = QPushButton("Use Selected Method")
        btn_ok.clicked.connect(dialog.ac
        btn_ok.clicked.connect(dialog.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(dialog.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(btn_ok)
        button_layout.addWidget(btn_cancel)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        
        if dialog.exec_() == QDialog.Accepted:
            # Find selected method
            selected_method = "auto"
            for method_code, btn in self.method_buttons.items():
                if btn.isChecked():
                    selected_method = method_code
                    break
            
            # Update the method combo box
            method_map = {
                "auto": "Auto-select (Recommended)",
                "linear": "Linear Interpolation",
                "cubic": "Cubic Spline",
                "knn": "K-Nearest Neighbors",
                "random_forest": "Random Forest",
                "seasonal": "Seasonal Pattern",
                "hybrid": "Hybrid Approach"
            }
            
            if selected_method in method_map:
                index = self.cmbMethod.findText(method_map[selected_method])
                if index >= 0:
                    self.cmbMethod.setCurrentIndex(index)
            
            return True
        return False
    
    def connect_signals(self):
        """Connect all signals and slots"""
        # File browsing
        self.btnBrowseExcel.clicked.connect(self.browse_excel_file)
        self.btnBrowseOutput.clicked.connect(self.browse_output_folder)
        
        # Control buttons
        self.btnProcess.clicked.connect(self.process_data)
        self.btnExport.clicked.connect(self.export_results)
        self.btnViewStats.clicked.connect(self.view_detailed_statistics)
        self.btnHelp.clicked.connect(self.show_help)
        self.btnClear.clicked.connect(self.clear_all)
        
        # Excel file change
        self.txtExcelPath.textChanged.connect(self.on_excel_file_changed)
        
        # Station configuration change
        self.rbnSingleStation.toggled.connect(self.on_station_config_changed)
        
        # Data format change
        self.cmbDataFormat.currentTextChanged.connect(self.on_data_format_changed)
        
        # Connect processing signals
        self.processing_started.connect(self.on_processing_started)
        self.processing_finished.connect(self.on_processing_finished)
    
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
    
    def browse_output_folder(self):
        """Browse for output folder"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder",
            "",
            QFileDialog.ShowDirsOnly
        )
        
        if folder_path:
            self.txtOutputPath.setText(folder_path)
    
    def on_excel_file_changed(self):
        """Handle Excel file path change"""
        file_path = self.txtExcelPath.text()
        if file_path and QFile.exists(file_path):
            try:
                self.load_excel_sheets(file_path)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to load Excel file:\n{str(e)}")
    
    def load_excel_sheets(self, file_path):
        """Load sheet names from Excel file"""
        try:
            import pandas as pd
            
            # Try different Excel engines
            try:
                xl = pd.ExcelFile(file_path, engine='openpyxl')
            except:
                try:
                    xl = pd.ExcelFile(file_path, engine='xlrd')
                except:
                    xl = pd.ExcelFile(file_path)
            
            sheet_names = xl.sheet_names
            
            self.cmbSheet.clear()
            self.cmbSheet.addItems(sheet_names)
            
            if sheet_names:
                self.cmbSheet.setCurrentIndex(0)
            
            # Show preview of first sheet
            self.preview_excel_data(file_path, sheet_names[0] if sheet_names else None)
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to read Excel file:\n{str(e)}")
    
    def preview_excel_data(self, file_path, sheet_name):
        """Preview Excel data in table"""
        if not file_path or not sheet_name:
            return
        
        try:
            import pandas as pd
            
            # Read a sample of the data
            df = pd.read_excel(file_path, sheet_name=sheet_name, nrows=20)
            
            # Configure preview table
            self.preview_table.setRowCount(min(len(df), 20))
            self.preview_table.setColumnCount(min(len(df.columns), 5))
            
            # Set headers
            headers = list(df.columns[:5])
            self.preview_table.setHorizontalHeaderLabels(headers)
            
            # Fill data
            for row_idx in range(min(len(df), 20)):
                for col_idx in range(min(len(df.columns), 5)):
                    value = df.iat[row_idx, col_idx]
                    item = QTableWidgetItem(str(value) if not pd.isna(value) else "NA")
                    
                    # Color code missing values
                    if pd.isna(value):
                        item.setBackground(QColor(255, 200, 200))
                    
                    self.preview_table.setItem(row_idx, col_idx, item)
            
        except Exception as e:
            # Just show error in status, don't pop up dialog
            self.update_status(f"Preview error: {str(e)}", 0)
    
    def on_station_config_changed(self):
        """Handle station configuration change"""
        is_single = self.rbnSingleStation.isChecked()
        self.txtStationID.setEnabled(is_single)
    
    def on_data_format_changed(self, format_text):
        """Handle data format change"""
        # You can add format-specific adjustments here
        pass
    
    def process_data(self):
        """Main processing function"""
        # Validate inputs
        if not self.validate_inputs():
            return
        
        try:
            # Show processing dialog
            self.processing_started.emit()
            
            # Get parameters
            params = self.get_processing_parameters()
            
            # Process in chunks with progress updates
            self.process_with_progress(params)
            
        except Exception as e:
            QMessageBox.critical(self, "Processing Error", f"An error occurred:\n{str(e)}")
            self.update_status("Processing failed", 0)
        finally:
            self.processing_finished.emit()
    
    def validate_inputs(self):
        """Validate user inputs"""
        # Check Excel file
        excel_path = self.txtExcelPath.text()
        if not excel_path:
            QMessageBox.warning(self, "Validation Error", "Please select an Excel file.")
            return False
        
        if not QFile.exists(excel_path):
            QMessageBox.warning(self, "Validation Error", "Selected Excel file does not exist.")
            return False
        
        # Check output folder
        output_path = self.txtOutputPath.text()
        if not output_path:
            QMessageBox.warning(self, "Validation Error", "Please select an output folder.")
            return False
        
        # Check year range
        start_year = self.spnStartYear.value()
        end_year = self.spnEndYear.value()
        if start_year > end_year:
            QMessageBox.warning(self, "Validation Error", "Start year must be less than or equal to end year.")
            return False
        
        return True
    
    def get_processing_parameters(self):
        """Get all processing parameters"""
        params = {
            'excel_file': self.txtExcelPath.text(),
            'sheet_name': self.cmbSheet.currentText(),
            'data_format': self.cmbDataFormat.currentText(),
            'data_type': self.cmbDataType.currentText(),
            'station_config': 'single' if self.rbnSingleStation.isChecked() else 'multiple',
            'station_id': self.txtStationID.text() if self.rbnSingleStation.isChecked() else None,
            'start_year': self.spnStartYear.value(),
            'end_year': self.spnEndYear.value(),
            'output_folder': self.txtOutputPath.text(),
            'method': self.cmbMethod.currentText(),
            'max_gap': self.spnMaxGap.value(),
            'missing_threshold': self.spnMissingThreshold.value(),
            'use_neighbors': self.chkUseNeighbors.isChecked(),
            'seasonal_adjust': self.chkSeasonalAdjust.isChecked(),
            'calculate_stats': self.chkCalculateStats.isChecked(),
            'export_stats': self.chkExportStats.isChecked(),
            'gap_analysis': self.chkGapAnalysis.isChecked(),
            'export_formats': {
                'csv': self.chkExportCSV.isChecked(),
                'excel': self.chkExportExcel.isChecked(),
                'cmhyd': self.chkExportCMhyd.isChecked(),
                'swat': self.chkExportSWAT.isChecked()
            }
        }
        
        return params
    
    def process_with_progress(self, params):
        """Process data with progress updates"""
        total_steps = len(self.processing_steps)
        
        # Simulate processing (replace with actual processing)
        for i in range(total_steps):
            self.update_progress_step(i)
            self.update_status(f"Processing: {self.processing_steps[i]}", int((i / total_steps) * 100))
            
            # Simulate work
            import time
            time.sleep(0.5)  # Remove this in actual implementation
            
            # Here you would call your actual processing functions
            if i == 2:  # At gap detection step
                self.simulate_gap_detection()
            elif i == 5:  # At gap filling step
                self.simulate_gap_filling()
        
        # Complete
        self.update_progress_step(total_steps - 1, "Processing complete!")
        self.update_status("Processing complete", 100)
        
        # Show results
        self.show_results()
    
    def simulate_gap_detection(self):
        """Simulate gap detection (for demonstration)"""
        # This is just for UI demonstration
        # In real implementation, this would do actual gap detection
        import random
        
        # Simulate some missing stats
        missing_stats = {
            'summary': {
                'stations_count': 5,
                'missing_percentage': 12.5,
                'date_range': {'start': '2000-01-01', 'end': '2023-12-31'}
            },
            'by_station': {
                'Station_001': {'missing_percentage': 8.2},
                'Station_002': {'missing_percentage': 15.7},
                'Station_003': {'missing_percentage': 5.1},
                'Station_004': {'missing_percentage': 21.3},
                'Station_005': {'missing_percentage': 12.2}
            }
        }
        
        self.update_missing_stats(missing_stats)
    
    def simulate_gap_filling(self):
        """Simulate gap filling (for demonstration)"""
        # This is just for UI demonstration
        # In real implementation, this would do actual gap filling
        
        # Generate sample results
        summary_stats = {
            'total_stations': 5,
            'total_observations': 43800,
            'data_period': '2000-2023',
            'overall_mean': 45.2,
            'overall_std': 12.8
        }
        
        self.update_results_preview(summary_stats)
        
        # Generate sample statistics
        self.generate_sample_statistics()
    
    def generate_sample_statistics(self):
        """Generate sample statistics for preview"""
        import random
        
        self.stats_table.setRowCount(12)  # One for each month
        
        stations = ['Station_001', 'Station_002']
        year = 2023
        
        for month in range(1, 13):
            row = month - 1
            
            # Station
            station_item = QTableWidgetItem(stations[0] if month % 2 == 0 else stations[1])
            
            # Year
            year_item = QTableWidgetItem(str(year))
            
            # Month
            month_item = QTableWidgetItem(str(month))
            
            # Mean
            mean_val = random.uniform(30, 60)
            mean_item = QTableWidgetItem(f"{mean_val:.2f}")
            
            # Total
            total_val = random.uniform(900, 1800)
            total_item = QTableWidgetItem(f"{total_val:.0f}")
            
            # Std Dev
            std_val = random.uniform(8, 20)
            std_item = QTableWidgetItem(f"{std_val:.2f}")
            
            # Set items
            self.stats_table.setItem(row, 0, station_item)
            self.stats_table.setItem(row, 1, year_item)
            self.stats_table.setItem(row, 2, month_item)
            self.stats_table.setItem(row, 3, mean_item)
            self.stats_table.setItem(row, 4, total_item)
            self.stats_table.setItem(row, 5, std_item)
    
    def on_processing_started(self):
        """Handle processing started"""
        self.btnProcess.setEnabled(False)
        self.btnProcess.setText("Processing...")
        self.progress_bar.setVisible(True)
    
    def on_processing_finished(self):
        """Handle processing finished"""
        self.btnProcess.setEnabled(True)
        self.btnProcess.setText("▶ Process Data")
        
        # After a delay, hide progress bar
        QTimer.singleShot(2000, lambda: self.progress_bar.setVisible(False))
    
    def export_results(self):
        """Export current results"""
        if not self.results_text.toPlainText().strip():
            QMessageBox.information(self, "Export", "No results to export. Please process data first.")
            return
        
        # Get export formats
        formats = []
        if self.chkExportCSV.isChecked():
            formats.append("CSV")
        if self.chkExportExcel.isChecked():
            formats.append("Excel")
        if self.chkExportCMhyd.isChecked():
            formats.append("CMhyd")
        if self.chkExportSWAT.isChecked():
            formats.append("SWAT")
        
        if not formats:
            QMessageBox.warning(self, "Export", "No export formats selected.")
            return
        
        # In real implementation, this would save the actual data
        QMessageBox.information(
            self,
            "Export Results",
            f"Results exported successfully in the following formats:\n{', '.join(formats)}\n\n"
            f"Output folder: {self.txtOutputPath.text()}"
        )
    
    def view_detailed_statistics(self):
        """View detailed statistics dialog"""
        if self.stats_table.rowCount() == 0:
            QMessageBox.information(self, "Statistics", "No statistics available. Please process data first.")
            return
        
        # Create detailed statistics dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Detailed Statistics")
        dialog.setMinimumSize(800, 600)
        
        layout = QVBoxLayout()
        
        # Create tab widget for different statistics views
        tabs = QTabWidget()
        
        # Monthly statistics tab
        monthly_tab = QWidget()
        monthly_layout = QVBoxLayout()
        
        monthly_table = QTableWidget()
        monthly_table.setColumnCount(8)
        monthly_table.setHorizontalHeaderLabels([
            "Station", "Year", "Month", "Mean", "Total", "Std Dev", 
            "Min", "Max"
        ])
        
        # Populate with sample data
        monthly_table.setRowCount(24)  # 2 years of data
        import random
        
        for i in range(24):
            monthly_table.setItem(i, 0, QTableWidgetItem(f"Station_{i%3+1:03d}"))
            monthly_table.setItem(i, 1, QTableWidgetItem("2023"))
            monthly_table.setItem(i, 2, QTableWidgetItem(f"{(i%12)+1}"))
            monthly_table.setItem(i, 3, QTableWidgetItem(f"{random.uniform(30, 60):.2f}"))
            monthly_table.setItem(i, 4, QTableWidgetItem(f"{random.uniform(900, 1800):.0f}"))
            monthly_table.setItem(i, 5, QTableWidgetItem(f"{random.uniform(8, 20):.2f}"))
            monthly_table.setItem(i, 6, QTableWidgetItem(f"{random.uniform(10, 40):.1f}"))
            monthly_table.setItem(i, 7, QTableWidgetItem(f"{random.uniform(50, 100):.1f}"))
        
        monthly_layout.addWidget(monthly_table)
        monthly_tab.setLayout(monthly_layout)
        tabs.addTab(monthly_tab, "Monthly Statistics")
        
        # Annual statistics tab
        annual_tab = QWidget()
        annual_layout = QVBoxLayout()
        
        annual_table = QTableWidget()
        annual_table.setColumnCount(6)
        annual_table.setHorizontalHeaderLabels([
            "Station", "Year", "Annual Total", "Annual Mean", 
            "Wet Days", "Dry Days"
        ])
        
        annual_table.setRowCount(12)
        for i in range(12):
            annual_table.setItem(i, 0, QTableWidgetItem(f"Station_{i%3+1:03d}"))
            annual_table.setItem(i, 1, QTableWidgetItem(f"{2020 + i%4}"))
            annual_table.setItem(i, 2, QTableWidgetItem(f"{random.uniform(10000, 20000):.0f}"))
            annual_table.setItem(i, 3, QTableWidgetItem(f"{random.uniform(40, 55):.2f}"))
            annual_table.setItem(i, 4, QTableWidgetItem(f"{random.randint(100, 200)}"))
            annual_table.setItem(i, 5, QTableWidgetItem(f"{random.randint(165, 265)}"))
        
        annual_layout.addWidget(annual_table)
        annual_tab.setLayout(annual_layout)
        tabs.addTab(annual_tab, "Annual Statistics")
        
        layout.addWidget(tabs)
        
        # Close button
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dialog.accept)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(btn_close)
        
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        
        dialog.exec_()
    
    def show_help(self):
        """Show help information"""
        # Switch to help tab
        self.tab_widget.setCurrentIndex(3)  # Help tab index
    
    def clear_all(self):
        """Clear all inputs and results"""
        reply = QMessageBox.question(
            self,
            "Clear All",
            "Are you sure you want to clear all inputs and results?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Clear input fields
            self.txtExcelPath.clear()
            self.txtOutputPath.clear()
            self.txtStationID.clear()
            
            # Reset combo boxes
            self.cmbSheet.clear()
            self.cmbDataFormat.setCurrentIndex(0)
            self.cmbDataType.setCurrentIndex(0)
            self.cmbMethod.setCurrentIndex(0)
            
            # Reset spin boxes
            self.spnStartYear.setValue(2000)
            self.spnEndYear.setValue(2023)
            self.spnMaxGap.setValue(30)
            self.spnMissingThreshold.setValue(20)
            
            # Reset checkboxes
            self.chkUseNeighbors.setChecked(True)
            self.chkSeasonalAdjust.setChecked(True)
            self.chkCalculateStats.setChecked(True)
            self.chkExportStats.setChecked(True)
            self.chkGapAnalysis.setChecked(True)
            self.chkExportCSV.setChecked(True)
            self.chkExportExcel.setChecked(True)
            self.chkExportCMhyd.setChecked(True)
            self.chkExportSWAT.setChecked(True)
            
            # Clear results
            self.clear_results()
            
            self.update_status("All inputs cleared", 0)
    
    def show_results(self):
        """Show processing results"""
        # Switch to output tab
        self.tab_widget.setCurrentIndex(2)  # Output tab index
        
        # Show success message
        QMessageBox.information(
            self,
            "Processing Complete",
            "Data processing completed successfully!\n\n"
            "Results are available in the Output tab."
        )
    
    def closeEvent(self, event):
        """Handle dialog close event"""
        # Check if processing is running
        if not self.btnProcess.isEnabled():
            reply = QMessageBox.question(
                self,
                "Close Application",
                "Processing is still running. Are you sure you want to close?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.No:
                event.ignore()
                return
        
        # Ask for confirmation
        if self.results_text.toPlainText().strip():
            reply = QMessageBox.question(
                self,
                "Close Application",
                "You have unsaved results. Are you sure you want to close?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.No:
                event.ignore()
                return
        
        event.accept()


if __name__ == "__main__":
    # For testing the dialog standalone
    import sys
    
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    dialog = HydrologicalGapFillerDialog()
    
    # Connect signals after dialog is created
    dialog.connect_signals()
    
    dialog.show()
    sys.exit(app.exec_())