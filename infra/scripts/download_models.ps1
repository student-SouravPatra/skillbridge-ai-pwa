param([switch]$Embeddings, [switch]$Whisper, [switch]$PrintOllama)
$argsList = @()
if ($Embeddings) { $argsList += "--embeddings" }
if ($Whisper) { $argsList += "--whisper" }
if ($PrintOllama) { $argsList += "--print-ollama" }
python ml\download_models.py @argsList
