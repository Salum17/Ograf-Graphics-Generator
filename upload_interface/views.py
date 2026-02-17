import os
import shutil
import datetime
from PIL import Image
from django.conf import settings
from django.contrib.auth.decorators import login_required # ensure only logged-in users can access the views
from django.contrib.auth import logout
from .forms import ImageUploadForm
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import UploadedImage
from .exports import render_template_from_db

@login_required
def home(request):
    # Get session start time (login time)
    # Django stores session creation time, we can use user's last login as reference
    user = request.user
    login_time = user.last_login if user.last_login else user.date_joined
    
    # Get all images uploaded during this session
    images = UploadedImage.objects.filter(user=request.user).order_by('-uploaded_at')
    
    # Add cache-busting timestamps for image URLs
    for img in images:
        if img.image and os.path.exists(img.image.path):
            mtime = os.path.getmtime(img.image.path)
            img.image_url_with_cache_bust = f"{img.image.url}?v={int(mtime)}"
        else:
            img.image_url_with_cache_bust = img.image.url
    
    context = {
        'login_time': login_time,
        'images': images,
        'total_images': images.count(),
    }
    return render(request, "home.html", context)

@login_required
def image_manager(request):
    images = UploadedImage.objects.filter(user=request.user)
    context = {"images": images}
    
    # Check if an image is selected for cropping
    image_id = request.GET.get('image_id')
    if image_id:
        image = get_object_or_404(UploadedImage, id=image_id, user=request.user)
        context['image'] = image
        
        # Calculate recommended crop values (center-based 1920x1080)
        pil_image = Image.open(image.image.path)
        img_width = pil_image.width
        img_height = pil_image.height
        
        # Calculate center position
        center_x = img_width // 2
        center_y = img_height // 2
        
        # Calculate crop starting position to center the 1920x1080 crop
        # (subtract half of 1920 and 1080 from center)
        recommended_crop_x = max(0, center_x - 960)
        recommended_crop_y = max(0, center_y - 540)
        
        # Ensure crop doesn't exceed image bounds
        recommended_crop_x = min(recommended_crop_x, img_width - 1920)
        recommended_crop_y = min(recommended_crop_y, img_height - 1080)
        recommended_crop_x = max(0, recommended_crop_x)
        recommended_crop_y = max(0, recommended_crop_y)
        
        context['recommended_crop_x'] = recommended_crop_x
        context['recommended_crop_y'] = recommended_crop_y
        context['image_width'] = img_width
        context['image_height'] = img_height
        
        # Handle crop form submission
        if request.method == 'POST':
            action = request.POST.get('action')
            crop_x = int(request.POST.get('crop_x', recommended_crop_x))
            crop_y = int(request.POST.get('crop_y', recommended_crop_y))
            crop_width = int(request.POST.get('crop_width', 1920))
            crop_height = int(request.POST.get('crop_height', 1080))
            
            if action == 'preview':
                # Apply crop and show preview
                cropped_image_url = apply_crop(image, crop_x, crop_y, crop_width, crop_height, preview=True)
                context['cropped_image_url'] = cropped_image_url
                messages.info(request, "Crop preview generated. Adjust parameters if needed.")
                
            elif action == 'confirm':
                # Apply crop permanently and redirect to export
                apply_crop(image, crop_x, crop_y, crop_width, crop_height, preview=False)
                messages.success(request, f'Image "{image.name}" cropped successfully!')
                return redirect('export_image')
    
    return render(request, "image_manager.html", context)


def apply_crop(image_obj, crop_x, crop_y, crop_width, crop_height, preview=False):
    """
    Apply crop to image. If preview=True, creates a temporary preview.
    If preview=False, replaces the original image file.
    Returns the URL of the (cropped or preview) image.
    """
    # Open the image
    image_path = image_obj.image.path
    pil_image = Image.open(image_path)
    
    # Define crop box (left, top, right, bottom)
    crop_box = (crop_x, crop_y, crop_x + crop_width, crop_y + crop_height)
    
    # Ensure crop box is within image bounds
    crop_box = (
        max(0, crop_box[0]),
        max(0, crop_box[1]),
        min(pil_image.width, crop_box[2]),
        min(pil_image.height, crop_box[3])
    )
    
    # Crop the image
    cropped_image = pil_image.crop(crop_box)
    
    if preview:
        # Save preview to temporary location
        preview_filename = f"{os.path.splitext(image_obj.file_name)[0]}_preview.png"
        preview_path = os.path.join(settings.MEDIA_ROOT, 'previews', preview_filename)
        os.makedirs(os.path.dirname(preview_path), exist_ok=True)
        cropped_image.save(preview_path, 'PNG')
        return f"{settings.MEDIA_URL}previews/{preview_filename}"
    else:
        # Overwrite original image
        cropped_image.save(image_path)
        return image_obj.image.url


def check_image_specifications(image_file_path):
    """
    Check if image meets the specification requirements:
    - Resolution: 1920x1080
    - Aspect ratio: 16:9 (with 1% tolerance)
    - File size: Under 5 MB
    
    Returns: (is_compliant, warnings_list)
    """
    warnings = []
    target_width = 1920
    target_height = 1080
    target_aspect_ratio = 16 / 9
    max_file_size_mb = 5
    
    # Check file size
    file_size_mb = os.path.getsize(image_file_path) / (1024 * 1024)
    if file_size_mb > max_file_size_mb:
        warnings.append(f"File size is {file_size_mb:.2f} MB (limit: {max_file_size_mb} MB)")
    
    # Check image dimensions and aspect ratio
    pil_image = Image.open(image_file_path)
    img_width = pil_image.width
    img_height = pil_image.height
    
    if img_width != target_width or img_height != target_height:
        warnings.append(f"Resolution is {img_width}x{img_height}px (expected: {target_width}x{target_height}px)")
    
    # Check aspect ratio (allow 1% tolerance)
    actual_aspect_ratio = img_width / img_height
    aspect_ratio_diff = abs(actual_aspect_ratio - target_aspect_ratio) / target_aspect_ratio
    if aspect_ratio_diff > 0.01:
        warnings.append(f"Aspect ratio is {actual_aspect_ratio:.2f}:1 (expected: 16:9)")
    
    # Image is compliant if no warnings
    is_compliant = len(warnings) == 0
    
    return is_compliant, warnings

@login_required
def export_view(request):
    images = UploadedImage.objects.filter(user=request.user)
    selected_image = None

    if request.method == "POST":
        selected_id = request.POST.get("image_id")
        if selected_id:
            selected_image = UploadedImage.objects.get(id=selected_id, user=request.user)
            output_path = render_template_from_db(selected_id)
            messages.success(request, f'Export completed! File saved at: {output_path}')

            # redirect to upload page after successful export
            return redirect('home')
        else:
            messages.error(request, "Please select an image to export.")
    
    # Add cache-busting timestamp to image URLs to ensure fresh preview of cropped images
    for img in images:
        if img.image and os.path.exists(img.image.path):
            # Get file modification time and add it as a query parameter
            mtime = os.path.getmtime(img.image.path)
            img.image_url_with_cache_bust = f"{img.image.url}?v={int(mtime)}"
        else:
            img.image_url_with_cache_bust = img.image.url
    
    # Default render (for GET or error case)
    return render(request, "export.html", {"images": images, "selected_image": selected_image})


@login_required
def upload_image(request):
    # limit to 10 uploads per session
    user_upload_count = UploadedImage.objects.filter(user=request.user).count()
    if user_upload_count >= 10:
        messages.warning(request, "Upload limit reached (10 images per session).")
        return redirect('export_image')
    
    if request.method == 'POST':
        form = ImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_image = form.save(commit=False)
            uploaded_image.user = request.user
            uploaded_image.save()
            
            # Check image specifications
            is_compliant, warnings = check_image_specifications(uploaded_image.image.path)
            
            if is_compliant:
                # Image meets specs - proceed to export
                messages.success(request, f'"{uploaded_image.name}" uploaded successfully!')
                return redirect('export_image')
            else:
                # Image needs adjustment - route to image manager for cropping
                warning_text = " | ".join(warnings)
                messages.warning(request, f'"{uploaded_image.name}" uploaded but needs adjustment: {warning_text}')
                return redirect('image_manager')
        else:
            messages.error(request, ' There was a problem uploading your image. Please try again.')
    else:
        form = ImageUploadForm()
    
    return render(request, 'upload.html', {'form': form})


@login_required
def logout_and_purge(request):
    user = request.user
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    session_log_name = f"{user.username}_{timestamp}.log"

    # --- Step 1: Prepare log details ---
    user_images = UploadedImage.objects.filter(user=user)
    log_lines = [
        f"User: {user.username}",
        f"Logout time: {timestamp}",
        f"Total uploaded: {user_images.count()}",
        "",
        "Images uploaded this session:",
    ]

    for img in user_images:
        log_lines.append(f"- {img.name} | {img.file_name} | {img.image.url}")

    log_text = "\n".join(log_lines)

    # --- Step 2: Write log to NAS directory ---
    nas_log_dir = r"\\torbmepvonas01\UPP\media_in\graphics\ASSETS\templates\pipeline_test\session_logs"  # NAS mount path
    os.makedirs(nas_log_dir, exist_ok=True)
    log_path = os.path.join(nas_log_dir, session_log_name)

    with open(log_path, "w") as log_file:
        log_file.write(log_text)

    # --- Step 3: Delete uploaded images and local media files ---
    for img in user_images:
        if img.image and os.path.exists(img.image.path):
            os.remove(img.image.path)
    user_images.delete()

    # --- Step 4: Clear local export directory ---
    export_dir = os.path.join(settings.BASE_DIR, "exports")
    if os.path.exists(export_dir):
        for item in os.listdir(export_dir):
            item_path = os.path.join(export_dir, item)
            if os.path.isfile(item_path):
                os.remove(item_path)
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path)

    # --- Step 5: Clear preview images directory ---
    previews_dir = os.path.join(settings.MEDIA_ROOT, "previews")
    if os.path.exists(previews_dir):
        for item in os.listdir(previews_dir):
            item_path = os.path.join(previews_dir, item)
            if os.path.isfile(item_path):
                os.remove(item_path)
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path)

    # --- Step 6: Clear uploaded images directory ---
    uploads_dir = os.path.join(settings.MEDIA_ROOT, "uploaded_images")
    if os.path.exists(uploads_dir):
        for item in os.listdir(uploads_dir):
            item_path = os.path.join(uploads_dir, item)
            # Skip the ignore.txt file
            if os.path.basename(item_path) == "ignore.txt":
                continue
            if os.path.isfile(item_path):
                os.remove(item_path)
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path)

    # --- Step 7: Log out user ---
    logout(request)
    messages.info(request, f"Session cleared. Log saved to NAS: {session_log_name}")
    return redirect('login')