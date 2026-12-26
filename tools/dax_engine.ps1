# Runs DAX on a temporary copy of the model, in the Analysis Services engine that comes with Power BI Desktop. Desktop itself stays closed.
# Data is read from the pbi views with Windows authentication. The project files are only read. Called by tools/check_expected.py.
param([string]$Job)
$ErrorActionPreference = 'Stop'
$bin = 'C:\Program Files\Microsoft Power BI Desktop\bin'
[Reflection.Assembly]::LoadFrom("$bin\Microsoft.PowerBI.Tabular.dll") | Out-Null
[Reflection.Assembly]::LoadFrom("$bin\Microsoft.PowerBI.AdomdClient.dll") | Out-Null
$spec = Get-Content $Job -Raw -Encoding UTF8 | ConvertFrom-Json
$work = Join-Path $spec.work ([guid]::NewGuid().ToString('N'))
'Data', 'Log', 'Temp' | ForEach-Object { New-Item -ItemType Directory -Force "$work\$_" | Out-Null }
@"
<ConfigurationSettings><DataDir>$work\Data</DataDir><LogDir>$work\Log</LogDir><TempDir>$work\Temp</TempDir><BackupDir>$work\Data</BackupDir><CrashReportsFolder>$work\Log</CrashReportsFolder>
<AllowedBrowsingFolders>$work\Data</AllowedBrowsingFolders><Port>0</Port><DeploymentMode>1</DeploymentMode><Language>2057</Language><RecoveryModel>1</RecoveryModel><PrivateProcess>$PID</PrivateProcess>
<InstanceVisible>0</InstanceVisible><Feature><ManagedCodeEnabled>1</ManagedCodeEnabled><DataSourceReferenceEnabled>2</DataSourceReferenceEnabled><EnableMDQV3>1</EnableMDQV3><VisualCalculations>1</VisualCalculations></Feature><Network><ListenOnlyOnLocalConnections>1</ListenOnlyOnLocalConnections></Network></ConfigurationSettings>
"@ | Out-File "$work\Data\msmdsrv.ini" -Encoding utf8
$engine = Start-Process "$bin\msmdsrv.exe" -ArgumentList '-c', '-n', 'uk_naira_check', '-s', "`"$work\Data`"" -PassThru -WindowStyle Hidden
$out = @{ results = @(); models = @{} }
try {
    $portFile = "$work\Temp\msmdsrv.port.txt"
    for ($i = 0; $i -lt 60 -and -not (Test-Path $portFile) -and -not (Test-Path "$work\Data\msmdsrv.port.txt"); $i++) { Start-Sleep -Milliseconds 500 }
    if (-not (Test-Path $portFile)) { $portFile = "$work\Data\msmdsrv.port.txt" }
    $port = [regex]::Replace([IO.File]::ReadAllText($portFile, [Text.Encoding]::Unicode), '\D', '')
    $server = New-Object Microsoft.AnalysisServices.Tabular.Server
    $server.Connect("Data Source=localhost:$port")
    foreach ($model in $spec.models) {
        $db = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder($spec.folder)
        $db.Name = $model.name; $db.ID = $model.name
        $out.models[$model.name] = @{ tables = $db.Model.Tables.Count; measures = $db.Model.Tables['_Measures'].Measures.Count }
        $db.Model.DefaultPowerBIDataSourceVersion = [Microsoft.AnalysisServices.Tabular.PowerBIDataSourceVersion]::PowerBI_V1
        $source = New-Object Microsoft.AnalysisServices.Tabular.ProviderDataSource
        $source.Name = 'sql'
        $source.ConnectionString = 'Provider=MSOLEDBSQL;Data Source=localhost\SQLEXPRESS;Initial Catalog=uk_lagos;Integrated Security=SSPI'
        $source.ImpersonationMode = [Microsoft.AnalysisServices.Tabular.ImpersonationMode]::ImpersonateServiceAccount
        $db.Model.DataSources.Add($source)
        $db.Model.Expressions.Clear()
        foreach ($table in $db.Model.Tables) {
            $series = if ($model.sliders) { $model.sliders.PSObject.Properties[$table.Name] }
            if ($series) { $table.Partitions[0].Source.Expression = $series.Value }
            $query = $model.sql.PSObject.Properties[$table.Name]
            if ($query) {
                $part = New-Object Microsoft.AnalysisServices.Tabular.QueryPartitionSource
                $part.DataSource = $source; $part.Query = $query.Value
                $table.Partitions[0].Source = $part
                foreach ($c in $table.Columns) { if ($c -is [Microsoft.AnalysisServices.Tabular.DataColumn]) { $c.SourceColumn = $c.Name } }
            }
        }
        $server.Databases.Add($db)
        $db.Update([Microsoft.AnalysisServices.UpdateOptions]::ExpandFull)
        $db.Model.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
        $db.Model.SaveChanges() | Out-Null
        $errors = @()
        foreach ($x in $db.Model.Tables['_Measures'].Measures) { if ($x.ErrorMessage) { $errors += "$($x.Name): $($x.ErrorMessage)" } }
        $out.models[$model.name].errors = $errors
        $c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=localhost:$port;Catalog=$($model.name)"
        $c.Open()
        foreach ($query in $model.queries) {
            $row = @{ model = $model.name; id = $query.id }
            $watch = [Diagnostics.Stopwatch]::StartNew()
            try {
                $cmd = $c.CreateCommand(); $cmd.CommandText = $query.dax
                $r = $cmd.ExecuteReader(); $rows = @()
                while ($r.Read()) { $v = @(); for ($k = 0; $k -lt $r.FieldCount; $k++) { $x = $r.GetValue($k); if ($x -is [DateTime]) { $x = $x.ToString('yyyy-MM-dd') }; $v += $x }; $rows += , $v }
                $r.Close(); $row.rows = $rows
            } catch { $row.error = $_.Exception.Message }
            $row.ms = $watch.ElapsedMilliseconds
            $out.results += $row
        }
        $c.Close()
    }
    $server.Disconnect()
} catch { $out.fatal = $_.Exception.ToString() }
finally {
    if (-not $engine.HasExited) { Stop-Process -Id $engine.Id -Force; $engine.WaitForExit(10000) | Out-Null }
    Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
}
$out | ConvertTo-Json -Depth 8 -Compress | Out-File $spec.out -Encoding utf8
