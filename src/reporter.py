"""报告生成模块 - 生成差异对照表和可视化报告"""
from typing import List, Dict, Optional
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
import os

from .data_models import DiffResult


class Reporter:
    """报告生成器"""

    def __init__(self, template_dir: Optional[str] = None):
        if template_dir and os.path.exists(template_dir):
            self.env = Environment(loader=FileSystemLoader(template_dir))
            self.template = self.env.get_template('report.html')
        else:
            self.env = None
            self.template = None

    def print_summary(self, results: List[DiffResult], console):
        """在终端打印检测摘要"""
        from rich.console import Console
        from rich.table import Table

        console = console or Console()

        summary = self._generate_summary(results)

        table = Table(title="三系统口径差异检测摘要")
        table.add_column("差异类型", style="cyan")
        table.add_column("数量", style="magenta")

        for diff_type, count in summary['by_type'].items():
            table.add_row(diff_type, str(count))

        table.add_row("总计", str(summary['total']), style="bold green")

        console.print(table)

    def print_diff_table(self, results: List[DiffResult], console):
        """在终端打印差异表格"""
        from rich.console import Console
        from rich.table import Table

        console = console or Console()

        table = Table(title="差异明细", show_lines=True)
        table.add_column("患者ID", style="cyan")
        table.add_column("医嘱ID", style="cyan")
        table.add_column("差异类型", style="yellow")
        table.add_column("HIS值", style="blue")
        table.add_column("计费值", style="green")
        table.add_column("医保值", style="red")
        table.add_column("描述", style="white")

        for result in results:
            table.add_row(
                result.patient_id,
                result.order_id,
                result.diff_type,
                result.his_value or '-',
                result.billing_value or '-',
                result.insurance_value or '-',
                result.description
            )

        console.print(table)

    def print_time_stats(self, stats: Dict, console):
        """打印时间统计"""
        from rich.console import Console
        from rich.panel import Panel

        console = console or Console()

        content = f"""时间对齐统计:
- 时间差阈值: {stats.get('time_gap_threshold', 'N/A')} 小时
- 超限数量: {stats.get('time_gap_count', 0)}
- 平均时间差: {stats.get('avg_time_gap', 0):.2f} 小时
"""
        console.print(Panel(content, title="时间统计", border_style="blue"))

    def print_dept_stats(self, stats: Dict, console):
        """打印部门统计"""
        from rich.console import Console
        from rich.panel import Panel

        console = console or Console()

        content = "部门分布统计:\n"
        for dept, count in stats.get('by_dept', {}).items():
            content += f"- {dept}: {count} 条\n"

        console.print(Panel(content, title="部门统计", border_style="green"))

    def print_amount_stats(self, stats: Dict, console):
        """打印金额统计"""
        from rich.console import Console
        from rich.panel import Panel

        console = console or Console()

        content = f"""金额差异统计:
- 差异总金额: {stats.get('total_amount_gap', 0):.2f} 元
- 最大差异: {stats.get('max_amount_gap', 0):.2f} 元
- 平均差异: {stats.get('avg_amount_gap', 0):.2f} 元
"""
        console.print(Panel(content, title="金额统计", border_style="yellow"))

    def print_recommendations(self, results: List[DiffResult], console):
        """打印整改建议"""
        from rich.console import Console
        from rich.panel import Panel

        console = console or Console()

        # 按类型分组
        by_type: Dict[str, List[DiffResult]] = {}
        for result in results:
            if result.diff_type not in by_type:
                by_type[result.diff_type] = []
            by_type[result.diff_type].append(result)

        content = "整改建议:\n\n"

        if 'HIS有医嘱但医保无上传' in by_type:
            content += "1. HIS有医嘱但医保无上传（可能原因：漏上传/审核拒绝/不符合报销范围）\n"
            content += f"   - 建议：检查医保上传接口，确认是否为漏传或审核被拒\n"
            content += f"   - 影响数量：{len(by_type['HIS有医嘱但医保无上传'])} 条\n\n"

        if '计费金额超出医保认定' in by_type:
            content += "2. 计费金额超出医保认定金额\n"
            content += f"   - 建议：核实计费项目是否符合医保报销范围，检查折扣率配置\n"
            content += f"   - 影响数量：{len(by_type['计费金额超出医保认定'])} 条\n\n"

        if '三系统金额不一致' in by_type:
            content += "3. 三系统金额不一致\n"
            content += f"   - 建议：核对主数据映射表，确认项目代码映射是否正确\n"
            content += f"   - 影响数量：{len(by_type['三系统金额不一致'])} 条\n\n"

        if '时间戳差异超限' in by_type:
            content += "4. 时间戳差异超过阈值\n"
            content += f"   - 建议：检查日终结算时间差、补录操作或接口延迟\n"
            content += f"   - 影响数量：{len(by_type['时间戳差异超限'])} 条\n\n"

        console.print(Panel(content, title="整改建议", border_style="red"))

    def generate_html_report(self, results: List[DiffResult], output_path: str, stats: Optional[Dict] = None):
        """生成 HTML 报告"""
        if self.template is None:
            # 使用默认模板
            html_content = self._generate_default_html(results, stats)
        else:
            html_content = self.template.render(results=results, stats=stats or {})

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _generate_default_html(self, results: List[DiffResult], stats: Optional[Dict] = None) -> str:
        """生成默认 HTML 报告"""
        summary = self._generate_summary(results)

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>三系统口径差异检测报告</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        body {{ font-family: "Microsoft YaHei", Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .summary-card {{ flex: 1; padding: 15px; border-radius: 8px; text-align: center; }}
        .summary-card.total {{ background: #e3f2fd; }}
        .summary-card.warning {{ background: #fff3cd; }}
        .summary-card h2 {{ margin: 0; font-size: 2em; }}
        .summary-card p {{ margin: 5px 0 0 0; color: #666; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th {{ background: #007bff; color: white; padding: 12px; text-align: left; }}
        td {{ padding: 10px; border-bottom: 1px solid #ddd; }}
        tr:hover {{ background: #f5f5f5; }}
        .type-his {{ color: #007bff; }}
        .type-billing {{ color: #28a745; }}
        .type-insurance {{ color: #dc3545; }}
        .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0; }}
        .chart {{ background: white; border-radius: 8px; padding: 15px; }}
        @media print {{ body {{ background: white; }} .container {{ box-shadow: none; }} }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🏥 医嘱-计费-医保三系统口径差异检测报告</h1>
        <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

        <div class="summary">
            <div class="summary-card total">
                <h2>{summary['total']}</h2>
                <p>差异总数量</p>
            </div>
"""
        for diff_type, count in summary['by_type'].items():
            html += f"""
            <div class="summary-card warning">
                <h2>{count}</h2>
                <p>{diff_type}</p>
            </div>
"""
        html += """
        </div>

        <div class="charts">
            <div class="chart">
                <div id="typeChart" style="width: 100%; height: 300px;"></div>
            </div>
            <div class="chart">
                <div id="amountChart" style="width: 100%; height: 300px;"></div>
            </div>
        </div>

        <h2>差异明细</h2>
        <table>
            <thead>
                <tr>
                    <th>患者ID</th>
                    <th>医嘱ID</th>
                    <th>差异类型</th>
                    <th>HIS值</th>
                    <th>计费值</th>
                    <th>医保值</th>
                    <th>描述</th>
                </tr>
            </thead>
            <tbody>
"""
        for result in results:
            html += f"""
                <tr>
                    <td>{result.patient_id}</td>
                    <td>{result.order_id}</td>
                    <td>{result.diff_type}</td>
                    <td>{result.his_value or '-'}</td>
                    <td>{result.billing_value or '-'}</td>
                    <td>{result.insurance_value or '-'}</td>
                    <td>{result.description}</td>
                </tr>
"""
        html += """
            </tbody>
        </table>

        <script>
            var typeChart = echarts.init(document.getElementById('typeChart'));
            typeChart.setOption({
                title: { text: '差异类型分布' },
                tooltip: {},
                series: [{
                    type: 'pie',
                    radius: '60%',
                    data: [
"""
        for i, (diff_type, count) in enumerate(summary['by_type'].items()):
            comma = ',' if i < len(summary['by_type']) - 1 else ''
            html += f"""
                        {{ name: '{diff_type}', value: {count} }}{{comma}}
"""
        html += """
                    ]
                }]
            });

            var amountChart = echarts.init(document.getElementById('amountChart'));
            amountChart.setOption({
                title: { text: '金额差异分布' },
                tooltip: { trigger: 'axis' },
                xAxis: { type: 'category', data: ['0-10元', '10-50元', '50-100元', '100元以上'] },
                yAxis: { type: 'value' },
                series: [{ type: 'bar', data: [0, 0, 0, 0] }]
            });
        </script>
    </div>
</body>
</html>
"""
        return html

    def _generate_summary(self, results: List[DiffResult]) -> Dict:
        """生成摘要统计"""
        by_type: Dict[str, int] = {}
        total_amount_gap = 0.0

        for result in results:
            by_type[result.diff_type] = by_type.get(result.diff_type, 0) + 1

            # 计算金额差异
            try:
                billing = float(result.billing_value or 0)
                insurance = float(result.insurance_value or 0)
                total_amount_gap += abs(billing - insurance)
            except (ValueError, TypeError):
                pass

        return {
            'total': len(results),
            'by_type': by_type,
            'total_amount_gap': total_amount_gap
        }

    def export_csv(self, results: List[DiffResult], output_path: str):
        """导出为 CSV 格式"""
        import csv

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['患者ID', '医嘱ID', '差异类型', 'HIS值', '计费值', '医保值', '描述'])
            for result in results:
                writer.writerow([
                    result.patient_id,
                    result.order_id,
                    result.diff_type,
                    result.his_value or '',
                    result.billing_value or '',
                    result.insurance_value or '',
                    result.description
                ])

    def export_json(self, results: List[DiffResult], output_path: str):
        """导出为 JSON 格式"""
        import json

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump([r.to_dict() for r in results], f, ensure_ascii=False, indent=2)

    def export_summary_markdown(self, results: List[DiffResult], output_path: str):
        """导出为 Markdown 摘要"""
        summary = self._generate_summary(results)

        md = f"""# 三系统口径差异检测报告

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 摘要

- **差异总数量**: {summary['total']} 条

"""
        for diff_type, count in summary['by_type'].items():
            md += f"- **{diff_type}**: {count} 条\n"

        md += f"\n- **金额差异总计**: {summary['total_amount_gap']:.2f} 元\n"

        md += """
## 差异明细

| 患者ID | 医嘱ID | 差异类型 | HIS值 | 计费值 | 医保值 | 描述 |
|--------|--------|----------|-------|--------|--------|------|
"""
        for result in results:
            md += f"| {result.patient_id} | {result.order_id} | {result.diff_type} | {result.his_value or '-'} | {result.billing_value or '-'} | {result.insurance_value or '-'} | {result.description} |\n"

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(md)