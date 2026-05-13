"""时间对齐引擎 - 将三个系统的时间戳统一到同一口径"""
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class TimeOffset:
    """时间偏移配置"""
    source: str  # 'his', 'billing', 'insurance'
    target: str
    offset_hours: float  # 正数表示目标时间比源时间晚


class TimeAligner:
    """时间对齐引擎"""

    DEFAULT_THRESHOLD_HOURS = 4.0

    def __init__(self):
        self.offsets: Dict[Tuple[str, str], TimeOffset] = {}
        self.threshold_hours: float = self.DEFAULT_THRESHOLD_HOURS

    def align_timezone(self, dt: datetime, tz_offset: int = 8) -> datetime:
        """统一时区（默认北京时间 UTC+8）"""
        # 这里简化处理，实际可能需要更复杂的时区处理
        return dt

    def set_offset(self, source: str, target: str, offset_hours: float):
        """设置时间偏移量"""
        self.offsets[(source, target)] = TimeOffset(
            source=source,
            target=target,
            offset_hours=offset_hours
        )

    def get_offset(self, source: str, target: str) -> float:
        """获取偏移量"""
        offset = self.offsets.get((source, target))
        return offset.offset_hours if offset else 0.0

    def align_order_time(self, order_time: datetime) -> datetime:
        """对齐医嘱时间（HIS 以开立时间为准，直接使用）"""
        return order_time

    def align_billing_time(self, billing_time: datetime, reference_order_time: Optional[datetime] = None) -> datetime:
        """对齐计费时间（计费时间通常比医嘱开立晚）"""
        offset_hours = self.get_offset('billing', 'his')
        aligned = billing_time - timedelta(hours=offset_hours)
        return aligned

    def align_insurance_time(self, insurance_time: datetime, reference_order_time: Optional[datetime] = None) -> datetime:
        """对齐医保上传时间（医保以结算上传时间为准，可能比实际计费晚）"""
        offset_hours = self.get_offset('insurance', 'his')
        aligned = insurance_time - timedelta(hours=offset_hours)
        return aligned

    def detect_time_gap(self, time1: datetime, time2: datetime, threshold: Optional[float] = None) -> Tuple[bool, float]:
        """检测时间差是否超过阈值

        Returns:
            (is_exceeded, gap_hours)
        """
        if threshold is None:
            threshold = self.threshold_hours

        delta = abs((time1 - time2).total_seconds() / 3600)
        return delta > threshold, delta

    def apply_offsets(self, order_time: datetime, billing_time: datetime, insurance_time: datetime) -> Tuple[datetime, datetime, datetime]:
        """应用时间偏移配置，对齐三个系统的时间"""
        # 医嘱时间：HIS 开立时间，直接使用
        aligned_order = self.align_order_time(order_time)

        # 计费时间：减去配置的偏移量，还原到参考时间
        offset_billing = self.get_offset('billing', 'his')
        aligned_billing = billing_time - timedelta(hours=offset_billing)

        # 医保时间：减去配置的偏移量
        offset_insurance = self.get_offset('insurance', 'his')
        aligned_insurance = insurance_time - timedelta(hours=offset_insurance)

        return aligned_order, aligned_billing, aligned_insurance

    def set_threshold(self, hours: float):
        """设置时间差阈值"""
        self.threshold_hours = hours

    def get_time_stats(self, aligned_times: Dict[str, datetime]) -> Dict[str, any]:
        """统计时间对齐情况"""
        if not aligned_times:
            return {}

        times = list(aligned_times.values())
        if len(times) < 2:
            return {'count': len(times)}

        min_time = min(times)
        max_time = max(times)
        gap_hours = (max_time - min_time).total_seconds() / 3600

        return {
            'count': len(times),
            'min_time': min_time,
            'max_time': max_time,
            'total_gap_hours': gap_hours,
            'is_exceeded': gap_hours > self.threshold_hours
        }