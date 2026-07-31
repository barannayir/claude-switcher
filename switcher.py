#!/usr/bin/env python3
"""
Claude Code Provider Switcher
~/.claude/settings.json düzenleyerek 4 sağlayıcı arasında tek tuşla geçiş yapar.

Kullanım:  python switcher.py
"""

import json
import os
import re
import sys
import shutil
from pathlib import Path
from datetime import datetime

# ───── Yollar ──────────────────────────────────────────────
HOME = Path.home()
SETTINGS = HOME / ".claude" / "settings.json"
CHELPER_CFG = HOME / ".chelper" / "config.yaml"
SCRIPT_DIR = Path(__file__).parent.resolve()
ENV_FILE = SCRIPT_DIR / ".env"

# ───── Windows: ANSI renk + UTF-8 ──────────────────────────
if sys.platform == "win32":
    os.system("")  # VT100 escape processing'i aç
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ───── Renkler ─────────────────────────────────────────────
R = "\033[0m"
B = "\033[1m"
DIM = "\033[2m"
RED = "\033[91m"
GRN = "\033[92m"
YEL = "\033[93m"
BLU = "\033[94m"
CYN = "\033[96m"
MAG = "\033[95m"

# ───── Provider Şablonları ─────────────────────────────────
# {KEY} yer tutucuları çalışma anında .env'den doldurulur
PROVIDERS = [
    {
        "key": "1",
        "id": "claude",
        "name": "Claude (Anthropic Login)",
        "desc": "Direkt Anthropic aboneliği · OAuth login",
        "env": None,  # env bloğu silinir → Anthropic varsayılanına döner
    },
    {
        "key": "2",
        "id": "alibaba",
        "name": "Alibaba Cloud (Qwen)",
        "desc": "qwen3.8-max-preview · 983K context",
        "env": {
            "ANTHROPIC_AUTH_TOKEN": "{ALIBABA_API_KEY}",
            "ANTHROPIC_BASE_URL": "https://token-plan.ap-southeast-1.maas.aliyuncs.com/apps/anthropic",
            "ANTHROPIC_MODEL": "qwen3.8-max-preview",
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": "qwen3.6-flash",
            "ANTHROPIC_DEFAULT_SONNET_MODEL": "qwen3.8-max-preview",
            "ANTHROPIC_DEFAULT_OPUS_MODEL": "qwen3.8-max-preview",
            "CLAUDE_CODE_SUBAGENT_MODEL": "qwen3.7-max",
            "CLAUDE_CODE_MAX_CONTEXT_TOKENS": "983616",
        },
    },
    {
        "key": "3",
        "id": "zai",
        "name": "Z.AI (GLM)",
        "desc": "glm-5.2[1m] · @z_ai/coding-helper uyumlu",
        "env": {
            "ANTHROPIC_AUTH_TOKEN": "{ZAI_API_KEY}",
            "ANTHROPIC_BASE_URL": "https://api.z.ai/api/anthropic",
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": "glm-4.7",
            "ANTHROPIC_DEFAULT_SONNET_MODEL": "glm-5.2[1m]",
            "ANTHROPIC_DEFAULT_OPUS_MODEL": "glm-5.2[1m]",
            "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "1000000",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "API_TIMEOUT_MS": "3000000",
        },
    },
    {
        "key": "4",
        "id": "minimax",
        "name": "MiniMax (M3)",
        "desc": "MiniMax-M3[1m] · 1M context",
        "env": {
            "ANTHROPIC_AUTH_TOKEN": "{MINIMAX_API_KEY}",
            "ANTHROPIC_BASE_URL": "https://api.minimax.io/anthropic",
            "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "1000000",
            "ANTHROPIC_MODEL": "MiniMax-M3[1m]",
            "ANTHROPIC_DEFAULT_SONNET_MODEL": "MiniMax-M3[1m]",
            "ANTHROPIC_DEFAULT_OPUS_MODEL": "MiniMax-M3[1m]",
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": "MiniMax-M3[1m]",
        },
    },
]


# ═══════════════════════════════════════════════════════════
#  .ENV YÖNETİMİ
# ═══════════════════════════════════════════════════════════

def read_chelper_key():
    """~/.chelper/config.yaml'dan ZAI api key'ini okur."""
    if not CHELPER_CFG.exists():
        return None
    try:
        text = CHELPER_CFG.read_text(encoding="utf-8")
        m = re.search(r"^api_key:\s*(.+)$", text, re.MULTILINE)
        return m.group(1).strip() if m else None
    except Exception:
        return None


def load_env():
    """ .env dosyasını okur → {KEY: VALUE} dict."""
    env = {}
    if not ENV_FILE.exists():
        return env
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def save_env(env):
    """ .env dict'i dosyaya yazar."""
    lines = ["# Claude Code Provider Switcher - API Anahtarları",
             "# Bu dosya otomatik oluşturuldu, elle de düzenleyebilirsiniz.", ""]
    for k, v in env.items():
        lines.append(f"{k}={v}")
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def first_run_setup(env):
    """İlk açılışta API anahtarlarını sorar."""
    print(f"\n{B}{CYN}╔══ API Anahtarı Kurulumu ══╗{R}")
    print(f"{CYN}║  İlk açılış — anahtarları gir{R}\n")

    defaults = {
        "ALIBABA_API_KEY": ("Alibaba Cloud API Key", None),
        "ZAI_API_KEY": ("Z.AI API Key", read_chelper_key()),
        "MINIMAX_API_KEY": ("MiniMax API Key", None),
    }

    changed = False
    for key, (label, default_val) in defaults.items():
        current = env.get(key, "")
        hint = ""
        if current:
            hint = f"  {DIM}(mevcut: {current[:8]}...{current[-4:]}){R}"
        elif default_val:
            hint = f"  {DIM}(chelper'dan: {default_val[:8]}...{default_val[-4:]}){R}"

        val = input(f"  {B}{label}:{R}{hint}\n  > ").strip()
        if val:
            env[key] = val
            changed = True
        elif not current and default_val:
            env[key] = default_val
            changed = True
            print(f"  {GRN}✓ chelper'dan otomatik alındı{R}")
        elif not current and not default_val:
            env[key] = ""
            print(f"  {YEL}⚠ Boş bırakıldı — sonra 's' ile düzenleyebilirsiniz{R}")

    if changed:
        save_env(env)
        print(f"\n  {GRN}✓ Anahtarlar .env dosyasına kaydedildi{R}")
    print()
    return env


# ═══════════════════════════════════════════════════════════
#  SETTINGS.JSON YÖNETİMİ
# ═══════════════════════════════════════════════════════════

def read_settings():
    """settings.json'u okur → dict. Yoksa boş dict döner."""
    if not SETTINGS.exists():
        return {}
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"{RED}✗ settings.json bozuk: {e}{R}")
        return None


def write_settings(data):
    """settings.json'a yazar (backup alarak)."""
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    # Önce backup
    if SETTINGS.exists():
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = SETTINGS.parent / f"settings.json.bak-{ts}"
        shutil.copy2(SETTINGS, backup)
    # Yaz
    SETTINGS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")


def detect_provider(settings):
    """Mevcut settings'ten aktif provider'ı tespit eder."""
    env = settings.get("env", {})
    base_url = env.get("ANTHROPIC_BASE_URL", "").lower()

    if not env or not base_url:
        return "claude"
    if "maas" in base_url or "alibaba" in base_url:
        return "alibaba"
    if "z.ai" in base_url:
        return "zai"
    if "minimax" in base_url:
        return "minimax"
    if "127.0.0.1" in base_url or "localhost" in base_url:
        return "ccr"
    return "unknown"


def substitute_env(template_env, keys):
    """ {KEY} yer tutucularını gerçek değerlerle değiştirir."""
    result = {}
    for k, v in template_env.items():
        if isinstance(v, str) and "{" in v:
            # {ALIBABA_API_KEY} → env'den değer
            placeholder = re.findall(r"\{(\w+)\}", v)
            for ph in placeholder:
                real_val = keys.get(ph, "")
                if not real_val:
                    print(f"  {YEL}⚠ {ph} .env'de bulunamadı — boş bırakıldı{R}")
                v = v.replace("{" + ph + "}", real_val)
        result[k] = v
    return result


def apply_provider(provider, keys):
    """Seçilen provider'ı settings.json'a uygular."""
    settings = read_settings()
    if settings is None:
        print(f"{RED}✗ settings.json okunamadı{R}")
        return False

    # apiKeyHelper'ı her zaman temizle (CCR kalıntısı)
    if "apiKeyHelper" in settings:
        del settings["apiKeyHelper"]

    if provider["env"] is None:
        # Claude Login: env bloğunu tamamen kaldır
        if "env" in settings:
            del settings["env"]
    else:
        # Diğer providerlar: env bloğunu ayarla
        settings["env"] = substitute_env(dict(provider["env"]), keys)

    write_settings(settings)

    # Backup listesi bilgisini temizle (eski backupları bırak)
    return True


# ═══════════════════════════════════════════════════════════
#  MENÜ VE UI
# ═══════════════════════════════════════════════════════════

def show_menu(env):
    """Ana menüyü gösterir."""
    settings = read_settings()
    current = detect_provider(settings) if settings else "unknown"

    os.system("cls" if sys.platform == "win32" else "clear")

    print(f"{B}{CYN}")
    print("╔══════════════════════════════════════════════╗")
    print("║     Claude Code Provider Switcher            ║")
    print("╚══════════════════════════════════════════════╝")
    print(f"{R}")

    # Aktif provider rozeti
    active_name = "Bilinmiyor"
    for p in PROVIDERS:
        if p["id"] == current:
            active_name = p["name"]
    if current == "ccr":
        active_name = "Claude Code Router (CCR)"
    print(f"  {B}Aktif:{R} {GRN}{active_name}{R}\n")

    print(f"  {DIM}─────────────────────────────────────────{R}")
    for p in PROVIDERS:
        marker = f"  {GRN}← AKTİF{R}" if p["id"] == current else ""
        print(f"\n  {B}{p['key']}.{R} {B}{p['name']}{R}{marker}")
        print(f"     {DIM}{p['desc']}{R}")

    if current == "ccr":
        print(f"\n     {YEL}⚠ CCR aktif — önce bir provider seçin{R}")
    elif current == "unknown":
        print(f"\n     {YEL}⚠ Bilinmeyen provider{R}")

    print(f"\n  {DIM}─────────────────────────────────────────{R}")
    print(f"  {B}s.{R} API anahtarlarını düzenle")
    print(f"  {B}q.{R} Çıkış\n")


def main():
    env = load_env()

    # İlk açılışta veya eksik key varsa kurulum
    needed = ["ALIBABA_API_KEY", "ZAI_API_KEY", "MINIMAX_API_KEY"]
    if not all(k in env for k in needed):
        env = first_run_setup(env)

    while True:
        show_menu(env)
        choice = input(f"  {B}Seçim:{R} ").strip().lower()

        if choice == "q":
            print(f"\n  {DIM}Görüşürüz! 🖤{R}\n")
            break
        elif choice == "s":
            env = first_run_setup(env)
            input(f"\n  {DIM}(Enter ile devam){R}")
            continue

        # Provider seçimi
        selected = None
        for p in PROVIDERS:
            if p["key"] == choice:
                selected = p
                break

        if not selected:
            print(f"\n  {RED}Geçersiz seçim{R}")
            input(f"  {DIM}(Enter ile devam){R}")
            continue

        # Key kontrolü (claude login hariç)
        if selected["env"] is not None:
            missing = []
            for k, v in selected["env"].items():
                if isinstance(v, str) and "{" in v:
                    ph = re.findall(r"\{(\w+)\}", v)[0]
                    if not env.get(ph):
                        missing.append(ph)
            if missing:
                print(f"\n  {RED}✗ Eksik anahtar: {', '.join(missing)}{R}")
                print(f"  {DIM}  's' ile anahtarları düzenleyin{R}")
                input(f"  {DIM}(Enter ile devam){R}")
                continue

        # Onay
        print(f"\n  {B}{selected['name']}{R} seçildi.")
        confirm = input(f"  {DIM}Geçiş yapılsın mı? (E/h):{R} ").strip().lower()
        if confirm and confirm != "e":
            print(f"  {DIM}İptal edildi{R}")
            input(f"  {DIM}(Enter ile devam){R}")
            continue

        # Uygula
        if apply_provider(selected, env):
            print(f"\n  {GRN}✓ {selected['name']} aktif edildi{R}")
            if selected["id"] == "claude":
                print(f"  {DIM}  Anthropic OAuth login'e döndü{R}")
            print(f"  {DIM}  Yeni claude oturumu başlatın{R}")
        else:
            print(f"\n  {RED}✗ Hata oluştu{R}")

        input(f"\n  {DIM}(Enter ile devam){R}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n  {DIM}İptal edildi.{R}\n")
        sys.exit(0)
