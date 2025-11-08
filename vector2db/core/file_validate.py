import os
from typing import List, Optional

SUPPORTED_FORMATS = {
    '.shp': 'shapefile',
    '.geojson': 'geojson',
    '.json': 'geojson',
    '.gpkg': 'gpkg',
    '.gdb': 'gdb',
}

class FileValidationResult:
    def __init__(self, file_path: str, is_valid: bool, errors: List[str], file_format: Optional[str] = None):
        self.file_path = file_path
        self.is_valid = is_valid
        self.errors = errors
        self.file_format = file_format

    def __repr__(self):
        return f'<FileValidationResult valid={self.is_valid} format={self.file_format} errors={self.errors}>'

def validate_file(file_path: str) -> FileValidationResult:
    """
    验证单个文件的格式、完整性、权限等。
    返回 FileValidationResult。
    """
    errors = []
    file_format = None
    is_valid = True

    # 1. 文件存在性
    if not os.path.exists(file_path):
        errors.append('文件不存在')
        is_valid = False
        return FileValidationResult(file_path, is_valid, errors)

    # 2. 文件大小
    if os.path.getsize(file_path) == 0:
        errors.append('文件大小为0字节')
        is_valid = False

    # 3. 文件权限
    if not os.access(file_path, os.R_OK):
        errors.append('文件不可读')
        is_valid = False

    # 4. 文件扩展名与格式
    ext = os.path.splitext(file_path)[1].lower()
    if ext in SUPPORTED_FORMATS:
        file_format = SUPPORTED_FORMATS[ext]
    else:
        errors.append(f'不支持的文件格式: {ext}')
        is_valid = False

    return FileValidationResult(file_path, is_valid, errors, file_format)

def batch_validate(files: List[str]) -> List[FileValidationResult]:
    """
    批量验证多个文件。
    """
    return [validate_file(f) for f in files] 