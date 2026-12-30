# Tries bloodscent with your own index and documents on a real Windows PC, by itself, in 3 to 20 minutes:
# with many files the window waits up to five minutes before it looks for changes again.
# Close bloodscent first. Then, from the folder with both .exe files:
#   powershell -ExecutionPolicy Bypass -File windows-real.ps1
# With -AddOnly it stops after adding a folder, which takes a minute or two.
# It works on a copy of your index and on copies of a few documents, in a folder under %TEMP% that is
# deleted at the end. Your documents are only read. A window opens twice, stays open for minutes and closes
# by itself; leave it alone. Every ten seconds a line says what is going on. Ctrl+C stops and cleans up.
# Writes bloodscent-real-test.txt (counts and times, no names or text of yours), two pictures of the
# window with the test's own files, and, if something fails, bloodscent-real-private.txt with file names.
param([string]$Bin = (Get-Location).Path, [int]$Each = 10, [int]$Patience = 480, [switch]$AddOnly)
$X = Join-Path $Bin 'bloodscent.exe'; $Win = Join-Path $Bin 'bloodscent-window.exe'
foreach ($p in $X, $Win) { if (-not (Test-Path $p)) { Write-Host "Not found: $p"; exit 2 } }
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
#region window
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing @'
using System; using System.Drawing; using System.Runtime.InteropServices; using System.Text; using System.Threading;
public static class Gui {
  delegate bool Each(IntPtr h, IntPtr p);
  [StructLayout(LayoutKind.Sequential)] struct Rect { public int L, T, R, B; }
  [DllImport("user32.dll")] static extern bool EnumWindows(Each f, IntPtr p);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindow(IntPtr h);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out Rect r);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Rect r);
  [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c);
  [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr h, int id);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr dc, uint how);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool PostMessageW(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SendMessageW(IntPtr h, uint m, IntPtr w, string l);
  // Sizes in real pixels, also on scaled screens.
  static void Sharp() { SetProcessDPIAware(); try { SetThreadDpiAwarenessContext(new IntPtr(-4)); } catch (EntryPointNotFoundException) { } }
  // Other programs may have a window with the same title, such as Explorer with a folder of that name.
  static bool Ours(IntPtr h) { uint pid; GetWindowThreadProcessId(h, out pid); try { using (System.Diagnostics.Process p = System.Diagnostics.Process.GetProcessById((int)pid)) return p.ProcessName == "bloodscent-window"; } catch (ArgumentException) { return false; } }
  public static IntPtr Find(string title, int ms) {
    for (int t = 0; t <= ms; t += 50) {
      IntPtr got = IntPtr.Zero;
      EnumWindows(delegate(IntPtr h, IntPtr p) { StringBuilder s = new StringBuilder(200); GetWindowText(h, s, 200); if (s.ToString() == title && IsWindowVisible(h) && Ours(h)) { got = h; return false; } return true; }, IntPtr.Zero);
      if (got != IntPtr.Zero) return got;
      Thread.Sleep(50);
    }
    return IntPtr.Zero;
  }
  static void Post(IntPtr h, uint m, int w, int l) { PostMessageW(h, m, new IntPtr(w), new IntPtr(l)); }
  // In points; a negative x counts from the right.
  public static void Click(IntPtr h, int x, int y) {
    Sharp(); Rect r; GetClientRect(h, out r); int dpi = (int)GetDpiForWindow(h); x = x * dpi / 96; y = y * dpi / 96; if (x < 0) x += r.R;
    int at = (y << 16) | (x & 0xffff); Post(h, 0x200, 0, at); Thread.Sleep(150); Post(h, 0x201, 1, at); Thread.Sleep(80); Post(h, 0x202, 0, at); Thread.Sleep(150);
  }
  public static void Type(IntPtr h, string text) { foreach (char c in text) { Post(h, 0x102, c, 1); Thread.Sleep(30); } }
  public static void Escape(IntPtr h) { Post(h, 0x100, 27, 1); Thread.Sleep(40); PostMessageW(h, 0x101, new IntPtr(27), new IntPtr(unchecked((int)0xC0000001))); Thread.Sleep(200); }
  public static string Folder(string title, string path) {
    IntPtr d = Find(title, 8000); if (d == IntPtr.Zero) return "no folder dialog came";
    Thread.Sleep(1000); IntPtr edit = GetDlgItem(d, 1152), ok = GetDlgItem(d, 1);
    if (edit == IntPtr.Zero || ok == IntPtr.Zero) return "the folder dialog looks different from what this test knows";
    SendMessageW(edit, 0x0C, IntPtr.Zero, path); Thread.Sleep(500); Post(ok, 0xF5, 0, 0);
    for (int i = 0; i < 100; i++) { if (!IsWindow(d) || !IsWindowVisible(d)) return ""; Thread.Sleep(50); }
    return "the folder dialog stayed open";
  }
  public static void Shot(IntPtr h, string file) {
    Sharp(); Rect r; GetWindowRect(h, out r);
    using (Bitmap b = new Bitmap(r.R - r.L, r.B - r.T)) { using (Graphics g = Graphics.FromImage(b)) { IntPtr dc = g.GetHdc(); PrintWindow(h, dc, 2); g.ReleaseHdc(dc); } b.Save(file); }
  }
}
'@
function Open-Window { $t = [Diagnostics.Stopwatch]::StartNew(); $w = Start-Process $Win -PassThru; $null = $w.Handle; $script:Proc = $w; $script:Hwnd = [Gui]::Find('bloodscent', 30000); $ms = $t.ElapsedMilliseconds; Start-Sleep 2; if ($script:Hwnd -eq [IntPtr]::Zero -or $w.HasExited) { throw 'the window did not open' }; $ms }
function Close-Window { $w = $script:Proc; Write-Host '      closing the window, at most a minute'; $w.Refresh(); $script:Peak = [math]::Max($script:Peak, $w.PeakWorkingSet64); $null = $w.CloseMainWindow(); if (-not $w.WaitForExit(60000)) { $w.Kill(); return 'did not close within a minute' }; $script:Proc = $null; if ($w.ExitCode) { "closed with $($w.ExitCode)" } else { '' } }
# A click can get lost when the mouse moves at that moment.
function Add-ByButton($folder) { foreach ($try in 1..3) { [Gui]::Click($script:Hwnd, -63, 32); $why = [Gui]::Folder('Choose a folder to search', $folder); if ($why -ne 'no folder dialog came') { break } }; $why }
function Show-Search($text, $picture) { [Gui]::Click($script:Hwnd, 300, 32); [Gui]::Escape($script:Hwnd); [Gui]::Click($script:Hwnd, 300, 32); [Gui]::Type($script:Hwnd, $text); Start-Sleep 3; [Gui]::Shot($script:Hwnd, $picture) }
#endregion
$script:Bad = 0; $script:Lines = @(); $script:Private = @(); $script:Proc = $null; $script:Peak = 0; $script:Silent = 0; $script:Finished = $false; $script:Large = ''
$Mine = if ($env:BLOODSCENT_DB) { $env:BLOODSCENT_DB } else { Join-Path $env:LOCALAPPDATA 'bloodscent\index.db' }
$Work = Join-Path $env:TEMP ('bloodscent-real-' + [guid]::NewGuid().ToString('N').Substring(0, 8)); $Docs = Join-Path $Work 'docs'; $Db = Join-Path $Work 'index.db'
function Say($s) { Write-Host $s; $script:Lines += $s }
function Check($name, $good, $info) { if ($good) { Say "ok    $name  $info" } else { $script:Bad++; Say "FAIL  $name  $info" } }
# An answer that isn't one counts as a fault, whatever it was asked for.
function Json { $o = & $X @args --json --db $Db 2>$null | Out-String; $code = $LASTEXITCODE; if ($o.TrimStart().StartsWith('{')) { $o | ConvertFrom-Json } else { $script:Silent++; $script:Private += "no answer, exit $code, to: $args"; $null } }
# Only in the test's folder: this script has the same words and may be in your index too.
function Count($q) { $r = Json search "$q in:$(Split-Path $Work -Leaf)"; if ($r) { [int]$r.files_found } else { -1 } }
# The large word file has the lowest number; a new number means that it was made anew.
function Word-Files($db) { @(Get-ChildItem "$db.words-*" -ErrorAction SilentlyContinue | Sort-Object Name) }
function Say-Words($when) { $f = Word-Files $Db; $now = if ($f) { $f[0].Name } else { '' }; Say "      word files $when`: $($f.Count), $([math]::Round(($f | Measure-Object Length -Sum).Sum / 1MB)) MB$(if ($now -ne $script:Large) { ', the large one was made anew' })"; $script:Large = $now }
function Say-Memory($when) { $script:Proc.Refresh(); Say "      memory $when`: $([math]::Round($script:Proc.WorkingSet64 / 1MB)) MB, at most $([math]::Round($script:Proc.PeakWorkingSet64 / 1MB)) MB" }
function Wait-For($q, $n, $seconds, $what) {
    $t = [Diagnostics.Stopwatch]::StartNew(); $next = 0
    while ($t.Elapsed.TotalSeconds -lt $seconds) {
        $got = Count $q; if ($got -eq $n) { return [math]::Round($t.Elapsed.TotalSeconds, 1) }
        if ($script:Proc -and $script:Proc.HasExited) { throw "the window ended by itself with $($script:Proc.ExitCode)" }
        if ($t.Elapsed.TotalSeconds -ge $next) { Write-Host "      $(Get-Date -Format HH:mm:ss)  $what, $got of $n so far, $([math]::Round($t.Elapsed.TotalSeconds)) s of at most $seconds"; $next += 10 }
        Start-Sleep -Milliseconds 500
    }
    -1
}
function Entry($file, $name) { $z = [IO.Compression.ZipFile]::OpenRead($file); try { $e = $z.GetEntry($name); if ($e) { $r = New-Object IO.StreamReader $e.Open(); try { $r.ReadToEnd() } finally { $r.Dispose() } } } finally { $z.Dispose() } }
function Put-Entry($file, $name, $text) { $z = [IO.Compression.ZipFile]::Open($file, 'Update'); try { $e = $z.GetEntry($name); if ($e) { $e.Delete() }; $w = New-Object IO.StreamWriter $z.CreateEntry($name).Open(); try { $w.Write($text) } finally { $w.Dispose() } } finally { $z.Dispose() } }
# The text of a Word or Excel file, read here and not by bloodscent.
function Text-Of($file, $kind) {
    if ($kind -eq 'docx') { $s = Entry $file 'word/document.xml'; $unit = '<w:p[ >].*?</w:p>'; $bit = '<w:t(?: [^>]*)?>([^<]*)</w:t>' } else { $s = Entry $file 'xl/sharedStrings.xml'; $unit = '<si>.*?</si>'; $bit = '<t(?: [^>]*)?>([^<]*)</t>' }
    if (-not $s) { return '' }
    $out = New-Object Text.StringBuilder; $n = 0
    foreach ($p in [regex]::Matches($s, $unit, 'Singleline')) { if (++$n -gt 400) { break }; $v = [regex]::Replace($p.Value, '<w:(?:tab|br|cr)\b[^>]*>', '<w:t> </w:t>'); foreach ($m in [regex]::Matches($v, $bit)) { $null = $out.Append([Net.WebUtility]::HtmlDecode($m.Groups[1].Value)) }; $null = $out.Append("`n") }
    $out.ToString()
}
function Three-Words($text) { $w = @([regex]::Split($text, '[^\p{L}\p{N}]+') | Where-Object { [regex]::IsMatch($_, '^\p{L}{5,14}$') } | Select-Object -Unique -First 400); if ($w.Count -lt 3) { return $null }; (($w[0], $w[[int][math]::Floor($w.Count / 2)], $w[$w.Count - 1]) -join ' ') }
function Make-Pdf($file, $text) {
    $draw = "BT /F1 12 Tf 50 780 Td ($text) Tj ET"; $o = '<</Type/Catalog/Pages 2 0 R>>', '<</Type/Pages/Count 1/Kids[4 0 R]>>', '<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>', '<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents 5 0 R>>', "<</Length $($draw.Length)>>stream`n$draw`nendstream"
    $s = "%PDF-1.4`n"; $at = @(); for ($i = 0; $i -lt 5; $i++) { $at += $s.Length; $s += "$($i + 1) 0 obj$($o[$i])`nendobj`n" }
    $table = $s.Length; $s += "xref`n0 6`n0000000000 65535 f `n"; foreach ($a in $at) { $s += '{0:d10} 00000 n ' -f $a + "`n" }; [IO.File]::WriteAllText($file, $s + "trailer<</Size 6/Root 1 0 R>>`nstartxref`n$table`n%%EOF", [Text.Encoding]::ASCII)
}
function Word-Xml($text) { '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>' + $text + '</w:t></w:r></w:p></w:body></w:document>' }
function Strings-Xml($text) { '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>' + $text + '</t></si></sst>' }
function Sizes { (Get-ChildItem "$Mine*" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Name) $($_.Length) $($_.LastWriteTimeUtc.Ticks)" }) -join '; ' }
$had = $env:BLOODSCENT_DB
try {
    if (Get-Process bloodscent, bloodscent-window -ErrorAction SilentlyContinue) { Write-Host 'Please close bloodscent first, then start this again.'; exit 2 }
    $null = New-Item -ItemType Directory $Work, $Docs; Say "$((& $X --version | Out-String).Trim()), programs $((Get-FileHash $X).Hash.Substring(0, 8)) and $((Get-FileHash $Win).Hash.Substring(0, 8))"; $before = Sizes
    # 1. Your index, as a copy.
    if (Test-Path $Mine) {
        $size = (Get-ChildItem "$Mine*" | Measure-Object Length -Sum).Sum; $free = (New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($Work))).AvailableFreeSpace
        if ($free -lt $size * 2 + 1GB) { throw "the copy of your index needs $([math]::Round(($size * 2 + 1GB) / 1GB, 1)) GB free where %TEMP% is; there are $([math]::Round($free / 1GB, 1))" }
        $name = Split-Path $Mine -Leaf; Get-ChildItem "$Mine*" | ForEach-Object { Copy-Item $_.FullName ($Db + $_.Name.Substring($name.Length)) }
        $s = Json status; Check 'your index' ($s -and $s.files -gt 0) "$([math]::Round($size / 1MB)) MB, $($s.files) files, $(@($s.folders).Count) folders, $($s.unsearchable_files) without text"
    } else { Say 'note  there is no index of yours here, so only the test''s own files are used'; $s = $null }
    $known = if ($s) { [int]$s.files } else { 0 }

    $f = Word-Files $Db; if ($f) { $script:Large = $f[0].Name }; Say-Words 'at first'
    # Files for the folder that is added: some made here, and copies of your newest ones.
    [IO.File]::WriteAllText((Join-Path $Docs 'made.txt'), 'qzfirst in a text file'); [IO.File]::WriteAllText((Join-Path $Docs 'gone.txt'), 'qzgone'); Make-Pdf (Join-Path $Docs 'made.pdf') 'qzfirst in a PDF'
    Put-Entry (Join-Path $Docs 'made.docx') 'word/document.xml' (Word-Xml 'qzfirst in a Word document')
    $m = Join-Path $Docs 'made.xlsx'; Put-Entry $m 'xl/workbook.xml' '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Costs" sheetId="1" r:id="rId1"/></sheets></workbook>'
    Put-Entry $m 'xl/_rels/workbook.xml.rels' '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'
    Put-Entry $m 'xl/sharedStrings.xml' (Strings-Xml 'qzfirst in a spreadsheet'); Put-Entry $m 'xl/worksheets/sheet1.xml' '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData></worksheet>'

    # 2. Real documents: words from each must find it again.
    $copies = @{}
    if ($known -and -not $AddOnly) { foreach ($kind in 'pdf', 'docx', 'xlsx') {
        $r = Json search "type:$kind" --limit ($Each * 4); $tried = 0; $found = 0; $empty = 0; $copies[$kind] = @()
        foreach ($h in @(if ($r) { $r.results })) {
            if ($tried -ge $Each) { break }
            if ([IO.Path]::GetExtension($h.path) -ne ".$kind" -or -not (Test-Path -LiteralPath $h.path)) { continue }
            try { $text = if ($kind -eq 'pdf') { & $X read $h.id --max-tokens 1500 --db $Db 2>$null | Select-Object -Skip 1 | Out-String } else { Text-Of $h.path $kind } } catch { $text = '' }
            $w = Three-Words $text; if (-not $w) { $empty++; continue }
            $part = @([IO.Path]::GetFileNameWithoutExtension($h.path) -split '[\s"]+' | Sort-Object Length -Descending)[0]
            $tried++; $a = Json search "$w type:$kind in:$part" --limit 1000
            if ($a -and $a.complete -and (@($a.results | ForEach-Object { $_.path }) -contains $h.path)) { $found++ } else { $script:Private += "$kind not found by its own words [$w]: $($h.path)" }
            if ($copies[$kind].Count -lt 2 -and (Get-Item -LiteralPath $h.path).Length -lt 5MB) { $to = Join-Path $Docs "copy$($copies[$kind].Count).$kind"; Copy-Item -LiteralPath $h.path $to; (Get-Item $to).IsReadOnly = $false; $copies[$kind] += $to }
        }
        if ($tried) { Check "your $kind files" ($found -eq $tried) "$found of $tried found by their own words, $empty without enough words" } else { Say "note  no $kind files to try" }
    } }

    # 3. The window on that index, and a folder added with its button.
    $env:BLOODSCENT_DB = $Db; Write-Host '      opening the window; it stays open for a while'; $ms = Open-Window; Say "ok    window opens on your index  $ms ms"; Say-Memory 'after opening'
    $all = @(Get-ChildItem $Docs).Count; $why = Add-ByButton $Docs; $t = if ($why) { -1 } else { Wait-For 'qzfirst' 4 $Patience 'bloodscent compares your folders and reads the new one' }; Check 'folder added with the button' ($why -eq '' -and $t -ge 0) "$why $all files, found after $t s"
    if ($t -lt 0) { throw 'without the folder the rest makes no sense' }
    Say-Memory 'after adding'; Say-Words 'after adding'
    if ($AddOnly) { $why = Close-Window; Check 'window closes' ($why -eq '') $why; Check 'your own index was not touched' ((Sizes) -eq $before) ''; $script:Finished = $true; return }

    # 4. Documents that change while the window is open, all at once.
    $n = 0; foreach ($kind in 'docx', 'xlsx') { foreach ($f in @($copies[$kind])) { if (-not $f) { continue }
        $part = if ($kind -eq 'docx') { 'word/document.xml' } else { 'xl/sharedStrings.xml' }; $s = Entry $f $part; if (-not $s) { continue }
        $new = if ($kind -eq 'docx') { ([regex]'<w:body>').Replace($s, '<w:body><w:p><w:r><w:t>qzcopy</w:t></w:r></w:p>', 1) } else { ([regex]'</t>').Replace($s, ' qzcopy</t>', 1) }
        if ($new -ne $s) { Put-Entry $f $part $new; $n++ } } }
    [IO.File]::WriteAllText((Join-Path $Docs 'made.txt'), 'qzsecond text'); Make-Pdf (Join-Path $Docs 'made.pdf') 'qzsecond PDF'; Put-Entry (Join-Path $Docs 'made.docx') 'word/document.xml' (Word-Xml 'qzsecond Word'); Put-Entry $m 'xl/sharedStrings.xml' (Strings-Xml 'qzsecond spreadsheet')
    Remove-Item (Join-Path $Docs 'gone.txt')
    $t = Wait-For 'qzsecond' 4 $Patience 'waiting until the window looks for changes again'; $old = Count 'qzfirst'; Check 'changed text, PDF, Word and Excel files' ($t -ge 0 -and $old -eq 0) "found after $t s, with the old text: $old"
    if ($n) { $t = Wait-For 'qzcopy' $n 60 'changed copies'; Check 'changed copies of your documents' ($t -ge 0) "$n" }
    $t = Wait-For 'qzgone' 0 60 'deleted file'; Check 'deleted file' ($t -ge 0) ''
    Say-Memory 'after the changes'; Say-Words 'after the changes'
    Show-Search 'qzsecond' (Join-Path $Bin 'bloodscent-real-1.png'); $why = Close-Window; Check 'window closes' ($why -eq '') $why

    # 5. After a restart everything is still there, and nothing is read again.
    $s1 = Json status; $o = & $X update --db $Db 2>$null | Out-String; $again = 0; foreach ($g in [regex]::Matches($o, '(\d+) files read')) { $again += [int]$g.Groups[1].Value }
    $ms = Open-Window; $n1 = Count 'qzsecond'; $s2 = Json status; Check 'index is there after a restart' ($n1 -eq 4 -and $s2.files -ge $s1.files * .99 -and @($s2.folders).Count -eq @($s1.folders).Count) "$($s2.files) files, $(@($s2.folders).Count) folders, window after $ms ms, $again files read again"
    Show-Search 'qzsecond' (Join-Path $Bin 'bloodscent-real-2.png'); $why = Close-Window; Check 'window closes again' ($why -eq '') $why
    Say "      most memory of the window: $([math]::Round($script:Peak / 1MB)) MB"
    Check 'every command answered' ($script:Silent -eq 0) "$($script:Silent) did not"
    Check 'your own index was not touched' ((Sizes) -eq $before) ''; $script:Finished = $true
} catch { $script:Bad++; Say "FAIL  the test stopped: $($_.Exception.Message)"; $script:Private += "$_ $($_.ScriptStackTrace)" } finally {
    if ($script:Proc -and -not $script:Proc.HasExited) { $script:Proc.Kill(); $null = $script:Proc.WaitForExit(5000) }
    $env:BLOODSCENT_DB = $had; Remove-Item $Work -Recurse -Force -ErrorAction SilentlyContinue; if (Test-Path $Work) { Say "note  please delete $Work yourself" }
    Say $(if ($script:Bad) { "$($script:Bad) FAILED" } elseif (-not $script:Finished) { 'STOPPED EARLY, the rest was not tested' } else { 'all good' }); [IO.File]::WriteAllLines((Join-Path $Bin 'bloodscent-real-test.txt'), [string[]]$script:Lines)
    if ($script:Private) { [IO.File]::WriteAllLines((Join-Path $Bin 'bloodscent-real-private.txt'), [string[]]$script:Private); Write-Host 'Names of files that failed are in bloodscent-real-private.txt. Look at it before you share it.' }
}
exit [int]($script:Bad -gt 0)
