import os
import glob
import subprocess
import argparse

def batch_import(input_dir, target_crs='EPSG:4326'):
    files = glob.glob(os.path.join(input_dir, '*.shp')) + \
            glob.glob(os.path.join(input_dir, '*.geojson')) + \
            glob.glob(os.path.join(input_dir, '*.gpkg')) + \
            glob.glob(os.path.join(input_dir, '*.gdb'))
    for f in files:
        print(f'处理文件: {f}')
        cmd = [
            'python', '-m', 'vector2db.main', f,
            '--target_crs', target_crs
        ]
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as e:
            print(f'文件 {f} 入库失败: {e}')

def main():
    parser = argparse.ArgumentParser(description='批量矢量数据入库脚本')
    parser.add_argument('input_dir', help='输入文件夹路径')
    parser.add_argument('--target_crs', default='EPSG:4326', help='目标坐标系')
    args = parser.parse_args()
    batch_import(args.input_dir, args.target_crs)

if __name__ == '__main__':
    main() 