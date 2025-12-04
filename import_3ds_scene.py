import vtk
import os

class SceneImporter:
    def __init__(self, renderer, vtk_app=None):
        """
        Initialize the importer.
        :param renderer: vtkRenderer instance.
        :param vtk_app: optional reference to main VTK app (to store stats).
        """
        self.renderer = renderer
        self.vtk_app = vtk_app  # optional link to main app

    def import_3ds_scene(self, filename):
        """Import a 3D Studio (.3ds) scene with multiple actors and record stats."""
        if not os.path.exists(filename):
            print(f"❌ File not found: {filename}")
            return []

        print(f"📂 Importing 3D Studio scene: {filename}")
        importer = vtk.vtk3DSImporter()
        importer.SetFileName(filename)
        importer.SetRenderWindow(self.renderer.GetRenderWindow())
        importer.Update()

        print("✅ 3D Studio scene imported successfully.")
        print("🎨 Extracting actors from the 3DS scene...")

        # Extract all actors from the renderer
        actors = self.renderer.GetActors()
        actors.InitTraversal()
        count = actors.GetNumberOfItems()
        print(f"🎭 Found {count} actors in the 3DS scene.")

        actor_list = []
        for i in range(count):
            actor = actors.GetNextActor()
            if not actor:
                continue

            actor_list.append(actor)
            actor.GetProperty().SetColor(1, 1, 1)  # Default white
            print(f"   ➤ Actor {i + 1} added.")

            # --- Optional: link actor stats to vtk_app if available ---
            if self.vtk_app:
                # Temporarily store the current file path for calculate_model_stats()
                self.vtk_app.current_source_path = filename
                stats = self.vtk_app.calculate_model_stats(actor, "loaded_file")

                # Add or update metadata fields
                if stats is not None:
                    stats["type"] = "loaded_file"
                    stats["source_path"] = filename
                    self.vtk_app.model_stats[actor] = stats
                    self.vtk_app.object_names[actor] = os.path.basename(filename)

        # Reset camera view
        self.renderer.ResetCamera()
        self.renderer.GetRenderWindow().Render()
        print("📸 Camera reset to frame imported scene.")

        return actor_list
