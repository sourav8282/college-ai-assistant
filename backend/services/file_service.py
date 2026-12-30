import uuid
from pathlib import Path
from werkzeug.utils import secure_filename
from config import Config

ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE_BYTES = 16 * 1024 * 1024  # 16 MB


def is_allowed_file(filename: str, allowed_extensions=None) -> bool:
    """Check if file extension is permitted."""
    if allowed_extensions is None:
        allowed_extensions = ALLOWED_EXTENSIONS

    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in allowed_extensions
    )


def save_pdf_upload(file_storage, subfolder: str = '') -> dict:
    """
    Validate, sanitize, and save an uploaded PDF file.
    """
    if not file_storage or not file_storage.filename:
        raise ValueError("No file provided for upload.")

    original_filename = file_storage.filename.strip()

    if not is_allowed_file(original_filename, {'pdf'}):
        raise ValueError("Only PDF documents (.pdf) are permitted.")

    cleaned_name = secure_filename(original_filename)

    if not cleaned_name:
        raise ValueError("Invalid filename.")

    base_upload = Path(Config.UPLOAD_FOLDER).resolve()
    target_dir = (base_upload / subfolder).resolve()

    if not target_dir.is_relative_to(base_upload):
        raise ValueError("Invalid upload folder.")

    target_dir.mkdir(parents=True, exist_ok=True)

    unique_prefix = uuid.uuid4().hex[:12]
    stored_filename = f"{unique_prefix}_{cleaned_name}"
    destination_path = target_dir / stored_filename

    if not destination_path.is_relative_to(base_upload):
        raise ValueError("Invalid upload destination.")

    try:
        file_storage.save(str(destination_path))

        file_size = destination_path.stat().st_size

        if file_size > MAX_FILE_SIZE_BYTES:
            raise ValueError(
                "Uploaded file exceeds maximum size limit of 16MB."
            )

        # Verify that the uploaded file starts with a PDF signature.
        with destination_path.open('rb') as uploaded_pdf:
            pdf_header = uploaded_pdf.read(5)

        if pdf_header != b'%PDF-':
            raise ValueError("Invalid PDF file. The file content is not a valid PDF.")

        return {
            'original_filename': original_filename,
            'stored_filename': stored_filename,
            'stored_path': str(destination_path),
            'file_size': file_size
        }

    except Exception:
        destination_path.unlink(missing_ok=True)
        raise


def resolve_safe_path(stored_path: str) -> Path:
    """
    Ensure the requested file is strictly inside UPLOAD_FOLDER.
    """
    base_upload = Path(Config.UPLOAD_FOLDER).resolve()
    resolved = Path(stored_path).resolve()

    if not resolved.is_relative_to(base_upload):
        raise PermissionError("Access denied: File path traversal detected.")

    if not resolved.is_file():
        raise FileNotFoundError(
            "The requested document does not exist on disk."
        )

    return resolved
