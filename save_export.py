import vtk
import os
import json
import base64
from datetime import datetime


class ModelExporter:
    def __init__(self, renderer, vtk_app):
        self.renderer = renderer
        self.vtk_app = vtk_app
        self.file_format_version = "1.1"

    def save_complete_scene(self, filename):
        """Save everything in the scene to a single file with separate geometry files"""
        try:
            print("=== SAVE DEBUG ===")
            print(f"Renderer: {self.renderer}")
            print(f"VTK App: {self.vtk_app}")
            print(f"VTK App has actors: {hasattr(self.vtk_app, 'actors')}")
            
            # Check if we have a renderer
            if not self.renderer:
                print("❌ No renderer")
                return False

            # Get actors from renderer if vtk_app.actors is empty
            if not hasattr(self.vtk_app, 'actors') or not self.vtk_app.actors:
                print("⚠️ No actors in vtk_app.actors, getting from renderer...")
                actors = self._get_actors_from_renderer()
            else:
                actors = self.vtk_app.actors
            
            print(f"Found {len(actors)} actors to save")
            
            if not actors:
                print("❌ No actors found in scene")
                return False

            # Create base filename for geometry files
            base_filename = os.path.splitext(filename)[0]
            geometry_dir = f"{base_filename}_geometry"
            os.makedirs(geometry_dir, exist_ok=True)

            # Create scene data
            scene_data = {
                "metadata": {
                    "export_date": datetime.now().isoformat(),
                    "version": "1.0", 
                    "software": "VTK Blender",
                    "file_format_version": self.file_format_version,
                    "object_count": len(actors),
                    "geometry_directory": geometry_dir
                },
                "objects": []
            }

            # Save each object
            for i, actor in enumerate(actors):
                print(f"Saving actor {i}: {actor}")
                
                # Skip reference objects
                if self._is_reference_object(actor):
                    print(f"  - Skipping reference object")
                    continue
                
                # Get object name with fallback
                if hasattr(self.vtk_app, 'object_names'):
                    name = self.vtk_app.object_names.get(actor, f"Object_{i}")
                else:
                    name = f"Object_{i}"
                
                obj_data = {
                    "id": i,
                    "name": name,
                    "transform": {
                        "position": list(actor.GetPosition()),
                        "rotation": list(actor.GetOrientation()),
                        "scale": list(actor.GetScale())
                    },
                    "material": self._get_actor_material(actor),
                    "shading_mode": self._get_actor_shading_mode(actor),
                    "geometry_file": None
                }
                
                # Get the geometry data and save to separate file
                polydata = self._get_actor_polydata(actor)
                if polydata:
                    print(f"  - Found polydata with {polydata.GetNumberOfPoints()} points")
                    geometry_filename = self._save_geometry_to_file(polydata, geometry_dir, i, name)
                    obj_data["geometry_file"] = geometry_filename
                    obj_data["geometry_stats"] = {
                        "points": polydata.GetNumberOfPoints(),
                        "cells": polydata.GetNumberOfCells()
                    }
                else:
                    print(f"  - No polydata found for actor {i}")
                
                scene_data["objects"].append(obj_data)

            # Validate scene data before saving
            if not self._validate_scene_data(scene_data):
                print("❌ Scene data validation failed")
                return False

            # Save to file
            with open(filename, 'w') as f:
                json.dump(scene_data, f, indent=2)

            print(f"💾 Scene saved: {filename} with {len(scene_data['objects'])} objects")
            return True
            
        except Exception as e:
            print(f"❌ Error saving scene: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _get_actor_material(self, actor):
        """Extract complete material properties from actor"""
        prop = actor.GetProperty()
        material = {
            "color": list(prop.GetColor()),
            "ambient": prop.GetAmbient(),
            "diffuse": prop.GetDiffuse(),
            "specular": prop.GetSpecular(),
            "specular_power": prop.GetSpecularPower(),
            "opacity": prop.GetOpacity(),
            "representation": prop.GetRepresentation(),
            "point_size": prop.GetPointSize(),
            "line_width": prop.GetLineWidth(),
            "edge_visibility": prop.GetEdgeVisibility(),
            "backface_culling": prop.GetBackfaceCulling(),
            "frontface_culling": prop.GetFrontfaceCulling()
        }
        
        # Try to get color from vtk_app if available
        if hasattr(self.vtk_app, 'actor_colors') and actor in self.vtk_app.actor_colors:
            material["color"] = self.vtk_app.actor_colors[actor]
            
        return material

    # Add to your ModelExporter class if missing:
    def _get_actor_shading_mode(self, actor):
        """Get shading mode with fallback"""
        if hasattr(self.vtk_app, 'actor_shading_modes'):
            return self.vtk_app.actor_shading_modes.get(actor, "Solid")
        else:
            return "Solid"

    def _apply_actor_shading_mode(self, actor, shading_mode):
        """Apply shading mode to actor"""
        if shading_mode == "Solid":
            actor.GetProperty().SetRepresentationToSurface()
        elif shading_mode == "Wireframe":
            actor.GetProperty().SetRepresentationToWireframe()
        elif shading_mode == "Points":
            actor.GetProperty().SetRepresentationToPoints()
        elif shading_mode == "Surface with Edges":
            actor.GetProperty().SetRepresentationToSurface()
            actor.GetProperty().EdgeVisibilityOn()

    def _save_geometry_to_file(self, polydata, geometry_dir, obj_index, obj_name):
        """Save polydata to separate VTK file"""
        try:
            # Create safe filename
            safe_name = "".join(c for c in obj_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_name = safe_name.replace(' ', '_')
            filename = f"{geometry_dir}/object_{obj_index:03d}_{safe_name}.vtk"
            
            writer = vtk.vtkPolyDataWriter()
            writer.SetFileName(filename)
            writer.SetInputData(polydata)
            writer.Write()
            
            return os.path.basename(filename)
            
        except Exception as e:
            print(f"❌ Error saving geometry file: {e}")
            return None

    def _get_actors_from_renderer(self):
        """Extract actors from the renderer as fallback"""
        actors = []
        if self.renderer:
            actor_collection = self.renderer.GetActors()
            actor_collection.InitTraversal()
            actor = actor_collection.GetNextItem()
            while actor:
                # Skip reference objects
                if not self._is_reference_object(actor):
                    actors.append(actor)
                actor = actor_collection.GetNextItem()
        return actors

    def _is_reference_object(self, actor):
        """Better reference object detection - only filter known reference objects"""
        # Method 1: Check if actor is explicitly marked as reference
        if hasattr(self.vtk_app, 'reference_objects'):
            if actor in self.vtk_app.reference_objects:
                return True
        
        # Method 2: Check actor name for specific reference keywords
        actor_name = ""
        if hasattr(self.vtk_app, 'object_names'):
            actor_name = self.vtk_app.object_names.get(actor, "").lower()
        
        # Only filter objects with VERY specific reference names
        reference_keywords = ['axis', 'axes', 'grid_xy', 'grid_xz', 'grid_yz']
        if any(keyword in actor_name for keyword in reference_keywords):
            return True
        
        # Method 3: Check for specific object types that are always references
        if 'cube' in actor_name or 'sphere' in actor_name or 'cylinder' in actor_name:
            return False  # These are user objects, not references
        
        # Method 4: Check if it's one of the built-in reference objects
        # (You might need to adjust this based on how your myVTK class creates references)
        if hasattr(self.vtk_app, 'axes_actor') and actor == self.vtk_app.axes_actor:
            return True
        if hasattr(self.vtk_app, 'grid_actors'):
            if actor in self.vtk_app.grid_actors.values():
                return True
        
        # Don't filter based on visual properties - they're too broad
        return False

    def _validate_scene_data(self, scene_data):
        """Validate scene data before saving"""
        required_fields = ['metadata', 'objects']
        if not all(field in scene_data for field in required_fields):
            return False
        
        # Check metadata
        metadata = scene_data['metadata']
        if 'file_format_version' not in metadata:
            return False
        
        # Check objects
        for obj in scene_data['objects']:
            required_obj_fields = ['id', 'name', 'transform', 'material']
            if not all(field in obj for field in required_obj_fields):
                return False
        
        return True

    def load_complete_scene(self, filename):
        """Load everything from a saved scene file"""
        try:
            with open(filename, 'r') as f:
                scene_data = json.load(f)

            # Validate scene data
            if not self._validate_scene_data(scene_data):
                print("❌ Invalid scene file format")
                return False

            # Clear current scene
            if hasattr(self.vtk_app, 'clear_scene'):
                self.vtk_app.clear_scene()
            
            # Get geometry directory
            metadata = scene_data['metadata']
            base_dir = os.path.dirname(filename)
            geometry_dir = metadata.get('geometry_directory', '')
            if geometry_dir:
                geometry_dir = os.path.join(base_dir, geometry_dir)
            
            # Load each object
            loaded_count = 0
            for obj_data in scene_data["objects"]:
                success = self._load_single_object(obj_data, geometry_dir)
                if success:
                    loaded_count += 1

            self.renderer.ResetCamera()
            if hasattr(self.vtk_app, 'render_all'):
                self.vtk_app.render_all()
                
            print(f"📂 Scene loaded: {loaded_count}/{len(scene_data['objects'])} objects")
            return True
            
        except Exception as e:
            print(f"❌ Error loading scene: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _load_single_object(self, obj_data, geometry_dir):
        """Load a single object from scene data"""
        try:
            # Load geometry
            actor = None
            if obj_data.get("geometry_file"):
                geometry_path = os.path.join(geometry_dir, obj_data["geometry_file"])
                if os.path.exists(geometry_path):
                    actor = self._load_geometry_from_file(geometry_path)
            
            # If geometry file loading failed, try embedded geometry (backward compatibility)
            if not actor and "geometry" in obj_data:
                actor = self._load_embedded_geometry(obj_data["geometry"])
            
            if not actor:
                print(f"⚠️ Could not load geometry for {obj_data['name']}")
                return False
            
            # Apply transforms
            transform = obj_data["transform"]
            actor.SetPosition(transform["position"])
            actor.SetOrientation(transform["rotation"])
            actor.SetScale(transform["scale"])
            
            # Apply material
            self._apply_actor_material(actor, obj_data["material"])
            
            # Add to scene
            self.renderer.AddActor(actor)
            self.vtk_app.actors.append(actor)
            self.vtk_app.object_names[actor] = obj_data["name"]
            self.vtk_app.actor_colors[actor] = obj_data["material"]["color"]

            if "shading_mode" in obj_data:
                self._apply_actor_shading_mode(actor, obj_data["shading_mode"])
                self.vtk_app.actor_shading_modes[actor] = obj_data["shading_mode"]
                    
            # Calculate stats if method exists
            if hasattr(self.vtk_app, 'calculate_model_stats'):
                self.vtk_app.calculate_model_stats(actor, "loaded_scene", obj_data["name"])
            
            return True
            
        except Exception as e:
            print(f"❌ Error loading object {obj_data['name']}: {e}")
            return False

    def _load_geometry_from_file(self, geometry_path):
        """Load geometry from separate VTK file"""
        try:
            reader = vtk.vtkPolyDataReader()
            reader.SetFileName(geometry_path)
            reader.Update()
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(reader.GetOutputPort())
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            
            return actor
            
        except Exception as e:
            print(f"❌ Error loading geometry file {geometry_path}: {e}")
            return None

    def _load_embedded_geometry(self, geometry_data):
        """Load geometry from embedded data (backward compatibility)"""
        try:
            reader = vtk.vtkPolyDataReader()
            reader.ReadFromInputStringOn()
            reader.SetInputString(geometry_data)
            reader.Update()
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(reader.GetOutputPort())
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            
            return actor
            
        except Exception as e:
            print(f"❌ Error loading embedded geometry: {e}")
            return None

    def _apply_actor_material(self, actor, material_data):
        """Apply complete material properties to actor"""
        prop = actor.GetProperty()
        prop.SetColor(material_data["color"])
        prop.SetAmbient(material_data["ambient"])
        prop.SetDiffuse(material_data["diffuse"])
        prop.SetSpecular(material_data["specular"])
        prop.SetSpecularPower(material_data["specular_power"])
        prop.SetOpacity(material_data["opacity"])
        prop.SetRepresentation(material_data["representation"])
        prop.SetPointSize(material_data["point_size"])
        prop.SetLineWidth(material_data["line_width"])
        prop.SetEdgeVisibility(material_data["edge_visibility"])
        prop.SetBackfaceCulling(material_data["backface_culling"])
        prop.SetFrontfaceCulling(material_data["frontface_culling"])

    def _get_actor_polydata(self, actor):
        """Extract polydata from an actor's mapper."""
        try:
            mapper = actor.GetMapper()
            if mapper:
                input_data = mapper.GetInput()
                if isinstance(input_data, vtk.vtkPolyData):
                    return input_data
                # Try to get input connection
                if mapper.GetNumberOfInputConnections(0) > 0:
                    alg = mapper.GetInputConnection(0, 0).GetProducer()
                    alg.Update()
                    return alg.GetOutput()
        except Exception as e:
            print(f"Error extracting polydata: {e}")
        return None

    def export_stl(self, filename, actor=None):
        """Export single actor or all actors to STL with multi-object support"""
        try:
            if actor:
                actors_to_export = [actor]
            else:
                actors_to_export = self.vtk_app.actors
            
            if not actors_to_export:
                print("❌ No objects to export")
                return False
            
            if len(actors_to_export) == 1:
                return self._export_single_stl(actors_to_export[0], filename)
            else:
                return self._export_combined_stl(actors_to_export, filename)
            
        except Exception as e:
            print(f"❌ Error exporting STL: {e}")
            return False

    def _export_single_stl(self, actor, filename):
        """Export a single actor to STL"""
        polydata = self._get_actor_polydata(actor)
        if polydata:
            # Apply actor transform to polydata
            transformed_polydata = self._apply_actor_transform_to_polydata(actor, polydata)
            
            writer = vtk.vtkSTLWriter()
            writer.SetFileName(filename)
            writer.SetInputData(transformed_polydata)
            writer.Write()
            print(f"💾 STL exported: {filename}")
            return True
        return False

    def _export_combined_stl(self, actors, filename):
        """Combine multiple actors into one STL file"""
        try:
            append_filter = vtk.vtkAppendPolyData()
            exported_count = 0
            
            for actor in actors:
                # Skip reference objects
                if self._is_reference_object(actor):
                    continue
                    
                polydata = self._get_actor_polydata(actor)
                if polydata:
                    # Apply the actor's transform to the polydata
                    transformed_polydata = self._apply_actor_transform_to_polydata(actor, polydata)
                    append_filter.AddInputData(transformed_polydata)
                    exported_count += 1
            
            if exported_count == 0:
                print("❌ No valid objects to export")
                return False
            
            append_filter.Update()
            
            # Clean the combined polydata
            cleaner = vtk.vtkCleanPolyData()
            cleaner.SetInputConnection(append_filter.GetOutputPort())
            cleaner.Update()
            
            writer = vtk.vtkSTLWriter()
            writer.SetFileName(filename)
            writer.SetInputConnection(cleaner.GetOutputPort())
            writer.Write()
            
            print(f"💾 Combined STL exported: {filename} with {exported_count} objects")
            return True
            
        except Exception as e:
            print(f"❌ Error combining STL: {e}")
            return False

    def _apply_actor_transform_to_polydata(self, actor, polydata):
        """Apply actor's transform directly to polydata"""
        try:
            transform = vtk.vtkTransform()
            transform.Translate(actor.GetPosition())
            transform.RotateZ(actor.GetOrientation()[2])
            transform.RotateX(actor.GetOrientation()[0])
            transform.RotateY(actor.GetOrientation()[1])
            transform.Scale(actor.GetScale())
            
            transform_filter = vtk.vtkTransformPolyDataFilter()
            transform_filter.SetTransform(transform)
            transform_filter.SetInputData(polydata)
            transform_filter.Update()
            
            return transform_filter.GetOutput()
            
        except Exception as e:
            print(f"❌ Error applying transform to polydata: {e}")
            return polydata  # Return original if transformation fails

    def load_stl_file(self, filename):
        """Load an STL file."""
        return self._load_file_format(filename, vtk.vtkSTLReader())

    def load_vtk_file(self, filename):
        """Load a VTK file."""
        return self._load_file_format(filename, vtk.vtkPolyDataReader())

    def _load_file_format(self, filename, reader):
        """Generic file loader for different formats."""
        try:
            reader.SetFileName(filename)
            reader.Update()
            
            # Clean the polydata
            cleaner = vtk.vtkCleanPolyData()
            cleaner.SetInputConnection(reader.GetOutputPort())
            cleaner.Update()
            
            # Create mapper
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(cleaner.GetOutputPort())
            
            # Create actor
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            
            # Set default properties
            property = actor.GetProperty()
            property.SetColor(0.8, 0.8, 0.8)
            property.SetAmbient(0.3)
            property.SetDiffuse(0.7)
            property.SetSpecular(0.4)
            property.SetSpecularPower(20)
            
            base_name = os.path.basename(filename)
            print(f"✅ Successfully loaded: {base_name}")
            return actor
            
        except Exception as e:
            print(f"❌ Error loading file {filename}: {e}")
            return None

    def get_scene_info(self):
        """Get information about the current scene"""
        if not hasattr(self.vtk_app, 'actors'):
            return {"object_count": 0, "details": "No scene data"}
        
        user_objects = [actor for actor in self.vtk_app.actors if not self._is_reference_object(actor)]
        reference_objects = [actor for actor in self.vtk_app.actors if self._is_reference_object(actor)]
        
        return {
            "object_count": len(user_objects),
            "reference_object_count": len(reference_objects),
            "total_objects": len(self.vtk_app.actors)
        }