"""数据模型模块 - 定义核心数据结构"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class OrderRecord:
    """HIS医嘱记录"""
    patient_id: str
    order_id: str
    order_type: str
    order_time: datetime
    dept: str
    item_code: str
    item_name: str

    def __repr__(self) -> str:
        return f"OrderRecord(patient={self.patient_id}, order={self.order_id}, item={self.item_code}, time={self.order_time})"

    def validate(self) -> List[str]:
        """验证数据合法性，返回错误列表"""
        errors = []
        if not self.patient_id:
            errors.append("patient_id 不能为空")
        if not self.order_id:
            errors.append("order_id 不能为空")
        if not self.item_code:
            errors.append("item_code 不能为空")
        if self.order_time is None:
            errors.append("order_time 不能为空")
        return errors


@dataclass
class BillingRecord:
    """计费记录"""
    patient_id: str
    order_id: str
    billing_time: datetime
    item_code: str
    amount: float
    quantity: int = 1

    def __repr__(self) -> str:
        return f"BillingRecord(patient={self.patient_id}, order={self.order_id}, item={self.item_code}, amount={self.amount})"

    def validate(self) -> List[str]:
        """验证数据合法性"""
        errors = []
        if not self.patient_id:
            errors.append("patient_id 不能为空")
        if not self.order_id:
            errors.append("order_id 不能为空")
        if not self.item_code:
            errors.append("item_code 不能为空")
        if self.amount < 0:
            errors.append("amount 不能为负数")
        if self.quantity < 0:
            errors.append("quantity 不能为负数")
        return errors


@dataclass
class InsuranceRecord:
    """医保上传记录"""
    patient_id: str
    settlement_id: str
    upload_time: datetime
    item_code: str
    insured_amount: float

    def __repr__(self) -> str:
        return f"InsuranceRecord(patient={self.patient_id}, settlement={self.settlement_id}, item={self.item_code}, amount={self.insured_amount})"

    def validate(self) -> List[str]:
        """验证数据合法性"""
        errors = []
        if not self.patient_id:
            errors.append("patient_id 不能为空")
        if not self.settlement_id:
            errors.append("settlement_id 不能为空")
        if not self.item_code:
            errors.append("item_code 不能为空")
        if self.insured_amount < 0:
            errors.append("insured_amount 不能为负数")
        return errors


@dataclass
class MappingEntry:
    """三向映射表条目"""
    his_code: str
    billing_code: str
    insurance_code: str

    def __repr__(self) -> str:
        return f"MappingEntry(HIS={self.his_code}, BILLING={self.billing_code}, INS={self.insurance_code})"

    def validate(self) -> List[str]:
        """验证数据合法性"""
        errors = []
        if not self.his_code:
            errors.append("his_code 不能为空")
        if not self.billing_code:
            errors.append("billing_code 不能为空")
        if not self.insurance_code:
            errors.append("insurance_code 不能为空")
        return errors


@dataclass
class DiffResult:
    """差异检测结果"""
    patient_id: str
    order_id: str
    diff_type: str
    his_value: Optional[str] = None
    billing_value: Optional[str] = None
    insurance_value: Optional[str] = None
    description: str = ""

    def __repr__(self) -> str:
        return f"DiffResult(patient={self.patient_id}, type={self.diff_type}, desc={self.description})"

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'patient_id': self.patient_id,
            'order_id': self.order_id,
            'diff_type': self.diff_type,
            'his_value': self.his_value,
            'billing_value': self.billing_value,
            'insurance_value': self.insurance_value,
            'description': self.description
        }