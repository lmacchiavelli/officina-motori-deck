#!/bin/bash
# Officina Motori per Steam Deck.
# Avvia un piccolo server sul Deck (solo per questo gioco, non raggiungibile da fuori)
# e apre il gioco a schermo intero nel browser. Quando esci dal gioco si chiude tutto.
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
GIOCO="$DIR/gioco"
PORTA=47831
LOG="$DIR/avvio.log"
echo "== $(date) ==" > "$LOG"

# aggiornamento automatico da GitHub: se c'e internet e una versione nuova, la scarica prima di partire.
# Senza internet parte subito la versione che c'e gia.
if [ -f "$DIR/aggiorna.py" ]; then
  timeout 120 python3 "$DIR/aggiorna.py" "$DIR" >>"$LOG" 2>&1
fi

porta_aperta(){ (exec 3<>"/dev/tcp/127.0.0.1/$PORTA") 2>/dev/null; }

SRV=""
if ! porta_aperta; then
  # server del gioco: serve i file e salva le opzioni per il lanciatore (limite FPS, motore grafico)
  python3 "$DIR/server.py" "$GIOCO" "$DIR/opzioni.txt" "$PORTA" >>"$LOG" 2>&1 &
  SRV=$!
  for i in $(seq 1 30); do porta_aperta && break; sleep 0.1; done
  if ! porta_aperta; then
    # riserva: il server semplice di Python (il gioco funziona, solo le opzioni del lanciatore non si salvano)
    kill "$SRV" 2>/dev/null
    python3 -m http.server "$PORTA" --bind 127.0.0.1 --directory "$GIOCO" >>"$LOG" 2>&1 &
    SRV=$!
    for i in $(seq 1 30); do porta_aperta && break; sleep 0.1; done
  fi
fi
trap '[ -n "$SRV" ] && kill "$SRV" 2>/dev/null' EXIT
VER="$(head -c 40 "$DIR/versione.txt" 2>/dev/null | tr -c 'A-Za-z0-9.-' '_')"
URL="http://127.0.0.1:$PORTA/index.html?v=$VER"

ha(){ flatpak info "$1" >/dev/null 2>&1; }
if ha com.google.Chrome; then APP=com.google.Chrome
elif ha org.chromium.Chromium; then APP=org.chromium.Chromium
elif ha org.mozilla.firefox; then APP=org.mozilla.firefox
else echo "Nessun browser trovato: installa Google Chrome da Discover." >>"$LOG"; exit 1; fi
echo "browser: $APP" >>"$LOG"

# il browser deve vedere i comandi del Deck come un controller
flatpak --user override --filesystem=/run/udev:ro "$APP" >>"$LOG" 2>&1

# profilo separato: salvataggi e garage del gioco restano qui, distinti dal browser normale
PROF="$HOME/.var/app/$APP/officina-motori"
mkdir -p "$PROF"
# la cache del browser si svuota a ogni avvio (il garage e i salvataggi non si toccano):
# cosi dopo un aggiornamento si vede subito la versione nuova e non quella vecchia rimasta in memoria
rm -rf "$PROF/Default/Cache" "$PROF/Default/Code Cache" "$PROF/Default/Service Worker" 2>/dev/null
echo "cache del browser svuotata, versione $VER" >>"$LOG"

# limite FPS scelto nel gioco (Impostazioni, Grafica): con "Sbloccati" il browser non aspetta piu lo schermo
SBLOCCA=0
if grep -q '^fps=max' "$DIR/opzioni.txt" 2>/dev/null; then SBLOCCA=1; echo "fps sbloccati" >>"$LOG"; fi

# motore grafico scelto nel gioco (Impostazioni, Grafica): OpenGL o Vulkan.
# Con Vulkan il gioco deve confermare di aver disegnato; se l'ultima volta non l'ha fatto, si torna da soli a OpenGL.
GPU=gl
grep -q '^gpu=vulkan' "$DIR/opzioni.txt" 2>/dev/null && GPU=vulkan
if [ "$GPU" = vulkan ] && [ -f "$DIR/vulkan_in_prova" ]; then
  echo "Vulkan l'ultima volta non e partito: torno a OpenGL" >>"$LOG"
  GPU=gl; rm -f "$DIR/vulkan_in_prova"
  if grep -q '^gpu=' "$DIR/opzioni.txt" 2>/dev/null; then sed -i 's/^gpu=.*/gpu=gl/' "$DIR/opzioni.txt"; else echo 'gpu=gl' >>"$DIR/opzioni.txt"; fi
fi
VK=()
if [ "$GPU" = vulkan ] && [ "$APP" != org.mozilla.firefox ]; then
  touch "$DIR/vulkan_in_prova"
  VK=(--use-angle=vulkan --enable-features=Vulkan,DefaultANGLEVulkan,VulkanFromANGLE --ignore-gpu-blocklist)
  echo "motore grafico: Vulkan" >>"$LOG"
else echo "motore grafico: OpenGL" >>"$LOG"; fi

if [ "$APP" = org.mozilla.firefox ]; then
  if [ "$SBLOCCA" = 1 ]; then echo 'user_pref("layout.frame_rate", 0);' > "$PROF/user.js"
  else echo 'user_pref("layout.frame_rate", -1);' > "$PROF/user.js"; fi
  flatpak run "$APP" --kiosk --new-instance --profile "$PROF" "$URL" >>"$LOG" 2>&1
else
  EXTRA=()
  [ "$SBLOCCA" = 1 ] && EXTRA=(--disable-gpu-vsync --disable-frame-rate-limit)
  flatpak run "$APP" --kiosk --no-first-run --no-default-browser-check \
    --user-data-dir="$PROF" --force-device-scale-factor=1.25 \
    --disable-features=Translate --autoplay-policy=no-user-gesture-required \
    "${EXTRA[@]}" "${VK[@]}" "$URL" >>"$LOG" 2>&1
fi
