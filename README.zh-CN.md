# API 成本审计与降级路由

[English](README.md) | [中文](README.zh-CN.md)

**模型 API 涨价了？先算清它到底让你多花多少，再看哪些流量能安全降到便宜档。**

![Overview](docs/overview.png)

```mermaid
flowchart LR
  A[用量导出 CSV/JSON] --> C[审计]
  B[你的价格表 旧价 vs 新价] --> C
  C --> D[报告：涨幅% + 降级路由 + 节省%]
```

## 快速开始

```bash
python3 cost_audit.py --usage sample/usage.csv \
  --prices sample/prices.example.json --out-md report.md
# old 257.45 -> new 407.25 USD (+58.2%), routed 285.45 (saves 29.9%)
```

样例价格表是**虚构的示例数据**——真实使用前，先把官方定价页的价格抄进你自己的价格表。

## 路由判定规则

| 情况 | 判定 |
|---|---|
| 分类 / 抽取 / 打标 / 路由 / 短摘要 | 建议降到便宜档 |
| 代码生成 / 推理 / Agent 规划 / 法律 / 医疗 / 金融 | 保持当前模型 |
| 标记了 `quality_sensitive` | 一律保持 |
| 未知任务类型 | 保持（不在安全清单内） |
| 便宜档在新价下其实不便宜 | 保持，并说明原因 |

## 诚实边界

- 价格来自**你的**价格表；本工具不编造任何厂商价格，也无法知道你的表是否过期，决策前请复核。
- 降级建议只是成本结论，不是质量保证。上生产前先用真实流量影子测试便宜档。
- 缓存 token 的节省假设路由后缓存命中率不变，切换后请重新测量。

纯 Python 3 标准库，本地运行，不上传任何数据。
测试：`python3 -m unittest discover -s tests`（8 个测试）。
