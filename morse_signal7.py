import random
import numpy as np
import sounddevice as sd
import pygame
import sys

# -- Configuration --
SAMPLE_RATE = 44100
TONE_FREQ = 700
AMPLITUDE = 0.6
MESSAGE_DURATION = 2.2
SEPARATOR_DURATION = 0.1

MORSE_TABLE = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..', '0': '-----', '1': '.----', '2': '..---',
    '3': '...--', '4': '....-', '5': '.....', '6': '-....', '7': '--...',
    '8': '---..', '9': '----.', ' ': '/'
}

MESSAGES = ["PLACEHOLDER","PLACEHOLDER"]

# -- Audio Logic --
def make_tone(duration, freq=TONE_FREQ):
    n = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    fade = min(int(0.005 * SAMPLE_RATE), n // 4)
    env = np.ones(n)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    return (AMPLITUDE * env * np.sin(2 * np.pi * freq * t)).astype(np.float32)

def make_silence(duration):
    return np.zeros(int(SAMPLE_RATE * duration), dtype=np.float32)

def build_separator():
    n = int(SAMPLE_RATE * SEPARATOR_DURATION)
    t = np.linspace(0, SEPARATOR_DURATION, n, endpoint=False)
    return (AMPLITUDE * np.sign(np.sin(2 * np.pi * TONE_FREQ * t))).astype(np.float32)

def build_morse_audio(text, target_duration):
    units = []
    for char in text.upper():
        code = MORSE_TABLE.get(char, '')
        for sym in code:
            units.append(('tone', 3 if sym == '-' else 1))
            units.append(('silence', 1))
        units.append(('silence', 3))
    
    total_u = sum(u for _, u in units)
    unit_sec = target_duration / total_u
    target_samples = int(SAMPLE_RATE * target_duration)
    
    segments = []
    samples_used = 0
    for i, (kind, u) in enumerate(units):
        n = round(u * unit_sec * SAMPLE_RATE) if i < len(units)-1 else target_samples - samples_used
        seg = make_tone(n/SAMPLE_RATE) if kind == 'tone' else make_silence(n/SAMPLE_RATE)
        segments.append(seg[:n])
        samples_used += n
    return np.concatenate(segments)

# -- UI Logic --
def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Morse Code Trainer")
    font = pygame.font.SysFont("monospace", 24)
    small_font = pygame.font.SysFont("monospace", 16)
    
    secret_word = random.choice(MESSAGES)
    user_input = ""
    feedback = "Decrypt the message"
    feedback_color = (255, 255, 255)
    
    separator = build_separator()
    morse_audio = build_morse_audio(secret_word, MESSAGE_DURATION)
    full_audio = np.concatenate([separator, morse_audio, separator])
    
    # Start Audio in background loop
    def play_loop():
        while True:
            sd.play(full_audio, SAMPLE_RATE)
            sd.wait()
            
    import threading
    audio_thread = threading.Thread(target=play_loop, daemon=True)
    audio_thread.start()

    clock = pygame.time.Clock()
    
    while True:
        screen.fill((30, 30, 30))
        
        # Draw Reference Table
        y_off = 20
        x_off = 550
        pygame.draw.rect(screen, (50, 50, 50), (540, 10, 250, 580))
        screen.blit(font.render("Ref Table:", True, (200, 200, 200)), (550, 20))
        for i, (char, code) in enumerate(list(MORSE_TABLE.items())[:26]):
            txt = small_font.render(f"{char}: {code}", True, (255, 255, 255))
            screen.blit(txt, (x_off + (i//13)*100, 60 + (i%13)*35))

        # Draw Input Area
        screen.blit(font.render("", True, (255, 255, 255)), (50, 200))
        input_rect = pygame.Rect(50, 250, 400, 50)
        pygame.draw.rect(screen, (255, 255, 255), input_rect, 2)
        screen.blit(font.render(user_input + "|", True, (0, 255, 0)), (60, 260))
        
        # Feedback
        fb_surf = font.render(feedback, True, feedback_color)
        screen.blit(fb_surf, (50, 350))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    if user_input.upper() == secret_word:
                        feedback = "SUCCESS! Press ESC for new word."
                        feedback_color = (0, 255, 0)
                    else:
                        feedback = "WRONG! Try again."
                        feedback_color = (255, 0, 0)
                        user_input = ""
                elif event.key == pygame.K_BACKSPACE:
                    user_input = user_input[:-1]
                elif event.key == pygame.K_ESCAPE:
                    # Reset Game
                    secret_word = random.choice(MESSAGES)
                    morse_audio = build_morse_audio(secret_word, MESSAGE_DURATION)
                    full_audio = np.concatenate([separator, morse_audio, separator])
                    feedback = "New signal loaded!"
                    feedback_color = (255, 255, 255)
                    user_input = ""
                else:
                    if len(user_input) < 15 and event.unicode.isalpha():
                        user_input += event.unicode.upper()

        pygame.display.flip()
        clock.tick(30)

if __name__ == "__main__":
    main()