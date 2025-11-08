# -*- mode: python ; coding: utf-8 -*-
import os
import sys

# 获取当前目录和项目根目录
current_dir = os.path.dirname(os.path.abspath(SPEC))
project_root = os.path.dirname(current_dir)

# 验证关键文件和目录是否存在
def validate_required_files():
    """验证打包所需的关键文件是否存在"""
    required_files = [
        os.path.join(current_dir, 'main_window.py'),
        os.path.join(current_dir, 'workers.py'),
        os.path.join(current_dir, 'config.py'),
        os.path.join(project_root, 'vector2db'),
        os.path.join(project_root, 'raster2db', 'oge_config.json'),
        os.path.join(project_root, 'raster2db', 'raster2oge.py'),
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        error_msg = f"❌ 打包失败：以下关键文件未找到：\n" + "\n".join(missing_files)
        print(error_msg)
        raise FileNotFoundError(error_msg)
    
    print("✅ 所有关键文件验证通过")

# 执行验证
validate_required_files()

a = Analysis(
    ['app_complete.py'],
    pathex=[current_dir, project_root, os.path.join(current_dir, 'ui_components')],
    binaries=[],
    datas=[
        (os.path.join(current_dir, 'static'), 'static'),
        (os.path.join(current_dir, 'ui_components'), 'ui_components'),
        (os.path.join(current_dir, 'config.py'), '.'),
        (os.path.join(current_dir, 'config_manager.py'), '.'),
        (os.path.join(current_dir, 'db_utils.py'), '.'),
        (os.path.join(current_dir, 'workers.py'), '.'),
        (os.path.join(current_dir, 'main_window.py'), '.'),
        (os.path.join(project_root, 'vector2db'), 'vector2db'),
        (os.path.join(project_root, 'raster2db'), 'raster2db'),
        (os.path.join(project_root, 'config.json'), '.'),
        (os.path.join(current_dir, 'icon.ico'), '.'),
        (os.path.join(current_dir, 'config'), 'config'),
    ],
    hiddenimports=[
        'main_window',
        'workers',
        'config',
        'config_manager',
        'db_utils',
        'ui_components.data_type_selector',
        'ui_components.vector_data_widget',
        'ui_components.raster_data_widget',
        'ui_components.common.base_widget',
        'ui_components.common.log_widget',
        'ui_components.common.status_table',
        'vector2db.core.data_import',
        'vector2db.core.file_analyze',
        'vector2db.core.file_split',
        'vector2db.core.file_validate',
        'vector2db.core.crs_transform',
        'vector2db.core.index_create',
        'vector2db.core.product_register',
        'vector2db.core.table_create',
        'vector2db.core.table_naming',
        'vector2db.config.db_config',
        'vector2db.config.field_mapping',
        'vector2db.utils.logger',
        'vector2db.utils.geometry_utils',
        'vector2db.utils.checksum',
        'vector2db.utils.time_utils',
        'raster2db.oge_image_metadata',
        'raster2db.oge_logging',
        'raster2db.oge_utils',
        'raster2db.product_metadata',
        'raster2db.raster_metadata',
        'raster2db.raster2oge',
        'raster2db.raster2postgre',
        'PyQt6.QtWidgets',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'fiona',
        'shapely',
        'pyproj',
        'geopandas',
        'pandas',
        'numpy',
        'psycopg2',
        'sqlalchemy',
        'sqlite3',
        'json',
        'pathlib',
        'datetime',
        'logging',
        'traceback',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='oge_data_import',
    debug=True,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(current_dir, 'icon.ico'),
)
app = BUNDLE(
    exe,
    name='oge_data_import.app',
    icon=None,
    bundle_identifier=None,
)
