# claude-switcher

[Claude Code](https://claude.ai/code)'un LLM sağlayıcısını tek tuşla değiştiren interaktif CLI. `~/.claude/settings.json` dosyasının `env` bloğunu düzenler; her değişiklikten önce zaman damgalı yedek (`settings.json.bak-*`) alır.

## Desteklenen sağlayıcılar

| # | Sağlayıcı | Model |
|---|-----------|-------|
| 1 | Claude (Anthropic OAuth login) | varsayılan |
| 2 | Alibaba Cloud | qwen3.8-max-preview (983K context) |
| 3 | Z.AI | glm-5.2[1m] |
| 4 | MiniMax | MiniMax-M3[1m] (1M context) |

## Kurulum

Python 3 gerekir; harici bağımlılık yoktur (tamamen stdlib).

1. Projeyi klonlayın: `git clone https://github.com/barannayir/claude-switcher.git`
2. Klasörde bir `.env` dosyası oluşturup API anahtarlarınızı girin:
   ```
   ALIBABA_API_KEY=...
   ZAI_API_KEY=...
   MINIMAX_API_KEY=...
   ```

## Kullanım

```shell
python switcher.py
# Windows: claude-switcher.bat
# Git Bash / WSL: ./claude-switcher
```

Menüden sağlayıcı seçin; değişiklik bir sonraki Claude Code başlatılışında etkin olur.
