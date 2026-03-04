from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


def get_next_day():
    """Return the next day from the current date and time."""
    return timezone.now() + timedelta(days=1)


class UploadedImage(models.Model):
    # 
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    # Basic metadata
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    author = models.CharField(max_length=100, blank=True)

    # File info
    image = models.ImageField(upload_to='uploaded_images/')
    file_name = models.CharField(max_length=200, blank=True)
    file_size = models.PositiveIntegerField(blank=True, null=True)
    file_format = models.CharField(max_length=10, blank=True)

    # Static image properties
    image_size = models.CharField(max_length=20, default="1920x1080")
    image_resolution = models.CharField(max_length=50, default="72dpi")

    # Graphic capability flags
    supportsRealTime = models.BooleanField(default=False)
    supportsNonRealTime = models.BooleanField(default=True)

    # Time-based metadata
    uploaded_at = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(default=get_next_day)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        """Auto-populate file metadata like file name, size, and format."""
        if self.image and not self.file_name:
            self.file_name = self.image.name

        try:
            from PIL import Image
            img = Image.open(self.image)
            self.file_format = img.format or self.file_format
            self.file_size = self.image.size
        except Exception:
            pass

        super().save(*args, **kwargs)

    @property
    def image_src(self):
        """Return the image URL for use in templates."""
        if self.image:
            return self.image.url
        return ''
