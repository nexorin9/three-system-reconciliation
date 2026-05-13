"""主数据映射管理模块 - 管理 HIS、计费、医保三系统间的项目代码映射"""
import csv
import sqlite3
from typing import Optional, Dict, List
from .data_models import MappingEntry


class Mapper:
    """主数据映射管理器"""

    def __init__(self):
        self.mappings: Dict[str, MappingEntry] = {}  # his_code -> MappingEntry

    def load_from_csv(self, file_path: str) -> int:
        """从 CSV 文件加载三向对照表"""
        count = 0
        try:
            with open(file_path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    his_code = row.get('his_code', '').strip()
                    billing_code = row.get('billing_code', '').strip()
                    insurance_code = row.get('insurance_code', '').strip()

                    if his_code and billing_code and insurance_code:
                        entry = MappingEntry(
                            his_code=his_code,
                            billing_code=billing_code,
                            insurance_code=insurance_code
                        )
                        self.mappings[his_code] = entry
                        count += 1
        except FileNotFoundError:
            raise FileNotFoundError(f"映射表文件未找到: {file_path}")
        except Exception as e:
            raise Exception(f"加载映射表失败: {str(e)}")
        return count

    def add_mapping(self, his_code: str, billing_code: str, insurance_code: str):
        """添加单个映射"""
        entry = MappingEntry(
            his_code=his_code,
            billing_code=billing_code,
            insurance_code=insurance_code
        )
        self.mappings[his_code] = entry

    def his_to_billing(self, his_code: str) -> Optional[str]:
        """医嘱代码 -> 计费代码"""
        entry = self.mappings.get(his_code)
        return entry.billing_code if entry else None

    def his_to_insurance(self, his_code: str) -> Optional[str]:
        """医嘱代码 -> 医保代码"""
        entry = self.mappings.get(his_code)
        return entry.insurance_code if entry else None

    def billing_to_insurance(self, billing_code: str) -> Optional[str]:
        """计费代码 -> 医保代码（反向查询）"""
        for entry in self.mappings.values():
            if entry.billing_code == billing_code:
                return entry.insurance_code
        return None

    def get_mapping(self, his_code: str) -> Optional[MappingEntry]:
        """通用查询"""
        return self.mappings.get(his_code)

    def save_to_sqlite(self, db_path: str):
        """保存到 SQLite 数据库"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # 创建表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mappings (
                his_code TEXT PRIMARY KEY,
                billing_code TEXT NOT NULL,
                insurance_code TEXT NOT NULL
            )
        ''')

        # 插入数据
        cursor.execute('DELETE FROM mappings')
        for entry in self.mappings.values():
            cursor.execute(
                'INSERT INTO mappings VALUES (?, ?, ?)',
                (entry.his_code, entry.billing_code, entry.insurance_code)
            )

        conn.commit()
        conn.close()

    def load_from_sqlite(self, db_path: str):
        """从 SQLite 数据库加载"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT his_code, billing_code, insurance_code FROM mappings')
        for row in cursor.fetchall():
            entry = MappingEntry(
                his_code=row[0],
                billing_code=row[1],
                insurance_code=row[2]
            )
            self.mappings[row[0]] = entry

        conn.close()

    def get_all_mappings(self) -> List[MappingEntry]:
        """获取所有映射"""
        return list(self.mappings.values())

    def clear(self):
        """清空映射表"""
        self.mappings = {}