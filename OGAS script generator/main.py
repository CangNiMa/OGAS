#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Victoria 3 PM Goods to Script Values Converter
将带有生产方式和物资数据的表格转化为游戏内的script_values
"""

import csv
import os
import re

# 缓存pm_goods.csv数据，避免重复读取
_pm_goods_cache = None

def read_pm_goods_csv():
    global _pm_goods_cache
    
    # 如果已经缓存过数据，直接返回缓存
    if _pm_goods_cache is not None:
        return _pm_goods_cache
    
    input_file = 'pm_goods.csv'
    
    try:
        # 读取CSV文件
        with open(input_file, 'r', encoding='utf-8') as csvfile:
            reader = csv.reader(csvfile)
            rows = list(reader)
        
        # 检查文件是否为空
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return []
        
        # 缓存数据并返回
        _pm_goods_cache = rows
        return rows
        
    except FileNotFoundError:
        print(f"错误：找不到输入文件 {input_file}")
        return []
    except Exception as e:
        print(f"读取pm_goods.csv时发生错误：{e}")
        return []

def read_goods_from_file():
    """从goods/00_goods.txt文件中读取物资名称列表"""
    goods_file = 'goods/00_goods.txt'
    goods_list = []
    
    try:
        with open(goods_file, 'r', encoding='utf-8') as file:
            content = file.read()
            
        # 使用正则表达式匹配物资定义：物资名称 = {
        pattern = r'^(\w+)\s*=\s*\{'
        matches = re.findall(pattern, content, re.MULTILINE)
        
        # 过滤掉注释和空行，只保留有效的物资名称
        for match in matches:
            if match and not match.startswith('#'):
                goods_list.append(match)
        
        print(f"从 {goods_file} 中读取了 {len(goods_list)} 个物资")
        return goods_list
        
    except FileNotFoundError:
        print(f"错误：找不到物资文件 {goods_file}")
        return []
    except Exception as e:
        print(f"读取物资文件时发生错误：{e}")
        return []

def convert_pm_goods_to_script_values():
    """将pm_goods.csv转换为script_values格式"""
    
    # 输出文件路径
    output_file = 'script_values/AUTO_database_pm_goods.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # 从文件读取物资列对应的英文名称
    goods_columns = read_goods_from_file()
    
    # 如果读取失败，使用空列表
    if not goods_columns:
        print("警告：无法读取物资列表，使用空列表")
        goods_columns = []
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        # 检查文件是否为空
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 构建数据结构：每个生产方式组对应的物资和生产方式
        production_group_data = {}
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            if len(row) < 3:
                continue
            
            building_type = row[0].strip()  # 建筑类型（第1列）
            pmg_name = row[1].strip()  # 生产方式组名称（第2列）
            pm_name = row[2].strip()  # 生产方式名称（第3列）
            
            # 初始化生产方式组数据
            if pmg_name not in production_group_data:
                production_group_data[pmg_name] = {
                    'building_type': building_type,
                    'production_methods': [],
                    'goods_data': {}
                }
            
            # 添加生产方式
            if pm_name not in production_group_data[pmg_name]['production_methods']:
                production_group_data[pmg_name]['production_methods'].append(pm_name)
            
            # 处理每个物资列
            for i, goods_name in enumerate(goods_columns):
                if i + 5 < len(row):  # 确保列索引有效（物资数据从第6列开始）
                    goods_value = row[i + 5].strip()  # 物资数值（列索引从5开始）
                    
                    # 记录物资数据（包括空值）
                    if goods_name not in production_group_data[pmg_name]['goods_data']:
                        production_group_data[pmg_name]['goods_data'][goods_name] = {}
                    
                    # 存储生产方式对应的物资数值（如果为空则存储为0）
                    if goods_value and goods_value != '':
                        production_group_data[pmg_name]['goods_data'][goods_name][pm_name] = goods_value
                    else:
                        production_group_data[pmg_name]['goods_data'][goods_name][pm_name] = '0'
        
        # 生成输出文件
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 为每个生产方式组中的每个物资生成完整条目
            for pmg_name, pmg_data in production_group_data.items():
                production_methods = pmg_data['production_methods']
                goods_data = pmg_data['goods_data']
                
                # 收集该PMG实际使用的物资列表（有非零值的物资）
                used_goods = [goods for goods, pm_values in goods_data.items() 
                            if any(v != '0' for v in pm_values.values())]
                
                # 为每个实际使用的物资生成所有生产方式的条目
                for goods_name in used_goods:
                    pm_values = goods_data[goods_name]
                    for pm_name in production_methods:
                        # 获取物资数值，如果没有则使用0
                        goods_value = pm_values.get(pm_name, '0')
                        
                        # 生成条目：pm名_物资名=物资数
                        entry = f"{pm_name}_{goods_name}={goods_value}\n"
                        outfile.write(entry)
        
        print(f"转换完成！输出文件：{output_file}")
        print(f"共处理了 {len(production_group_data)} 个生产方式组")
        
    except Exception as e:
        print(f"转换过程中发生错误：{e}")

# 缓存pm_goods.csv里实际用到的物资，避免重复计算
_used_goods_cache = None

def is_automation_row(row):
    """判断CSV行是否属于 automation 类型（第4列 type）

    automation 是劳动力驱动、与利润/容差无关的一条独立线，
    不参与利润预测/平衡/升级/容差按钮。
    """
    return len(row) > 3 and row[3].strip() == 'automation'

# 建造屏蔽：这些建筑不进"建造顾问"（权重按钮/构造成本/建造JE/建造本地化）
BLOCK_CONSTRUCTION_BUILDINGS = {
    'building_urban_center',            # 不可建造
    'building_power_plant',             # 走电力效用模式
    'building_government_administration',  # 走税收模式（暂缓）
    'building_railway',                 # 走基建模式
    'building_construction_sector',     # 走建造部门模式
}

# utility 建筑：不走标准利润型 PM 切换（balance/upgrade/automation/容差），改走效用模式
UTILITY_BUILDINGS = {
    'building_power_plant',
    'building_construction_sector',
    'building_government_administration',
}

def is_standard_pm_row(row):
    """该行是否走标准利润型 PM 切换（balance/upgrade/automation/容差）

    铁路例外：pmg_passenger_trains 是纯经济行为，保留在 balance；base PMG 走基建模式。
    """
    if len(row) < 2:
        return True
    building = row[0].strip()
    pmg = row[1].strip()
    if building == 'building_railway':
        return pmg == 'pmg_passenger_trains'
    return building not in UTILITY_BUILDINGS

def needs_profit_prediction(row):
    """该行是否需要利润预测链（goods_origin / profit_prediction / 物资价格预测）"""
    if is_automation_row(row):
        return False
    building = row[0].strip()
    if building == 'building_construction_sector':
        return True  # 建造部门保留利润预测（unit_profit 用）
    return is_standard_pm_row(row)

def collect_used_goods():
    """按 goods/00_goods.txt 的顺序返回 pm_goods.csv 里真正用到的物资

    CSV 从第6列开始是各物资的数值；某个物资在表里所有行都是空或0，说明没有任何生产方式
    用到它。这类物资不需要生成价格预测等派生数据，否则它们引用的
    state_xxx_production_prediction / market_xxx_consumption_prediction 这类事件目标
    永远不会有赋值，游戏会报 "Event target ... is used but is never set"。
    """
    global _used_goods_cache

    if _used_goods_cache is not None:
        return _used_goods_cache

    rows = read_pm_goods_csv()
    goods_columns = read_goods_from_file()

    if len(rows) < 2 or not goods_columns:
        return []

    used_goods = []

    for index, goods_name in enumerate(goods_columns):
        column = index + 5  # 物资数据从第6列开始

        for row in rows[1:]:
            if not needs_profit_prediction(row):
                continue

            if column >= len(row):
                continue

            goods_value = row[column].strip()
            if goods_value and goods_value != '0' and goods_value != '0.0':
                used_goods.append(goods_name)
                break

    _used_goods_cache = used_goods

    print(f"pm_goods.csv 中实际用到的物资：{len(used_goods)} / {len(goods_columns)} 个")

    skipped_goods = [goods_name for goods_name in goods_columns if goods_name not in used_goods]
    if skipped_goods:
        print(f"以下 {len(skipped_goods)} 个物资没有被任何生产方式用到，不生成派生数据：{', '.join(skipped_goods)}")

    return used_goods

def generate_base_goods_price_script():
    """生成基础物资价格脚本（只输出pm_goods.csv里真正用到的物资）"""
    
    goods_file = 'goods/00_goods.txt'
    output_file = 'script_values/AUTO_database_base_goods_price.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    try:
        with open(goods_file, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # 使用正则表达式匹配物资定义和价格信息
        # 匹配模式：物资名称 = { ... cost = 价格 ... }
        pattern = r'^(\w+)\s*=\s*\{[^}]*?cost\s*=\s*(\d+)'
        matches = re.findall(pattern, content, re.MULTILINE | re.DOTALL)
        
        # 只保留pm_goods.csv里真正用到的物资
        used_goods = collect_used_goods()
        written = 0
        
        # 生成输出文件
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            for goods_name, cost_value in matches:
                # 只输出表里真正用到的物资
                if goods_name not in used_goods:
                    continue
                
                # 生成条目：物资名称_base_price = 价格
                entry = f"{goods_name}_base_price = {cost_value}\n"
                outfile.write(entry)
                written += 1
        
        print(f"基础物资价格脚本生成完成！输出文件：{output_file}")
        print(f"共处理了 {written} 个物资的价格信息（跳过 {len(matches) - written} 个表里没用到的物资）")
        
    except FileNotFoundError:
        print(f"错误：找不到物资文件 {goods_file}")
    except Exception as e:
        print(f"生成基础物资价格脚本时发生错误：{e}")

def generate_price_prediction_script():
    """生成物资价格预测计算器脚本"""
    
    output_file = 'script_values/AUTO_price_prediction.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # 只给 pm_goods.csv 里真正用到的物资生成价格预测：
    # 表里没用到的物资，它引用的 state/market 预测值永远不会有赋值，游戏会报
    # "Event target ... is used but is never set"
    goods_columns = collect_used_goods()
    
    if not goods_columns:
        print("警告：pm_goods.csv 中没有用到的物资，跳过生成价格预测计算器")
        return
    
    try:
        # 生成输出文件
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            for goods_name in goods_columns:
                # 为每个物资生成价格预测计算器
                prediction_script = f"""{goods_name}_price_prediction = {{
    if = {{
        limit = {{
            scope:state_{goods_name}_production_prediction < scope:state_{goods_name}_consumption_prediction
        }}
        value = scope:state_{goods_name}_production_prediction
        subtract = scope:state_{goods_name}_consumption_prediction
        divide = {{
            value = scope:state_{goods_name}_production_prediction
            min = 0.1
        }}
        multiply = -0.75
        max = 0.75
        add = 1
    }}
    else_if = {{
        limit = {{
            scope:state_{goods_name}_production_prediction > scope:state_{goods_name}_consumption_prediction
        }}
        value = scope:state_{goods_name}_production_prediction
        subtract = scope:state_{goods_name}_consumption_prediction
        divide = {{
            value = scope:state_{goods_name}_consumption_prediction
            min = 0.1
        }}
        multiply = -0.75
        min = -0.75
        add = 1
    }}
    else = {{
        value = 1
    }}
    multiply = {{
        value = 1
        subtract = {{
            value = state.modifier:state_market_access_price_impact
            multiply = state.market_access
        }}
        multiply = {goods_name}_base_price
    }}
    add = {{
        value = state.modifier:state_market_access_price_impact
        multiply = state.market_access
        multiply = {goods_name}_base_price
        multiply = {{
            value = {{
                if = {{
                    limit = {{
                        scope:market_{goods_name}_production_prediction < scope:market_{goods_name}_consumption_prediction
                    }}
                    value = scope:market_{goods_name}_production_prediction
                    subtract = scope:market_{goods_name}_consumption_prediction
                    divide = {{
                        value = scope:market_{goods_name}_production_prediction
                        min = 0.1
                    }}
                    multiply = -0.75
                    max = 0.75
                    add = 1
                }}
                else_if = {{
                    limit = {{
                        scope:market_{goods_name}_production_prediction > scope:market_{goods_name}_consumption_prediction
                    }}
                    value = scope:market_{goods_name}_production_prediction
                    subtract = scope:market_{goods_name}_consumption_prediction
                    divide = {{
                        value = scope:market_{goods_name}_consumption_prediction
                        min = 0.1
                    }}
                    multiply = -0.75
                    min = -0.75
                    add = 1
                }}
                else = {{
                    value = 1
                }}
            }}
        }}
    }}
}}

"""
                outfile.write(prediction_script)
        
        print(f"物资价格预测计算器生成完成！输出文件：{output_file}")
        print(f"共为 {len(goods_columns)} 个物资生成了价格预测计算器（只含pm_goods.csv里用到的物资）")
        
    except Exception as e:
        print(f"生成物资价格预测计算器时发生错误：{e}")

def generate_goods_origin_script():
    """生成物资原始情况计算器脚本"""
    
    output_file = 'script_values/AUTO_goods_origin.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # 从文件读取物资列对应的英文名称
    goods_columns = read_goods_from_file()
    
    # 如果读取失败，使用空列表
    if not goods_columns:
        print("警告：无法读取物资列表，使用空列表")
        goods_columns = []
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 构建数据结构：每个生产方式组对应的物资和生产方式
        production_group_data = {}
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            if len(row) < 3:
                continue
            if not needs_profit_prediction(row):
                continue
            
            building_type = row[0].strip()  # 建筑类型（第1列）
            pmg_name = row[1].strip()  # 生产方式组名称（第2列）
            pm_name = row[2].strip()  # 生产方式名称（第3列）
            
            # 初始化生产方式组数据
            if pmg_name not in production_group_data:
                production_group_data[pmg_name] = {
                    'building_type': building_type,
                    'production_methods': [],
                    'goods_data': {}
                }
            
            # 添加生产方式
            if pm_name not in production_group_data[pmg_name]['production_methods']:
                production_group_data[pmg_name]['production_methods'].append(pm_name)
            
            # 处理每个物资列
            for i, goods_name in enumerate(goods_columns):
                if i + 5 < len(row):  # 确保列索引有效（物资数据从第6列开始）
                    goods_value = row[i + 5].strip()  # 物资数值（列索引从5开始）
                    
                    # 只处理有实际数值的条目（非空且非零）
                    if goods_value and goods_value != '0' and goods_value != '0.0':
                        if goods_name not in production_group_data[pmg_name]['goods_data']:
                            production_group_data[pmg_name]['goods_data'][goods_name] = []
                        production_group_data[pmg_name]['goods_data'][goods_name].append((pm_name, goods_value))
        
        # 生成输出文件
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            for pmg_name, pmg_data in production_group_data.items():
                building_type = pmg_data['building_type']
                production_methods = pmg_data['production_methods']
                goods_data = pmg_data['goods_data']
                
                # 为每个物资生成计算器
                for goods_name, pm_list in goods_data.items():
                    # 生成 pmg_生产组名_物资名_current 计算器
                    current_script = f"""{pmg_name}_{goods_name}_current = {{
    if = {{
        limit = {{
            has_active_production_method = {production_methods[0]}
        }}
        value = {production_methods[0]}_{goods_name}
    }}
"""
                    
                    # 添加其他生产方式的 else_if 块
                    for i in range(1, len(production_methods)):
                        current_script += f"""    else_if = {{
        limit = {{
            has_active_production_method = {production_methods[i]}
        }}
        value = {production_methods[i]}_{goods_name}
    }}
"""
                    
                    # 添加 else 块和结尾
                    current_script += f"""    else = {{
        value = 0.0
    }}
    multiply = building_work_efficiency
}}

"""
                    
                    # 生成其他4个计算器
                    origin_scripts = f"""state_{goods_name}_production_if_no_{pmg_name} = {{
\tvalue = state.sg:{goods_name}.state_goods_production
    if = {{
        limit = {{
            {pmg_name}_{goods_name}_current > 0.0
        }}
\tsubtract = {pmg_name}_{goods_name}_current
    }}
}}

state_{goods_name}_consumption_if_no_{pmg_name} = {{
\tvalue = state.sg:{goods_name}.state_goods_consumption
    if = {{
        limit = {{
            {pmg_name}_{goods_name}_current < 0.0
        }}
\tadd = {pmg_name}_{goods_name}_current
    }}
}}

market_{goods_name}_production_if_no_{pmg_name} = {{
\tvalue = market.mg:{goods_name}.market_goods_sell_orders
    if = {{
        limit = {{
            {pmg_name}_{goods_name}_current > 0.0
        }}
\tsubtract = {pmg_name}_{goods_name}_current
        multiply = state.market_access
    }}
}}

market_{goods_name}_consumption_if_no_{pmg_name} = {{
\tvalue = market.mg:{goods_name}.market_goods_buy_orders
    if = {{
        limit = {{
            {pmg_name}_{goods_name}_current < 0.0
        }}
\tadd = {pmg_name}_{goods_name}_current
        multiply = state.market_access
    }}
}}

"""
                    
                    # 写入文件
                    outfile.write(current_script)
                    outfile.write(origin_scripts)
        
        print(f"物资原始情况计算器生成完成！输出文件：{output_file}")
        print(f"共处理了 {len(production_group_data)} 个生产方式组")
        
    except Exception as e:
        print(f"生成物资原始情况计算器时发生错误：{e}")

def generate_building_profit_prediction_script():
    """生成建筑利润预测计算器脚本"""
    
    output_file = 'script_values/AUTO_building_profit_prediction.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # 从文件读取物资列对应的英文名称
    goods_columns = read_goods_from_file()
    
    # 如果读取失败，使用空列表
    if not goods_columns:
        print("警告：无法读取物资列表，使用空列表")
        goods_columns = []
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 构建数据结构：每个生产方式对应的物资数据，使用pmg_name和pm_name的组合作为键
        production_method_data = {}
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            if len(row) < 3:
                continue
            if not needs_profit_prediction(row):
                continue
            
            building_type = row[0].strip()  # 建筑类型（第1列）
            pmg_name = row[1].strip()  # 生产方式组名称（第2列）
            pm_name = row[2].strip()  # 生产方式名称（第3列）
            
            # 使用pmg_name和pm_name的组合作为唯一键
            key = f"{pmg_name}_{pm_name}"
            
            # 初始化生产方式数据
            if key not in production_method_data:
                production_method_data[key] = {
                    'building_type': building_type,
                    'pmg_name': pmg_name,
                    'pm_name': pm_name,
                    'goods_data': {}
                }
            
            # 处理每个物资列
            for i, goods_name in enumerate(goods_columns):
                if i + 5 < len(row):  # 确保列索引有效（物资数据从第6列开始）
                    goods_value = row[i + 5].strip()  # 物资数值（列索引从5开始）
                    
                    # 只记录有实际数值的条目（非空且非零）
                    if goods_value and goods_value != '0' and goods_value != '0.0':
                        production_method_data[key]['goods_data'][goods_name] = goods_value
        
        # 生成输出文件
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 为每个生产方式生成利润预测计算器
            for key, pm_data in production_method_data.items():
                building_type = pm_data['building_type']
                pmg_name = pm_data['pmg_name']
                pm_name = pm_data['pm_name']
                goods_data = pm_data['goods_data']

                # 该生产方式所属PMG的容差变量（每个PMG独立）
                tolerance_variable = pm_tolerance_variable_name(building_type, pmg_name)
                
                # 生成计算器开头
                profit_script = f"""{pmg_name}_{pm_name}_profit_prediction = {{
    value = 0
"""
                
                # 为每个物资生成 add 块
                for goods_name, goods_value in goods_data.items():
                    # 根据物资数值的正负生成不同的逻辑
                    if float(goods_value) > 0:  # 生产物资
                        profit_script += f"""    add = {{
        value = {pm_name}_{goods_name}
        multiply = building_work_efficiency
        save_temporary_value_as = {pm_name}_{goods_name}_prediction
        value = state_{goods_name}_production_if_no_{pmg_name}
        add = scope:{pm_name}_{goods_name}_prediction
        save_temporary_value_as = state_{goods_name}_production_prediction
        value = state_{goods_name}_consumption_if_no_{pmg_name}
        save_temporary_value_as = state_{goods_name}_consumption_prediction
        value = market_{goods_name}_production_if_no_{pmg_name}
        add = scope:{pm_name}_{goods_name}_prediction
        save_temporary_value_as = market_{goods_name}_production_prediction
        value = market_{goods_name}_consumption_if_no_{pmg_name}
        save_temporary_value_as = market_{goods_name}_consumption_prediction
        value = {goods_name}_price_prediction
        multiply = scope:{pm_name}_{goods_name}_prediction
    }}
"""
                    else:  # 消费物资（负值）
                        profit_script += f"""    add = {{
        value = {pm_name}_{goods_name}
        multiply = building_work_efficiency
        save_temporary_value_as = {pm_name}_{goods_name}_prediction
        value = state_{goods_name}_production_if_no_{pmg_name}
        save_temporary_value_as = state_{goods_name}_production_prediction
        value = state_{goods_name}_consumption_if_no_{pmg_name}
        subtract = scope:{pm_name}_{goods_name}_prediction
        save_temporary_value_as = state_{goods_name}_consumption_prediction
        value = market_{goods_name}_production_if_no_{pmg_name}
        save_temporary_value_as = market_{goods_name}_production_prediction
        value = market_{goods_name}_consumption_if_no_{pmg_name}
        subtract = scope:{pm_name}_{goods_name}_prediction
        save_temporary_value_as = market_{goods_name}_consumption_prediction
        value = {goods_name}_price_prediction
        multiply = scope:{pm_name}_{goods_name}_prediction
    }}
"""
                
                # 添加结尾
                profit_script += f"""    divide = level
}}

"""

                # 容差加权变体：建造部门不走标准 PM 切换，不生成（否则会引用未初始化的容差变量）
                if building_type != 'building_construction_sector':
                    profit_script += f"""{pmg_name}_{pm_name}_profit_prediction_weighted = {{
    value = {pmg_name}_{pm_name}_profit_prediction
    multiply = owner.var:{tolerance_variable}
}}

"""
                
                # 写入文件
                outfile.write(profit_script)
        
        print(f"建筑利润预测计算器生成完成！输出文件：{output_file}")
        print(f"共为 {len(production_method_data)} 个生产方式生成了利润预测计算器")
        
    except Exception as e:
        print(f"生成建筑利润预测计算器时发生错误：{e}")

def generate_pm_balance_script():
    """生成PM排序计算器脚本"""
    
    balance_output_file = 'scripted_effects/AUTO_PM_balance.txt'
    upgrade_output_file = 'scripted_effects/AUTO_PM_upgrade.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(balance_output_file), exist_ok=True)
    os.makedirs(os.path.dirname(upgrade_output_file), exist_ok=True)
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 构建数据结构：按type分类的生产方式组数据
        balance_data = {}  # type为balance的数据
        upgrade_data = {}  # type为upgrade的数据
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            # 检查行长度是否足够（至少需要4列，包括type列）
            if len(row) < 4:
                continue
            if not is_standard_pm_row(row):
                continue
            
            type_value = row[3].strip()  # type列（第4列）
            building_type = row[0].strip()  # 建筑类型（第1列）
            pmg_name = row[1].strip()  # 生产方式组名称（第2列）
            pm_name = row[2].strip()  # 生产方式名称（第3列）
            
            # 根据type值分类处理
            if type_value == "balance":
                if pmg_name not in balance_data:
                    balance_data[pmg_name] = {
                        'building_type': building_type,
                        'production_methods': []
                    }
                if pm_name not in balance_data[pmg_name]['production_methods']:
                    balance_data[pmg_name]['production_methods'].append(pm_name)
            
            elif type_value == "upgrade":
                if pmg_name not in upgrade_data:
                    upgrade_data[pmg_name] = {
                        'building_type': building_type,
                        'production_methods': []
                    }
                if pm_name not in upgrade_data[pmg_name]['production_methods']:
                    upgrade_data[pmg_name]['production_methods'].append(pm_name)
        
        # 生成balance类型输出文件
        if balance_data:
            with open(balance_output_file, 'w', encoding='utf-8-sig') as outfile:
                # 添加文件开头
                outfile.write("PM_balance = {\n")
                
                # 为每个生产方式组生成排序计算器
                for pmg_name, pmg_data in balance_data.items():
                    building_type = pmg_data['building_type']
                    production_methods = pmg_data['production_methods']
                    
                    # 为每个生产方式生成 ordered_scope_state 块
                    for pm_name in production_methods:
                        # 该生产方式组对应的容差变量，为0时禁止该PMG的自动切换
                        tolerance_variable = pm_tolerance_variable_name(building_type, pmg_name)

                        # 生成 ordered_scope_state 块开头
                        balance_script = f"""    ordered_scope_state = {{
        limit = {{
            owner.var:{tolerance_variable} != 0
            has_active_building = {building_type}
            b:{building_type}.occupancy > 0.01
            can_activate_production_method = {{
                building_type = {building_type}
                production_method = {pm_name}
            }}
"""
                        
                        # 为每个非当前生产方式生成 trigger_if 块
                        for other_pm in production_methods:
                            if other_pm != pm_name:
                                balance_script += f"""            trigger_if = {{
                limit = {{
                    or = {{
                        can_activate_production_method = {{
                            building_type = {building_type}
                            production_method = {other_pm}
                        }}
                        is_production_method_active = {{
                            building_type = {building_type}
                            production_method = {other_pm}
                        }}
                    }}
                }}
                b:{building_type}.{pmg_name}_{pm_name}_profit_prediction > b:{building_type}.{pmg_name}_{other_pm}_profit_prediction_weighted
            }}
"""
                        
                        # 生成 ordered_scope_state 块结尾
                        balance_script += f"""        }}
        order_by = b:{building_type}.{pmg_name}_{pm_name}_profit_prediction
        max = owner.var:cnm_pm_manage_amount
        check_range_bounds = no
        activate_production_method = {{
            building_type = {building_type}
            production_method = {pm_name}
        }}
    }}
"""
                        
                        # 写入文件
                        outfile.write(balance_script)
                
                # 添加文件结尾
                outfile.write("}\n")
            
            print(f"PM平衡计算器生成完成！输出文件：{balance_output_file}")
            print(f"共为 {len(balance_data)} 个生产方式组生成了平衡计算器")
        else:
            print("未找到type为balance的数据，跳过生成平衡计算器")
        
        # 生成upgrade类型输出文件
        if upgrade_data:
            with open(upgrade_output_file, 'w', encoding='utf-8-sig') as outfile:
                # 添加文件开头
                outfile.write("PM_upgrade = {\n")
                
                # 为每个生产方式组生成升级计算器
                for pmg_name, pmg_data in upgrade_data.items():
                    building_type = pmg_data['building_type']
                    production_methods = pmg_data['production_methods']
                    
                    # 按生产方式在列表中的顺序推断层级关系（假设按顺序就是层级关系）
                    for i in range(len(production_methods) - 1):
                        current_pm = production_methods[i]
                        next_pm = production_methods[i + 1]

                        # 该生产方式组对应的容差变量，为0时禁止该PMG的自动切换
                        tolerance_variable = pm_tolerance_variable_name(building_type, pmg_name)

                        # 生成升级块（从当前生产方式升级到下一级生产方式）
                        upgrade_script = f"""    ordered_scope_state = {{
        limit = {{
            owner.var:{tolerance_variable} != 0
            has_active_building = {building_type}
            b:{building_type}.occupancy > 0.01
            is_production_method_active = {{
                building_type = {building_type}
                production_method = {current_pm}
            }}
            can_activate_production_method = {{
                building_type = {building_type}
                production_method = {next_pm}
            }}
            b:{building_type}.{pmg_name}_{next_pm}_profit_prediction_weighted > b:{building_type}.{pmg_name}_{current_pm}_profit_prediction
        }}
        order_by = b:{building_type}.{pmg_name}_{next_pm}_profit_prediction_weighted
        max = owner.var:cnm_pm_manage_amount
        check_range_bounds = no
        activate_production_method = {{
            building_type = {building_type}
            production_method = {next_pm}
        }}
    }}
"""
                        outfile.write(upgrade_script)
                
                # 添加文件结尾
                outfile.write("}\n")
            
            print(f"PM升级计算器生成完成！输出文件：{upgrade_output_file}")
            print(f"共为 {len(upgrade_data)} 个生产方式组生成了升级计算器")
        else:
            print("未找到type为upgrade的数据，跳过生成升级计算器")
        
    except Exception as e:
        print(f"生成PM计算器时发生错误：{e}")

def collect_automation_pmgs():
    """收集 automation 类型的生产方式组，并按用工增量排序成员

    返回 [{'building_type':..., 'pmg_name':..., 'members': [(pm_name, employment), ...]}, ...]
    members 按 employment 降序：手工(0)在前，最自动化(最负)在后；同值保持CSV顺序。
    """
    rows = read_pm_goods_csv()

    if len(rows) < 2:
        return []

    pmg_building = {}
    pmg_order = []
    pmg_members = {}

    for row in rows[1:]:
        if len(row) < 4 or not is_automation_row(row):
            continue

        building_type = row[0].strip()
        pmg_name = row[1].strip()
        pm_name = row[2].strip()

        # employment 在最后一列
        try:
            employment = int(row[-1].strip())
        except (ValueError, IndexError):
            employment = 0

        if pmg_name not in pmg_members:
            pmg_members[pmg_name] = []
            pmg_building[pmg_name] = building_type
            pmg_order.append(pmg_name)

        pmg_members[pmg_name].append((pm_name, employment))

    result = []
    for pmg_name in pmg_order:
        members = pmg_members[pmg_name]
        # 手工(0)在前，最自动化(最负)在后
        members.sort(key=lambda item: item[1], reverse=True)
        result.append({
            'building_type': pmg_building[pmg_name],
            'pmg_name': pmg_name,
            'members': members,
        })

    return result

def generate_pm_automation_script():
    """生成PM自动化（劳动力驱动）切换脚本：PM_automation_release / PM_automation_reduce

    automation PMG 按用工增量排成梯子（手工 -> 半自动 -> 全自动）：
    - PM_automation_release：劳动力不足时向自动化方向走一级（升级，减少用工）
    - PM_automation_reduce：劳动力过剩时向手工方向走一级（降级，增加用工）
    两个方向都是阶梯变化（每脉冲只走一级）。
    """

    output_file = 'scripted_effects/AUTO_PM_automation.txt'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    automation_pmgs = collect_automation_pmgs()

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 升级：向自动化方向走一级
            outfile.write("PM_automation_release = {\n")

            for pmg in automation_pmgs:
                building_type = pmg['building_type']
                members = pmg['members']

                for i in range(len(members) - 1):
                    current_pm = members[i][0]      # 更接近手工
                    next_pm = members[i + 1][0]     # 更自动化

                    outfile.write(f"""    if = {{
        limit = {{
            is_production_method_active = {{
                building_type = {building_type}
                production_method = {current_pm}
            }}
            can_activate_production_method = {{
                building_type = {building_type}
                production_method = {next_pm}
            }}
        }}
        activate_production_method = {{
            building_type = {building_type}
            production_method = {next_pm}
        }}
    }}
""")

            outfile.write("}\n")

            # 降级：向手工方向走一级
            outfile.write("\nPM_automation_reduce = {\n")

            for pmg in automation_pmgs:
                building_type = pmg['building_type']
                members = pmg['members']

                for i in range(len(members) - 1):
                    current_pm = members[i + 1][0]  # 更自动化
                    next_pm = members[i][0]         # 更接近手工

                    outfile.write(f"""    if = {{
        limit = {{
            is_production_method_active = {{
                building_type = {building_type}
                production_method = {current_pm}
            }}
            can_activate_production_method = {{
                building_type = {building_type}
                production_method = {next_pm}
            }}
        }}
        activate_production_method = {{
            building_type = {building_type}
            production_method = {next_pm}
        }}
    }}
""")

            outfile.write("}\n")

        if not automation_pmgs:
            print(f"未找到type为automation的数据，已生成空的PM自动化切换脚本：{output_file}")
        else:
            print(f"PM自动化切换脚本生成完成！输出文件：{output_file}")
            print(f"共为 {len(automation_pmgs)} 个automation生产方式组生成了升降级阶梯")

    except Exception as e:
        print(f"生成PM自动化切换脚本时发生错误：{e}")

def collect_railway_pms():
    """收集铁路 base PMG 的火车 PM，按基建(state_infrastructure_add)降序

    返回 [(pm_name, infra), ...]。基建相同时按燃料档位 柴油>电力>蒸汽>早期 打破平局
    （与手写链条顺序一致）。
    """
    rows = read_pm_goods_csv()
    pms = []
    for row in rows[1:]:
        if len(row) < 3:
            continue
        if row[0].strip() != 'building_railway' or row[1].strip() != 'pmg_base_building_railway':
            continue
        pm_name = row[2].strip()
        try:
            infra = int(row[-2].strip())  # state_infrastructure_add 在倒数第二列
        except (ValueError, IndexError):
            infra = 0
        pms.append((pm_name, infra))

    def fuel_tier(pm):
        if 'diesel' in pm:
            return 3
        if 'electric' in pm:
            return 2
        if 'steam' in pm:
            return 1
        return 0

    pms.sort(key=lambda x: (x[1], fuel_tier(x[0])), reverse=True)
    return pms

def collect_power_plant_pms():
    """收集电厂 PM，按 electricity 输出降序"""
    rows = read_pm_goods_csv()
    goods_columns = read_goods_from_file()
    elec_index = goods_columns.index('electricity') if 'electricity' in goods_columns else -1
    pms = []
    for row in rows[1:]:
        if len(row) < 3 or row[0].strip() != 'building_power_plant':
            continue
        pm_name = row[2].strip()
        elec = 0
        if elec_index >= 0 and elec_index + 5 < len(row):
            try:
                elec = int(float(row[elec_index + 5].strip()))
            except (ValueError, IndexError):
                elec = 0
        pms.append((pm_name, elec))
    pms.sort(key=lambda x: x[1], reverse=True)
    return pms

def collect_construction_sector_pms():
    """收集建造部门 PM，含国家建造力(country_construction_add)"""
    rows = read_pm_goods_csv()
    pms = []
    for row in rows[1:]:
        if len(row) < 3 or row[0].strip() != 'building_construction_sector':
            continue
        pm_name = row[2].strip()
        try:
            power = int(row[-1].strip())  # country_construction_add 在最后一列
        except (ValueError, IndexError):
            power = 0
        pms.append((pm_name, power))
    return pms

def generate_utility_script():
    """生成基础设施/公共事业(utility)的 PM 数据

    只生成会随游戏数据变化的部分：铁路基建值、建造部门建造力+unit_profit。
    效果/JE/按钮/本地化都是固定的，已放在 mod 根（common/ 与 localization/）手写维护。
    """

    # ---- 1. 数据：铁路基建值 + 建造部门建造力 + unit_profit ----
    data_file = 'script_values/AUTO_utility_data.txt'
    os.makedirs(os.path.dirname(data_file), exist_ok=True)

    railway_pms = collect_railway_pms()
    construction_pms = collect_construction_sector_pms()
    power_pms = collect_power_plant_pms()

    with open(data_file, 'w', encoding='utf-8-sig') as f:
        f.write("# 铁路火车 PM 的州基建增量（state_infrastructure_add，按基建降序）\n")
        for pm, infra in railway_pms:
            f.write(f"{pm}_state_infrastructure_add = {infra}\n")
        f.write("\n# 建造部门各 PM 的国家建造力（country_construction_add）\n")
        for pm, power in construction_pms:
            f.write(f"cnm_construct_power_{pm} = {power}\n")
        f.write("\n# 建造部门单位利润（利润预测 / 建造力）\n")
        for pm, power in construction_pms:
            f.write(f"building_construction_sector_unit_profit_{pm} = {{\n")
            f.write(f"    value = pmg_base_building_construction_sector_{pm}_profit_prediction\n")
            f.write("    divide = level\n")
            f.write(f"    divide = cnm_construct_power_{pm}\n")
            f.write("}\n")
        for pm, power in construction_pms:
            f.write(f"state_unit_profit_prediction_{pm} = {{\n")
            f.write(f"    value = pmg_base_building_construction_sector_{pm}_profit_prediction\n")
            f.write(f"    divide = cnm_construct_power_{pm}\n")
            f.write("}\n")

    print(f"utility数据生成完成：{data_file}（铁路 {len(railway_pms)} 个火车、建造部门 {len(construction_pms)} 个PM）")

def generate_building_control_scripts():
    """生成建筑控制流程脚本"""
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 提取所有唯一的建筑类型，保持出现顺序
        building_types = []
        seen = set()
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            if len(row) < 3:
                continue
            
            building_type = row[0].strip()  # 建筑类型（第1列）
            if building_type in BLOCK_CONSTRUCTION_BUILDINGS:
                continue
            if building_type and building_type not in seen:
                seen.add(building_type)
                building_types.append(building_type)
        
        # 生成建筑按钮脚本
        buttons_output_file = 'scripted_buttons/AUTO_building_weight_button.txt'
        os.makedirs(os.path.dirname(buttons_output_file), exist_ok=True)
        
        with open(buttons_output_file, 'w', encoding='utf-8-sig') as outfile:
            for building_type in building_types:
                # 生成increase按钮
                increase_button = f"""increase_{building_type} = {{
    name = "increase_{building_type}"
    desc = "increase_{building_type}_desc"
    ai_chance = {{
        value = 0
    }}
    possible = {{
        is_player = yes
    }}
    effect = {{
        change_variable = {{
            name = cnm_auto_construct_{building_type}
            add = 0.1
        }}
    }}
}}
"""
                # 生成decrease按钮
                decrease_button = f"""decrease_{building_type} = {{
    name = "decrease_{building_type}"
    desc = "decrease_{building_type}_desc"
    ai_chance = {{
        value = 0
    }}
    possible = {{
        is_player = yes
    }}
    effect = {{
        change_variable = {{
            name = cnm_auto_construct_{building_type}
            add = -0.1
        }}
    }}
}}
"""
                outfile.write(increase_button)
                outfile.write(decrease_button)
        
        print(f"建筑按钮脚本生成完成！输出文件：{buttons_output_file}")
        
        # 生成脚本触发器
        triggers_output_file = 'scripted_triggers/AUTO_OGAS_scripted_triggers.txt'
        os.makedirs(os.path.dirname(triggers_output_file), exist_ok=True)
        
        with open(triggers_output_file, 'w', encoding='utf-8-sig') as outfile:
            # 生成OGAS_construct_building_configure
            outfile.write("OGAS_construct_building_configure = {\n")
            for building_type in building_types:
                trigger_if = f"""    trigger_if = {{
        limit = {{ 
            root.var:cnm_auto_construct_{building_type} <= 0
        }}
        not = {{
            is_building_type = {building_type}
        }}
    }}
"""
                outfile.write(trigger_if)
            outfile.write("}\n\n")
            
            # 生成OGAS_possible_building
            outfile.write("OGAS_possible_building = {\n")
            outfile.write("    or = {\n")
            for building_type in building_types:
                outfile.write(f"        is_building_type = {building_type}\n")
            outfile.write("    }\n")
            outfile.write("}\n")
        
        print(f"脚本触发器生成完成！输出文件：{triggers_output_file}")
        
        # 生成脚本效果
        effects_output_file = 'scripted_effects/AUTO_OGAS_construct.txt'
        os.makedirs(os.path.dirname(effects_output_file), exist_ok=True)
        
        with open(effects_output_file, 'w', encoding='utf-8-sig') as outfile:
            outfile.write("OGAS_find_best_profit_building = {\n")
            outfile.write("    while = {\n")
            outfile.write("        count = root.var:OGAS_building_unit_config\n")
            
            for building_type in building_types:
                if_block = f"""        if = {{
            limit = {{ 
                is_building_type = {building_type}
            }}
            state = {{
                start_building_construction = {building_type}
            }}
        }}
"""
                outfile.write(if_block)
            
            outfile.write("    }\n")
            outfile.write("}\n")
        
        print(f"脚本效果生成完成！输出文件：{effects_output_file}")
        
        # 生成建筑权重管理初始化名单
        weight_manager_output_file = 'scripted_effects/AUTO_building_weight_manager.txt'
        os.makedirs(os.path.dirname(weight_manager_output_file), exist_ok=True)
        
        with open(weight_manager_output_file, 'w', encoding='utf-8-sig') as outfile:
            # 添加文件开头
            outfile.write("AUTO_default_building_weight_manager = {\n")
            
            # 为每个建筑类型生成set_variable块
            for building_type in building_types:
                set_variable_block = f"""    set_variable = {{
        name = cnm_auto_construct_{building_type}
        value = 1
    }}
"""
                outfile.write(set_variable_block)
            
            # 添加文件结尾
            outfile.write("}\n")
        
        print(f"建筑权重管理初始化名单生成完成！输出文件：{weight_manager_output_file}")
        
        # 生成建筑权重计算器脚本
        profit_weight_output_file = 'script_values/AUTO_get_building_profit_weight.txt'
        os.makedirs(os.path.dirname(profit_weight_output_file), exist_ok=True)
        
        with open(profit_weight_output_file, 'w', encoding='utf-8-sig') as outfile:
            # 添加文件开头
            outfile.write("get_building_profit_weight = {\n")
            
            # 为每个建筑类型生成if块
            for building_type in building_types:
                if_block = f"""    if = {{
        limit = {{
            is_building_type = {building_type}
        }}
        value = owner.var:cnm_auto_construct_{building_type}
    }}
"""
                outfile.write(if_block)
            
            # 添加文件结尾
            outfile.write("}\n")
        
        print(f"建筑权重计算器生成完成！输出文件：{profit_weight_output_file}")
        print(f"共为 {len(building_types)} 个建筑类型生成了控制流程、初始化名单和权重计算器")
        
    except Exception as e:
        print(f"生成建筑控制流程时发生错误：{e}")

def generate_building_construction_cost_script():
    """生成建筑construction_cost脚本，基于pm_goods.csv中的required_construction数据"""
    
    output_file = 'script_values/AUTO_database_building_construction_cost.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 构建数据结构：每个建筑对应的construction_cost类型
        building_construction_costs = {}
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            if len(row) < 5:
                continue
            
            building_name = row[0].strip()  # 建筑名称（第1列）
            if building_name in BLOCK_CONSTRUCTION_BUILDINGS:
                continue
            construction_cost = row[4].strip()  # construction_cost类型（第5列）
            
            # 只处理有construction_cost数据的行
            if construction_cost and construction_cost != '':
                # 如果建筑还没有记录，或者需要更新construction_cost（取第一个非空值）
                if building_name not in building_construction_costs:
                    building_construction_costs[building_name] = construction_cost
        
        # 生成construction_cost脚本
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 添加文件开头
            outfile.write("building_construction_cost = {\n")
            
            # 为每个建筑生成IF块
            for building_name, construction_cost in sorted(building_construction_costs.items()):
                outfile.write("    if = {\n")
                outfile.write("        limit = {\n")
                outfile.write(f"            is_building_type = {building_name}\n")
                outfile.write("        }\n")
                outfile.write(f"        value = {construction_cost}\n")
                outfile.write("    }\n")
            
            # 添加文件结尾
            outfile.write("}\n")
        
        print(f"建筑construction_cost脚本生成完成！输出文件：{output_file}")
        print(f"共处理了 {len(building_construction_costs)} 个建筑的construction_cost信息")
        
    except Exception as e:
        print(f"生成建筑construction_cost脚本时发生错误：{e}")

def generate_journal_entry_buttons():
    """生成journal entry按钮脚本，为每个建筑类型生成increase和decrease按钮"""
    
    output_file = 'journal_entries/AUTO_building_weight_manager.txt'
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    try:
        # 使用统一函数读取CSV文件
        rows = read_pm_goods_csv()
        
        if len(rows) < 2:
            print("错误：CSV文件为空或格式不正确")
            return
        
        # 提取所有唯一的建筑类型，保持出现顺序
        building_types = []
        seen = set()
        
        # 处理每一行数据（跳过标题行）
        for row in rows[1:]:
            if len(row) < 3:
                continue
            
            building_type = row[0].strip()  # 建筑类型（第1列）
            if building_type in BLOCK_CONSTRUCTION_BUILDINGS:
                continue
            if building_type and building_type not in seen:
                seen.add(building_type)
                building_types.append(building_type)
        
        # 生成journal entry文件
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 添加文件开头
            outfile.write("je_OGAS_building_weight_manager = {\n")
            outfile.write("    icon = \"gfx/interface/icons/event_icons/event_industry.dds\"\n")
            outfile.write("    group = je_group_internal_affairs\n")
            outfile.write("\n")
            
            # 为每个建筑类型生成increase和decrease按钮
            for building_type in building_types:
                # 生成increase按钮
                outfile.write(f"    scripted_button = increase_{building_type}\n")
                # 生成decrease按钮
                outfile.write(f"    scripted_button = decrease_{building_type}\n")
            
            # 添加文件结尾（原版没有 should_be_pinned_by_default 这个键，只有下面这两个合法变体）
            outfile.write("\tscripted_button = default_all_building_weight\n\tactivation_description = {\n\t\talways = yes\n\t}\n\tshould_be_pinned_by_default_uninvolved_or_context = yes\n}\n")
        
        print(f"journal entry按钮脚本生成完成！输出文件：{output_file}")
        print(f"共为 {len(building_types)} 个建筑类型生成了按钮配置")
        
    except Exception as e:
        print(f"生成journal entry按钮脚本时发生错误：{e}")

def collect_pmg_records():
    """按CSV出现顺序收集所有生产方式组（PMG）信息

    返回 [{'building_type': ..., 'pmg_name': ..., 'type_value': ...}, ...]
    """
    rows = read_pm_goods_csv()

    if len(rows) < 2:
        print("错误：CSV文件为空或格式不正确")
        return []

    records = []
    seen = set()

    for row in rows[1:]:
        if len(row) < 3:
            continue
        if is_automation_row(row) or not is_standard_pm_row(row):
            continue

        building_type = row[0].strip()  # 建筑类型（第1列）
        pmg_name = row[1].strip()  # 生产方式组名称（第2列）

        if not building_type or not pmg_name:
            continue

        if pmg_name in seen:
            continue

        seen.add(pmg_name)
        records.append({
            'building_type': building_type,
            'pmg_name': pmg_name,
            'type_value': row[3].strip() if len(row) > 3 else ''
        })

    return records

def pm_tolerance_variable_name(building_type, pmg_name):
    """PMG容差变量名：pm_tolerance_[建筑名]_[PMG名]"""
    return f"pm_tolerance_{building_type}_{pmg_name}"

def pm_tolerance_button_name(building_type, pmg_name):
    """PMG容差按钮名：switch_tolerance_[建筑名]_[PMG名]"""
    return f"switch_tolerance_{building_type}_{pmg_name}"

def generate_pm_tolerance_manager_script():
    """生成PMG容差变量初始化脚本（scripted_effects）"""

    output_file = 'scripted_effects/AUTO_pm_tolerance_manager.txt'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    records = collect_pmg_records()

    if not records:
        print("未找到生产方式组数据，跳过生成PMG容差初始化脚本")
        return

    # 批量前进一档的顺序（每个PMG各自沿这个循环走一步）
    # 倍率 = 触发切换所需的利润优势，倍率越大越舒缓
    advance_steps = [
        ('0', 'pm_upgrade_tolerance_high'),                              # 关闭 -> 舒缓(1.50)
        ('pm_upgrade_tolerance_high', 'pm_upgrade_tolerance_medium'),    # 舒缓 -> 平衡(1.35)
        ('pm_upgrade_tolerance_medium', 'pm_upgrade_tolerance_low'),     # 平衡 -> 激烈(1.20)
        ('pm_upgrade_tolerance_low', '0'),                               # 激烈 -> 关闭
    ]

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 添加文件开头
            outfile.write("OGAS_default_pm_tolerance_manager = {\n")

            # 为每个生产方式组生成容差变量的默认值（0表示不自动切换该PMG）
            for record in records:
                variable_name = pm_tolerance_variable_name(record['building_type'], record['pmg_name'])
                outfile.write(f"""    set_variable = {{
        name = {variable_name}
        value = 0
    }}
""")

            # 添加文件结尾
            outfile.write("}\n")

            # 批量前进一档：所有PMG各自沿
            # 关闭 -> 舒缓(1.50) -> 平衡(1.35) -> 激烈(1.20) -> 关闭
            # 往前走一步，各自原来的相对档位保持不变，由批量按钮调用
            outfile.write("\nOGAS_advance_all_pm_tolerance = {\n")

            for record in records:
                variable_name = pm_tolerance_variable_name(record['building_type'], record['pmg_name'])

                for index, (from_value, to_value) in enumerate(advance_steps):
                    keyword = 'if' if index == 0 else 'else_if'
                    outfile.write(f"""    {keyword} = {{
        limit = {{
            root.var:{variable_name} = {from_value}
        }}
        set_variable = {{
            name = {variable_name}
            value = {to_value}
        }}
    }}
""")

            outfile.write("}\n")

        print(f"PMG容差初始化脚本生成完成！输出文件：{output_file}")
        print(f"共为 {len(records)} 个生产方式组生成了容差变量，以及批量前进一档的effect")

    except Exception as e:
        print(f"生成PMG容差初始化脚本时发生错误：{e}")

def generate_pm_tolerance_buttons():
    """生成PMG容差按钮脚本（scripted_buttons）"""

    output_file = 'scripted_buttons/AUTO_pm_tolerance_button.txt'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    records = collect_pmg_records()

    if not records:
        print("未找到生产方式组数据，跳过生成PMG容差按钮")
        return

    # 每次点击按顺序循环：0(关闭) -> high(舒缓1.50) -> medium(平衡1.35) -> low(激烈1.20) -> 0
    # 倍率的含义：倍率 = 触发切换所需的预期利润优势。
    # 倍率越大 -> 要求的利润优势越大 -> 切换次数越少 -> 过程越舒缓；倍率越小 -> 越容易切换 -> 越激烈。
    tolerance_steps = [
        ('if', 'pm_upgrade_tolerance_low', '0'),
        ('else_if', '0', 'pm_upgrade_tolerance_high'),
        ('else_if', 'pm_upgrade_tolerance_high', 'pm_upgrade_tolerance_medium'),
        ('else_if', 'pm_upgrade_tolerance_medium', 'pm_upgrade_tolerance_low'),
    ]

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 为每个生产方式组生成一个容差切换按钮
            for record in records:
                button_name = pm_tolerance_button_name(record['building_type'], record['pmg_name'])
                variable_name = pm_tolerance_variable_name(record['building_type'], record['pmg_name'])

                button_script = f"""{button_name} = {{
    name = "{button_name}"
    desc = "{button_name}_desc"
    ai_chance = {{
        value = 0
    }}
    possible = {{
        is_player = yes
    }}
    effect = {{
"""

                for keyword, from_value, to_value in tolerance_steps:
                    button_script += f"""\t\t{keyword} = {{
\t\t\tlimit = {{
\t\t\t\troot.var:{variable_name} = {from_value}
\t\t\t}}
\t\t\tset_variable = {{
\t\t\t\tname = {variable_name}
\t\t\t\tvalue = {to_value}
\t\t\t}}
\t\t}}
"""

                button_script += """    }
}
"""

                outfile.write(button_script)

            # 添加批量按钮：所有PMG各自前进一档
            outfile.write("""switch_all_pm_tolerance_manager = {
    name = "switch_all_pm_tolerance_manager"
    desc = "switch_all_pm_tolerance_manager_desc"
    ai_chance = {
        value = 0
    }
    possible = {
        is_player = yes
    }
    effect = {
        OGAS_advance_all_pm_tolerance = yes
    }
}
""")

            # 添加默认按钮：将所有PMG的容差重置为0（不自动切换）
            outfile.write("""default_all_pm_tolerance_manager = {
    name = "default_all_pm_tolerance_manager"
    desc = "default_all_pm_tolerance_manager_desc"
    ai_chance = {
        value = 0
    }
    possible = {
        is_player = yes
    }
    effect = {
        OGAS_default_pm_tolerance_manager = yes
    }
}
""")

        print(f"PMG容差按钮脚本生成完成！输出文件：{output_file}")
        print(f"共为 {len(records)} 个生产方式组生成了容差按钮（含批量前进一档与默认重置按钮）")

    except Exception as e:
        print(f"生成PMG容差按钮脚本时发生错误：{e}")

def generate_pm_tolerance_journal_entry():
    """生成PMG容差管理journal entry脚本（玩家接口）"""

    output_file = 'journal_entries/AUTO_pm_tolerance_manager.txt'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    records = collect_pmg_records()

    if not records:
        print("未找到生产方式组数据，跳过生成PMG容差journal entry")
        return

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            # 添加文件开头
            outfile.write("je_OGAS_pm_tolerance_manager = {\n")
            outfile.write("    icon = \"gfx/interface/icons/event_icons/event_industry.dds\"\n")
            outfile.write("    group = je_group_internal_affairs\n")
            outfile.write("\n")

            # 为每个生产方式组生成一个scripted_button
            for record in records:
                button_name = pm_tolerance_button_name(record['building_type'], record['pmg_name'])
                outfile.write(f"    scripted_button = {button_name}\n")

            # 添加批量按钮与默认按钮（初始化由cnm_default_pm_manager与默认按钮负责，JE创建时不强制重置玩家的设置）
            outfile.write("\n\tscripted_button = switch_all_pm_tolerance_manager\n")
            outfile.write("\tscripted_button = default_all_pm_tolerance_manager\n")
            outfile.write("\tactivation_description = {\n\t\talways = yes\n\t}\n\tshould_be_pinned_by_default_uninvolved_or_context = yes\n")
            outfile.write("}\n")

        print(f"PMG容差journal entry脚本生成完成！输出文件：{output_file}")
        print(f"共为 {len(records)} 个生产方式组生成了按钮接口")

    except Exception as e:
        print(f"生成PMG容差journal entry脚本时发生错误：{e}")

def generate_pm_tolerance_localization():
    """生成PMG容差按钮的本地化字段（english）"""

    output_file = 'localization/english/AUTO_pm_tolerance_button_l_english.yml'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    records = collect_pmg_records()

    if not records:
        print("未找到生产方式组数据，跳过生成PMG容差按钮本地化")
        return

    building_icons = read_building_icons_csv()

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            outfile.write("l_english:\n\n")

            # 为每个生产方式组生成按钮名称与描述
            for record in records:
                pmg_name = record['pmg_name']
                button_name = pm_tolerance_button_name(record['building_type'], pmg_name)
                variable_name = pm_tolerance_variable_name(record['building_type'], pmg_name)

                # 按钮名称前显示所属建筑的图标（由gui/AUTO_building_texticons.gui注册）
                icon_tag = building_icon_tag(record['building_type'], building_icons)

                # 按钮名称中显示该PMG当前的档位：0=关闭、high(1.50)=舒缓、medium(1.35)=平衡、low(1.20)=激烈
                variable_value = f"Scope.GetCountry.MakeScope.Var('{variable_name}').GetValue"
                tolerance_text = "".join([
                    f"[AddTextIf(EqualTo_CFixedPoint({variable_value},Scope.GetCountry.MakeScope.ScriptValue('pm_upgrade_tolerance_low')), '$MUSIC_PLAYER_DENSITY_INTENSE|q$')]",
                    f"[AddTextIf(EqualTo_CFixedPoint({variable_value},Scope.GetCountry.MakeScope.ScriptValue('pm_upgrade_tolerance_medium')), '$MUSIC_PLAYER_DENSITY_BALANCED|q$')]",
                    f"[AddTextIf(EqualTo_CFixedPoint({variable_value},Scope.GetCountry.MakeScope.ScriptValue('pm_upgrade_tolerance_high')), '$MUSIC_PLAYER_DENSITY_RELAXED|q$')]",
                    f"[AddTextIf(EqualTo_CFixedPoint({variable_value},'(CFixedPoint)0'), '$OPTION_OFF|q$')]",
                ])

                outfile.write(f'{button_name}: "{icon_tag}${pmg_name}$ $CHANGE$ : {tolerance_text}"\n')
                outfile.write(f'{button_name}_desc: "${button_name}$"\n')

        print(f"PMG容差按钮本地化生成完成！输出文件：{output_file}")
        print(f"共为 {len(records)} 个生产方式组生成了本地化字段")

    except Exception as e:
        print(f"生成PMG容差按钮本地化时发生错误：{e}")

# 建筑texticon的显示参数（参考原版商品图标条目：256x256贴图 -> size 25x25、offset 7、fontsize 18）
# 图标名统一加前缀，避免和其它mod注册的texticon撞名
BUILDING_TEXTICON_PREFIX = 'ogas_auto_'
BUILDING_TEXTICON_SIZE = 25
BUILDING_TEXTICON_OFFSET = 7
BUILDING_TEXTICON_FONTSIZE = 18

def read_building_icons_csv():
    """读取建筑图标映射表 building_icons.csv（building,icon）

    这张表整理自原版 common/buildings/*.txt 里的 icon 字段。
    建筑图标文件名没有规律（building_livestock_ranch -> cattle_ranch.dds），
    所以不能靠建筑名推测，需要这张表。
    """
    input_file = 'building_icons.csv'
    building_icons = {}

    try:
        with open(input_file, 'r', encoding='utf-8-sig') as csvfile:
            reader = csv.reader(csvfile)
            rows = list(reader)

        for row in rows[1:]:
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                building_icons[row[0].strip()] = row[1].strip()

        print(f"从 {input_file} 中读取了 {len(building_icons)} 个建筑图标")

    except FileNotFoundError:
        print(f"警告：找不到建筑图标文件 {input_file}，本地化中不会输出建筑图标")
    except Exception as e:
        print(f"读取建筑图标文件时发生错误：{e}")

    return building_icons

def building_icon_tag(building_type, building_icons):
    """返回本地化里引用建筑图标的标签，例如 @ogas_auto_building_food_industry!；没有图标时返回空字符串"""
    if building_type in building_icons:
        return f"@{BUILDING_TEXTICON_PREFIX}{building_type}!"

    return ""

def collect_building_types():
    """按CSV出现顺序返回所有建筑类型"""
    building_types = []

    for record in collect_pmg_records():
        building_type = record['building_type']
        if building_type in BLOCK_CONSTRUCTION_BUILDINGS:
            continue
        if building_type not in building_types:
            building_types.append(building_type)

    return building_types

def generate_building_texticons():
    """生成建筑图标texticon脚本（gui）

    游戏本身没有建筑图标的@快捷方式（@groceries!那类是商品图标，建筑没有），
    所以要在gui里注册自己的texticon，本地化才能用 @building_xxx! 引用建筑图标。
    """

    output_file = 'gui/AUTO_building_texticons.gui'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    building_icons = read_building_icons_csv()

    if not building_icons:
        print("未找到建筑图标数据，跳过生成建筑texticon")
        return

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            for building_type, icon_path in building_icons.items():
                outfile.write(f"""texticon = {{
    icon = {BUILDING_TEXTICON_PREFIX}{building_type}
    iconsize = {{
        texture = "{icon_path}"
        size = {{ {BUILDING_TEXTICON_SIZE} {BUILDING_TEXTICON_SIZE} }}
        offset = {{ 0 {BUILDING_TEXTICON_OFFSET} }}
        fontsize = {BUILDING_TEXTICON_FONTSIZE}
    }}
}}
""")

        print(f"建筑texticon脚本生成完成！输出文件：{output_file}")
        print(f"共注册了 {len(building_icons)} 个建筑图标（本地化中用 @{BUILDING_TEXTICON_PREFIX}建筑名! 引用）")

    except Exception as e:
        print(f"生成建筑texticon脚本时发生错误：{e}")

def generate_construct_building_localization():
    """生成建筑权重按钮的本地化字段（english）

    生成器输出统一以AUTO_为前缀，所以这里输出 AUTO_construct_building_l_english.yml，
    原来的手写文件 cnm_construct_building_l_*.yml 已废弃（内容由本函数接管）。
    按钮里的商品图标(@groceries!那类)换成了建筑自己的图标。
    """

    output_file = 'localization/english/AUTO_building_weight_button_l_english.yml'

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    building_types = collect_building_types()

    if not building_types:
        print("未找到建筑数据，跳过生成建筑权重按钮本地化")
        return

    building_icons = read_building_icons_csv()

    try:
        with open(output_file, 'w', encoding='utf-8-sig') as outfile:
            outfile.write("l_english:\n\n")

            # 增加权重的按钮
            for building_type in building_types:
                icon_tag = building_icon_tag(building_type, building_icons)
                outfile.write(
                    f"increase_{building_type}: \"[Scope.GetCountry.MakeScope.Var('cnm_auto_construct_{building_type}').GetValue]"
                    f"{icon_tag}${building_type}$@arrow_up!\"\n"
                )
                outfile.write(f"increase_{building_type}_desc: \"$increase_building_OGAS_desc$\"\n")

            outfile.write("\n")
            outfile.write("##############################\n")
            outfile.write("\n")

            # 降低权重的按钮
            for building_type in building_types:
                icon_tag = building_icon_tag(building_type, building_icons)
                outfile.write(
                    f"decrease_{building_type}: \"[Scope.GetCountry.MakeScope.Var('cnm_auto_construct_{building_type}').GetValue]"
                    f"{icon_tag}${building_type}$@arrow_down!\"\n"
                )
                outfile.write(f"decrease_{building_type}_desc: \"$decrease_building_OGAS_desc$\"\n")

            outfile.write("\n")
            outfile.write("##############################\n")
            outfile.write("\n")

        missing_icons = [building_type for building_type in building_types if building_type not in building_icons]
        print(f"建筑权重按钮本地化生成完成！输出文件：{output_file}")
        print(f"共为 {len(building_types)} 个建筑生成了本地化字段")
        if missing_icons:
            print(f"注意：以下建筑在 building_icons.csv 里没有图标，按钮不会显示建筑图标：{', '.join(missing_icons)}")

    except Exception as e:
        print(f"生成建筑权重按钮本地化时发生错误：{e}")

# 本地化语言列表（与Fast-Localization-Placement工具保持一致）
LOCALIZATION_SOURCE_LANGUAGE = 'english'
LOCALIZATION_LANGUAGES = [
    'braz_por',
    'english',
    'french',
    'german',
    'japanese',
    'korean',
    'polish',
    'russian',
    'simp_chinese',
    'spanish',
    'turkish',
]

def get_localization_languages():
    """返回需要生成的语言列表：内置语言列表 + localization目录下已存在的语言文件夹"""
    languages = list(LOCALIZATION_LANGUAGES)

    localization_root = 'localization'
    if os.path.isdir(localization_root):
        for name in sorted(os.listdir(localization_root)):
            if os.path.isdir(os.path.join(localization_root, name)) and name not in languages:
                languages.append(name)

    return languages

# 本次生成前的英文本地化内容（文件名 -> {key: line}），用于识别目标语言里的已翻译行
_localization_baseline = {}

def parse_localization_entries(content):
    """把本地化文件内容解析成 [(key, line), ...]；key为None表示非键值行（空行、注释、分隔线）"""
    entries = []

    for line in content.replace('\r\n', '\n').split('\n'):
        match = re.match(r'^\s*([A-Za-z0-9_.\-]+):', line)
        entries.append((match.group(1) if match else None, line))

    return entries

def capture_localization_baseline():
    """记录生成前 localization/english 中的本地化内容

    必须在任何生成函数之前调用，否则基线会被本次生成的结果覆盖。
    """
    global _localization_baseline
    _localization_baseline = {}

    source_dir = os.path.join('localization', LOCALIZATION_SOURCE_LANGUAGE)

    if not os.path.isdir(source_dir):
        return

    for file_name in sorted(os.listdir(source_dir)):
        if not file_name.endswith('.yml'):
            continue

        try:
            with open(os.path.join(source_dir, file_name), 'r', encoding='utf-8-sig') as infile:
                baseline = {}
                for key, line in parse_localization_entries(infile.read()):
                    if key is not None:
                        baseline[key] = line
                _localization_baseline[file_name] = baseline
        except Exception as e:
            print(f"读取本地化基线时发生错误（{file_name}）：{e}")

def spread_localization_to_all_languages():
    """将 localization/english 中的本地化文件扩散至所有语言

    规则与Fast-Localization-Placement工具一致：
    文件名中的 _l_english 替换为 _l_[语言]，内容开头的 l_english: 替换为 l_[语言]:，
    并以UTF-8 BOM写出（游戏要求本地化文件带BOM）

    与工具不同的是：与"本次生成前的英文基线"不同的行视为已翻译/已定制，
    保留目标语言原样，只有其余的行才用当前英文刷新。
    """

    source_language = LOCALIZATION_SOURCE_LANGUAGE
    source_dir = os.path.join('localization', source_language)

    if not os.path.isdir(source_dir):
        print(f"警告：找不到本地化源目录 {source_dir}，跳过本地化扩散")
        return

    # 只处理 *_l_english.yml 文件
    source_files = [
        file_name for file_name in sorted(os.listdir(source_dir))
        if file_name.endswith('.yml') and f"_l_{source_language}" in file_name
    ]

    if not source_files:
        print(f"警告：{source_dir} 中没有可扩散的本地化文件，跳过本地化扩散")
        return

    try:
        target_languages = [language for language in get_localization_languages() if language != source_language]
        copy_count = 0

        for language in target_languages:
            target_dir = os.path.join('localization', language)
            os.makedirs(target_dir, exist_ok=True)

            for source_file in source_files:
                target_file = source_file.replace(f"_l_{source_language}", f"_l_{language}")
                target_path = os.path.join(target_dir, target_file)

                with open(os.path.join(source_dir, source_file), 'r', encoding='utf-8-sig') as infile:
                    english_entries = parse_localization_entries(infile.read())

                # 本次生成前的英文内容，用来判断目标语言里的某一行是不是"翻译过的"
                baseline = _localization_baseline.get(source_file, {})

                target_lines = {}
                if os.path.isfile(target_path):
                    with open(target_path, 'r', encoding='utf-8-sig') as infile:
                        for key, line in parse_localization_entries(infile.read()):
                            if key is not None:
                                target_lines[key] = line

                output_lines = []
                kept_count = 0

                for key, line in english_entries:
                    if key is None:
                        output_lines.append(line)
                        continue

                    target_line = target_lines.get(key)
                    baseline_line = baseline.get(key)

                    # 目标语言里的这一行和生成前的英文不同 -> 是翻译/定制，保留
                    if target_line is not None and baseline_line is not None and target_line != baseline_line:
                        output_lines.append(target_line)
                        kept_count += 1
                    else:
                        output_lines.append(line)

                content = "\n".join(output_lines)

                # 文件头的语言标识
                content = re.sub(
                    rf"^l_{source_language}:",
                    f"l_{language}:",
                    content,
                    count=1,
                    flags=re.MULTILINE
                )

                with open(target_path, 'w', encoding='utf-8-sig') as outfile:
                    outfile.write(content)

                copy_count += 1
                if kept_count:
                    print(f"  {language}/{target_file}：保留了 {kept_count} 行已翻译/已定制的内容")

        print(f"本地化扩散完成！已向 {len(target_languages)} 种语言各写入 {len(source_files)} 个文件（共 {copy_count} 个）")
        print(f"源文件：{', '.join(source_files)}")

    except Exception as e:
        print(f"本地化扩散时发生错误：{e}")

def main():
    """主函数"""
    print("Victoria 3 PM Goods to Script Values Converter")
    capture_localization_baseline()
    print("=" * 50)
    convert_pm_goods_to_script_values()
    print("=" * 50)
    generate_base_goods_price_script()
    print("=" * 50)
    generate_price_prediction_script()
    print("=" * 50)
    generate_goods_origin_script()
    print("=" * 50)
    generate_building_profit_prediction_script()
    print("=" * 50)
    generate_pm_balance_script()
    print("=" * 50)
    generate_pm_automation_script()
    print("=" * 50)
    generate_utility_script()
    print("=" * 50)
    generate_pm_tolerance_manager_script()
    print("=" * 50)
    generate_pm_tolerance_buttons()
    print("=" * 50)
    generate_pm_tolerance_journal_entry()
    print("=" * 50)
    generate_building_texticons()
    print("=" * 50)
    generate_pm_tolerance_localization()
    print("=" * 50)
    generate_construct_building_localization()
    print("=" * 50)
    spread_localization_to_all_languages()
    print("=" * 50)
    generate_building_control_scripts()
    print("=" * 50)
    generate_building_construction_cost_script()
    print("=" * 50)
    generate_journal_entry_buttons()

if __name__ == "__main__":
    main()
