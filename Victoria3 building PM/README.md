# Victoria3 建筑生产方式物资影响分析工具

## 项目简介

这是一个由B站UP主**苍王子**开发的Victoria 3实用工具，用于分析游戏中建筑的生产方式对物资的影响。该工具能够自动读取Victoria 3的游戏数据文件，将所有建筑的生产方式对物资的输入输出影响整合到一张表格中，方便玩家进行数据分析和游戏策略规划。

## 文件结构

```
├── main.py                           # 主程序：解析游戏数据，生成原始 CSV
├── blacklist.txt                     # 黑名单：屏蔽物资/文件/建筑（更新源文件时不会被覆盖）
├── process_pm_goods.py               # 后处理脚本：规则化 type、删除无用的 PMG
├── README.md                         # 项目说明文档（本文件）
├── victoria3_building_pm_goods.csv   # main.py 生成的原始表格
├── victoria3_building_pm_goods_processed.csv  # process_pm_goods.py 生成的处理后表格
│   以下是游戏中的源文件。若版本有更新，只需替换源文件即可。
├── buildings/                        # 如果你的mod有新建筑，把你的mod文件放在这里就行，会自动读取
├── goods/                            # 如果你的mod有新物资，直接在文件里添加（没做新文件读取功能）
├── production_methods/               # 如果你的mod有新pmg，把你的mod文件放在这里就行，会自动读取
└── production_method_groups/         # 如果你的mod有新pm，把你的mod文件放在这里就行，会自动读取
```

## 使用方法

将游戏本体与你mod中的buildings、goods、production_methods、production_method_groups文件夹放入同一目录下。
（游戏原版 building_sulfur_mine和building_lead_mine末端大括号格式非标，需要手动处理）
main.py程序运行后将生成 `victoria3_building_pm_goods.csv` 文件，包含所有非黑名单上的建筑pm详情。
该csv可以用于数据分析，也可以放进OGAS代码生成器用使用，需要自行进行除杂，因为部分pm并非经济型pm，放进生成器无用。


工具根目录的 `blacklist.txt` 用于在解析阶段直接屏蔽不需要的内容，减少人工筛选成本：
- `[goods]`：屏蔽物资名（例如 `gold`），对应列也会从输出表移除
- `[files]`：屏蔽文件名，对 buildings / production_methods / production_method_groups 三个目录都生效
- `[buildings]`：屏蔽建筑名
`blacklist.txt` 与 main.py 同目录，更新游戏时只需覆盖四个数据文件夹，黑名单不会被覆盖。


可以使用process_pm_goods.py进行自动除杂（苍尼玛注：只做了原版的劳动条件和所有权）

```bash
python process_pm_goods.py
```


`production_method_groups` 含 `exploitation` | 删除该行 
`type` = `ownership` | 删除该行 
`type` = `base` | 改为 `upgrade` 
`type` = `refining` | 改为 `balance` 
其它 | 原样保留 

输出到 `victoria3_building_pm_goods_processed.csv`。也可指定输入/输出：`python process_pm_goods.py 输入.csv 输出.csv`。


### 环境要求
- Python 3.7+
- 需要安装的Python包：

### 运行程序
```bash
python main.py
```

## 数据解析原理

工具通过以下步骤解析数据：

1. **文件读取**：读取Victoria 3的生产方式文件
2. **正则匹配**：使用正则表达式提取PM块和workforce_scaled部分
3. **物资提取**：解析 `goods_input_XXX_add` 和 `goods_output_XXX_add` 字段
4. **数据整理**：将数据转换为DataFrame格式
5. **输出**：生成结构化的表格

## 更新日志
- **20261109**：
  修复带连字符 `-` 的生产方式名（如 `pm_ammonia-soda_process`、`pm_coal-fired_plant`、`pm_oil-fired_plant`）无法被正则识别的问题，此类 PM 现可直接解析，无需手动修正;
  新增 `blacklist.txt` 黑名单（物资/文件/建筑三级屏蔽）;
  `process_pm_goods.py` 后处理脚本（type 转化为下一步代码生成器使用、删除无用 PMG）
- **v1.0**：初始版本，支持基本的生产方式数据解析和输出