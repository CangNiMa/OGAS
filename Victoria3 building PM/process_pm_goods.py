#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
维多利亚3建筑生产方式物资表格后处理脚本

对 main.py 生成的 victoria3_building_pm_goods.csv 的 type 列做规则化处理，
用于自动清理原版里无用的 PMG：

- production_method_groups 含 "exploitation" → 删除该行
- type == "ownership"                    → 删除该行
- type == "base"                         → 改为 upgrade
- type == "refining"                     → 改为 balance
- 其它 type                              → 原样保留

其它 mod 作者可酌情使用。

用法：
    python process_pm_goods.py                      # 使用默认输入/输出
    python process_pm_goods.py 输入.csv 输出.csv     # 指定输入/输出
"""

import csv
import os
import sys

DEFAULT_INPUT = "victoria3_building_pm_goods.csv"
DEFAULT_OUTPUT = "victoria3_building_pm_goods_processed.csv"


def process(input_file, output_file):
    if not os.path.isfile(input_file):
        print(f"错误：找不到输入文件 {input_file}，请先运行 main.py 生成 CSV")
        return False

    kept = []
    dropped_exploitation = 0
    dropped_ownership = 0
    changed_base = 0
    changed_refining = 0

    with open(input_file, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        for row in reader:
            pmg = (row.get('production_method_groups') or '').strip().lower()
            pmg_type = (row.get('type') or '').strip()

            # 含 exploitation 的 PMG 直接删除
            if 'exploitation' in pmg:
                dropped_exploitation += 1
                continue

            # ownership 直接删除
            if pmg_type == 'ownership':
                dropped_ownership += 1
                continue

            # base -> upgrade
            if pmg_type == 'base':
                row['type'] = 'upgrade'
                changed_base += 1
            # refining -> balance
            elif pmg_type == 'refining':
                row['type'] = 'balance'
                changed_refining += 1

            kept.append(row)

    with open(output_file, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(kept)

    print(f"后处理完成：保留 {len(kept)} 行")
    print(f"  - 删除 exploitation 相关行：{dropped_exploitation}")
    print(f"  - 删除 ownership 相关行：{dropped_ownership}")
    print(f"  - base -> upgrade：{changed_base}")
    print(f"  - refining -> balance：{changed_refining}")
    print(f"输出文件：{output_file}")
    return True


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT
    output_file = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUTPUT
    process(input_file, output_file)
