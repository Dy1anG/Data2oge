import http.client
import json
from pprint import pprint
import requests
import os


def create_vp(product_info, config_path = r'vector2db/config.json'):

    with open(config_path, 'r') as f:
        vp_config = json.load(f)['vector_api']

    host = vp_config['host']
    port = vp_config['port']

    conn = http.client.HTTPConnection(host, port)

    payload = json.dumps({
       "username": "edu_admin",
       "password": "123456"
    })
    headers = {
       'User-Agent': 'Apifox/1.0.0 (https://apifox.com)',
       'Content-Type': 'application/json',
       'Accept': '*/*',
       'Host': f'{host}:{port}',
       'Connection': 'keep-alive'
    }

    conn.request("POST",
                 "/gateway/oauth/token?scopes=web&client_secret=123456&client_id=test&username=edu_admin&password=123456&grant_type=password",
                 payload,
                 headers
                 )

    res = conn.getresponse()
    data = res.read()
    info = json.loads(data.decode("utf-8"))

    url = f'http://{host}:{port}/gateway/management/vector-product/add'
    autho = f"{info['data']['tokenHead']}{info['data']['token']}"
    headers = {
        'Authorization': autho,
        'Content-Type': 'application/json'
    }

    # Send the POST request
    response = requests.post(url, headers=headers, data=json.dumps(product_info))

    # Check the response
    add_success = False
    if response.status_code == 200:
        if response.json()['code'] != 20000:
            if '已注册' in response.json()['msg']:
                # 更新产品
                url = f'http://{host}:{port}/gateway/management/vector-product/update'
                product_info['id'] = response.json()['data']
                response = requests.post(url, headers=headers, data=json.dumps(product_info))
                if response.status_code == 200:
                    add_success = True
                    # print(f'Update table success, {product_info["tableName"]}')
        else:
            add_success = True

    # print(add_response.json())
    # if add_success:
    #     # 更新产品
    #     product_info['tableName'] = 'oge_vector_test_han-9'
    #     product_info['id'] = add_response.json()['data']
    #
    #     update_response = requests.post(url.replace('/add', '/update'), headers=headers, data=json.dumps(product_info))
    #     print(update_response.json())

    if conn: conn.close()

    return add_success, response.json()

if __name__ == '__main__':

    # Define the data

    name = 'oge_vector_test_copy1'
    product_info = {
       "catalogId": 313,
       "name": name,
       "alias": name,
       "aliasEn": name,
       "description": "111111",
       "descriptionEn": "aliqua voluptate",
       "crs": "EPSG:4490",
       "minLat": 18.298607765000042,
       "maxLat": 53.00389841500004,
       "minLon": 75.96964633500005,
       "maxLon": 134.5110863850001,
       "sampleCode": "test",
       "coverImage": None,
       "source": "admin",
       "timeFrame": "2026-02-19 05:27:37至2056-02-19 05:27:37",
       "area": "some place",
       "areaEn": "some place",
       "copyright": "test",
       "productionDate": "2026-04-17",
       "tableName": name,
       # "tableStruct": "[{\"fieldName\":\"id\",\"fieldType\":\"integer\"},{\"fieldName\":\"geometry\",\"fieldType\":\"geometry(LineString,4490)\"},{\"fieldName\":\"ogc_fid\",\"fieldType\":\"bigint\"},{\"fieldName\":\"objectid\",\"fieldType\":\"numeric\"},{\"fieldName\":\"gb\",\"fieldType\":\"bigint\"},{\"fieldName\":\"rn\",\"fieldType\":\"character varying(7)\"},{\"fieldName\":\"name\",\"fieldType\":\"character varying(84)\"},{\"fieldName\":\"type\",\"fieldType\":\"character varying(20)\"},{\"fieldName\":\"shape_leng\",\"fieldType\":\"numeric\"},{\"fieldName\":\"memo\",\"fieldType\":\"character varying(50)\"}]",
       "geometryType": "LineString",
       "elementsCount": 1919,
       "dataPrecision": "数据精度",
       "storageFormat": "geojson",
       "charset": "utf-8",
       "metadata": "{}",
       "tagIds": []
    }

    # vector/add
    # 在oge_vector_fact中新建一条记录，成功则返回该记录的product_id

    r = create_vp(product_info)
    print(r)