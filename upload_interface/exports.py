from jinja2 import Environment, FileSystemLoader
from django.conf import settings
from .models import UploadedImage
import os
import shutil


class Exporter:
    """Handles exporting templates and images from UploadedImage records."""

    def __init__(self, record_id):
        # Load the record from DB
        self.data_obj = UploadedImage.objects.get(id=record_id)

        # Directories
        self.template_dir = os.path.join(settings.BASE_DIR, "template_folder")
        self.local_export_dir = os.path.join(settings.BASE_DIR, "exports")

        # Network and local shared paths
        self.shared_dirs = {
            "nas_template": r"\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\templates",
            "nas_image": r"\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\images",
            "spx_template": r"C:\Users\KhatibS\SPX GLoW\SPX-GC\ASSETS\templates\Fullscreen\lib",
            "spx_image": r"C:\Users\KhatibS\SPX GLoW\SPX-GC\ASSETS\templates\Fullscreen\lib\images",
        }

        os.makedirs(self.local_export_dir, exist_ok=True)

    # ---------------------------------------------------------------------
    def _get_template_data(self):
        """Build context for the Jinja2 template."""
        return {
            "title": self.data_obj.file_name or self.data_obj.name,
            "author": "Image Tool Exporter",
            "file_name": self.data_obj.file_name,
            "image_alt": self.data_obj.file_name or "Exported Image",
            "image_size": "1920x1080",
            "image_resolution": "72dpi",
            "ograf_name": self.data_obj.file_name,
            "ograf_description": self.data_obj.description or "Full screen static image",
            "supports_real_time": False,
            "supports_non_real_time": True,
        }


    # ---------------------------------------------------------------------
    def _render_template(self):
        """Render HTML content using Jinja2 template."""
        env = Environment(loader=FileSystemLoader(self.template_dir))
        template = env.get_template("jinja_template.html")
        return template.render(self._get_template_data())

    # ---------------------------------------------------------------------
    def _save_local(self, html_content):
        """Save the generated HTML locally first."""

        base_name, _ = os.path.splitext(self.data_obj.file_name)
        export_filename = f"template_{base_name}.html"
        local_path = os.path.join(self.local_export_dir, export_filename)
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        return local_path

    # ---------------------------------------------------------------------
    def _copy_file(self, src, dest_dir):
        """Copy the given file to the target directory."""
        try:
            os.makedirs(dest_dir, exist_ok=True)
            shutil.copy(src, dest_dir)
            print(f"Copied file to: {dest_dir}")
        except Exception as e:
            print(f"Failed to copy to {dest_dir}: {e}")

    # ---------------------------------------------------------------------
    def _copy_image(self, dest_dir):
        """Copy the uploaded/cropped image to a shared image directory."""
        if not self.data_obj.image:
            print("No image found in record.")
            return

        try:
            os.makedirs(dest_dir, exist_ok=True)
            # Use the current image path - this will be the cropped version if it was modified
            shutil.copy(self.data_obj.image.path, dest_dir)
            print(f"Copied image to: {dest_dir}")
        except Exception as e:
            print(f"Failed to copy image to {dest_dir}: {e}")

    # ---------------------------------------------------------------------
    def export(self):
        """Run the full export process."""
        html_content = self._render_template()
        local_html = self._save_local(html_content)

        # Copy the template HTML
        for key in ["nas_template", "spx_template"]:
            self._copy_file(local_html, self.shared_dirs[key])

        # Copy the uploaded image
        for key in ["nas_image", "spx_image"]:
            self._copy_image(self.shared_dirs[key])

        print("Export completed successfully!")
        return local_html


# Public method used by the Django view
def render_template_from_db(record_id):
    exporter = Exporter(record_id)
    return exporter.export()
