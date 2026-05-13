from machine import Pin, PWM, time_pulse_us
import time
import _thread

# ===== PINS =====

EN_GAUCHE  = PWM(Pin(23), freq=1000)
IN1        = Pin(21, Pin.OUT)   # était GPIO13 — inchangé
IN2        = Pin(13, Pin.OUT)   # était GPIO12 (strapping pin!) → GPIO21

EN_DROIT   = PWM(Pin(22), freq=1000)
IN3        = Pin(18, Pin.OUT)   # était GPIO15 (strapping pin!) → GPIO18
IN4        = Pin(19, Pin.OUT)

EN_BALAI_G = PWM(Pin(32), freq=1000)
IN5        = Pin(25, Pin.OUT)
IN6        = Pin(26, Pin.OUT)

EN_BALAI_D = PWM(Pin(33), freq=1000)
IN7        = Pin(27, Pin.OUT)
IN8        = Pin(14, Pin.OUT)

LED1 = Pin(5,  Pin.OUT)
LED2 = Pin(16, Pin.OUT)   # était GPIO18 (maintenant pris par IN3) → GPIO16
BUZZ = PWM(Pin(4), freq=2000, duty=0)
TRIG = Pin(17, Pin.OUT)
ECHO = Pin(15, Pin.IN)    # était GPIO16 (maintenant pris par LED2) → GPIO15

# ===== UTILITAIRES =====

VITESSE = 800

def _moteur(en, a, b, duty, avant=True):
    a.value(1 if avant else 0)
    b.value(0 if avant else 1)
    en.duty(duty)

def _stop(en, a, b):
    en.duty(0); a.value(0); b.value(0)

def leds(state):
    LED1.value(state); LED2.value(state)

def beep(n=1):
    for _ in range(n):
        BUZZ.duty(512); time.sleep_ms(150)
        BUZZ.duty(0);   time.sleep_ms(150)

def distance():
    TRIG.value(0); time.sleep_us(2)
    TRIG.value(1); time.sleep_us(10)
    TRIG.value(0)
    d = time_pulse_us(ECHO, 1, 30000)
    return -1 if d < 0 else (d / 2) * 0.0343

# ===== COMMANDES MOTEURS =====

def avance(v=None):
    d = v or VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, True)
    _moteur(EN_DROIT,  IN3, IN4, d, True)

def recule(v=None):
    d = v or VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, False)
    _moteur(EN_DROIT,  IN3, IN4, d, False)

def gauche(v=None):
    d = v or VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, False)
    _moteur(EN_DROIT,  IN3, IN4, d, True)

def droite(v=None):
    d = v or VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, True)
    _moteur(EN_DROIT,  IN3, IN4, d, False)

def stop():
    _stop(EN_GAUCHE, IN1, IN2)
    _stop(EN_DROIT,  IN3, IN4)

def balais_on(v=None):
    d = v or VITESSE
    _moteur(EN_BALAI_G, IN5, IN6, d, True)
    _moteur(EN_BALAI_D, IN7, IN8, d, False)

def balais_off():
    _stop(EN_BALAI_G, IN5, IN6)
    _stop(EN_BALAI_D, IN7, IN8)

# ===== TEST MATERIEL =====

_PWM_PINS = {23, 22, 32, 33, 4}  # pins déjà utilisées en PWM

def reinit():
    """Réinitialise tous les objets PWM après un pin_test. À appeler avant test()."""
    global EN_GAUCHE, EN_DROIT, EN_BALAI_G, EN_BALAI_D, BUZZ
    EN_GAUCHE  = PWM(Pin(23), freq=1000)
    EN_DROIT   = PWM(Pin(22), freq=1000)
    EN_BALAI_G = PWM(Pin(32), freq=1000)
    EN_BALAI_D = PWM(Pin(33), freq=1000)
    BUZZ       = PWM(Pin(4),  freq=2000, duty=0)
    print("PWM réinitialisés.")

def pin_test(gpio_num, duree_ms=3000):
    """Met un GPIO à HIGH pendant duree_ms. NE PAS utiliser sur 23/22/32/33/4 (PWM)."""
    if gpio_num in _PWM_PINS:
        print("ATTENTION : GPIO", gpio_num, "est une pin PWM — utilise reinit() après !")
    p = Pin(gpio_num, Pin.OUT)
    print("GPIO", gpio_num, "→ HIGH")
    p.value(1)
    time.sleep_ms(duree_ms)
    p.value(0)
    print("GPIO", gpio_num, "→ LOW")

def test():
    """Teste chaque moteur 1s. Si ça ne marche pas, fais d'abord reinit()."""
    reinit()
    print("Roue GAUCHE")
    _moteur(EN_GAUCHE, IN1, IN2, 1023, True); time.sleep_ms(1000); _stop(EN_GAUCHE, IN1, IN2); time.sleep_ms(300)
    print("Roue DROITE")
    _moteur(EN_DROIT,  IN3, IN4, 1023, True); time.sleep_ms(1000); _stop(EN_DROIT,  IN3, IN4); time.sleep_ms(300)
    print("Balai GAUCHE")
    _moteur(EN_BALAI_G, IN5, IN6, 1023, True); time.sleep_ms(1000); _stop(EN_BALAI_G, IN5, IN6); time.sleep_ms(300)
    print("Balai DROIT")
    _moteur(EN_BALAI_D, IN7, IN8, 1023, True); time.sleep_ms(1000); _stop(EN_BALAI_D, IN7, IN8)
    print("Test terminé")

# ===== THREAD CAPTEUR (tâche de fond) =====
# Ce thread surveille uniquement la distance et déclenche le buzzer + LEDs.
# Il NE touche PAS aux moteurs — tu gardes le contrôle total depuis le REPL.

_sensor_on = False

def _sensor_loop():
    while _sensor_on:
        d = distance()
        if 0 < d < 20:
            leds(1); beep(1)
        else:
            leds(0)
        time.sleep_ms(200)

def sensor_start():
    global _sensor_on
    if _sensor_on:
        print("Capteur déjà actif.")
        return
    _sensor_on = True
    _thread.start_new_thread(_sensor_loop, ())
    print("Capteur actif en arrière-plan.")

def sensor_stop():
    global _sensor_on
    _sensor_on = False
    leds(0); BUZZ.duty(0)
    print("Capteur arrêté.")

# ===== MODE AUTONOME (avant-plan, Ctrl+C rend le REPL) =====

def run_auto():
    """Mode autonome : le robot évite les obstacles.
    Ctrl+C arrête les moteurs et rend le REPL — le capteur continue en arrière-plan."""
    sensor_start()
    balais_on()
    print("Mode autonome — Ctrl+C pour le REPL (capteur + buzzer restent actifs)")
    try:
        while True:
            d = distance()
            if 0 < d < 20:
                stop()
                recule(); time.sleep_ms(500)
                stop()
                droite(); time.sleep_ms(400)
                stop()
            else:
                avance()
            time.sleep_ms(150)
    except KeyboardInterrupt:
        stop()
        print("Moteurs arrêtés. Commandes dispo : avance, recule, gauche, droite, stop,")
        print("  balais_on, balais_off, test, sensor_stop, run_auto")

# Au boot : démarre le capteur en arrière-plan et lance le mode autonome
sensor_start()
run_auto()


# ===== UTILITAIRES MOTEURS =====

VITESSE = 800  # duty sur 1023 — augmente si les moteurs ne tournent pas

def _moteur(en, a, b, duty, avant=True):
    a.value(1 if avant else 0)
    b.value(0 if avant else 1)
    en.duty(duty)

def _stop(en, a, b):
    en.duty(0); a.value(0); b.value(0)

# ===== COMMANDES =====

def avance(v=None):
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, True)
    _moteur(EN_DROIT,  IN3, IN4, d, True)

def recule(v=None):
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, False)
    _moteur(EN_DROIT,  IN3, IN4, d, False)

def gauche(v=None):
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, False)
    _moteur(EN_DROIT,  IN3, IN4, d, True)

def droite(v=None):
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, True)
    _moteur(EN_DROIT,  IN3, IN4, d, False)

def stop():
    _stop(EN_GAUCHE, IN1, IN2)
    _stop(EN_DROIT,  IN3, IN4)

def balais_on(v=None):
    d = v if v is not None else VITESSE
    _moteur(EN_BALAI_G, IN5, IN6, d, True)
    _moteur(EN_BALAI_D, IN7, IN8, d, False)

def balais_off():
    _stop(EN_BALAI_G, IN5, IN6)
    _stop(EN_BALAI_D, IN7, IN8)

def leds(state):
    LED1.value(state); LED2.value(state)

def beep(n=1):
    for _ in range(n):
        BUZZ.duty(512); time.sleep_ms(150)
        BUZZ.duty(0);   time.sleep_ms(150)

def distance():
    TRIG.value(0); time.sleep_us(2)
    TRIG.value(1); time.sleep_us(10)
    TRIG.value(0)
    d = time_pulse_us(ECHO, 1, 30000)
    return -1 if d < 0 else (d / 2) * 0.0343

# ===== TEST MATERIEL =====

def test():
    """Teste chaque moteur 1s. Appelle depuis le REPL pour diagnostiquer."""
    print("Roue GAUCHE avant")
    _moteur(EN_GAUCHE, IN1, IN2, 1000, True);  time.sleep_ms(1000); _stop(EN_GAUCHE, IN1, IN2); time.sleep_ms(300)
    print("Roue DROITE avant")
    _moteur(EN_DROIT,  IN3, IN4, 1000, True);  time.sleep_ms(1000); _stop(EN_DROIT,  IN3, IN4); time.sleep_ms(300)
    print("Balai GAUCHE")
    _moteur(EN_BALAI_G, IN5, IN6, 1000, True); time.sleep_ms(1000); _stop(EN_BALAI_G, IN5, IN6); time.sleep_ms(300)
    print("Balai DROIT")
    _moteur(EN_BALAI_D, IN7, IN8, 1000, True); time.sleep_ms(1000); _stop(EN_BALAI_D, IN7, IN8)
    print("Test terminé")

# ===== BOUCLE AUTONOME =====

def run():
    """Lance le robot. Ctrl+C pour arrêter et récupérer le REPL."""
    beep(1); leds(0); balais_on()
    print("Robot lancé — Ctrl+C pour le REPL")
    try:
        while True:
            d = distance()
            if d > 0:
                print("dist:", round(d, 1), "cm")
            if 0 < d < 20:
                stop(); leds(1); beep(3)
                recule(); time.sleep_ms(500)
                stop()
                droite(); time.sleep_ms(400)
                stop(); leds(0)
            else:
                avance()
            time.sleep_ms(100)
    except KeyboardInterrupt:
        stop(); balais_off(); leds(0); BUZZ.duty(0)
        print("Arrêté. Fonctions disponibles : avance, recule, gauche, droite, stop, balais_on, balais_off, test, run")

run()

