import os
from qgis.core import (
    QgsProject, QgsVectorLayer, QgsSymbol, QgsSingleSymbolRenderer
)
from PyQt5.QtGui import QColor

# Run this inside the QGIS Python Console
BASE_DIR = '/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM'
NBSOS_DIR = os.path.join(BASE_DIR, 'NBSOS')
OUTPUT_DIR = os.path.join(BASE_DIR, 'OUTPUT')

def add_layer(path, name, color, is_line=False):
    layer = QgsVectorLayer(path, name, "ogr")
    if not layer.isValid():
        print(f"Failed to load {name} at {path}")
        return None
        
    symbol = QgsSymbol.defaultSymbol(layer.geometryType())
    symbol.setColor(QColor(color))
    
    if is_line:
        symbol.setWidth(1.5)
        
    renderer = QgsSingleSymbolRenderer(symbol)
    layer.setRenderer(renderer)
    
    QgsProject.instance().addMapLayer(layer)
    print(f"Loaded {name}")
    return layer

def setup_nbsos_workspace():
    # 1. Load Subcounties
    add_layer(os.path.join(OUTPUT_DIR, 'garissa_subcounties.geojson'), 'Subcounties', '#cccccc')
    
    # 2. Load Flood Events
    add_layer(os.path.join(OUTPUT_DIR, 'flood_events.geojson'), 'Flood Extent', '#0066ff')
    
    # 3. Load Laghas
    add_layer(os.path.join(NBSOS_DIR, 'laghas.geojson'), 'Laghas (Seasonal Rivers)', '#00ffcc', is_line=True)
    
    # 4. Load Proposed Dams
    add_layer(os.path.join(NBSOS_DIR, 'proposed_dams.geojson'), 'Proposed NBS Dams', '#ff00ff')
    
    # 5. Load Schools
    add_layer(os.path.join(OUTPUT_DIR, 'schools_risk_assessed.geojson'), 'Vulnerable Schools', '#ffff00')
    
    print("NBSOS Workspace Setup Complete!")

if __name__ == '__main__':
    setup_nbsos_workspace()
