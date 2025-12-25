import pygame
import os
import sys

pygame.init()


def resource_path(relative_path):
    """Get the absolute path to the resource."""
    if hasattr(sys, '_MEIPASS'):
        # When bundled, files are in the Resources folder
        base_path = os.path.join(sys._MEIPASS, "Resources")
    else:
        # During development, use the script's directory
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


styles = ["regular", "bold"]
sizes = [i for i in range(100)]

# Initialize the dictionary of fonts
fonts = {}

# Populate the fonts dictionary
for style in styles:
    for size in sizes:
        font_key = f"{style}{size}"
        font_path = resource_path(f"fonts/Montserrat-{style.capitalize()}.ttf")
        try:
            with open(font_path, "rb") as font_file:  # Open and immediately close the file
                fonts[font_key] = pygame.font.Font(font_path, size)
            font_file.close()
        except Exception as e:
            print(f"Failed to load font {font_key}: {e}")
