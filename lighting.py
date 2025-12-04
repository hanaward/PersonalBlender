import sys
import vtk
from PyQt5 import QtWidgets, QtCore, QtGui

class LightingControls:
    """Simple lighting controls that work like Tutorial 5"""
    
    def __init__(self, vtk_app):
        self.vtk_app = vtk_app
        self.renderer = vtk_app.renderer
        
    def move_light(self, position):
        """Move light source around object - exactly like Tutorial 5"""
        try:
            # Use the vtk_app's move_light method if available
            if hasattr(self.vtk_app, 'move_light'):
                self.vtk_app.move_light(position)
            else:
                # Fallback: access the main light directly from vtk_app
                if hasattr(self.vtk_app, 'main_light'):
                    x, y, z = position
                    self.vtk_app.main_light.SetPosition(x, y, z)
                    
                    # Force render update
                    if hasattr(self.vtk_app, 'render_all'):
                        self.vtk_app.render_all()
                    elif hasattr(self.vtk_app, 'window'):
                        self.vtk_app.window.Render()
                        
                    print(f"✓ Light moved to position: ({x:.1f}, {y:.1f}, {z:.1f})")
                else:
                    print("❌ No light found to move")
                
        except Exception as e:
            print(f"❌ Error moving light: {e}")

    def set_light_color(self, color):
        """Set light color - simplified version"""
        try:
            r, g, b = color
            # Access light through vtk_app
            if hasattr(self.vtk_app, 'main_light'):
                self.vtk_app.main_light.SetColor(r, g, b)
                
                # Force render update
                if hasattr(self.vtk_app, 'render_all'):
                    self.vtk_app.render_all()
                elif hasattr(self.vtk_app, 'window'):
                    self.vtk_app.window.Render()
                    
                print(f"✓ Light color changed to: ({r:.2f}, {g:.2f}, {b:.2f})")
            else:
                print("❌ No light found to change color")
        except Exception as e:
            print(f"❌ Error changing light color: {e}")
    
    def set_light_intensity(self, intensity):
        """Set light intensity - simplified version"""
        try:
            if hasattr(self.vtk_app, 'main_light'):
                self.vtk_app.main_light.SetIntensity(intensity)
                
                # Force render update
                if hasattr(self.vtk_app, 'render_all'):
                    self.vtk_app.render_all()
                elif hasattr(self.vtk_app, 'window'):
                    self.vtk_app.window.Render()
                    
                print(f"✓ Light intensity changed to: {intensity:.2f}")
            else:
                print("❌ No light found to change intensity")
        except Exception as e:
            print(f"❌ Error changing light intensity: {e}")
    
    def reset_lighting(self):
        """Reset lighting to Tutorial 5 defaults"""
        print("Resetting lighting to Tutorial 5 defaults...")
        self.move_light((0, 0, 1))  # Reset to default position
        self.set_light_color((1.0, 1.0, 1.0))
        self.set_light_intensity(1.0)


class LightingTab(QtWidgets.QWidget):
    """Lighting control tab matching Tutorial 5 functionality"""

    
    def __init__(self, lighting_controls, parent=None):
        super().__init__(parent)
        self.lighting_controls = lighting_controls
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the lighting tab UI"""
        self.setStyleSheet("""
            QLabel { color: #000000; }
            QGroupBox { 
                color: #000000;
                font-weight: bold;
                border: 1px solid #404040;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                color: #000000;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #505050;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #505050;
            }
            QSlider::groove:horizontal {
                border: 1px solid #999999;
                height: 8px;
                background: #404040;
                margin: 2px 0;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 1px solid #5c5c5c;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
            QDoubleSpinBox {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #505050;
                padding: 5px;
            }
        """)
        
        layout = QtWidgets.QVBoxLayout(self)
        
        # Light Position Section (like Tutorial 5)
        light_position_group = QtWidgets.QGroupBox("Light Position (Tutorial 5 Style)")
        light_position_layout = QtWidgets.QVBoxLayout(light_position_group)
        
        # Light position buttons exactly like Tutorial 5
        lights = {
            "Left": (-1, 0, 0),
            "Right": (1, 0, 0),
            "Top": (0, 1, 0),
            "Bottom": (0, -1, 0),
            "Front": (0, 0, 1),
            "Back": (0, 0, -1),
        }

        for name, pos in lights.items():
            btn = QtWidgets.QPushButton(name)
            btn.clicked.connect(lambda checked, p=pos: self.lighting_controls.move_light(p))
            light_position_layout.addWidget(btn)
        
        layout.addWidget(light_position_group)
        
        # Light Properties Section
        light_props_group = QtWidgets.QGroupBox("Light Properties")
        light_props_layout = QtWidgets.QFormLayout(light_props_group)
        
        # Light Color
        color_layout = QtWidgets.QHBoxLayout()
        self.light_color_btn = QtWidgets.QPushButton("Choose Light Color")
        self.light_color_btn.clicked.connect(self.choose_light_color)
        self.light_color_btn.setStyleSheet("background-color: white; border: 1px solid #505050; color: black;")
        self.color_preview = QtWidgets.QLabel()
        self.color_preview.setFixedSize(20, 20)
        self.color_preview.setStyleSheet("background-color: white; border: 1px solid #505050;")
        
        color_layout.addWidget(self.light_color_btn)
        color_layout.addWidget(self.color_preview)
        color_layout.addStretch()
        
        light_props_layout.addRow("Light Color:", color_layout)
        
        # Light Intensity
        intensity_layout = QtWidgets.QHBoxLayout()
        self.light_intensity_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.light_intensity_slider.setRange(0, 100)
        self.light_intensity_slider.setValue(100)
        self.light_intensity_slider.valueChanged.connect(self.on_light_intensity_changed)
        
        self.light_intensity_label = QtWidgets.QLabel("1.00")
        self.light_intensity_label.setFixedWidth(30)
        self.light_intensity_label.setStyleSheet("color: #000000;")
        
        intensity_layout.addWidget(self.light_intensity_slider)
        intensity_layout.addWidget(self.light_intensity_label)
        
        light_props_layout.addRow("Intensity:", intensity_layout)
        
        layout.addWidget(light_props_group)
        
        # Reset buttons
        reset_group = QtWidgets.QGroupBox("Lighting Controls")
        reset_layout = QtWidgets.QVBoxLayout(reset_group)
        
        reset_light_btn = QtWidgets.QPushButton("Reset Lighting to Default")
        reset_light_btn.clicked.connect(self.reset_lighting)
        reset_light_btn.setStyleSheet("""
            QPushButton {
                background-color: #ff6b6b;
                color: white;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #ff5252;
            }
        """)
        reset_layout.addWidget(reset_light_btn)
        
        layout.addWidget(reset_group)
        layout.addStretch()
    
    def choose_light_color(self):
        """Choose light color"""
        color = QtWidgets.QColorDialog.getColor()
        if color.isValid():
            rgb = color.getRgbF()[:3]
            self.lighting_controls.set_light_color(rgb)
            self.color_preview.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #505050;")
    
    def on_light_intensity_changed(self):
        """Handle light intensity changes"""
        intensity = self.light_intensity_slider.value() / 100.0
        self.light_intensity_label.setText(f"{intensity:.2f}")
        self.lighting_controls.set_light_intensity(intensity)
    
    def reset_lighting(self):
        """Reset lighting to default values"""
        # Reset UI controls
        self.light_intensity_slider.setValue(100)
        self.light_intensity_label.setText("1.00")
        
        # Reset color preview
        self.color_preview.setStyleSheet("background-color: white; border: 1px solid #505050;")
        
        # Reset lighting controls
        self.lighting_controls.reset_lighting()