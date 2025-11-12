import os
from django.contrib.auth.decorators import login_required # ensure only logged-in users can access the views
from django.contrib.auth import logout
from .forms import ImageUploadForm
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import UploadedImage
from .exports import render_template_from_db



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
            return redirect('upload_image')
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
    """
    On logout:
    - Delete all UploadedImage records tied to the current user.
    - Remove associated local image files (in media/uploaded_images/).
    - Keep exported assets on NAS intact.
    - Log the user out and redirect to login.
    """
    user_images = UploadedImage.objects.filter(user=request.user)

    for img in user_images:
        if img.image and os.path.exists(img.image.path):
            try:
                os.remove(img.image.path)
                print(f"Deleted local file: {img.image.path}")
            except Exception as e:
                print(f"Error deleting file {img.image.path}: {e}")

    # Delete database records for this user
    user_images.delete()

    # End session
    logout(request)
    messages.info(request, "Session data cleared and logged out successfully.")
    return redirect('login')
