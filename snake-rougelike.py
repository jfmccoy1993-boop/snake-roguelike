import turtle
import time
import random
import math

# ──────────────────────────────────────────────
#  SETTINGS
# ──────────────────────────────────────────────
CELL       = 20
GRID       = 14          # cells from center to wall (-280 to 280)
BASE_DELAY = 0.12

# Milestone dot thresholds
MILESTONES = [10, 20, 30, 40]

# How many wall obstacles to place
WALL_DOT_COUNT = 6

# ──────────────────────────────────────────────
#  WINDOW
# ──────────────────────────────────────────────
window = turtle.Screen()
window.title("Snake Roguelike")
window.bgcolor("#0a0a0a")
window.setup(width=640, height=700)
window.tracer(0)

# ──────────────────────────────────────────────
#  GAME STATE
# ──────────────────────────────────────────────
score         = 0
dots_total    = 0      # total dots ever collected (triggers milestones)
high_score    = 0
delay         = BASE_DELAY

powers = {
    "ghost":  False,   # 10 dots – wrap through walls
    "slowmo": False,   # 20 dots – slower speed
    "magnet": False,   # 30 dots – food drifts toward head
    "shield": False,   # 40 dots – survive collisions
}
shield_hp  = 0
unlocked   = set()     # milestones already triggered

# ──────────────────────────────────────────────
#  BORDER
# ──────────────────────────────────────────────
border = turtle.Turtle()
border.speed(0); border.penup(); border.hideturtle()
border.color("#333333"); border.pensize(3)
border.goto(-290, -290); border.pendown()
for _ in range(4):
    border.forward(580); border.left(90)
border.penup()

# ──────────────────────────────────────────────
#  SNAKE HEAD
# ──────────────────────────────────────────────
head = turtle.Turtle()
head.speed(0); head.shape("square")
head.color("white"); head.penup()
head.goto(0, 0)
head.direction = "stop"

# ──────────────────────────────────────────────
#  FOOD
# ──────────────────────────────────────────────
food = turtle.Turtle()
food.speed(0); food.shape("circle")
food.color("lime green"); food.penup()
food.goto(0, 100)

# ──────────────────────────────────────────────
#  WALL DOTS (obstacles)
# ──────────────────────────────────────────────
wall_dots = []

def create_wall_dots():
    """Spawn WALL_DOT_COUNT obstacle squares at random positions."""
    # Clear any existing ones first
    for w in wall_dots:
        w.goto(1000, 1000)
    wall_dots.clear()

    occupied = {(head.xcor(), head.ycor()), (food.xcor(), food.ycor())}
    for seg in segments:
        occupied.add((seg.xcor(), seg.ycor()))

    placed = 0
    attempts = 0
    while placed < WALL_DOT_COUNT and attempts < 200:
        attempts += 1
        x = random.randint(-GRID + 1, GRID - 1) * CELL
        y = random.randint(-GRID + 1, GRID - 1) * CELL
        if (x, y) in occupied:
            continue
        # Don't spawn right next to the head
        if abs(x - head.xcor()) < CELL * 3 and abs(y - head.ycor()) < CELL * 3:
            continue
        occupied.add((x, y))
        w = turtle.Turtle()
        w.speed(0); w.shape("square")
        w.color("#8B0000")   # dark red wall blocks
        w.penup(); w.goto(x, y)
        # Make them look slightly different — shrink with shapesize
        w.shapesize(0.8, 0.8)
        wall_dots.append(w)
        placed += 1

# ──────────────────────────────────────────────
#  HUD
# ──────────────────────────────────────────────
hud = turtle.Turtle()
hud.speed(0); hud.color("white"); hud.penup()
hud.hideturtle(); hud.goto(0, 305)

power_display = turtle.Turtle()
power_display.speed(0); power_display.penup()
power_display.hideturtle(); power_display.goto(0, -315)

banner = turtle.Turtle()
banner.speed(0); banner.penup()
banner.hideturtle(); banner.goto(0, 0)

segments = []

# ──────────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────────
def snake_color():
    if powers["shield"]:  return "#ff8c00"
    if powers["magnet"]:  return "#ff44ff"
    if powers["slowmo"]:  return "#ffff00"
    if powers["ghost"]:   return "#00ffff"
    return "white"

def update_hud():
    hud.clear()
    next_m = next((m for m in MILESTONES if m not in unlocked), None)
    progress = f"  →  Next power: {next_m} dots" if next_m else "  ★ ALL POWERS UNLOCKED"
    hud.write(
        f"Score: {score}   Best: {high_score}   Dots: {dots_total}{progress}",
        align="center", font=("Courier", 12, "bold")
    )

def update_power_display():
    power_display.clear()
    active = []
    if powers["ghost"]:  active.append("👻 GHOST")
    if powers["slowmo"]: active.append("🐢 SLOW-MO")
    if powers["magnet"]: active.append("🧲 MAGNET")
    if powers["shield"]: active.append(f"🛡 SHIELD x{shield_hp}")
    line = "  ".join(active) if active else "No powers yet — collect 10 dots!"
    power_display.color("#aaaaaa")
    power_display.write(line, align="center", font=("Courier", 11, "normal"))

def show_banner(text, color="#ffffff", duration=1.5):
    banner.clear()
    banner.color(color)
    banner.write(text, align="center", font=("Courier", 18, "bold"))
    window.update()
    time.sleep(duration)
    banner.clear()

def place_food():
    occupied = set()
    occupied.add((head.xcor(), head.ycor()))
    for seg in segments:
        occupied.add((seg.xcor(), seg.ycor()))
    for w in wall_dots:
        occupied.add((w.xcor(), w.ycor()))
    while True:
        x = random.randint(-GRID, GRID) * CELL
        y = random.randint(-GRID, GRID) * CELL
        if (x, y) not in occupied:
            food.goto(x, y)
            break

def recolor_snake():
    """Update head and all segments to current power color."""
    c = snake_color()
    head.color(c)
    for seg in segments:
        seg.color(c)

def add_segment():
    seg = turtle.Turtle()
    seg.speed(0); seg.shape("square")
    seg.color(snake_color()); seg.penup()
    segments.append(seg)

def unlock_power(milestone):
    global shield_hp, delay
    if milestone == 10:
        powers["ghost"] = True
        show_banner("★ 10 DOTS ★\nGHOST MODE UNLOCKED\nYou pass through walls!", "#00ffff", 2)
    elif milestone == 20:
        powers["slowmo"] = True
        delay = BASE_DELAY * 1.4
        show_banner("★ 20 DOTS ★\nSLOW-MO UNLOCKED\nTime bends to your will!", "#ffff00", 2)
    elif milestone == 30:
        powers["magnet"] = True
        show_banner("★ 30 DOTS ★\nMAGNET UNLOCKED\nFood is drawn to you!", "#ff44ff", 2)
    elif milestone == 40:
        powers["shield"] = True
        shield_hp = 3
        show_banner("★ 40 DOTS ★\nSHIELD UNLOCKED\n3 hits absorbed!", "#ff8c00", 2)
    # Recolor the whole snake to reflect new power — length preserved
    recolor_snake()
    # Reshuffle wall dots so the new layout feels fresh
    create_wall_dots()

def check_milestones():
    for m in MILESTONES:
        if m not in unlocked and dots_total >= m:
            unlocked.add(m)
            unlock_power(m)
            return True
    return False

def full_reset():
    """Full death reset — lose everything."""
    global score, dots_total, delay, shield_hp
    show_banner("✖  DEAD  ✖", "#ff3333", 1.2)
    score = 0
    dots_total = 0
    delay = BASE_DELAY
    shield_hp = 0
    for p in powers:
        powers[p] = False
    unlocked.clear()
    head.goto(0, 0)
    head.direction = "stop"
    head.color("white")
    for seg in segments:
        seg.goto(1000, 1000)
    segments.clear()
    create_wall_dots()
    place_food()
    update_hud()
    update_power_display()

def handle_wall():
    global shield_hp
    if powers["ghost"]:
        x, y = head.xcor(), head.ycor()
        if x > GRID * CELL:    x = -GRID * CELL
        elif x < -GRID * CELL: x =  GRID * CELL
        if y > GRID * CELL:    y = -GRID * CELL
        elif y < -GRID * CELL: y =  GRID * CELL
        head.goto(x, y)
        return False
    elif powers["shield"] and shield_hp > 0:
        shield_hp -= 1
        update_power_display()
        show_banner(f"🛡 Shield absorbed wall hit!\n{shield_hp} remaining", "#ff8c00", 0.8)
        head.goto(0, 0)
        head.direction = "stop"
        return False
    return True   # dead

def handle_obstacle_hit():
    """Hit a wall dot obstacle."""
    global shield_hp
    if powers["shield"] and shield_hp > 0:
        shield_hp -= 1
        update_power_display()
        show_banner(f"🛡 Shield absorbed obstacle!\n{shield_hp} remaining", "#ff8c00", 0.8)
        return False
    return True   # dead

def handle_self_collision():
    global shield_hp
    if powers["shield"] and shield_hp > 0:
        shield_hp -= 1
        update_power_display()
        show_banner(f"🛡 Shield absorbed self hit!\n{shield_hp} remaining", "#ff8c00", 0.8)
        # Trim the tail to escape
        if segments:
            segments[-1].goto(1000, 1000)
            segments.pop()
        return False
    return True   # dead

# ──────────────────────────────────────────────
#  MOVEMENT
# ──────────────────────────────────────────────
def move():
    if head.direction == "up":    head.sety(head.ycor() + CELL)
    if head.direction == "down":  head.sety(head.ycor() - CELL)
    if head.direction == "left":  head.setx(head.xcor() - CELL)
    if head.direction == "right": head.setx(head.xcor() + CELL)

def go_up():
    if head.direction != "down":  head.direction = "up"
def go_down():
    if head.direction != "up":    head.direction = "down"
def go_left():
    if head.direction != "right": head.direction = "left"
def go_right():
    if head.direction != "left":  head.direction = "right"

window.listen()
window.onkeypress(go_up,    "Up");    window.onkeypress(go_up,    "w")
window.onkeypress(go_down,  "Down");  window.onkeypress(go_down,  "s")
window.onkeypress(go_left,  "Left");  window.onkeypress(go_left,  "a")
window.onkeypress(go_right, "Right"); window.onkeypress(go_right, "d")

# ──────────────────────────────────────────────
#  INIT
# ──────────────────────────────────────────────
update_hud()
update_power_display()
create_wall_dots()
show_banner("SNAKE ROGUELIKE\nArrow keys or WASD to start!\n\nRed blocks = instant death", "#ffffff", 2)

# ──────────────────────────────────────────────
#  MAIN LOOP
# ──────────────────────────────────────────────
while True:
    window.update()

    # ── Magnet: nudge food toward head ──
    if powers["magnet"] and head.direction != "stop":
        fx, fy = food.xcor(), food.ycor()
        hx, hy = head.xcor(), head.ycor()
        dist = math.hypot(fx - hx, fy - hy)
        if dist > CELL:
            spd = 2.5
            food.goto(fx + (hx - fx) / dist * spd,
                      fy + (hy - fy) / dist * spd)

    # ── Wall collision ──
    out = abs(head.xcor()) > GRID * CELL or abs(head.ycor()) > GRID * CELL
    if out:
        if handle_wall():
            full_reset()
            continue

    # ── Wall dot (obstacle) collision ──
    hit_obstacle = False
    for w in wall_dots:
        if head.distance(w) < CELL * 0.9:
            if handle_obstacle_hit():
                full_reset()
                hit_obstacle = True
            else:
                # Remove the obstacle that was absorbed
                w.goto(1000, 1000)
                wall_dots.remove(w)
            break
    if hit_obstacle:
        continue

    # ── Eat food ──
    if head.distance(food) < CELL:
        place_food()
        add_segment()
        score      += 10
        dots_total += 1
        if score > high_score:
            high_score = score
        update_hud()
        check_milestones()   # no reset inside — snake length kept!

    # ── Move body ──
    for i in range(len(segments) - 1, 0, -1):
        segments[i].goto(segments[i-1].xcor(), segments[i-1].ycor())
    if segments:
        segments[0].goto(head.xcor(), head.ycor())

    move()

    # ── Self collision (skip first 2 segments) ──
    for seg in segments[2:]:
        if seg.distance(head) < CELL * 0.8:
            if handle_self_collision():
                full_reset()
            break

    time.sleep(delay)