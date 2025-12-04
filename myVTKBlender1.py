import sys
import numpy as np
import os
import vtk
from PyQt5 import QtWidgets, QtCore, QtGui
from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from vtk.util.colors import cornflower # Fixed color import

class myVTK:
    def __init__(self):
        self.colors = vtk.vtkNamedColors()
        self.actors = []
        self.mappers = []
        self.sources = []
        self.renderer = None
        self.window = None
        self.interactor = None
        self.current_object = 'cube'
        self.current_color = (1.0, 1.0, 1.0)
        self.current_shading = 'Solid'
        
        # Enhanced model statistics and object management
        self.model_stats = {}
        self.current_actor = None
        self.actor_colors = {}  # Store original colors for selection
        self.object_names = {}  # Store names for objects
        self.actor_shading_modes = {}  # NEW: Store individual shading modes for each actor
         # ADD THESE NEW PROPERTIES:
        self.actor_properties = {}  # Store individual properties for each actor
        self.selected_actors = []   # Track multiple selections
        
        # Reference objects
        self.reference_objects = {
            'axes': None,
            'grid_xy': None, 
            'grid_xz': None,
            'grid_yz': None
        }
        
            
        # Picking functionality
        self.picker = vtk.vtkPropPicker()
        

############################# Axis & Grid in Scene (START) ##################################

    def create_reference_axes(self):
        """Create X, Y, Z reference axes"""
        # Create axes actor
        axes = vtk.vtkAxesActor()
        
        # Set axes properties
        axes.SetTotalLength(5, 5, 5)  # Length of each axis
        axes.SetShaftTypeToLine()
        axes.SetCylinderRadius(0.02)
        
        # Get the text properties for each axis
        x_text_prop = axes.GetXAxisCaptionActor2D().GetCaptionTextProperty()
        y_text_prop = axes.GetYAxisCaptionActor2D().GetCaptionTextProperty()
        z_text_prop = axes.GetZAxisCaptionActor2D().GetCaptionTextProperty()
        
        font_size = 5  # Adjust this value to make x, y, z smaller/larger
        x_text_prop.SetFontSize(font_size)
        y_text_prop.SetFontSize(font_size)
        z_text_prop.SetFontSize(font_size)
        
        # Set axis label colors
        x_text_prop.SetColor(1, 0, 0)  # Red X
        y_text_prop.SetColor(0, 1, 0)  # Green Y
        z_text_prop.SetColor(0, 0, 1)  # Blue Z

        axes.SetConeRadius(0.2)      # Size of the arrow cones
        axes.SetSphereRadius(0.3)    # Size of the origin sphere
        
        # Store for later access
        self.reference_axes = axes
        return axes

    def create_grid_plane(self, plane='xy', size=10, subdivisions=10):
        """Create a grid plane (XY, XZ, or YZ plane)"""
        # Create plane source
        plane_source = vtk.vtkPlaneSource()
        plane_source.SetResolution(subdivisions, subdivisions)
        
        # Set plane orientation and size
        if plane == 'xy':
            plane_source.SetOrigin(-size/2, -size/2, 0)
            plane_source.SetPoint1(size/2, -size/2, 0)
            plane_source.SetPoint2(-size/2, size/2, 0)
        elif plane == 'xz':
            plane_source.SetOrigin(-size/2, 0, -size/2)
            plane_source.SetPoint1(size/2, 0, -size/2)
            plane_source.SetPoint2(-size/2, 0, size/2)
        elif plane == 'yz':
            plane_source.SetOrigin(0, -size/2, -size/2)
            plane_source.SetPoint1(0, size/2, -size/2)
            plane_source.SetPoint2(0, -size/2, size/2)
        
        # Create mapper
        grid_mapper = vtk.vtkPolyDataMapper()
        grid_mapper.SetInputConnection(plane_source.GetOutputPort())
        
        # Create actor with wireframe representation
        grid_actor = vtk.vtkActor()
        grid_actor.SetMapper(grid_mapper)
        grid_actor.GetProperty().SetRepresentationToWireframe()
        grid_actor.GetProperty().SetColor(0.5, 0.5, 0.5)  # Gray color
        grid_actor.GetProperty().SetOpacity(0.3)  # Semi-transparent
        grid_actor.GetProperty().SetLineWidth(1)
        grid_actor.GetProperty().LightingOff()# Light should not interfere with grid visibility
        # Make the grid pickable but not interfere with regular object selection
        grid_actor.PickableOff()
        
        return grid_actor

    def setup_reference_objects(self):
        """Initialize all reference objects (axes and grids)"""
        # Create reference axes
        self.reference_axes = self.create_reference_axes()
        
        # Create grid planes
        self.grid_xy = self.create_grid_plane('xy', size=20, subdivisions=20)
        self.grid_xz = self.create_grid_plane('xz', size=20, subdivisions=20)
        self.grid_yz = self.create_grid_plane('yz', size=20, subdivisions=20)
        
        # Store all reference objects
        self.reference_objects = {
            'axes': self.reference_axes,
            'grid_xy': self.grid_xy,
            'grid_xz': self.grid_xz,
            'grid_yz': self.grid_yz
        }
        
        # Initially hide all reference objects
        self.hide_all_reference_objects()
        
        print("✓ Reference objects (axes and grids) created")

    def show_reference_object(self, object_type):
        """Show specific reference object"""
        if hasattr(self, 'reference_objects') and object_type in self.reference_objects:
            if self.renderer:
                # Remove first to avoid duplicates
                self.renderer.RemoveActor(self.reference_objects[object_type])
                self.renderer.AddActor(self.reference_objects[object_type])
                print(f"✓ Showing {object_type}")

    def hide_reference_object(self, object_type):
        """Hide specific reference object"""
        if hasattr(self, 'reference_objects') and object_type in self.reference_objects:
            if self.renderer:
                self.renderer.RemoveActor(self.reference_objects[object_type])
                print(f"✓ Hiding {object_type}")

    def show_all_reference_objects(self):
        """Show all reference objects"""
        if hasattr(self, 'reference_objects'):
            for obj_type, obj in self.reference_objects.items():
                self.show_reference_object(obj_type)
            print("✓ Showing all reference objects")

    def hide_all_reference_objects(self):
        """Hide all reference objects"""
        if hasattr(self, 'reference_objects'):
            for obj_type, obj in self.reference_objects.items():
                self.hide_reference_object(obj_type)
            print("✓ Hiding all reference objects")

    def toggle_reference_object(self, object_type):
        """Toggle specific reference object visibility without recursion"""
        if hasattr(self, 'reference_objects') and object_type in self.reference_objects:
            if self.renderer:
                # Check if object is currently in renderer
                actors = self.renderer.GetActors()
                actors.InitTraversal()
                found = False
                for i in range(actors.GetNumberOfItems()):
                    actor = actors.GetNextItem()
                    if actor == self.reference_objects[object_type]:
                        found = True
                        break
                
                if found:
                    self.renderer.RemoveActor(self.reference_objects[object_type])
                    print(f"✓ Hiding {object_type}")
                    return False  # Now hidden
                else:
                    self.renderer.AddActor(self.reference_objects[object_type])
                    print(f"✓ Showing {object_type}")
                    return True   # Now visible
        return None

############################# Axis & Grid in Scene (END) ##################################
        
    def create_object(self, object_type, **kwargs):
        print(f"Creating {object_type} object...")

        source = None
        mapper = None
        poly_data = None  # Initialize poly_data here
        
        if object_type == "sphere":
            source = vtk.vtkSphereSource()
            source.SetCenter(kwargs.get('center', [0, 0, 0]))
            source.SetRadius(kwargs.get('radius', 1.0))
            source.SetPhiResolution(50)
            source.SetThetaResolution(50)
        elif object_type == 'cube':
            source = vtk.vtkCubeSource()
            source.SetCenter(kwargs.get('center', [0, 0, 0]))
            source.SetXLength(kwargs.get('size', 2))
            source.SetYLength(kwargs.get('size', 2))
            source.SetZLength(kwargs.get('size', 2))
        elif object_type == 'cylinder':
            source = vtk.vtkCylinderSource()
            source.SetCenter(kwargs.get('center', [0, 0, 0]))
            source.SetRadius(kwargs.get('radius', 0.5))
            source.SetHeight(kwargs.get('height', 2.0))
            source.SetResolution(50)
        elif object_type == 'cone':
            source = vtk.vtkConeSource()
            source.SetCenter(kwargs.get('center', [0, 0, 0]))
            source.SetRadius(kwargs.get('radius', 1.0))
            source.SetHeight(kwargs.get('height', 2.0))
            source.SetResolution(50)
        elif object_type == 'torus':
            torus = vtk.vtkParametricTorus()
            torus.SetRingRadius(1.5)
            torus.SetCrossSectionRadius(0.5)
            source = vtk.vtkParametricFunctionSource()
            source.SetParametricFunction(torus)
            source.Update()
        elif object_type == 'plane':
            source = vtk.vtkPlaneSource()
            source.SetOrigin(-1, -1, 0)
            source.SetPoint1(1, -1, 0)
            source.SetPoint2(-1, 1, 0)
            source.Update()
        # Parametric objects
        elif object_type == 'mobius':
            mobius = vtk.vtkParametricMobius()
            mobius.SetMinimumV(-0.25)
            mobius.SetMaximumV(0.25)
            source = vtk.vtkParametricFunctionSource()
            source.SetParametricFunction(mobius)
            source.Update()
        elif object_type == 'boy':
            boy = vtk.vtkParametricBoy()
            source = vtk.vtkParametricFunctionSource()
            source.SetParametricFunction(boy)
            source.Update()
        # Platonic solids (Source format)
        elif object_type == 'tetrahedron':
            source = vtk.vtkPlatonicSolidSource()
            source.SetSolidTypeToTetrahedron()
            source.Update()
            source.GetOutput().GetCellData().SetScalars(None)
        elif object_type == 'octahedron':
            source = vtk.vtkPlatonicSolidSource()
            source.SetSolidTypeToOctahedron()
            source.Update()
            source.GetOutput().GetCellData().SetScalars(None)
        elif object_type == 'icosahedron':
            source = vtk.vtkPlatonicSolidSource()
            source.SetSolidTypeToIcosahedron()
            source.Update()
            source.GetOutput().GetCellData().SetScalars(None)
        elif object_type == 'dodecahedron':
            source = vtk.vtkPlatonicSolidSource()
            source.SetSolidTypeToDodecahedron()
            source.Update()
            source.GetOutput().GetCellData().SetScalars(None)
                    
        # Reduced cube
        elif object_type == 'reduced_cube':
            cube = vtk.vtkCubeSource()
            cube.SetXLength(2)
            cube.SetYLength(2)
            cube.SetZLength(2)
            cube.Update()
            
            triangle_filter = vtk.vtkTriangleFilter()
            triangle_filter.SetInputConnection(cube.GetOutputPort())
            triangle_filter.Update()
            
            decimate = vtk.vtkQuadricClustering()
            decimate.SetInputConnection(triangle_filter.GetOutputPort())
            decimate.SetNumberOfDivisions(8, 8, 8)
            decimate.Update()
            
            clean_filter = vtk.vtkCleanPolyData()
            clean_filter.SetInputConnection(decimate.GetOutputPort())
            clean_filter.Update()
            
            source = clean_filter
            
        # Cell-based objects
        elif object_type == 'convex_point_set':
            poly_data = self.create_convex_point_set()
        elif object_type == 'tessellated_cell':
            poly_data = self.create_tessellated_cell()
        elif object_type == 'poly_line':
            poly_data = self.create_poly_line()
        elif object_type == 'triangle_strip':
            poly_data = self.create_triangle_strip()
        elif object_type == 'quad_mesh':
            poly_data = self.create_quad_mesh()
        elif object_type == 'hexahedron_cell':
            poly_data = self.create_hexahedron_cell()
        elif object_type == 'tetrahedron_cell':
            poly_data = self.create_tetrahedron_cell()
        elif object_type == 'voxel_grid':
            poly_data = self.create_voxel_grid()
            
        # Implicit functions and iso-surfaces
        elif object_type == 'sphere_implicit':
            source = self.create_sphere_implicit()
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(source.GetOutputPort())
            mapper.ScalarVisibilityOff()

        elif object_type == 'ellipsoid_implicit':
            source = self.create_ellipsoid_implicit()
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(source.GetOutputPort())
            mapper.ScalarVisibilityOff()
        
        # Functional 3D data
        elif object_type == 'sinc_function':
            self.sinc_frequency = kwargs.get('frequency', 1.0)
            self.sinc_amplitude = kwargs.get('amplitude', 2.0)
            self.sinc_size = kwargs.get('size', 10.0)
            source = self.create_adjustable_sinc_function(
                self.sinc_frequency, 
                self.sinc_amplitude, 
                self.sinc_size
            )
        elif object_type == 'gaussian_function':
            self.gaussian_width = kwargs.get('width', 1.0)
            self.gaussian_height = kwargs.get('height', 3.0)
            self.gaussian_size = kwargs.get('size', 8.0)
            source = self.create_adjustable_gaussian_function(
                self.gaussian_width,
                self.gaussian_height, 
                self.gaussian_size
            )
        else:
            print(f"Unknown object type: {object_type}")
            return None

        # Create mapper based on object type
        if mapper is None:
            mapper = vtk.vtkPolyDataMapper()
            
            if object_type in ['convex_point_set', 'tessellated_cell', 'poly_line', 
                            'triangle_strip', 'quad_mesh', 'hexahedron_cell', 
                            'tetrahedron_cell', 'voxel_grid']:
                # For cell-based objects that return vtkPolyData
                mapper.SetInputData(poly_data)
                self.sources.append(poly_data)
            else:
                # For all other objects that have GetOutputPort()
                mapper.SetInputConnection(source.GetOutputPort())
                self.sources.append(source)
        
        self.mappers.append(mapper)
        
        actor = self.create_actor(mapper)
        
        # Store object name
        obj_count = sum(1 for stats in self.model_stats.values() if stats['type'] == object_type)
        self.object_names[actor] = f"{object_type}_{obj_count + 1}"
        
        # Apply current shading mode to the new actor
        self.apply_shading_mode(actor, self.current_shading)
        
        # Store model statistics
        self.calculate_model_stats(actor, object_type)
        
        self.current_object = object_type
        self.current_actor = actor
        return actor
    
    def create_convex_point_set(self):
        """Create a convex point set (polyhedron)"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(1, 1, 0)
        points.InsertNextPoint(0, 1, 0)
        points.InsertNextPoint(0, 0, 1)
        points.InsertNextPoint(1, 0, 1)
        points.InsertNextPoint(1, 1, 1)
        points.InsertNextPoint(0, 1, 1)
        
        # Create a convex point set cell
        convex = vtk.vtkConvexPointSet()
        for i in range(8):
            convex.GetPointIds().InsertId(i, i)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(convex)
        
        poly_data = vtk.vtkPolyData()
        poly_data.SetPoints(points)
        poly_data.SetPolys(cells)
        
        return poly_data

    def create_tessellated_cell(self):
        """Create a tessellated cell"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(2, 0, 0)
        points.InsertNextPoint(2, 2, 0)
        points.InsertNextPoint(0, 2, 0)
        points.InsertNextPoint(1, 1, 2)

        # Create a tessellated box
        tessellated = vtk.vtkTessellatedBoxSource()
        tessellated.SetBounds(0, 2, 0, 2, 0, 2)
        tessellated.SetLevel(3)
        tessellated.QuadsOn()
        tessellated.Update()

        # Return the poly data output
        return tessellated.GetOutput()

    def create_poly_line(self):
        """Create a poly line"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(1, 1, 0)
        points.InsertNextPoint(0, 1, 0)
        points.InsertNextPoint(0, 0, 1)  # Add some 3D variation
        
        poly_line = vtk.vtkPolyLine()
        poly_line.GetPointIds().SetNumberOfIds(5)
        for i in range(5):
            poly_line.GetPointIds().SetId(i, i)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(poly_line)
        
        poly_data = vtk.vtkPolyData()
        poly_data.SetPoints(points)
        poly_data.SetLines(cells)
        
        return poly_data

    def create_triangle_strip(self):
        """Create a triangle strip"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(0, 1, 0)
        points.InsertNextPoint(1, 1, 0)
        points.InsertNextPoint(0, 2, 0)
        points.InsertNextPoint(1, 2, 0)
        
        triangle_strip = vtk.vtkTriangleStrip()
        triangle_strip.GetPointIds().SetNumberOfIds(6)
        for i in range(6):
            triangle_strip.GetPointIds().SetId(i, i)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(triangle_strip)
        
        poly_data = vtk.vtkPolyData()
        poly_data.SetPoints(points)
        poly_data.SetStrips(cells)
        
        return poly_data

    def create_quad_mesh(self):
        """Create a quad mesh"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(1, 1, 0)
        points.InsertNextPoint(0, 1, 0)
        points.InsertNextPoint(0, 0, 1)
        points.InsertNextPoint(1, 0, 1)
        points.InsertNextPoint(1, 1, 1)
        points.InsertNextPoint(0, 1, 1)
        
        # Create quad cells
        quad1 = vtk.vtkQuad()
        quad1.GetPointIds().SetId(0, 0)
        quad1.GetPointIds().SetId(1, 1)
        quad1.GetPointIds().SetId(2, 2)
        quad1.GetPointIds().SetId(3, 3)
        
        quad2 = vtk.vtkQuad()
        quad2.GetPointIds().SetId(0, 4)
        quad2.GetPointIds().SetId(1, 5)
        quad2.GetPointIds().SetId(2, 6)
        quad2.GetPointIds().SetId(3, 7)
        
        quad3 = vtk.vtkQuad()
        quad3.GetPointIds().SetId(0, 0)
        quad3.GetPointIds().SetId(1, 4)
        quad3.GetPointIds().SetId(2, 7)
        quad3.GetPointIds().SetId(3, 3)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(quad1)
        cells.InsertNextCell(quad2)
        cells.InsertNextCell(quad3)
        
        poly_data = vtk.vtkPolyData()
        poly_data.SetPoints(points)
        poly_data.SetPolys(cells)
        
        return poly_data

    def create_hexahedron_cell(self):
        """Create a hexahedron cell"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(1, 1, 0)
        points.InsertNextPoint(0, 1, 0)
        points.InsertNextPoint(0, 0, 1)
        points.InsertNextPoint(1, 0, 1)
        points.InsertNextPoint(1, 1, 1)
        points.InsertNextPoint(0, 1, 1)
        
        hexahedron = vtk.vtkHexahedron()
        for i in range(8):
            hexahedron.GetPointIds().SetId(i, i)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(hexahedron)
        
        unstructured_grid = vtk.vtkUnstructuredGrid()
        unstructured_grid.SetPoints(points)
        unstructured_grid.InsertNextCell(hexahedron.GetCellType(), hexahedron.GetPointIds())
        
        # Convert to polydata for visualization
        geometry_filter = vtk.vtkGeometryFilter()
        geometry_filter.SetInputData(unstructured_grid)
        geometry_filter.Update()
        
        return geometry_filter.GetOutput()

    def create_tetrahedron_cell(self):
        """Create a tetrahedron cell"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(0.5, 1, 0)
        points.InsertNextPoint(0.5, 0.5, 1)
        
        tetra = vtk.vtkTetra()
        for i in range(4):
            tetra.GetPointIds().SetId(i, i)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(tetra)
        
        unstructured_grid = vtk.vtkUnstructuredGrid()
        unstructured_grid.SetPoints(points)
        unstructured_grid.InsertNextCell(tetra.GetCellType(), tetra.GetPointIds())
        
        # Convert to polydata for visualization
        geometry_filter = vtk.vtkGeometryFilter()
        geometry_filter.SetInputData(unstructured_grid)
        geometry_filter.Update()
        
        return geometry_filter.GetOutput()

    def create_voxel_grid(self):
        """Create a voxel grid"""
        points = vtk.vtkPoints()
        points.InsertNextPoint(0, 0, 0)
        points.InsertNextPoint(1, 0, 0)
        points.InsertNextPoint(0, 1, 0)
        points.InsertNextPoint(1, 1, 0)
        points.InsertNextPoint(0, 0, 1)
        points.InsertNextPoint(1, 0, 1)
        points.InsertNextPoint(0, 1, 1)
        points.InsertNextPoint(1, 1, 1)
        
        voxel = vtk.vtkVoxel()
        for i in range(8):
            voxel.GetPointIds().SetId(i, i)
        
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(voxel)
        
        unstructured_grid = vtk.vtkUnstructuredGrid()
        unstructured_grid.SetPoints(points)
        unstructured_grid.InsertNextCell(voxel.GetCellType(), voxel.GetPointIds())
        
        # Convert to polydata for visualization
        geometry_filter = vtk.vtkGeometryFilter()
        geometry_filter.SetInputData(unstructured_grid)
        geometry_filter.Update()
        
        return geometry_filter.GetOutput()
        
     # Implicit functions and iso-surfaces
    def create_sphere_implicit(self):
        """Create sphere using implicit function"""
        sphere = vtk.vtkSphere()
        sphere.SetCenter(0, 0, 0)
        sphere.SetRadius(1.0)
        
        sample = vtk.vtkSampleFunction()
        sample.SetImplicitFunction(sphere)
        sample.SetModelBounds(-2, 2, -2, 2, -2, 2)
        sample.SetSampleDimensions(50, 50, 50)
        sample.ComputeNormalsOff()
        
        contour = vtk.vtkContourFilter()
        contour.SetInputConnection(sample.GetOutputPort())
        contour.SetValue(0, 0.0)
        
        return contour
    
    def create_ellipsoid_implicit(self):
        """Create ellipsoid using implicit function"""
        quadric = vtk.vtkQuadric()
        quadric.SetCoefficients(1, 2, 3, 0, 0, 0, 0, 0, 0, -1)
        
        sample = vtk.vtkSampleFunction()
        sample.SetImplicitFunction(quadric)
        sample.SetModelBounds(-2, 2, -2, 2, -2, 2)
        sample.SetSampleDimensions(50, 50, 50)
        
        contour = vtk.vtkContourFilter()
        contour.SetInputConnection(sample.GetOutputPort())
        contour.SetValue(0, 0.0)
        
        return contour

    # Functional 3D data
    def create_adjustable_sinc_function(self, frequency=1.0, amplitude=2.0, size=10.0):
        """Create adjustable sinc function surface"""
        try:
            grid = vtk.vtkStructuredGrid()
            points = vtk.vtkPoints()
            
            dim = 50
            grid.SetDimensions(dim, dim, 1)
            
            for j in range(dim):
                y = size * (j - dim/2) / dim
                for i in range(dim):
                    x = size * (i - dim/2) / dim
                    r = np.sqrt(x*x + y*y) * frequency
                    if r == 0:
                        r = 1e-10
                    z = (np.sin(r) / r) * amplitude
                    points.InsertNextPoint(x, y, z)
            
            grid.SetPoints(points)
            
            surface = vtk.vtkDelaunay2D()
            surface.SetInputData(grid)
            surface.Update()
            
            return surface
        except Exception as e:
            print(f"Error creating adjustable sinc: {e}")
            return self.create_fallback_surface()

    def create_adjustable_gaussian_function(self, width=1.0, height=3.0, size=8.0):
        """Create adjustable Gaussian function surface"""
        try:
            grid = vtk.vtkStructuredGrid()
            points = vtk.vtkPoints()
            
            dim = 50
            grid.SetDimensions(dim, dim, 1)
            
            for j in range(dim):
                y = size * (j - dim/2) / dim
                for i in range(dim):
                    x = size * (i - dim/2) / dim
                    r2 = (x*x + y*y) / (width * width)
                    z = np.exp(-r2) * height
                    points.InsertNextPoint(x, y, z)
            
            grid.SetPoints(points)
            
            surface = vtk.vtkDelaunay2D()
            surface.SetInputData(grid)
            surface.Update()
            
            return surface
        except Exception as e:
            print(f"Error creating adjustable Gaussian: {e}")
            return self.create_fallback_surface()

    def create_fallback_surface(self):
        """Create a fallback surface if functional data fails"""
        sphere = vtk.vtkSphereSource()
        sphere.SetRadius(1.5)
        sphere.SetPhiResolution(30)
        sphere.SetThetaResolution(30)
        return sphere
    
    def load_vtk_file(self, filename):
        """Load VTK format file and add to current scene"""
        try:
            # Check if file exists
            if not os.path.exists(filename):
                print(f"❌ VTK file not found: {filename}")
                return None
            
            reader = None
            output = None
            
            # Determine the correct reader based on file extension
            if filename.endswith('.vtk'):
                # For legacy .vtk files, try structured grid reader first (since your file is structured grid)
                try:
                    print("Trying StructuredGridReader...")
                    reader = vtk.vtkStructuredGridReader()
                    reader.SetFileName(filename)
                    reader.Update()
                    
                    # Convert structured grid to polydata using geometry filter
                    geometry_filter = vtk.vtkStructuredGridGeometryFilter()
                    geometry_filter.SetInputConnection(reader.GetOutputPort())
                    geometry_filter.Update()
                    output = geometry_filter.GetOutput()
                    print("✓ Successfully loaded as StructuredGrid")
                    
                except Exception as structured_error:
                    print(f"Not a structured grid: {structured_error}")
                    try:
                        # Fall back to polydata reader
                        reader = vtk.vtkPolyDataReader()
                        reader.SetFileName(filename)
                        reader.Update()
                        output = reader.GetOutput()
                        print("✓ Successfully loaded as PolyData")
                    except Exception as poly_error:
                        print(f"Not a polydata file: {poly_error}")
                        return None
                        
            elif filename.endswith('.vtp'):
                reader = vtk.vtkXMLPolyDataReader()
                reader.SetFileName(filename)
                reader.Update()
                output = reader.GetOutput()
                
            elif filename.endswith('.vtu'):
                reader = vtk.vtkXMLUnstructuredGridReader()
                reader.SetFileName(filename)
                reader.Update()
                # Convert unstructured grid to polydata
                geometry_filter = vtk.vtkGeometryFilter()
                geometry_filter.SetInputConnection(reader.GetOutputPort())
                geometry_filter.Update()
                output = geometry_filter.GetOutput()
                
            elif filename.endswith('.vts'):
                reader = vtk.vtkXMLStructuredGridReader()
                reader.SetFileName(filename)
                reader.Update()
                # Convert structured grid to polydata
                geometry_filter = vtk.vtkStructuredGridGeometryFilter()
                geometry_filter.SetInputConnection(reader.GetOutputPort())
                geometry_filter.Update()
                output = geometry_filter.GetOutput()
                
            elif filename.endswith('.stl'):
                reader = vtk.vtkSTLReader()
                reader.SetFileName(filename)
                reader.Update()
                output = reader.GetOutput()
                
            elif filename.endswith('.obj'):
                reader = vtk.vtkOBJReader()
                reader.SetFileName(filename)
                reader.Update()
                output = reader.GetOutput()
                
            elif filename.endswith('.ply'):
                reader = vtk.vtkPLYReader()
                reader.SetFileName(filename)
                reader.Update()
                output = reader.GetOutput()
                
            else:
                print(f"Unsupported file format: {filename}")
                return None
            
            # Check if we have valid output
            if not output or output.GetNumberOfPoints() == 0:
                print("❌ No valid geometry data found in file")
                return None
            
            # Create mapper and actor
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputData(output)
            
            actor = self.create_actor(mapper)
            
            # Generate a clean name for the object
            base_name = os.path.basename(filename)
            object_name = os.path.splitext(base_name)[0]
            self.object_names[actor] = f"Loaded_{object_name}"
            
            # Calculate and store model statistics
            self.calculate_model_stats(actor, "loaded_file")
            
            # Store the reader and any filters for cleanup
            self.sources.append(reader)
            if 'geometry_filter' in locals():
                self.sources.append(geometry_filter)
            
            print(f"✓ Successfully loaded: {filename}")
            print(f"✓ Data type: {output.GetClassName()}")
            print(f"✓ Points: {output.GetNumberOfPoints()}, Cells: {output.GetNumberOfCells()}")
            return actor
        
        except Exception as e:
            print(f"❌ Error loading file {filename}: {e}")
            import traceback
            traceback.print_exc()
            return None
        
    def load_3d_file_formats(self, filename):
        """Load various 3D file formats - alias for load_vtk_file"""
        return self.load_vtk_file(filename)

    def add_object_to_scene(self, object_type, **kwargs):
        """Add object without clearing existing scene"""
        print(f"Adding {object_type} to scene...")
        actor = self.create_object(object_type, **kwargs)
        if actor and self.renderer:
            self.renderer.AddActor(actor)
            self.select_actor(actor)  # Select the new object
            self.calculate_model_stats(actor, object_type)
            self.renderer.ResetCamera()
            self.render_all()
        return actor

    # In the create_actor method, add default shading mode:

    def create_actor(self, mapper):
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(self.current_color)
        
        # Set some nice default material properties
        actor.GetProperty().SetAmbient(0.3)
        actor.GetProperty().SetDiffuse(0.7)
        actor.GetProperty().SetSpecular(0.4)
        actor.GetProperty().SetSpecularPower(20)
        
        self.actors.append(actor)
        self.actor_colors[actor] = self.current_color  # Store individual color for this actor
        self.actor_shading_modes[actor] = self.current_shading  # Store default shading mode
        
        print(f"Actor created for {self.current_object} with color {self.current_color}")
        return actor
    
    def set_view_name(self, view_name):
        """Apply the different camera views to the scene"""
        print(f"Setting camera view to: {view_name}")
        
        camera = self.renderer.GetActiveCamera()
        
        if view_name == 'Perspective':
            camera.SetParallelProjection(False)
            print("Camera: Perspective projection")
            
        elif view_name == 'Orthographic':
            camera.SetParallelProjection(True)
            print("Camera: Orthographic projection")
            
        elif view_name == 'Front':
            camera.SetPosition(0, 0, 10)  # Increased distance
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
            print("Camera: Front view")
            
        elif view_name == 'Back':
            camera.SetPosition(0, 0, -10)  # Increased distance
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
            print("Camera: Back view")
            
        elif view_name == 'Top':
            camera.SetPosition(0, 10, 0)  # Increased distance
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 0, 1)
            print("Camera: Top view")
            
        elif view_name == 'Bottom':
            camera.SetPosition(0, -10, 0)  # Increased distance
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 0, -1)
            print("Camera: Bottom view")
            
        elif view_name == 'Left':
            camera.SetPosition(-10, 0, 0)  # Increased distance
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
            print("Camera: Left view")
            
        elif view_name == 'Right':
            camera.SetPosition(10, 0, 0)  # Increased distance
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
            print("Camera: Right view")
            
        elif view_name == 'Isometric':
            camera.SetPosition(8, 8, 8)  # Nice isometric view
            camera.SetFocalPoint(0, 0, 0)
            camera.SetViewUp(0, 1, 0)
            print("Camera: Isometric view")

        self.renderer.ResetCamera()
        self.window.Render()

    def get_camera_info(self):
        """Get current camera information for display"""
        camera = self.renderer.GetActiveCamera()
        info = {
            'position': camera.GetPosition(),
            'focal_point': camera.GetFocalPoint(),
            'view_up': camera.GetViewUp(),
            'view_angle': camera.GetViewAngle(),
            'parallel_scale': camera.GetParallelScale(),
            'projection': 'Orthographic' if camera.GetParallelProjection() else 'Perspective'
        }
        return info

################### SHADING MODE (START) #######################3
    def apply_shading_mode(self, actor, shading_mode):
        """Apply different shading modes to a specific actor and store the mode"""
        property = actor.GetProperty()
        
        # Store the shading mode for this specific actor
        self.actor_shading_modes[actor] = shading_mode
        
        # Get this actor's stored color
        actor_color = self.actor_colors.get(actor, (1.0, 1.0, 1.0))
        
        # Handle selection outline - only show outline if this is the selected actor
        
        property.EdgeVisibilityOff()
        
        if shading_mode == 'Solid':
            property.SetRepresentationToSurface()
            property.SetPointSize(1)
            property.SetColor(actor_color)
            print(f"Applied Solid shading to {self.object_names.get(actor, 'object')}")
            
        elif shading_mode == 'Wireframe':
            property.SetRepresentationToWireframe()
            property.SetLineWidth(2)
            # For wireframe, use a modified version of the actor's color
            wireframe_color = (actor_color[0] * 0.8, actor_color[1] * 0.8, actor_color[2] * 0.8)
            property.SetColor(wireframe_color)
            print(f"Applied Wireframe shading to {self.object_names.get(actor, 'object')}")
            
        elif shading_mode == 'Points':
            property.SetRepresentationToPoints()
            property.SetPointSize(4)
            # For points, use a bright version of the actor's color
            points_color = (min(actor_color[0] * 1.2, 1.0), 
                        min(actor_color[1] * 1.2, 1.0), 
                        min(actor_color[2] * 1.2, 1.0))
            property.SetColor(points_color)
            print(f"Applied Points shading to {self.object_names.get(actor, 'object')}")
            
        elif shading_mode == 'Surface with Edges':
            property.SetRepresentationToSurface()
            # For Surface with Edges mode, we want black edges, not orange selection edges
            if actor == self.current_actor:
                # Show both black edges and orange selection outline
                property.EdgeVisibilityOn()
                property.SetEdgeColor(0, 0, 0)  # Black edges for the surface
                property.SetLineWidth(1)
            else:
                property.EdgeVisibilityOn()
                property.SetEdgeColor(0, 0, 0)  # Black edges
                property.SetLineWidth(1)
            property.SetColor(actor_color)
            print(f"Applied Surface with Edges shading to {self.object_names.get(actor, 'object')}")
            
    def change_shading_mode(self, shading_mode):
        """Change shading mode ONLY for the selected object and store it"""
        print(f"Changing shading mode to: {shading_mode} for selected object")
        
        if self.current_actor:
            # Store the new shading mode for this specific actor
            self.actor_shading_modes[self.current_actor] = shading_mode
            self.current_shading = shading_mode
            
            # Apply the shading mode with selection highlight
            self.apply_shading_mode(self.current_actor, shading_mode)
            self.render_all()

################### SHADING MODE (END) #######################3

################### CALCULATE MODEL STATISTICS (START) #######################3

    def calculate_model_stats(self, actor, object_type, source_path=None):
        """Safely calculate and store detailed model statistics for geometric or imported models."""
        import vtk

        try:
            mapper = actor.GetMapper()
            if not mapper:
                print("No mapper found for actor.")
                return None

            poly_data = mapper.GetInput()
            if not poly_data or poly_data.GetNumberOfPoints() == 0:
                print("No valid polydata found for actor.")
                return None

            # --- Clean polydata (remove duplicate points) ---
            clean_filter = vtk.vtkCleanPolyData()
            clean_filter.SetInputData(poly_data)
            clean_filter.Update()
            clean_poly_data = clean_filter.GetOutput()

            # --- Compute center of mass ---
            center = (0.0, 0.0, 0.0)
            try:
                center_filter = vtk.vtkCenterOfMass()
                center_filter.SetInputData(clean_poly_data)
                center_filter.SetUseScalarsAsWeights(False)
                center_filter.Update()
                center = center_filter.GetCenter()
            except Exception:
                pass

            # --- Triangulate for area/volume ---
            tri = vtk.vtkTriangleFilter()
            tri.SetInputData(clean_poly_data)
            tri.Update()

            surface_area = 0.0
            volume = 0.0
            if clean_poly_data.GetNumberOfCells() > 0 and clean_poly_data.GetNumberOfPoints() > 2:
                try:
                    mass = vtk.vtkMassProperties()
                    mass.SetInputConnection(tri.GetOutputPort())
                    mass.Update()
                    surface_area = float(mass.GetSurfaceArea() or 0.0)
                    volume = float(mass.GetVolume() or 0.0)
                    if not (0.0 <= volume < 1e12):
                        volume = 0.0
                except Exception:
                    pass

            # --- Detect file type ---
            ext = ""
            if source_path:
                ext = os.path.splitext(source_path)[1].lower()
            is_3ds = ext == ".3ds" or "3ds" in str(object_type).lower()

            # --- Build stats based on type ---
            if is_3ds:
                # Minimal for .3ds
                stats = {
                    'type': '3D Studio Scene (.3ds)',
                    'bounds': tuple(round(b, 3) for b in clean_poly_data.GetBounds()),
                    'center': tuple(round(c, 3) for c in center),
                    'source_path': source_path
                }
            else:
                # Full for .obj, .vtk, etc.
                stats = {
                    'type': object_type,
                    'original_points': poly_data.GetNumberOfPoints(),
                    'clean_points': clean_poly_data.GetNumberOfPoints(),
                    'cells': clean_poly_data.GetNumberOfCells(),
                    'bounds': tuple(round(b, 3) for b in clean_poly_data.GetBounds()),
                    'center': tuple(round(c, 3) for c in center),
                    'surface_area': round(surface_area, 3),
                    'volume': round(volume, 3),
                    'source_path': source_path
                }

            # --- Store ---
            self.model_stats[actor] = stats

            print(f"\nStats for {self.object_names.get(actor, 'object')}:")
            for k, v in stats.items():
                print(f"  {k}: {v}")

            return stats

        except Exception as e:
            print(f"Error calculating stats: {e}")
            import traceback
            traceback.print_exc()
            return None


    def setup_picking(self):
        """Enable object selection with mouse clicks"""
        print("Setting up object picking...")
        self.picker = vtk.vtkPropPicker()
        
    def on_pick(self, click_pos):
        """Handle mouse pick events"""
        self.picker.Pick(click_pos[0], click_pos[1], 0, self.renderer)
        picked_actor = self.picker.GetActor()
        
        if picked_actor:
            self.select_actor(picked_actor)
            return True
        return False
    
    def get_scene_info(self):
        """Get information about the current scene"""
        return {
            'object_count': len(self.actors),
            'selected_object': self.object_names.get(self.current_actor, None),
            'selected_type': self.model_stats.get(self.current_actor, {}).get('type', None) if self.current_actor else None
        }
        
################### CALCULATE MODEL STATISTICS (END) #######################3

################### ACTOR (START) #######################3


    def select_actor(self, actor):
        """Select an actor using outline highlighting instead of changing main color"""
        print(f"Selected actor: {self.object_names.get(actor, 'Unknown')}")
        
        # Deselect previous actor - restore its normal appearance
        if self.current_actor and self.current_actor != actor:
            # Remove outline from previous actor
            self.current_actor.GetProperty().EdgeVisibilityOff()
            
            # Restore the previous actor's individual color and shading
            previous_color = self.actor_colors.get(self.current_actor, (1, 1, 1))
            self.current_actor.GetProperty().SetColor(previous_color)
            
            previous_shading = self.actor_shading_modes.get(self.current_actor, 'Solid')
            self.apply_shading_mode(self.current_actor, previous_shading)
        
        # Select new actor
        self.current_actor = actor
        
        # Apply selection outline instead of changing main color
        actor.GetProperty().EdgeVisibilityOn()
        actor.GetProperty().SetEdgeColor(1.0, 0.5, 0.0)  # Orange outline
        actor.GetProperty().SetLineWidth(3)  # Thicker outline for visibility
        
        # Keep the actor's actual color
        current_color = self.actor_colors.get(actor, (1.0, 1.0, 1.0))
        actor.GetProperty().SetColor(current_color)
        self.current_color = current_color
        
        # Apply the stored shading mode
        current_shading = self.actor_shading_modes.get(actor, 'Solid')
        self.current_shading = current_shading
        self.apply_shading_mode(actor, current_shading)
        
        self.render_all()

    ################### ACTOR (END) #######################3


    def update_transform(self, position, rotation, scale):
        """Update actor transform from UI controls"""
        if self.current_actor:
            # Position
            self.current_actor.SetPosition(position)
            
            # Rotation
            self.current_actor.SetOrientation(rotation)
            
            # Scale
            self.current_actor.SetScale(scale)
            
            self.render_all()
            print(f"Updated transform - Pos: {position}, Rot: {rotation}, Scale: {scale}")

    ################### EXPORT STL (START) #######################3

    def export_stl(self, filename="exported_model.stl"):
        """Export current scene to STL"""
        if not self.actors:
            print("No objects to export")
            return False
            
        try:
            writer = vtk.vtkSTLWriter()
            writer.SetFileName(filename)
            
            # Combine all actors into one polydata
            append_filter = vtk.vtkAppendPolyData()
            for actor in self.actors:
                if actor.GetMapper().GetInput():
                    append_filter.AddInputData(actor.GetMapper().GetInput())
            
            append_filter.Update()
            writer.SetInputData(append_filter.GetOutput())
            writer.Write()
            print(f"Exported {len(self.actors)} objects to {filename}")
            return True
        except Exception as e:
            print(f"Export error: {e}")
            return False
################### EXPORT STL (END) #######################3

################### DELETION (START) #######################3


    def clear_scene(self):
        """Clear all objects from scene"""
        for actor in self.actors:
            if self.renderer:
                self.renderer.RemoveActor(actor)
        
        self.actors.clear()
        self.mappers.clear()
        self.sources.clear()
        self.model_stats.clear()
        self.actor_colors.clear()
        self.object_names.clear()
        self.current_actor = None
        
        if self.renderer:
            self.renderer.ResetCamera()
            self.render_all()
        
        print("Scene cleared")

    def delete_selected_object(self):
        """Delete the currently selected object"""
        if self.current_actor and self.renderer:
            self.renderer.RemoveActor(self.current_actor)
            self.actors.remove(self.current_actor)
            
            # Clean up references
            if self.current_actor in self.model_stats:
                del self.model_stats[self.current_actor]
            if self.current_actor in self.actor_colors:  # UPDATED: Use actor_colors
                del self.actor_colors[self.current_actor]
            if self.current_actor in self.actor_shading_modes:
                del self.actor_shading_modes[self.current_actor]
            if self.current_actor in self.object_names:
                del self.object_names[self.current_actor]
            
            # Select another actor if available
            if self.actors:
                self.current_actor = self.actors[-1]
                self.select_actor(self.current_actor)
            else:
                self.current_actor = None
            
            self.render_all()
            print("Deleted selected object")

################### DELETION (END) #######################3


################### RENDERING PIPELINE (START) #######################3


    def setup_rendering_pipeline(self, vtk_widget):
        print("Setting up rendering pipeline...")
        self.renderer = vtk.vtkRenderer()
        self.renderer.SetBackground(0.1, 0.1, 0.1)
        
        # Setup camera with better default position
        camera = self.renderer.GetActiveCamera()
        camera.SetPosition(5, 5, 5)
        camera.SetFocalPoint(0, 0, 0)
        camera.SetViewUp(0, 1, 0)
        
        # SIMPLE LIGHTING SETUP (like Tutorial 5)
        # Remove automatic light creation
        self.renderer.AutomaticLightCreationOff()
        
        # Clear any existing lights
        self.renderer.RemoveAllLights()
        
        # Add a simple light like Tutorial 5
        self.light = vtk.vtkLight()
        self.light.SetPosition(0, 0, 1)  # Default position like Tutorial 5
        self.light.SetColor(1, 1, 1)
        self.light.SetIntensity(1.0)
        self.light.SwitchOn()
        self.renderer.AddLight(self.light)
        
        # Store the light for later access by lighting controls
        self.main_light = self.light
        
        self.renderer.SetAmbient(0.3, 0.3, 0.3)
        
        self.window = vtk_widget.GetRenderWindow()
        self.window.AddRenderer(self.renderer)
        self.interactor = self.window.GetInteractor()
        
        # Setup picking
        self.setup_picking()
        
        # Add orientation widget (small axes in corner)
        self.add_axes_widget()
        
        # Setup reference objects (axes and grids)
        self.setup_reference_objects()
        
        print("Rendering pipeline setup complete")
    
    def add_axes_widget(self):
        axes = vtk.vtkAxesActor()
        axes_widget = vtk.vtkOrientationMarkerWidget()
        axes_widget.SetOutlineColor(0.93, 0.57, 0.13)
        axes_widget.SetOrientationMarker(axes)
        axes_widget.SetInteractor(self.interactor)
        axes_widget.SetViewport(0.0, 0.0, 0.2, 0.2)
        axes_widget.SetEnabled(1)
        axes_widget.InteractiveOn()

    def create_scene(self):
        """Create scene with only the current actor"""
        print("Creating scene...")
        if self.renderer:
            self.renderer.RemoveAllViewProps()
            
            if self.current_actor:
                self.renderer.AddActor(self.current_actor)
                print(f"Added {self.current_object} to scene")
            
            self.renderer.ResetCamera()
            print("Scene created and camera reset")

    def render_all(self):
        print("Rendering scene...")
        if hasattr(self, 'window') and self.window:
            self.window.Render()
        
        if not self.interactor.GetInitialized():
            self.interactor.Initialize()
        print("Scene rendered and interactor initialized")
        
    def change_object(self, object_type, **kwargs):
        print(f"Changing object to: {object_type}")
        self.clear_scene()
        self.add_object_to_scene(object_type, **kwargs)

    def change_color(self, color):
        """Change color ONLY for the selected object"""
        print(f"Changing color to {color}")
        self.current_color = color
        if self.current_actor:
            self.current_actor.GetProperty().SetColor(color)
            self.actor_colors[self.current_actor] = color  # Update stored color for this actor
            self.render_all()

    ################### RENDERING PIPELINE (END) #######################
    
    def move_light(self, position):
        """Move light source around object - exactly like Tutorial 5"""
        try:
            if hasattr(self, 'main_light'):
                x, y, z = position
                self.main_light.SetPosition(x, y, z)
                
                # Force render update
                self.render_all()
                    
                print(f"Light moved to position: ({x:.1f}, {y:.1f}, {z:.1f})")
            else:
                print("No main_light found")
                
        except Exception as e:
            print(f"Error moving light: {e}")

  

    def reset_camera(self):
        """Reset camera to default view"""
        if self.renderer:
            self.renderer.ResetCamera()
            if hasattr(self, 'window'):
                self.window.Render()
            print("Camera reset to default view")

    def set_view_name(self, view_name):
        """Set camera to specific view"""
        if not self.renderer:
            return
            
        camera = self.renderer.GetActiveCamera()
        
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
        
        if hasattr(self, 'window'):
            self.window.Render()
        print(f"View changed to: {view_name}")

    def change_shading_mode(self, shading_mode):
        """Change shading mode for selected object or all objects"""
        if shading_mode == "Solid":
            # Set all actors to solid
            for actor in self.actors:
                actor.GetProperty().SetRepresentationToSurface()
        elif shading_mode == "Wireframe":
            # Set all actors to wireframe
            for actor in self.actors:
                actor.GetProperty().SetRepresentationToWireframe()
        elif shading_mode == "Points":
            # Set all actors to points
            for actor in self.actors:
                actor.GetProperty().SetRepresentationToPoints()
        elif shading_mode == "Surface with Edges":
            # Set all actors to surface with edges
            for actor in self.actors:
                actor.GetProperty().SetRepresentationToSurface()
                actor.GetProperty().EdgeVisibilityOn()
        
        # Store the shading mode for the current actor if one is selected
        if self.current_actor:
            self.actor_shading_modes[self.current_actor] = shading_mode
        
        if hasattr(self, 'window'):
            self.window.Render()
        print(f"Shading changed to: {shading_mode}")

    def cleanup(self):
        """Clean up VTK resources when scene is closed"""
        try:
            if hasattr(self, 'renderer') and self.renderer:
                self.renderer.RemoveAllViewProps()
            if hasattr(self, 'window') and self.window:
                self.window.Finalize()
            print("VTK resources cleaned up")
        except Exception as e:
            print(f"Error during cleanup: {e}")


    def start(self, vtk_widget):
        print("=" * 60)
        print("Starting BlenderStyleVTK Application")
        print("=" * 60)
        
        self.setup_rendering_pipeline(vtk_widget)
        self.add_object_to_scene('cube')
        self.render_all()
        
        print("VTK application started successfully")
        print("=" * 60)