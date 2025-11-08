import os

from adodbapi.examples.xls_read import driver
from osgeo import gdal, ogr

"""
if you have a separate system installation of GDAL, you must make sure you only use the 
proj.db of the imported osgeo python package. We can use os.environ[] to do this. 
Otherwise python will try run your code using a different proj.db, which can produce errors like:
ERROR 1: PROJ: proj_identify: C:\Program Files\GDAL\projlib\proj.db lacks DATABASE.LAYOUT.VERSION.MAJOR / DATABASE.LAYOUT.VERSION.MINOR metadata. It comes from another PROJ installation.
"""
# os.environ['PROJ_LIB'] = r'C:\<user>\AppData\Roaming\Python\Python39\site-packages\osgeo\data\proj'

def vector2pgis(vector_fp, db_params, dstTableName:str=''):

    conn_string = f'dbname={db_params["dbname"]} host={db_params["host"]} port={db_params["port"]} user={db_params["user"]} password={db_params["password"]}'

    ds = ogr.Open(vector_fp, 0)

    return gdal.VectorTranslate(
        destNameOrDestDS=f'PG:{conn_string}',
        srcDS=f'{vector_fp}',
        layerName=dstTableName,  # destination table name
        accessMode='overwrite',
        geometryType='geometry',
        layerCreationOptions=[  # the destination schema
                              'PRECISION=NO',  # prevents field overflow
                              'OVERWRITE=YES',
                              'GEOMETRY_NAME=geom',
        ]  # name for geometry column (default is wkb_geometry)
    )

if __name__ == '__main__':

    from db_config import DB_CONN_PARAMS
    import fiona

    vector_fp = r'D:\rsdata\shp\152.gdb'
    vector_fp = r'D:\rsdata\shp\ABC.shp'
    vector2pgis(vector_fp, dstTableName='111')
    # vector_fp = r'D:/rsdata/shp/152.gdb'
    # with fiona.open(vector_fp, layer='RESA') as src:
    #     print(src.bounds)

    # print(ds)