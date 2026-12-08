# GDB 转 MDB 小工具 — 使用说明

## 先说结论：ArcGIS 有没有现成的一键工具？

**没有。**

* **ArcGIS Pro：完全做不了反向。** Pro 不支持个人地理数据库（.mdb）的读写，没有 `CreatePersonalGDB`，自带的 `Convert Personal Geodatabase` 工具只能 MDB → GDB / Mobile GDB / XML 单向转，不能 GDB → MDB。
* **ArcMap 10.x：能做，但没有整库一键按钮。** 只能手动一个个用“要素类至地理数据库 / 表至地理数据库 / 栅格至地理数据库”转，或者在 ArcCatalog 里复制粘贴。要素一多就很费事，还容易漏域、漏数据集结构。

所以这个小工具就是补这个缺口的：**在 ArcMap 环境下，一次把整个 .gdb 转成 .mdb**，自动重建要素数据集、复制属性域、逐个转要素类 / 表 / 栅格，一个失败不中断整库，最后出统计和日志。

---

## 需要什么环境

* Windows + **ArcMap / ArcCatalog 10.2 ~ 10.8**（已装好，授权正常）
* 用 **ArcMap 自带的 Python 2.7** 运行，不要用 ArcGIS Pro 的 Python、不要用系统 Python 3
  * 一般在 `C:\Python27\ArcGIS10.8\python.exe`（10.8 为例，版本号按你的改）
* 不需要装 Access，但输出 .mdb 不要正在被 Access / ArcMap 打开

## 文件说明

| 文件 | 说明 |
|---|---|
| `GDB_to_MDB.py` | 工具本体，唯一的脚本文件 |
| `GDB_to_MDB_一键运行.bat` | 双击启动，自动找 ArcMap 的 Python 来跑脚本 |
| `README_使用说明.md` | 本文件 |

## 用法（任选一种）

### 方法 1：双击运行（最简单）

1. 双击 `GDB_to_MDB_一键运行.bat`（如果它找不到你的 Python 路径，按下面“改路径”改一行）
2. 弹出的窗口里点“浏览…”选输入 `.gdb` 文件夹，再选输出 `.mdb` 保存位置
3. 勾不勾“同时转栅格”：默认不勾。栅格大、容易超 2GB，先不转最稳
4. 点“开始转换”，等它跑完，窗口里会显示成功 / 失败 / 跳过数
5. 输出目录下会多一个 `xxx_转换日志.txt`，失败的条目都在里面

### 方法 2：命令行

```bat
C:\Python27\ArcGIS10.8\python.exe GDB_to_MDB.py "D:\data\test.gdb" "D:\out\test.mdb"
```

加栅格、加覆盖：

```bat
C:\Python27\ArcGIS10.8\python.exe GDB_to_MDB.py "D:\data\test.gdb" "D:\out\test.mdb" -raster -overwrite
```

### 方法 3：加到 ArcToolbox 当正式工具（推荐经常用的人）

1. ArcCatalog → 右键 → New Toolbox，随便起名，如 `我的工具.tbx`
2. 右键工具箱 → Add → Script，Name 填 `GDB_to_MDB`
3. Script File 选 `GDB_to_MDB.py`
4. 加 4 个参数，顺序不能错：

| 序号 | Display Name | Data Type | 说明 |
|---|---|---|---|
| 0 | 输入 GDB | Workspace | 选 .gdb |
| 1 | 输出 MDB | File | 输出路径，扩展名 .mdb |
| 2 | 是否转栅格 | Boolean | 可选，默认 False |
| 3 | 是否覆盖同名文件 | Boolean | 可选，默认 False |

5. 以后双击这个工具，填参数就能转，跟系统工具一样。

## 转什么、不转什么

| 内容 | 处理 |
|---|---|
| 要素数据集结构 + 空间参考 | 重建 |
| 要素类（含注记、尺寸） | 逐个转，保留字段、域、子类型（域先复制） |
| 独立表 | 逐个转 |
| 属性域（编码域 / 范围域） | 先复制，再转要素类 |
| 关系类 | 尽力转，失败记日志跳过 |
| 栅格 | 默认跳过，勾选才转 |
| 拓扑、几何网络、网络数据集、Terrain、镶嵌数据集 | .mdb 本来不支持，跳过并记日志 |

## 重要限制（转之前先看）

1. **.mdb 单文件上限 2 GB**。源 .gdb 超过 1.8 GB 工具会警告，超过 2 GB 一定装不下，请先分库、或只转矢量。
2. 转完务必在 ArcCatalog 里打开 .mdb，抽查几个要素类的要素数，跟源库对一下。日志里的“成功 (N 条)”就是当时数的数。
3. 字段名、类名特别长，或用了 .gdb 专有类型，在 .mdb 里可能失败，日志会逐条写原因，按日志修那几个就行，不用整库重转。
4. 输出 .mdb 已存在时默认不覆盖，会直接报错退出；勾了覆盖才会删了重建。

## 常见问题

**Q：双击没反应 / 一闪而过？**
A：多半是没找到 ArcMap 的 Python。右键 `GDB_to_MDB_一键运行.bat` → 编辑，把第一行的 Python 路径改成你电脑上实际的，比如 `C:\Python27\ArcGIS10.7\python.exe`。也可以在 ArcMap 的 Python 窗口里直接跑脚本。

**Q：提示“找不到 arcpy”？**
A：你用错 Python 了。必须用 ArcMap 自带的 Python 2.7，Pro 的 Python、Anaconda、系统 Python 3 都没有 arcpy（Pro 的 arcpy 也不支持 .mdb）。

**Q：我只有 ArcGIS Pro，没有 ArcMap，怎么办？**
A：Pro 做不了 GDB → MDB。三个办法：① 找一台装了 ArcMap 的电脑跑这个工具；② 问对方能不能收 .gdb 或 shapefile / GeoPackage，那是 Pro 能直接出的；③ 用 QGIS / GDAL 先导出 shapefile 再进 Access 建库，但域、子类型、关系类基本都会丢，只适合纯要素 + 属性的简单库，不推荐。

**Q：转出来 .mdb 在 Pro 里打不开？**
A：正常。Pro 本来就不认 .mdb，要在 Pro 里用，先用 Pro 自带的 `Convert Personal Geodatabase` 工具转回 .gdb。

## 改路径（bat 找不到 Python 时）

打开 `GDB_to_MDB_一键运行.bat`，把这一行改成你的实际路径：

```bat
set PY=C:\Python27\ArcGIS10.8\python.exe
```

怎么找你的路径：在 ArcMap 里打开 Python 窗口，标题栏或 `sys.executable` 会显示；或在 `C:\Python27\` 下找 `ArcGIS10.x` 文件夹。

---

*制作：2026-12-08，用 ArcMap 10.x + arcpy 编写，未在 ArcGIS Pro 下测试（Pro 不支持此方向）。*
