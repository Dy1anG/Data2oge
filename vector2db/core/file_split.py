import os
from typing import List, Dict, Any, Optional, Tuple
import fiona
import tempfile
import shutil

def split_file(file_path: str, temp_dir: str = None, layer_filter: Optional[List[str]] = None) -> Tuple[List[str], List[str]]:
    """
    拆解多图层/混合几何类型文件，返回拆解后单图层/单类型的文件路径列表。
    - GPKG/GDB: 按图层拆解
    - GeoJSON: 按几何类型拆解（如有混合类型）
    - Shapefile: 直接返回原文件
    
    Args:
        file_path: 输入文件路径
        temp_dir: 临时文件目录，如果为None则使用程序所在路径的temp目录
        layer_filter: 要处理的图层名称列表，如果为None则处理所有图层
        
    Returns:
        tuple: (split_files, temp_files)
        - split_files: 所有拆解后的文件路径列表
        - temp_files: 临时文件路径列表（需要清理的文件）
    """
    # 设置默认临时目录为程序所在路径的temp目录
    if temp_dir is None:
        # 获取当前脚本所在目录
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # 获取项目根目录（vector2db的父目录）
        project_root = os.path.dirname(script_dir)
        temp_dir = os.path.join(project_root, 'temp')
        
        # 确保temp目录存在
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
    
    ext = os.path.splitext(file_path)[1].lower()
    split_files = []
    temp_files = []  # 记录需要清理的临时文件
    temp_dirs = []  # 记录创建的临时目录，用于清理
    
    try:
        if ext in ['.gpkg', '.gdb']:
            # 多图层文件，按图层拆解
            with fiona.Env():
                layers = fiona.listlayers(file_path)
                
                # 过滤要处理的图层
                if layer_filter:
                    # 只处理指定的图层
                    layers_to_process = [layer for layer in layers if layer in layer_filter]
                    # print(f"GDB文件包含 {len(layers)} 个图层: {layers}")
                    # print(f"只处理 {len(layers_to_process)} 个指定图层: {layers_to_process}")
                else:
                    # 处理所有图层
                    layers_to_process = layers
                    # print(f"GDB文件包含 {len(layers)} 个图层: {layers}")
                    # print(f"处理所有图层: {layers_to_process}")
                
                for layer in layers_to_process:
                    # 创建临时目录
                    tmpdir = tempfile.mkdtemp(dir=temp_dir)
                    temp_dirs.append(tmpdir)
                    out_path = os.path.join(tmpdir, f"{layer}.geojson")
                    
                    # print(f"正在处理图层: {layer}")
                    with fiona.open(file_path, layer=layer) as src:
                        schema = src.schema.copy()
                        crs = src.crs
                        with fiona.open(out_path, 'w', driver='GeoJSON', schema=schema, crs=crs) as dst:
                            for feat in src:
                                dst.write(feat)
                    split_files.append(out_path)
                    temp_files.append(out_path)  # 添加到临时文件列表
                    # print(f"图层 {layer} 处理完成: {out_path}")
                    
        elif ext in ['.geojson', '.json']:
            # 检查是否混合几何类型，按类型拆解
            geom_type_to_feats = {}
            with fiona.open(file_path, 'r') as src:
                for feat in src:
                    geom_type = feat['geometry']['type'] if feat['geometry'] else 'Unknown'
                    geom_type_to_feats.setdefault(geom_type, []).append(feat)
                if len(geom_type_to_feats) <= 1:
                    # 单几何类型，直接使用原文件
                    split_files.append(file_path)
                    # 不添加到temp_files，因为这是原始文件
                else:
                    # 混合几何类型，需要拆解
                    for geom_type, feats in geom_type_to_feats.items():
                        # 创建临时目录
                        tmpdir = tempfile.mkdtemp(dir=temp_dir)
                        temp_dirs.append(tmpdir)
                        out_path = os.path.join(tmpdir, f"{geom_type.lower()}.geojson")
                        
                        schema = src.schema.copy()
                        schema['geometry'] = geom_type
                        crs = src.crs
                        with fiona.open(out_path, 'w', driver='GeoJSON', schema=schema, crs=crs) as dst:
                            for feat in feats:
                                dst.write(feat)
                        split_files.append(out_path)
                        temp_files.append(out_path)  # 添加到临时文件列表
        else:
            # Shapefile等单图层文件，直接返回原文件
            split_files.append(file_path)
            # 不添加到temp_files，因为这是原始文件
    except Exception as e:
        # 发生异常时清理已创建的临时目录
        for tmpdir in temp_dirs:
            try:
                shutil.rmtree(tmpdir)
            except Exception:
                pass
        # 返回空列表或部分已拆解文件
        print(f"文件拆解过程中发生错误: {e}")
        pass
    
    return split_files, temp_files

def list_layers(file_path: str) -> List[str]:
    """
    列出文件中的所有图层名称
    
    Args:
        file_path: 文件路径
        
    Returns:
        图层名称列表
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in ['.gpkg', '.gdb']:
        # 多图层文件
        with fiona.Env():
            try:
                layers = fiona.listlayers(file_path)
                return layers
            except Exception as e:
                print(f"获取图层列表失败: {e}")
                return []
    else:
        # 单图层文件
        return [os.path.splitext(os.path.basename(file_path))[0]]

def cleanup_temp_files(split_files: List[str]):
    """
    清理临时文件
    
    Args:
        split_files: split_file函数返回的文件路径列表
    """
    for file_path in split_files:
        if file_path.startswith('/tmp') or 'tmp' in file_path:
            try:
                # 删除文件
                if os.path.isfile(file_path):
                    os.remove(file_path)
                # 删除目录
                dir_path = os.path.dirname(file_path)
                if os.path.isdir(dir_path):
                    shutil.rmtree(dir_path)
            except Exception as e:
                print(f"清理临时文件失败: {file_path}, 错误: {e}")

def get_default_temp_dir():
    """
    获取默认临时目录路径
    
    Returns:
        默认临时目录的绝对路径
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    temp_dir = os.path.join(project_root, 'temp')
    
    # 确保temp目录存在
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    return temp_dir 