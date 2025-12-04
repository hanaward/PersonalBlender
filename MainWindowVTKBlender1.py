import sys
import numpy as np
import os
import vtk
from PyQt5 import QtWidgets, QtCore, QtGui
from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from vtk.util.colors import cornflower
from myVTKBlender1 import myVTK
from import_3ds_scene import SceneImporter
from save_export import ModelExporter
from camera_controls import CameraControls
from model_details import ModelDetailsPanel
from lighting import LightingControls, LightingTab

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("VTK Blender - 3D Editor")
        self.setGeometry(100, 100, 1400, 900)
        
        # Scene management
        self.scenes = {}  # dict: {tab_widget: scene_data}
        self.current_scene = None
        
        self.set_dark_theme()
        self.setup_ui()
        
        # Create first scene
        self.create_new_scene("Scene 1")

    def get_current_vtk_app(self):
        """Get the VTK application for the currently active tab"""
        if self.current_scene:
            return self.current_scene['vtk_app']
        return None

    def set_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #323232;
                color: #ffffff;
            }
            QMenuBar {
                background-color: #2d2d2d;
                color: #ffffff;
                border: none;
            }
            QMenuBar::item {
                background-color: #2d2d2d;
                color: #ffffff;
                padding: 5px 10px;
            }
            QMenuBar::item:selected {
                background-color: #1a5fa1;
            }
            QMenu {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #404040;
            }
            QMenu::item {
                padding: 5px 20px;
            }
            QMenu::item:selected {
                background-color: #1a5fa1;
            }
            QDockWidget {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #404040;
            }
            QDockWidget::title {
                background-color: #404040;
                padding: 5px;
            }
            QPushButton {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #505050;
                padding: 8px;
                min-width: 80px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #505050;
            }
            QPushButton:pressed {
                background-color: #1a5fa1;
            }
            QListWidget {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #404040;
            }
            QTreeWidget {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #404040;
            }
            QLabel {
                color: #ffffff;
            }
            QGroupBox {
                color: #ffffff;
                font-weight: bold;
                border: 1px solid #404040;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QComboBox {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #505050;
                padding: 5px;
                min-width: 120px;
            }
            QSlider::groove:horizontal {
                border: 1px solid #999999;
                height: 8px;
                background: #404040;
                margin: 2px 0;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 1px solid #5c5c5c;
                width: 18px;
                margin: -5px 0;
                border-radius: 3px;
            }
        """)

    def setup_ui(self):
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QtWidgets.QHBoxLayout(central_widget)

        # SCENE TABS - for multiple 3D scenes
        self.scene_tab_widget = QtWidgets.QTabWidget()
        self.scene_tab_widget.setTabsClosable(True)
        self.scene_tab_widget.tabCloseRequested.connect(self.close_scene_tab)
        self.scene_tab_widget.currentChanged.connect(self.on_tab_changed)
        
        # Add docks around the scene tabs
        left_dock = self.create_tools_panel()
        self.addDockWidget(QtCore.Qt.LeftDockWidgetArea, left_dock)
        
        right_dock = self.create_properties_panel()
        self.addDockWidget(QtCore.Qt.RightDockWidgetArea, right_dock)
        
        scene_dock = self.create_scene_panel()
        self.addDockWidget(QtCore.Qt.RightDockWidgetArea, scene_dock)
        
        # Add SCENE tab widget to center
        main_layout.addWidget(self.scene_tab_widget)
        
        self.create_menus()

    def create_new_scene(self, scene_name=None):
        """Create a new scene tab"""
        if not scene_name:
            scene_count = len(self.scenes) + 1
            scene_name = f"Scene {scene_count}"
        
        # Create new VTK app for this scene
        vtk_app = myVTK()
        
        # Initialize actor_properties for this scene
        vtk_app.actor_properties = {}
        
        # Create tab content for SCENE tab widget
        tab_widget = QtWidgets.QWidget()
        tab_layout = QtWidgets.QVBoxLayout(tab_widget)
        
        # Create scene-specific UI elements
        viewport_toolbar = self.create_viewport_toolbar_for_scene(vtk_app)
        tab_layout.addWidget(viewport_toolbar)
        
        vtk_widget = QVTKRenderWindowInteractor(tab_widget)
        tab_layout.addWidget(vtk_widget)
        
        status_bar = self.create_status_bar_for_scene(vtk_app)
        tab_layout.addWidget(status_bar)
        
        # Initialize VTK app
        vtk_app.start(vtk_widget)

        # SETUP MOUSE INTERACTION FOR THIS SCENE
        self.setup_mouse_interaction_for_scene(vtk_app, vtk_widget)
    
        # Initialize model exporter for this scene
        model_exporter = ModelExporter(vtk_app.renderer, vtk_app)
        vtk_app.model_exporter = model_exporter
        
        # Create scene-specific panels
        model_details_panel = ModelDetailsPanel(vtk_app)
        lighting_controls = LightingControls(vtk_app)
        camera_controls = CameraControls(self)  # Create camera controls for this scene
        
        # Store scene reference
        scene_data = {
            'vtk_app': vtk_app,
            'vtk_widget': vtk_widget,
            'viewport_toolbar': viewport_toolbar,
            'status_bar': status_bar,
            'model_details_panel': model_details_panel,
            'lighting_controls': lighting_controls,
            'camera_controls': camera_controls,  # Store camera controls
            'model_exporter': model_exporter,
            'name': scene_name
        }
        
        # Add to SCENE tab widget
        tab_index = self.scene_tab_widget.addTab(tab_widget, scene_name)
        self.scenes[tab_widget] = scene_data
        
        # Set as current scene
        self.scene_tab_widget.setCurrentIndex(tab_index)
        self.current_scene = scene_data

        # Update all dynamic tabs for this new scene
        self.update_dynamic_tabs_for_current_scene()
        
        self.update_scene_combo()
        self.update_scene_tree()
        
        # Add a default object
        vtk_app.add_object_to_scene('cube')
        
        print(f"Created new scene: {scene_name}")
        return scene_data

    def create_viewport_toolbar_for_scene(self, vtk_app):
        """Create viewport toolbar for a specific scene"""
        toolbar = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(toolbar)
        
        # Viewport controls
        views = ["Perspective", "Orthographic", "Front", "Back", "Top", "Bottom", "Left", "Right", "Isometric"]
        view_combo = QtWidgets.QComboBox()
        view_combo.addItems(views)
        view_combo.currentTextChanged.connect(lambda view: self.set_view_for_app(vtk_app, view))
        layout.addWidget(QtWidgets.QLabel("View:"))
        layout.addWidget(view_combo)

        # Shading modes
        shading_modes = ["Solid", "Wireframe", "Points", "Surface with Edges"]
        shading_combo = QtWidgets.QComboBox()
        shading_combo.addItems(shading_modes)
        shading_combo.currentTextChanged.connect(lambda mode: self.change_shading_for_app(vtk_app, mode))
        layout.addWidget(QtWidgets.QLabel("Shading:"))
        layout.addWidget(shading_combo)
        
        # Camera controls
        reset_camera_btn = QtWidgets.QPushButton("Reset Camera")
        reset_camera_btn.clicked.connect(lambda: self.reset_camera_for_app(vtk_app))
        layout.addWidget(reset_camera_btn)
        
        layout.addStretch()
        
        return toolbar

    def set_view_for_app(self, vtk_app, view_name):
        """Set camera view for specific VTK app"""
        if not vtk_app or not vtk_app.renderer:
            return
            
        camera = vtk_app.renderer.GetActiveCamera()
        
        if view_name == "Perspective":
            camera.SetParallelProjection(False)
        elif view_name == "Orthographic":
            camera.SetParallelProjection(True)
        elif view_name == "Front":
            camera.SetPosition(0, 0, 1)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
        elif view_name == "Back":
            camera.SetPosition(0, 0, -1)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
        elif view_name == "Top":
            camera.SetPosition(0, 1, 0)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 0, 1)
        elif view_name == "Bottom":
            camera.SetPosition(0, -1, 0)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 0, -1)
        elif view_name == "Left":
            camera.SetPosition(-1, 0, 0)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
        elif view_name == "Right":
            camera.SetPosition(1, 0, 0)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
        elif view_name == "Isometric":
            camera.SetPosition(1, 1, 1)
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
        
        if hasattr(vtk_app, 'window'):
            vtk_app.window.Render()
        print(f"View changed to: {view_name}")

    # === SHADING HANDLERS ===
    def change_shading_for_app(self, vtk_app, shading_mode):
        """Change shading mode for specific actor"""
        if not vtk_app or not vtk_app.current_actor:
            return
        
        actor = vtk_app.current_actor
        props = vtk_app.actor_properties[actor]
        props['shading']['mode'] = shading_mode
        
        # Apply shading to this specific actor
        if shading_mode == "Solid":
            actor.GetProperty().SetRepresentationToSurface()
            actor.GetProperty().EdgeVisibilityOff()
        elif shading_mode == "Wireframe":
            actor.GetProperty().SetRepresentationToWireframe()
        elif shading_mode == "Points":
            actor.GetProperty().SetRepresentationToPoints()
        elif shading_mode == "Surface with Edges":
            actor.GetProperty().SetRepresentationToSurface()
            actor.GetProperty().EdgeVisibilityOn()
        
        vtk_app.render_all()
        
    def reset_camera_for_app(self, vtk_app):
        """Reset camera for a specific VTK app"""
        if vtk_app and vtk_app.renderer:
            vtk_app.renderer.ResetCamera()
            if hasattr(vtk_app, 'window'):
                vtk_app.window.Render()
            print("Camera reset to default view")

    def create_status_bar_for_scene(self, vtk_app):
        """Create status bar for a specific scene"""
        status = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(status)
        
        object_info = QtWidgets.QLabel("Ready - Click objects to select")
        layout.addWidget(object_info)
        
        layout.addStretch()
        
        # Store reference for updates
        vtk_app.status_label = object_info
        
        return status

    def close_scene_tab(self, index):
        """Close a scene tab"""
        tab_widget = self.scene_tab_widget.widget(index)
        
        if tab_widget in self.scenes:
            scene_data = self.scenes[tab_widget]
            
            # Clean up VTK resources
            if hasattr(scene_data['vtk_app'], 'cleanup'):
                scene_data['vtk_app'].cleanup()
            else:
                # Basic cleanup if cleanup method doesn't exist
                if scene_data['vtk_app'].renderer:
                    scene_data['vtk_app'].renderer.RemoveAllViewProps()
            
            # Remove from tracking
            del self.scenes[tab_widget]
            
            # Close the tab
            self.scene_tab_widget.removeTab(index)
            
            print(f"Closed scene: {scene_data['name']}")
        
        # If no scenes left, create a new one
        if len(self.scenes) == 0:
            self.create_new_scene()

    def on_tab_changed(self, index):
        """Handle tab changes"""
        if index >= 0:
            tab_widget = self.scene_tab_widget.widget(index)
            if tab_widget in self.scenes:
                self.current_scene = self.scenes[tab_widget]
                print(f"Switched to scene: {self.current_scene['name']}")
                
                # Update UI for current scene
                self.update_ui_for_current_scene()
                self.update_scene_combo()
                self.update_scene_tree()
                self.update_camera_on_scene_change()

    def update_ui_for_current_scene(self):
        """Update UI controls for the current scene"""
        if self.current_scene:
            # Update transform controls based on current scene selection
            self.update_ui_from_selection()
            
            # Update scene tree
            self.update_scene_tree()
            
            # Update status bar
            self.update_status_bar()

            # Update all dynamic tabs for current scene
            self.update_dynamic_tabs_for_current_scene()

    def update_dynamic_tabs_for_current_scene(self):
        """Update all dynamic tabs (lighting, camera, model details) for current scene"""
        self.update_lighting_tab_for_current_scene()
        self.update_camera_tab_for_current_scene()
        self.update_model_details_tab_for_current_scene()


    # ==================== DELEGATED METHODS ====================
    
    def add_object_to_scene(self, obj_type, **kwargs):
        """Add object to current scene"""
        vtk_app = self.get_current_vtk_app()
        if vtk_app:
            actor = vtk_app.add_object_to_scene(obj_type, **kwargs)
            self.update_ui_from_selection()
            return actor
        return None

    def delete_selected_object(self):
        """Delete selected object in current scene"""
        vtk_app = self.get_current_vtk_app()
        if vtk_app:
            vtk_app.delete_selected_object()
            self.update_ui_from_selection()

    def clear_scene(self):
        """Clear current scene"""
        vtk_app = self.get_current_vtk_app()
        if vtk_app:
            vtk_app.clear_scene()
            self.update_ui_from_selection()

    def load_vtk_file(self):
        """Load VTK file into current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Open VTK File", "", 
            "VTK Files (*.vtk *.vtp *.vtu *.vts *.vtkcolor);;All Files (*)"
        )
        if filename:
            print(f"Loading file: {filename}")
            actor = vtk_app.load_vtk_file(filename)
            if actor:
                vtk_app.renderer.AddActor(actor)
                vtk_app.select_actor(actor)
                vtk_app.renderer.ResetCamera()
                vtk_app.render_all()
                self.update_ui_from_selection()
                
                # Update details panel
                if self.current_scene:
                    self.current_scene['model_details_panel'].update_panel()

    def load_3d_file(self):
        """Load various 3D file formats into current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Open 3D Model", "",
            "3D Model Files (*.stl *.obj *.ply *.vtk *.vtp *.vtu *.vts);;All Files (*)"
        )
        if filename:
            if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                vtk_app.status_label.setText(f"Loading {os.path.basename(filename)}...")
            QtWidgets.QApplication.processEvents()

            actor = vtk_app.load_3d_file_formats(filename)
            if actor:
                vtk_app.renderer.AddActor(actor)
                vtk_app.select_actor(actor)
                vtk_app.renderer.ResetCamera()
                vtk_app.render_all()

                # Calculate stats
                vtk_app.calculate_model_stats(actor, "loaded_file", filename)

                # Update details panel
                if self.current_scene:
                    self.current_scene['model_details_panel'].update_panel()

                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText(f"Successfully loaded {os.path.basename(filename)}")
            else:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText(f"Failed to load {os.path.basename(filename)}")

    def load_3ds_scene(self):
        """Load 3D Studio scene file into current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Open 3D Studio Scene", "", "3D Studio Files (*.3ds)"
        )
        if not filename:
            return

        importer = SceneImporter(vtk_app.renderer)
        actors = importer.import_3ds_scene(filename)

        if actors:
            vtk_app.actors.extend(actors)
            for actor in actors:
                vtk_app.calculate_model_stats(actor, "loaded_file_3ds", filename)
                
            if self.current_scene:
                self.current_scene['model_details_panel'].update_panel()
                
            if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                vtk_app.status_label.setText(f"3DS scene loaded: {os.path.basename(filename)}")
        else:
            if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                vtk_app.status_label.setText(f"Failed to load 3DS scene: {os.path.basename(filename)}")

    def export_model(self):
        """Export current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        filename, selected_filter = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export", "", "VTK Blender Scene (*.vtkscene);;STL File (*.stl)"
        )
        
        if not filename:
            return
            
        success = False
        
        if selected_filter == "VTK Blender Scene (*.vtkscene)":
            if not filename.endswith('.vtkscene'):
                filename += '.vtkscene'
            success = vtk_app.model_exporter.save_complete_scene(filename)
            if success:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText(f"Scene exported: {os.path.basename(filename)}")
                print("Complete scene exported with all data")
            else:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText("Failed to export scene")
                
        elif selected_filter == "STL File (*.stl)":
            if not filename.endswith('.stl'):
                filename += '.stl'
            success = vtk_app.export_stl(filename)
            if success:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText(f"STL exported: {os.path.basename(filename)}")
            else:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText("Failed to export STL")

    def load_scene_file(self):
        """Load complete scene with everything into current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Load Complete Scene", "", "VTK Blender Scene (*.vtkscene)"
        )
        if filename:
            success = vtk_app.model_exporter.load_complete_scene(filename)
            if success:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText(f"Scene loaded: {os.path.basename(filename)}")
                self.update_scene_tree()
                self.update_ui_from_selection()
            else:
                if self.current_scene and hasattr(vtk_app.status_label, 'setText'):
                    vtk_app.status_label.setText("Failed to load scene")

    def load_scene_to_new_tab(self):
        """Load a scene into a new tab"""
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Load Scene", "", "VTK Blender Scene (*.vtkscene)"
        )
        if filename:
            # Create new scene
            scene_name = os.path.splitext(os.path.basename(filename))[0]
            scene_data = self.create_new_scene(scene_name)
            
            # Load the scene
            success = scene_data['vtk_app'].model_exporter.load_complete_scene(filename)
            if success:
                print(f"Scene loaded into new tab: {scene_name}")
            else:
                print(f"Failed to load scene: {filename}")

    def close_current_scene(self):
        """Close the current scene tab"""
        current_index = self.scene_tab_widget.currentIndex()
        if current_index >= 0:
            self.close_scene_tab(current_index)

    # ==================== UI UPDATE METHODS ====================

    def update_ui_from_selection(self):
        """Update ALL UI controls based on selected object's specific properties"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not vtk_app.current_actor:
            self.clear_ui_selection()
            return
        
        actor = vtk_app.current_actor
        
        # Ensure actor_properties exists
        if not hasattr(vtk_app, 'actor_properties'):
            vtk_app.actor_properties = {}
        
        # Initialize object-specific properties if they don't exist
        if actor not in vtk_app.actor_properties:
            self.initialize_actor_properties(vtk_app, actor)
        
        props = vtk_app.actor_properties[actor]
        
        # BLOCK ALL SIGNALS
        self.block_all_ui_signals(True)
        
        try:
            # === TRANSFORM CONTROLS ===
            self.pos_x.setValue(float(props['transform']['position'][0]))
            self.pos_y.setValue(float(props['transform']['position'][1]))
            self.pos_z.setValue(float(props['transform']['position'][2]))
            
            self.rot_x.setValue(float(props['transform']['rotation'][0]))
            self.rot_y.setValue(float(props['transform']['rotation'][1]))
            self.rot_z.setValue(float(props['transform']['rotation'][2]))
            
            self.scale_x.setValue(float(props['transform']['scale'][0]))
            self.scale_y.setValue(float(props['transform']['scale'][1]))
            self.scale_z.setValue(float(props['transform']['scale'][2]))
            
            self.uniform_scale.setChecked(bool(props['transform']['uniform_scale']))
            
            # === MATERIAL CONTROLS ===
            self.ambient_slider.setValue(int(props['material']['ambient'] * 100))
            self.diffuse_slider.setValue(int(props['material']['diffuse'] * 100))
            self.specular_slider.setValue(int(props['material']['specular'] * 100))
            self.specular_power_slider.setValue(int(props['material']['specular_power']))  # Convert to int
            
            # Update color button
            color = props['material']['color']
            qt_color = QtGui.QColor.fromRgbF(float(color[0]), float(color[1]), float(color[2]))
            self.color_btn.setStyleSheet(f"background-color: {qt_color.name()};")
            
            # === SHADING CONTROLS ===
            shading_mode = str(props['shading']['mode'])
            # Update the shading combo in the viewport toolbar
            # This will be handled by the scene-specific toolbar
            
            # === FUNCTION PARAMETERS ===
            if 'function_params' in props:
                if props['function_params']['type'] == 'sinc':
                    self.sinc_frequency_slider.setValue(int(float(props['function_params']['frequency']) * 10))
                    self.sinc_amplitude_slider.setValue(int(float(props['function_params']['amplitude']) * 10))
                    self.sinc_size_slider.setValue(int(float(props['function_params']['size']) * 5))
                    self.properties_tab_widget.setTabVisible(3, True)  # Show function params tab
                elif props['function_params']['type'] == 'gaussian':
                    self.gaussian_width_slider.setValue(int(float(props['function_params']['width']) * 10))
                    self.gaussian_height_slider.setValue(int(float(props['function_params']['height']) * 10))
                    self.gaussian_size_slider.setValue(int(float(props['function_params']['size']) * 5))
                    self.properties_tab_widget.setTabVisible(3, True)  # Show function params tab
                else:
                    self.properties_tab_widget.setTabVisible(3, False)  # Hide function params tab
            else:
                self.properties_tab_widget.setTabVisible(3, False)
            
            # === MODEL DETAILS ===
            if self.current_scene:
                self.current_scene['model_details_panel'].update_panel()
                
        except Exception as e:
            print(f"Error updating UI from selection: {e}")
            # Reset to defaults if there's an error
            self.clear_ui_selection()
        
        finally:
            # UNBLOCK ALL SIGNALS
            self.block_all_ui_signals(False)

    def initialize_actor_properties(self, vtk_app, actor):
        """Initialize all properties for a new actor"""
        if not hasattr(vtk_app, 'actor_properties'):
            vtk_app.actor_properties = {}
        
        actor_name = vtk_app.object_names.get(actor, "Unknown")
        
        vtk_app.actor_properties[actor] = {
            'name': actor_name,
            'transform': {
                'position': [0.0, 0.0, 0.0],
                'rotation': [0.0, 0.0, 0.0],
                'scale': [1.0, 1.0, 1.0],
                'uniform_scale': True
            },
            'material': {
                'color': (1.0, 1.0, 1.0),
                'ambient': 0.3,
                'diffuse': 0.7,
                'specular': 0.4,
                'specular_power': 20,  # Changed to int
                'opacity': 1.0
            },
            'shading': {
                'mode': 'Solid',
                'edge_visibility': False,
                'point_size': 1,
                'line_width': 1
            },
            'lighting': {
                'ambient_intensity': 0.1,
                'diffuse_intensity': 0.7,
                'specular_intensity': 0.5,
                'specular_power': 30
            }
        }
        
        # Initialize function parameters based on object type
        if 'sinc' in actor_name.lower():
            vtk_app.actor_properties[actor]['function_params'] = {
                'type': 'sinc',
                'frequency': 1.0,
                'amplitude': 2.0,
                'size': 10.0
            }
        elif 'gaussian' in actor_name.lower():
            vtk_app.actor_properties[actor]['function_params'] = {
                'type': 'gaussian',
                'width': 1.0,
                'height': 3.0,
                'size': 8.0
            }

    def block_all_ui_signals(self, block):
        """Block or unblock all UI control signals"""
        controls = [
            self.pos_x, self.pos_y, self.pos_z,
            self.rot_x, self.rot_y, self.rot_z,
            self.scale_x, self.scale_y, self.scale_z,
            self.ambient_slider, self.diffuse_slider, 
            self.specular_slider, self.specular_power_slider,
            self.sinc_frequency_slider, self.sinc_amplitude_slider, self.sinc_size_slider,
            self.gaussian_width_slider, self.gaussian_height_slider, self.gaussian_size_slider
        ]
        
        for control in controls:
            control.blockSignals(block)

    def clear_ui_selection(self):
        """Clear ALL UI controls when no object is selected"""
        # Block signals
        self.block_all_ui_signals(True)
        
        try:
            # Reset transform controls
            self.pos_x.setValue(0.0)
            self.pos_y.setValue(0.0)
            self.pos_z.setValue(0.0)
            self.rot_x.setValue(0.0)
            self.rot_y.setValue(0.0)
            self.rot_z.setValue(0.0)
            self.scale_x.setValue(1.0)
            self.scale_y.setValue(1.0)
            self.scale_z.setValue(1.0)
            self.uniform_scale.setChecked(True)
            
            # Reset material controls
            self.ambient_slider.setValue(30)
            self.diffuse_slider.setValue(70)
            self.specular_slider.setValue(40)
            self.specular_power_slider.setValue(20)  # Integer value
            self.color_btn.setStyleSheet("")
            
            # Reset function parameters
            self.sinc_frequency_slider.setValue(10)
            self.sinc_amplitude_slider.setValue(20)
            self.sinc_size_slider.setValue(50)
            self.gaussian_width_slider.setValue(10)
            self.gaussian_height_slider.setValue(30)
            self.gaussian_size_slider.setValue(40)
            
            # Hide function params tab
            self.properties_tab_widget.setTabVisible(3, False)
            
        except Exception as e:
            print(f"Error clearing UI selection: {e}")
        
        finally:
            # Unblock signals
            self.block_all_ui_signals(False)

    def update_scene_tree(self):
        """Update the scene hierarchy for current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            self.scene_tree.clear()
            return
            
        self.scene_tree.clear()
        for actor in vtk_app.actors:
            obj_name = vtk_app.object_names.get(actor, "Unknown")
            item = QtWidgets.QTreeWidgetItem([obj_name])
            if actor == vtk_app.current_actor:
                item.setBackground(0, QtGui.QBrush(QtGui.QColor(255, 128, 0)))
            self.scene_tree.addTopLevelItem(item)

    def on_scene_item_clicked(self, item, column):
        """Handle scene tree item selection"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        index = self.scene_tree.indexOfTopLevelItem(item)
        if 0 <= index < len(vtk_app.actors):
            actor = vtk_app.actors[index]
            vtk_app.select_actor(actor)
            self.update_ui_from_selection()

    def update_status_bar(self):
        """Update status bar for current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not self.current_scene:
            return
            
        scene_info = vtk_app.get_scene_info()
        if vtk_app.current_actor:
            stats = vtk_app.model_stats.get(vtk_app.current_actor, {})
            info = f"Objects: {scene_info['object_count']} | Selected: {scene_info['selected_object']} | "
            info += f"Vertices: {stats.get('points', 0)} | Faces: {stats.get('cells', 0)}"
        else:
            info = f"Objects: {scene_info['object_count']} | No selection"
        
        # Update the status label for current scene
        if hasattr(vtk_app, 'status_label'):
            vtk_app.status_label.setText(info)

    # ==================== TOOLS PANEL ====================

    def create_tools_panel(self):
        dock = QtWidgets.QDockWidget("Tools & Loaders", self)
        dock.setFixedWidth(320)
        
        tools_widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tools_widget)

        # Reference Objects Control Section
        reference_group = QtWidgets.QGroupBox("Reference Objects")
        reference_layout = QtWidgets.QGridLayout(reference_group)
        
        self.axes_toggle = QtWidgets.QCheckBox("Show Axes (X,Y,Z)")
        self.axes_toggle.toggled.connect(lambda state: self.toggle_reference_display('axes'))
        reference_layout.addWidget(self.axes_toggle, 0, 0)
        
        self.grid_xy_toggle = QtWidgets.QCheckBox("Show XY Grid")
        self.grid_xy_toggle.toggled.connect(lambda state: self.toggle_reference_display('grid_xy'))
        reference_layout.addWidget(self.grid_xy_toggle, 1, 0)
        
        self.grid_xz_toggle = QtWidgets.QCheckBox("Show XZ Grid")
        self.grid_xz_toggle.toggled.connect(lambda state: self.toggle_reference_display('grid_xz'))
        reference_layout.addWidget(self.grid_xz_toggle, 2, 0)
        
        self.grid_yz_toggle = QtWidgets.QCheckBox("Show YZ Grid")
        self.grid_yz_toggle.toggled.connect(lambda state: self.toggle_reference_display('grid_yz'))
        reference_layout.addWidget(self.grid_yz_toggle, 3, 0)
        
        show_all_btn = QtWidgets.QPushButton("Show All")
        show_all_btn.clicked.connect(self.show_all_references)
        reference_layout.addWidget(show_all_btn, 4, 0)
        
        hide_all_btn = QtWidgets.QPushButton("Hide All")
        hide_all_btn.clicked.connect(self.hide_all_references)
        reference_layout.addWidget(hide_all_btn, 4, 1)
        
        layout.addWidget(reference_group)
        
        # File loading section
        file_group = QtWidgets.QGroupBox("Load 3D Files")
        file_layout = QtWidgets.QVBoxLayout(file_group)

        load_vtk_btn = QtWidgets.QPushButton("Load VTK File")
        load_vtk_btn.clicked.connect(self.load_vtk_file)
        file_layout.addWidget(load_vtk_btn)

        load_3d_btn = QtWidgets.QPushButton("Load 3D Model")
        load_3d_btn.clicked.connect(self.load_3d_file)
        file_layout.addWidget(load_3d_btn)

        load_3ds_btn = QtWidgets.QPushButton("Load 3D Studio Scene (.3ds)")
        load_3ds_btn.clicked.connect(self.load_3ds_scene)
        file_layout.addWidget(load_3ds_btn)

        load_scene_btn = QtWidgets.QPushButton("Load Saved Scene")
        load_scene_btn.clicked.connect(self.load_scene_file)
        file_layout.addWidget(load_scene_btn)
        
        layout.addWidget(file_group)
        
        # Object creation tools
        categories = [
            ("Basic Geometric", [
                ("Cube", "cube"), ("Sphere", "sphere"), ("Cylinder", "cylinder"), ("Cone", "cone")
            ]),
            ("Parametric Objects", [
                ("Torus", "torus"), ("Mobius Strip", "mobius"), ("Boy Surface", "boy")
            ]),
            ("Platonic Solids", [
                ("Tetrahedron", "tetrahedron"), ("Octahedron", "octahedron"), 
                ("Icosahedron", "icosahedron"), ("Dodecahedron", "dodecahedron")
            ]),
            ("Source Format", [
                ("Reduced Cube", "reduced_cube")
            ]),
            ("Cell-based Objects", [
                ("Convex Point Set", "convex_point_set"),
                ("Tessellated Cell", "tessellated_cell"),
                ("Poly Line", "poly_line"),
                ("Triangle Strip", "triangle_strip"),
                ("Quad Mesh", "quad_mesh"),
                ("Hexahedron Cell", "hexahedron_cell"),
                ("Tetrahedron Cell", "tetrahedron_cell"),
                ("Voxel Grid", "voxel_grid")
            ]),
            ("Implicit Functions", [
                ("Sphere Implicit", "sphere_implicit"), ("Ellipsoid Implicit", "ellipsoid_implicit")
            ]),
            ("Functional 3D Data", [
                ("Sinc Function", "sinc_function"), ("Gaussian Function", "gaussian_function")
            ])
        ]
        
        for category_name, objects in categories:
            category_group = QtWidgets.QGroupBox(category_name)
            category_layout = QtWidgets.QGridLayout(category_group)
            
            row, col = 0, 0
            for name, obj_type in objects:
                btn = QtWidgets.QPushButton(name)
                btn.clicked.connect(lambda checked, t=obj_type: self.add_object_to_scene(t))
                category_layout.addWidget(btn, row, col)
                col += 1
                if col > 1:
                    col = 0
                    row += 1
            
            layout.addWidget(category_group)
        
        # Scene management tools
        scene_group = QtWidgets.QGroupBox("Scene Management")
        scene_layout = QtWidgets.QVBoxLayout(scene_group)
        
        delete_btn = QtWidgets.QPushButton("Delete Selected")
        delete_btn.clicked.connect(self.delete_selected_object)
        scene_layout.addWidget(delete_btn)
        
        clear_btn = QtWidgets.QPushButton("Clear Scene")
        clear_btn.clicked.connect(self.clear_scene)
        scene_layout.addWidget(clear_btn)
        
        export_btn = QtWidgets.QPushButton("Export")
        export_btn.clicked.connect(self.export_model)
        scene_layout.addWidget(export_btn)
        
        layout.addWidget(scene_group)
        layout.addStretch()
        
        # Make the dock scrollable
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(tools_widget)
        scroll_area.setStyleSheet("QScrollArea { background-color: #2d2d2d; border: none; }")
        tools_widget.setStyleSheet("background-color: #2d2d2d; color: #ffffff;")
        dock.setWidget(scroll_area)
        return dock

    # ==================== REFERENCE OBJECT METHODS ====================

    def toggle_reference_display(self, object_type):
        """Toggle reference object visibility for current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not hasattr(vtk_app, 'toggle_reference_object'):
            return
            
        # Block signals temporarily to prevent recursion
        checkboxes = {
            'axes': self.axes_toggle,
            'grid_xy': self.grid_xy_toggle,
            'grid_xz': self.grid_xz_toggle,
            'grid_yz': self.grid_yz_toggle
        }
        
        if object_type in checkboxes:
            checkboxes[object_type].blockSignals(True)
        
        # Toggle the reference object
        is_visible = vtk_app.toggle_reference_object(object_type)
        vtk_app.render_all()
        
        # Update checkbox state
        if object_type in checkboxes:
            checkboxes[object_type].setChecked(is_visible if is_visible is not None else False)
            checkboxes[object_type].blockSignals(False)

    def show_all_references(self):
        """Show all reference objects for current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not hasattr(vtk_app, 'show_all_reference_objects'):
            return
            
        # Block all checkbox signals
        self.axes_toggle.blockSignals(True)
        self.grid_xy_toggle.blockSignals(True)
        self.grid_xz_toggle.blockSignals(True)
        self.grid_yz_toggle.blockSignals(True)
        
        # Show all references
        vtk_app.show_all_reference_objects()
        vtk_app.render_all()
        
        # Update all checkboxes
        self.axes_toggle.setChecked(True)
        self.grid_xy_toggle.setChecked(True)
        self.grid_xz_toggle.setChecked(True)
        self.grid_yz_toggle.setChecked(True)
        
        # Unblock all checkbox signals
        self.axes_toggle.blockSignals(False)
        self.grid_xy_toggle.blockSignals(False)
        self.grid_xz_toggle.blockSignals(False)
        self.grid_yz_toggle.blockSignals(False)

    def hide_all_references(self):
        """Hide all reference objects for current scene"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not hasattr(vtk_app, 'hide_all_reference_objects'):
            return
            
        # Block all checkbox signals
        self.axes_toggle.blockSignals(True)
        self.grid_xy_toggle.blockSignals(True)
        self.grid_xz_toggle.blockSignals(True)
        self.grid_yz_toggle.blockSignals(True)
        
        # Hide all references
        vtk_app.hide_all_reference_objects()
        vtk_app.render_all()
        
        # Update all checkboxes
        self.axes_toggle.setChecked(False)
        self.grid_xy_toggle.setChecked(False)
        self.grid_xz_toggle.setChecked(False)
        self.grid_yz_toggle.setChecked(False)
        
        # Unblock all checkbox signals
        self.axes_toggle.blockSignals(False)
        self.grid_xy_toggle.blockSignals(False)
        self.grid_xz_toggle.blockSignals(False)
        self.grid_yz_toggle.blockSignals(False)

    # ==================== TRANSFORM CONTROLS ====================

    def create_transform_tab(self):
        transform_tab = QtWidgets.QWidget()
        transform_tab.setStyleSheet("""
            QLabel { color: black; }
            QGroupBox { color: black; font-weight: bold; }
            QGroupBox::title { color: black; }
        """)

        transform_layout = QtWidgets.QVBoxLayout(transform_tab)
        
        # Location Section
        location_group = QtWidgets.QGroupBox("Location")
        location_layout = QtWidgets.QGridLayout(location_group)
        
        location_layout.addWidget(QtWidgets.QLabel("X:"), 0, 0)
        self.pos_x = QtWidgets.QDoubleSpinBox()
        self.pos_x.setRange(-100, 100)
        self.pos_x.setSingleStep(0.1)
        self.pos_x.setValue(0.0)
        location_layout.addWidget(self.pos_x, 0, 1)
        
        location_layout.addWidget(QtWidgets.QLabel("Y:"), 1, 0)
        self.pos_y = QtWidgets.QDoubleSpinBox()
        self.pos_y.setRange(-100, 100)
        self.pos_y.setSingleStep(0.1)
        self.pos_y.setValue(0.0)
        location_layout.addWidget(self.pos_y, 1, 1)
        
        location_layout.addWidget(QtWidgets.QLabel("Z:"), 2, 0)
        self.pos_z = QtWidgets.QDoubleSpinBox()
        self.pos_z.setRange(-100, 100)
        self.pos_z.setSingleStep(0.1)
        self.pos_z.setValue(0.0)
        location_layout.addWidget(self.pos_z, 2, 1)
        
        reset_loc_btn = QtWidgets.QPushButton("Reset Location")
        reset_loc_btn.clicked.connect(self.reset_location)
        location_layout.addWidget(reset_loc_btn, 3, 0, 1, 2)
        
        transform_layout.addWidget(location_group)
        
        # Rotation Section
        rotation_group = QtWidgets.QGroupBox("Rotation (Degrees)")
        rotation_layout = QtWidgets.QGridLayout(rotation_group)
        
        rotation_layout.addWidget(QtWidgets.QLabel("X:"), 0, 0)
        self.rot_x = QtWidgets.QDoubleSpinBox()
        self.rot_x.setRange(-360, 360)
        self.rot_x.setSingleStep(5.0)
        self.rot_x.setValue(0.0)
        self.rot_x.setSuffix("°")
        rotation_layout.addWidget(self.rot_x, 0, 1)
        
        rotation_layout.addWidget(QtWidgets.QLabel("Y:"), 1, 0)
        self.rot_y = QtWidgets.QDoubleSpinBox()
        self.rot_y.setRange(-360, 360)
        self.rot_y.setSingleStep(5.0)
        self.rot_y.setValue(0.0)
        self.rot_y.setSuffix("°")
        rotation_layout.addWidget(self.rot_y, 1, 1)
        
        rotation_layout.addWidget(QtWidgets.QLabel("Z:"), 2, 0)
        self.rot_z = QtWidgets.QDoubleSpinBox()
        self.rot_z.setRange(-360, 360)
        self.rot_z.setSingleStep(5.0)
        self.rot_z.setValue(0.0)
        self.rot_z.setSuffix("°")
        rotation_layout.addWidget(self.rot_z, 2, 1)
        
        reset_rot_btn = QtWidgets.QPushButton("Reset Rotation")
        reset_rot_btn.clicked.connect(self.reset_rotation)
        rotation_layout.addWidget(reset_rot_btn, 3, 0, 1, 2)
        
        transform_layout.addWidget(rotation_group)
        
        # Scale Section
        scale_group = QtWidgets.QGroupBox("Scale")
        scale_layout = QtWidgets.QGridLayout(scale_group)
        
        scale_layout.addWidget(QtWidgets.QLabel("X:"), 0, 0)
        self.scale_x = QtWidgets.QDoubleSpinBox()
        self.scale_x.setRange(0.1, 10)
        self.scale_x.setSingleStep(0.1)
        self.scale_x.setValue(1.0)
        scale_layout.addWidget(self.scale_x, 0, 1)
        
        scale_layout.addWidget(QtWidgets.QLabel("Y:"), 1, 0)
        self.scale_y = QtWidgets.QDoubleSpinBox()
        self.scale_y.setRange(0.1, 10)
        self.scale_y.setSingleStep(0.1)
        self.scale_y.setValue(1.0)
        scale_layout.addWidget(self.scale_y, 1, 1)
        
        scale_layout.addWidget(QtWidgets.QLabel("Z:"), 2, 0)
        self.scale_z = QtWidgets.QDoubleSpinBox()
        self.scale_z.setRange(0.1, 10)
        self.scale_z.setSingleStep(0.1)
        self.scale_z.setValue(1.0)
        scale_layout.addWidget(self.scale_z, 2, 1)
        
        reset_scale_btn = QtWidgets.QPushButton("Reset Scale")
        reset_scale_btn.clicked.connect(self.reset_scale)
        scale_layout.addWidget(reset_scale_btn, 3, 0, 1, 2)
        
        self.uniform_scale = QtWidgets.QCheckBox("Uniform Scale")
        self.uniform_scale.setChecked(True)
        self.uniform_scale.toggled.connect(self.on_uniform_scale_changed)
        scale_layout.addWidget(self.uniform_scale, 4, 0, 1, 2)
        
        transform_layout.addWidget(scale_group)
        
        # Quick Transform Buttons
        quick_transform_group = QtWidgets.QGroupBox("Quick Transforms")
        quick_layout = QtWidgets.QGridLayout(quick_transform_group)
        
        quick_layout.addWidget(QtWidgets.QLabel("Center:"), 0, 0)
        center_btn = QtWidgets.QPushButton("Move to Center")
        center_btn.clicked.connect(self.move_to_center)
        quick_layout.addWidget(center_btn, 0, 1)
        
        quick_layout.addWidget(QtWidgets.QLabel("Rotate:"), 1, 0)
        rotate_90_btn = QtWidgets.QPushButton("Rotate 90° Y")
        rotate_90_btn.clicked.connect(self.rotate_90_y)
        quick_layout.addWidget(rotate_90_btn, 1, 1)
        
        transform_layout.addWidget(quick_transform_group)
        transform_layout.addStretch()
        
        # Connect transform controls
        self.connect_transform_controls()
        
        return transform_tab

    def connect_transform_controls(self):
        """Connect transform controls to update functions"""
        self.pos_x.valueChanged.connect(self.on_transform_changed)
        self.pos_y.valueChanged.connect(self.on_transform_changed)
        self.pos_z.valueChanged.connect(self.on_transform_changed)
        
        self.rot_x.valueChanged.connect(self.on_transform_changed)
        self.rot_y.valueChanged.connect(self.on_transform_changed)
        self.rot_z.valueChanged.connect(self.on_transform_changed)
        
        self.scale_x.valueChanged.connect(self.on_scale_changed)
        self.scale_y.valueChanged.connect(self.on_scale_changed)
        self.scale_z.valueChanged.connect(self.on_scale_changed)

    def reset_location(self):
        self.pos_x.setValue(0.0)
        self.pos_y.setValue(0.0)
        self.pos_z.setValue(0.0)
        self.on_transform_changed()

    def reset_rotation(self):
        self.rot_x.setValue(0.0)
        self.rot_y.setValue(0.0)
        self.rot_z.setValue(0.0)
        self.on_transform_changed()

    def reset_scale(self):
        self.scale_x.setValue(1.0)
        self.scale_y.setValue(1.0)
        self.scale_z.setValue(1.0)
        self.on_transform_changed()

    def on_uniform_scale_changed(self, checked):
        if checked and self.get_current_vtk_app() and self.get_current_vtk_app().current_actor:
            current_scale = self.scale_x.value()
            self.scale_y.setValue(current_scale)
            self.scale_z.setValue(current_scale)
            self.on_transform_changed()

    def move_to_center(self):
        self.pos_x.setValue(0.0)
        self.pos_y.setValue(0.0)
        self.pos_z.setValue(0.0)
        self.on_transform_changed()

    def rotate_90_y(self):
        current_rot = self.rot_y.value()
        new_rot = (current_rot + 90) % 360
        self.rot_y.setValue(new_rot)
        self.on_transform_changed()

    def on_scale_changed(self):
        if self.uniform_scale.isChecked():
            sender = self.sender()
            if sender == self.scale_x:
                value = self.scale_x.value()
                self.scale_y.setValue(value)
                self.scale_z.setValue(value)
            elif sender == self.scale_y:
                value = self.scale_y.value()
                self.scale_x.setValue(value)
                self.scale_z.setValue(value)
            elif sender == self.scale_z:
                value = self.scale_z.value()
                self.scale_x.setValue(value)
                self.scale_y.setValue(value)
                
        self.on_transform_changed()
    # === TRANSFORM HANDLERS ===
    def on_transform_changed(self):
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not vtk_app.current_actor:
            return
        
        actor = vtk_app.current_actor
        props = vtk_app.actor_properties[actor]
        
        # Update object-specific properties
        props['transform']['position'] = [self.pos_x.value(), self.pos_y.value(), self.pos_z.value()]
        props['transform']['rotation'] = [self.rot_x.value(), self.rot_y.value(), self.rot_z.value()]
        props['transform']['scale'] = [self.scale_x.value(), self.scale_y.value(), self.scale_z.value()]
        props['transform']['uniform_scale'] = self.uniform_scale.isChecked()
        
        # Apply to VTK actor
        vtk_app.update_transform(
            props['transform']['position'],
            props['transform']['rotation'], 
            props['transform']['scale']
        )



    # ==================== MATERIAL TAB ====================

    def create_material_tab(self):
        material_tab = QtWidgets.QWidget()
        material_tab.setStyleSheet("""
            QLabel { color: black; }
            QGroupBox { color: black; font-weight: bold; }
            QGroupBox::title { color: black; }
        """)
        material_layout = QtWidgets.QVBoxLayout(material_tab)
        
        # Color section
        color_group = QtWidgets.QGroupBox("Color")
        color_form = QtWidgets.QFormLayout(color_group)
        
        self.color_btn = QtWidgets.QPushButton("Choose Color")
        self.color_btn.clicked.connect(self.choose_color)
        color_form.addRow("Base Color:", self.color_btn)
        
        # Material properties section
        material_props_group = QtWidgets.QGroupBox("Material Properties")
        material_props_layout = QtWidgets.QFormLayout(material_props_group)
        
        self.ambient_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.ambient_slider.setRange(0, 100)
        self.ambient_slider.setValue(30)
        self.ambient_slider.valueChanged.connect(self.on_material_property_changed)
        material_props_layout.addRow("Ambient:", self.ambient_slider)
        
        self.diffuse_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.diffuse_slider.setRange(0, 100)
        self.diffuse_slider.setValue(70)
        self.diffuse_slider.valueChanged.connect(self.on_material_property_changed)
        material_props_layout.addRow("Diffuse:", self.diffuse_slider)
        
        self.specular_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.specular_slider.setRange(0, 100)
        self.specular_slider.setValue(40)
        self.specular_slider.valueChanged.connect(self.on_material_property_changed)
        material_props_layout.addRow("Specular:", self.specular_slider)
        
        self.specular_power_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.specular_power_slider.setRange(1, 100)
        self.specular_power_slider.setValue(20)
        self.specular_power_slider.valueChanged.connect(self.on_material_property_changed)
        material_props_layout.addRow("Specular Power:", self.specular_power_slider)
        
        reset_material_btn = QtWidgets.QPushButton("Reset Material")
        reset_material_btn.clicked.connect(self.reset_material)
        material_props_layout.addRow(reset_material_btn)
        
        material_layout.addWidget(color_group)
        material_layout.addWidget(material_props_group)
        material_layout.addStretch()
        
        return material_tab
    
    # === MATERIAL HANDLERS ===
    def choose_color(self):
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not vtk_app.current_actor:
            return
        
        actor = vtk_app.current_actor
        props = vtk_app.actor_properties[actor]
        
        color = QtWidgets.QColorDialog.getColor()
        if color.isValid():
            rgb = color.getRgbF()[:3]
            props['material']['color'] = rgb
            vtk_app.change_color(rgb)
            self.color_btn.setStyleSheet(f"background-color: {color.name()};")


    def on_material_property_changed(self):
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or not vtk_app.current_actor:
            return
        
        # Ensure actor_properties exists
        if not hasattr(vtk_app, 'actor_properties'):
            vtk_app.actor_properties = {}
        
        actor = vtk_app.current_actor
        
        # Initialize properties if they don't exist
        if actor not in vtk_app.actor_properties:
            self.initialize_actor_properties(vtk_app, actor)
        
        props = vtk_app.actor_properties[actor]
        
        # Update object-specific properties
        props['material']['ambient'] = float(self.ambient_slider.value() / 100.0)
        props['material']['diffuse'] = float(self.diffuse_slider.value() / 100.0)
        props['material']['specular'] = float(self.specular_slider.value() / 100.0)
        props['material']['specular_power'] = int(self.specular_power_slider.value())  # Store as int
        
        # Apply to VTK actor
        property = actor.GetProperty()
        property.SetAmbient(props['material']['ambient'])
        property.SetDiffuse(props['material']['diffuse'])
        property.SetSpecular(props['material']['specular'])
        property.SetSpecularPower(props['material']['specular_power'])
        vtk_app.render_all()
        
    def reset_material(self):
        self.ambient_slider.setValue(30)
        self.diffuse_slider.setValue(70)
        self.specular_slider.setValue(40)
        self.specular_power_slider.setValue(20)        

    # ==================== FUNCTION PARAMS TAB ====================

    def create_function_parameters_tab(self):
        function_tab = QtWidgets.QWidget()
        function_tab.setStyleSheet("""
            QLabel { color: black; }
            QGroupBox { color: black; font-weight: bold; }
            QGroupBox::title { color: black; }
        """)
        
        layout = QtWidgets.QVBoxLayout(function_tab)
        
        # Sinc Function Parameters
        sinc_group = QtWidgets.QGroupBox("Sinc Function Parameters")
        sinc_layout = QtWidgets.QFormLayout(sinc_group)
        
        self.sinc_frequency_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.sinc_frequency_slider.setRange(1, 100)
        self.sinc_frequency_slider.setValue(10)
        self.sinc_frequency_slider.valueChanged.connect(self.on_sinc_parameters_changed_realtime)
        sinc_layout.addRow("Frequency:", self.sinc_frequency_slider)
        self.sinc_frequency_label = QtWidgets.QLabel("1.0")
        sinc_layout.addRow("Value:", self.sinc_frequency_label)
        
        self.sinc_amplitude_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.sinc_amplitude_slider.setRange(1, 100)
        self.sinc_amplitude_slider.setValue(20)
        self.sinc_amplitude_slider.valueChanged.connect(self.on_sinc_parameters_changed_realtime)
        sinc_layout.addRow("Amplitude:", self.sinc_amplitude_slider)
        self.sinc_amplitude_label = QtWidgets.QLabel("2.0")
        sinc_layout.addRow("Value:", self.sinc_amplitude_label)
        
        self.sinc_size_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.sinc_size_slider.setRange(1, 100)
        self.sinc_size_slider.setValue(50)
        self.sinc_size_slider.valueChanged.connect(self.on_sinc_parameters_changed_realtime)
        sinc_layout.addRow("Size:", self.sinc_size_slider)
        self.sinc_size_label = QtWidgets.QLabel("10.0")
        sinc_layout.addRow("Value:", self.sinc_size_label)
        
        sinc_reset_btn = QtWidgets.QPushButton("Reset Sinc to Original")
        sinc_reset_btn.clicked.connect(self.reset_sinc_parameters)
        sinc_layout.addRow(sinc_reset_btn)
        
        layout.addWidget(sinc_group)
        
        # Gaussian Function Parameters
        gaussian_group = QtWidgets.QGroupBox("Gaussian Function Parameters")
        gaussian_layout = QtWidgets.QFormLayout(gaussian_group)
        
        self.gaussian_width_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.gaussian_width_slider.setRange(1, 100)
        self.gaussian_width_slider.setValue(10)
        self.gaussian_width_slider.valueChanged.connect(self.on_gaussian_parameters_changed_realtime)
        gaussian_layout.addRow("Width:", self.gaussian_width_slider)
        self.gaussian_width_label = QtWidgets.QLabel("1.0")
        gaussian_layout.addRow("Value:", self.gaussian_width_label)
        
        self.gaussian_height_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.gaussian_height_slider.setRange(1, 100)
        self.gaussian_height_slider.setValue(30)
        self.gaussian_height_slider.valueChanged.connect(self.on_gaussian_parameters_changed_realtime)
        gaussian_layout.addRow("Height:", self.gaussian_height_slider)
        self.gaussian_height_label = QtWidgets.QLabel("3.0")
        gaussian_layout.addRow("Value:", self.gaussian_height_label)
        
        self.gaussian_size_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.gaussian_size_slider.setRange(1, 100)
        self.gaussian_size_slider.setValue(40)
        self.gaussian_size_slider.valueChanged.connect(self.on_gaussian_parameters_changed_realtime)
        gaussian_layout.addRow("Size:", self.gaussian_size_slider)
        self.gaussian_size_label = QtWidgets.QLabel("8.0")
        gaussian_layout.addRow("Value:", self.gaussian_size_label)
        
        gaussian_reset_btn = QtWidgets.QPushButton("Reset Gaussian to Original")
        gaussian_reset_btn.clicked.connect(self.reset_gaussian_parameters)
        gaussian_layout.addRow(gaussian_reset_btn)
        
        layout.addWidget(gaussian_group)
        
        # Global reset button
        reset_group = QtWidgets.QGroupBox("Reset Controls")
        reset_layout = QtWidgets.QVBoxLayout(reset_group)
        
        global_reset_btn = QtWidgets.QPushButton("Reset All Functions to Original")
        global_reset_btn.clicked.connect(self.reset_all_function_parameters)
        global_reset_btn.setStyleSheet("QPushButton { background-color: #ff6b6b; color: white; font-weight: bold; }")
        reset_layout.addWidget(global_reset_btn)
        
        layout.addWidget(reset_group)
        layout.addStretch()
        
        return function_tab

    def on_sinc_parameters_changed(self):
        freq = self.sinc_frequency_slider.value() / 10.0
        amp = self.sinc_amplitude_slider.value() / 10.0
        size = self.sinc_size_slider.value() / 5.0
        
        self.sinc_frequency_label.setText(f"{freq:.1f}")
        self.sinc_amplitude_label.setText(f"{amp:.1f}")
        self.sinc_size_label.setText(f"{size:.1f}")

    def on_gaussian_parameters_changed(self):
        width = self.gaussian_width_slider.value() / 10.0
        height = self.gaussian_height_slider.value() / 10.0
        size = self.gaussian_size_slider.value() / 5.0
        
        self.gaussian_width_label.setText(f"{width:.1f}")
        self.gaussian_height_label.setText(f"{height:.1f}")
        self.gaussian_size_label.setText(f"{size:.1f}")

    def on_sinc_parameters_changed_realtime(self):
        self.on_sinc_parameters_changed()
        vtk_app = self.get_current_vtk_app()
        if (vtk_app and vtk_app.current_actor and 
            'sinc' in vtk_app.object_names.get(vtk_app.current_actor, "").lower()):
            self.update_sinc_function_realtime()

    def on_gaussian_parameters_changed_realtime(self):
        self.on_gaussian_parameters_changed()
        vtk_app = self.get_current_vtk_app()
        if (vtk_app and vtk_app.current_actor and 
            'gaussian' in vtk_app.object_names.get(vtk_app.current_actor, "").lower()):
            self.update_gaussian_function_realtime()


    # === FUNCTION PARAMETER HANDLERS ===
    def update_sinc_function_realtime(self):
        try:
            freq = self.sinc_frequency_slider.value() / 10.0
            amp = self.sinc_amplitude_slider.value() / 10.0
            size = self.sinc_size_slider.value() / 5.0
            
            vtk_app = self.get_current_vtk_app()
            if not vtk_app or not vtk_app.current_actor:
                return
                
            actor = vtk_app.current_actor
            
            # Update object-specific properties
            if 'function_params' not in vtk_app.actor_properties[actor]:
                vtk_app.actor_properties[actor]['function_params'] = {
                    'type': 'sinc',
                    'frequency': freq,
                    'amplitude': amp,
                    'size': size
                }
            else:
                vtk_app.actor_properties[actor]['function_params'].update({
                    'frequency': freq,
                    'amplitude': amp,
                    'size': size
                })
            
            # Update VTK function
            mapper = actor.GetMapper()
            if not mapper:
                return
                
            new_source = vtk_app.create_adjustable_sinc_function(freq, amp, size)
            if new_source:
                mapper.SetInputConnection(new_source.GetOutputPort())                
                vtk_app.object_names[actor] = f"sinc_function_f{freq:.1f}_a{amp:.1f}"
                vtk_app.calculate_model_stats(actor, "sinc_function")
                vtk_app.render_all()
                
        except Exception as e:
            print(f"Error updating sinc function: {e}")

    def update_gaussian_function_realtime(self):
        try:
            width = self.gaussian_width_slider.value() / 10.0
            height = self.gaussian_height_slider.value() / 10.0
            size = self.gaussian_size_slider.value() / 5.0
            
            vtk_app = self.get_current_vtk_app()
            if not vtk_app or not vtk_app.current_actor:
                return
                
            actor = vtk_app.current_actor
            
            # Update object-specific properties
            if 'function_params' not in vtk_app.actor_properties[actor]:
                vtk_app.actor_properties[actor]['function_params'] = {
                    'type': 'gaussian',
                    'width': width,
                    'height': height,
                    'size': size
                }
            else:
                vtk_app.actor_properties[actor]['function_params'].update({
                    'width': width,
                    'height': height,
                    'size': size
                })
            
            # Update VTK function
            mapper = actor.GetMapper()
            if not mapper:
                return
                
            new_source = vtk_app.create_adjustable_gaussian_function(width, height, size)
            if new_source:
                mapper.SetInputConnection(new_source.GetOutputPort())
                vtk_app.object_names[actor] = f"gaussian_function_w{width:.1f}_h{height:.1f}"
                vtk_app.calculate_model_stats(actor, "gaussian_function")
                vtk_app.render_all()
                
        except Exception as e:
            print(f"Error updating Gaussian function: {e}")

    def reset_sinc_parameters(self):
        self.sinc_frequency_slider.blockSignals(True)
        self.sinc_amplitude_slider.blockSignals(True)
        self.sinc_size_slider.blockSignals(True)
        
        self.sinc_frequency_slider.setValue(10)
        self.sinc_amplitude_slider.setValue(20)
        self.sinc_size_slider.setValue(50)
        
        self.on_sinc_parameters_changed()
        
        self.sinc_frequency_slider.blockSignals(False)
        self.sinc_amplitude_slider.blockSignals(False)
        self.sinc_size_slider.blockSignals(False)
        
        vtk_app = self.get_current_vtk_app()
        if (vtk_app and vtk_app.current_actor and 
            'sinc' in vtk_app.object_names.get(vtk_app.current_actor, "").lower()):
            self.update_sinc_function_realtime()

    def reset_gaussian_parameters(self):
        self.gaussian_width_slider.blockSignals(True)
        self.gaussian_height_slider.blockSignals(True)
        self.gaussian_size_slider.blockSignals(True)
        
        self.gaussian_width_slider.setValue(10)
        self.gaussian_height_slider.setValue(30)
        self.gaussian_size_slider.setValue(40)
        
        self.on_gaussian_parameters_changed()
        
        self.gaussian_width_slider.blockSignals(False)
        self.gaussian_height_slider.blockSignals(False)
        self.gaussian_size_slider.blockSignals(False)
        
        vtk_app = self.get_current_vtk_app()
        if (vtk_app and vtk_app.current_actor and 
            'gaussian' in vtk_app.object_names.get(vtk_app.current_actor, "").lower()):
            self.update_gaussian_function_realtime()

    def reset_all_function_parameters(self):
        self.reset_sinc_parameters()
        self.reset_gaussian_parameters()

    # === LIGHTING HANDLERS ===
    def update_lighting_for_actor(self, actor, lighting_props):
        """Update lighting for specific actor"""
        if not hasattr(self, 'lighting_tab'):
            return
            
        # Update lighting tab with actor-specific lighting
        property = actor.GetProperty()
        property.SetAmbient(lighting_props.get('ambient_intensity', 0.1))
        property.SetDiffuse(lighting_props.get('diffuse_intensity', 0.7))
        property.SetSpecular(lighting_props.get('specular_intensity', 0.5))
        property.SetSpecularPower(lighting_props.get('specular_power', 30.0))

    def update_lighting_tab_for_current_scene(self):
        """Update lighting tab with current scene's lighting controls"""
        if not self.current_scene:
            return
            
        # Remove existing lighting tab if it exists
        lighting_tab_index = -1
        for i in range(self.properties_tab_widget.count()):
            if self.properties_tab_widget.tabText(i) == "Lighting":
                lighting_tab_index = i
                break
        
        if lighting_tab_index >= 0:
            self.properties_tab_widget.removeTab(lighting_tab_index)
        
        # Create new lighting tab for current scene
        lighting_controls = self.current_scene['lighting_controls']
        lighting_tab = LightingTab(lighting_controls)
        
        # Add lighting tab at the correct position (index 2)
        self.properties_tab_widget.insertTab(2, lighting_tab, "Lighting")

    def update_camera_tab_for_current_scene(self):
        """Update camera tab with current scene's camera controls"""
        if not self.current_scene:
            return
            
        # Remove existing camera tab if it exists
        camera_tab_index = -1
        for i in range(self.properties_tab_widget.count()):
            if self.properties_tab_widget.tabText(i) == "Camera":
                camera_tab_index = i
                break
        
        if camera_tab_index >= 0:
            self.properties_tab_widget.removeTab(camera_tab_index)
        
        # Create new camera tab for current scene
        camera_controls = self.current_scene['camera_controls']
        camera_tab_widget = camera_controls.create_camera_tab()
        
        # Add camera tab at the correct position (index 5)
        self.properties_tab_widget.insertTab(5, camera_tab_widget, "Camera")
        
        # Auto-update the camera UI with current scene's camera state
        camera_controls.update_camera_ui()

    def update_camera_on_scene_change(self):
        """Update camera UI when switching between scenes"""
        if self.current_scene and hasattr(self.current_scene['camera_controls'], 'update_camera_ui'):
            self.current_scene['camera_controls'].update_camera_ui()

    def update_model_details_tab_for_current_scene(self):
        """Update model details tab with current scene's model details panel"""
        if not self.current_scene:
            return
            
        # Remove existing model details tab if it exists
        details_tab_index = -1
        for i in range(self.properties_tab_widget.count()):
            if self.properties_tab_widget.tabText(i) == "Model Details":
                details_tab_index = i
                break
        
        if details_tab_index >= 0:
            self.properties_tab_widget.removeTab(details_tab_index)
        
        # Create new model details tab for current scene
        model_details_panel = self.current_scene['model_details_panel']
        
        # ModelDetailsPanel is already a complete widget, so we can use it directly
        # Wrap it in a container with proper styling
        details_container = QtWidgets.QWidget()
        details_layout = QtWidgets.QVBoxLayout(details_container)
        details_layout.addWidget(model_details_panel)
        
        # Add model details tab at the correct position (index 4)
        self.properties_tab_widget.insertTab(4, details_container, "Model Details")

    # ==================== PROPERTIES PANEL ====================

    def create_properties_panel(self):
        """Properties panel with its own tab widget for different property categories"""
        dock = QtWidgets.QDockWidget("Properties", self)
        dock.setFixedWidth(400)
        
        properties_widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(properties_widget)
        
        # PROPERTIES TAB WIDGET - for transform, material, lighting, etc.
        self.properties_tab_widget = QtWidgets.QTabWidget()
        
        # Transform tab
        transform_tab = self.create_transform_tab()
        self.properties_tab_widget.addTab(transform_tab, "Transform")
        
        # Material tab
        material_tab = self.create_material_tab()
        self.properties_tab_widget.addTab(material_tab, "Material")
        
        # Lighting tab - create placeholder initially
        lighting_placeholder = QtWidgets.QLabel("No scene loaded\nCreate or load a scene to access lighting controls")
        lighting_placeholder.setAlignment(QtCore.Qt.AlignCenter)
        self.properties_tab_widget.addTab(lighting_placeholder, "Lighting")
        
        # Function Parameters tab
        function_tab = self.create_function_parameters_tab()
        self.properties_tab_widget.addTab(function_tab, "Function Params")
        self.properties_tab_widget.setTabVisible(3, False)
         
        # Details tab - create placeholder initially
        details_placeholder = QtWidgets.QLabel("No scene loaded\nCreate or load a scene to access model details")
        details_placeholder.setAlignment(QtCore.Qt.AlignCenter)
        self.properties_tab_widget.addTab(details_placeholder, "Model Details")
        
        # Camera tab - create placeholder initially
        camera_placeholder = QtWidgets.QLabel("No scene loaded\nCreate or load a scene to access camera controls")
        camera_placeholder.setAlignment(QtCore.Qt.AlignCenter)
        self.properties_tab_widget.addTab(camera_placeholder, "Camera")
        
        layout.addWidget(self.properties_tab_widget)
        dock.setWidget(properties_widget)
        
        return dock

    def create_scene_panel(self):
        """Panel showing all objects in current scene"""
        dock = QtWidgets.QDockWidget("Scene Outline", self)
        dock.setFixedWidth(250)
        
        scene_widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(scene_widget)
        
        # Scene selection combo box
        scene_selection_layout = QtWidgets.QHBoxLayout()
        scene_selection_layout.addWidget(QtWidgets.QLabel("Scene:"))
        self.scene_combo = QtWidgets.QComboBox()
        self.scene_combo.currentTextChanged.connect(self.on_scene_combo_changed)
        scene_selection_layout.addWidget(self.scene_combo)
        layout.addLayout(scene_selection_layout)
        
        # Scene tree for objects
        self.scene_tree = QtWidgets.QTreeWidget()
        self.scene_tree.setHeaderLabels(["Objects"])
        self.scene_tree.itemClicked.connect(self.on_scene_item_clicked)
        
        # Context menu for scene tree
        self.scene_tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.scene_tree.customContextMenuRequested.connect(self.show_scene_tree_context_menu)
        
        layout.addWidget(self.scene_tree)
        
        # Refresh button
        refresh_btn = QtWidgets.QPushButton("Refresh Outline")
        refresh_btn.clicked.connect(self.update_scene_tree)
        layout.addWidget(refresh_btn)
        
        dock.setWidget(scene_widget)
        return dock

    def update_scene_combo(self):
        """Update scene selection combo box"""
        if not hasattr(self, 'scene_combo'):
            return
            
        self.scene_combo.blockSignals(True)
        self.scene_combo.clear()
        
        for tab_widget, scene_data in self.scenes.items():
            self.scene_combo.addItem(scene_data['name'])
        
        # Select current scene
        if self.current_scene:
            current_index = self.scene_combo.findText(self.current_scene['name'])
            if current_index >= 0:
                self.scene_combo.setCurrentIndex(current_index)
        
        self.scene_combo.blockSignals(False)

    def on_scene_combo_changed(self, scene_name):
        """Switch scenes when combo box selection changes"""
        for tab_widget, scene_data in self.scenes.items():
            if scene_data['name'] == scene_name:
                # Find the tab index and switch to it
                index = self.scene_tab_widget.indexOf(tab_widget)
                if index >= 0:
                    self.scene_tab_widget.setCurrentIndex(index)
                break

    def update_scene_tree(self):
        """Update the scene hierarchy for current scene - FIXED VERSION"""
        # Update scene combo first
        self.update_scene_combo()
        
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            self.scene_tree.clear()
            return
            
        self.scene_tree.clear()
        
        # Add ALL objects to tree
        for i, actor in enumerate(vtk_app.actors):
            obj_name = vtk_app.object_names.get(actor, f"Object_{i+1}")
            item = QtWidgets.QTreeWidgetItem([obj_name])
            
            # Store actor reference in item
            item.setData(0, QtCore.Qt.UserRole, i)
            
            # Highlight selected object in the tree (but don't change 3D color)
            if actor == vtk_app.current_actor:
                item.setBackground(0, QtGui.QBrush(QtGui.QColor(255, 128, 0)))  # Orange background in tree
                item.setForeground(0, QtGui.QBrush(QtGui.QColor(0, 0, 0)))  # Black text for contrast
            else:
                item.setBackground(0, QtGui.QBrush(QtGui.QColor(0, 0, 0, 0)))  # Transparent background
                item.setForeground(0, QtGui.QBrush(QtGui.QColor(255, 255, 255)))  # White text
            
            # Add object type as tooltip
            obj_type = self.get_object_type(vtk_app, actor)
            item.setToolTip(0, f"Type: {obj_type}\nClick to select")
            self.scene_tree.addTopLevelItem(item)
        
        # Auto-expand the tree
        self.scene_tree.expandAll()

    def get_object_type(self, vtk_app, actor):
        """Get the type of object for display in scene outline"""
        obj_name = vtk_app.object_names.get(actor, "").lower()
        
        if "cube" in obj_name:
            return "Cube"
        elif "sphere" in obj_name:
            return "Sphere"
        elif "cylinder" in obj_name:
            return "Cylinder"
        elif "cone" in obj_name:
            return "Cone"
        elif "torus" in obj_name:
            return "Torus"
        elif "loaded" in obj_name:
            return "Imported Model"
        elif "sinc" in obj_name:
            return "Sinc Function"
        elif "gaussian" in obj_name:
            return "Gaussian Function"
        else:
            return "3D Object"
        
    def on_scene_item_clicked(self, item, column):
        """Handle scene tree item selection - FIXED VERSION"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        index = item.data(0, QtCore.Qt.UserRole)
        if 0 <= index < len(vtk_app.actors):
            actor = vtk_app.actors[index]
            vtk_app.current_actor = actor  # Set as current selection
            print(f"Selected from outline: {vtk_app.object_names.get(actor, 'Unknown')}")
            
            # Update UI to show this object's properties
            self.update_ui_from_selection()
            
            # Refresh the tree to show new selection highlight
            self.update_scene_tree()

    def show_scene_tree_context_menu(self, position):
        """Show context menu for scene tree items"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app:
            return
            
        item = self.scene_tree.itemAt(position)
        if not item:
            return
            
        index = item.data(0, QtCore.Qt.UserRole)
        if 0 <= index < len(vtk_app.actors):
            actor = vtk_app.actors[index]
            
            menu = QtWidgets.QMenu(self)
            
            # Select action
            select_action = menu.addAction("Select Object")
            select_action.triggered.connect(lambda: self.select_object_from_tree(index))
            
            # Delete action
            delete_action = menu.addAction("Delete Object")
            delete_action.triggered.connect(lambda: self.delete_object_from_tree(index))
            
            # Rename action
            rename_action = menu.addAction("Rename Object")
            rename_action.triggered.connect(lambda: self.rename_object_from_tree(index, item))
            
            menu.exec_(self.scene_tree.viewport().mapToGlobal(position))

    def select_object_from_tree(self, index):
        """Select object from scene tree context menu"""
        vtk_app = self.get_current_vtk_app()
        if vtk_app and 0 <= index < len(vtk_app.actors):
            actor = vtk_app.actors[index]
            vtk_app.select_actor(actor)
            self.update_ui_from_selection()

    def delete_object_from_tree(self, index):
        """Delete object from scene tree context menu"""
        vtk_app = self.get_current_vtk_app()
        if vtk_app and 0 <= index < len(vtk_app.actors):
            actor = vtk_app.actors[index]
            
            # If this is the current actor, clear selection first
            if actor == vtk_app.current_actor:
                vtk_app.current_actor = None
            
            # Remove from renderer
            vtk_app.renderer.RemoveActor(actor)
            
            # Remove from tracking structures
            if actor in vtk_app.actors:
                vtk_app.actors.remove(actor)
            if actor in vtk_app.model_stats:
                del vtk_app.model_stats[actor]
            if actor in vtk_app.actor_colors:
                del vtk_app.actor_colors[actor]
            if actor in vtk_app.actor_shading_modes:
                del vtk_app.actor_shading_modes[actor]
            if actor in vtk_app.object_names:
                del vtk_app.object_names[actor]
            
            vtk_app.render_all()
            self.update_scene_tree()
            self.update_ui_from_selection()

    def rename_object_from_tree(self, index, item):
        """Rename object from scene tree context menu"""
        vtk_app = self.get_current_vtk_app()
        if not vtk_app or index >= len(vtk_app.actors):
            return
            
        actor = vtk_app.actors[index]
        current_name = vtk_app.object_names.get(actor, f"Object_{index+1}")
        
        new_name, ok = QtWidgets.QInputDialog.getText(
            self, "Rename Object", "Enter new name:", text=current_name
        )
        
        if ok and new_name:
            vtk_app.object_names[actor] = new_name
            item.setText(0, new_name)

    def setup_mouse_interaction_for_scene(self, vtk_app, vtk_widget):
        """Simple mouse interaction - just update selection"""
        if not vtk_app or not vtk_widget:
            return
        
        # Store reference to vtk_widget
        vtk_app.vtk_widget = vtk_widget
        
        # Simple click handler
        def on_click(obj, event):
            interactor = vtk_app.window.GetInteractor()
            click_pos = interactor.GetEventPosition()
            self.simple_pick(vtk_app, click_pos)
        
        vtk_widget.GetRenderWindow().GetInteractor().AddObserver("LeftButtonPressEvent", on_click)

    def simple_pick(self, vtk_app, click_pos):
        """Simple picking that doesn't mess with colors"""
        if not vtk_app or not vtk_app.renderer:
            return
        
        picker = vtk.vtkPropPicker()
        picker.Pick(click_pos[0], click_pos[1], 0, vtk_app.renderer)
        
        picked_actor = picker.GetActor()
        vtk_app.current_actor = picked_actor  # Set selection (could be None)
        
        if picked_actor:
            print(f"Selected: {vtk_app.object_names.get(picked_actor, 'Unknown')}")
        else:
            print("Deselected all objects")
        
        # Update UI and scene outline
        self.update_ui_from_selection()
        self.update_scene_tree()

    def on_left_click(self, vtk_app, obj, event):
        """Handle left mouse click for object picking"""
        if not vtk_app:
            return
            
        interactor = vtk_app.window.GetInteractor()
        click_pos = interactor.GetEventPosition()
        
        # Call the picking function
        self.pick_actor(vtk_app, click_pos)
        self.update_ui_from_selection()

    def pick_actor(self, vtk_app, click_pos):
        """Pick an actor at the given screen position"""
        if not vtk_app or not vtk_app.renderer:
            return
        
        # Create a picker
        picker = vtk.vtkPropPicker()
        picker.Pick(click_pos[0], click_pos[1], 0, vtk_app.renderer)
        
        picked_actor = picker.GetActor()
        
        if picked_actor:
            # Deselect previous actor (but DON'T change its color)
            if vtk_app.current_actor and vtk_app.current_actor != picked_actor:
                # Just update the selection, don't modify appearance
                pass
            
            # Select new actor (but DON'T change its color)
            vtk_app.current_actor = picked_actor
            
            print(f"Selected: {vtk_app.object_names.get(picked_actor, 'Unknown')}")
            
            # Ensure properties exist for this actor
            if not hasattr(vtk_app, 'actor_properties'):
                vtk_app.actor_properties = {}
            
            if picked_actor not in vtk_app.actor_properties:
                self.initialize_actor_properties(vtk_app, picked_actor)
        
        else:
            # Clicked on empty space - deselect all
            vtk_app.current_actor = None
            print("Deselected all objects")
        
        vtk_app.render_all()
        self.update_scene_tree()  # Refresh the scene outline to show selection

    # ==================== MENU BAR ====================

    def create_menus(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('File')
    
        # Scene management
        new_scene_action = QtWidgets.QAction('New Scene', self)
        new_scene_action.setShortcut('Ctrl+N')
        new_scene_action.triggered.connect(self.create_new_scene)
        
        load_scene_action = QtWidgets.QAction('Load Scene', self)
        load_scene_action.setShortcut('Ctrl+O')
        load_scene_action.triggered.connect(self.load_scene_to_new_tab)
        
        close_scene_action = QtWidgets.QAction('Close Scene', self)
        close_scene_action.setShortcut('Ctrl+W')
        close_scene_action.triggered.connect(self.close_current_scene)

        exit_action = QtWidgets.QAction('Exit', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.setStatusTip('Exit application')
        exit_action.triggered.connect(self.close_application)
        
        file_menu.addAction(new_scene_action)
        file_menu.addAction(load_scene_action)
        file_menu.addAction(close_scene_action)
        file_menu.addAction(exit_action)
        file_menu.addSeparator()
        
        # View menu with camera options
        view_menu = menubar.addMenu('View')
        
        camera_menu = view_menu.addMenu('Camera Views')
        view_actions = [
            ('Perspective', 'Perspective'), ('Orthographic', 'Orthographic'),
            ('Front View', 'Front'), ('Back View', 'Back'), ('Top View', 'Top'),
            ('Bottom View', 'Bottom'), ('Left View', 'Left'), ('Right View', 'Right'),
            ('Isometric View', 'Isometric')
        ]
        
        for name, view_type in view_actions:
            action = QtWidgets.QAction(name, self)
            action.triggered.connect(lambda checked, v=view_type: self.set_view_for_app(self.get_current_vtk_app(), v))
            camera_menu.addAction(action)
        
        # Add menu
        add_menu = menubar.addMenu('Add')
        mesh_menu = add_menu.addMenu('Mesh')
        mesh_types = [
            ('Cube', 'cube'), ('Sphere', 'sphere'), ('Cylinder', 'cylinder'),
            ('Cone', 'cone'), ('Torus', 'torus'), ('Plane', 'plane')
        ]
        for name, obj_type in mesh_types:
            action = QtWidgets.QAction(name, self)
            action.triggered.connect(lambda checked, t=obj_type: self.add_object_to_scene(t))
            mesh_menu.addAction(action)

    def close_application(self):
        """Safely close the application with confirmation"""
        reply = QtWidgets.QMessageBox.question(
            self, 
            'Confirm Exit',
            'Are you sure you want to exit VTK Blender?',
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )
        
        if reply == QtWidgets.QMessageBox.Yes:
            print("Closing VTK Blender...")
            
            # Clean up all VTK scenes
            for tab_widget, scene_data in self.scenes.items():
                vtk_app = scene_data['vtk_app']
                if hasattr(vtk_app, 'cleanup'):
                    vtk_app.cleanup()
                elif vtk_app.renderer:
                    vtk_app.renderer.RemoveAllViewProps()
            
            # Close the application
            QtWidgets.QApplication.quit()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())