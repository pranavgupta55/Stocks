import pygame
import math
import time
import random
from text import drawText, getFontSize
from fontDict import fonts
from trader import Stock
from importHelperFunctions import downloadStockData, tickerExists

pygame.init()

# ---------------- Setting up the screen, assigning some global variables, and loading text fonts
screen = pygame.display.set_mode((1536, 960), pygame.FULLSCREEN)
clock = pygame.time.Clock()
fps = 60
screen_width = screen.get_width()
screen_height = screen.get_height()
screen_center = [screen_width / 2, screen_height / 2]
screen2 = pygame.Surface((screen_width, screen_height)).convert_alpha()
screenT = pygame.Surface((screen_width, screen_height)).convert_alpha()
screenT.set_alpha(100)
screenUI = pygame.Surface((screen_width, screen_height)).convert_alpha()
timer = 0
shake = [0, 0]
shakeDecay = 0.94
montserratRegularAdaptive = fonts[f"regular25"]
montserratBoldAdaptive = fonts[f"bold25"]


class StockCols:
    light = (160, 172, 201)
    medium = (56, 71, 88)
    dark = (10, 15, 20)
    red = (153, 37, 39)
    black = (19, 19, 19)


# Defining some more variables to use in the game loop
oscillating_random_thing = 0
ShakeCounter = 0
toggle = True
click = False
stock = None

# Menu stuff
menu = 0
msg = ""

# Keyboard stuff
shiftPressed = False
userString = ""
typing = True
keyHoldFrames = {}
delayThreshold = 10

# ---------------- Main Game Loop
last_time = time.time()
running = True
while running:

    # ---------------- Reset Variables and Clear screens
    mx, my = pygame.mouse.get_pos()
    screen.fill(StockCols.dark)
    screen2.fill(StockCols.dark)
    screenT.fill((0, 0, 0, 0))
    screenUI.fill((0, 0, 0, 0))
    dt = time.time() - last_time
    dt *= fps
    last_time = time.time()
    timer -= 1 * dt
    shake = [(random.randint(0, 1) * 2 - 1) * random.uniform(shake[0] * shakeDecay, shake[0] * shakeDecay) if math.fabs(shake[0]) > 1.0 else 0,
             (random.randint(0, 1) * 2 - 1) * random.uniform(shake[1] * shakeDecay, shake[1] * shakeDecay) if math.fabs(shake[1]) > 1.0 else 0]
    oscillating_random_thing += math.pi / fps * dt

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            click = True
        if event.type == pygame.MOUSEBUTTONUP:
            click = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if event.key == pygame.K_TAB:
                toggle = not toggle
            if event.key == pygame.K_RETURN and menu == 0:
                if tickerExists(userString.upper()):
                    # Load Stock
                    df = downloadStockData(userString.upper())

                    if len(df) == 0:
                        msg = "cannot find data (possibly delisted)"
                        shakeStrength = 10
                        shake = [(random.randint(0, 1) * 2 - 1) * shakeStrength] * 2
                        break

                    df = df.reset_index()
                    stock = Stock(pygame, screen_width, screen_height, f"{userString.upper()}", df, StockCols, fonts)
                    menu = 1
                else:
                    msg = "invalid stock ticker"
                    shakeStrength = 10
                    shake = [(random.randint(0, 1) * 2 - 1) * shakeStrength] * 2
            if event.key == pygame.K_BACKSPACE and menu == 1:
                userString = ""
                menu = 0
            if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                shiftPressed = True
            elif event.key not in keyHoldFrames:  # Start tracking on keydown
                keyHoldFrames[event.key] = 0
        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                shiftPressed = False
            keyHoldFrames.pop(event.key, None)  # Stop tracking on keyup

    # Continuous input with delay
    for key, hold_time in list(keyHoldFrames.items()):
        keyHoldFrames[key] += 1
        if hold_time == 0 or hold_time > delayThreshold:
            if key == pygame.K_BACKSPACE:
                if userString:  # Ensure there's something to delete
                    userString = userString[:-1]
            elif key == pygame.K_SPACE:
                userString += " "
            elif pygame.K_0 <= key <= pygame.K_9:
                userString += chr(key)
            elif pygame.K_a <= key <= pygame.K_z:
                char = chr(key - 32) if shiftPressed else chr(key)
                userString += char
            # Reset the delay counter after an action
            if hold_time > delayThreshold:
                keyHoldFrames[key] = delayThreshold

    if menu == 0:
        titleFont = fonts["bold60"]
        if shake[0] == 0:
            msg = "enter a stock"
        if userString == "":
            drawText(screenT, StockCols.light if shake[0] == 0 else StockCols.red, titleFont, screen_width / 2, screen_height / 2, "enter a stock", StockCols.black, 3, justify="middle", centeredVertically="True")
        else:
            drawText(screen2, StockCols.light if shake[0] == 0 else StockCols.red, titleFont, screen_width / 2, screen_height / 2, (("-> " + userString + " <-") if shake[0] == 0 else msg).upper(), StockCols.black, 3, justify="middle", centeredVertically="True", maxLen=getFontSize(titleFont, "cannot find data possibly")[0])

    if menu == 1:
        stock.blit(screen2)

    # ---------------- Updating Screen
    if toggle:
        items = {round(clock.get_fps()): None,
                 }
        for i, label in enumerate(items.keys()):
            string = str(label)
            if items[label] is not None:
                string = f"{items[label]}: " + string
            drawText(screenUI, StockCols.red, montserratRegularAdaptive, 5, screen_height - 40 - 30 * i, string, StockCols.dark, 3, antiAliasing=False)
        pygame.mouse.set_visible(False)
        pygame.draw.circle(screenUI, StockCols.dark, (mx + 1, my + 1), 4, 1)
        pygame.draw.circle(screenUI, StockCols.light, (mx, my), 4, 1)
    screen.blit(screen2, (shake[0], shake[1]))
    screen.blit(screenT, (shake[0], shake[1]))
    screen.blit(screenUI, (0, 0))
    pygame.display.update()
    clock.tick(fps)
