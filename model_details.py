import os
from PyQt5 import QtWidgets, QtCore


class CollapsibleSection(QtWidgets.QGroupBox):
    """A collapsible section used for each model entry."""
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.setCheckable(True)
        self.setChecked(True)
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #777;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 4px;
            }
            QGroupBox::indicator {
                width: 16px;
                height: 16px;
            }
        """)
        self.toggled.connect(self.toggle_content)
        self.inner_widget = QtWidgets.QWidget()
        self.inner_layout = QtWidgets.QFormLayout(self.inner_widget)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.inner_widget)
        self.setLayout(layout)

    def toggle_content(self, expanded: bool):
        """Collapse or expand the section."""
        self.inner_widget.setVisible(expanded)

    def add_row(self, label: str, value):
        """Add a single label/value line inside this section."""
        lbl = QtWidgets.QLabel(f"<b>{label}:</b>")
        val = QtWidgets.QLabel(str(value))
        self.inner_layout.addRow(lbl, val)


class ModelDetailsPanel(QtWidgets.QWidget):
    """A scrollable PyQt5 panel displaying all model and imported 3D scene details."""

    def __init__(self, vtk_app):
        super().__init__()
        self.vtk_app = vtk_app
        self.setStyleSheet("""
            QWidget {
                background-color: #f0f0f0;
                color: #000;
            }
            QLabel {
                color: #111;
                font-size: 13px;
            }
        """)
        self.layout = QtWidgets.QVBoxLayout(self)

        # Scroll area to handle many models
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QtWidgets.QWidget()
        self.scroll_layout = QtWidgets.QVBoxLayout(self.scroll_content)
        self.scroll.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll)

    def update_panel(self):
        """Rebuilds all model details dynamically from myVTK.model_stats."""
        # Clear existing content
        for i in reversed(range(self.scroll_layout.count())):
            widget = self.scroll_layout.takeAt(i).widget()
            if widget:
                widget.deleteLater()

        if not getattr(self.vtk_app, "model_stats", None):
            msg = QtWidgets.QLabel("No models or 3D scenes loaded.")
            msg.setAlignment(QtCore.Qt.AlignCenter)
            self.scroll_layout.addWidget(msg)
            return

        for actor, stats in self.vtk_app.model_stats.items():
            name = self.vtk_app.object_names.get(actor, "Unnamed")
            section = CollapsibleSection(name)

            source_path = stats.get("source_path", "")
            ext = os.path.splitext(source_path)[1].lower() if source_path else ""
            is_3ds = ext == ".3ds" or "3ds" in str(stats.get("type", "")).lower()

            if is_3ds:
                # --- Minimal consistent details for .3ds ---
                section.add_row("Type", stats.get("type", "3D Studio Scene (.3ds)"))
                section.add_row("Bounds", stats.get("bounds", "N/A"))
                if "center" in stats:
                    section.add_row("Center", stats.get("center"))
                file_name = os.path.basename(source_path) if source_path else "Imported Scene"
                section.add_row("Source", f"{file_name} (.3ds)")
            else:
                # --- Full detailed info for .obj, .vtk, etc. ---
                section.add_row("Type", stats.get("type", "Unknown"))
                section.add_row("Bounds", stats.get("bounds", "N/A"))
                if "center" in stats:
                    section.add_row("Center", stats.get("center"))
                section.add_row("Original Points", stats.get("original_points", 0))
                section.add_row("Unique Points", stats.get("clean_points", 0))
                section.add_row("Cells", stats.get("cells", 0))
                section.add_row("Surface Area", stats.get("surface_area", 0.0))
                section.add_row("Volume", stats.get("volume", 0.0))
                if source_path:
                    file_name = os.path.basename(source_path)
                    section.add_row("Source", f"{file_name} ({ext})")

            self.scroll_layout.addWidget(section)

        self.scroll_layout.addStretch()
