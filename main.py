"""医嘱-计费-医保三系统口径对照引擎 - CLI工具主入口"""
import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

import argparse
from rich.console import Console
from rich.table import Table

from src.data_models import OrderRecord, BillingRecord, InsuranceRecord
from src.importer import OrderImporter, BillingImporter, InsuranceImporter
from src.mapper import Mapper
from src.aligner import TimeAligner
from src.detector import Detector
from src.reporter import Reporter

console = Console()


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='医嘱-计费-医保三系统口径对照引擎',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py import --type orders data/orders_sample.csv
  python main.py import --type billings data/billings_sample.csv
  python main.py import --type insurance data/insurance_sample.csv
  python main.py set-mapping data/mapping_sample.csv
  python main.py detect
  python main.py report --format cli
  python main.py report --format html --output output/report.html
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # import 子命令
    import_parser = subparsers.add_parser('import', help='导入数据')
    import_parser.add_argument('--type', required=True, choices=['orders', 'billings', 'insurance'],
                               help='数据类型')
    import_parser.add_argument('file', help='CSV文件路径')

    # set-mapping 子命令
    mapping_parser = subparsers.add_parser('set-mapping', help='设置映射表')
    mapping_parser.add_argument('file', help='映射表CSV文件路径')

    # detect 子命令
    detect_parser = subparsers.add_parser('detect', help='运行差异检测')

    # report 子命令
    report_parser = subparsers.add_parser('report', help='生成报告')
    report_parser.add_argument('--format', choices=['cli', 'html', 'csv', 'json', 'markdown'],
                              default='cli', help='报告格式')
    report_parser.add_argument('--output', help='输出文件路径')

    return parser.parse_args()


def cmd_import_data(args, data_store):
    """导入数据子命令"""
    console.print(f"[cyan]正在导入 {args.type} 数据 from {args.file}...[/cyan]")

    if not os.path.exists(args.file):
        console.print(f"[red]错误：文件不存在: {args.file}[/red]")
        return False

    try:
        if args.type == 'orders':
            importer = OrderImporter(args.file)
            records = importer.import_data()
            data_store['orders'] = records
            console.print(f"[green]成功导入 {len(records)} 条医嘱记录[/green]")
            if importer.get_warnings():
                console.print("[yellow]警告：[/yellow]")
                for w in importer.get_warnings()[:5]:
                    console.print(f"  - {w}")

        elif args.type == 'billings':
            importer = BillingImporter(args.file)
            records = importer.import_data()
            data_store['billings'] = records
            console.print(f"[green]成功导入 {len(records)} 条计费记录[/green]")
            if importer.get_warnings():
                console.print("[yellow]警告：[/yellow]")
                for w in importer.get_warnings()[:5]:
                    console.print(f"  - {w}")

        elif args.type == 'insurance':
            importer = InsuranceImporter(args.file)
            records = importer.import_data()
            data_store['insurance'] = records
            console.print(f"[green]成功导入 {len(records)} 条医保记录[/green]")
            if importer.get_warnings():
                console.print("[yellow]警告：[/yellow]")
                for w in importer.get_warnings()[:5]:
                    console.print(f"  - {w}")

        return True

    except Exception as e:
        console.print(f"[red]导入失败: {str(e)}[/red]")
        return False


def cmd_set_mapping(args, mapper):
    """设置映射表子命令"""
    console.print(f"[cyan]正在加载映射表 from {args.file}...[/cyan]")

    if not os.path.exists(args.file):
        console.print(f"[red]错误：文件不存在: {args.file}[/red]")
        return False

    try:
        count = mapper.load_from_csv(args.file)
        console.print(f"[green]成功加载 {count} 条映射记录[/green]")
        return True
    except Exception as e:
        console.print(f"[red]加载失败: {str(e)}[/red]")
        return False


def cmd_detect(args, data_store, mapper, time_aligner):
    """运行检测子命令"""
    console.print("[cyan]正在运行差异检测...[/cyan]")

    orders = data_store.get('orders', [])
    billings = data_store.get('billings', [])
    insurance = data_store.get('insurance', [])

    if not orders:
        console.print("[red]错误：请先导入医嘱数据 (orders)[/red]")
        return None
    if not billings:
        console.print("[red]错误：请先导入计费数据 (billings)[/red]")
        return None
    if not insurance:
        console.print("[red]错误：请先导入医保数据 (insurance)[/red]")
        return None

    try:
        detector = Detector(mapper, time_aligner)
        results = detector.detect(orders, billings, insurance)

        console.print(f"[green]检测完成，发现 {len(results)} 条差异[/green]")

        # 打印摘要
        summary = detector.get_summary()
        table = Table(title="差异类型统计")
        table.add_column("差异类型", style="cyan")
        table.add_column("数量", style="magenta")

        for diff_type, count in summary.get('by_type', {}).items():
            table.add_row(diff_type, str(count))
        table.add_row("总计", str(summary.get('total', 0)), style="bold green")

        console.print(table)

        return results

    except Exception as e:
        console.print(f"[red]检测失败: {str(e)}[/red]")
        return None


def cmd_report(args, results, data_store):
    """生成报告子命令"""
    if not results:
        console.print("[yellow]没有检测结果，请先运行 detect 命令[/yellow]")
        return

    reporter = Reporter()

    if args.format == 'cli':
        reporter.print_summary(results, console)
        reporter.print_diff_table(results, console)
        reporter.print_recommendations(results, console)

    elif args.format == 'html':
        output_path = args.output or 'output/report.html'
        reporter.generate_html_report(results, output_path)
        console.print(f"[green]HTML报告已生成: {output_path}[/green]")

    elif args.format == 'csv':
        if not args.output:
            console.print("[red]错误：请指定输出文件路径 (--output)[/red]")
            return
        reporter.export_csv(results, args.output)
        console.print(f"[green]CSV报告已导出: {args.output}[/green]")

    elif args.format == 'json':
        if not args.output:
            console.print("[red]错误：请指定输出文件路径 (--output)[/red]")
            return
        reporter.export_json(results, args.output)
        console.print(f"[green]JSON报告已导出: {args.output}[/green]")

    elif args.format == 'markdown':
        if not args.output:
            console.print("[red]错误：请指定输出文件路径 (--output)[/red]")
            return
        reporter.export_summary_markdown(results, args.output)
        console.print(f"[green]Markdown报告已导出: {args.output}[/green]")


def main():
    """主入口函数"""
    args = parse_args()

    # 数据存储
    data_store = {
        'orders': [],
        'billings': [],
        'insurance': []
    }

    # 映射器
    mapper = Mapper()

    # 时间对齐引擎
    time_aligner = TimeAligner()

    # 检测结果
    results = None

    if args.command == 'import':
        success = cmd_import_data(args, data_store)
        sys.exit(0 if success else 1)

    elif args.command == 'set-mapping':
        success = cmd_set_mapping(args, mapper)
        sys.exit(0 if success else 1)

    elif args.command == 'detect':
        results = cmd_detect(args, data_store, mapper, time_aligner)
        # 保存结果供后续 report 使用
        if results is not None:
            data_store['results'] = results
        sys.exit(0 if results is not None else 1)

    elif args.command == 'report':
        results = data_store.get('results', [])
        cmd_report(args, results, data_store)

    else:
        # 无命令时显示帮助
        console.print("[yellow]请指定命令。查看 --help 获取帮助。[/yellow]")
        sys.exit(1)


if __name__ == '__main__':
    main()