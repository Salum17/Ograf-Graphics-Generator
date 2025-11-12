from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import UploadedImage

@admin.register(UploadedImage)
class UploadedImageAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'author',
        'uploaded_at',
        'file_name',
        'file_format',
        'file_size',
        'image_size',
        'supportsRealTime',
        'supportsNonRealTime',
    )
    search_fields = ('name', 'author', 'file_name')
    list_filter = ('supportsRealTime', 'supportsNonRealTime', 'uploaded_at')
    readonly_fields = ('uploaded_at',)

