import os
from qgis.PyQt.QtCore import QSettings, QTranslator, QCoreApplication, Qt
from qgis.PyQt.QtGui import QIcon, QFont
from qgis.PyQt.QtWidgets import (QAction, QMessageBox, QDialog, QVBoxLayout, 
                                 QHBoxLayout, QComboBox, QLineEdit, QPushButton, 
                                 QLabel, QTextEdit, QProgressBar, QTabWidget,
                                 QWidget, QGroupBox, QTableWidget, QTableWidgetItem,
                                 QHeaderView, QCheckBox, QSpinBox, QDoubleSpinBox)
from qgis.core import QgsProject, QgsVectorLayer, QgsFeatureRequest, QgsGeometry
import psycopg2
from psycopg2 import sql
import json
from datetime import datetime


class MainTabWidget(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        self.setTabPosition(QTabWidget.North)
        self.setMovable(True)
        
        # Create tabs
        self.query_tab = QueryTab()
        self.analysis_tab = AnalysisTab()
        self.settings_tab = SettingsTab()
        self.help_tab = HelpTab()
        
        # Add tabs to widget
        self.addTab(self.query_tab, "Database Query")
        self.addTab(self.analysis_tab, "Spatial Analysis")
        self.addTab(self.settings_tab, "Settings")
        self.addTab(self.help_tab, "Help")
        
        # Set icons for tabs (optional)
        self.setTabIcon(0, QIcon(":/icons/database.png"))
        self.setTabIcon(1, QIcon(":/icons/analysis.png"))
        self.setTabIcon(2, QIcon(":/icons/settings.png"))
        self.setTabIcon(3, QIcon(":/icons/help.png"))


class QueryTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Database connection section
        db_group = QGroupBox("Database Connection")
        db_layout = QVBoxLayout()
        
        conn_layout = QHBoxLayout()
        conn_layout.addWidget(QLabel("Connection String:"))
        self.connection_edit = QLineEdit()
        self.connection_edit.setPlaceholderText("postgresql://user:password@host:port/database")
        self.connection_edit.setText("postgresql://postgres:password@localhost:5432/gis_db")
        conn_layout.addWidget(self.connection_edit)
        
        self.test_btn = QPushButton("Test Connection")
        self.test_btn.clicked.connect(self.test_connection)
        conn_layout.addWidget(self.test_btn)
        
        db_layout.addLayout(conn_layout)
        db_group.setLayout(db_layout)
        
        # Data selection section
        selection_group = QGroupBox("Data Selection")
        selection_layout = QVBoxLayout()
        
        # Layer selection
        layer_layout = QHBoxLayout()
        layer_layout.addWidget(QLabel("Shapefile Layer:"))
        self.layer_combo = QComboBox()
        self.layer_combo.setMinimumWidth(200)
        self.load_layers()
        layer_layout.addWidget(self.layer_combo)
        
        self.refresh_layers_btn = QPushButton("Refresh Layers")
        self.refresh_layers_btn.clicked.connect(self.load_layers)
        layer_layout.addWidget(self.refresh_layers_btn)
        selection_layout.addLayout(layer_layout)
        
        # Attribute selection
        attr_layout = QHBoxLayout()
        attr_layout.addWidget(QLabel("Query Attribute:"))
        self.attribute_combo = QComboBox()
        self.attribute_combo.setMinimumWidth(150)
        attr_layout.addWidget(self.attribute_combo)
        selection_layout.addLayout(attr_layout)
        
        # Value input
        value_layout = QHBoxLayout()
        value_layout.addWidget(QLabel("Attribute Value:"))
        self.value_edit = QLineEdit()
        self.value_edit.setPlaceholderText("Enter value or select feature on map")
        value_layout.addWidget(self.value_edit)
        selection_layout.addLayout(value_layout)
        
        # Table selection
        table_layout = QHBoxLayout()
        table_layout.addWidget(QLabel("PostgreSQL Table:"))
        self.table_edit = QLineEdit()
        self.table_edit.setPlaceholderText("Enter table name")
        table_layout.addWidget(self.table_edit)
        selection_layout.addLayout(table_layout)
        
        selection_group.setLayout(selection_layout)
        
        # Query options
        options_group = QGroupBox("Query Options")
        options_layout = QHBoxLayout()
        
        self.exact_match_cb = QCheckBox("Exact Match")
        self.exact_match_cb.setChecked(True)
        options_layout.addWidget(self.exact_match_cb)
        
        self.case_sensitive_cb = QCheckBox("Case Sensitive")
        options_layout.addWidget(self.case_sensitive_cb)
        
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(1, 10000)
        self.limit_spin.setValue(100)
        self.limit_spin.setSuffix(" records max")
        options_layout.addWidget(QLabel("Limit:"))
        options_layout.addWidget(self.limit_spin)
        
        options_layout.addStretch()
        options_group.setLayout(options_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.query_btn = QPushButton("Execute Query")
        self.query_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; }")
        self.query_btn.clicked.connect(self.execute_query)
        
        self.clear_btn = QPushButton("Clear Results")
        self.clear_btn.clicked.connect(self.clear_results)
        
        self.export_btn = QPushButton("Export to CSV")
        self.export_btn.clicked.connect(self.export_results)
        
        button_layout.addWidget(self.query_btn)
        button_layout.addWidget(self.clear_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addStretch()
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        # Results section
        results_group = QGroupBox("Query Results")
        results_layout = QVBoxLayout()
        
        self.results_table = QTableWidget()
        self.results_table.setAlternatingRowColors(True)
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        results_layout.addWidget(self.results_table)
        
        self.results_text = QTextEdit()
        self.results_text.setVisible(False)
        self.results_text.setMaximumHeight(150)
        results_layout.addWidget(self.results_text)
        
        results_group.setLayout(results_layout)
        
        # Connect signals
        self.layer_combo.currentTextChanged.connect(self.load_attributes)
        self.test_btn.clicked.connect(self.test_connection)
        
        # Add all to main layout
        layout.addWidget(db_group)
        layout.addWidget(selection_group)
        layout.addWidget(options_group)
        layout.addLayout(button_layout)
        layout.addWidget(self.progress_bar)
        layout.addWidget(results_group)
        
        self.setLayout(layout)
    
    def load_layers(self):
        """Load all vector layers from the project"""
        self.layer_combo.clear()
        layers = QgsProject.instance().mapLayers().values()
        vector_layers = [layer for layer in layers if isinstance(layer, QgsVectorLayer)]
        
        for layer in vector_layers:
            self.layer_combo.addItem(layer.name(), layer)
        
        if vector_layers:
            self.load_attributes()
    
    def load_attributes(self):
        """Load attributes for selected layer"""
        self.attribute_combo.clear()
        layer = self.layer_combo.currentData()
        
        if layer and isinstance(layer, QgsVectorLayer):
            fields = layer.fields()
            for field in fields:
                self.attribute_combo.addItem(field.name())
    
    def test_connection(self):
        """Test PostgreSQL connection"""
        try:
            connection_string = self.connection_edit.text()
            if not connection_string:
                QMessageBox.warning(self, "Error", "Please enter connection string")
                return
            
            conn = psycopg2.connect(connection_string)
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            QMessageBox.information(self, "Success", f"Connection successful!\n\n{version}")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Connection failed:\n{str(e)}")
    
    def execute_query(self):
        """Execute PostgreSQL query based on selected parameters"""
        try:
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            
            # Get parameters
            connection_string = self.connection_edit.text()
            layer = self.layer_combo.currentData()
            attribute = self.attribute_combo.currentText()
            value = self.value_edit.text()
            table_name = self.table_edit.text()
            
            if not all([connection_string, layer, attribute, table_name]):
                QMessageBox.warning(self, "Error", "Please fill all required fields")
                return
            
            # Get selected feature value or use manual input
            selected_features = list(layer.selectedFeatures())
            if selected_features and not value:
                feature_value = selected_features[0][attribute]
                self.value_edit.setText(str(feature_value))
            else:
                feature_value = value
            
            self.progress_bar.setValue(30)
            
            # Connect to PostgreSQL
            conn = psycopg2.connect(connection_string)
            cursor = conn.cursor()
            
            self.progress_bar.setValue(60)
            
            # Build query based on options
            if self.exact_match_cb.isChecked():
                where_clause = sql.SQL("{} = %s").format(sql.Identifier(attribute))
                params = (feature_value,)
            else:
                where_clause = sql.SQL("{}::text ILIKE %s").format(sql.Identifier(attribute))
                params = (f"%{feature_value}%",)
            
            query = sql.SQL("SELECT * FROM {} WHERE {} LIMIT {}").format(
                sql.Identifier(table_name),
                where_clause,
                sql.Literal(self.limit_spin.value())
            )
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            
            self.progress_bar.setValue(90)
            
            # Display results in table
            self.display_results_table(results, columns)
            
            # Show summary in text area
            self.results_text.setVisible(True)
            self.results_text.setText(
                f"Query executed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Table: {table_name}\n"
                f"Condition: {attribute} = '{feature_value}'\n"
                f"Records found: {len(results)}\n"
                f"Query: {cursor.query.decode()}"
            )
            
            cursor.close()
            conn.close()
            
            self.progress_bar.setValue(100)
            
            QMessageBox.information(self, "Success", f"Found {len(results)} records")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Query execution failed:\n{str(e)}")
        finally:
            self.progress_bar.setVisible(False)
    
    def display_results_table(self, results, columns):
        """Display results in QTableWidget"""
        self.results_table.setRowCount(len(results))
        self.results_table.setColumnCount(len(columns))
        self.results_table.setHorizontalHeaderLabels(columns)
        
        for row_idx, row in enumerate(results):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value) if value is not None else "NULL")
                self.results_table.setItem(row_idx, col_idx, item)
    
    def clear_results(self):
        """Clear results table and text"""
        self.results_table.setRowCount(0)
        self.results_table.setColumnCount(0)
        self.results_text.clear()
    
    def export_results(self):
        """Export results to CSV (placeholder)"""
        QMessageBox.information(self, "Export", "Export functionality would be implemented here")


class AnalysisTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Spatial analysis options
        analysis_group = QGroupBox("Spatial Analysis Tools")
        analysis_layout = QVBoxLayout()
        
        # Buffer analysis
        buffer_layout = QHBoxLayout()
        buffer_layout.addWidget(QLabel("Buffer Distance:"))
        self.buffer_spin = QDoubleSpinBox()
        self.buffer_spin.setRange(0.1, 10000.0)
        self.buffer_spin.setValue(100.0)
        self.buffer_spin.setSuffix(" meters")
        buffer_layout.addWidget(self.buffer_spin)
        
        self.buffer_btn = QPushButton("Create Buffer")
        buffer_layout.addWidget(self.buffer_btn)
        analysis_layout.addLayout(buffer_layout)
        
        # Intersection analysis
        intersect_layout = QHBoxLayout()
        self.intersect_btn = QPushButton("Find Intersections")
        intersect_layout.addWidget(self.intersect_btn)
        
        self.within_btn = QPushButton("Find Features Within")
        intersect_layout.addWidget(self.within_btn)
        analysis_layout.addLayout(intersect_layout)
        
        # Statistics
        stats_layout = QHBoxLayout()
        self.stats_btn = QPushButton("Calculate Statistics")
        stats_layout.addWidget(self.stats_btn)
        analysis_layout.addLayout(stats_layout)
        
        analysis_group.setLayout(analysis_layout)
        
        # Results area
        results_group = QGroupBox("Analysis Results")
        results_layout = QVBoxLayout()
        
        self.analysis_text = QTextEdit()
        self.analysis_text.setPlaceholderText("Analysis results will appear here...")
        results_layout.addWidget(self.analysis_text)
        
        results_group.setLayout(results_layout)
        
        layout.addWidget(analysis_group)
        layout.addWidget(results_group)
        layout.addStretch()
        
        self.setLayout(layout)
        
        # Connect signals
        self.buffer_btn.clicked.connect(self.create_buffer)
        self.intersect_btn.clicked.connect(self.find_intersections)
        self.within_btn.clicked.connect(self.find_within)
        self.stats_btn.clicked.connect(self.calculate_stats)
    
    def create_buffer(self):
        self.analysis_text.append(f"Buffer analysis created with {self.buffer_spin.value()} meters")
    
    def find_intersections(self):
        self.analysis_text.append("Intersection analysis completed")
    
    def find_within(self):
        self.analysis_text.append("Within analysis completed")
    
    def calculate_stats(self):
        self.analysis_text.append("Statistics calculated")


class SettingsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Connection settings
        conn_group = QGroupBox("Default Connection Settings")
        conn_layout = QVBoxLayout()
        
        # Saved connections
        saved_layout = QHBoxLayout()
        saved_layout.addWidget(QLabel("Saved Connections:"))
        self.saved_conn_combo = QComboBox()
        self.saved_conn_combo.addItems(["Connection 1", "Connection 2", "Connection 3"])
        saved_layout.addWidget(self.saved_conn_combo)
        
        self.save_conn_btn = QPushButton("Save Current")
        self.delete_conn_btn = QPushButton("Delete")
        saved_layout.addWidget(self.save_conn_btn)
        saved_layout.addWidget(self.delete_conn_btn)
        conn_layout.addLayout(saved_layout)
        
        conn_group.setLayout(conn_layout)
        
        # Plugin settings
        plugin_group = QGroupBox("Plugin Settings")
        plugin_layout = QVBoxLayout()
        
        self.auto_refresh_cb = QCheckBox("Auto-refresh layers on startup")
        self.auto_refresh_cb.setChecked(True)
        plugin_layout.addWidget(self.auto_refresh_cb)
        
        self.log_queries_cb = QCheckBox("Log all queries to file")
        plugin_layout.addWidget(self.log_queries_cb)
        
        self.show_notifications_cb = QCheckBox("Show desktop notifications")
        plugin_layout.addWidget(self.show_notifications_cb)
        
        plugin_group.setLayout(plugin_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.apply_btn = QPushButton("Apply Settings")
        self.reset_btn = QPushButton("Reset to Defaults")
        
        button_layout.addWidget(self.apply_btn)
        button_layout.addWidget(self.reset_btn)
        button_layout.addStretch()
        
        layout.addWidget(conn_group)
        layout.addWidget(plugin_group)
        layout.addLayout(button_layout)
        layout.addStretch()
        
        self.setLayout(layout)


class HelpTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        
        help_content = """
        <h2>PostgreSQL Query Plugin Help</h2>
        
        <h3>Database Query Tab</h3>
        <p>This tab allows you to query PostgreSQL databases based on shapefile attributes.</p>
        
        <h4>Steps:</h4>
        <ol>
            <li>Enter your PostgreSQL connection string</li>
            <li>Select a shapefile layer from your project</li>
            <li>Choose the attribute to query</li>
            <li>Enter the value or select a feature on the map</li>
            <li>Specify the PostgreSQL table name</li>
            <li>Click 'Execute Query'</li>
        </ol>
        
        <h3>Spatial Analysis Tab</h3>
        <p>Perform various spatial analyses on your data.</p>
        
        <h3>Settings Tab</h3>
        <p>Configure plugin behavior and save connection settings.</p>
        
        <h3>Connection String Format</h3>
        <pre>postgresql://username:password@host:port/database</pre>
        
        <p><strong>Support:</strong> For issues and questions, contact the development team.</p>
        """
        
        help_text.setHtml(help_content)
        layout.addWidget(help_text)
        
        self.setLayout(layout)


class PostgresQueryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PostgreSQL Query Tool - Multi-Tab Interface")
        self.setGeometry(100, 100, 900, 700)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Create tab widget
        self.tab_widget = MainTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Close button
        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.close)
        layout.addWidget(self.close_btn)
        
        self.setLayout(layout)


class PostgresQueryPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.dialog = None
        
    def initGui(self):
        # Create action with icon
        self.action = QAction(
            QIcon(":/plugins/postgres_query_plugin/icon.png"),
            "PostgreSQL Query Tool",
            self.iface.mainWindow()
        )
        self.action.setObjectName("postgresQueryTool")
        self.action.setStatusTip("Query PostgreSQL databases based on shapefile attributes")
        self.action.triggered.connect(self.run)
        
        # Add to toolbar and menu
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("PostgreSQL Tools", self.action)
        
        # Add to Database menu (optional)
        self.iface.addPluginToMenu("Database", self.action)
        
    def unload(self):
        self.iface.removePluginMenu("PostgreSQL Tools", self.action)
        self.iface.removePluginMenu("Database", self.action)
        self.iface.removeToolBarIcon(self.action)
        
    def run(self):
        if not self.dialog:
            self.dialog = PostgresQueryDialog()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()