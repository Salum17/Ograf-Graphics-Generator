# UPP Non-Templated Graphics — README

A Django-based thin-client workflow tool for generating static graphic templates.

## 1. Purpose & Objective

UPP Non-Templated Graphics is an alternative test and production strategy to the existing templated graphics pipeline. Instead of routing static images and animated graphics through the same template generation workflows, this tool isolates the static-image workflow into a clean, simple, session-based interface.

The application is a Django thin-client, designed to automate the process of preparing static graphic templates for show rundowns. It is intended for graphic designers, rundown creators, show operators, and directors, providing a fast and controlled way to upload, preview, and export static graphics without touching the larger animation pipeline.

The system is built to support single-session usage, automatic purging of user assets, and structured logging to a central NAS.

--- 

## 2. Installation & Setup

This project uses Python 3.13.5, Django 5.2.6, and Jinja2 for template rendering.
A virtual environment and dependencies are not included in the repository, so you must create them manually.

**Step 1 — Clone the Repository**
```bash
git clone https://github.com/Salum-Khatib_cbcrcca/UPP-Non-Templated-Graphics
cd UPP-Non-Templated-Graphics
```

**Step 2 — Create & Activate a Virtual Environment**
```bash
# Windows (Default)
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

**Step 3 — Install Dependencies**

The project requires a list of libraries you must install manually:

- Create a .txt file (requirements.txt) in the same directory as the venv, then copy the following libraries into the .txt file

```bash
asgiref==3.9.1
Django==5.2.6
Jinja2==3.1.6
MarkupSafe==3.0.2
sqlparse==0.5.3
tzdata==2025.2
```

Install with:

```bash
pip install -r requirements.txt
```

***OS Notes***

- There are no OS-specific limitations for Django itself.
- NAS paths may need OS-dependent adjustments (Windows UNC vs. macOS/Linux mount points).  SPX exports were previously included but have been removed; only NAS is targeted now.
- By default, this project uses a Windows UNC path for NAS logs.
- You can adapt the export and purge logic per-OS if needed.

--- 

## 3. Django Framework Details

This project uses Django 5.2.6 with no environment variables required.

**Run the Development Server**
```python
python manage.py migrate
python manage.py runserver
```

*The app is not deployed to production yet and runs strictly as a local development/test server.*

---

## 4. New Features

### 4.1 Image Cropping Tool
The application now includes an integrated image cropping system that allows users to adjust images that don't meet specification requirements.

**Key Features:**
- Automatic image specification validation (1920x1080, 16:9 aspect ratio, <5MB file size)
- Interactive crop preview with recommended center-aligned crop values
- Real-time preview of cropped images before confirmation
- Non-destructive preview mode with destructive confirmation option
- Automatic routing to crop tool for non-compliant images

**Crop Workflow:**
1. User uploads image → System checks specifications
2. If image meets specs: Route to export
3. If image needs adjustment: Route to image manager with crop tool
4. User previews crop → Adjusts parameters → Confirms
5. Image is cropped and ready for export

### 4.2 OGRAF Package Export System
Exports have been restructured to generate complete OGRAF packages, an industry-standard format for broadcast graphics.

**OGRAF Package Structure:**
```
<package_name>_ograf/
├── <package_name>.mjs          # Runtime graphics engine
├── <package_name>.ograf.json   # Manifest & metadata
└── resources/
    ├── <package_name>.html     # Template HTML
    └── images/
        └── <uploaded_image>    # Exported image
```

**OGRAF Features:**
- Standardized JSON manifest with schema and metadata
- JavaScript module runtime for real-time and non-real-time rendering
- Automatic runtime generation from templates
- Full support for real-time and non-real-time graphics
- Distributed to NAS directories only (previous SPX distribution removed)

> **Note:** SPX export was a temporary testing feature and has since been discontinued. All exports now target NAS only.

### 4.3 Session Homepage
A new landing page that displays the current session status and linked image library.

**Homepage Features:**
- Display session login time
- Show total images uploaded in current session
- List all session images with preview thumbnails
- Direct navigation to image manager and export pages
- Cache-busting for fresh image previews after cropping
- **Home button** available on every view via the navbar, returning users to this page

---

## 5. Application Views (Core Logic)

Below is a clear description of each major view in the application. These views define the workflow from uploading graphics → selecting them → exporting → logging → purging.

#### 1. `home` (Session Homepage)

**Purpose:**
Serves as the session landing page, displaying session information and uploaded images.

**Key behaviors:**

- Displays session login time (user's last login or date joined)

- Lists all images uploaded by the current user in this session

- Shows total image count for the session

- Implements cache-busting timestamps on image URLs to ensure fresh previews after cropping

- Provides navigation to upload, export, and image manager pages

**Flow: Load user session → Retrieve session images → Add cache timestamps → Render homepage.**

---

#### 2. `upload_image`

**Purpose:**
Allows authenticated users to upload static images into the session.

**Key behaviors:**

- Enforces a 10-image session limit.

- Validates form input before saving.

- Checks image specifications (1920x1080 resolution, 16:9 aspect ratio, <5MB file size)

- Automatically associates each uploaded image with the authenticated user. (In progress... Will be required for multi-user testing)

- Routes compliant images to export page

- Routes non-compliant images to image manager for cropping adjustment

**Flow: Upload → Validate → Specification Check → Route (Export or Crop).**

#### 3. `image_manager` (Cropping Tool)

**Purpose:**
Provides an interactive image cropping interface for adjusting images that don't meet specification requirements.

**Key behaviors:**

- Displays a list of all user-uploaded images

- When an image is selected for cropping, calculates recommended crop values:
  - Center-aligned for 1920x1080 output
  - Prevents crop from exceeding image bounds
  
- Provides crop preview mode to review adjustments without modifying the original

- Supports crop confirmation with permanent image replacement

- Automatically routes to export after successful crop

**Crop Parameters:**
- `crop_x`, `crop_y`: Starting position (top-left)
- `crop_width`, `crop_height`: 1920x1080 by default

**Flow: Select Image → Calculate Recommendations → Preview Crop → Confirm → Replace Original → Export.**

---

#### 4. `export_view`

**Purpose:**
Allows the user to choose an uploaded image and export it as an OGRAF package.

**Key behaviors:**

- Lists all user-uploaded images (both compliant and cropped)

- **On POST:**
    - Retrieves the selected image
    - Calls Exporter.export() to generate OGRAF package
    - Redirects back to home page after successful export

- Implements cache-busting on image URLs to show fresh previews

- **Export Integration:**
    - This view is tightly integrated with exports.py, which:
        - Generates the OGRAF package structure
        - Creates `.mjs` runtime module
        - Creates `.ograf.json` manifest with metadata
        - Outputs package to local exports/ directory
        - Copies package to NAS directories only

**Flow: Select Image → Generate OGRAF Package → Distribute to Network Destinations → Return Path to User.**

---

#### 5. `logout_and_purge`

**Purpose:**
Provides secure session cleanup when users logout.

This is one of the most important components, combining logging, file cleanup, NAS integration, and user logout in a specific order.

**Logout Flow**

**1. Generate session log**

- Includes username
- Logout timestamp
- A complete list of uploaded assets
- Each file's metadata

**2. Write the log file to the NAS**

UNC path:
```bash
\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templpates\pipeline_test\session_logs
```

**3. Delete all local media uploaded during the session**

**4. Clear the local exports/ directory generated by OGRAF export**

**5. Clear preview images directory**

**6. Clear uploaded images directory**

**7. Delete the user's database entries**

**8. Log out the user and redirect to login**

***Note: The NAS copy ensures all operator work is tracked, even though local session data is always purged.***

---



## 6. Database Model

The database uses SQLite and defines a single primary model: `UploadedImage`.

This model stores both metadata and file information for static images uploaded by each user.

**`UploadedImage` Fields**
|Field	|Type	|Purpose|
|----|-------|-----|
|user	|ForeignKey → User	|Identifies session owner
|name	|CharField	|Friendly name for UI / OGRAF package identifier
|description	|TextField	|Optional metadata (exported to OGRAF manifest)
|author	|CharField	|Optional metadata
|image	|ImageField	|Physical image file
|file_name	|CharField	|Auto-populated from upload (used for OGRAF naming)
|file_size	|Integer	|Auto-populated using PIL (bytes)
|file_format	|CharField	|PNG/JPG/etc (auto-detected)
|image_size	|CharField	|Default: "1920x1080"
|image_resolution	|CharField	|Default: "72dpi"
|supportsRealTime	|Boolean	|True - exported to OGRAF manifest
|supportsNonRealTime	|Boolean	|True - exported to OGRAF manifest
|uploaded_at	|DateTime	|Auto timestamp
|expiry_date	|DateTime	|Mandatory graphic expiry date 

**Special Logic**

The model overrides save() to:

- Auto-fill filename, size, and format

- Extract format through Pillow

- Ensure a clean representation in templates via image_src property

**OGRAF Integration:**
The model fields now directly map to OGRAF package metadata, with name and description used to populate the manifest JSON.

---
## 7. Export Process (OGRAF Packaging)

Exporting an image now generates a complete OGRAF package, an industry-standard format for broadcast graphics. The process consists of:

**1. Package Initialization**

The Exporter class creates the directory structure:
```
exports/<package_name>_ograf/
├── <package_name>.mjs
├── <package_name>.ograf.json
└── resources/
    ├── <package_name>.html
    └── images/<uploaded_image>
```

**2. Manifest Generation (_write_manifest)**

Creates `<package_name>.ograf.json` with:
- Schema reference (EBU OGRAF specification)
- Package metadata (name, description, version)
- Runtime entry point (mjs file)
- Capabilities (supportsRealTime, supportsNonRealTime)
- Input schema with image file and alt-text parameters

**3. Runtime Module Generation (_write_graphic_mjs)**

Creates `<package_name>.mjs` JavaScript module with:
- Graphic class extending HTMLElement
- Dynamic iframe loading of HTML template
- Image injection via parameters
- Support for both real-time and non-real-time rendering
- Automatic image path resolution

**4. Template & Image Copying**

- `_copy_html_template()`: Copies base HTML template to resources/
- `_copy_image()`: Copies uploaded image to resources/images/

**5. Distribution to Network Destinations (_copy_to_shared)**

Copies complete OGRAF package to:

**Templates:**
- NAS: `\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\templates`

**Images:**
- NAS: `\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\images`

> **Note:** The previous SPX paths have been removed; exports now only target the NAS.

**6. Returning Export Path**

Returns the local export root path, which is displayed to user via Django messages.

**Why OGRAF?**

- **Industry Standard**: Adopted by broadcasters worldwide
- **Flexible**: Supports both real-time and non-real-time graphics
- **Modular**: JavaScript runtime + JSON manifest + resources
- **Scalable**: Easy to extend with additional resources
- **Portable**: Complete package for distribution and archiving

---

## 8. Templates & Front-End

The UI uses Django templates with Bootstrap layout for responsive design. The application now features a complete workflow UI:

**Template Files:**

- `base.html` - Master template with navigation and authentication status
- `login.html` - User authentication interface
- `home.html` - Session homepage showing login time and image library
- `upload.html` - Image upload form with validation feedback
- `export.html` - Image selection and export interface
- `image_manager.html` - Interactive image cropping interface

**UI Features:**

- Bootstrap responsive layout
- Conditional logout button ({% if user.is_authenticated %})
- Automatic preview of uploaded images with cache-busting
- Session-aware image filtering (per-user images only)
- **New:** Interactive crop preview with real-time parameter adjustment
- **New:** Image specification compliance indicators
- Clean multi-step workflow: Home → Upload → Crop (if needed) → Export

**Front-End to Back-End Flow:**

1. **Home Page** → Lists session images, shows login time
2. **Upload Page** → Validates and routes based on image specs
3. **Image Manager** (Cropping) → Interactive preview with crop controls
4. **Export Page** → Select and export image as OGRAF package

**OGRAF Export Integration:**

The export logic has been restructured away from direct Jinja2 rendering to an OGRAF package generator:

- **Old Flow:** Django view → Jinja2 render → HTML output
- **New Flow:** Django view → Exporter class → OGRAF package (mjs + json + resources)

Why this design?

- Standardized broadcast format (OGRAF)
- Modular architecture (HTML, runtime, manifest separate)
- Industry compatibility (EBU standard)
- Supports both real-time and non-real-time rendering
- Enables future enhancement (multi-image graphics, effects)

---

## 9. Architecture & Structural Changes

This update introduces significant architectural improvements:

**Core Changes:**

1. **Separated Concerns**: Image cropping, export generation, and network distribution are now distinct workflow steps
2. **Specification Validation**: Automatic image compliance checking before export
3. **OGRAF Standard**: Export format changed from simple HTML to industry-standard OGRAF packages
4. **Session Management**: New session homepage provides unified landing page and a home button accessible from anywhere
5. **Network Distribution**: OGRAF packages automatically copied to NAS only (SPX export removed)
6. **Preview System**: Non-destructive preview mode for crops with cache-busting for UI consistency

**URL Route Changes:**

| Route | Previous | Current |
|-------|----------|---------|
| `/` | One-page export | Login redirect |
| `/home/` | N/A | **New:** Session homepage |
| `/upload/` | Upload form | Upload form (with spec validation) |
| `/export/` | Export interface | Export interface (OGRAF/NAS only) |
| `/images/` | N/A | **New:** Image manager (cropping tool) |
| `/logout/` | Logout & purge | Enhanced purge (all dirs + previews) |

**Class Architecture:**

- **UploadedImage Model**: Now integrates OGRAF metadata (name, description)
- **Exporter Class**: Complete rewrite from template rendering to OGRAF packaging
  - Generates `.mjs` runtime module
  - Creates `.ograf.json` manifest
  - Distributes to network destinations
- **View Functions**: Modular routing based on image compliance status

---

## 10. License
```bash
Internal Use Only
Not permitted for public distribution,
commercial use, or external sharing.
```
