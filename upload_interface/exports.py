from django.conf import settings
from .models import UploadedImage
import os
import json
import shutil


class Exporter:
    """
    Exports a static image graphic as a versioned OGRAF package:
    - <file_name>.mjs
    - <file_name>.ograf.json
    - resources/<file_name>.html
    - images/<uploaded image>
    """

    def __init__(self, record_id):
        self.data_obj = UploadedImage.objects.get(id=record_id)

        if not self.data_obj.file_name:
            raise RuntimeError("file_name must be set before export")

        # file_name is the authoritative template identifier
        self.template_name = self.data_obj.name
        self.package_name = f"{self.template_name}_ograf"

        # Local export root
        self.export_root = os.path.join(
            settings.BASE_DIR,
            "exports",
            self.package_name
        )

        # OGRAF structure
        self.resources_dir = os.path.join(self.export_root, "resources")
        self.images_dir = os.path.join(self.resources_dir, "images")

        # Source working template (repo copy)
        self.html_template_src = os.path.join(
            settings.BASE_DIR,
            "template_folder",
            "resources",
            "static_image.html"
        )

        # Exported (renamed) HTML
        self.html_template_name = f"{self.template_name}.html"

        # Network + SPX destinations
        self.shared_dirs = {
            "nas_template": r"\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\templates",
            "nas_image": r"\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\images",
            "spx_template": r"C:\Users\KhatibS\SPX GLoW\SPX-GC\ASSETS\templates\Fullscreen\lib",
            "spx_image": r"C:\Users\KhatibS\SPX GLoW\SPX-GC\ASSETS\templates\Fullscreen\lib\images",
        }

        os.makedirs(self.resources_dir, exist_ok=True)
        os.makedirs(self.images_dir, exist_ok=True)

    # ------------------------------------------------------------------
    def _write_manifest(self):
        """Create <file_name>.ograf.json"""

        manifest = {
            "$schema": "https://ograf.ebu.io/v1/specification/json-schemas/graphics/schema.json",
            "name": self.template_name,
            "description": self.data_obj.description or "Full-screen static image",
            "id": f"template-{self.template_name}",
            "version": "1.0",
            "main": f"{self.template_name}.mjs",
            "supportsRealTime": True,
            "supportsNonRealTime": True,
            "schema": {
                "type": "object",
                "properties": {
                    "imageFile": {
                        "type": "string",
                        "title": "Image filename",
                        "default": os.path.basename(self.data_obj.image.name)
                    },
                    "altText": {
                        "type": "string",
                        "title": "Alt text",
                        "default": self.template_name
                    }
                }
            }
        }

        path = os.path.join(
            self.export_root,
            f"{self.template_name}.ograf.json"
        )

        with open(path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        return path

    # ------------------------------------------------------------------
    def _write_graphic_mjs(self):
        """Create <file_name>.mjs runtime"""

        content = f"""
class Graphic extends HTMLElement {{
  async load(params) {{
    if (params.renderType !== "realtime" && params.renderType !== "nonrealtime") {{
      throw new Error("Unsupported render type");
    }}

    const iframe = document.createElement("iframe");
    iframe.style.width = "100%";
    iframe.style.height = "100%";
    iframe.style.border = "none";
    iframe.src = import.meta.resolve("./resources/{self.html_template_name}");

    iframe.onload = () => {{
      const doc = iframe.contentWindow.document;
      const img = doc.getElementById("mainImage");
      const bg = doc.getElementById("bg");

      const imagePath = "images/" + params.data.imageFile;

      img.src = imagePath;
      img.alt = params.data.altText;
      bg.style.backgroundImage = `url('${{imagePath}}')`;
    }};

    this.appendChild(iframe);
    this.iframe = iframe;

    return {{ statusCode: 200 }};
  }}

  async dispose() {{
    this.innerHTML = "";
  }}
}}

export default Graphic;
"""

        path = os.path.join(
            self.export_root,
            f"{self.template_name}.mjs"
        )

        with open(path, "w", encoding="utf-8") as f:
            f.write(content.strip())

        return path

    # ------------------------------------------------------------------
    def _copy_html_template(self):
        """Copy and rename static HTML into resources/"""

        dest = os.path.join(
            self.resources_dir,
            self.html_template_name
        )

        shutil.copy(self.html_template_src, dest)
        return dest

    # ------------------------------------------------------------------
    def _copy_image(self):
        """Copy uploaded image into images/"""

        if not self.data_obj.image:
            raise RuntimeError("No image attached to record")

        shutil.copy(self.data_obj.image.path, self.images_dir)

    # ------------------------------------------------------------------
    def _copy_to_shared(self):
        """Copy OGRAF output to NAS and SPX"""

        for key in ["nas_template", "spx_template"]:
            os.makedirs(self.shared_dirs[key], exist_ok=True)
            shutil.copytree(
                self.export_root,
                os.path.join(self.shared_dirs[key], self.package_name),
                dirs_exist_ok=True
            )

        for key in ["nas_image", "spx_image"]:
            os.makedirs(self.shared_dirs[key], exist_ok=True)
            shutil.copy(self.data_obj.image.path, self.shared_dirs[key])

    # ------------------------------------------------------------------
    def export(self):
        """Run full OGRAF export"""

        self._copy_html_template()
        self._copy_image()
        self._write_manifest()
        self._write_graphic_mjs()
        self._copy_to_shared()

        return self.export_root


# Public entry used by Django views
def render_template_from_db(record_id):
    exporter = Exporter(record_id)
    return exporter.export()
