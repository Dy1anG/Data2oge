import psycopg2
from vector2db.config.db_config import DB_CONN_PARAMS

def create_tables():
    sqls = [
        '''
        CREATE TABLE IF NOT EXISTS oge_vector_import_metadata (
            id SERIAL PRIMARY KEY,
            file_name VARCHAR(255) NOT NULL,
            file_path TEXT NOT NULL,
            file_format VARCHAR(30) NOT NULL,
            file_size BIGINT,
            file_modified TIMESTAMP,
            file_encoding VARCHAR(20),
            file_checksum VARCHAR(64),
            layer_name VARCHAR(100),
            geometry_type VARCHAR(50) NOT NULL,
            feature_count INTEGER NOT NULL,
            source_crs VARCHAR(100),
            target_crs VARCHAR(100) NOT NULL,
            crs_transform BOOLEAN DEFAULT false,
            bbox_minx FLOAT8,
            bbox_miny FLOAT8,
            bbox_maxx FLOAT8,
            bbox_maxy FLOAT8,
            -- processing_time INTEGER,
            error_count INTEGER DEFAULT 0,
            warning_count INTEGER DEFAULT 0,
            table_name VARCHAR(255) NOT NULL,
            table_uuid VARCHAR(10) NOT NULL,
            attribute_schema JSONB,
            quality_metrics JSONB,
            processing_info JSONB,
            owner VARCHAR(32),
            import_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status INTEGER DEFAULT 1
        );
        ''',
        '''
        -- 修复 oge_vector_fact 表的 id 字段，使其自增
        DO $$
        BEGIN
            -- 检查表是否存在
            IF EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'oge_vector_fact') THEN
                -- 检查 id 字段是否已经是 SERIAL
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'oge_vector_fact' 
                    AND column_name = 'id' 
                    AND column_default LIKE 'nextval%'
                ) THEN
                    -- 创建序列
                    CREATE SEQUENCE IF NOT EXISTS oge_vector_fact_id_seq;
                    
                    -- 修改 id 字段为 SERIAL
                    ALTER TABLE oge_vector_fact ALTER COLUMN id SET DEFAULT nextval('oge_vector_fact_id_seq');
                    ALTER SEQUENCE oge_vector_fact_id_seq OWNED BY oge_vector_fact.id;
                    
                    -- 设置序列的当前值为表中最大 id + 1
                    SELECT setval('oge_vector_fact_id_seq', COALESCE((SELECT MAX(id) FROM oge_vector_fact), 0) + 1);
                END IF;
            END IF;
        END $$;
        '''
    ]
    conn = psycopg2.connect(**DB_CONN_PARAMS)
    cur = conn.cursor()
    for sql in sqls:
        cur.execute(sql)
    conn.commit()
    cur.close()
    conn.close()
    print('矢量入库元数据表创建完成')
    print('oge_vector_fact 表结构修复完成')

if __name__ == '__main__':
    create_tables() 