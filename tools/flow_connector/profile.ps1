param([Parameter(Mandatory, Position=0)][ValidateSet('video','music')][string]$Kind)
$ErrorActionPreference = 'Stop'

if ($Kind -eq 'video') {
    $port = 9333
    $profile = Join-Path $env:USERPROFILE '.flow-mcp\chrome-profile'
} else {
    $port = 9334
    $profile = Join-Path $env:USERPROFILE '.flow-music-mcp\chrome-profile'
}
$listeners = @(Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq $port)
if ($listeners.Count -eq 0) {
    'closed'
    exit 0
}
$chromePaths = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) |
    Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Google\Chrome\Application\chrome.exe' }

# Parse quoted switches with the Windows argv parser; a URL or title can contain switch-like text.
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class FlowProcessArguments {
    [DllImport("shell32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr CommandLineToArgvW(string command, out int count);
    [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr memory);
    public static string[] Parse(string command) {
        int count;
        IntPtr ptr = CommandLineToArgvW(command, out count);
        if (ptr == IntPtr.Zero) throw new InvalidOperationException("Could not parse Chrome arguments");
        try {
            var argv = new string[count];
            for (int i = 0; i < count; i++)
                argv[i] = Marshal.PtrToStringUni(Marshal.ReadIntPtr(ptr, i * IntPtr.Size));
            return argv;
        } finally { LocalFree(ptr); }
    }
}
'@
foreach ($listener in $listeners) {
    if (![Net.IPAddress]::IsLoopback([Net.IPAddress]::Parse($listener.LocalAddress))) {
        throw "Port $port has a non-loopback listener"
    }
    $owner = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
    if ($chromePaths -notcontains $owner.ExecutablePath -or !$owner.CommandLine) {
        throw "Port $port is not owned by a recognized Chrome installation"
    }
    $arguments = [FlowProcessArguments]::Parse($owner.CommandLine)
    $dirs = @($arguments -imatch '^--user-data-dir(?:=|$)')
    $ports = @($arguments -imatch '^--remote-debugging-port(?:=|$)')
    if ($dirs.Count -ne 1 -or $dirs[0] -ine "--user-data-dir=$profile" -or
        $ports.Count -ne 1 -or $ports[0] -ine "--remote-debugging-port=$port") {
        throw "Port $port does not match the dedicated $Kind Chrome profile and debugging port"
    }
}
'ready'
