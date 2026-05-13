# 医嘱-计费-医保三系统口径对照引擎

将 HIS 医嘱系统、计费系统、医保上传系统看成三个有偏见的叙述者，自动生成三系统口径差异对照表，说明每个系统可能记偏的原因。

## 适用科室

- **信息科**：接口维护、异常排查
- **医保办**：对账审核、申诉材料准备
- **医务处**：质控分析、整改跟进

## 核心功能

- 三系统数据导入（CSV格式，支持GBK/UTF-8编码）
- 主数据映射管理（三向对照表）
- 时间对齐引擎（可配置偏移校正）
- 金额口径对齐引擎（折扣率、分级付费处理）
- 四条差异检测规则
- HTML/CLI 双模式报告输出

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 导入医嘱数据
python main.py import --type orders data/orders_sample.csv

# 导入计费数据
python main.py import --type billings data/billings_sample.csv

# 导入医保数据
python main.py import --type insurance data/insurance_sample.csv

# 设置映射表
python main.py set-mapping data/mapping_sample.csv

# 运行检测
python main.py detect

# 生成HTML报告
python main.py report --format html --output output/report.html

# CLI报告
python main.py report --format cli
```

## 检测规则

| 规则 | 说明 | 可能原因 |
|------|------|---------|
| 规则1 | HIS有医嘱但医保无上传 | 漏上传、审核拒绝、不符合报销范围 |
| 规则2 | 计费金额 > 医保认定金额 | 超出报销范围、分级付费差异、计费错误 |
| 规则3 | 三系统同一项目金额不一致 | 项目映射偏差、金额口径差异 |
| 规则4 | 时间戳差异超过阈值 | 日终结算时间差、补录操作、接口延迟 |

## 项目结构

```
three-system-reconciliation/
├── src/
│   ├── __init__.py
│   ├── data_models.py      # 数据模型
│   ├── importer.py         # 数据导入基类
│   ├── mapper.py           # 主数据映射
│   ├── aligner.py          # 对齐引擎
│   ├── detector.py         # 差异检测器
│   ├── reporter.py         # 报告生成
│   ├── config.py           # 配置管理
│   ├── logger.py           # 日志模块
│   └── exceptions.py       # 异常类
├── data/                   # 示例数据
├── templates/              # HTML模板
├── tests/                  # 单元测试
├── docs/                   # 文档
└── main.py                 # CLI入口
```

## 数据格式

### 医嘱数据 (orders)
- patient_id, order_id, order_type, order_time, dept, item_code, item_name

### 计费数据 (billings)
- patient_id, order_id, billing_time, item_code, amount, quantity

### 医保数据 (insurance)
- patient_id, settlement_id, upload_time, item_code, insured_amount

### 映射表 (mapping)
- his_code, billing_code, insurance_code

## 配置说明

时间偏移量、折扣率、阈值等可在 config.yaml 中配置。

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |