#!/usr/bin/env python3
"""
修复数据库表结构的脚本
主要解决 oge_vector_fact 表的 id 字段不自增的问题
"""

import psycopg2
from vector2db.config.db_config import DB_CONN_PARAMS

def fix_oge_vector_fact_table():
    """修复 oge_vector_fact 表的 id 字段，使其自增"""
    
    # 修复SQL
    fix_sql = """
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
                
                RAISE NOTICE 'oge_vector_fact 表修复完成，id 字段现在支持自增';
            ELSE
                RAISE NOTICE 'oge_vector_fact 表的 id 字段已经是自增的，无需修复';
            END IF;
        ELSE
            RAISE NOTICE 'oge_vector_fact 表不存在，请先创建表';
        END IF;
    END $$;
    """
    
    try:
        conn = psycopg2.connect(**DB_CONN_PARAMS)
        cur = conn.cursor()
        
        # 执行修复
        cur.execute(fix_sql)
        
        # 验证修复结果
        cur.execute("""
            SELECT column_name, column_default, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'oge_vector_fact' AND column_name = 'id'
        """)
        
        result = cur.fetchone()
        if result:
            column_name, column_default, is_nullable = result
            print("✅ 修复完成！")
            print(f"字段名: {column_name}")
            print(f"默认值: {column_default}")
            print(f"是否可空: {is_nullable}")
            
            if column_default and 'nextval' in column_default:
                print("✅ id 字段现在支持自增")
            else:
                print("⚠️  id 字段可能仍有问题")
        else:
            print("❌ 无法找到 oge_vector_fact 表")
        
        conn.commit()
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ 修复失败: {e}")
        return False
    
    return True

def test_insert():
    """测试插入功能"""
    test_data = {
        'product_key': 1,
        'table_name': 'test_table_123',
        'create_by': 'admin',
        'where_store': 1
    }
    
    try:
        conn = psycopg2.connect(**DB_CONN_PARAMS)
        cur = conn.cursor()
        
        # 尝试插入测试数据
        fields = list(test_data.keys())
        values = [test_data[f] for f in fields]
        placeholders = ','.join(['%s'] * len(fields))
        sql = f'INSERT INTO oge_vector_fact ({",".join(fields)}) VALUES ({placeholders}) RETURNING id;'
        
        cur.execute(sql, values)
        new_id = cur.fetchone()[0]
        
        print(f"✅ 测试插入成功，新ID: {new_id}")
        
        # 清理测试数据
        cur.execute("DELETE FROM oge_vector_fact WHERE table_name = %s", ('test_table_123',))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ 测试插入失败: {e}")
        return False

def main():
    """主函数"""
    print("🔧 开始修复 oge_vector_fact 表结构...")
    
    # 修复表结构
    if fix_oge_vector_fact_table():
        print("\n🧪 开始测试插入功能...")
        
        # 测试插入
        if test_insert():
            print("\n✅ 所有修复和测试完成！")
        else:
            print("\n❌ 插入测试失败，可能需要进一步检查")
    else:
        print("\n❌ 表结构修复失败")

if __name__ == '__main__':
    main() 