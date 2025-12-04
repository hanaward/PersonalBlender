# camera_controls.py
import vtk
from PyQt5 import QtWidgets, QtGui, QtCore

class CameraControls:
    """Provides UI and functionality for modifying camera settings."""

    def __init__(self, main_window):
        """
        main_window: instance of your MainWindow (uses get_current_vtk_app())
        """
        self.main_window = main_window
        # Don't store vtk_app here - get it dynamically from main_window

    def get_current_vtk_app(self):
        """Get the current VTK app from main window"""
        return self.main_window.get_current_vtk_app()

    def create_camera_tab(self):
        """Create camera settings tab"""
        tab = QtWidgets.QWidget()

        # Light theme styling for visibility
        tab.setStyleSheet("""
            QWidget {
                background-color: #f0f0f0;
                color: black;
            }
            QGroupBox {
                color: black;
                font-weight: bold;
                border: 1px solid #888;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                color: black;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLabel {
                color: black;
                font-weight: bold;
            }
            QPushButton {
                background-color: #d0d0d0;
                color: black;
                border: 1px solid #808080;
                padding: 6px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #c0c0c0;
            }
            QComboBox, QDoubleSpinBox {
                background-color: white;
                color: black;
                border: 1px solid #a0a0a0;
            }
        """)

        layout = QtWidgets.QVBoxLayout(tab)

        # --- Camera Position ---
        pos_group = QtWidgets.QGroupBox("Camera Position")
        pos_layout = QtWidgets.QGridLayout(pos_group)
        self.cam_pos_x = QtWidgets.QDoubleSpinBox()
        self.cam_pos_x.setRange(-100, 100)
        self.cam_pos_y = QtWidgets.QDoubleSpinBox()
        self.cam_pos_y.setRange(-100, 100)
        self.cam_pos_z = QtWidgets.QDoubleSpinBox()
        self.cam_pos_z.setRange(-100, 100)
        pos_layout.addWidget(QtWidgets.QLabel("X:"), 0, 0)
        pos_layout.addWidget(self.cam_pos_x, 0, 1)
        pos_layout.addWidget(QtWidgets.QLabel("Y:"), 1, 0)
        pos_layout.addWidget(self.cam_pos_y, 1, 1)
        pos_layout.addWidget(QtWidgets.QLabel("Z:"), 2, 0)
        pos_layout.addWidget(self.cam_pos_z, 2, 1)
        layout.addWidget(pos_group)

        # --- Focal Point ---
        focal_group = QtWidgets.QGroupBox("Focal Point")
        focal_layout = QtWidgets.QGridLayout(focal_group)
        self.cam_focal_x = QtWidgets.QDoubleSpinBox()
        self.cam_focal_x.setRange(-100, 100)
        self.cam_focal_y = QtWidgets.QDoubleSpinBox()
        self.cam_focal_y.setRange(-100, 100)
        self.cam_focal_z = QtWidgets.QDoubleSpinBox()
        self.cam_focal_z.setRange(-100, 100)
        focal_layout.addWidget(QtWidgets.QLabel("X:"), 0, 0)
        focal_layout.addWidget(self.cam_focal_x, 0, 1)
        focal_layout.addWidget(QtWidgets.QLabel("Y:"), 1, 0)
        focal_layout.addWidget(self.cam_focal_y, 1, 1)
        focal_layout.addWidget(QtWidgets.QLabel("Z:"), 2, 0)
        focal_layout.addWidget(self.cam_focal_z, 2, 1)
        layout.addWidget(focal_group)

        # --- View Angle ---
        angle_layout = QtWidgets.QHBoxLayout()
        angle_layout.addWidget(QtWidgets.QLabel("View Angle (°):"))
        self.cam_angle = QtWidgets.QDoubleSpinBox()
        self.cam_angle.setRange(1, 120)
        self.cam_angle.setValue(30)
        angle_layout.addWidget(self.cam_angle)
        layout.addLayout(angle_layout)

        # --- Parallel Scale (Zoom) ---
        scale_layout = QtWidgets.QHBoxLayout()
        scale_layout.addWidget(QtWidgets.QLabel("Parallel Scale (Zoom):"))
        self.cam_scale = QtWidgets.QDoubleSpinBox()
        self.cam_scale.setRange(0.1, 100)
        self.cam_scale.setValue(1.0)
        scale_layout.addWidget(self.cam_scale)
        layout.addLayout(scale_layout)

        # --- Projection Mode ---
        projection_layout = QtWidgets.QHBoxLayout()
        projection_layout.addWidget(QtWidgets.QLabel("Projection Mode:"))
        self.cam_projection = QtWidgets.QComboBox()
        self.cam_projection.addItems(["Perspective", "Orthographic"])
        projection_layout.addWidget(self.cam_projection)
        layout.addLayout(projection_layout)

        # --- Buttons ---
        button_layout = QtWidgets.QHBoxLayout()
        apply_btn = QtWidgets.QPushButton("Apply Camera Settings")
        apply_btn.clicked.connect(self.apply_camera_settings)
        refresh_btn = QtWidgets.QPushButton("Refresh From Scene")
        refresh_btn.clicked.connect(self.update_camera_ui)
        button_layout.addWidget(apply_btn)
        button_layout.addWidget(refresh_btn)
        layout.addLayout(button_layout)

        layout.addStretch()
        return tab

    def apply_camera_settings(self):
        """Apply camera properties from UI to the current scene's 3D view"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not vtk_app.renderer:
            print("⚠️ No active scene or renderer found")
            return
            
        camera = vtk_app.renderer.GetActiveCamera()
        camera.SetPosition(
            self.cam_pos_x.value(),
            self.cam_pos_y.value(),
            self.cam_pos_z.value()
        )
        camera.SetFocalPoint(
            self.cam_focal_x.value(),
            self.cam_focal_y.value(),
            self.cam_focal_z.value()
        )
        camera.SetViewAngle(self.cam_angle.value())
        camera.SetParallelScale(self.cam_scale.value())
        camera.SetParallelProjection(self.cam_projection.currentText() == "Orthographic")
        vtk_app.window.Render()
        print("✓ Camera settings applied to current scene.")

    def update_camera_ui(self):
        """Sync camera UI fields with the current scene's VTK camera state"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not vtk_app.renderer:
            print("⚠️ No active scene or renderer found")
            return
            
        info = self.get_camera_info(vtk_app)
        self.cam_pos_x.setValue(info['position'][0])
        self.cam_pos_y.setValue(info['position'][1])
        self.cam_pos_z.setValue(info['position'][2])
        self.cam_focal_x.setValue(info['focal_point'][0])
        self.cam_focal_y.setValue(info['focal_point'][1])
        self.cam_focal_z.setValue(info['focal_point'][2])
        self.cam_angle.setValue(info['view_angle'])
        self.cam_scale.setValue(info['parallel_scale'])
        self.cam_projection.setCurrentText(info['projection'])
        print("✓ Camera info loaded from current scene.")

    def get_camera_info(self, vtk_app=None):
        """Retrieve current camera state as dictionary."""
        if vtk_app is None:
            vtk_app = self.get_current_vtk_app()
            
        if not vtk_app or not vtk_app.renderer:
            return {
                'position': (0, 0, 0),
                'focal_point': (0, 0, 0),
                'view_angle': 30,
                'parallel_scale': 1.0,
                'projection': "Perspective"
            }
            
        camera = vtk_app.renderer.GetActiveCamera()
        info = {
            'position': camera.GetPosition(),
            'focal_point': camera.GetFocalPoint(),
            'view_angle': camera.GetViewAngle(),
            'parallel_scale': camera.GetParallelScale(),
            'projection': "Orthographic" if camera.GetParallelProjection() else "Perspective"
        }
        return info

    def auto_update_camera_ui(self):
        """Auto-update camera UI when scene changes - called by main window"""
        vtk_app = self.get_current_vtk_app()
        if vtk_app and vtk_app.renderer:
            self.update_camera_ui()