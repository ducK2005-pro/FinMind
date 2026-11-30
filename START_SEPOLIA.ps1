param([int]$Port = 8502)

$ErrorActionPreference = 'Stop'
$ProjectDir = $PSScriptRoot
$PythonExe = Join-Path $ProjectDir '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $PythonExe)) {
    throw 'Project Python environment was not found.'
}
Get-Command node.exe, npm.cmd -ErrorAction Stop | Out-Null
$PreviousRpc = $env:SEPOLIA_RPC_URL
$PreviousKey = $env:DEMO_TESTNET_PRIVATE_KEY
$PreviousEncoding = $env:PYTHONIOENCODING

try {
    Write-Host 'FinMind - Ethereum Sepolia testnet' -ForegroundColor Cyan
    Write-Host 'Use a dedicated test wallet funded with Sepolia ETH.'
    Write-Host 'Inputs are kept in this process and are not written to files.'
    if (-not $env:SEPOLIA_RPC_URL) {
        $RpcSecret = Read-Host 'Sepolia HTTPS RPC URL (hidden)' -AsSecureString
        $env:SEPOLIA_RPC_URL = [Net.NetworkCredential]::new('', $RpcSecret).Password
    }
    $RpcUri = $null
    if (-not [Uri]::TryCreate($env:SEPOLIA_RPC_URL, [UriKind]::Absolute, [ref]$RpcUri) -or $RpcUri.Scheme -ne 'https') {
        throw 'A valid HTTPS Sepolia RPC URL is required.'
    }
    if (-not $env:DEMO_TESTNET_PRIVATE_KEY) {
        $KeySecret = Read-Host 'Dedicated Sepolia wallet private key (hidden)' -AsSecureString
        $env:DEMO_TESTNET_PRIVATE_KEY = [Net.NetworkCredential]::new('', $KeySecret).Password
    }
    if (-not $env:DEMO_TESTNET_PRIVATE_KEY.StartsWith('0x')) {
        $env:DEMO_TESTNET_PRIVATE_KEY = '0x' + $env:DEMO_TESTNET_PRIVATE_KEY
    }
    if ($env:DEMO_TESTNET_PRIVATE_KEY -notmatch '^0x[0-9a-fA-F]{64}$') {
        throw 'Invalid private key format.'
    }
    Push-Location (Join-Path $ProjectDir 'hardhat')
    try {
        $Preflight = @'
const { ethers } = require('ethers');
(async () => {
  const provider = new ethers.JsonRpcProvider(process.env.SEPOLIA_RPC_URL);
  try {
    if ((await provider.getNetwork()).chainId !== 11155111n) {
      throw new Error('RPC must be on Sepolia chain 11155111');
    }
    const wallet = new ethers.Wallet(process.env.DEMO_TESTNET_PRIVATE_KEY);
    const balance = await provider.getBalance(wallet.address);
    console.log('Test wallet:', wallet.address);
    console.log('Sepolia ETH balance:', ethers.formatEther(balance));
    if (balance === 0n) throw new Error('Fund this address from a Sepolia faucet first');
  } finally {
    provider.destroy();
  }
})().catch(() => {
  console.error('Preflight failed. Check the Sepolia RPC and wallet test ETH balance.');
  process.exitCode = 1;
});
'@
        node.exe -e $Preflight
        if ($LASTEXITCODE -ne 0) { throw 'Sepolia preflight failed.' }
        npm.cmd run deploy:sepolia
        if ($LASTEXITCODE -ne 0) { throw 'Deployment incomplete. Run this script again to resume.' }
    } finally {
        Pop-Location
    }
    Write-Host "Open http://localhost:$Port and choose Sepolia in the blockchain section." -ForegroundColor Green
    Write-Host 'Keep this terminal open. Press Ctrl+C to stop the dashboard.'
    $env:PYTHONIOENCODING = 'utf-8'
    Push-Location $ProjectDir
    try {
        & $PythonExe -m streamlit run app.py --server.address 127.0.0.1 --server.port $Port --server.headless true
    } finally {
        Pop-Location
    }
} finally {
    $env:SEPOLIA_RPC_URL = $PreviousRpc
    $env:DEMO_TESTNET_PRIVATE_KEY = $PreviousKey
    $env:PYTHONIOENCODING = $PreviousEncoding
}
