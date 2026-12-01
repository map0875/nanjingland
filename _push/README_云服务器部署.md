# 南京土拍抓取 - 云服务器部署说明

## 环境要求
- Python 3.9+（推荐 3.11/3.12）
- 能访问 https://www.landnj.cn（国内云服务器均可）

## 安装依赖
```bash
pip install requests
```

## 一键运行
```bash
python fetch_all.py
```

## 输出文件（运行后生成在同目录）
| 文件 | 内容 |
|---|---|
| `list_raw.csv` | 全部成交列表（含高淳/溧水/六合） |
| `all_kept.csv` | 剔除三区后的全部用地 |
| `residential_main.csv` | **涉宅主表（最终交付）** |

## 字段说明（residential_main.csv）
id / landno(地块编号) / town(行政区) / nature(用地性质) / far(容积率) /
real_area(出让面积㎡) / start_price(起拍价万元) / total(成交价万元) /
floor_price(楼面价元/㎡,自动算) / deal_time(成交时间) / winner(竞得人) /
bulletin(公告号) / position(四至) / area / name / date / residential

## 运行时长
- 列表翻页 106 页 × 3s ≈ 6 分钟
- 详情页约 800 条 × 1.5s ≈ 20 分钟
- 总计约 25~30 分钟，中途断点续传（已落盘 csv 不丢）

## 注意
- 若仍遇 403：脚本会指数冷却重试（20/40/60...s），通常几十分钟后放行
- 如长期 403：换一台云服务器 IP 重跑即可
- 数据为公开土地成交信息，仅用于内部拿地研判
