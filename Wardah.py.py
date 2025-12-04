import sys
import numpy as np
import os
import vtk
import time
from PyQt5 import QtWidgets, QtCore, QtGui
from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from vtk.util.colors import cornflower # Fixed color import
from MainWindowVTKBlender1 import MainWindow
from PyQt5 import QtWidgets, QtCore, QtGui
import os

class SilentVTKLogger(vtk.vtkOutputWindow):
    def DisplayText(self, text):
        if "WARN" in text or "unexpected data at end of line" in text:
            return
        print("VTK:", text.strip())

vtk.vtkOutputWindow.SetInstance(SilentVTKLogger())

class SplashScreen(QtWidgets.QSplashScreen):
    def __init__(self, icon_path=None):
        # Create splash screen size
        width, height = 500, 400
        pixmap = QtGui.QPixmap(width, height)
        pixmap.fill(QtGui.QColor(35, 35, 35))  # Dark background
        
        super().__init__(pixmap)
        
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint)
        self.setEnabled(False)
        
        # Progress properties
        self.progress = 0
        self.progress_max = 100
        self.status_message = "Initializing..."
        
        # Load the icon file
        self.icon = self.load_icon(icon_path)
        
    def load_icon(self, icon_path):
        """Load icon from file, fallback to generated icon if file not found"""
        if icon_path and os.path.exists(icon_path):
            try:
                icon = QtGui.QPixmap(icon_path)
                if not icon.isNull():
                    # Scale to appropriate size
                    return icon.scaled(120, 120, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
            except Exception as e:
                print(f"Could not load icon: {e}")
        
        # Fallback: create a simple icon
        return self.create_fallback_icon()
    
    def create_fallback_icon(self):
        """Create a fallback icon if file loading fails"""
        icon_size = 120
        icon_pixmap = QtGui.QPixmap(icon_size, icon_size)
        icon_pixmap.fill(QtCore.Qt.transparent)
        
        painter = QtGui.QPainter(icon_pixmap)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        
        # Draw a simple 3D cube
        painter.setBrush(QtGui.QBrush(QtGui.QColor(255, 165, 0)))
        painter.setPen(QtGui.QPen(QtGui.QColor(200, 120, 0), 3))
        painter.drawRect(20, 20, 80, 80)
        
        painter.setBrush(QtGui.QBrush(QtGui.QColor(255, 200, 100)))
        painter.drawPolygon(QtGui.QPolygon([
            QtCore.QPoint(20, 20), 
            QtCore.QPoint(40, 0), 
            QtCore.QPoint(120, 0), 
            QtCore.QPoint(100, 20)
        ]))
        
        painter.setBrush(QtGui.QBrush(QtGui.QColor(200, 120, 0)))
        painter.drawPolygon(QtGui.QPolygon([
            QtCore.QPoint(100, 20), 
            QtCore.QPoint(120, 0), 
            QtCore.QPoint(120, 80), 
            QtCore.QPoint(100, 100)
        ]))
        
        painter.end()
        return icon_pixmap
        
    def drawContents(self, painter):
        # Draw background with gradient
        gradient = QtGui.QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QtGui.QColor(45, 45, 45))
        gradient.setColorAt(1, QtGui.QColor(30, 30, 30))
        painter.fillRect(self.rect(), QtGui.QBrush(gradient))
        
        # Draw border
        painter.setPen(QtGui.QColor(80, 80, 80))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        
        # Draw icon in the center
        if self.icon and not self.icon.isNull():
            icon_x = (self.width() - self.icon.width()) // 2
            icon_y = 60
            painter.drawPixmap(icon_x, icon_y, self.icon)
        
        # Draw title
        painter.setPen(QtGui.QColor(255, 165, 0))  # Orange
        painter.setFont(QtGui.QFont("Futura", 24, QtGui.QFont.Bold))
        painter.drawText(self.rect().adjusted(0, -5, 0, 0), QtCore.Qt.AlignCenter, "VTK BLENDER\n")
        
        # Draw subtitle
        painter.setPen(QtGui.QColor(200, 200, 200))
        painter.setFont(QtGui.QFont("Montserrat", 12))
        painter.drawText(self.rect().adjusted(0, 30, 0, 0), QtCore.Qt.AlignCenter, "\n3D Modeling & Visualization")
        
        # Draw progress bar background
        progress_rect = QtCore.QRect(50, 260, 400, 20)
        painter.setPen(QtGui.QColor(80, 80, 80))
        painter.setBrush(QtGui.QColor(60, 60, 60))
        painter.drawRoundedRect(progress_rect, 5, 5)
        
        # Draw progress bar fill
        if self.progress_max > 0:
            progress_width = int(400 * (self.progress / self.progress_max))
            if progress_width > 0:
                progress_fill_rect = QtCore.QRect(50, 260, progress_width, 20)
                
                # Gradient for progress bar
                progress_gradient = QtGui.QLinearGradient(50, 260, 50 + progress_width, 280)
                progress_gradient.setColorAt(0, QtGui.QColor(255, 165, 0))
                progress_gradient.setColorAt(1, QtGui.QColor(255, 200, 100))
                
                painter.setBrush(QtGui.QBrush(progress_gradient))
                painter.setPen(QtCore.Qt.NoPen)
                painter.drawRoundedRect(progress_fill_rect, 5, 5)
        
        # Draw progress percentage
        painter.setPen(QtGui.QColor(255, 255, 255))
        painter.setFont(QtGui.QFont("Arial", 10, QtGui.QFont.Bold))
        painter.drawText(progress_rect, QtCore.Qt.AlignCenter, f"{self.progress}%")
        
        # Draw status message
        painter.setPen(QtGui.QColor(180, 180, 180))
        painter.setFont(QtGui.QFont("Arial", 9))
        painter.drawText(self.rect().adjusted(0, 290, 0, 0), QtCore.Qt.AlignCenter, self.status_message)
        
        # Draw version info
        painter.setPen(QtGui.QColor(120, 120, 120))
        painter.setFont(QtGui.QFont("Arial", 8))
        painter.drawText(self.rect().adjusted(10, -10, -10, 0), QtCore.Qt.AlignBottom | QtCore.Qt.AlignRight, "v1.0")
    
    def set_progress(self, value, message="Loading..."):
        self.progress = value
        self.status_message = message
        self.repaint()  # Force redraw
        QtWidgets.QApplication.processEvents()  # Process events to update UI

def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Path to your icon file - UPDATE THIS PATH
    icon_path = r"C:\Users\Wardah\Documents\vtk2026\Blender_icon.png"  # Change this to your actual icon file path
    # Examples: "icon.png", "assets/icon.jpg", "C:/path/to/your/icon.png"
    
    # Create splash screen with your icon
    splash = SplashScreen(icon_path)
    splash.show()
    
    # Process events to make sure splash screen is displayed
    app.processEvents()
    
    # Simulate loading process with progress updates
    splash.set_progress(0, "Initializing application...")
    time.sleep(0.3)
    
    splash.set_progress(15, "Loading core components...")
    time.sleep(0.3)
    
    splash.set_progress(30, "Initializing VTK engine...")
    time.sleep(0.4)
    
    splash.set_progress(45, "Setting up 3D rendering pipeline...")
    time.sleep(0.4)
    
    splash.set_progress(60, "Loading user interface...")
    time.sleep(0.3)
    
    splash.set_progress(75, "Initializing scene management...")
    time.sleep(0.3)
    
    # Create main window
    splash.set_progress(90, "Creating main window...")
    window = MainWindow()
    
    splash.set_progress(100, "Ready!")
    time.sleep(0.5)
    
    # Close splash screen and show main window
    splash.finish(window)
    window.show()
    
    
    
 
    ("\n Application Ready - Interactive Controls:")
    print(" - Tool panel (left); Click the shape buttons in the Tools panel to add objects")
    print(" - Properties/Material/Function Params Panel (Right): Use the Properties panel to transform and modify objects")
    print(" - Color Menu: Change object color from QColor box")
    print(" - Mouse Controls: Rotate, Zoom, Pan the 3D view")
    print(" - File Menu: Exit application (Ctrl+Q)")
    print(" - Current: White Sphere on Black background") 
    print(" - Click on objects in the 3D view to select them")
    print(" - Use the Scene Outline panel to manage objects")
    print(" - Use File > Export STL to save your models")
    print(" - Check the console for debug information")
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
    
