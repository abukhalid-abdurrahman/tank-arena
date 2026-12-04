import pygame

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
CAPTION = "Tanks Arena"
FPS = 60

pygame.init()

pygame.display.set_caption(CAPTION)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Rendering code goes here...

    pygame.display.flip()

    clock.tick(FPS)

pygame.quit()