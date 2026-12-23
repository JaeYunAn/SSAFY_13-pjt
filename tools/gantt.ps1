<#
품자 간트차트 도구 (Windows와 Excel 필요). 프로젝트 맨 위 폴더에서 실행한다.

진행 상황 보기
  powershell -ExecutionPolicy Bypass -File tools\gantt.ps1

진행률 바꾸기 (상태는 진행률에 맞춰 자동으로 바뀐다)
  powershell -ExecutionPolicy Bypass -File tools\gantt.ps1 -Wbs 2.2 -Progress 50

상태, 담당자, 날짜, 선행 작업 바꾸기
  powershell -ExecutionPolicy Bypass -File tools\gantt.ps1 -Wbs 2.2 -Status "주의" -End 2026-12-14

작업 추가하기
  powershell -ExecutionPolicy Bypass -File tools\gantt.ps1 -Wbs 2.8 -Task "작업 이름" -Owner 안재윤 -Start 2026-12-12 -End 2026-12-13

엑셀을 직접 고친 뒤 기획서의 간트차트 그림만 맞추기
  powershell -ExecutionPolicy Bypass -File tools\gantt.ps1 -Sync

이 파일은 UTF-8(BOM)로 저장해야 한글이 깨지지 않는다.
#>
param(
    [string]$Wbs,
    [string]$Task,
    [string]$Owner,
    [string]$Start,
    [string]$End,
    [string]$Needs,
    [ValidateRange(0, 100)][int]$Progress,
    [ValidateSet('시작 전', '진행 중', '주의', '지연', '완료')][string]$Status,
    [switch]$Sync
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if ($PSVersionTable.PSVersion.Major -ne 5) {
    throw 'pwsh 대신 powershell 명령으로 실행하세요.'
}

# 기획서에서 간트차트 그림을 찾을 때 쓰는 대체 텍스트
$PictureName = '프로젝트 WBS와 간트차트'
$FirstRow = 10
$root = Split-Path $PSScriptRoot
# 간트차트와 기획서는 산출물 폴더(산출물/기획설계)에 있다.
$PlanFolder = Join-Path $root '산출물'

function Find-ProjectFile([string]$filter) {
    $file = Get-ChildItem -LiteralPath $PlanFolder -Filter $filter -Recurse | Where-Object { $_.Name -notlike '~$*' } | Select-Object -First 1
    if (-not $file) { throw "$filter 파일을 찾을 수 없습니다." }
    $file.FullName
}

function Assert-FileClosed([string]$path) {
    try { [IO.File]::Open($path, 'Open', 'ReadWrite', 'None').Close() }
    catch { throw "$(Split-Path $path -Leaf) 파일이 열려 있습니다. 닫고 다시 실행하세요." }
}

function Use-GanttSheet([string]$path, [bool]$readOnly, [scriptblock]$action) {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    try {
        $book = $excel.Workbooks.Open($path, 0, $readOnly)
        $sheet = $book.Worksheets | Where-Object { $_.Name -like '*간트 차트*' } | Select-Object -First 1
        & $action $sheet $book
        $book.Close($false)
    }
    finally {
        $excel.Quit()
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
    }
}

function Get-GanttTask($sheet) {
    foreach ($row in $FirstRow..($FirstRow + 100)) {
        $number = [string]$sheet.Cells.Item($row, 1).Text
        if ($number -match '^\d+\.\d+$' -and $number -notmatch '\.0$') {
            [pscustomobject]@{
                Row      = $row
                Wbs      = $number
                Task     = [string]$sheet.Cells.Item($row, 2).Text
                Owner    = [string]$sheet.Cells.Item($row, 3).Text
                Start    = [DateTime]::FromOADate($sheet.Cells.Item($row, 4).Value2)
                End      = [DateTime]::FromOADate($sheet.Cells.Item($row, 5).Value2)
                Progress = [int][Math]::Round(100 * $sheet.Cells.Item($row, 7).Value2)
                Status   = [string]$sheet.Cells.Item($row, 8).Text
                Needs    = [string]$sheet.Cells.Item($row, 9).Text
            }
        }
    }
}

function Format-GanttTask($item) {
    '  {0} {1} | {2} | {3:MM-dd}~{4:MM-dd} | {5}% {6}' -f $item.Wbs, $item.Task, $item.Owner, $item.Start, $item.End, $item.Progress, $item.Status
}

function Show-Gantt([string]$xlsx) {
    $tasks = @(Use-GanttSheet $xlsx $true { param($sheet) Get-GanttTask $sheet })
    $today = (Get-Date).Date
    $done = @($tasks | Where-Object { $_.Status -eq '완료' })
    $open = @($tasks | Where-Object { $_.Status -ne '완료' })
    $late = @($open | Where-Object { $_.End -lt $today })
    $now = @($open | Where-Object { $_.End -ge $today -and ($_.Status -ne '시작 전' -or $_.Start -le $today) })
    $next = @($open | Where-Object { $_.Status -eq '시작 전' -and $_.Start -gt $today } | Sort-Object Start | Select-Object -First 4)
    $average = [Math]::Round(($tasks | Measure-Object Progress -Average).Average)

    "품자 진행 상황 ({0:yyyy-MM-dd})" -f $today
    "전체 $($tasks.Count)개 중 $($done.Count)개 완료, 평균 진행률 $average%"
    ''
    '[늦은 작업]'
    if ($late) { $late | ForEach-Object { Format-GanttTask $_ } } else { '  없음' }
    '[지금 하는 작업]'
    if ($now) { $now | ForEach-Object { Format-GanttTask $_ } } else { '  없음' }
    '[다음 작업]'
    if ($next) { $next | ForEach-Object { Format-GanttTask $_ } } else { '  없음' }
    '[전체 작업]'
    $tasks | ForEach-Object { Format-GanttTask $_ }
}

function Set-GanttTask([string]$xlsx, $change) {
    Assert-FileClosed $xlsx
    Use-GanttSheet $xlsx $false {
        param($sheet, $book)
        $tasks = @(Get-GanttTask $sheet)
        $item = $tasks | Where-Object { $_.Wbs -eq $change.Wbs } | Select-Object -First 1

        if ($item) {
            $row = $item.Row
        }
        else {
            foreach ($key in 'Task', 'Owner', 'Start', 'End') {
                if (-not $change.ContainsKey($key)) { throw "$($change.Wbs) 작업이 없습니다. 새로 추가하려면 -Task, -Owner, -Start, -End를 모두 적으세요." }
            }
            $phase = $change.Wbs.Split('.')[0]
            $last = $tasks | Where-Object { $_.Wbs.Split('.')[0] -eq $phase } | Select-Object -Last 1
            if (-not $last) { throw "$($change.Wbs)를 넣을 단계($phase.0)가 없습니다." }
            $row = $last.Row + 1
            [void]$sheet.Rows.Item($row).Insert(-4121, 0)
            $sheet.Rows.Item($row).RowHeight = $sheet.Rows.Item($row - 1).RowHeight
            $sheet.Range("A$row").NumberFormat = '@'
            $sheet.Range("I$row").NumberFormat = '@'
            $sheet.Range("A$row").Value2 = $change.Wbs
            $sheet.Range("F$row").Formula = "=IF(AND(D$row<>`"`",E$row<>`"`"),E$row-D$row+1,`"`")"
            if (-not $change.ContainsKey('Progress')) { $change.Progress = 0 }
        }

        if ($change.ContainsKey('Task')) { $sheet.Range("B$row").Value2 = $change.Task }
        if ($change.ContainsKey('Owner')) { $sheet.Range("C$row").Value2 = $change.Owner }
        if ($change.ContainsKey('Needs')) { $sheet.Range("I$row").Value2 = $change.Needs }
        # 날짜는 프로젝트 시작일(B5)에서 며칠 뒤인지로 저장한다. 시작일을 바꾸면 모두 함께 바뀐다.
        $first = [DateTime]::FromOADate($sheet.Range('B5').Value2)
        foreach ($pair in @('Start', 'D'), @('End', 'E')) {
            if ($change.ContainsKey($pair[0])) {
                $days = ([DateTime]::ParseExact($change[$pair[0]], 'yyyy-MM-dd', $null) - $first).Days
                if ($days -lt 0 -or $days -gt 13) { throw "날짜 $($change[$pair[0]])가 프로젝트 기간(14일)을 벗어났습니다." }
                $sheet.Range("$($pair[1])$row").Formula = '=$B$5+' + $days
            }
        }
        if ($sheet.Range("E$row").Value2 -lt $sheet.Range("D$row").Value2) { throw '종료일이 시작일보다 빠릅니다.' }

        if ($change.ContainsKey('Progress') -and -not $change.ContainsKey('Status')) {
            $current = $sheet.Range("H$row").Text
            if ($change.Progress -eq 100) { $change.Status = '완료' }
            elseif ($change.Progress -eq 0) { $change.Status = '시작 전' }
            elseif ($current -notin '주의', '지연') { $change.Status = '진행 중' }
        }
        if ($change.Status -eq '완료') { $change.Progress = 100 }
        if ($change.ContainsKey('Progress')) { $sheet.Range("G$row").Value2 = [double]($change.Progress / 100) }
        if ($change.ContainsKey('Status')) { $sheet.Range("H$row").Value2 = $change.Status }

        $sheet.Application.CalculateFull()
        $book.Save()
        '간트차트를 고쳤습니다.'
        Format-GanttTask (Get-GanttTask $sheet | Where-Object { $_.Row -eq $row })
    }
}

function Export-GanttPicture([string]$xlsx, [string]$folder) {
    $pdf = Join-Path $folder 'gantt.pdf'
    Use-GanttSheet $xlsx $true {
        param($sheet)
        $lastRow = (Get-GanttTask $sheet | Select-Object -Last 1).Row
        $page = $sheet.PageSetup
        $page.Orientation = 2
        $page.Zoom = $false
        $page.FitToPagesWide = 1
        $page.FitToPagesTall = 1
        $page.PrintArea = '$A$1:$W$' + $lastRow
        $sheet.ExportAsFixedFormat(0, $pdf)
    } | Out-Null

    # PDF 첫 쪽을 그림으로 바꾼다 (Windows 기본 기능 사용)
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    [void][Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
    [void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
    [void][Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
    $asTask = [WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
    $forResult = $asTask | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
    $forAction = $asTask | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' } | Select-Object -First 1
    function Wait-Result($operation, $type) {
        $waiting = $forResult.MakeGenericMethod($type).Invoke($null, @($operation))
        [void]$waiting.Wait(-1)
        $waiting.Result
    }
    $file = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdf)) ([Windows.Storage.StorageFile])
    $document = Wait-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
    $pdfPage = $document.GetPage(0)
    $memory = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
    $options = New-Object Windows.Data.Pdf.PdfPageRenderOptions
    $options.DestinationWidth = 2600
    [void]$forAction.Invoke($null, @($pdfPage.RenderToStreamAsync($memory, $options))).Wait(-1)
    $rawPath = Join-Path $folder 'raw.png'
    $reader = [IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($memory.GetInputStreamAt(0))
    $writer = [IO.File]::Create($rawPath)
    $reader.CopyTo($writer)
    $writer.Close()
    $reader.Close()
    $pdfPage.Dispose()

    # 바깥 흰 여백을 잘라 낸다
    Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class GanttPicture {
    public static Size Crop(string source, string target, int pad) {
        using (var raw = new Bitmap(source))
        using (var image = raw.Clone(new Rectangle(0, 0, raw.Width, raw.Height), PixelFormat.Format32bppArgb)) {
            int w = image.Width, h = image.Height;
            var data = image.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var pixels = new int[w * h];
            Marshal.Copy(data.Scan0, pixels, 0, pixels.Length);
            image.UnlockBits(data);
            int left = w, top = h, right = 0, bottom = 0;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                    if ((pixels[y * w + x] & 0xFFFFFF) != 0xFFFFFF) {
                        left = Math.Min(left, x); right = Math.Max(right, x);
                        top = Math.Min(top, y); bottom = Math.Max(bottom, y);
                    }
            left = Math.Max(0, left - pad); top = Math.Max(0, top - pad);
            right = Math.Min(w - 1, right + pad); bottom = Math.Min(h - 1, bottom + pad);
            var box = new Rectangle(left, top, right - left + 1, bottom - top + 1);
            using (var cropped = image.Clone(box, PixelFormat.Format24bppRgb)) cropped.Save(target, ImageFormat.Png);
            return box.Size;
        }
    }
}
'@
    $picture = Join-Path $folder 'gantt.png'
    $size = [GanttPicture]::Crop($rawPath, $picture, 8)
    [pscustomobject]@{ Path = $picture; Width = $size.Width; Height = $size.Height }
}

function Sync-PlanPicture([string]$xlsx, [string]$docx) {
    Assert-FileClosed $docx
    $folder = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid())
    [void](New-Item -ItemType Directory $folder)
    try {
        $picture = Export-GanttPicture $xlsx $folder
        Add-Type -AssemblyName System.IO.Compression
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $copy = Join-Path $folder 'plan.docx'
        Copy-Item -LiteralPath $docx $copy
        $zip = [IO.Compression.ZipFile]::Open($copy, 'Update')
        try {
            function Read-Part([string]$name) {
                $reader = New-Object IO.StreamReader($zip.GetEntry($name).Open(), [Text.Encoding]::UTF8)
                $reader.ReadToEnd()
                $reader.Close()
            }
            function Write-Part([string]$name, [byte[]]$bytes) {
                $zip.GetEntry($name).Delete()
                $stream = $zip.CreateEntry($name).Open()
                $stream.Write($bytes, 0, $bytes.Length)
                $stream.Close()
            }
            $xml = Read-Part 'word/document.xml'
            $drawing = [regex]::Matches($xml, '(?s)<w:drawing>.*?</w:drawing>') | Where-Object { $_.Value.Contains("descr=`"$PictureName`"") } | Select-Object -First 1
            if (-not $drawing) { throw "기획서에서 '$PictureName' 그림을 찾을 수 없습니다." }
            $id = [regex]::Match($drawing.Value, 'r:embed="([^"]+)"').Groups[1].Value
            $link = [regex]::Matches((Read-Part 'word/_rels/document.xml.rels'), '<Relationship [^>]*>') | Where-Object { $_.Value.Contains("Id=`"$id`"") } | Select-Object -First 1
            $target = [regex]::Match($link.Value, 'Target="([^"]+)"').Groups[1].Value

            # 그림 너비는 그대로 두고 높이만 새 그림 비율에 맞춘다
            $width = [long][regex]::Match($drawing.Value, '<wp:extent cx="(\d+)"').Groups[1].Value
            $height = [long]($width * $picture.Height / $picture.Width)
            $resized = [regex]::Replace($drawing.Value, '<(wp:extent|a:ext) cx="\d+" cy="\d+"', "<`$1 cx=`"$width`" cy=`"$height`"")
            $xml = $xml.Remove($drawing.Index, $drawing.Length).Insert($drawing.Index, $resized)

            Write-Part 'word/document.xml' ([Text.Encoding]::UTF8.GetBytes($xml))
            Write-Part "word/$target" ([IO.File]::ReadAllBytes($picture.Path))
        }
        finally { $zip.Dispose() }
        Copy-Item -LiteralPath $copy $docx -Force
        '기획서의 간트차트 그림을 최신으로 바꿨습니다.'
    }
    finally { Remove-Item -LiteralPath $folder -Recurse -Force }
}

try {
    $xlsx = Find-ProjectFile '*간트차트.xlsx'
    $change = @{}
    foreach ($key in 'Wbs', 'Task', 'Owner', 'Start', 'End', 'Needs', 'Progress', 'Status') {
        if ($PSBoundParameters.ContainsKey($key)) { $change[$key] = $PSBoundParameters[$key] }
    }

    if ($change.Count -gt 0 -or $Sync) {
        $docx = Find-ProjectFile '*품자.docx'
        Assert-FileClosed $docx
        if ($change.Count -gt 0) {
            if (-not $Wbs) { throw '고칠 작업 번호를 -Wbs로 적으세요. 예: -Wbs 2.2' }
            Set-GanttTask $xlsx $change
        }
        Sync-PlanPicture $xlsx $docx
    }
    else {
        Show-Gantt $xlsx
    }
}
catch {
    "오류: $($_.Exception.Message)"
    exit 1
}
