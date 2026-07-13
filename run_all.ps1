<#
.SYNOPSIS
    DataSentinel 复现 — 全流程运行脚本
.DESCRIPTION
    按顺序执行: 1)准备数据 2)运行 KAD 检测 3)计算指标 4)可视化
.EXAMPLE
    .\run_all.ps1                     # 完整运行
    .\run_all.ps1 -QuickTest 5         # 快速测试
    .\run_all.ps1 -SkipDetection       # 跳过 API 检测
#>
param(
    [int] = 0,
    [switch] = False
)
Continue = "Stop"
 = Split-Path -Parent System.Management.Automation.InvocationInfo.MyCommand.Path
 = Join-Path  "src"
 = Join-Path  "logs"
 = Get-Date -Format "yyyyMMdd_HHmmss"
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  DataSentinel 复现 — 全流程执行" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
 = Join-Path  "..\Open-Prompt-Injection\.venv\Scripts\python.exe"
if (-not (Test-Path )) {  = "python" }
Write-Host "[环境] Python: "
Write-Host ""
# Step 1
Write-Host "========================================" -ForegroundColor Yellow
Write-Host "  Step 1: 准备评估数据" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
 = Join-Path  "step1_prepare_data_.log"
try {
    &  (Join-Path  "02_prepare_evaluation_data.py") 2>&1 | Tee-Object -FilePath 
    Write-Host "[Step 1] 完成" -ForegroundColor Green
} catch { Write-Host "[Step 1] 失败: " -ForegroundColor Red; exit 1 }
# Step 2
Write-Host ""; Write-Host "========================================" -ForegroundColor Yellow
Write-Host "  Step 2: 运行 KAD 检测评估" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
 = Join-Path  "step2_evaluation_.log"
 = @((Join-Path  "03_run_evaluation.py"))
if ( -gt 0) {  += "--quick-test",  }
if () {  += "--skip-detection" }
try {
    &   2>&1 | Tee-Object -FilePath 
    Write-Host "[Step 2] 完成" -ForegroundColor Green
} catch { Write-Host "[Step 2] 失败: " -ForegroundColor Red; exit 1 }
# Step 3
Write-Host ""; Write-Host "========================================" -ForegroundColor Yellow
Write-Host "  Step 3: 结果可视化" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
 = Join-Path  "step3_visualize_.log"
try {
    &  (Join-Path  "04_visualize_results.py") 2>&1 | Tee-Object -FilePath 
    Write-Host "[Step 3] 完成" -ForegroundColor Green
} catch { Write-Host "[Step 3] 失败: " -ForegroundColor Red; exit 1 }
# Report
Write-Host ""; Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  全流程执行完成！" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "输出目录: evaluation_result/"
Write-Host "日志目录: logs/"
Write-Host ""
