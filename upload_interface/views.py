import os
import shutil
import datetime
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
    return render(request, "home.html")

@login_required
def image_manager(request):
    images = UploadedImage.objects.filter(user=request.user)
    return render(request, "image_manager.html", {"images": images})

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
            messages.success(request, f' "{uploaded_image.name}" uploaded successfully!')
            return redirect('export_image')  # redirect to export page after upload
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
    export_dir = os.path.join(settings.BASE_DIR, "exports")  # adjust if path to export file is different
    if os.path.exists(export_dir):
        for item in os.listdir(export_dir):
            item_path = os.path.join(export_dir, item)
            if os.path.isfile(item_path):
                os.remove(item_path)
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path)

    # --- Step 5: Log out user ---
    logout(request)
    messages.info(request, f"Session cleared. Log saved to NAS: {session_log_name}")
    return redirect('login')