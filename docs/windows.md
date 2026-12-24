# Windows x64 CPU 便携测试版

本指南适用于已获得本地测试 ZIP 的用户。测试版未签名，尚未正式发布。请使用可信来源的文件，保留系统的安全检查。

## 解压与试算

将 ZIP 和同名的 `.zip.sha256` 放在同一目录。在该目录打开 PowerShell，运行下方校验命令。若命令报错或两份摘要不符，请停止使用这份文件。

```powershell
$zip = '.\pyCME-0.1.0.dev0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP 校验失败'
}
'ZIP 校验通过'
```

1. 右键 ZIP，选“全部解压”，目标选择一个新目录。保留 `pyCME.exe` 旁边的 `_internal` 子目录和其中的运行库。
2. 双击 `pyCME.exe`，点击“运行仿真”。默认七模项目完成后应显示 81 个样本、80 步。选择“示例 → 固定功率扫频”可运行[完整案例](fixed-power.md)。
3. 用“另存项目”保存当前参数，用“导出 HDF5”保存计算轨迹。拖动滑块后，“导出频谱”写出选定时刻的 CSV。文件名要新建，保存位置请选择程序目录以外的文件夹。取消后可以导出已算出的样本。
4. 关闭程序后可移除解压出的 `pyCME` 文件夹。保留另存的项目和结果。

## 复核程序运行

在解压出的 `pyCME` 目录打开 PowerShell。以下命令会在程序目录旁新建“自检 结果”。如果它已经存在，先改用新的目录名。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\自检 结果"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码 0 且 `report.json` 中的 `status` 为 `passed`，表示七模轨迹已与直接求和参考比较，固定功率扫频已完成取消、重新运行和结果回读。完整扫频应有 641 个采样点、32000 步。取消时保留的样本数会随计算机调度而变化。

退出码 1 时查看报告中的 `error`。退出码 2 时检查参数个数、路径、同名目录和写入权限。若程序未能启动，先核对 ZIP 校验值和解压目录是否完整。排查环境差异时，`BUILD.json` 记录了源码提交、Python 和构建环境，`binaries.json` 记录了本地运行库的相对来源。
