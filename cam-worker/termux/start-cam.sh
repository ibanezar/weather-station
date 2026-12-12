#!/data/data/com.termux/files/usr/bin/bash
# Termux:Boot: kopiraj v ~/.termux/boot/start-cam.sh (chmod +x). Požene se ob zagonu telefona.
# Termux:Boot moraš po namestitvi enkrat ročno odpreti, sicer ob zagonu ne dobi dovoljenja.

# Telefon ne sme zaspati, sicer Android ustavi Termux in zanka obstoji.
termux-wake-lock

# Počakaj, da se poveže wifi; curl v cam.sh se sicer ob napaki ponovi in zanka se ne sesuje.
sleep 30

# Vsak zagon zapiše svoj izpis posebej (napake pred prvim vnosom v cam.log).
nohup "$HOME/cam.sh" >> "$HOME/cam.boot.log" 2>&1 &
