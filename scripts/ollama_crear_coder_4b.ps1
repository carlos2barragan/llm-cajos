@"
FROM qwen3.5:4b
PARAMETER num_ctx 16384
PARAMETER temperature 0.2
"@ | Set-Content -Encoding ascii Modelfile4b

$o = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
& $o stop cajos-coder
& $o create cajos-coder-4b -f Modelfile4b