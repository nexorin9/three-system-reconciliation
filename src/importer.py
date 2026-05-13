"""数据导入模块 - 支持 HIS、计费、医保三系统的 CSV 数据导入"""
import csv
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from abc import ABC, abstractmethod

from .data_models import OrderRecord, BillingRecord, InsuranceRecord


class BaseImporter(ABC):
    """数据导入器基类"""

    ENCODING_OPTIONS = ['gbk', 'utf-8', 'utf-8-sig']

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def detect_encoding(self, file_path: str) -> str:
        """自动检测文件编码"""
        for encoding in self.ENCODING_OPTIONS:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    f.read(1024)
                return encoding
            except (UnicodeDecodeError, LookupError):
                continue
        # 默认返回 GBK
        return 'gbk'

    def read_csv(self, file_path: str) -> List[Dict[str, Any]]:
        """读取 CSV 文件"""
        encoding = self.detect_encoding(file_path)
        rows = []
        try:
            with open(file_path, 'r', encoding=encoding, newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rows.append(row)
        except FileNotFoundError:
            self.errors.append(f"文件未找到: {file_path}")
        except Exception as e:
            self.errors.append(f"读取文件失败: {str(e)}")
        return rows

    @abstractmethod
    def validate_row(self, row: Dict[str, Any]) -> bool:
        """验证必填字段"""
        pass

    @abstractmethod
    def to_records(self) -> List:
        """转换为记录列表"""
        pass

    def parse_time(self, time_str: str) -> Optional[datetime]:
        """解析时间字符串，支持多种格式"""
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y/%m/%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y/%m/%d %H:%M',
            '%Y-%m-%d',
            '%Y%m%d',
            '%Y/%m/%d',
        ]
        if not time_str:
            return None
        for fmt in formats:
            try:
                return datetime.strptime(time_str.strip(), fmt)
            except ValueError:
                continue
        self.warnings.append(f"无法解析时间格式: {time_str}")
        return None

    def get_errors(self) -> List[str]:
        """获取错误列表"""
        return self.errors

    def get_warnings(self) -> List[str]:
        """获取警告列表"""
        return self.warnings

    def clear_errors(self):
        """清空错误和警告"""
        self.errors = []
        self.warnings = []


class OrderImporter(BaseImporter):
    """HIS医嘱系统导入器"""

    REQUIRED_FIELDS = ['patient_id', 'order_id', 'order_time', 'item_code']

    def __init__(self, file_path: str):
        super().__init__()
        self.file_path = file_path
        self.rows: List[Dict[str, Any]] = []
        self.records: List[OrderRecord] = []

    def import_data(self) -> List[OrderRecord]:
        """导入医嘱数据"""
        self.rows = self.read_csv(self.file_path)
        return self.to_records()

    def validate_row(self, row: Dict[str, Any]) -> bool:
        """验证必填字段"""
        for field in self.REQUIRED_FIELDS:
            if field not in row or not row[field]:
                self.errors.append(f"缺少必填字段或值为空: {field}")
                return False
        return True

    def to_records(self) -> List[OrderRecord]:
        """转换为 OrderRecord 列表"""
        self.records = []
        for i, row in enumerate(self.rows, 1):
            if not self.validate_row(row):
                self.warnings.append(f"第 {i} 行数据验证失败，跳过")
                continue

            order_time = self.parse_time(row.get('order_time', ''))
            if order_time is None:
                self.warnings.append(f"第 {i} 行时间解析失败，跳过")
                continue

            record = OrderRecord(
                patient_id=row.get('patient_id', '').strip(),
                order_id=row.get('order_id', '').strip(),
                order_type=row.get('order_type', '').strip(),
                order_time=order_time,
                dept=row.get('dept', '').strip(),
                item_code=row.get('item_code', '').strip(),
                item_name=row.get('item_name', row.get('item_code', '')).strip()
            )
            self.records.append(record)
        return self.records


class BillingImporter(BaseImporter):
    """计费系统导入器"""

    REQUIRED_FIELDS = ['patient_id', 'order_id', 'billing_time', 'item_code', 'amount']

    def __init__(self, file_path: str):
        super().__init__()
        self.file_path = file_path
        self.rows: List[Dict[str, Any]] = []
        self.records: List[BillingRecord] = []

    def import_data(self) -> List[BillingRecord]:
        """导入计费数据"""
        self.rows = self.read_csv(self.file_path)
        return self.to_records()

    def validate_row(self, row: Dict[str, Any]) -> bool:
        """验证必填字段"""
        for field in self.REQUIRED_FIELDS:
            if field not in row or not row[field]:
                self.errors.append(f"缺少必填字段或值为空: {field}")
                return False
        # 验证金额格式
        try:
            float(row.get('amount', 0))
        except ValueError:
            self.errors.append(f"金额格式错误: {row.get('amount')}")
            return False
        return True

    def to_records(self) -> List[BillingRecord]:
        """转换为 BillingRecord 列表"""
        self.records = []
        for i, row in enumerate(self.rows, 1):
            if not self.validate_row(row):
                self.warnings.append(f"第 {i} 行数据验证失败，跳过")
                continue

            billing_time = self.parse_time(row.get('billing_time', ''))
            if billing_time is None:
                self.warnings.append(f"第 {i} 行时间解析失败，跳过")
                continue

            record = BillingRecord(
                patient_id=row.get('patient_id', '').strip(),
                order_id=row.get('order_id', '').strip(),
                billing_time=billing_time,
                item_code=row.get('item_code', '').strip(),
                amount=float(row.get('amount', 0)),
                quantity=int(row.get('quantity', 1) or 1)
            )
            self.records.append(record)
        return self.records


class InsuranceImporter(BaseImporter):
    """医保上传系统导入器"""

    REQUIRED_FIELDS = ['patient_id', 'settlement_id', 'upload_time', 'item_code', 'insured_amount']

    def __init__(self, file_path: str):
        super().__init__()
        self.file_path = file_path
        self.rows: List[Dict[str, Any]] = []
        self.records: List[InsuranceRecord] = []

    def import_data(self) -> List[InsuranceRecord]:
        """导入医保数据"""
        self.rows = self.read_csv(self.file_path)
        return self.to_records()

    def validate_row(self, row: Dict[str, Any]) -> bool:
        """验证必填字段"""
        for field in self.REQUIRED_FIELDS:
            if field not in row or not row[field]:
                self.errors.append(f"缺少必填字段或值为空: {field}")
                return False
        # 验证金额格式
        try:
            float(row.get('insured_amount', 0))
        except ValueError:
            self.errors.append(f"金额格式错误: {row.get('insured_amount')}")
            return False
        return True

    def to_records(self) -> List[InsuranceRecord]:
        """转换为 InsuranceRecord 列表"""
        self.records = []
        for i, row in enumerate(self.rows, 1):
            if not self.validate_row(row):
                self.warnings.append(f"第 {i} 行数据验证失败，跳过")
                continue

            upload_time = self.parse_time(row.get('upload_time', ''))
            if upload_time is None:
                self.warnings.append(f"第 {i} 行时间解析失败，跳过")
                continue

            record = InsuranceRecord(
                patient_id=row.get('patient_id', '').strip(),
                settlement_id=row.get('settlement_id', '').strip(),
                upload_time=upload_time,
                item_code=row.get('item_code', '').strip(),
                insured_amount=float(row.get('insured_amount', 0))
            )
            self.records.append(record)
        return self.records