from io import BytesIO

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from PIL import Image, ImageOps, UnidentifiedImageError


ALLOWED_IMAGE_FORMATS = frozenset({'JPEG', 'PNG', 'WEBP'})


def validate_image_bytes(
    uploaded_file,
    *,
    max_bytes,
    max_pixels,
    size_message=None,
    format_message=None,
    animation_message=None,
    pixel_message=None,
    invalid_message=None,
):
    """Validate an uploaded image without changing its current storage."""
    size_message = size_message or _('Images must be 15 MB or smaller.')
    format_message = format_message or _('Use a JPEG, PNG, or WebP image.')
    animation_message = animation_message or _('Animated images are not supported.')
    pixel_message = pixel_message or _('Images must contain 40 megapixels or fewer.')
    invalid_message = invalid_message or _('The uploaded file is not a valid image.')

    if uploaded_file.size > max_bytes:
        raise ValidationError(size_message)

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            image.verify()
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError(format_message)
            if getattr(image, 'is_animated', False) or getattr(image, 'n_frames', 1) > 1:
                raise ValidationError(animation_message)
            if image.width * image.height > max_pixels:
                raise ValidationError(pixel_message)
            image.load()
    except ValidationError:
        raise
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError):
        raise ValidationError(invalid_message)
    finally:
        uploaded_file.seek(0)


def normalize_image(image, *, source_format=None, normalize_mode=False):
    """Apply EXIF orientation and optionally reduce the image to RGB/RGBA."""
    normalized = ImageOps.exif_transpose(image)
    has_alpha = 'A' in normalized.getbands() or (
        normalize_mode and 'transparency' in getattr(normalized, 'info', {})
    )
    if source_format == 'JPEG':
        return normalized.convert('RGB')
    if source_format == 'WEBP' and normalized.mode not in {'RGB', 'RGBA'}:
        return normalized.convert('RGBA' if has_alpha else 'RGB')
    if normalize_mode and normalized.mode not in {'RGB', 'RGBA'}:
        return normalized.convert('RGBA' if has_alpha else 'RGB')
    return normalized


def resize_to_max_width(image, max_width):
    """Resize a copy proportionally without enlarging a smaller source."""
    resized = image.copy()
    if resized.width > max_width:
        height = round(resized.height * max_width / resized.width)
        resized = resized.resize((max_width, height), Image.Resampling.LANCZOS)
    return resized


def encode_image_bytes(image, *, image_format, quality=100):
    output = BytesIO()
    save_kwargs = {'optimize': True}
    if image_format in {'JPEG', 'WEBP'}:
        save_kwargs['quality'] = quality
    if image_format == 'WEBP':
        save_kwargs['lossless'] = False
        save_kwargs['method'] = 6
    image.save(output, format=image_format, **save_kwargs)
    return output.getvalue()
