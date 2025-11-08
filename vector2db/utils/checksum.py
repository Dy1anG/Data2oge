import hashlib

def md5sum(file_path: str, chunk_size: int = 8192) -> str:
    """
    计算文件的MD5校验和。
    :param file_path: 文件路径
    :param chunk_size: 分块大小
    :return: MD5字符串
    """
    md5 = hashlib.md5()
    with open(file_path, 'rb') as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            md5.update(chunk)
    return md5.hexdigest() 