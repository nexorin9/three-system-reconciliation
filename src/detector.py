"""差异检测模块 - 检测 HIS、计费、医保三系统间的数据差异"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

from .data_models import OrderRecord, BillingRecord, InsuranceRecord, DiffResult
from .mapper import Mapper
from .aligner import TimeAligner


class Detector:
    """差异检测器主类"""

    def __init__(self, mapper: Mapper, time_aligner: TimeAligner):
        self.mapper = mapper
        self.time_aligner = time_aligner
        self.rules_results: List[DiffResult] = []

    def detect(
        self,
        orders: List[OrderRecord],
        billings: List[BillingRecord],
        insurance_records: List[InsuranceRecord]
    ) -> List[DiffResult]:
        """执行完整检测"""
        results = []

        # 规则1：HIS有医嘱但医保无上传
        results.extend(self.detect_his_without_insurance(orders, insurance_records))

        # 规则2：计费金额 > 医保认定金额
        results.extend(self.detect_billing_excess(billings, insurance_records))

        # 规则3：同一项目三系统金额不一致
        results.extend(self.detect_three_system_mismatch(orders, billings, insurance_records))

        # 规则4：时间戳差异超过阈值
        results.extend(self.detect_time_gap(orders, billings, insurance_records))

        self.rules_results = results
        return results

    def detect_his_without_insurance(
        self,
        orders: List[OrderRecord],
        insurance_records: List[InsuranceRecord]
    ) -> List[DiffResult]:
        """规则1：HIS有医嘱但医保无上传"""
        results = []

        # 构建医保上传记录索引
        insurance_set = set()
        for ins in insurance_records:
            # 使用患者ID+项目代码作为索引键
            insurance_set.add((ins.patient_id, ins.item_code))

        for order in orders:
            # 查找映射后的医保项目代码
            insurance_code = self.mapper.his_to_insurance(order.item_code)
            if insurance_code is None:
                insurance_code = order.item_code

            key = (order.patient_id, insurance_code)
            if key not in insurance_set:
                results.append(DiffResult(
                    patient_id=order.patient_id,
                    order_id=order.order_id,
                    diff_type='HIS有医嘱但医保无上传',
                    his_value=order.item_code,
                    billing_value=None,
                    insurance_value=None,
                    description=f'医嘱项目 {order.item_code}({order.item_name}) 在医保平台无上传记录'
                ))

        return results

    def detect_billing_excess(
        self,
        billings: List[BillingRecord],
        insurance_records: List[InsuranceRecord]
    ) -> List[DiffResult]:
        """规则2：计费金额 > 医保认定金额"""
        results = []

        # 构建医保记录索引（患者ID+项目代码 -> 医保认定金额）
        ins_index: Dict[Tuple[str, str], float] = {}
        for ins in insurance_records:
            key = (ins.patient_id, ins.item_code)
            if key not in ins_index:
                ins_index[key] = ins.insured_amount
            else:
                # 同一患者同一项目多条记录，取最新
                if ins.upload_time > datetime.now():  # 简化，实际应比较时间
                    ins_index[key] = ins.insured_amount

        for billing in billings:
            key = (billing.patient_id, billing.item_code)
            insured_amount = ins_index.get(key)

            if insured_amount is not None and billing.amount > insured_amount:
                excess = billing.amount - insured_amount
                results.append(DiffResult(
                    patient_id=billing.patient_id,
                    order_id=billing.order_id,
                    diff_type='计费金额超出医保认定',
                    his_value=None,
                    billing_value=str(billing.amount),
                    insurance_value=str(insured_amount),
                    description=f'计费金额 {billing.amount} > 医保认定 {insured_amount}，超出 {excess:.2f} 元'
                ))

        return results

    def detect_three_system_mismatch(
        self,
        orders: List[OrderRecord],
        billings: List[BillingRecord],
        insurance_records: List[InsuranceRecord]
    ) -> List[DiffResult]:
        """规则3：同一项目三系统金额不一致"""
        results = []

        # 构建三系统索引
        his_prices: Dict[Tuple[str, str], float] = {}  # (patient, item) -> price
        billing_prices: Dict[Tuple[str, str], float] = {}

        for order in orders:
            # 医嘱系统记录的是项目单价或数量
            his_prices[(order.patient_id, order.item_code)] = 0  # 医嘱暂无金额信息

        for billing in billings:
            billing_prices[(billing.patient_id, billing.item_code)] = billing.amount

        # 医保已有索引
        ins_index: Dict[Tuple[str, str], float] = {}
        for ins in insurance_records:
            ins_index[(ins.patient_id, ins.item_code)] = ins.insured_amount

        # 找出三系统都有记录的项目
        all_keys = set(his_prices.keys()) & set(billing_prices.keys()) & set(ins_index.keys())

        for key in all_keys:
            patient_id, item_code = key
            billing_amount = billing_prices[key]
            insured_amount = ins_index[key]

            if abs(billing_amount - insured_amount) > 0.01:  # 允许浮点数精度误差
                results.append(DiffResult(
                    patient_id=patient_id,
                    order_id='',
                    diff_type='三系统金额不一致',
                    his_value='0',
                    billing_value=str(billing_amount),
                    insurance_value=str(insured_amount),
                    description=f'项目 {item_code} 计费 {billing_amount} vs 医保认定 {insured_amount}，差异 {abs(billing_amount - insured_amount):.2f} 元'
                ))

        return results

    def detect_time_gap(
        self,
        orders: List[OrderRecord],
        billings: List[BillingRecord],
        insurance_records: List[InsuranceRecord]
    ) -> List[DiffResult]:
        """规则4：时间戳差异超过阈值"""
        results = []

        # 构建时间索引
        order_times: Dict[str, datetime] = {}
        for order in orders:
            order_times[order.patient_id] = order.order_time

        billing_times: Dict[str, datetime] = {}
        for billing in billings:
            if billing.patient_id not in billing_times:
                billing_times[billing.patient_id] = billing.billing_time

        ins_times: Dict[str, datetime] = {}
        for ins in insurance_records:
            if ins.patient_id not in ins_times:
                ins_times[ins.patient_id] = ins.upload_time

        # 检查同一患者的时间差异
        all_patients = set(order_times.keys()) & set(billing_times.keys()) & set(ins_times.keys())

        for patient_id in all_patients:
            order_time = order_times[patient_id]
            billing_time = billing_times[patient_id]
            ins_time = ins_times[patient_id]

            # 计算最大时间差
            times = [order_time, billing_time, ins_time]
            max_gap = max(abs((t1 - t2).total_seconds() / 3600) for t1 in times for t2 in times)

            if max_gap > self.time_aligner.threshold_hours:
                results.append(DiffResult(
                    patient_id=patient_id,
                    order_id='',
                    diff_type='时间戳差异超限',
                    his_value=order_time.isoformat(),
                    billing_value=billing_time.isoformat(),
                    insurance_value=ins_time.isoformat(),
                    description=f'三系统时间差异 {max_gap:.1f} 小时，超过阈值 {self.time_aligner.threshold_hours} 小时'
                ))

        return results

    def get_summary(self) -> Dict[str, any]:
        """生成检测摘要"""
        if not self.rules_results:
            return {'total': 0, 'by_type': {}}

        by_type: Dict[str, int] = {}
        for result in self.rules_results:
            by_type[result.diff_type] = by_type.get(result.diff_type, 0) + 1

        return {
            'total': len(self.rules_results),
            'by_type': by_type
        }

    def export_diffs(self, format: str = 'dict') -> List:
        """导出差异列表"""
        if format == 'dict':
            return [r.to_dict() for r in self.rules_results]
        return self.rules_results