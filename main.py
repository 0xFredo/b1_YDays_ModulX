from machine import Pin, PWM, time_pulse_us
import time
import _thread

# Commandes disponibles dans le REPL :
#
# mode_autonome()         - Lance le mode autonome")
# mode_manuel()           - Passe en mode manuel")
# arret()                 - Arrêt d'urgence total")
# avance(v)               - Avancer (v=vitesse optionnelle)")
# recule(v)               - Reculer")
# gauche(v)               - Tourner à gauche")
# droite(v)               - Tourner à droite")
# stop()                  - Arrêter les moteurs")
# balais_on(v)            - Démarrer les brosses")
# balais_off()            - Arrêter les brosses")
# test()                  - Test des moteurs")
# status()                - Afficher ce message\n")

# ===== PINS =====

EN_GAUCHE  = PWM(Pin(13), freq=1000)
IN1        = Pin(14, Pin.OUT)
IN2        = Pin(27, Pin.OUT)

IN3        = Pin(16, Pin.OUT)
IN4        = Pin(4, Pin.OUT)
EN_DROIT   = PWM(Pin(15), freq=1000)

EN_BALAI_G = PWM(Pin(26), freq=1000)
IN5        = Pin(25, Pin.OUT)
IN6        = Pin(33, Pin.OUT)

IN7        = Pin(18, Pin.OUT)
IN8        = Pin(5, Pin.OUT)
EN_BALAI_D = PWM(Pin(17), freq=1000)

LED1 = Pin(23,  Pin.OUT)
LED2 = Pin(22, Pin.OUT)
BUZZ = PWM(Pin(32), freq=2000, duty=0)
TRIG = Pin(21, Pin.OUT)
ECHO = Pin(19, Pin.IN)

# ===== CONFIGURATION =====

VITESSE = 800  # duty sur 1023
DISTANCE_OBSTACLE = 20  # cm
_PWM_PINS = {23, 22, 32, 33, 4}

# Variables d'état global
_mode = "init"  # init, autonome, manuel, arret
_running = True
_sensor_active = False
_balais_active = False

# ===== FONCTIONS UTILITAIRES =====

def _moteur(en, a, b, duty, avant=True):
    """Contrôle un moteur."""
    a.value(1 if avant else 0)
    b.value(0 if avant else 1)
    en.duty(duty)

def _stop_moteur(en, a, b):
    """Arrête un moteur."""
    en.duty(0)
    a.value(0)
    b.value(0)

def leds(state):
    """Contrôle les LEDs."""
    LED1.value(state)
    LED2.value(state)

def beep(n=1, freq=2000):
    """Buzzer."""
    for _ in range(n):
        BUZZ.duty(512)
        time.sleep_ms(150)
        BUZZ.duty(0)
        time.sleep_ms(150)

def distance():
    """Mesure la distance avec le capteur ultrason."""
    TRIG.value(0)
    time.sleep_us(2)
    TRIG.value(1)
    time.sleep_us(10)
    TRIG.value(0)
    d = time_pulse_us(ECHO, 1, 30000)
    return -1 if d < 0 else (d / 2) * 0.0343

def status():
    """Affiche l'état actuel du robot."""
    print(f"\n=== STATUS ===")
    print(f"Mode: {_mode}")
    print(f"Brosses actives: {_balais_active}")
    print(f"Capteur actif: {_sensor_active}")
    print(f"\nCommandes disponibles:")
    print(f"  mode_autonome()  - Lance le mode autonome")
    print(f"  mode_manuel()    - Passe en mode manuel")
    print(f"  arret()          - Arrêt d'urgence total")
    print(f"  avance(v)        - Avancer (v=vitesse optionnelle)")
    print(f"  recule(v)        - Reculer")
    print(f"  gauche(v)        - Tourner à gauche")
    print(f"  droite(v)        - Tourner à droite")
    print(f"  stop()           - Arrêter les moteurs")
    print(f"  balais_on(v)     - Démarrer les brosses")
    print(f"  balais_off()     - Arrêter les brosses")
    print(f"  test()           - Test des moteurs")
    print(f"  status()         - Afficher ce message\n")

# ===== COMMANDES MOTEURS =====

def avance(v=None):
    """Avance."""
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, True)
    _moteur(EN_DROIT,  IN3, IN4, d, True)

def recule(v=None):
    """Recule."""
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, False)
    _moteur(EN_DROIT,  IN3, IN4, d, False)

def gauche(v=None):
    """Tourne à gauche."""
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, False)
    _moteur(EN_DROIT,  IN3, IN4, d, True)

def droite(v=None):
    """Tourne à droite."""
    d = v if v is not None else VITESSE
    _moteur(EN_GAUCHE, IN1, IN2, d, True)
    _moteur(EN_DROIT,  IN3, IN4, d, False)

def stop():
    """Arrête les moteurs de déplacement."""
    _stop_moteur(EN_GAUCHE, IN1, IN2)
    _stop_moteur(EN_DROIT,  IN3, IN4)

def balais_on(v=None):
    """Démarre les brosses (aspiration)."""
    global _balais_active
    d = v if v is not None else VITESSE
    _moteur(EN_BALAI_G, IN5, IN6, d, True)
    _moteur(EN_BALAI_D, IN7, IN8, d, False)
    _balais_active = True

def balais_off():
    """Arrête les brosses."""
    global _balais_active
    _stop_moteur(EN_BALAI_G, IN5, IN6)
    _stop_moteur(EN_BALAI_D, IN7, IN8)
    _balais_active = False

# ===== CAPTEUR EN ARRIÈRE-PLAN =====

def _sensor_loop():
    """Thread du capteur - surveille la distance."""
    while _sensor_active:
        d = distance()
        if 0 < d < 15:
            leds(1)
            beep(1)
        else:
            leds(0)
        time.sleep_ms(200)
    leds(0)

def sensor_start():
    """Démarre le thread du capteur."""
    global _sensor_active
    if _sensor_active:
        return
    _sensor_active = True
    _thread.start_new_thread(_sensor_loop, ())

def sensor_stop():
    """Arrête le thread du capteur."""
    global _sensor_active
    _sensor_active = False
    leds(0)

# ===== MODE AUTONOME =====

def mode_autonome():
    """Lance le robot en mode autonome (aspiration + évitement obstacle).
    Ctrl+C pour revenir au REPL."""
    global _mode, _running
    
    if not _running:
        print("Robot arrêté! Utilisez arret() d'abord pour réinitialiser.")
        return
    
    _mode = "autonome"
    print("\n🤖 MODE AUTONOME - Robot lancé!")
    print("Appuyez sur Ctrl+C pour revenir au mode manuel\n")
    
    beep(1)
    balais_on()
    sensor_start()
    
    try:
        while _running and _mode == "autonome":
            d = distance()
            
            # Obstacle détecté
            if 0 < d < DISTANCE_OBSTACLE:
                print(f"Obstacle! {round(d, 1)}cm - Contournement...")
                stop()
                recule(700)
                time.sleep_ms(400)
                stop()
                droite(700)
                time.sleep_ms(500)
                stop()
            else:
                avance()
            
            time.sleep_ms(150)
    
    except KeyboardInterrupt:
        print("\n⏸️  Mode autonome interrompu - Retour au mode manuel")
        _mode = "manuel"
        stop()
        sensor_stop()

# ===== MODE MANUEL =====

def mode_manuel():
    """Passe en mode manuel - REPL actif."""
    global _mode, _running
    
    if not _running:
        print("Robot arrêté! Utilisez arret() d'abord pour réinitialiser.")
        return
    
    _mode = "manuel"
    print("\n🎮 MODE MANUEL - REPL actif")
    print("Utilisez: avance(), recule(), gauche(), droite(), stop()")
    print("          balais_on(), balais_off()")
    print("          mode_autonome() pour lancer l'autonomie")
    print("          arret() pour arrêt d'urgence\n")
    
    beep(2)
    balais_on()
    sensor_start()
    status()

# ===== ARRÊT D'URGENCE =====

def arret():
    """Arrêt d'urgence total du robot."""
    global _mode, _running
    
    _running = False
    _mode = "arret"
    
    print("\n🛑 ARRÊT D'URGENCE!")
    stop()
    balais_off()
    sensor_stop()
    leds(0)
    BUZZ.duty(0)
    
    print("Robot réinitialisé. Utilisez arret_reset() pour redémarrer.\n")

def arret_reset():
    """Réinitialise le robot après un arret() d'urgence."""
    global _running
    _running = True
    print("✅ Robot réinitialisé. Prêt à l'emploi!")
    status()

# ===== TESTS =====

def test():
    """Test de tous les moteurs."""
    print("\n🧪 TEST DES MOTEURS\n")
    
    speed = 1000
    
    motors = [
        ("Roue GAUCHE avant", EN_GAUCHE, IN1, IN2, True),
        ("Roue DROITE avant", EN_DROIT, IN3, IN4, True),
        ("Roue GAUCHE arrière", EN_GAUCHE, IN1, IN2, False),
        ("Roue DROITE arrière", EN_DROIT, IN3, IN4, False),
        ("Balai GAUCHE", EN_BALAI_G, IN5, IN6, True),
        ("Balai DROIT", EN_BALAI_D, IN7, IN8, True),
    ]
    
    for name, en, a, b, avant in motors:
        print(f"{name}...", end="")
        _moteur(en, a, b, speed, avant)
        time.sleep_ms(1000)
        _stop_moteur(en, a, b)
        print(" ✓")
        time.sleep_ms(300)
    
    print("\n✅ Test terminé\n")

# ===== BOOT =====

print("\n" + "="*40)
print("ROBOT BASE ROULANTE")
print("="*40)
print("Initialisation...")

mode_manuel()
arret_reset()

