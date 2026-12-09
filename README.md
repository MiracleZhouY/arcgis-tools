# arcgis-tools

ArcGIS 小工具合集（by MiracleZhouY）

## 工具列表

| 工具 | 说明 | 目录 |
|---|---|---|
| GDB 与 MDB 互转 | HGGIS 工具箱（.tbx），一个工具双向互转：GDB → MDB 和 MDB → GDB | [GDB-MDB互转](./GDB-MDB互转/) |

## GDB 与 MDB 互转

* 来源：HGGIS 平台「025gdb与mdb互转」v1.0.1，工具页 https://hggis.com/tool/b8aa50b4-8733-4d2a-8bf7-a4687b364ac0
* 适用：ArcMap / ArcCatalog（工具箱标注 Desktop 10.8）；ArcGIS Pro 不能创建 .mdb，只能在 ArcMap 里用
* 用法：ArcToolbox 中右键 Add Toolbox，选中 `025gdb与mdb互转.tbx`，打开 `mdb/gdb` 工具，填输入库路径并选方向
* 注意：闭源 .tbx，无源码、无官方使用说明；工具页写着“5月31日到期，到期后再免费更新”，到期后请回工具页看新版；本机无 ArcMap，未实测
* 详细说明见 [GDB-MDB互转/README_使用说明.md](./GDB-MDB互转/README_使用说明.md)

## 变更记录

* 2026-12-09：用 HGGIS 的 `GDB-MDB互转` 工具箱替换了之前自写的 Python 脚本版 `GDB-to-MDB/`（已删除，可通过 Git 历史找回）。
