#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║         MINECRAFT BEDROCK SERVER — AUTO INSTALLER           ║
║                  by DarkNeon / NeonCraft                    ║
╚══════════════════════════════════════════════════════════════╝
  Version : 1.1.0
  Target  : Ubuntu/Debian x86_64 (any user)
  Server  : Minecraft BDS 1.19.50.02 + PlayIt.gg
"""

import os
import sys
import subprocess
import time
import json
import shutil
import platform

# ─────────────────────────────────────────────
#  COLORS
# ─────────────────────────────────────────────
R   = "\033[0m"
B   = "\033[1m"
C   = "\033[96m"
G   = "\033[92m"
Y   = "\033[93m"
RD  = "\033[91m"
P   = "\033[95m"
DIM = "\033[2m"

# ─────────────────────────────────────────────
#  AUTO-DETECT SYSTEM (runs at import time)
# ─────────────────────────────────────────────
CURRENT_USER = os.environ.get("USER") or os.environ.get("LOGNAME") or \
               subprocess.run("whoami", capture_output=True, text=True).stdout.strip()
HOME         = os.path.expanduser("~")
IS_ROOT      = (os.geteuid() == 0)
HAS_SUDO     = IS_ROOT or (shutil.which("sudo") is not None)

# Detect OS
def _detect_os():
    try:
        with open("/etc/os-release") as f:
            lines = dict(l.strip().split("=", 1) for l in f if "=" in l)
        name    = lines.get("NAME", "Linux").strip('"')
        version = lines.get("VERSION_ID", "").strip('"')
        return f"{name} {version}".strip()
    except:
        return platform.system()

OS_NAME = _detect_os()

# Detect libcurl variant
def _detect_libcurl():
    r = subprocess.run("apt-cache show libcurl4 2>/dev/null | head -1",
                       shell=True, capture_output=True, text=True)
    return "libcurl4" if r.stdout.strip() else "libcurl4t64"

LIBCURL = _detect_libcurl()

# ─────────────────────────────────────────────
#  PATHS (all dynamic, based on detected HOME)
# ─────────────────────────────────────────────
BASE_DIR    = os.path.join(HOME, "Documents", "MC")
SERVER_DIR  = os.path.join(BASE_DIR, "server")
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
MODS_DIR    = os.path.join(BASE_DIR, "mods")
PLAYIT_DIR  = os.path.join(BASE_DIR, "playit")
OTHERS_DIR  = os.path.join(BASE_DIR, "others")
LIBS_DIR    = os.path.join(BASE_DIR, "libraries")

# ─────────────────────────────────────────────
#  URLS & CONSTANTS
# ─────────────────────────────────────────────
BDS_URL       = "https://minecraft.net/bedrockdedicatedserver/bin-linux/bedrock-server-1.19.50.02.zip"
PLAYIT_URL    = "https://github.com/playit-cloud/playit-agent/releases/download/v0.15.26/playit-linux-amd64"
NEONCRAFT_URL = "https://github.com/Nandemo123/n3onpack/raw/main/n3on.zip"

NEONCRAFT_UUID    = "c82795ee-b2ec-4323-aa6d-c686984f38ca"
NEONCRAFT_VERSION = [2, 0, 0]

# ─────────────────────────────────────────────
#  SUDO HELPER
# ─────────────────────────────────────────────
def sudo(cmd):
    """Prefix command with sudo if not already root."""
    if IS_ROOT:
        return cmd
    return f"sudo {cmd}"

# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def clear():
    os.system("clear")

def banner():
    print(f"""
{P}{B}╔══════════════════════════════════════════════════════════════╗
║         MINECRAFT BEDROCK SERVER — AUTO INSTALLER           ║
║                  by DarkNeon / NeonCraft                    ║
╚══════════════════════════════════════════════════════════════╝{R}
{DIM}  OS: {OS_NAME}  |  User: {CURRENT_USER}  |  Home: {HOME}{R}
{DIM}  Base: {BASE_DIR}{R}
{DIM}  libcurl: {LIBCURL}  |  sudo: {"root (pas besoin)" if IS_ROOT else "disponible" if HAS_SUDO else "MANQUANT ⚠"}{R}
""")

def step_header(num, title):
    print(f"\n{C}{B}{'─'*60}{R}")
    print(f"{C}{B}  ÉTAPE {num} — {title}{R}")
    print(f"{C}{B}{'─'*60}{R}\n")

def ok(msg):   print(f"  {G}✓{R}  {msg}")
def info(msg): print(f"  {Y}→{R}  {msg}")
def err(msg):  print(f"  {RD}✗{R}  {msg}")

def run(cmd, check=True):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and result.returncode != 0:
        err(f"Commande échouée: {cmd}")
        if result.stderr.strip():
            print(f"    {DIM}{result.stderr.strip()}{R}")
        return False
    return True

def run_live(cmd):
    process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    for line in process.stdout:
        print(f"    {DIM}{line.rstrip()}{R}")
    process.wait()
    return process.returncode == 0

def prompt(msg, default=None):
    suffix = f" [{default}]" if default else ""
    val = input(f"  {Y}?{R}  {msg}{suffix}: ").strip()
    return val if val else (default or "")

def confirm(msg):
    ans = input(f"  {Y}?{R}  {msg} (o/n): ").strip().lower()
    return ans in ("o", "y", "oui", "yes")

def check_status(label, condition):
    icon = f"{G}✓{R}" if condition else f"{RD}✗{R}"
    print(f"  {icon}  {label}")
    return condition

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)

# ─────────────────────────────────────────────
#  STATUS CHECK
# ─────────────────────────────────────────────
def get_status():
    worlds_dir = os.path.join(SERVER_DIR, "worlds", "Bedrock level")
    return {
        "deps":       shutil.which("screen") is not None and shutil.which("unzip") is not None,
        "dirs":       os.path.isdir(SERVER_DIR) and os.path.isdir(PLAYIT_DIR),
        "bds":        os.path.isfile(os.path.join(SERVER_DIR, "bedrock_server")),
        "config":     os.path.isfile(os.path.join(SERVER_DIR, "server.properties")),
        "playit":     os.path.isfile(os.path.join(PLAYIT_DIR, "playit")),
        "scripts":    os.path.isfile(os.path.join(SCRIPTS_DIR, "start-mc.sh")),
        "neoncraft":  os.path.isdir(os.path.join(SERVER_DIR, "resource_packs", "NeonCraft")),
        "world_pack": os.path.isfile(os.path.join(worlds_dir, "world_resource_packs.json")),
        "backup":     os.path.isfile(os.path.join(SCRIPTS_DIR, "backup.sh")),
        "operator":   _check_operator(),
    }

def _check_operator():
    p = os.path.join(SERVER_DIR, "permissions.json")
    if not os.path.isfile(p):
        return False
    try:
        with open(p) as f:
            data = json.load(f)
        return len(data) > 0 and data[0].get("permissionLevel") == "operator"
    except:
        return False

# ─────────────────────────────────────────────
#  STEPS
# ─────────────────────────────────────────────
def step1_deps():
    step_header(1, "Mise à jour + Dépendances")

    if not HAS_SUDO:
        err("sudo n'est pas disponible et tu n'es pas root!")
        err("Lance le script en tant que root ou installe sudo.")
        return False

    info("Mise à jour des paquets système...")
    if not run_live(sudo("apt update -y")):
        err("Échec de apt update")
        return False

    pkgs = f"curl unzip screen zip {LIBCURL} openssl"
    info(f"Installation: {pkgs}")
    if not run_live(sudo(f"apt install -y {pkgs}")):
        err("Échec installation dépendances")
        return False

    ok("Dépendances installées!")
    return True

def step2_dirs():
    step_header(2, "Création de la structure de dossiers")
    dirs = [
        SERVER_DIR, SCRIPTS_DIR, MODS_DIR,
        PLAYIT_DIR, OTHERS_DIR, LIBS_DIR,
        os.path.join(OTHERS_DIR, "backups"),
        os.path.join(OTHERS_DIR, "logs"),
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
        ok(f"Créé: {d.replace(HOME, '~')}")
    return True

def step3_bds():
    step_header(3, "Téléchargement du serveur BDS 1.19.50.02")
    zip_path = os.path.join(SERVER_DIR, "bedrock-server.zip")

    if os.path.isfile(os.path.join(SERVER_DIR, "bedrock_server")):
        if not confirm("Le serveur BDS est déjà installé. Réinstaller?"):
            ok("Étape ignorée.")
            return True

    info("Téléchargement depuis minecraft.net (~74MB)...")
    cmd = f'curl -L -A "Mozilla/5.0" --retry 3 -o "{zip_path}" "{BDS_URL}"'
    if not run_live(cmd):
        err("Échec du téléchargement depuis minecraft.net!")
        info("Essai avec le lien alternatif GitHub...")
        alt = "https://github.com/Nandemo123/n3onpack/raw/main/bedrock-server-1.19.50.02.zip"
        if not run_live(f'curl -L -o "{zip_path}" "{alt}"'):
            err("Tous les liens ont échoué. Vérifie ta connexion.")
            return False

    info("Extraction du serveur...")
    if not run(f'cd "{SERVER_DIR}" && unzip -q bedrock-server.zip'):
        err("Échec de l'extraction!")
        return False

    if os.path.isfile(zip_path):
        os.remove(zip_path)
    run(f'chmod +x "{os.path.join(SERVER_DIR, "bedrock_server")}"')
    ok("Serveur BDS 1.19.50.02 installé!")
    return True

def step4_config():
    step_header(4, "Configuration du serveur")

    server_name  = prompt("Nom du serveur", "Mon Serveur Bedrock")
    gamemode     = prompt("Mode de jeu (survival/creative/adventure)", "survival")
    difficulty   = prompt("Difficulté (peaceful/easy/normal/hard)", "normal")
    max_players  = prompt("Nombre max de joueurs", "10")
    online_mode  = prompt("Authentification Xbox Live? (true/false)", "false")
    allow_list   = prompt("Whitelist activée? (true/false)", "false")
    allow_cheats = prompt("Commandes/cheats autorisés? (true/false)", "false")

    config = f"""server-name={server_name}
gamemode={gamemode}
force-gamemode=true
difficulty={difficulty}
allow-cheats={allow_cheats}
max-players={max_players}
online-mode={online_mode}
allow-list={allow_list}
server-port=19132
server-portv6=19133
enable-lan-visibility=false
view-distance=16
tick-distance=6
player-idle-timeout=30
max-threads=0
level-name=Bedrock level
level-seed=
default-player-permission-level=member
texturepack-required=false
content-log-file-enabled=false
compression-threshold=1
compression-algorithm=zlib
server-authoritative-movement=server-auth
player-movement-score-threshold=20
player-movement-action-direction-threshold=0.85
player-movement-distance-threshold=0.3
player-movement-duration-threshold-in-ms=500
correct-player-movement=true
server-authoritative-block-breaking=true
chat-restriction=None
disable-player-interaction=false
client-side-chunk-generation-enabled=true
"""
    write_file(os.path.join(SERVER_DIR, "server.properties"), config)
    ok("server.properties configuré!")
    return True

def step5_playit():
    step_header(5, "Installation de PlayIt.gg")
    playit_bin = os.path.join(PLAYIT_DIR, "playit")

    if os.path.isfile(playit_bin):
        if not confirm("PlayIt est déjà installé. Réinstaller?"):
            ok("Étape ignorée.")
            return True

    info("Téléchargement de l'agent PlayIt v0.15.26...")
    if not run_live(f'curl -SL -o "{playit_bin}" "{PLAYIT_URL}"'):
        err("Échec du téléchargement PlayIt!")
        return False

    os.chmod(playit_bin, 0o755)
    ok("PlayIt installé!")
    info(f"Binaire: {playit_bin}")
    return True

def step6_scripts():
    step_header(6, "Création des scripts de démarrage")

    # start-mc.sh
    write_file(os.path.join(SCRIPTS_DIR, "start-mc.sh"), f"""#!/bin/bash
# Démarrage serveur Minecraft BDS — NeonCraft
cd "{SERVER_DIR}"
screen -S minecraft bash -c 'LD_LIBRARY_PATH=. ./bedrock_server'
""")
    os.chmod(os.path.join(SCRIPTS_DIR, "start-mc.sh"), 0o755)
    ok("start-mc.sh créé")

    # start-playit.sh
    write_file(os.path.join(SCRIPTS_DIR, "start-playit.sh"), f"""#!/bin/bash
# Démarrage PlayIt.gg — NeonCraft
cd "{PLAYIT_DIR}"
screen -S playit bash -c './playit'
""")
    os.chmod(os.path.join(SCRIPTS_DIR, "start-playit.sh"), 0o755)
    ok("start-playit.sh créé")

    # start-all.sh
    write_file(os.path.join(SCRIPTS_DIR, "start-all.sh"), f"""#!/bin/bash
# Démarrage complet (MC + PlayIt) — NeonCraft
echo "[NeonCraft] Démarrage du serveur Minecraft..."
bash "{SCRIPTS_DIR}/start-mc.sh"
sleep 3
echo "[NeonCraft] Démarrage de PlayIt..."
bash "{SCRIPTS_DIR}/start-playit.sh"
echo "[NeonCraft] Tout est lancé! Tapez: screen -ls"
""")
    os.chmod(os.path.join(SCRIPTS_DIR, "start-all.sh"), 0o755)
    ok("start-all.sh créé")

    # stop-all.sh
    write_file(os.path.join(SCRIPTS_DIR, "stop-all.sh"), f"""#!/bin/bash
# Arrêt propre de tout — NeonCraft
echo "[NeonCraft] Arrêt du serveur Minecraft..."
screen -S minecraft -X stuff "stop\\n" 2>/dev/null
sleep 5
screen -S minecraft -X quit 2>/dev/null
echo "[NeonCraft] Arrêt de PlayIt..."
screen -S playit -X quit 2>/dev/null
echo "[NeonCraft] Tout est arrêté."
""")
    os.chmod(os.path.join(SCRIPTS_DIR, "stop-all.sh"), 0o755)
    ok("stop-all.sh créé")

    return True

def step7_neoncraft():
    step_header(7, "Installation du Resource Pack NeonCraft UIx")
    pack_dir = os.path.join(SERVER_DIR, "resource_packs", "NeonCraft")

    if os.path.isdir(pack_dir):
        if not confirm("NeonCraft UIx est déjà installé. Réinstaller?"):
            ok("Étape ignorée.")
            return True
        shutil.rmtree(pack_dir)

    zip_path = os.path.join(MODS_DIR, "NeonCraft.zip")
    info("Téléchargement de NeonCraft UIx...")
    if not run_live(f'curl -L -o "{zip_path}" "{NEONCRAFT_URL}"'):
        err("Échec du téléchargement NeonCraft!")
        return False

    info("Extraction du pack...")
    extract_dir = os.path.join(MODS_DIR, "NeonCraft_tmp")
    os.makedirs(extract_dir, exist_ok=True)
    if not run(f'unzip -q "{zip_path}" -d "{extract_dir}"'):
        err("Échec de l'extraction!")
        return False

    # Find mcpack folder dynamically
    mcpack = None
    for root, dirs, files in os.walk(extract_dir):
        for d in dirs:
            if "manifest.json" in os.listdir(os.path.join(root, d)):
                mcpack = os.path.join(root, d)
                break
        # Also check root level
        if "manifest.json" in os.listdir(root) and root != extract_dir:
            mcpack = root
            break
        if mcpack:
            break

    # Fallback: look for .mcpack folder
    if not mcpack:
        for root, dirs, files in os.walk(extract_dir):
            for d in dirs:
                if d.endswith(".mcpack") or "neon" in d.lower():
                    mcpack = os.path.join(root, d)
                    break

    if not mcpack or not os.path.isdir(mcpack):
        err("Dossier mcpack introuvable dans l'archive!")
        shutil.rmtree(extract_dir, ignore_errors=True)
        return False

    info(f"Pack trouvé: {os.path.basename(mcpack)}")
    shutil.copytree(mcpack, pack_dir)
    shutil.rmtree(extract_dir, ignore_errors=True)
    if os.path.isfile(zip_path):
        os.remove(zip_path)
    ok("NeonCraft UIx copié dans resource_packs/")

    # world_resource_packs.json
    worlds_dir = os.path.join(SERVER_DIR, "worlds", "Bedrock level")
    if os.path.isdir(worlds_dir):
        write_file(
            os.path.join(worlds_dir, "world_resource_packs.json"),
            json.dumps([{"pack_id": NEONCRAFT_UUID, "version": NEONCRAFT_VERSION}], indent=2)
        )
        ok("world_resource_packs.json configuré!")
    else:
        info("Monde inexistant — lance le serveur une 1ère fois, puis relance cette étape.")

    # texturepack-required=true
    props = os.path.join(SERVER_DIR, "server.properties")
    if os.path.isfile(props):
        with open(props) as f:
            content = f.read()
        with open(props, "w") as f:
            f.write(content.replace("texturepack-required=false", "texturepack-required=true"))
        ok("texturepack-required=true appliqué!")

    return True

def step8_operator():
    step_header(8, "Configuration Opérateur")
    info("L'opérateur a les droits admin complets sur le serveur.")
    xuid = prompt("Ton XUID Xbox Live (laisse vide pour ignorer)", "")

    if not xuid:
        info("Étape ignorée.")
        return True

    write_file(
        os.path.join(SERVER_DIR, "permissions.json"),
        json.dumps([{"permissionLevel": "operator", "xuid": xuid}], indent=2)
    )
    ok(f"Opérateur configuré! XUID: {xuid}")
    return True

def step9_backup():
    step_header(9, "Backup automatique")
    freq  = prompt("Fréquence des backups (en heures)", "6")
    max_b = prompt("Nombre max de backups à conserver", "10")

    write_file(os.path.join(SCRIPTS_DIR, "backup.sh"), f"""#!/bin/bash
# Backup automatique — NeonCraft Server
WORLD_PATH="{SERVER_DIR}/worlds/Bedrock level"
BACKUP_DIR="{OTHERS_DIR}/backups"
DATE=$(date +"%Y-%m-%d_%H-%M-%S")
MAX_BACKUPS={max_b}

mkdir -p "$BACKUP_DIR"
echo "[BACKUP] Sauvegarde en cours... $DATE"
zip -r "$BACKUP_DIR/backup_$DATE.zip" "$WORLD_PATH"
cd "$BACKUP_DIR"
ls -t | tail -n +$((MAX_BACKUPS + 1)) | xargs -r rm
echo "[BACKUP] Terminé! Backups: $(ls $BACKUP_DIR | wc -l)/{max_b}"
""")
    os.chmod(os.path.join(SCRIPTS_DIR, "backup.sh"), 0o755)
    ok("backup.sh créé!")

    cron_line = f"0 */{freq} * * * bash {SCRIPTS_DIR}/backup.sh >> {OTHERS_DIR}/logs/backup.log 2>&1"
    result = subprocess.run("crontab -l 2>/dev/null", shell=True, capture_output=True, text=True)
    existing = result.stdout.strip()

    if "backup.sh" in existing:
        info("Cron backup déjà configuré — non modifié.")
    else:
        new_cron = (existing + "\n" + cron_line).strip() + "\n"
        proc = subprocess.Popen("crontab -", shell=True, stdin=subprocess.PIPE)
        proc.communicate(new_cron.encode())
        ok(f"Backup automatique toutes les {freq}h configuré!")

    return True

# ─────────────────────────────────────────────
#  MENU
# ─────────────────────────────────────────────
STEPS = [
    ("Mise à jour + Dépendances",                step1_deps),
    ("Création de la structure de dossiers",      step2_dirs),
    ("Téléchargement du serveur BDS 1.19.50.02",  step3_bds),
    ("Configuration du serveur",                  step4_config),
    ("Installation de PlayIt.gg",                 step5_playit),
    ("Création des scripts de démarrage",         step6_scripts),
    ("Installation NeonCraft UIx",                step7_neoncraft),
    ("Configuration Opérateur",                   step8_operator),
    ("Backup automatique",                        step9_backup),
]

def show_menu(status):
    step_done = {
        0: status["deps"],
        1: status["dirs"],
        2: status["bds"],
        3: status["config"],
        4: status["playit"],
        5: status["scripts"],
        6: status["neoncraft"] and status["world_pack"],
        7: status["operator"],
        8: status["backup"],
    }
    print(f"\n{P}{B}  MENU PRINCIPAL{R}\n")
    for i, (label, _) in enumerate(STEPS):
        done = step_done.get(i, False)
        icon = f"{G}✓{R}" if done else f"{Y}○{R}"
        print(f"  {icon}  {B}{i+1}.{R} {label}")

    print(f"\n  {C}A.{R} Installation complète automatique")
    print(f"  {C}S.{R} Voir le statut détaillé")
    print(f"  {RD}Q.{R} Quitter\n")

def show_status(status):
    step_header("", "STATUT DU SERVEUR")
    labels = {
        "deps":       "Dépendances système",
        "dirs":       "Structure de dossiers",
        "bds":        "Serveur BDS 1.19.50.02",
        "config":     "server.properties",
        "playit":     "PlayIt.gg agent",
        "scripts":    "Scripts de démarrage",
        "neoncraft":  "NeonCraft UIx (resource pack)",
        "world_pack": "Pack lié au monde",
        "backup":     "Backup automatique",
        "operator":   "Opérateur configuré",
    }
    for key, label in labels.items():
        check_status(label, status[key])

    print()
    result = subprocess.run("screen -ls 2>/dev/null", shell=True, capture_output=True, text=True)
    mc_running     = "minecraft" in result.stdout
    playit_running = "playit"    in result.stdout
    check_status("Serveur MC en cours d'exécution", mc_running)
    check_status("PlayIt en cours d'exécution",     playit_running)

    if mc_running and playit_running:
        print(f"\n  {G}{B}Ton serveur est EN LIGNE!{R}")
        print(f"  {DIM}Vérifie l'adresse: screen -r playit{R}")
    else:
        print(f"\n  {Y}Pour lancer:{R}")
        print(f"  {DIM}bash {SCRIPTS_DIR}/start-all.sh{R}")

def run_all():
    step_header("", "INSTALLATION COMPLÈTE")
    info(f"User détecté  : {CURRENT_USER}")
    info(f"Home détecté  : {HOME}")
    info(f"Base dir      : {BASE_DIR}")
    info(f"OS            : {OS_NAME}")
    info(f"libcurl       : {LIBCURL}")
    print()
    if not confirm("Ces informations sont correctes. Continuer?"):
        return

    results = []
    for i, (label, func) in enumerate(STEPS):
        print(f"\n{DIM}[{i+1}/{len(STEPS)}] {label}...{R}")
        success = func()
        results.append((label, success))
        if not success:
            err(f"Étape {i+1} échouée — arrêt.")
            break
        time.sleep(0.3)

    print(f"\n{P}{B}{'─'*60}{R}")
    print(f"{P}{B}  RÉSUMÉ D'INSTALLATION{R}")
    print(f"{P}{B}{'─'*60}{R}\n")
    for label, success in results:
        icon = f"{G}✓{R}" if success else f"{RD}✗{R}"
        print(f"  {icon}  {label}")

    if all(r for _, r in results):
        print(f"\n  {G}{B}Installation terminée avec succès!{R}")
        print(f"  {DIM}Lance tout: bash {SCRIPTS_DIR}/start-all.sh{R}\n")
    else:
        print(f"\n  {Y}Installation partielle — certaines étapes ont échoué.{R}\n")

# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
def main():
    # Check Python version
    if sys.version_info < (3, 6):
        print(f"{RD}Python 3.6+ requis!{R}")
        sys.exit(1)

    while True:
        clear()
        banner()
        status = get_status()
        show_menu(status)

        choice = input(f"  {C}Ton choix:{R} ").strip().lower()

        if choice == "q":
            print(f"\n  {P}À bientôt, DarkNeon! 🎮{R}\n")
            sys.exit(0)
        elif choice == "a":
            run_all()
            input(f"\n  {DIM}Appuie sur Entrée pour continuer...{R}")
        elif choice == "s":
            clear()
            banner()
            show_status(status)
            input(f"\n  {DIM}Appuie sur Entrée pour continuer...{R}")
        elif choice.isdigit() and 1 <= int(choice) <= len(STEPS):
            idx = int(choice) - 1
            label, func = STEPS[idx]
            clear()
            banner()
            success = func()
            if success:
                print(f"\n  {G}{B}Étape {idx+1} terminée avec succès!{R}")
            else:
                print(f"\n  {RD}{B}Étape {idx+1} échouée.{R}")
            input(f"\n  {DIM}Appuie sur Entrée pour continuer...{R}")
        else:
            print(f"\n  {RD}Choix invalide.{R}")
            time.sleep(1)

if __name__ == "__main__":
    main()
