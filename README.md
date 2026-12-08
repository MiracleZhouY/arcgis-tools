# arcgis-tools

ArcGIS 小工具合集（by MiracleZhouY）

## 工具列表

| 工具 | 说明 | 目录 |
|---|---|---|
| GDB 转 MDB | 把文件地理数据库（.gdb）整库转为个人地理数据库（.mdb），保留要素数据集结构和属性域，逐个转要素类 / 表，失败不中断整库并出日志 | [GDB-to-MDB](./GDB-to-MDB/) |

## GDB 转 MDB

* 适用：ArcMap / ArcCatalog 10.2 ~ 10.8（必须用 ArcMap 自带 Python 2.7，ArcGIS Pro 不能创建 .mdb）
* 用法：双击 `GDB_to_MDB_一键运行.bat`，选输入 .gdb 和输出 .mdb，点开始转换
* 限制：.mdb 单文件上限 2 GB；拓扑、几何网络、网络数据集等 .mdb 不支持的类型会跳过
* 详细说明见 [GDB-to-MDB/README_使用说明.md](./GDB-to-MDB/README_使用说明.md)
