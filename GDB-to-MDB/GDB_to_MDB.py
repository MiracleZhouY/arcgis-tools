# -*- coding: utf-8 -*-
"""
GDB 转 MDB 小工具 (ArcMap / ArcCatalog 适用)
================================================
功能: 把一个文件地理数据库 (.gdb) 整库转为个人地理数据库 (.mdb)
      包括: 要素数据集结构、要素类、独立表、栅格(可选)、属性域(编码域/范围域)

适用环境:
  * ArcMap / ArcCatalog 10.2 ~ 10.8, 自带 Python 2.7 + arcpy
  * 必须用 ArcMap 的 Python, 不能用 ArcGIS Pro 的 Python
    (Pro 已彻底取消对 .mdb 的读写支持, 没有 CreatePersonalGDB,
     只有 MDB -> GDB 的单向转换工具, 反向做不了)

用法 (3 种, 任选其一):
  1. 双击运行: 弹出图形界面, 点选输入 .gdb 和输出 .mdb 即可
  2. 命令行: C:\Python27\ArcGIS10.8\python.exe GDB_to_MDB.py "D:\data\test.gdb" "D:\out\test.mdb"
  3. ArcToolbox 脚本工具: 在 ArcCatalog 新建工具箱 -> 添加脚本,
     参数依次为: 输入 GDB (Workspace), 输出 MDB (File), 是否转栅格 (Boolean, 可选),
     是否覆盖同名文件 (Boolean, 可选)

注意 / 限制 (先说清楚, 免得转完才发现不对):
  * .mdb 是 Access 数据库, 单文件上限 2 GB, 超过会失败. 输入 .gdb 接近或超过 1.8 GB
    请先分库, 或只转矢量不要栅格.
  * 拓扑、几何网络、网络数据集、Terrain、镶嵌数据集等, .mdb 本来就不支持,
    本工具会跳过并记入日志, 不会报错中断.
  * 注记、尺寸标注按要素类转, 一般能过去; 关系类尽量转, 失败会记日志.
  * 字段名、要素类名过长, 或用了 .gdb 才支持的字段类型 (如 GUID / BLOB 大字段),
    在 .mdb 里可能被截断或失败, 日志里会逐条写明.
  * 转完请在 ArcCatalog 里打开 .mdb 逐个检查要素数, 日志最后有成功/失败/跳过统计.

作者: Muse 制作, 2026-12-08
"""

import os
import sys
import time
import traceback

# ------------------------------------------------------------
# arcpy 只在 ArcMap 的 Python 里有, 没有就直接提示, 不硬跑
# ------------------------------------------------------------
try:
    import arcpy
except ImportError:
    # 没有 arcpy 时, 如果是双击, 用弹窗提示; 命令行则直接打印
    msg = (u"找不到 arcpy, 请用 ArcMap 自带的 Python 运行本工具。\n"
           u"例如: C:\\Python27\\ArcGIS10.8\\python.exe GDB_to_MDB.py\n"
           u"ArcGIS Pro 的 Python 不能用, Pro 不支持创建 .mdb。")
    try:
        print(msg.encode('gbk', 'ignore') if sys.platform.startswith('win') else msg)
    except Exception:
        print(msg)
    sys.exit(1)

# 日志收集, 最后写文件也打印
LOG_LINES = []


def log(msg):
    """记一条日志, 同时打印。兼容 Python 2.7 中文输出。"""
    line = u"[{0}] {1}".format(time.strftime("%H:%M:%S"), msg)
    LOG_LINES.append(line)
    try:
        print(line)
    except Exception:
        try:
            print(line.encode('gbk', 'ignore'))
        except Exception:
            pass


def gdb_folder_size_mb(gdb_path):
    """估算 .gdb 文件夹总大小 (MB), 用于 2GB 预警。"""
    total = 0
    for root, dirs, files in os.walk(gdb_path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except Exception:
                pass
    return total / 1024.0 / 1024.0


def copy_domains(in_gdb, out_mdb):
    """先复制属性域, 后面要素类带域字段时才不会丢域。"""
    try:
        domains = arcpy.ListDomains(in_gdb)
    except Exception as e:
        log(u"读取属性域失败, 跳过域复制: {0}".format(e))
        return 0, 0
    if not domains:
        log(u"源库无属性域")
        return 0, 0
    ok = fail = 0
    for d in domains:
        try:
            arcpy.CreateDomain_management(
                out_mdb, d.name, d.description or d.name,
                d.fieldType, d.domainType)
            if d.domainType == 'CodedValue':
                for code, desc in d.codedValues.items():
                    arcpy.AddCodedValueToDomain_management(out_mdb, d.name, code, desc)
            elif d.domainType == 'Range':
                # range 是 (min, max)
                arcpy.SetValueForRangeDomain_management(out_mdb, d.name, d.range[0], d.range[1])
            log(u"域已复制: {0} ({1})".format(d.name, d.domainType))
            ok += 1
        except Exception as e:
            log(u"域复制失败: {0}, 原因: {1}".format(d.name, e))
            fail += 1
    return ok, fail


def create_feature_datasets(in_gdb, out_mdb):
    """按源库重建要素数据集 (含空间参考), 返回数据集名集合。"""
    ds_names = []
    try:
        datasets = arcpy.ListDatasets(feature_type='Feature', workspace=in_gdb) or []
    except Exception as e:
        log(u"读取要素数据集失败: {0}".format(e))
        return ds_names
    for ds in datasets:
        try:
            sr = arcpy.Describe(os.path.join(in_gdb, ds)).spatialReference
            arcpy.CreateFeatureDataset_management(out_mdb, ds, sr)
            log(u"要素数据集已重建: {0}".format(ds))
            ds_names.append(ds)
        except Exception as e:
            log(u"要素数据集重建失败: {0}, 原因: {1}".format(ds, e))
    return ds_names


def target_workspace(in_gdb, out_mdb, dirpath):
    """把源 Walk 路径映射到目标库对应位置。根目录 -> .mdb, 数据集 -> .mdb\数据集"""
    if os.path.normpath(dirpath) == os.path.normpath(in_gdb):
        return out_mdb
    rel = os.path.relpath(dirpath, in_gdb)
    # rel 可能是 "数据集名" 或 "数据集名\子..." , 只取第一级数据集名
    first = rel.split(os.sep)[0]
    return os.path.join(out_mdb, first)


def convert_gdb_to_mdb(in_gdb, out_mdb, include_raster=False, overwrite=False):
    """主流程。返回 (成功数, 失败数, 跳过数)。"""
    in_gdb = in_gdb.strip().strip('"')
    out_mdb = out_mdb.strip().strip('"')
    if not out_mdb.lower().endswith('.mdb'):
        out_mdb += '.mdb'
    if not os.path.exists(in_gdb):
        raise ValueError(u"输入 .gdb 不存在: {0}".format(in_gdb))
    if not in_gdb.lower().endswith('.gdb'):
        log(u"警告: 输入路径不是以 .gdb 结尾, 请确认选的是文件地理数据库")

    out_folder = os.path.dirname(out_mdb) or os.getcwd()
    out_name = os.path.basename(out_mdb)
    if not os.path.isdir(out_folder):
        os.makedirs(out_folder)

    size_mb = gdb_folder_size_mb(in_gdb)
    log(u"源库: {0}".format(in_gdb))
    log(u"源库大小约: {0:.1f} MB".format(size_mb))
    if size_mb > 1800:
        log(u"警告: 源库超过 1.8 GB, .mdb 上限 2 GB, 很可能转不完, 建议分库或不转栅格")
    if size_mb > 2048:
        log(u"警告: 源库已超过 2 GB, .mdb 一定装不下, 请先分库再转")

    if os.path.exists(out_mdb):
        if overwrite:
            log(u"输出已存在, 按设置删除重建: {0}".format(out_mdb))
            try:
                arcpy.Delete_management(out_mdb)
            except Exception:
                # Delete 失败时直接删文件 (ArcMap 未锁定时可用)
                try:
                    os.remove(out_mdb)
                except Exception as e:
                    raise ValueError(u"无法删除已存在的输出文件, 请先关闭 ArcMap/Access 再试: {0}".format(e))
        else:
            raise ValueError(u"输出已存在, 请换个名字或勾选覆盖: {0}".format(out_mdb))

    arcpy.env.overwriteOutput = True
    arcpy.env.workspace = in_gdb

    log(u"正在创建个人地理数据库: {0}".format(out_mdb))
    arcpy.CreatePersonalGDB_management(out_folder, out_name)
    log(u"空 .mdb 已创建")

    # 1. 域 (必须最先)
    d_ok, d_fail = copy_domains(in_gdb, out_mdb)

    # 2. 要素数据集结构
    create_feature_datasets(in_gdb, out_mdb)

    # 3. 要素类 / 表 / 栅格, 逐个转, 一个失败不中断整库
    ok = fail = skip = 0
    # 失败清单, 最后汇总
    failed_items = []

    # --- 要素类 ---
    log(u"--- 开始转要素类 ---")
    for dirpath, dirnames, filenames in arcpy.da.Walk(in_gdb, datatype='FeatureClass'):
        out_ws = target_workspace(in_gdb, out_mdb, dirpath)
        for fc in filenames:
            src = os.path.join(dirpath, fc)
            try:
                arcpy.FeatureClassToGeodatabase_conversion([src], out_ws)
                cnt = int(arcpy.GetCount_management(src).getOutput(0))
                log(u"成功: {0} ({1} 条)".format(src, cnt))
                ok += 1
            except Exception as e:
                log(u"失败: {0}, 原因: {1}".format(src, e))
                failed_items.append(src)
                fail += 1

    # --- 独立表 ---
    log(u"--- 开始转独立表 ---")
    for dirpath, dirnames, filenames in arcpy.da.Walk(in_gdb, datatype='Table'):
        out_ws = target_workspace(in_gdb, out_mdb, dirpath)
        for tb in filenames:
            src = os.path.join(dirpath, tb)
            try:
                arcpy.TableToGeodatabase_conversion([src], out_ws)
                cnt = int(arcpy.GetCount_management(src).getOutput(0))
                log(u"成功: {0} ({1} 行)".format(src, cnt))
                ok += 1
            except Exception as e:
                log(u"失败: {0}, 原因: {1}".format(src, e))
                failed_items.append(src)
                fail += 1

    # --- 栅格 (可选, 默认不转) ---
    if include_raster:
        log(u"--- 开始转栅格 ---")
        for dirpath, dirnames, filenames in arcpy.da.Walk(in_gdb, datatype='RasterDataset'):
            out_ws = target_workspace(in_gdb, out_mdb, dirpath)
            for rs in filenames:
                src = os.path.join(dirpath, rs)
                try:
                    arcpy.RasterToGeodatabase_conversion([src], out_ws)
                    log(u"成功: {0}".format(src))
                    ok += 1
                except Exception as e:
                    log(u"失败: {0}, 原因: {1}".format(src, e))
                    failed_items.append(src)
                    fail += 1
    else:
        # 只统计, 不转
        try:
            rasters = []
            for dirpath, dirnames, filenames in arcpy.da.Walk(in_gdb, datatype='RasterDataset'):
                rasters.extend(filenames)
            if rasters:
                log(u"跳过栅格 {0} 个 (未勾选转栅格): {1}".format(len(rasters), ", ".join(rasters)))
                skip += len(rasters)
        except Exception:
            pass

    # --- 关系类 (尽力转, 失败只记日志) ---
    log(u"--- 开始转关系类 ---")
    try:
        for dirpath, dirnames, filenames in arcpy.da.Walk(in_gdb, datatype='RelationshipClass'):
            out_ws = target_workspace(in_gdb, out_mdb, dirpath)
            for rc in filenames:
                src = os.path.join(dirpath, rc)
                try:
                    arcpy.Copy_management(src, os.path.join(out_ws, rc))
                    log(u"成功: 关系类 {0}".format(src))
                    ok += 1
                except Exception as e:
                    log(u"关系类跳过: {0}, 原因: {1}".format(src, e))
                    skip += 1
    except Exception as e:
        log(u"关系类遍历失败, 跳过: {0}".format(e))

    # --- 拓扑 / 网络等不支持的类型, 只提示 ---
    for dtype, label in [('Topology', u'拓扑'), ('GeometricNetwork', u'几何网络'),
                         ('NetworkDataset', u'网络数据集'), ('Terrain', u'Terrain')]:
        try:
            items = []
            for dirpath, dirnames, filenames in arcpy.da.Walk(in_gdb, datatype=dtype):
                items.extend(filenames)
            if items:
                log(u"跳过 {0} {1} 个 (.mdb 不支持): {2}".format(label, len(items), ", ".join(items)))
                skip += len(items)
        except Exception:
            pass

    log(u"====== 完成 ======")
    log(u"属性域: 成功 {0} 个, 失败 {1} 个".format(d_ok, d_fail))
    log(u"要素/表/栅格/关系: 成功 {0} 个, 失败 {1} 个, 跳过 {2} 个".format(ok, fail, skip))
    if failed_items:
        log(u"失败清单:")
        for item in failed_items:
            log(u"  - {0}".format(item))
    log(u"输出: {0}".format(out_mdb))

    # 写日志文件
    try:
        log_path = os.path.join(out_folder, os.path.splitext(out_name)[0] + u"_转换日志.txt")
        with open(log_path, 'w') as f:
            f.write(u"\n".join(LOG_LINES).encode('utf-8'))
        log(u"日志已保存: {0}".format(log_path))
    except Exception as e:
        log(u"日志保存失败: {0}".format(e))

    return ok, fail, skip


def run_gui():
    """双击运行时的简易图形界面 (Tkinter, Python 2.7)。"""
    try:
        import Tkinter as tk
        import tkFileDialog
        import tkMessageBox
    except ImportError:
        # 非 Windows / 没有 Tk 时退回命令行交互
        run_cli_interactive()
        return

    root = tk.Tk()
    root.title(u"GDB 转 MDB 小工具 (需 ArcMap)")
    root.geometry("620x480")

    var_in = tk.StringVar()
    var_out = tk.StringVar()
    var_raster = tk.BooleanVar(value=False)
    var_overwrite = tk.BooleanVar(value=False)

    def pick_in():
        p = tkFileDialog.askdirectory(title=u"选择输入 .gdb 文件夹")
        if p:
            var_in.set(p)

    def pick_out():
        p = tkFileDialog.asksaveasfilename(
            title=u"选择输出 .mdb", defaultextension=".mdb",
            filetypes=[(u"个人地理数据库", "*.mdb")])
        if p:
            var_out.set(p)

    def do_run():
        in_gdb = var_in.get().strip()
        out_mdb = var_out.get().strip()
        if not in_gdb or not out_mdb:
            tkMessageBox.showwarning(u"提示", u"请先选输入 .gdb 和输出 .mdb")
            return
        btn_run.config(state=tk.DISABLED)
        txt_log.delete(1.0, tk.END)
        txt_log.insert(tk.END, u"开始转换, 请稍等, 不要关闭窗口...\n")
        root.update()
        try:
            ok, fail, skip = convert_gdb_to_mdb(
                in_gdb, out_mdb,
                include_raster=var_raster.get(),
                overwrite=var_overwrite.get())
            for line in LOG_LINES:
                txt_log.insert(tk.END, line + "\n")
            txt_log.see(tk.END)
            tkMessageBox.showinfo(
                u"完成",
                u"转换完成!\n成功 {0} 个, 失败 {1} 个, 跳过 {2} 个\n输出: {3}".format(ok, fail, skip, out_mdb))
        except Exception as e:
            txt_log.insert(tk.END, u"\n出错: {0}\n{1}".format(e, traceback.format_exc()))
            tkMessageBox.showerror(u"出错", unicode(e))
        finally:
            btn_run.config(state=tk.NORMAL)

    tk.Label(root, text=u"输入 .gdb:").grid(row=0, column=0, sticky="w", padx=8, pady=6)
    tk.Entry(root, textvariable=var_in, width=52).grid(row=0, column=1, padx=4)
    tk.Button(root, text=u"浏览...", command=pick_in).grid(row=0, column=2, padx=8)

    tk.Label(root, text=u"输出 .mdb:").grid(row=1, column=0, sticky="w", padx=8, pady=6)
    tk.Entry(root, textvariable=var_out, width=52).grid(row=1, column=1, padx=4)
    tk.Button(root, text=u"浏览...", command=pick_out).grid(row=1, column=2, padx=8)

    tk.Checkbutton(root, text=u"同时转栅格 (栅格大容易超 2GB, 默认不转)",
                   variable=var_raster).grid(row=2, column=1, sticky="w")
    tk.Checkbutton(root, text=u"覆盖同名输出文件",
                   variable=var_overwrite).grid(row=3, column=1, sticky="w")

    btn_run = tk.Button(root, text=u"开始转换", command=do_run, width=20, height=2)
    btn_run.grid(row=4, column=1, pady=10)

    txt_log = tk.Text(root, height=18, width=76)
    txt_log.grid(row=5, column=0, columnspan=3, padx=8, pady=4)
    txt_log.insert(tk.END, u"提示: 本工具需在装有 ArcMap 的电脑上, 用 ArcMap 自带 Python 运行。\n"
                            u"ArcGIS Pro 不能创建 .mdb, 不要用 Pro 的 Python 打开。\n")
    root.mainloop()


def run_cli_interactive():
    """没有图形界面时的命令行交互。"""
    print(u"=== GDB 转 MDB ===")
    in_gdb = raw_input(u"输入 .gdb 完整路径: ".encode('gbk')).decode('gbk').strip().strip('"')
    out_mdb = raw_input(u"输出 .mdb 完整路径: ".encode('gbk')).decode('gbk').strip().strip('"')
    r = raw_input(u"是否转栅格? (y/N): ").strip().lower()
    o = raw_input(u"覆盖同名文件? (y/N): ").strip().lower()
    convert_gdb_to_mdb(in_gdb, out_mdb, include_raster=(r == 'y'), overwrite=(o == 'y'))


if __name__ == '__main__':
    # 1) ArcToolbox 脚本工具参数优先 (在 ArcMap 里以工具方式运行时有参数)
    #    GetParameterAsText 在工具外运行时会返回空串, 不影响后面分支
    try:
        p_in = arcpy.GetParameterAsText(0)
        p_out = arcpy.GetParameterAsText(1)
    except Exception:
        p_in = p_out = ''
    if p_in and p_out:
        try:
            p_raster = arcpy.GetParameterAsText(2)
            p_over = arcpy.GetParameterAsText(3)
        except Exception:
            p_raster = p_over = ''
        convert_gdb_to_mdb(
            p_in, p_out,
            include_raster=(str(p_raster).lower() in ('true', '1', 'y', 'yes')),
            overwrite=(str(p_over).lower() in ('true', '1', 'y', 'yes')))
        sys.exit(0)

    # 2) 命令行带了两个路径参数
    if len(sys.argv) >= 3:
        include_raster = ('-raster' in sys.argv)
        overwrite = ('-overwrite' in sys.argv)
        convert_gdb_to_mdb(sys.argv[1], sys.argv[2],
                           include_raster=include_raster, overwrite=overwrite)
        sys.exit(0)

    # 3) 什么都没带: 双击打开图形界面
    run_gui()
